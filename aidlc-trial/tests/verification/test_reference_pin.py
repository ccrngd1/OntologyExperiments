"""Checks V1-V9: the reference pin (`SD1`), landed in commit 1.

The reference script is the one file in this repository whose output is the
evidence this project cites, and a line-count draw near its top advances the shared
seeded stream for every claim. So it is pinned by the digest of its stdout before
anything is allowed to touch it, and history must show the pin preceding every
modification (`AC9.5.1`).

Three rules hold throughout this module:

- The script is only ever RUN, as a subprocess by path, in a fresh interpreter under
  `-I -B` (`D4`). It is never imported: it seeds the global generator at import.
- A perturbation is applied to a COPY under `tmp_path`, never to the file.
- Git is only ever READ, through `tests/verification/_git.py`. Write verbs run only
  inside scratch repositories under `tmp_path`.

V1-V5 were written before `reference_output.py`, because the expected values already
existed: the measured digest, the six printed rates and denominators, and U3's own
spelling of the same figures (`team.md`, custom ordering).
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import tokenize
import tomllib
from dataclasses import dataclass, replace
from decimal import ROUND_HALF_EVEN, Decimal
from fractions import Fraction
from io import StringIO
from pathlib import Path

import pytest

from meaninggate.synthetic_data import parameters
from meaninggate.verification.reference_output import (
    PINNED_REFERENCE_OUTPUT,
    PinnedReferenceOutput,
)
from tests.verification._children import python_argv, run_child
from tests.verification._git import (
    PLUMBING_VERBS,
    THROWAWAY_EMAIL,
    THROWAWAY_NAME,
    GitReader,
    GitRefused,
    ScratchRepositoryBuilder,
    find_git,
)
from tests.verification._static_scan import (
    iter_modules,
    reference_mentions,
    subprocess_call_sites,
)

REPO_ROOT = Path(__file__).resolve().parents[2]

# D4: the pin's one exception to the inherited child environment. `-I` ignores every
# PYTHON* variable and the user site directory, so nothing ambient can reach stderr.
REFERENCE_TIMEOUT_SECONDS = 60


# --- helpers: the resolver, the run, and the stdout parse ---------------------------


class ReferencePathAmbiguous(AssertionError):
    """Not exactly one of the two recorded reference paths exists (`NFR9.5`)."""


def resolve_reference_path(
    root: Path, pinned: PinnedReferenceOutput = PINNED_REFERENCE_OUTPUT
) -> Path:
    """Return the one existing path of the pin's two, under `root`.

    Both present means the byte-identical move was half done; neither present means
    the reference has been lost. Each is a failure, never a choice.
    """
    candidates = [root / pinned.pre_rename_path, root / pinned.post_rename_path]
    existing = [path for path in candidates if path.is_file()]
    if len(existing) != 1:
        names = ", ".join(str(path.relative_to(root)) for path in existing) or "none"
        raise ReferencePathAmbiguous(
            f"expected exactly one reference path under {root}, found: {names}"
        )
    return existing[0]


def run_reference(path: Path, working_directory: Path) -> subprocess.CompletedProcess:
    """Run the script by path in a fresh interpreter, capturing raw bytes (`D4`)."""
    return subprocess.run(
        [sys.executable, "-I", "-B", str(path)],
        cwd=working_directory,
        capture_output=True,
        timeout=REFERENCE_TIMEOUT_SECONDS,
        check=False,
    )


def stdout_sha256(stdout: bytes) -> str:
    return hashlib.sha256(stdout).hexdigest()


def parse_reference_rows(stdout: bytes) -> list[tuple[str, int]]:
    """The six definition rows, as (rate as printed, denominator) in printed order.

    A row is a line whose first token is `<n>.` for n in 1..6. Its last two tokens are
    the rate with a trailing `%` and the denominator with thousands separators.
    """
    rows: list[tuple[str, int]] = []
    for line in stdout.decode("ascii").splitlines():
        tokens = line.split()
        if not tokens or tokens[0] not in {f"{n}." for n in range(1, 7)}:
            continue
        rate_token, denominator_token = tokens[-2], tokens[-1]
        assert rate_token.endswith("%"), f"unexpected rate token in {line!r}"
        rows.append((rate_token[:-1], int(denominator_token.replace(",", ""))))
    return rows


def parse_printed_spread(stdout: bytes) -> str:
    """The `(3.4x)` figure on the SPREAD line, without its parentheses and `x`."""
    for line in stdout.decode("ascii").splitlines():
        if line.startswith("SPREAD:"):
            for token in line.split():
                if token.startswith("(") and token.endswith("x)"):
                    return token[1:-2]
    raise AssertionError("no SPREAD line with a ratio in the reference stdout")


def spread_ratio_to_two_places(highest: str, lowest: str) -> str:
    """25.7 over 7.6 in exact arithmetic, rounded half-even to two places (`D5`)."""
    ratio = Fraction(Decimal(highest)) / Fraction(Decimal(lowest))
    exact = Decimal(ratio.numerator) / Decimal(ratio.denominator)
    return str(exact.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN))


def pinned_figure_disagreements(
    printed_rows: list[tuple[str, int]], pinned: PinnedReferenceOutput
) -> list[str]:
    """Each place the printed figures and the pinned constants differ.

    This is the one comparison function `V4` uses, both on the real constants and on
    its mutated copy, so the control exercises the same code as the check.
    """
    problems: list[str] = []
    if len(printed_rows) != len(pinned.committed_rates):
        problems.append(
            f"row count: printed {len(printed_rows)}, "
            f"pinned {len(pinned.committed_rates)}"
        )
    for position, (printed, name_and_rate, denominator) in enumerate(
        zip(
            printed_rows,
            pinned.committed_rates,
            pinned.committed_denominators,
            strict=False,
        ),
        start=1,
    ):
        printed_rate, printed_denominator = printed
        name, rate = name_and_rate
        if Decimal(printed_rate) != Decimal(rate):
            problems.append(f"row {position} {name}: rate {printed_rate} != {rate}")
        if printed_denominator != denominator:
            problems.append(
                f"row {position} {name}: denominator "
                f"{printed_denominator} != {denominator}"
            )
    return problems


def name_keyed_rate_disagreements(
    pinned_rates: tuple[tuple[str, str], ...],
    synthetic_data_rates: tuple[tuple[str, float], ...],
) -> list[str]:
    """Definition names whose two spellings of the reference rate disagree (`V5`).

    Keyed by name, never by position, so a swap of two names is caught and both names
    are reported. Each float is compared exactly through its shortest `repr`.
    """
    pinned = dict(pinned_rates)
    synthetic = dict(synthetic_data_rates)
    problems = sorted(set(pinned) ^ set(synthetic))
    for name in sorted(set(pinned) & set(synthetic)):
        if Decimal(repr(synthetic[name])) != Decimal(pinned[name]):
            problems.append(name)
    return sorted(set(problems))


# --- V1-V5: written first, against figures that already existed ----------------------


def test_reference_stdout_digest_equals_the_pin(tmp_path: Path) -> None:
    """V1 (`BR8.1`): the script's stdout, byte for byte, is the pinned output."""
    path = resolve_reference_path(REPO_ROOT)
    completed = run_reference(path, tmp_path)
    assert completed.returncode == 0, completed.stderr
    assert completed.stderr == b""
    assert stdout_sha256(completed.stdout) == PINNED_REFERENCE_OUTPUT.stdout_sha256


def _move_line_count_draw_below_rejection_branch(source: str) -> str:
    """Relocate `n_lines = random.choices(...)` below the front-end rejection `if`.

    Both statements are located by syntax, never by line number: the assignment whose
    value calls `random.choices`, and the `if` in the same loop body whose branch ends
    in `continue`.
    """
    tree = ast.parse(source)
    for loop in ast.walk(tree):
        if not isinstance(loop, ast.For):
            continue
        draw = next(
            (
                statement
                for statement in loop.body
                if isinstance(statement, ast.Assign)
                and _calls_global_random(statement.value, "choices")
            ),
            None,
        )
        rejection = next(
            (
                statement
                for statement in loop.body
                if isinstance(statement, ast.If)
                and isinstance(statement.body[-1], ast.Continue)
            ),
            None,
        )
        if draw is None or rejection is None:
            continue
        assert draw.end_lineno is not None and rejection.end_lineno is not None
        lines = source.splitlines(keepends=True)
        draw_lines = lines[draw.lineno - 1 : draw.end_lineno]
        after_rejection = rejection.end_lineno
        perturbed = (
            lines[: draw.lineno - 1]
            + lines[draw.end_lineno : after_rejection]
            + draw_lines
            + lines[after_rejection:]
        )
        return "".join(perturbed)
    raise AssertionError("the line-count draw or the rejection branch was not found")


def _calls_global_random(node: ast.AST, attribute: str) -> bool:
    """Whether `node` contains a call to `random.<attribute>` on the global module."""
    return any(
        isinstance(inner, ast.Call)
        and isinstance(inner.func, ast.Attribute)
        and inner.func.attr == attribute
        and isinstance(inner.func.value, ast.Name)
        and inner.func.value.id == "random"
        for inner in ast.walk(node)
    )


def test_a_perturbed_copy_changes_the_digest(tmp_path: Path) -> None:
    """V2 (`BR8.8`): the control for V1. Moving the draw moves the digest.

    The perturbation is applied to a copy in `tmp_path`; the file itself is asserted
    byte-unchanged afterwards.
    """
    path = resolve_reference_path(REPO_ROOT)
    original_bytes = path.read_bytes()
    copy = tmp_path / "perturbed_copy.py"
    copy.write_text(
        _move_line_count_draw_below_rejection_branch(original_bytes.decode("utf-8")),
        encoding="utf-8",
    )
    assert copy.read_bytes() != original_bytes, "the perturbation changed nothing"

    completed = run_reference(copy, tmp_path)
    assert completed.returncode == 0, completed.stderr
    assert completed.stderr == b""
    assert stdout_sha256(completed.stdout) != PINNED_REFERENCE_OUTPUT.stdout_sha256
    assert path.read_bytes() == original_bytes, "the reference itself was touched"


@pytest.mark.parametrize("tree", ["real_tree", "both_present", "neither_present"])
def test_exactly_one_reference_path_exists(tree: str, tmp_path: Path) -> None:
    """V3 (`NFR9.5`): exactly one of the two recorded paths exists."""
    pinned = PINNED_REFERENCE_OUTPUT
    if tree == "real_tree":
        found = resolve_reference_path(REPO_ROOT)
        assert found in {
            REPO_ROOT / pinned.pre_rename_path,
            REPO_ROOT / pinned.post_rename_path,
        }
        return

    scratch = tmp_path / "scratch-root"
    scratch.mkdir()
    if tree == "both_present":
        for relative in (pinned.pre_rename_path, pinned.post_rename_path):
            target = scratch / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("# scratch stand-in\n", encoding="ascii")
    with pytest.raises(ReferencePathAmbiguous):
        resolve_reference_path(scratch)


def test_pinned_constants_are_proved_from_stdout(tmp_path: Path) -> None:
    """V4 (`BR8.3`): the literal constants are what the script actually prints.

    Control, inline: the same comparison function refuses a copy of the constants with
    one 4745 denominator changed to 4746.
    """
    pinned = PINNED_REFERENCE_OUTPUT
    completed = run_reference(resolve_reference_path(REPO_ROOT), tmp_path)
    assert completed.returncode == 0, completed.stderr
    printed_rows = parse_reference_rows(completed.stdout)

    assert pinned_figure_disagreements(printed_rows, pinned) == []

    printed_rates = [rate for rate, _ in printed_rows]
    assert [Decimal(rate) for rate in printed_rates] == sorted(
        (Decimal(rate) for rate in printed_rates), reverse=True
    ), "the printed rates are not in descending order"
    assert tuple(name for name, _ in pinned.committed_rates) == (
        pinned.descending_ordering
    )

    highest, lowest = printed_rates[0], printed_rates[-1]
    assert spread_ratio_to_two_places(highest, lowest) == pinned.spread_ratio == "3.38"
    ratio = Fraction(Decimal(highest)) / Fraction(Decimal(lowest))
    one_place = (Decimal(ratio.numerator) / Decimal(ratio.denominator)).quantize(
        Decimal("0.1"), rounding=ROUND_HALF_EVEN
    )
    assert parse_printed_spread(completed.stdout) == str(one_place)

    denominators = list(pinned.committed_denominators)
    mutated_position = denominators.index(4745)
    denominators[mutated_position] = 4746
    mutated = replace(pinned, committed_denominators=tuple(denominators))
    refused = pinned_figure_disagreements(printed_rows, mutated)
    assert refused == [
        f"row {mutated_position + 1} "
        f"{pinned.committed_rates[mutated_position][0]}: denominator 4745 != 4746"
    ]


def test_pinned_constants_agree_with_synthetic_data_by_name() -> None:
    """V5 (`BR8.3`): U3's independent spelling of the figures agrees, by name.

    Control, inline: a scratch copy of U3's mapping with two names swapped fails,
    naming both.
    """
    pinned = PINNED_REFERENCE_OUTPUT
    assert (
        name_keyed_rate_disagreements(
            pinned.committed_rates, parameters.REFERENCE_RATES
        )
        == []
    )
    assert tuple(Decimal(repr(edge)) for edge in parameters.SPREAD_RATIO_BAND) == tuple(
        Decimal(edge) for edge in pinned.spread_ratio_band
    )

    swapped = list(parameters.REFERENCE_RATES)
    (first_name, first_rate), (second_name, second_rate) = swapped[0], swapped[1]
    swapped[0], swapped[1] = (second_name, first_rate), (first_name, second_rate)
    assert name_keyed_rate_disagreements(pinned.committed_rates, tuple(swapped)) == (
        sorted([first_name, second_name])
    )


# --- V6: never imported -------------------------------------------------------------

PLANTED_REFERENCE_IMPORTS: tuple[str, ...] = (
    "import six_denial_rates\n",
    "from meaninggate.verification import reference_six_denial_rates\n",
    'import importlib\nimportlib.import_module("six-denial-rates")\n',
    'import runpy\nrunpy.run_path("six-denial-rates.py")\n',
)

# Run in a fresh interpreter: import the unit's package, then report which modules
# are loaded, and every loaded module whose file is one of the two reference paths.
REFERENCE_IMPORT_PROBE = """
import json
import sys
from pathlib import Path

import meaninggate.verification

root = Path(sys.argv[1]).resolve()
reference_files = {(root / relative).resolve() for relative in sys.argv[2:]}
loaded_from_reference = sorted(
    name
    for name, module in list(sys.modules.items())
    if getattr(module, "__file__", None)
    and Path(module.__file__).resolve() in reference_files
)
report = {"modules": sorted(sys.modules), "from_reference": loaded_from_reference}
print(json.dumps(report))
"""


def _inside_type_checking_else(source: str) -> str:
    """The same statements, placed in the `else` of an `if TYPE_CHECKING:` block."""
    indented = "".join(f"    {line}\n" for line in source.splitlines())
    return (
        "from typing import TYPE_CHECKING\n\n"
        "if TYPE_CHECKING:\n    pass\nelse:\n" + indented
    )


def test_nothing_imports_the_reference_script(tmp_path: Path) -> None:
    """V6 (`BR8.2`, `NFR13.4`): no module and no test imports the reference.

    Statically, over `meaninggate/**` and `tests/**`, through the shared scanner. Its
    controls are planted source text fed through the same function: each of the four
    forms is flagged, and so is each again inside a `TYPE_CHECKING` `else` branch.
    Then at runtime, in a fresh `-B` interpreter with the inherited environment,
    started through `_children.py`.
    """
    pinned = PINNED_REFERENCE_OUTPUT
    walked = [
        *iter_modules(REPO_ROOT, top="meaninggate"),
        *iter_modules(REPO_ROOT, top="tests"),
    ]
    assert any(
        m.relative_path == Path(__file__).relative_to(REPO_ROOT).as_posix()
        for m in walked
    ), "the walk must include this test module itself"
    mentions = {
        module.relative_path: found
        for module in walked
        if (
            found := reference_mentions(
                module.source, module.module_name, module.is_package
            )
        )
    }
    assert mentions == {}

    for planted in PLANTED_REFERENCE_IMPORTS:
        assert reference_mentions(planted, "tests.verification.planted"), planted
        assert reference_mentions(
            _inside_type_checking_else(planted), "tests.verification.planted"
        ), f"missed in a TYPE_CHECKING else branch: {planted}"

    completed = run_child(
        python_argv(
            "-c", REFERENCE_IMPORT_PROBE, str(REPO_ROOT), *pinned.reference_paths
        ),
        cwd=tmp_path,
        timeout=60,
    )
    assert completed.returncode == 0, completed.stderr
    report = json.loads(completed.stdout)
    assert "meaninggate.verification" in report["modules"], "the probe did not run"
    assert report["from_reference"] == []
    forbidden_names = {"six_denial_rates", "reference_six_denial_rates"}
    assert [
        name
        for name in report["modules"]
        if name.split(".")[-1] in forbidden_names or "six-denial-rates" in name
    ] == []


# --- V7-V9: ancestry, read from history ----------------------------------------------

PIN_TEST_PATH = "tests/verification/test_reference_pin.py"
SKIP_PIN_NOT_IN_HISTORY = (
    "the pin commit is not yet in history, and the file is pristine"
)


@dataclass(frozen=True, slots=True)
class AncestryVerdict:
    """The ancestry check's outcome: `pass`, `fail` or `skip`, with its reason."""

    outcome: str
    reason: str
    pin_commit: str | None = None


def _blob_in_tree(reader: GitReader, commit: str, path: str) -> str | None:
    """The blob id of `path` in `commit`'s tree, or `None` if the path is absent."""
    listing = reader.output("ls-tree", commit, "--", path)
    if not listing:
        return None
    return listing.split("\t", 1)[0].split()[2]


def _index_blobs(reader: GitReader, paths: tuple[str, ...]) -> dict[str, str]:
    """`ls-files -s`: path -> staged blob, for whichever of `paths` are staged."""
    listing = reader.output("ls-files", "-s", "--", *paths) or ""
    blobs: dict[str, str] = {}
    for line in listing.splitlines():
        metadata, _, path = line.partition("\t")
        blobs[path] = metadata.split()[1]
    return blobs


def ancestry_verdict(
    root: Path,
    pinned: PinnedReferenceOutput = PINNED_REFERENCE_OUTPUT,
    search_path: str | None = None,
) -> AncestryVerdict:
    """`BR8.5`: the pin commit precedes every modification of the reference.

    P is found by PATH, never by message: the first commit on HEAD's history whose
    tree holds this test module. Every command is read-only plumbing through
    `GitReader`; each missing precondition is a skip naming what is missing.
    """
    executable = find_git(search_path)
    if executable is None:
        return AncestryVerdict("skip", "git is not on PATH")
    reader = GitReader(root, executable)
    if reader.output("rev-parse", "--is-inside-work-tree") != "true":
        return AncestryVerdict("skip", f"{root} is not a git work tree")
    toplevel = reader.output("rev-parse", "--show-toplevel")
    if toplevel is None or Path(toplevel).resolve() != root.resolve():
        return AncestryVerdict(
            "skip", f"the git toplevel is {toplevel}, not the repository root {root}"
        )
    if reader.output("rev-parse", "--is-shallow-repository") != "false":
        return AncestryVerdict("skip", "the clone is shallow, so history is missing")

    pristine = pinned.pristine_source_git_blob
    pre, post = pinned.pre_rename_path, pinned.post_rename_path
    has_head = reader.output("rev-parse", "--verify", "--quiet", "HEAD") is not None
    pin_commits = (
        (reader.output("rev-list", "--reverse", "HEAD", "--", PIN_TEST_PATH) or "")
        if has_head
        else ""
    ).split()
    pin = pin_commits[0] if pin_commits else None

    if pin is not None:
        if _blob_in_tree(reader, pin, pre) != pristine:
            return AncestryVerdict(
                "fail", f"the pin commit {pin} does not hold the pristine {pre}", pin
            )
        if _blob_in_tree(reader, pin, post) is not None:
            return AncestryVerdict(
                "fail", f"the pin commit {pin} already holds {post}", pin
            )

    touching = (
        (reader.output("rev-list", "HEAD", "--", pre, post) or "") if has_head else ""
    ).split()
    for commit in touching:
        modified = (
            _blob_in_tree(reader, commit, pre) != pristine
            or _blob_in_tree(reader, commit, post) is not None
        )
        if not modified:
            continue
        if pin is None:
            return AncestryVerdict(
                "fail", f"commit {commit} modified the reference before any pin"
            )
        descends = (
            commit != pin
            and reader.run("merge-base", "--is-ancestor", pin, commit).returncode == 0
        )
        if not descends:
            return AncestryVerdict(
                "fail",
                f"commit {commit} modifies the reference and does not descend "
                f"from the pin commit {pin}",
                pin,
            )

    if pin is not None:
        return AncestryVerdict(
            "pass", f"every modification descends from the pin commit {pin}", pin
        )

    staged = _index_blobs(reader, (pre, post))
    index_modified = post in staged or (pre in staged and staged[pre] != pristine)
    working_pre, working_post = root / pre, root / post
    working_modified = working_post.exists() or not working_pre.is_file()
    if not working_modified:
        working_modified = reader.output("hash-object", "--", pre) != pristine
    if index_modified or working_modified:
        where = "the index" if index_modified else "the working tree"
        return AncestryVerdict(
            "fail", f"modified before the pin was committed ({where})"
        )
    return AncestryVerdict("skip", SKIP_PIN_NOT_IN_HISTORY)


def test_pin_commit_is_an_ancestor_of_every_modification() -> None:
    """V7 (`BR8.5`, `NFR9.2`): ancestry on the real repository.

    Before the human's commit 1 this reports SKIPPED with the reason
    "the pin commit is not yet in history, and the file is pristine". After it, it
    must report PASSED: a skip on every machine would look green while proving
    nothing, which is why `V8` exercises every branch in scratch repositories.
    """
    verdict = ancestry_verdict(REPO_ROOT)
    if verdict.outcome == "skip":
        pytest.skip(verdict.reason)
    assert verdict.outcome == "pass", verdict.reason
    assert verdict.pin_commit


# The eight scratch-repository cases of V8, and the outcome each must produce.
SCRATCH_CASES: dict[str, str] = {
    "pin_then_rename": "pass",
    "modified_in_a_commit_before_the_pin": "fail",
    "pin_and_rename_in_one_commit": "fail",
    "working_tree_change_with_no_pin": "fail",
    "depth_one_clone": "skip",
    "archive_extract": "skip",
    "archive_extract_inside_another_repository": "skip",
    "path_without_git": "skip",
}


# The scratch repositories hold a small stand-in, not the reference itself: after
# commit 2 the real file is no longer the pristine blob, and the ancestry logic under
# test takes the pristine blob as a parameter. The stand-in's blob id is computed
# from git's object format directly, so it needs no git process.
SCRATCH_PRISTINE = b"# a scratch stand-in for the reference script\nprint('pinned')\n"
SCRATCH_MODIFIED = SCRATCH_PRISTINE + b"# modified before any pin\n"


def git_blob_identifier(content: bytes) -> str:
    """Git's object id for a blob: sha1 over `blob <size>\\0<content>`."""
    return hashlib.sha1(
        b"blob " + str(len(content)).encode("ascii") + b"\0" + content,
        usedforsecurity=False,
    ).hexdigest()


def scratch_pinned() -> PinnedReferenceOutput:
    """The real pin, with the scratch stand-in's blob as the pristine one."""
    return replace(
        PINNED_REFERENCE_OUTPUT,
        pristine_source_git_blob=git_blob_identifier(SCRATCH_PRISTINE),
    )


def _pristine_reference_bytes() -> bytes:
    return SCRATCH_PRISTINE


def _write(root: Path, relative: str, content: bytes) -> None:
    target = root / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)


def _perturbed_reference_bytes() -> bytes:
    return SCRATCH_MODIFIED


def _scratch_with_pin_then_rename(
    builder: ScratchRepositoryBuilder, root: Path
) -> Path:
    pinned = PINNED_REFERENCE_OUTPUT
    builder.init(root)
    _write(root, pinned.pre_rename_path, _pristine_reference_bytes())
    _write(root, PIN_TEST_PATH, b"# the pin\n")
    builder.commit_all(root, "reference-pin")
    (root / pinned.pre_rename_path).unlink()
    _write(root, pinned.post_rename_path, _pristine_reference_bytes())
    builder.commit_all(root, "rename")
    return root


def build_scratch_case(case: str, tmp_path: Path) -> tuple[Path, str | None]:
    """Build one V8 case under `tmp_path`: (root to check, PATH override)."""
    pinned = PINNED_REFERENCE_OUTPUT
    executable = find_git()
    assert executable is not None, "the scratch cases need git to build them"
    builder = ScratchRepositoryBuilder(tmp_path, executable)
    root = tmp_path / "repository"
    pre, post = pinned.pre_rename_path, pinned.post_rename_path

    if case in {"pin_then_rename", "path_without_git"}:
        _scratch_with_pin_then_rename(builder, root)
        return root, (
            str(tmp_path / "no-git-here") if case == "path_without_git" else None
        )
    if case == "modified_in_a_commit_before_the_pin":
        builder.init(root)
        _write(root, pre, _pristine_reference_bytes())
        builder.commit_all(root, "add the reference")
        _write(root, pre, _perturbed_reference_bytes())
        builder.commit_all(root, "modify the reference before any pin")
        _write(root, pre, _pristine_reference_bytes())
        _write(root, PIN_TEST_PATH, b"# the pin\n")
        builder.commit_all(root, "restore it and add the pin")
        return root, None
    if case == "pin_and_rename_in_one_commit":
        builder.init(root)
        _write(root, pre, _pristine_reference_bytes())
        builder.commit_all(root, "add the reference")
        (root / pre).unlink()
        _write(root, post, _pristine_reference_bytes())
        _write(root, PIN_TEST_PATH, b"# the pin\n")
        builder.commit_all(root, "pin and rename together")
        return root, None
    if case == "working_tree_change_with_no_pin":
        builder.init(root)
        _write(root, pre, _pristine_reference_bytes())
        builder.commit_all(root, "add the reference")
        _write(root, pre, _perturbed_reference_bytes())
        return root, None
    source = _scratch_with_pin_then_rename(builder, tmp_path / "source")
    if case == "depth_one_clone":
        return builder.clone_shallow(source, root), None
    if case == "archive_extract":
        return builder.archive_extract(source, root), None
    if case == "archive_extract_inside_another_repository":
        # The outer repository has history of its own: without the toplevel
        # precondition, the check would read a stranger's history and report on it.
        outer = builder.init(tmp_path / "outer")
        _write(outer, "unrelated.txt", b"a stranger's history\n")
        builder.commit_all(outer, "unrelated")
        return builder.archive_extract(source, outer / "extracted"), None
    raise AssertionError(f"unknown scratch case {case}")


def _scratch_authors(root: Path) -> set[str]:
    executable = find_git()
    assert executable is not None
    listing = GitReader(root, executable).output(
        "rev-list", "--no-commit-header", "--format=%an <%ae>|%cn <%ce>", "HEAD"
    )
    assert listing, f"no commits in {root}"
    return {author for line in listing.splitlines() for author in line.split("|")}


@pytest.mark.parametrize("case", list(SCRATCH_CASES))
def test_ancestry_check_branches_in_scratch_repositories(
    case: str, tmp_path: Path
) -> None:
    """V8 (`NFR9.2`, `NFR11.2`, `NFR12.1`): the control for V7.

    Each case runs V7's function against a scratch repository and asserts on the
    VERDICT, so the three skip cases pass rather than skipping this test. The three
    FAIL cases are the load-bearing ones: they are the only proof V7 can fail.
    """
    root, search_path = build_scratch_case(case, tmp_path)
    verdict = ancestry_verdict(root, scratch_pinned(), search_path=search_path)
    assert verdict.outcome == SCRATCH_CASES[case], verdict.reason
    if case == "path_without_git":
        assert "git" in verdict.reason
    if case == "archive_extract_inside_another_repository":
        assert "toplevel" in verdict.reason
    if case == "depth_one_clone":
        assert "shallow" in verdict.reason

    built = [root] if (root / ".git").exists() else []
    built += [
        tmp_path / name
        for name in ("source", "outer")
        if (tmp_path / name / ".git").exists()
    ]
    assert built, "every case builds at least one scratch repository"
    for repository in built:
        assert _scratch_authors(repository) == {f"{THROWAWAY_NAME} <{THROWAWAY_EMAIL}>"}


def _index_state(root: Path) -> tuple[bytes, int]:
    index = root / ".git" / "index"
    return index.read_bytes(), index.stat().st_mtime_ns


GIT_HELPER = Path(__file__).with_name("_git.py")


def _plumbing_verbs_used_by(function_name: str) -> set[str]:
    """Every literal verb passed to `reader.run` or `reader.output` in a function."""
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    function = next(
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name == function_name
    )
    verbs: set[str] = set()
    for node in ast.walk(function):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr in {"run", "output"}
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "reader"
        ):
            first = node.args[0]
            assert isinstance(first, ast.Constant), "every verb is a literal"
            verbs.add(first.value)
    return verbs


def test_ancestry_check_never_writes_to_the_repository(tmp_path: Path) -> None:
    """V9 (`NFR9.3`): the check is read-only, and that measurement can see a write.

    Liveness control: in the same scratch repository, touching a tracked file's mtime
    and then running a plain `git status` rewrites `.git/index`, and the same
    measurement sees it.
    """
    executable = find_git()
    assert executable is not None
    builder = ScratchRepositoryBuilder(tmp_path, executable)
    root = _scratch_with_pin_then_rename(builder, tmp_path / "repository")

    before = _index_state(root)
    assert ancestry_verdict(root, scratch_pinned()).outcome == "pass"
    assert _index_state(root) == before, "the ancestry check wrote the index"

    tracked = root / PINNED_REFERENCE_OUTPUT.post_rename_path
    stat = tracked.stat()
    os.utime(tracked, ns=(stat.st_atime_ns, stat.st_mtime_ns + 5_000_000_000))
    builder.plain_status(root)
    assert _index_state(root) != before, "the index measurement cannot see a write"

    helper_source = GIT_HELPER.read_text(encoding="utf-8")
    assert len(subprocess_call_sites(helper_source)) == 1
    planted = helper_source + "\n\nsubprocess.run(['git', 'status'])\n"
    assert len(subprocess_call_sites(planted)) == 2

    helper_verbs = {"rev-parse", "rev-list", "ls-tree", "merge-base", "ls-files"}
    used = (
        _plumbing_verbs_used_by("ancestry_verdict")
        | _plumbing_verbs_used_by("_blob_in_tree")
        | _plumbing_verbs_used_by("_index_blobs")
    )
    assert used <= PLUMBING_VERBS, used - PLUMBING_VERBS
    assert helper_verbs <= used | {"hash-object"}
    with pytest.raises(GitRefused):
        GitReader(root, executable).run("hash-object", "-w", "--", "x")
    with pytest.raises(GitRefused):
        GitReader(root, executable).run("status")

    for verb in ("init", "add", "commit", "mv", "clone", "archive"):
        with pytest.raises(GitRefused):
            builder.run(REPO_ROOT, verb)
    assert not (tmp_path / "unexpected").exists()


# --- V10: the load-bearing draw carries its comment (commit 2) ----------------------

# BR8.6: what the comment must say, as the phrases a reader needs.
LOAD_BEARING_PHRASES: tuple[str, ...] = (
    "advances the shared seeded",
    "every claim",
    "changes every published figure",
)


def load_bearing_draw_line(source: str) -> int:
    """The line of the assignment whose value draws from `random.choices`."""
    draws = [
        node
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Assign) and _calls_global_random(node.value, "choices")
    ]
    assert len(draws) == 1, f"expected one line-count draw, found {len(draws)}"
    return draws[0].lineno


def comments_by_line(source: str) -> dict[int, str]:
    """Every `#` comment's text, keyed by its line, read with `tokenize`."""
    return {
        token.start[0]: token.string
        for token in tokenize.generate_tokens(StringIO(source).readline)
        if token.type == tokenize.COMMENT
    }


def draw_comment_lines(source: str) -> list[int]:
    """The draw's own line, if it carries a comment, and the comment block above it.

    The block is the run of comment-only lines ending on the line immediately above
    the draw, so a comment that wraps over several lines still counts as "the line
    above", and a comment separated from the draw by any code does not.
    """
    line = load_bearing_draw_line(source)
    comments = comments_by_line(source)
    lines = source.splitlines()
    found = [line] if line in comments else []
    above = line - 1
    while (
        above >= 1 and above in comments and lines[above - 1].lstrip().startswith("#")
    ):
        found.append(above)
        above -= 1
    return sorted(found)


def draw_comment_problems(source: str) -> list[str]:
    """What is missing from the comment on the draw's line or the lines above."""
    comments = comments_by_line(source)
    text = " ".join(comments[n] for n in draw_comment_lines(source)).lower()
    text = " ".join(text.replace("#", " ").split())
    return [phrase for phrase in LOAD_BEARING_PHRASES if phrase not in text]


def test_load_bearing_draw_carries_its_comment() -> None:
    """V10 (`BR8.6`): the draw is found by syntax, and its comment is adjacent.

    Two controls, each a copy in memory: the comment removed; and the comment left on
    its line after the draw moved below the rejection branch.
    """
    pinned = PINNED_REFERENCE_OUTPUT
    path = REPO_ROOT / pinned.post_rename_path
    source = path.read_text(encoding="utf-8")
    assert draw_comment_problems(source) == []

    comment_lines = set(draw_comment_lines(source))
    uncommented = "".join(
        text.split("#", 1)[0].rstrip() + "\n" if number in comment_lines else text
        for number, text in enumerate(source.splitlines(keepends=True), start=1)
    )
    assert draw_comment_problems(uncommented) == list(LOAD_BEARING_PHRASES)

    moved = _move_line_count_draw_below_rejection_branch(source)
    assert draw_comment_problems(moved) != []


# --- V11: the reference is linted and type-checked again (commit 2) ------------------

# Today's (commit-1) exclusion entries, planted as text for the control.
PLANTED_COMMIT_ONE_PYPROJECT = r"""
[tool.ruff]
extend-exclude = [
    "six-denial-rates.py",
    "meaninggate/**/*denial*rate*.py",
    "aidlc/**",
]
force-exclude = true

[tool.mypy]
exclude = [
    "six-denial-rates\\.py",
    "meaninggate/.*denial.*rate.*\\.py",
]
"""


def reference_exclusion_problems(
    pyproject_text: str, pinned: PinnedReferenceOutput = PINNED_REFERENCE_OUTPUT
) -> list[str]:
    """Each way the configuration still keeps a reference path away from the tools."""
    config = tomllib.loads(pyproject_text)
    ruff = config["tool"]["ruff"]
    problems = [
        f"ruff extend-exclude entry {entry!r}"
        for entry in ruff.get("extend-exclude", [])
        if entry != "aidlc/**"
    ]
    if "aidlc/**" not in ruff.get("extend-exclude", []):
        problems.append("ruff extend-exclude lost 'aidlc/**'")
    if ruff.get("force-exclude") is not True:
        problems.append("ruff force-exclude is not true")
    for entry in config["tool"]["mypy"].get("exclude", []):
        if any(re.search(entry, path) for path in pinned.reference_paths):
            problems.append(f"mypy exclude entry {entry!r}")
    return problems


def test_reference_is_linted_and_type_checked_again() -> None:
    """V11 (`BR8.7`): after the rename, no exclusion keeps the tools off the file.

    Control: a planted copy of commit 1's configuration is flagged, naming its four
    reference entries.
    """
    pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert reference_exclusion_problems(pyproject) == []
    assert reference_exclusion_problems(PLANTED_COMMIT_ONE_PYPROJECT) == [
        "ruff extend-exclude entry 'six-denial-rates.py'",
        "ruff extend-exclude entry 'meaninggate/**/*denial*rate*.py'",
        "mypy exclude entry 'six-denial-rates\\\\.py'",
        "mypy exclude entry 'meaninggate/.*denial.*rate.*\\\\.py'",
    ]
