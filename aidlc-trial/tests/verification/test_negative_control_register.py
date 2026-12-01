"""Checks V71-V75, and three new planted-input controls (`SD6`, `BR10`).

The universe is enumerated mechanically, and exception classes are enumerated by two
independent routes - the syntax tree and `issubclass` in a fresh interpreter - which
must agree. The register child reads outcomes from pytest's JUnit XML, never from
terminal output, and is judged on four conditions, so a control that skips, a
parametrized ID that expands, or an uncollectable ID each fails the judgement.

The last three tests are the new controls for three exception classes that no test
named before this unit (group N's rule): each is a refusal on a data condition, so
each is a gate, and each control plants its input rather than building a default
world.
"""

from __future__ import annotations

import ast
import builtins
import json
import subprocess
import xml.etree.ElementTree as ElementTree
from collections.abc import Iterable
from dataclasses import replace
from pathlib import Path

import pytest

from meaninggate.foundations.output_vocabulary import CheckState
from meaninggate.verification.catalogue import ALLOWED_STATES, CheckIdentifier
from tests.verification._children import python_argv, run_child
from tests.verification._static_scan import dotted_name, iter_modules
from tests.verification.negative_control_register import (
    CHECK_61,
    REGISTER,
    REGISTER_CHILD,
    REVERSE_ORDER_CHILD,
    SUITE_SPAWNING_NODE_IDS,
    NegativeControlRegisterEntry,
    RegisterPlan,
    RegisterRefused,
    function_of,
    load_register,
    module_is_live_model,
    register_child_argv,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SUITE_ROOT = REPO_ROOT / "tests" / "verification"
REGISTER_CHILD_TIMEOUT_SECONDS = 600


# --- the universe ------------------------------------------------------------------


def exception_classes_by_ast(root: Path = REPO_ROOT) -> frozenset[str]:
    """Every class deriving transitively from `Exception`, by the syntax tree."""
    classes: dict[tuple[str, str], list[str]] = {}
    for module in iter_modules(root):
        for node in ast.walk(ast.parse(module.source)):
            if isinstance(node, ast.ClassDef):
                bases = [dotted_name(base).split(".")[-1] for base in node.bases]
                classes[(module.module_name, node.name)] = bases

    def derives(key: tuple[str, str], seen: frozenset) -> bool:
        for base in classes[key]:
            builtin = getattr(builtins, base, None)
            if isinstance(builtin, type) and issubclass(builtin, Exception):
                return True
            for other in (k for k in classes if k[1] == base and k not in seen):
                if derives(other, seen | {key}):
                    return True
        return False

    return frozenset(
        f"{module}.{name}"
        for module, name in classes
        if derives((module, name), frozenset())
    )


RUNTIME_EXCEPTION_PROBE = """
import importlib
import inspect
import json
import sys

found = []
for name in sys.argv[1:]:
    module = importlib.import_module(name)
    for attribute, value in vars(module).items():
        if (
            inspect.isclass(value)
            and value.__module__ == name
            and issubclass(value, Exception)
        ):
            found.append(f"{name}.{value.__qualname__}")
print(json.dumps(sorted(found)))
"""


def exception_classes_at_runtime(tmp_path: Path) -> frozenset[str]:
    names = sorted(m.module_name for m in iter_modules(REPO_ROOT))
    completed = run_child(
        python_argv("-c", RUNTIME_EXCEPTION_PROBE, *names), cwd=tmp_path, timeout=180
    )
    assert completed.returncode == 0, completed.stderr
    return frozenset(json.loads(completed.stdout))


def suite_test_node_ids(root: Path = SUITE_ROOT) -> frozenset[str]:
    """Every top-level `test_*` in `tests/verification/test_*.py`, as a node ID.

    A module marked `live_model` is excluded: `VL1` is opt-in, never delivered.
    """
    found = set()
    for path in sorted(root.glob("test_*.py")):
        relative = path.relative_to(REPO_ROOT).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"))
        if module_is_live_model(tree):
            continue  # opt-in live checks are never part of "delivered"
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                found.add(f"{relative}::{node.name}")
    return frozenset(found)


def universe(
    entries: Iterable[NegativeControlRegisterEntry], exception_classes: frozenset[str]
) -> frozenset[str]:
    """The four parts. A suite test named as ANOTHER entry's control is not a member."""
    entries = tuple(entries)
    rows = {i.value for i in CheckIdentifier if CheckState.FAIL in ALLOWED_STATES[i]}
    controls_of_others = {
        function_of(e.negative_control_test_identifier)
        for e in entries
        if e.negative_control_test_identifier
        and function_of(e.negative_control_test_identifier) != e.subject
    }
    suite = {node for node in suite_test_node_ids() if node not in controls_of_others}
    return frozenset(rows | exception_classes | suite | {CHECK_61})


def completeness_problems(
    entries: Iterable[NegativeControlRegisterEntry], members: frozenset[str]
) -> list[str]:
    entries = tuple(entries)
    subjects = [e.subject for e in entries]
    problems = [f"unclassified: {m}" for m in sorted(members - set(subjects))]
    problems += [f"stale entry: {s}" for s in sorted(set(subjects) - members)]
    problems += [
        f"duplicated: {s}"
        for s in sorted({s for s in subjects if subjects.count(s) > 1})
    ]
    for entry in entries:
        if entry.classification == "not_a_gate" and not entry.not_a_gate_reason:
            problems.append(f"not_a_gate without a reason: {entry.subject}")
        if (
            entry.subject_kind == "exception_class"
            and entry.negative_control_test_identifier
        ):
            module = (
                REPO_ROOT
                / function_of(entry.negative_control_test_identifier).split("::")[0]
            )
            short = entry.subject.rsplit(".", 1)[1]
            if not module.is_file() or short not in module.read_text(encoding="utf-8"):
                problems.append(f"control module does not name {short}: {module.name}")
    return problems


def test_register_is_complete_over_its_universe(tmp_path: Path) -> None:
    """V71 (`BR10.2`, `AC9.4.2`): every member has one entry; every entry a member.

    The AST and runtime exception sets must be equal: 45 before this unit, 47 with
    its two, 51 with unit runner's four. Control: a planted register with one stale
    entry and one unclassified class fails, naming both.
    """
    by_ast = exception_classes_by_ast()
    assert by_ast == exception_classes_at_runtime(tmp_path)
    # 52 = 47 + ArgumentsRefused, StartRefused, GateStopped and
    # VerificationReportRefused (unit runner), + ModelRequestRejected (build-and-test
    # loop-back 1, step 50), measured from disk by AST and runtime.
    assert len(by_ast) == 52
    members = universe(REGISTER, by_ast)
    assert completeness_problems(REGISTER, members) == []
    assert sum(e.subject_kind == "verification_row" for e in REGISTER) == 12

    dropped = next(e for e in REGISTER if e.subject_kind == "exception_class")
    stale = replace(dropped, subject="meaninggate.synthetic_data.manifest.Gone")
    planted = tuple(e for e in REGISTER if e is not dropped) + (stale,)
    problems = completeness_problems(planted, universe(planted, by_ast))
    assert f"unclassified: {dropped.subject}" in problems
    assert "stale entry: meaninggate.synthetic_data.manifest.Gone" in problems


def _refusing(*args, **kwargs):
    raise AssertionError("a child was started before the register was refused")


def test_loader_refuses_before_any_child_starts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """V72 (`BR10.1`, `NFR13.6`): five malformed registers, each refused, no spawn."""
    monkeypatch.setattr(subprocess, "run", _refusing)
    monkeypatch.setattr(subprocess, "Popen", _refusing)
    base = REGISTER[0]
    live = "tests/verification/test_live.py::" + (
        "test_live_governed_answers_agree_and_their_record_is_complete"
    )
    planted = {
        "gate with a null control": (
            replace(base, negative_control_test_identifier=None),
        ),
        "not_a_gate with no reason": (
            replace(base, classification="not_a_gate", not_a_gate_reason=None),
        ),
        "duplicated subject": (base, base),
        "live_model control": (replace(base, negative_control_test_identifier=live),),
        "spawning control": (replace(base, negative_control_test_identifier=CHECK_61),),
    }
    for label, entries in planted.items():
        with pytest.raises(RegisterRefused) as refused:
            load_register(entries)
        if label == "spawning control":
            assert "test_default_selection_needs_no_credentials_or_network" in str(
                refused.value
            )
    plan = load_register(REGISTER)
    assert set(plan.non_runnable) == {CHECK_61, REVERSE_ORDER_CHILD}
    assert not set(plan.runnable) & SUITE_SPAWNING_NODE_IDS


def stale_node_ids(node_ids: Iterable[str]) -> list[str]:
    """Node IDs that do not resolve, by AST, to a real top-level test function."""
    stale = []
    for node_id in node_ids:
        path, _, name = function_of(node_id).partition("::")
        source = REPO_ROOT / path
        names = (
            {
                node.name
                for node in ast.parse(source.read_text(encoding="utf-8")).body
                if isinstance(node, ast.FunctionDef)
            }
            if source.is_file()
            else set()
        )
        if name not in names:
            stale.append(node_id)
    return stale


def test_spawning_list_is_exact() -> None:
    """V73 (`NFR13.6`): three members, each a real top-level test function.

    Control: a planted member with a renamed function is reported stale.
    """
    assert SUITE_SPAWNING_NODE_IDS == {CHECK_61, REGISTER_CHILD, REVERSE_ORDER_CHILD}
    assert stale_node_ids(SUITE_SPAWNING_NODE_IDS) == []
    renamed = CHECK_61.replace("needs_no_credentials", "needs_no_credential")
    assert stale_node_ids([renamed]) == [renamed]
    controls = {
        e.negative_control_test_identifier
        for e in REGISTER
        if e.negative_control_test_identifier
    }
    assert stale_node_ids(controls) == []


def judge_register_child(
    plan: RegisterPlan, tmp: Path, cwd: Path = REPO_ROOT
) -> tuple[list[str], str]:
    """Run the one register child and judge it. Returns (problems, XML time)."""
    completed = run_child(
        register_child_argv(plan, tmp), cwd=cwd, timeout=REGISTER_CHILD_TIMEOUT_SECONDS
    )
    problems: list[str] = []
    if completed.returncode != 0:
        problems.append(f"return code {completed.returncode}")
    report = tmp / "register.xml"
    if not report.exists():
        return problems + ["no JUnit report was written"], ""
    root = ElementTree.parse(report).getroot()
    suite = root if root.tag == "testsuite" else root.find("testsuite")
    assert suite is not None
    cases = list(suite.iter("testcase"))
    names = [(case.get("classname"), case.get("name")) for case in cases]
    for node_id in plan.runnable:
        path, _, name = node_id.partition("::")
        key = (path.removesuffix(".py").replace("/", "."), name)
        matches = [case for case, pair in zip(cases, names, strict=True) if pair == key]
        if len(matches) != 1:
            problems.append(f"{node_id}: matched {len(matches)} test cases")
            continue
        for child in ("failure", "error", "skipped"):
            if matches[0].find(child) is not None:
                problems.append(f"{node_id}: {child}")
    if len(cases) != len(plan.runnable):
        problems.append(f"{len(cases)} test cases for {len(plan.runnable)} controls")
    deselected = [
        int(word)
        for line in completed.stdout.splitlines()
        for word, following in zip(line.split(), line.split()[1:], strict=False)
        if following.startswith("deselected") and word.isdigit()
    ]
    if (deselected[-1] if deselected else 0) != len(plan.non_runnable):
        problems.append(f"deselected {deselected} for {len(plan.non_runnable)}")
    return problems, suite.get("time", "")


def test_every_registered_control_passes_in_one_child(tmp_path: Path) -> None:
    """V74 (`BR10.1`, `NFR13.6`): every registered control, collected and passing.

    A member of `SUITE_SPAWNING_NODE_IDS`. Its control is V75.
    """
    plan = load_register(REGISTER)
    problems, elapsed = judge_register_child(plan, tmp_path)
    assert problems == []
    print(f"register child: {len(plan.runnable)} controls in {elapsed} s")


PLANTED_CONTROLS = """
import pytest


def test_passes():
    pass


def test_skips():
    pytest.skip("planted skip")


def test_fails():
    assert False


@pytest.mark.parametrize("value", [1, 2])
def test_parametrized(value):
    pass
"""


def test_register_child_judgement_can_fail(tmp_path: Path) -> None:
    """V75 (`BR10.1`): the control for V74, over scratch trees only.

    Each case fails, naming its cause: a control that skips; an unknown ID (return
    code 4); an unbracketed parametrized ID, which gives two test cases; a failing
    control.
    """
    root = tmp_path / "scratch-tree"
    root.mkdir()
    (root / "test_planted.py").write_text(PLANTED_CONTROLS, encoding="ascii")
    node = "test_planted.py::"

    def judge(label: str, *ids: str) -> list[str]:
        work = tmp_path / label
        work.mkdir()
        return judge_register_child(RegisterPlan(tuple(ids), ()), work, cwd=root)[0]

    assert judge("passing", f"{node}test_passes", f"{node}test_parametrized[1]") == []
    assert f"{node}test_skips: skipped" in judge("skip", f"{node}test_skips")
    assert "return code 4" in judge("unknown", f"{node}test_no_such_test")
    unbracketed = judge("unbracketed", f"{node}test_parametrized")
    assert f"{node}test_parametrized: matched 0 test cases" in unbracketed
    assert "2 test cases for 1 controls" in unbracketed
    failing = judge("failing", f"{node}test_fails")
    assert f"{node}test_fails: failure" in failing and "return code 1" in failing


# --- three new planted-input controls (group N) ------------------------------------


def test_an_unbound_governed_term_is_refused_by_name() -> None:
    """`GovernedTermUnavailable` is a gate: an unbound term is refused, never defaulted.

    Control, inline: the same bindings with the term bound return its identifier.
    """
    from meaninggate.harnesses.governed_terms import (
        GovernedCohort,
        GovernedPolicyTopic,
        GovernedTermBindings,
        GovernedTermUnavailable,
    )
    from meaninggate.ontology.terms import CohortIdentifier

    cohort = GovernedCohort.ADVANCED_IMAGING_NOTIFICATION_COHORT
    reason = "this generated world holds no advanced imaging policy"
    unbound = GovernedTermBindings(cohorts=((cohort, None, reason),), policies=())
    with pytest.raises(GovernedTermUnavailable, match=reason):
        unbound.cohort_identifier(cohort)
    with pytest.raises(GovernedTermUnavailable):
        unbound.policy_identifier(
            GovernedPolicyTopic.ADVANCED_IMAGING_PRIOR_NOTIFICATION
        )
    bound = GovernedTermBindings(
        cohorts=((cohort, CohortIdentifier("NC0002"), ""),), policies=()
    )
    assert bound.cohort_identifier(cohort) == "NC0002"


def test_a_rate_over_an_empty_population_has_no_presented_figure() -> None:
    """`PresentationError` is a gate: an empty population is never rendered as zero.

    Control, inline: the same rule over a populated rate renders it.
    """
    from meaninggate.harnesses.presentation import (
        PresentationError,
        RateFigure,
        present,
    )

    with pytest.raises(PresentationError):
        present(RateFigure(numerator=0, denominator=0))
    assert present(RateFigure(numerator=56, denominator=530)) == "10.6%"


def test_an_internally_inconsistent_world_is_refused_by_materialisation() -> None:
    """`MaterialisationError` is a gate: an inconsistent world is refused, not graphed.

    A planted world whose claims reference members it does not hold. Control, inline:
    the same world, consistent, materialises.
    """
    from meaninggate.ontology.materialise import MaterialisationError, materialise
    from meaninggate.synthetic_data.violations import ViolationInjector

    world = ViolationInjector().clean_world(7, claim_count=40)
    assert len(materialise(world)) > 0
    with pytest.raises(MaterialisationError, match="unknown member"):
        materialise(replace(world, members=()))
