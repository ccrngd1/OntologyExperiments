"""Determinism, provenance text and progress: cicd checks 27-30, 69-77.

THE CROSS-PROCESS COMPARISON IS THE ONE THAT CARRIES THE CLAIM. Comparing an expression
against itself inside a single process is a tautology however important the property it
names. An in-process comparison catches an unstable sort; only a fresh interpreter
catches a per-process
seed, and `hash()` over a string is per-process randomised by default.
"""

from __future__ import annotations

import ast

import pytest

from meaninggate.semantic_layer import terms
from meaninggate.semantic_layer.executor import PROGRESS_WIDTH, MetricQueryExecutor
from tests.semantic_layer._support import (
    PLANTED_CLOCK_READ,
    SMALL_WORLD_CLAIMS,
    build_world,
    load_warehouse,
    parse,
    run_python,
    unit_module_paths,
)

SEED = 7


@pytest.fixture(scope="module")
def world():
    return build_world(SEED, SMALL_WORLD_CLAIMS)


@pytest.fixture(scope="module")
def graph(world):
    from meaninggate.ontology.materialise import materialise

    return materialise(world)


@pytest.fixture(scope="module")
def warehouse(world):
    connection = load_warehouse(world)
    yield connection
    connection.close()


_REMOTE = (
    "from tests.semantic_layer._support import build_world, load_warehouse\n"
    "from meaninggate.ontology.materialise import materialise\n"
    "from meaninggate.semantic_layer.executor import MetricQueryExecutor\n"
    "from meaninggate.semantic_layer import terms\n"
    "w = build_world({seed}, {claims})\n"
    "ex = MetricQueryExecutor(warehouse=load_warehouse(w), graph=materialise(w))\n"
    "r = ex.compute(terms.GOVERNED_METRIC, terms.GOVERNED_METRIC_VERSION)\n"
    "print(r.numerator, r.denominator, r.unrounded_value, r.lineage_identifier,\n"
    "      r.compiled_query_identifier, r.metric_result_identifier,\n"
    "      r.graph_path_identifier, r.policy_citation_identifier, sep='|')\n"
)


# --- Cross-process determinism, checks 27-28 --------------------------------


def test_the_record_is_identical_in_a_fresh_interpreter(warehouse, graph) -> None:
    """Check 27, `NFR2.1`, `AC3.2.4`, `AC3.2.7`, `BR3.7`. EVERY field compared.

    This is where the run-to-run identity criterion lives in the DEFAULT test command:
    the criteria inside the full run need credentials the test command must not require.
    """
    executor = MetricQueryExecutor(warehouse=warehouse, graph=graph)
    first = executor.compute(terms.GOVERNED_METRIC, terms.GOVERNED_METRIC_VERSION)
    second = executor.compute(terms.GOVERNED_METRIC, terms.GOVERNED_METRIC_VERSION)
    assert first == second, "two in-process computations disagreed"

    remote = run_python(_REMOTE.format(seed=SEED, claims=SMALL_WORLD_CLAIMS))
    fields = remote.split("|")
    assert fields[0] == str(first.numerator)
    assert fields[1] == str(first.denominator)
    assert fields[2] == str(first.unrounded_value)
    assert fields[3] == str(first.lineage_identifier)
    assert fields[4] == str(first.compiled_query_identifier)
    assert fields[5] == str(first.metric_result_identifier)
    assert fields[6] == str(first.graph_path_identifier)
    assert fields[7] == str(first.policy_citation_identifier)


def test_a_different_seed_yields_a_different_record() -> None:
    """Check 28. NEGATIVE CONTROL for check 27.

    Without it, check 27 passes against an executor that ignores its inputs and returns
    a constant.
    """
    here = run_python(_REMOTE.format(seed=SEED, claims=SMALL_WORLD_CLAIMS))
    there = run_python(_REMOTE.format(seed=99, claims=SMALL_WORLD_CLAIMS))
    assert here != there, (
        "two different worlds produced identical records, so check 27 is asserting a "
        "property "
        "nothing distinguishes"
    )


# --- No clock, no uuid, no builtin hash, checks 29-30 -----------------------


def _nondeterministic_calls(tree: ast.Module) -> list[str]:
    """Calls to a clock, a random identifier, or the builtin `hash`.

    `hash()` over a string is per-process randomised, so an identifier derived from it
    differs between runs while looking stable within one - the exact defect a
    single-process comparison cannot see.
    """
    forbidden = {"now", "today", "time", "monotonic", "uuid1", "uuid4", "hash"}
    found: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
        if name in forbidden:
            found.append(f"{name}() at line {node.lineno}")
    return found


def test_no_clock_uuid_or_builtin_hash_on_any_path() -> None:
    """Check 29, `NFR1.2`."""
    offenders: list[str] = []
    for path in unit_module_paths():
        for call in _nondeterministic_calls(parse(path)):
            offenders.append(f"{path.name}: {call}")
    assert not offenders, f"non-deterministic calls on this unit's path: {offenders}"


def test_the_clock_scan_detects_a_planted_call() -> None:
    """Check 30. NEGATIVE CONTROL for check 29."""
    assert _nondeterministic_calls(ast.parse(PLANTED_CLOCK_READ)), (
        "the scan failed to detect a planted clock read"
    )


def test_identifiers_are_derived_from_content_not_from_a_counter(
    warehouse, graph
) -> None:
    """`NFR1.2`'s positive half: identifiers are functions of the request and counts.

    Without this, check 29 passes against a module that uses a module-level counter -
    which contains no forbidden call and is just as non-deterministic across processes.
    """
    executor = MetricQueryExecutor(warehouse=warehouse, graph=graph)
    a = executor.compute(terms.GOVERNED_METRIC, terms.GOVERNED_METRIC_VERSION)
    b = executor.compute(terms.GOVERNED_METRIC, terms.GOVERNED_METRIC_VERSION)
    c = executor.compute(
        terms.MetricName.AUTHORIZATION_DEFECT_SLICE, terms.MetricVersion("1.0")
    )
    assert a.metric_result_identifier == b.metric_result_identifier, (
        "the same request produced two different result identifiers, so they are not "
        "derived "
        "from content"
    )
    assert a.metric_result_identifier != c.metric_result_identifier
    assert a.compiled_query_identifier != c.compiled_query_identifier


# --- Provenance text, checks 69-71 ------------------------------------------


def test_quoted_policy_text_traces_to_a_generated_document(
    world, warehouse, graph
) -> None:
    """Check 69, `NFR12.4`.

    The citation this unit carries resolves through the ontology unit's traversal to a
    generated `MedicalPolicyDocumentRecord`. Because materialisation is the single entry
    point, a real payor document has no route in.
    """
    from meaninggate.ontology.terms import PolicyIdentifier
    from meaninggate.ontology.traversal import PolicySubject, SemanticGraphTraversal

    executor = MetricQueryExecutor(warehouse=warehouse, graph=graph)
    record = executor.compute(terms.GOVERNED_METRIC, terms.GOVERNED_METRIC_VERSION)
    assert record.policy_citation_identifier

    policy = world.utilization_management_policies[0]
    citation = SemanticGraphTraversal(graph).resolve_policy_citation(
        PolicySubject(
            PolicyIdentifier(policy.utilization_management_policy_identifier), None
        )
    )
    bodies = {document.body_text for document in world.medical_policy_documents}
    assert any(citation.quoted_span in body for body in bodies), (
        "the quoted span does not appear in any generated document body"
    )


def test_a_fabricated_span_is_detected_as_absent(world, graph) -> None:
    """Check 70. NEGATIVE CONTROL for check 69.

    Without it, check 69's substring comparison would pass for any span at all.
    """
    from meaninggate.ontology.terms import PolicyIdentifier
    from meaninggate.ontology.traversal import PolicySubject, SemanticGraphTraversal

    policy = world.utilization_management_policies[0]
    citation = SemanticGraphTraversal(graph).resolve_policy_citation(
        PolicySubject(
            PolicyIdentifier(policy.utilization_management_policy_identifier), None
        )
    )
    bodies = {document.body_text for document in world.medical_policy_documents}
    fabricated = citation.quoted_span + " THIS SENTENCE IS NOT IN ANY DOCUMENT"
    assert not any(fabricated in body for body in bodies), (
        "the substring comparison does not discriminate, so check 69 proves nothing"
    )


def test_no_module_opens_a_file_for_writing() -> None:
    """Check 71, `NFR12.2`, `NFR12.4`. HEURISTIC, and it says so.

    Literal modes and explicit destinations only: an AST scan catches a literal
    argument, not a variable one. What closes it structurally is that this unit has no
    reason to open a file - the warehouse connection is supplied by the caller and the
    graph is passed in.
    """
    offenders: list[str] = []
    for path in unit_module_paths():
        for node in ast.walk(parse(path)):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = (
                func.attr
                if isinstance(func, ast.Attribute)
                else getattr(func, "id", "")
            )
            if name not in {"open", "write_text", "write_bytes"}:
                continue
            if name != "open":
                offenders.append(f"{path.name}:{node.lineno} {name}()")
                continue
            for argument in node.args[1:]:
                if isinstance(argument, ast.Constant) and isinstance(
                    argument.value, str
                ):
                    if any(mode in argument.value for mode in ("w", "a", "x", "+")):
                        offenders.append(
                            f"{path.name}:{node.lineno} open(..., {argument.value!r})"
                        )
    assert not offenders, f"write-mode file operations in this unit: {offenders}"


# --- Progress, checks 72-74 -------------------------------------------------


def test_progress_appears_at_each_definition_boundary(warehouse, graph, capsys) -> None:
    """Check 72, `NFR15.1`, `D8`.

    Measured: loading the warehouse at the production world takes 79 seconds. A silent
    pass that long reads as a hang, which is a credibility problem for a demo whose
    claim is rigour.
    """
    executor = MetricQueryExecutor(
        warehouse=warehouse, graph=graph, report_progress=True
    )
    executor.compute(terms.GOVERNED_METRIC, terms.GOVERNED_METRIC_VERSION)
    emitted = capsys.readouterr().out
    assert "[metric] compiling first_pass_line_denial_rate" in emitted
    assert "[metric] executing first_pass_line_denial_rate" in emitted
    assert "first_pass_line_denial_rate: 56/530" in emitted


def test_nothing_is_printed_when_progress_is_disabled(warehouse, graph, capsys) -> None:
    """Check 73, `NFR15.2`. NEGATIVE CONTROL for check 72.

    Without it, check 72 passes against an executor that prints unconditionally - which
    would make every other test in this unit noisy and put metric chatter into the
    runner's own output.
    """
    executor = MetricQueryExecutor(warehouse=warehouse, graph=graph)
    executor.compute(terms.GOVERNED_METRIC, terms.GOVERNED_METRIC_VERSION)
    assert capsys.readouterr().out == ""


def test_every_progress_message_is_ascii_within_eighty_columns(
    warehouse, graph, capsys
) -> None:
    """Check 74, `NFR15.3`. SELF-PROVING: a wide or non-ASCII line is the failure.

    Bounded HERE rather than delegated to the renderer, so the wrap-or-truncate decision
    is not left unspecified in both units. The longest metric name is 62 characters, so
    the bound is not theoretical.
    """
    executor = MetricQueryExecutor(
        warehouse=warehouse, graph=graph, report_progress=True
    )
    for metric in terms.DENIAL_RATE_METRICS:
        from meaninggate.semantic_layer.registry import MetricDefinitionRegistry

        version = next(
            d.version
            for d in MetricDefinitionRegistry().definitions
            if d.metric is metric
        )
        executor.compute(metric, version)
    lines = [line for line in capsys.readouterr().out.splitlines() if line]
    assert lines, "no progress lines were emitted"
    for line in lines:
        assert len(line) <= PROGRESS_WIDTH, f"{len(line)} columns: {line!r}"
        assert line.isascii(), f"non-ASCII progress line: {line!r}"


# --- Test hygiene, checks 75-77 ---------------------------------------------


def test_no_test_depends_on_another_worlds_state() -> None:
    """Check 75, `NFR13.1`. SELF-PROVING.

    Every world builder in this unit's tests takes an explicit seed, and no test module
    holds a module-level world, warehouse or graph. Shared state lives in a pytest
    fixture, which is rebuilt per module rather than mutated across tests.
    """
    from tests.semantic_layer import _support

    test_root = _support.REPO_ROOT / "tests" / "semantic_layer"
    offenders: list[str] = []
    for path in sorted(test_root.glob("test_*.py")):
        tree = parse(path)
        for node in tree.body:
            if not isinstance(node, (ast.Assign, ast.AnnAssign)):
                continue
            call = node.value
            if not isinstance(call, ast.Call):
                continue
            name = (
                call.func.attr
                if isinstance(call.func, ast.Attribute)
                else getattr(call.func, "id", "")
            )
            if name in {"build_world", "load_warehouse", "materialise"}:
                offenders.append(f"{path.name}:{node.lineno} module-level {name}()")
    assert not offenders, (
        f"module-level world or warehouse construction: {offenders}. A module-level "
        f"world is "
        "shared mutable state between tests."
    )


def test_the_determinism_check_uses_a_subprocess_not_a_reimport() -> None:
    """Check 76, `NFR13.2`. Part of the control for check 27.

    A re-import inside the same process observes nothing about per-process state, so the
    cross-process claim would be a tautology dressed as a comparison.
    """
    from tests.semantic_layer import _support

    support_tree = parse(
        _support.REPO_ROOT / "tests" / "semantic_layer" / "_support.py"
    )
    spawns = [
        node.lineno
        for node in ast.walk(support_tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "run"
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "subprocess"
    ]
    assert spawns, "`run_python` does not spawn a subprocess"

    # AST over this module rather than a substring search over its own text. A substring
    # check FAILS on the line that performs it - the searched string appears in the
    # assertion itself - which is the self-referential trap this project has now hit
    # three times on source-text scans. An AST walk looks for a CALL, and a string in an
    # assertion is not a call.
    this_tree = parse(
        _support.REPO_ROOT / "tests" / "semantic_layer" / "test_determinism.py"
    )
    uses_helper = any(
        isinstance(node, ast.Call) and getattr(node.func, "id", "") == "run_python"
        for node in ast.walk(this_tree)
    )
    assert uses_helper, (
        "the determinism test does not call the fresh-interpreter helper"
    )

    reloads = [
        node.lineno
        for node in ast.walk(this_tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "reload"
    ]
    assert not reloads, (
        f"a re-import appears at lines {reloads}; a re-import inside one process "
        f"observes "
        "nothing about per-process state, so the cross-process claim would be a "
        "tautology"
    )


def test_the_six_definition_path_is_measured_and_reported(warehouse, graph) -> None:
    """Check 77, `NFR9.2`, `AC1.2.4`. HEURISTIC: this unit does not own the bound.

    Asserts a figure was PRODUCED, not that it met a target. The 60-second bound is the
    runner unit's criterion; inventing a share of a budget this unit does not own would
    be a number with no authority behind it. The figure is printed so the runner has a
    measurement rather than an estimate.
    """
    import time

    from meaninggate.semantic_layer.registry import MetricDefinitionRegistry

    executor = MetricQueryExecutor(warehouse=warehouse, graph=graph)
    registry = MetricDefinitionRegistry()
    started = time.perf_counter()
    for metric in terms.DENIAL_RATE_METRICS:
        version = next(d.version for d in registry.definitions if d.metric is metric)
        executor.compute(metric, version)
    elapsed = time.perf_counter() - started
    print(
        f"\n[measured] six definitions over a {SMALL_WORLD_CLAIMS}-claim world: "
        f"{elapsed:.2f}s (excludes the warehouse load, measured separately at ~2 "
        f"ms/row)"
    )
    assert elapsed > 0.0, "no figure was produced"
