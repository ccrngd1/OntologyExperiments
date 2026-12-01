"""Checks R15-R20: claim before work, check before claim, never overwrite (`SD5`).

The clock is injected, so the invocation identifier `run-<UTC basic>-s<seed>` is
known in advance: without that, a pre-created file could never be proved to sit at
the claimed path.
"""

from __future__ import annotations

import inspect
import shutil
import textwrap
from pathlib import Path

import pytest

from meaninggate.runner import output_layout
from meaninggate.runner.refusals import RefusalKind
from tests.runner._guard import (
    REPO_ROOT,
    guarded_environment,
    python_argv,
    run_child,
    run_git,
)
from tests.runner._scan import deletions_outside_the_claim, runner_modules
from tests.runner._support import (
    FIXED_IDENTIFIER,
    FixedClock,
    ModelClientFactory,
    build_small_world,
    run_in_process,
    stubbed_dependencies,
    tree_listing,
)

SCORING = ["--score-refusal-evaluation", "--seed", "7", "--claim-count", "300"]
OUTPUT = "meaninggate-output"
RECORD = f"{OUTPUT}/refusal-evaluation-run-record.jsonl"
RESULTS = f"{OUTPUT}/refusal-evaluation-results.json"
RUN_DIRECTORY = f"{OUTPUT}/runs/{FIXED_IDENTIFIER}"
WAREHOUSE = f"meaninggate-warehouse/{FIXED_IDENTIFIER}.duckdb"


@pytest.fixture(scope="module")
def small(tmp_path_factory):
    return build_small_world(tmp_path_factory.mktemp("small-world"))


class StubAnswerer:
    """`C13`'s `answer`, refusing every question, stamped from its own header."""

    def __init__(self, arguments: dict) -> None:
        self._header = arguments["header"]
        self._callback = arguments.get("progress_callback")
        self._count = 0

    def answer(self, question: str):
        from meaninggate.harnesses.governed import GovernedRefusal

        self._count += 1
        identifier = f"{self._header.run_record_identifier}:governed:{self._count:02d}"
        return GovernedRefusal(
            governed_refusal_identifier=f"{identifier}:refusal",
            iteration_identifier=identifier,
            question=question,
            prose="CANNOT ANSWER: planted",
        )


def scoring_dependencies(small, directory: Path, **overrides):
    return stubbed_dependencies(
        small,
        directory,
        governed_harness=lambda **arguments: StubAnswerer(arguments),
        **overrides,
    )


def _plant(path: Path, text: str) -> tuple[bytes, int]:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="ascii")
    return path.read_bytes(), path.stat().st_mtime_ns


def flat(text: str) -> str:
    """Stdout with its wrapping undone, so a phrase is found across a line break."""
    return " ".join(text.split())


@pytest.mark.parametrize("case", ["record", "results", "run_directory", "neither"])
def test_nothing_under_the_output_root_is_overwritten(
    case: str, small, tmp_path: Path
) -> None:
    """R15 (`NFR4.5`, `BR12.5`): three refusals, and the proceeding case.

    Each refusal shows 0 transport invocations and the existing bytes and mtime
    unchanged. An existing results file with no record also creates no record.
    Control: with neither file present the scoring run proceeds and creates both.
    """
    factory = ModelClientFactory()
    planted = None
    if case == "record":
        planted = _plant(tmp_path / RECORD, '{"planted": "record"}\n')
    elif case == "results":
        planted = _plant(tmp_path / RESULTS, '{"planted": "results"}\n')
    elif case == "run_directory":
        (tmp_path / RUN_DIRECTORY).mkdir(parents=True)
    argv = [] if case == "run_directory" else SCORING
    captured = run_in_process(
        argv, scoring_dependencies(small, tmp_path, model_client=factory)
    )
    assert factory.transport.invocations == 0
    if case == "neither":
        assert captured.status == 0, captured.stdout[-2000:]
        assert (tmp_path / RECORD).is_file() and (tmp_path / RESULTS).is_file()
        return
    assert captured.status == 1
    target = {"record": RECORD, "results": RESULTS}.get(case)
    if target is not None:
        assert planted is not None
        assert (
            (tmp_path / target).read_bytes(),
            (tmp_path / target).stat().st_mtime_ns,
        ) == planted
    if case == "results":
        assert not (tmp_path / RECORD).exists(), "no record was created"
    if case == "run_directory":
        assert list((tmp_path / RUN_DIRECTORY).iterdir()) == []


def test_a_results_file_appearing_after_the_record_claim_is_refused(
    small, tmp_path: Path
) -> None:
    """R16 (`NFR4.5`, `D3`): the re-check after the claim, with nothing deleted.

    A stub stage creates the results file between the record claim and the
    re-check. The refusal is `scoring_results_exist`; the empty record this
    invocation claimed stays in place and is named; nothing is deleted; no call is
    made. Control: the same run with no file appearing proceeds past stage 2.
    """
    factory = ModelClientFactory()
    base = scoring_dependencies(small, tmp_path, model_client=factory)
    loader = base.warehouse

    def warehouse_that_plants_results(path: Path):
        (tmp_path / RESULTS).write_text('{"appeared": true}\n', encoding="ascii")
        return loader(path)

    import dataclasses

    captured = run_in_process(
        SCORING, dataclasses.replace(base, warehouse=warehouse_that_plants_results)
    )
    assert captured.status == 1
    assert "refusal-evaluation-results.json already exists" in flat(captured.stdout)
    assert "left in place" in flat(captured.stdout)
    assert RefusalKind.SCORING_RESULTS_EXIST.value.split("_")[0] == "scoring"
    assert (tmp_path / RECORD).stat().st_size == 0
    assert factory.transport.invocations == 0
    control = tmp_path / "control"
    control.mkdir()
    proceeding = run_in_process(SCORING, scoring_dependencies(small, control))
    assert proceeding.status == 0
    assert "[3/4] Governed harness" in proceeding.stdout


def test_warehouse_file_exists_fires_after_the_claims_and_leaves_them_exact(
    small, tmp_path: Path
) -> None:
    """R17 (`NFR9.9`, `NFR4.2`, `NFR9.5`, NFR-design review R-1).

    A pre-existing file sits at the claimed warehouse path. Scoring: exit 1 as
    could-not-start, the warehouse bytes unchanged, 0 calls, no results file; the
    record claimed at S1' exists, is 0 bytes, and is named on stdout; a second
    scoring invocation with a later clock is refused as `scoring_record_exists`,
    with 0 calls and the zero-byte record unchanged. Full and model-free runs: the
    listing afterwards holds exactly the run directory and its manifest, both named.
    Control: the same runs with no pre-existing warehouse file pass stage 2.
    """
    assert RefusalKind.WAREHOUSE_FILE_EXISTS.value == "warehouse_file_exists"
    scoring = tmp_path / "scoring"
    planted = _plant(scoring / WAREHOUSE, "planted warehouse")
    factory = ModelClientFactory()
    captured = run_in_process(
        SCORING, scoring_dependencies(small, scoring, model_client=factory)
    )
    assert captured.status == 1
    assert f"{FIXED_IDENTIFIER}.duckdb already exists" in flat(captured.stdout)
    assert (
        (scoring / WAREHOUSE).read_bytes(),
        (scoring / WAREHOUSE).stat().st_mtime_ns,
    ) == planted
    assert factory.transport.invocations == 0
    assert not (scoring / RESULTS).exists()
    record = scoring / RECORD
    assert record.is_file() and record.stat().st_size == 0
    assert "refusal-evaluation-run-record.jsonl" in captured.stdout
    again = run_in_process(
        SCORING,
        scoring_dependencies(
            small,
            scoring,
            model_client=factory,
            clock=FixedClock("2026-09-29T12:05:00Z"),
        ),
    )
    assert again.status == 1
    assert "already exists. It holds an earlier scoring run" in flat(again.stdout)
    assert factory.transport.invocations == 0
    assert record.stat().st_size == 0

    for argv, label in (([], "full"), (["--model-free"], "model-free")):
        directory = tmp_path / label
        _plant(directory / WAREHOUSE, "planted warehouse")
        refused = run_in_process(
            argv, stubbed_dependencies(small, directory, model_free=bool(argv))
        )
        assert refused.status == 1, label
        left = [p for p, _, _ in tree_listing(directory) if p.startswith(OUTPUT)]
        manifest = f"{RUN_DIRECTORY}/ground-truth-manifest.json"
        assert sorted(left) == sorted(
            [OUTPUT, f"{OUTPUT}/runs", RUN_DIRECTORY, manifest]
        ), label
        assert FIXED_IDENTIFIER in refused.stdout
        assert "ground-truth-manifest.json" in refused.stdout
    control = tmp_path / "control"
    control.mkdir()
    passing = run_in_process([], stubbed_dependencies(small, control))
    assert "[2/6] Building warehouse" in passing.stdout
    assert "rows" in passing.stdout.split("[2/6]")[1].splitlines()[0]


SIGINT_CHILD = """
import os
import signal
import sys

from meaninggate.runner.dependencies import RunnerDependencies
from meaninggate.runner.entry import run_command
from meaninggate.synthetic_data.warehouse import ClaimWarehouse


class InterruptingWarehouse(ClaimWarehouse):
    def load(self, world):
        os.kill(os.getpid(), signal.SIGINT)
        raise AssertionError("not reached: SIGINT raises KeyboardInterrupt first")


sys.exit(
    run_command(
        ["--model-free"],
        dependencies=RunnerDependencies(warehouse=InterruptingWarehouse),
        claim_count_for_tests=300,
    )
)
"""


def _warehouse_leftovers(directory: Path) -> list[str]:
    root = directory / "meaninggate-warehouse"
    return sorted(p.name for p in root.iterdir()) if root.exists() else []


def test_the_warehouse_never_outlives_its_invocation(small, tmp_path: Path) -> None:
    """R18 (`NFR9.9`): neither the file nor its `.wal` survives any exit path.

    A typed error in a stub stage; `SIGINT` from a stub stage, in a child, which
    exits 1; and a normal stubbed run. Control: a copy of `claimed_warehouse` with
    its `finally` removed, put through the same assertion, leaves the file.
    """
    from meaninggate.synthetic_data.manifest import ManifestError

    typed = tmp_path / "typed"
    typed.mkdir()

    def failing_gate():
        raise ManifestError("planted typed stop")

    stopped = run_in_process([], stubbed_dependencies(small, typed, gate=failing_gate))
    assert stopped.status == 1
    assert _warehouse_leftovers(typed) == []

    interrupted = tmp_path / "interrupted"
    interrupted.mkdir()
    completed = run_child(
        python_argv("-c", SIGINT_CHILD),
        cwd=interrupted,
        environment=guarded_environment(tmp_path / "guard"),
    )
    assert completed.returncode == 1, completed.stdout[-1500:]
    assert completed.stderr == b""
    assert _warehouse_leftovers(interrupted) == []

    normal = tmp_path / "normal"
    normal.mkdir()
    assert run_in_process([], stubbed_dependencies(small, normal)).status in (0, 2)
    assert _warehouse_leftovers(normal) == []

    source = textwrap.dedent(inspect.getsource(output_layout.claimed_warehouse))
    broken = source.replace(
        "    try:\n        yield path\n    finally:\n",
        "    yield path\n    if False:\n",
    )
    assert broken != source
    namespace = dict(vars(output_layout))
    exec(compile(broken, "<claimed_warehouse without its finally>", "exec"), namespace)
    leaking = tmp_path / "leaking" / "meaninggate-warehouse" / "x.duckdb"
    with pytest.raises(ManifestError):
        with namespace["claimed_warehouse"](leaking):
            raise ManifestError("planted")
    assert _warehouse_leftovers(tmp_path / "leaking") == ["x.duckdb"]


def _check_ignore(repository: Path, relative: str) -> bool:
    return (
        run_git(repository, "check-ignore", "--no-index", "-q", relative).returncode
        == 0
    )


def test_output_stays_visible_to_git_and_the_warehouse_stays_ignored(
    tmp_path: Path,
) -> None:
    """R19 (`NFR12.1`, `BR12.2`, `D7`): in a scratch repository, never the real one.

    A byte copy of `.gitignore`: every output path is visible, and the warehouse and
    its `.wal` are ignored. The warehouse result is the control: it shows the probe
    detects ignoring.
    """
    if shutil.which("git") is None:
        pytest.skip("git is not installed; R19 needs it")
    repository = tmp_path / "scratch"
    repository.mkdir()
    shutil.copyfile(REPO_ROOT / ".gitignore", repository / ".gitignore")
    assert run_git(repository, "init", "-q").returncode == 0
    for visible in (
        f"{RUN_DIRECTORY}/ground-truth-manifest.json",
        f"{RUN_DIRECTORY}/run-record.jsonl",
        RECORD,
        RESULTS,
    ):
        assert not _check_ignore(repository, visible), visible
    assert _check_ignore(repository, WAREHOUSE)
    assert _check_ignore(repository, WAREHOUSE + ".wal")


def test_the_only_deletion_is_the_claimed_warehouse() -> None:
    """R20 (`BR12.5`, `NFR9.9`): every deletion in the runner is the claimed file.

    Controls: a planted `path.unlink()`, and a planted `shutil.rmtree(root)`, in a
    scratch module, are each flagged.
    """
    modules = runner_modules()
    assert any("claimed_warehouse" in m.source for m in modules), "non-vacuity"
    for module in modules:
        assert deletions_outside_the_claim(module.source) == [], module.relative_path
    assert deletions_outside_the_claim("def f(path):\n    path.unlink()\n")
    assert deletions_outside_the_claim(
        "import shutil\ndef f(root):\n    shutil.rmtree(root)\n"
    )
