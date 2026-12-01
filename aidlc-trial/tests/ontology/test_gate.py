"""The validation gate: cicd checks 14-33 and 44.

THIS IS WHERE `VC-4` IS PROVED, AND IT IS THE BEAT MOST EASILY SATISFIED DISHONESTLY.
`VC-4` is a *passing* test whose subject is the gate, so a gate that cannot name what it
rejected, or that rejects everything, or that reports a broken shapes file as "no
violations found", satisfies the criterion's letter while proving nothing.

CHECK 20 — CLEAN DATA IS ACCEPTED — IS THE MOST VALUABLE TEST IN THIS UNIT. Three of the
six defence layers enumerated in `nfr-design` would have passed the inverted `sh:not`
formulation that flagged 2,000 of 2,000 claims in a clean world. Only the clean control
failed it. Checks 17-19 are each individually satisfied by a gate that rejects
*everything*.
"""

from __future__ import annotations

import ast
import pathlib

import owlrl
import pytest
from rdflib import RDF, SH, Graph, Namespace, URIRef

from meaninggate.ontology import model
from meaninggate.ontology.gate import (
    SHAPES_FAILURE_TYPES,
    SemanticValidationGate,
    load_shapes_text,
)
from meaninggate.ontology.materialise import materialise
from meaninggate.ontology.terms import (
    DISJOINTNESS_SHAPE_NAME,
    OutcomeKind,
    ViolationShapeName,
)
from meaninggate.synthetic_data.records import ViolationShape
from meaninggate.synthetic_data.violations import ViolationInjector
from tests.ontology._support import (
    BLANK_NODE_SHAPE,
    GATE_WORLD_CEILING,
    INVALID_SELECT_SHAPES,
    INVALID_SHACL_SHAPES,
    MALFORMED_TURTLE_SHAPES,
    PLANTED_BROAD_EXCEPT,
    SMALL_WORLD_CLAIMS,
    UNIT_ROOT,
    parse,
)

OWL_NS = Namespace("http://www.w3.org/2002/07/owl#")
SEED = 7


@pytest.fixture(scope="module")
def injector() -> ViolationInjector:
    return ViolationInjector()


@pytest.fixture(scope="module")
def gate() -> SemanticValidationGate:
    return SemanticValidationGate()


@pytest.fixture(scope="module")
def clean_graph(injector: ViolationInjector) -> Graph:
    return materialise(injector.clean_world(SEED, claim_count=SMALL_WORLD_CLAIMS))


@pytest.fixture(scope="module")
def shapes() -> Graph:
    return Graph().parse(data=load_shapes_text(), format="turtle")


def _dirty(injector: ViolationInjector, shape: ViolationShape):
    world, oracle = injector.world_with(shape, SEED, claim_count=SMALL_WORLD_CLAIMS)
    return materialise(world), oracle


# --- Shape authoring (checks 14-16) -----------------------------------------


def test_every_shape_is_a_named_node_shape(shapes: Graph) -> None:
    """Check 14, `NFR16.1`, `BR2.2`. Every `sh:NodeShape` subject must be an IRI.

    Measured: with a top-level `sh:property`, `pyshacl` reports `sh:sourceShape` as a
    BLANK NODE — observed value `n9d3923df257b41e6b1db38ed1721ad92b1`. `C10` requires
    `violated_shape_names` and `AC3.3.1` requires the gate to NAME the violated shape; a
    blank node identifier is not a name.
    """
    subjects = list(shapes.subjects(RDF.type, SH.NodeShape))
    assert subjects, "the shapes graph declares no sh:NodeShape at all"
    unnamed = [s for s in subjects if not isinstance(s, URIRef)]
    assert not unnamed, f"{len(unnamed)} shape(s) are blank nodes, not named IRIs"


def test_a_blank_node_shape_is_detected_as_such(clean_graph: Graph) -> None:
    """Check 15. NEGATIVE CONTROL for checks 14 and 16.

    It asserts the very property the design FORBIDS — that the ordinary `sh:property`
    idiom yields a blank `sh:sourceShape`. That is the only way to prove the check for
    it can fail rather than being an assertion nothing exercises.
    """
    outcome = SemanticValidationGate(shapes_text=BLANK_NODE_SHAPE).validate(clean_graph)
    assert outcome.outcome_kind is OutcomeKind.NON_CONFORMANT, (
        "the blank-node fixture should produce violations; if it conforms the "
        "fixture is not exercising the idiom and check 14 is unproven"
    )
    assert "<unnameable-blank-node-shape>" in outcome.violated_shape_names, (
        f"expected the blank-node sentinel, got {outcome.violated_shape_names}. This "
        "test exists to demonstrate the failure mode NFR16.1 forbids."
    )


def test_no_shape_uses_a_top_level_sh_property(shapes: Graph) -> None:
    """Check 16, `D3`. Constraints attach at NODE level only."""
    offenders = [
        str(subject).rsplit("#", 1)[-1]
        for subject in shapes.subjects(RDF.type, SH.NodeShape)
        if isinstance(subject, URIRef) and (subject, SH.property, None) in shapes
    ]
    assert not offenders, (
        f"shapes {offenders} attach a constraint with a top-level sh:property, which "
        "makes the reported sh:sourceShape a blank node"
    )


# --- The three VC-4 shapes, independently (checks 17-19) --------------------


@pytest.mark.parametrize("shape", list(ViolationShape), ids=lambda s: s.value)
def test_each_violation_shape_is_rejected_and_named(
    injector: ViolationInjector, gate: SemanticValidationGate, shape: ViolationShape
) -> None:
    """Checks 17-19, `AC3.3.1`-`AC3.3.3`. Three INDEPENDENT cases.

    Parametrised so each shape is its own test case with its own failure: one combined
    dirty fixture would pass even if two of the three were never detected.
    """
    graph, oracle = _dirty(injector, shape)
    outcome = gate.validate(graph)
    assert outcome.outcome_kind is OutcomeKind.NON_CONFORMANT
    assert outcome.exit_status == 1
    assert outcome.violated_shape_names == (shape.value,), (
        f"expected exactly {shape.value!r}, got {outcome.violated_shape_names}"
    )
    assert outcome.violation_count == 1
    del oracle  # the oracle comparison is its own test, below


def test_clean_data_is_accepted(
    gate: SemanticValidationGate, clean_graph: Graph
) -> None:
    """Check 20, `AC3.3.4`. THE NEGATIVE CONTROL THAT MATTERS MOST.

    A gate that rejects everything satisfies checks 17-19 and is useless. Only this test
    distinguishes it from a working one — and an inverted `sh:not` formulation written
    during the NFR pass did exactly that, flagging 2,000 of 2,000 clean claims.
    """
    outcome = gate.validate(clean_graph)
    assert outcome.outcome_kind is OutcomeKind.CONFORMANT, (
        f"clean data was rejected: {getattr(outcome, 'violated_shape_names', outcome)}"
    )
    assert outcome.exit_status == 0


def test_each_reported_focus_node_matches_the_injectors_record(
    injector: ViolationInjector, gate: SemanticValidationGate
) -> None:
    """Check 21, `BR3.3`, `AC9.7.2`. Compared against the INJECTOR's own record.

    Never against the gate's own view of itself — using the gate to certify its own
    fixture is the circularity `BR3.3` forbids. A gate that reported a violation on the
    WRONG node would pass checks 17-19 and fail here.
    """
    for shape in ViolationShape:
        graph, oracle = _dirty(injector, shape)
        outcome = gate.validate(graph)
        assert oracle.subject_identifier in outcome.focus_nodes, (
            f"{shape.value}: the gate reported {outcome.focus_nodes} but the injector "
            f"broke {oracle.subject_identifier}"
        )


def test_exactly_one_violation_per_dirty_world(
    injector: ViolationInjector, gate: SemanticValidationGate
) -> None:
    """Check 22, `BR3.2`. One shape per world, so a rejection is attributable."""
    for shape in ViolationShape:
        graph, _ = _dirty(injector, shape)
        assert gate.validate(graph).violation_count == 1


# --- The disjointness capability and its control (checks 23-24) -------------


def test_the_disjointness_shape_detects_a_doubly_typed_instance(
    gate: SemanticValidationGate,
) -> None:
    """Check 23, `AC7.2.2`, `BR2.10`."""
    graph = model.load_model()
    offender = model.node("claim-line", "LN000DOUBLYTYPED")
    graph.add((offender, RDF.type, model.DENIAL_CLASS))
    graph.add((offender, RDF.type, model.REJECTION_CLASS))

    outcome = gate.validate(graph)
    assert outcome.outcome_kind is OutcomeKind.NON_CONFORMANT
    assert outcome.violated_shape_names == (DISJOINTNESS_SHAPE_NAME,)
    assert "LN000DOUBLYTYPED" in outcome.focus_nodes


def test_owlrl_does_not_detect_the_disjointness_violation() -> None:
    """Check 24. NEGATIVE CONTROL for check 23, over a NEGATIVE RESULT.

    This asserts a third-party library does NOT do something, which is unusual enough to
    justify. It is what proves check 23's SHACL shape is doing the work rather than
    riding on reasoning that happens to be enabled — and it means a later
    "simplification" that deleted the shape and switched on `inference='owlrl'` would
    FAIL here rather than silently pass.

    If a future `owlrl` does flag it, this test fails and forces a decision about
    whether the shape is still needed. That break would be informative, not spurious.
    """
    graph = model.load_model()
    offender = model.node("claim-line", "LN000DOUBLYTYPED")
    graph.add((offender, RDF.type, model.DENIAL_CLASS))
    graph.add((offender, RDF.type, model.REJECTION_CLASS))

    before = len(graph)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(graph)
    assert len(graph) > before, (
        "the OWL RL closure added no triples at all, so this test is not exercising "
        "owlrl and proves nothing about it"
    )
    flagged = list(graph.triples((offender, RDF.type, OWL_NS.Nothing)))
    assert not flagged, (
        "owlrl DID flag the disjointness violation. The shape may now be redundant - "
        "decide deliberately rather than keeping both mechanisms while the design says "
        "one."
    )


def test_three_violation_shape_names_and_four_named_shapes(shapes: Graph) -> None:
    """Check 25, `BR2.11`. The counts are load-bearing.

    Adding the disjointness shape to `ViolationShapeName` would break `BR2.6`'s asserted
    agreement with `synthetic-data` AND the enumerated set of three that
    `AC3.3.1`-`AC3.3.3` name individually.
    """
    assert len(list(ViolationShapeName)) == 3
    named = {
        str(s).rsplit("#", 1)[-1]
        for s in shapes.subjects(RDF.type, SH.NodeShape)
        if isinstance(s, URIRef)
    }
    assert len(named) == 4
    assert named == {m.value for m in ViolationShapeName} | {DISJOINTNESS_SHAPE_NAME}
    assert DISJOINTNESS_SHAPE_NAME not in {m.value for m in ViolationShapeName}


def test_shape_names_match_the_injectors_vocabulary() -> None:
    """Check 26, `BR2.6`, `AC9.7.3`. Set equality across the two units.

    If the vocabularies drifted, every oracle comparison would fail confusingly — or
    worse, a test asserting only "some violation was found" would pass while the gate
    detected the wrong shape.
    """
    assert {m.value for m in ViolationShapeName} == {m.value for m in ViolationShape}


# --- The three ValidationError paths (checks 27-29), SELF-PROVING -----------
# Not paired to control 20: that control runs clean data against a VALID shapes file, so
# it cannot detect a gate that returns Conformant on a MALFORMED one. Each of these
# injects a specific broken fixture and asserts a specific outcome, so a gate that
# swallowed the error fails them directly.


def test_an_unparseable_shapes_file_yields_a_validation_error(
    clean_graph: Graph,
) -> None:
    """Check 27, `AC3.3.5`, `NFR16.3`. `rdflib`'s `BadSyntax`."""
    outcome = SemanticValidationGate(shapes_text=MALFORMED_TURTLE_SHAPES).validate(
        clean_graph
    )
    assert outcome.outcome_kind is OutcomeKind.VALIDATION_ERROR
    assert outcome.exit_status == 1
    assert "BadSyntax" in outcome.error_cause


def test_invalid_shacl_yields_a_validation_error(clean_graph: Graph) -> None:
    """Check 28, `NFR16.3`, `BR2.5`. `pyshacl`'s `ConstraintLoadError`.

    A SEPARATE test from check 27 because the two come from DIFFERENT LIBRARIES, and a
    handler naming only one leaves the other to crash the run. `AC3.3.5` exercises only
    the first, which makes this the more likely defect in practice — a shapes file
    usually parses.
    """
    outcome = SemanticValidationGate(shapes_text=INVALID_SHACL_SHAPES).validate(
        clean_graph
    )
    assert outcome.outcome_kind is OutcomeKind.VALIDATION_ERROR
    assert "ConstraintLoadError" in outcome.error_cause


def test_an_invalid_select_body_yields_a_validation_error_naming_the_shape(
    clean_graph: Graph,
) -> None:
    """Check 29, `D2`. The third type, and the one the load-time pre-parse buys.

    `pyparsing`'s `ParseException`. The two-type design was tested and found incomplete:
    this case propagated uncaught and broke the three-outcome contract at exactly the
    "gate could not run" case `FR5.6` requires to be a `ValidationError`.

    The pre-parse is why `error_cause` NAMES the offending shape instead of surfacing
    from somewhere inside validation.
    """
    outcome = SemanticValidationGate(shapes_text=INVALID_SELECT_SHAPES).validate(
        clean_graph
    )
    assert outcome.outcome_kind is OutcomeKind.VALIDATION_ERROR
    assert "ParseException" in outcome.error_cause
    assert "broken_select" in outcome.error_cause, (
        f"the cause does not name the offending shape: {outcome.error_cause!r}. "
        "Without attribution the pre-parse buys nothing over letting pyshacl raise."
    )


def test_the_three_named_types_come_from_three_libraries() -> None:
    """`D2`'s structural claim, asserted rather than described.

    If two of the three ever collapsed to the same type, one of checks 27-29 would be
    proving nothing while still passing.
    """
    modules = {t.__module__.split(".")[0] for t in SHAPES_FAILURE_TYPES}
    assert len(SHAPES_FAILURE_TYPES) == 3
    assert modules == {"rdflib", "pyshacl", "pyparsing"}


# --- No broad except, and its control (checks 30-31) -----------------------


def _broad_handlers(tree: ast.Module, label: str) -> list[str]:
    """Every `except:` or `except Exception`/`BaseException` handler."""
    offenders: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ExceptHandler):
            continue
        if node.type is None:
            offenders.append(f"{label}:{node.lineno} bare except")
        elif isinstance(node.type, ast.Name) and node.type.id in {
            "Exception",
            "BaseException",
        }:
            offenders.append(f"{label}:{node.lineno} except {node.type.id}")
    return offenders


def test_no_broad_except_wraps_the_validation_call() -> None:
    """Check 30, `BR2.3`, `NFR16.3`. The single most important structural rule here.

    A gate that "fails" because its shapes file would not parse satisfies `VC-4`'s
    letter while proving nothing, and a well-meaning `except Exception` is all it takes.
    Scanned mechanically because a rule this easy to violate by accident needs more than
    a comment.
    """
    offenders = _broad_handlers(parse(UNIT_ROOT / "gate.py"), "gate.py")
    assert not offenders, f"broad exception handlers in the gate: {offenders}"


def test_the_broad_except_scan_detects_a_planted_handler() -> None:
    """Check 31. NEGATIVE CONTROL for the scan above."""
    planted = _broad_handlers(ast.parse(PLANTED_BROAD_EXCEPT), "planted-fixture")
    assert planted, "the scan failed to detect a planted `except Exception`"


# --- Outcome discrimination (checks 32-33) ---------------------------------


def test_the_three_outcomes_are_distinguishable_without_isinstance(
    gate: SemanticValidationGate, clean_graph: Graph, injector: ViolationInjector
) -> None:
    """Check 32, `C10`, `D1`. Branch on `outcome_kind` only.

    `U8` must tell a real violation from a gate that could not run across a module
    boundary where the union's members are not necessarily imported — and the
    discriminator survives serialization, which `isinstance` does not.
    """
    dirty, _ = _dirty(injector, ViolationShape.DENIED_LINE_WITHOUT_REASON_CODE)
    kinds = {
        gate.validate(clean_graph).outcome_kind,
        gate.validate(dirty).outcome_kind,
        SemanticValidationGate(shapes_text=MALFORMED_TURTLE_SHAPES)
        .validate(clean_graph)
        .outcome_kind,
    }
    assert kinds == set(OutcomeKind), (
        f"the three outcomes are not all reachable: got {kinds}"
    )


def test_a_validation_error_is_never_conformant_and_never_zero_exit(
    clean_graph: Graph,
) -> None:
    """Check 33, `BR2.4`, `FR5.6`.

    Reporting a broken gate as "no violations found" is the failure that would make
    `VC-4` pass while the gate was inert.
    """
    for broken in (
        MALFORMED_TURTLE_SHAPES,
        INVALID_SHACL_SHAPES,
        INVALID_SELECT_SHAPES,
    ):
        outcome = SemanticValidationGate(shapes_text=broken).validate(clean_graph)
        assert outcome.outcome_kind is not OutcomeKind.CONFORMANT
        assert outcome.exit_status != 0
        assert outcome.error_cause


# --- The working set (check 44) ---------------------------------------------


def test_every_gate_fixture_uses_a_small_world() -> None:
    """Check 44, `NFR9.2`, `AC3.3.4`.

    Measured: ~148 s at the default 20,000-claim world, and `VC-4` needs four gate runs.
    A slow suite gets trimmed rather than the world, which is the wrong thing to give
    way — so the ceiling is asserted rather than left to whoever writes the next test.
    """
    assert SMALL_WORLD_CLAIMS <= GATE_WORLD_CEILING

    # AST over this module rather than a substring search over its own text. A
    # substring check fails on the assertion that performs it - the forbidden string
    # appears in the test source - which is the self-referential trap this project
    # already hit once on a source-text scan.
    tree = ast.parse(pathlib.Path(__file__).read_text(encoding="utf-8"))
    unbounded: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
        if name not in {"clean_world", "world_with"}:
            continue
        if not any(kw.arg == "claim_count" for kw in node.keywords):
            unbounded.append(f"line {node.lineno}: {name}() with no claim_count")
    assert not unbounded, (
        f"world builders without an explicit claim_count: {unbounded}. Each would use "
        "the 20,000-claim default, costing roughly 148 s per gate run."
    )


def test_exactly_one_shape_uses_sh_sparql_and_inference_is_off(shapes: Graph) -> None:
    """`BR2.7`, `D1`. Measured: a node-level core constraint is 15.5x faster.

    Two claims, both previously resting on a comment. The first is a COST claim, so its
    failure mode is silent: three more `sh:sparql` shapes would still validate correctly
    and simply make the gate slow enough that `NFR9.2`'s bounded world stops being
    sufficient.
    The second is a CORRECTNESS claim — `BR2.10` requires the disjointness to be
    enforced by the named shape, and `owlrl` was measured NOT to flag it, so switching
    inference on would mask which mechanism is doing the work.
    """
    sparql_shapes = sorted(
        str(subject).rsplit("#", 1)[-1]
        for subject in shapes.subjects(SH.sparql, None)
        if isinstance(subject, URIRef)
    )
    assert sparql_shapes == ["service_date_outside_coverage_span"], (
        f"expected sh:sparql on exactly the coverage-span shape, got {sparql_shapes}. "
        "sh:sparql cost is per focus node; the other three are node-level core "
        "constraints and 15.5x faster."
    )

    gate_source = (UNIT_ROOT / "gate.py").read_text(encoding="utf-8")
    assert 'inference="none"' in gate_source, (
        "the pyshacl call does not pin inference to none; with reasoning enabled it "
        "becomes ambiguous whether BR2.10's named shape or the reasoner detected the "
        "disjointness violation"
    )
    assert "advanced" not in gate_source, (
        "pyshacl advanced mode is referenced; D1 records that the coverage-span shape "
        "needs only plain sh:sparql"
    )


def test_a_slow_gate_reports_progress_at_its_stage_boundaries(
    clean_graph: Graph, capsys: pytest.CaptureFixture[str]
) -> None:
    """`NFR15.1`, `D7`. Asserted rather than described.

    Measured: the gate costs 8.83 s at 1,200 claims and roughly 148 s at 20,000. A
    silent multi-minute pass reads as a hang, which is a credibility problem for a demo
    whose claim is rigour — so the reporting is a requirement, and an untested
    requirement is the kind that quietly stops working.
    """
    SemanticValidationGate(report_progress=True).validate(clean_graph)
    emitted = capsys.readouterr().out
    assert "[gate] loading shapes" in emitted
    assert "[gate] validating" in emitted
    assert "[gate] conformant" in emitted


def test_progress_is_silent_by_default(
    gate: SemanticValidationGate, clean_graph: Graph, capsys: pytest.CaptureFixture[str]
) -> None:
    """NEGATIVE CONTROL for the test above.

    Without it, that test passes against a gate that prints unconditionally — which
    would
    make every other test in this file noisy and would put gate chatter into the CLI's
    own output in `U9`.
    """
    gate.validate(clean_graph)
    assert capsys.readouterr().out == ""
