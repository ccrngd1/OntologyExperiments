"""Checks R53-R64, R66 and R73-R76: structural confinement and run independence.

Written last, as the cross-cutting suite (team Testing Posture, scope item 6). Every
scan goes through `_scan.py`, which is built on U8's walker, and every scan has a
planted control fed as SOURCE TEXT through the same function as the real tree. Each
control is planted three times: at module level, in a function body, and in the
`else` of an `if TYPE_CHECKING:`, which is runtime code the guard does not hide.
"""

from __future__ import annotations

import ast
import json
from collections.abc import Callable
from pathlib import Path

from tests.runner._guard import (
    REPO_ROOT,
    guarded_environment,
    pytest_argv,
    python_argv,
    read_report,
    run_child,
)
from tests.runner._scan import (
    bound_term_literals,
    broad_handlers,
    client_constructions,
    composer_import_violations,
    count_literals,
    eager_submodule_imports,
    entry_module_extras,
    file_reads,
    literal_all_and_exports,
    runner_modules,
    scanned_module,
    second_neutralisers,
    sql_problems,
    statistic_computations,
)
from tests.verification.test_structure import unknown_origins

MODULES = runner_modules()
RUNNER_TESTS = sorted((REPO_ROOT / "tests" / "runner").glob("*.py"))


def in_function(body: str) -> str:
    indented = "".join(f"    {line}\n" for line in body.splitlines())
    return f"def planted(path, store, records, c, q, cfg, text, root):\n{indented}"


def in_type_checking_else(body: str) -> str:
    indented = "".join(f"    {line}\n" for line in body.splitlines())
    return (
        "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    pass\nelse:\n"
        + indented
    )


def planted_three_ways(body: str, prelude: str = "") -> tuple[str, str, str]:
    """One violation at module level, in a function, and in a TYPE_CHECKING else."""
    return (
        prelude + body + "\n",
        prelude + in_function(body),
        prelude + in_type_checking_else(body),
    )


def assert_scan_bites(
    scan: Callable[[str], list], body: str, prelude: str = ""
) -> None:
    for planted in planted_three_ways(body, prelude):
        assert scan(planted), planted


def test_the_runner_reads_no_file() -> None:
    """R53 (`NFR6.4`): no read of any file, no listing, no pickle, no cache.

    Also the non-vacuity of every scan in this module: the scope holds the 33
    runtime modules, the entry modules among them.
    """
    names = {m.module_name for m in MODULES}
    assert {"meaninggate.runner.entry", "meaninggate.runner.composer.text"} <= names
    assert {"meaninggate.__main__", "meaninggate.six_definitions"} <= names
    assert len(MODULES) == 33
    for module in MODULES:
        assert file_reads(module.source) == [], module.relative_path
    assert_scan_bites(file_reads, "store.read()")
    assert_scan_bites(
        file_reads,
        'Path("meaninggate-output/runs").iterdir()',
        "from pathlib import Path\n",
    )
    assert_scan_bites(file_reads, "open(path)")
    assert_scan_bites(file_reads, "import pickle")
    assert not file_reads('path.open("x").close()\n')
    assert_scan_bites(file_reads, "os.open(path, os.O_RDONLY)", "import os\n")
    assert not file_reads("import os\nos.open(os.devnull, os.O_WRONLY)\n")


def test_the_runner_holds_no_sql_and_imports_no_driver() -> None:
    """R54 (`BR2.12`): U8's `sql_sites` finds nothing, and no runtime `duckdb`."""
    for module in MODULES:
        assert sql_problems(module.source) == [], module.relative_path
    assert_scan_bites(sql_problems, "c.execute(q)")
    assert_scan_bites(sql_problems, "import duckdb")


def test_one_client_constructor() -> None:
    """R55 (`BR2.3`, `BR15.4`): no `ModelClient(`, adapter or boto3 in the runner."""
    for module in MODULES:
        assert client_constructions(module.source) == [], module.relative_path
    assert_scan_bites(client_constructions, "ModelClient(cfg)")
    assert_scan_bites(client_constructions, "BedrockConverseTransport(cfg, c)")
    assert_scan_bites(client_constructions, "import boto3")


def test_exactly_one_broad_handler_in_entry() -> None:
    """R56 (`NFR3.3`, `BR10.2`): one hit, in `entry.py`; a planted second makes two."""
    hits = [
        (module.relative_path, line)
        for module in MODULES
        for line in broad_handlers(module.source)
    ]
    assert [path for path, _ in hits] == ["meaninggate/runner/entry.py"]
    planted = "try:\n    pass\nexcept Exception:\n    pass"
    for source in planted_three_ways(planted):
        more = hits + [("planted.py", line) for line in broad_handlers(source)]
        assert len(more) == 2, source


def test_the_runner_computes_no_statistic() -> None:
    """R57 (`NFR5.1`, `BR6.7`): no max, min, sum, statistics.*, or record division."""
    for module in MODULES:
        assert statistic_computations(module.source) == [], module.relative_path
    assert_scan_bites(statistic_computations, "max(r.numerator for r in records)")
    assert_scan_bites(statistic_computations, "q = records[0].numerator / 2")
    assert_scan_bites(statistic_computations, "import statistics\nstatistics.median(q)")


def test_no_count_literal_in_a_count_role() -> None:
    """R58 (`NFR6.1`, `NFR1.1`): no 23, 20 or 3 as a count, no literal claim count."""
    for module in MODULES:
        assert count_literals(module.source) == [], module.relative_path
    assert_scan_bites(count_literals, "f(expected_model_call_count=23)")
    assert_scan_bites(count_literals, "total = governed + 20")
    assert_scan_bites(count_literals, "g(claim_count=300)")
    assert not count_literals("f(indent=3)\n")


def test_no_bound_governed_term_literal() -> None:
    """R59 (`NFR3.1`): seed 7's bound identifiers, taken at test time, never typed."""
    from meaninggate.harnesses.governed import (
        GovernedCohort,
        GovernedPolicyTopic,
        bind_governed_terms,
    )
    from meaninggate.synthetic_data.generator import SyntheticWorldGenerator
    from meaninggate.synthetic_data.records import GenerationRequest

    world, _ = SyntheticWorldGenerator().generate(GenerationRequest(7, 300))
    bindings = bind_governed_terms(world)
    terms = (
        bindings.cohort_identifier(GovernedCohort.ADVANCED_IMAGING_NOTIFICATION_COHORT),
        bindings.policy_identifier(
            GovernedPolicyTopic.ADVANCED_IMAGING_PRIOR_NOTIFICATION
        ),
    )
    for module in MODULES:
        assert bound_term_literals(module.source, terms) == [], module.relative_path
    for term in terms:
        assert_scan_bites(lambda s: bound_term_literals(s, terms), f"x = {term!r}")


def test_the_composer_imports_only_the_vocabulary_and_itself() -> None:
    """R60 (`BR2.11`): no harness, verifier, semantic layer or ontology import."""
    composer = [
        m for m in MODULES if m.module_name.startswith("meaninggate.runner.composer")
    ]
    assert len(composer) == 12
    for module in composer:
        assert composer_import_violations(module) == [], module.relative_path
    for source in planted_three_ways("from meaninggate.harnesses import present"):
        planted = scanned_module("meaninggate/runner/composer/planted.py", source)
        assert composer_import_violations(planted) == ["meaninggate.harnesses"]


def test_one_neutraliser() -> None:
    """R61 (`SD8`, `BR13.1`): no `neutralise`, `.encode("ascii"` or `unicodedata`."""
    for module in MODULES:
        assert second_neutralisers(module.source) == [], module.relative_path
    assert_scan_bites(second_neutralisers, 'text.encode("ascii", "replace")')
    assert_scan_bites(second_neutralisers, "neutralise(text)")
    assert_scan_bites(second_neutralisers, "import unicodedata")


def test_every_runner_import_has_a_known_origin() -> None:
    """R62 (`NFR11.1`): the runner and its tests import only known origins."""
    from tests.verification._static_scan import module_name_for

    suite = [
        scanned_module(
            path.relative_to(REPO_ROOT).as_posix(), path.read_text(encoding="utf-8")
        )
        for path in RUNNER_TESTS
    ]
    assert len(suite) >= 19
    for module in (*MODULES, *suite):
        assert unknown_origins(module.source, module.module_name) == [], (
            module.relative_path
        )
    assert module_name_for("tests/runner/_scan.py")[0] == "tests.runner._scan"
    for source in planted_three_ways("import requests"):
        assert unknown_origins(source, "x") == ["requests"]


IMPORT_PURITY_PROBE = """
import datetime
import importlib
import json
import os
import socket
import sys
import time


def refuse(*args, **kwargs):
    raise RuntimeError("MEANINGGATE-IMPORT-SIDE-EFFECT")


class _RefusingDatetime(datetime.datetime):
    @classmethod
    def now(cls, tz=None):
        refuse()


socket.socket.connect = refuse
socket.create_connection = refuse
time.time = refuse
datetime.datetime = _RefusingDatetime
import meaninggate.foundations.model_client as model_client

model_client.ModelClient.__init__ = refuse
failures = []
for name in sys.argv[1:]:
    try:
        importlib.import_module(name)
    except BaseException as error:  # the probe itself reports every failure
        failures.append(f"{name}: {type(error).__name__}: {error}")
print(json.dumps({"failures": failures, "files": sorted(os.listdir("."))}))
"""


def test_importing_the_entry_points_has_no_side_effect(tmp_path: Path) -> None:
    """R63 (`NFR13.3`, `BR2.13`): importing the three entry points does nothing.

    A fresh `-B` interpreter, in an empty directory, with sockets, `ModelClient`
    construction and the clock refused, imports `meaninggate.runner`,
    `meaninggate.six_definitions` and `meaninggate.__main__`: nothing raises, nothing
    is printed, and no file appears. Control: a scratch module that calls `main()`
    at import is caught by the same probe.
    """
    work = tmp_path / "work"
    work.mkdir()
    environment = guarded_environment(tmp_path / "guard")
    names = [
        "meaninggate.runner",
        "meaninggate.six_definitions",
        "meaninggate.__main__",
    ]
    completed = run_child(
        python_argv("-c", IMPORT_PURITY_PROBE, *names),
        cwd=work,
        environment=environment,
    )
    assert completed.returncode == 0, completed.stderr
    assert completed.stderr == b""
    assert json.loads(completed.stdout) == {"failures": [], "files": []}

    scratch = tmp_path / "scratch"
    scratch.mkdir()
    (scratch / "calls_main_at_import.py").write_text(
        "from meaninggate.runner import main\nmain([])\n", encoding="ascii"
    )
    planted_environment = dict(environment)
    planted_environment["PYTHONPATH"] = f"{scratch}:{environment['PYTHONPATH']}"
    caught = run_child(
        python_argv("-c", IMPORT_PURITY_PROBE, "calls_main_at_import"),
        cwd=work,
        environment=planted_environment,
    )
    lines = caught.stdout.decode("ascii").strip().splitlines()
    report = json.loads(lines[-1])
    assert report["failures"] or len(lines) > 1, "a main() at import is caught"


def test_the_entry_modules_hold_only_their_call() -> None:
    """R64 (`NFR13.3`): beyond imports, one statement, the guarded call."""
    for name in ("__main__.py", "six_definitions.py"):
        source = (REPO_ROOT / "meaninggate" / name).read_text(encoding="utf-8")
        assert entry_module_extras(source) == [], name
    base = (REPO_ROOT / "meaninggate" / "__main__.py").read_text(encoding="utf-8")
    assert entry_module_extras(base + "\nprint('started')\n")
    assert entry_module_extras(base.replace("raise SystemExit(main())", "main()"))


LAZY_PROBE = """
import importlib
import json
import sys

name = sys.argv[1]
importlib.import_module(name)
print(json.dumps(sorted(m for m in sys.modules if m.startswith(name + "."))))
"""


def test_the_lazy_public_surfaces(tmp_path: Path) -> None:
    """R66 (`SD9`): literal `__all__` equal to the mapping; no submodule at import.

    Control: a planted eager `from .entry import main` is detected by the same scan.
    """
    environment = guarded_environment(tmp_path / "guard")
    for package in ("meaninggate.runner", "meaninggate.runner.composer"):
        (module,) = (m for m in MODULES if m.module_name == package)
        exported, mapping = literal_all_and_exports(module)
        assert exported and sorted(exported) == sorted(mapping), package
        assert eager_submodule_imports(module) == [], package
        completed = run_child(
            python_argv("-c", LAZY_PROBE, package),
            cwd=tmp_path,
            environment=environment,
        )
        assert completed.returncode == 0, completed.stderr
        assert json.loads(completed.stdout) == [], package
    (runner,) = (m for m in MODULES if m.module_name == "meaninggate.runner")
    planted = scanned_module(
        runner.relative_path, runner.source + "\nfrom .entry import main\n"
    )
    assert eager_submodule_imports(planted) == ["from .entry import main"]


GUARD_CONTROL_SOCKET = """
import socket
try:
    socket.create_connection(("192.0.2.1", 443), timeout=1)
except OSError:
    pass
"""
GUARD_CONTROL_CLIENT = """
from meaninggate.foundations.model_client import (
    ModelClient,
    ModelInvocationConfiguration,
)
try:
    ModelClient(ModelInvocationConfiguration("c", "m", "0.7", "us-east-1", 1))
except RuntimeError:
    pass
"""


def test_the_guard_records_what_it_refuses(tmp_path: Path) -> None:
    """R73 (`NFR8.1`): the control for every empty guard report in this suite.

    A connect swallowed inside `try: ... except OSError: pass` is still recorded,
    and so is a `ModelClient` construction. A guard that only raised would miss
    the first, which is exactly how botocore swallows a metadata probe.
    """
    for label, script, expected in (
        ("socket", GUARD_CONTROL_SOCKET, "connects"),
        ("client", GUARD_CONTROL_CLIENT, "constructions"),
    ):
        environment = guarded_environment(tmp_path / label)
        completed = run_child(
            python_argv("-c", script), cwd=tmp_path, environment=environment
        )
        assert completed.returncode == 0, completed.stderr
        report = read_report(environment)
        assert getattr(report, expected), (label, report)


def _collected(tmp_path: Path, *options: str) -> set[str]:
    completed = run_child(
        pytest_argv(tmp_path / "basetemp", "--collect-only", "-q", *options),
        cwd=tmp_path,
        environment=guarded_environment(tmp_path / "guard"),
        timeout=300,
    )
    assert completed.returncode == 0, completed.stdout[-2000:]
    return {
        line.split("[", 1)[0]
        for line in completed.stdout.decode("ascii").splitlines()
        if "::" in line
    }


def test_check_61s_child_deselects_exactly_the_default_world_module(
    tmp_path: Path,
) -> None:
    """R74 (`NFR9.8`, `BR15.1`): U6's literal removes this module and nothing else.

    Control: the same collection without those arguments lists the module.
    """
    from tests.harnesses.test_determinism import CHECK_61_DESELECTED

    full = _collected(
        tmp_path / "full",
        "-c",
        str(REPO_ROOT / "pyproject.toml"),
        "--rootdir",
        str(REPO_ROOT),
        str(REPO_ROOT / "tests" / "runner"),
    )
    deselect = [part for node in CHECK_61_DESELECTED for part in ("--deselect", node)]
    child = _collected(
        tmp_path / "child",
        "-c",
        str(REPO_ROOT / "pyproject.toml"),
        "--rootdir",
        str(REPO_ROOT),
        *deselect,
        str(REPO_ROOT / "tests" / "runner"),
    )
    default_world = {n for n in full if "test_default_world.py" in n}
    assert default_world, "the control: without the arguments, the module is listed"
    assert child == full - default_world


def test_no_runner_test_makes_an_unmarked_live_call(tmp_path: Path) -> None:
    """R75 (`NFR8.4`, `BR15.7`): the live checks absent by default, present if asked."""
    config = ("-c", str(REPO_ROOT / "pyproject.toml"), "--rootdir", str(REPO_ROOT))
    default = _collected(
        tmp_path / "default", *config, str(REPO_ROOT / "tests" / "runner")
    )
    live = _collected(
        tmp_path / "live",
        *config,
        "-m",
        "live_model",
        str(REPO_ROOT / "tests" / "runner"),
    )
    live_tests = {
        "tests/runner/test_live.py::test_live_full_run_states_twenty_three_calls_and_completes_its_record",
        "tests/runner/test_live.py::test_live_scoring_run_prints_one_line_per_question_and_writes_no_float",
    }
    assert not live_tests & default
    assert live == live_tests
    assert default != live


def child_call_problems(source: str) -> list[str]:
    """`R76`'s scan: children built by `_guard.py`, never in the repository root."""
    problems = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call):
            continue
        name = ast.unparse(node.func)
        if name.split(".")[0] == "subprocess" and name.split(".")[-1] in {
            "run",
            "Popen",
            "call",
            "check_call",
            "check_output",
        }:
            problems.append(f"line {node.lineno}: {name} outside _guard.py")
        if name in {"run_child", "start_child"}:
            argv = node.args[0] if node.args else None
            if not (
                isinstance(argv, ast.Call)
                and ast.unparse(argv.func) in {"python_argv", "pytest_argv"}
            ) and not isinstance(argv, ast.Name):
                problems.append(f"line {node.lineno}: an argument list not built here")
            if isinstance(argv, ast.List):
                problems.append(f"line {node.lineno}: a literal argument list")
            keywords = {k.arg: k.value for k in node.keywords}
            cwd = keywords.get("cwd")
            if cwd is None:
                problems.append(f"line {node.lineno}: no cwd")
            elif "REPO_ROOT" in ast.unparse(cwd):
                problems.append(f"line {node.lineno}: cwd is under the repository root")
            if "environment" not in keywords:
                problems.append(f"line {node.lineno}: no guarded environment")
    return problems


def test_every_child_is_cache_free_and_isolated_by_directory() -> None:
    """R76 (`NFR13.1`, `NFR13.2`): every child goes through `_guard.py`.

    `_guard.py` builds every argument list with `-B` (and, for pytest, the cache
    provider off and a `--basetemp`), refuses the repository root as a working
    directory, and builds every environment from nothing. Controls: a planted
    argument list without `-B`, and a planted `cwd=REPO_ROOT`, are each flagged.
    """
    for path in RUNNER_TESTS:
        if path.name == "_guard.py":
            continue
        assert child_call_problems(path.read_text(encoding="utf-8")) == [], path.name
    guard = (REPO_ROOT / "tests" / "runner" / "_guard.py").read_text(encoding="utf-8")
    assert '[sys.executable, "-B", *arguments]' in guard
    assert '"no:cacheprovider"' in guard and '"--basetemp"' in guard
    assert "a child never runs in the repository root" in guard
    no_b = 'run_child([sys.executable, "-c", "pass"], cwd=tmp_path, environment=e)\n'
    assert child_call_problems(no_b)
    root = 'run_child(python_argv("-c", "pass"), cwd=REPO_ROOT, environment=e)\n'
    assert child_call_problems(root)
    direct = 'subprocess.run([sys.executable, "-B"], cwd=tmp_path)\n'
    assert child_call_problems(direct)
