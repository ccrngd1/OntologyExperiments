"""Manifest independence and integrity: cicd checks 7-9 and 11-17.

THE INDEPENDENCE CHECKS (7-9) ARE THE LOAD-BEARING ONES. `VC-1` proves the
governed answer correct by diffing it against this manifest for a zero diff, and
that only means something if the two sides are genuinely independent. If the
manifest could be built from the warehouse, or from U5's metric definitions, the
zero diff would reduce to "this code agrees with itself" - a tautology that reads
exactly like a proof.

So the independence is checked STRUCTURALLY, statically and at runtime, rather
than being asserted in a document.
"""

from __future__ import annotations

import ast
import inspect
import json
from pathlib import Path

import pytest

from meaninggate.synthetic_data import eligibility
from meaninggate.synthetic_data.generator import (
    DEFINITION_VERSIONS,
    SyntheticWorldGenerator,
)
from meaninggate.synthetic_data.manifest import (
    ManifestAccumulator,
    ManifestIncomplete,
    ManifestMalformed,
    exact_value,
    read,
    serialize,
    write,
)
from meaninggate.synthetic_data.records import GenerationRequest
from tests.synthetic_data._u4_support import UNIT_ROOT, import_closure

_SMALL = 600

# Module name fragments that must never appear in the manifest's or generator's
# import closure. The semantic layer is U5, the warehouse is this unit's own
# DuckDB module, and the ontology is U6.
_FORBIDDEN_FRAGMENTS = ("semantic", "warehouse", "ontology", "graph", "harness")


def _manifest(seed: int = 42):
    return SyntheticWorldGenerator().generate(
        GenerationRequest(seed=seed, claim_count=_SMALL)
    )[1]


def _assert_closure_is_clean(label: str, *roots: Path) -> None:
    closure = import_closure(*roots)
    offenders = sorted(
        name
        for name in closure
        if any(fragment in name for fragment in _FORBIDDEN_FRAGMENTS)
    )
    assert not offenders, (
        f"{label} transitively imports {offenders}. VC-1's zero diff requires the "
        "manifest and the governed answer to be derived by INDEPENDENT routes; an "
        "import here would make the diff compare code against itself."
    )


def test_the_emitter_reaches_neither_warehouse_nor_semantic_layer() -> None:
    """Check 7, `AC9.1.1`. Static import-graph walk rooted at `manifest.py`."""
    _assert_closure_is_clean("manifest.py", UNIT_ROOT / "manifest.py")


def test_no_warehouse_module_in_sys_modules_after_manifest_production() -> None:
    """Check 8, `AC9.1.2`. STRICTLY STRONGER than the static walk.

    A static walk cannot see `importlib.import_module(name)` where `name` is
    computed. This produces a real manifest in a fresh interpreter and then asks
    the interpreter what actually got loaded, which no amount of dynamic
    importing can hide from.
    """
    from tests.synthetic_data._u4_support import run_python

    loaded = run_python(
        "from meaninggate.synthetic_data.generator import SyntheticWorldGenerator\n"
        "from meaninggate.synthetic_data.records import GenerationRequest\n"
        f"SyntheticWorldGenerator().generate("
        f"GenerationRequest(seed=1, claim_count={_SMALL}))\n"
        "import sys\n"
        "print(' '.join(sorted(n for n in sys.modules "
        "if n.startswith('meaninggate'))))\n"
    )
    offenders = [
        name
        for name in loaded.split()
        if any(fragment in name for fragment in _FORBIDDEN_FRAGMENTS)
    ]
    assert not offenders, (
        f"producing a manifest loaded {offenders} into sys.modules. The static "
        "import walk passed, so this was reached dynamically."
    )


def test_the_generator_imports_nothing_from_the_semantic_layer() -> None:
    """Check 9, `D2`, `NFR3.1`. Rooted at BOTH `generator.py` and `eligibility.py`.

    `eligibility.py` holds the six definitions as this unit's OWN inline logic.
    If it imported U5's definitions instead, the manifest and the governed answer
    would both derive from U5's data and the oracle would be circular.
    """
    _assert_closure_is_clean(
        "generator.py and eligibility.py",
        UNIT_ROOT / "generator.py",
        UNIT_ROOT / "eligibility.py",
    )


def test_no_json_float_in_a_produced_manifest(tmp_path: Path) -> None:
    """Check 11, `NFR12.6`. Every number in the file is an int or a string.

    A float's text form is what makes byte-identical reruns fragile, so the rule
    is that counts are integers, money is an integer in minor units, and an exact
    value is a decimal string.
    """
    path = tmp_path / "manifest.json"
    write(_manifest(), path)
    payload = json.loads(path.read_text(encoding="utf-8"))

    floats: list[str] = []

    def walk(node: object, trail: str) -> None:
        if isinstance(node, bool):
            return
        if isinstance(node, float):
            floats.append(f"{trail} = {node!r}")
        elif isinstance(node, dict):
            for key, value in node.items():
                walk(value, f"{trail}.{key}")
        elif isinstance(node, list):
            for index, value in enumerate(node):
                walk(value, f"{trail}[{index}]")

    walk(payload, "$")
    assert not floats, f"float-typed JSON values in the manifest: {floats}"


def test_unrounded_value_equals_repr_of_the_quotient() -> None:
    """Check 12, `NFR3.3`. Recompute and compare EXACTLY, not approximately."""
    manifest = _manifest()
    for definition in manifest.definitions:
        if definition.denominator == 0:
            continue
        expected = repr(definition.numerator / definition.denominator)
        assert definition.unrounded_value == expected, (
            f"{definition.definition_name}: recorded {definition.unrounded_value!r} "
            f"but {definition.numerator}/{definition.denominator} is {expected!r}"
        )


def test_a_zero_denominator_yields_null_with_a_reason() -> None:
    """Check 13, `C4`. An empty population is REPRESENTED, never computed.

    `repr(n/0)` raises, so there is no value to record - which is precisely why a
    null plus an explicit `undefined_reason` is the only honest encoding. A zero
    here would be a publishable-looking number for a population that does not
    exist, which is the defect the governed layer exists to surface.
    """
    accumulator = ManifestAccumulator(1, {"empty_definition": "1.0"})
    accumulator.record_logical_time(0)
    accumulator.record_root_cause(
        "none",
        "none",
        root_cause_relation="none",
        accountable_party_identifier="none",
    )
    # Deliberately record NO membership, leaving the denominator at zero.
    manifest = accumulator.close(
        governed_definition_name="empty_definition", generator_parameters={}
    )

    (definition,) = manifest.definitions
    assert definition.denominator == 0
    assert definition.unrounded_value is None, (
        "an empty population must be represented as null, never as 0.0 - a "
        "well-formatted zero for a population that does not exist is exactly the "
        "defect the governed layer exists to surface"
    )
    assert definition.undefined_reason == "no eligible population"

    # `repr(n/0)` raises, which is WHY the null exists rather than a computation.
    assert exact_value(0, 0) is None
    assert exact_value(1, 4) == repr(0.25)

    # V84 (unit `verification`, SD2): the two identity arguments are keyword-only
    # with no default, so a caller still using the old two-argument form fails
    # loudly instead of writing a manifest without the identity fields.
    parameters = inspect.signature(ManifestAccumulator.record_root_cause).parameters
    for name in ("root_cause_relation", "accountable_party_identifier"):
        assert parameters[name].kind is inspect.Parameter.KEYWORD_ONLY
        assert parameters[name].default is inspect.Parameter.empty
    stale_caller = ManifestAccumulator(1, {"empty_definition": "1.0"})
    with pytest.raises(TypeError):
        stale_caller.record_root_cause("none", "none")  # type: ignore[call-arg]


def test_an_empty_governed_population_is_refused_by_the_generator() -> None:
    """The other half of the test above: represented by the manifest, REFUSED here.

    `close()` represents an empty population faithfully; whether such a world is
    acceptable is the generator's degeneracy guard's call, and it says no. Both
    halves are needed - a manifest that could not represent the case would force
    `close()` to invent a number, and a generator that accepted it would emit an
    oracle with nothing to diff against.
    """
    from meaninggate.synthetic_data.generator import DegenerateWorldError
    from meaninggate.synthetic_data.parameters import (
        LINE_OUTCOME_DENOMINATOR,
        GeneratorParameters,
    )

    weights = dict.fromkeys(
        (
            "duplicate",
            "authorization_defect",
            "other_denial",
            "patient_responsibility",
            "clean_paid",
        ),
        0,
    )
    weights["reversal"] = LINE_OUTCOME_DENOMINATOR
    with pytest.raises(DegenerateWorldError):
        SyntheticWorldGenerator(
            GeneratorParameters(line_outcome_weights=weights)
        ).generate(GenerationRequest(seed=1, claim_count=200))


def test_a_manifest_missing_a_definition_fails_loudly(tmp_path: Path) -> None:
    """Check 14, `NFR3.3`. The check no `schema_version` bump can replace.

    Adding a definition is an ADDITIVE change, so no version changes. A manifest
    left in a working tree across a pull then parses cleanly with fewer
    definitions, and `VC-1`'s zero diff runs against a stale oracle and PASSES.
    """
    path = tmp_path / "manifest.json"
    manifest = _manifest()
    payload = json.loads(serialize(manifest))
    dropped = payload["definitions"].pop()["definition_name"]
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ManifestIncomplete) as caught:
        read(path, expected_definitions=eligibility.DEFINITION_NAMES)
    assert dropped in str(caught.value), (
        "the error must NAME the missing definition; an error saying only "
        "'incomplete' leaves the reader to find which one"
    )


def test_a_complete_manifest_reads_cleanly(tmp_path: Path) -> None:
    """Check 15. NEGATIVE CONTROL for the test above.

    Without it, that test passes against a reader that rejects every manifest.
    """
    path = tmp_path / "manifest.json"
    write(_manifest(), path)
    loaded = read(path, expected_definitions=eligibility.DEFINITION_NAMES)
    assert {d.definition_name for d in loaded.definitions} == set(
        eligibility.DEFINITION_NAMES
    )
    assert serialize(loaded) == path.read_text(encoding="utf-8")


def test_all_four_required_values_are_present() -> None:
    """Check 16, `AC5.1.4`: rate, dollars, root cause, accountable party."""
    manifest = _manifest()
    assert manifest.governed_denial_rate
    assert manifest.dollars_at_risk > 0
    assert manifest.root_cause
    assert manifest.accountable_party
    # The governed rate is the governed definition's value, not a separate figure
    # computed by a second route.
    governed = next(
        d
        for d in manifest.definitions
        if d.definition_name == eligibility.GOVERNED_DEFINITION_NAME
    )
    assert manifest.governed_denial_rate == governed.unrounded_value
    assert governed.version == DEFINITION_VERSIONS[eligibility.GOVERNED_DEFINITION_NAME]


def test_field_count_matches_the_actual_field_count(tmp_path: Path) -> None:
    """Check 17, `AC3.1.1`. The manifest states its own field count.

    The verifier compares fields; without a stated count it cannot tell whether
    it compared ALL of them or merely all the ones it knew about. A verifier that
    compares four fields of a ten-field manifest and reports a zero diff is
    exactly the "guard present but inert" failure this project keeps catching.
    """
    path = tmp_path / "manifest.json"
    manifest = _manifest()
    write(manifest, path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert manifest.field_count == len(payload), (
        f"the manifest states field_count={manifest.field_count} but the written "
        f"object has {len(payload)} top-level fields: {sorted(payload)}"
    )


# --- U8's commit 2 (SD2): the identity fields and the recorded claim count ------------
# Checks V85-V88 of unit `verification`. Written before the change, because C4's
# amended 14-field shape already existed (functional-design Q2, NFR-requirements Q2).


def test_accountable_party_is_the_omitted_health_system() -> None:
    """V85, `BR1.4`: the identifier names the health system the cohort omits.

    Read from the world's own records, a route independent of the accumulator.
    Control: every OTHER health system in the same world fails the same predicate.
    """
    world, manifest = SyntheticWorldGenerator().generate(
        GenerationRequest(seed=42, claim_count=_SMALL)
    )

    def is_the_omitted_health_system(identifier: str) -> bool:
        held = {hs.health_system_identifier for hs in world.health_systems}
        return identifier in held and all(
            identifier not in cohort.member_health_system_identifiers
            for cohort in world.notification_cohorts
        )

    assert is_the_omitted_health_system(manifest.accountable_party_identifier)
    others = [
        hs.health_system_identifier
        for hs in world.health_systems
        if hs.health_system_identifier != manifest.accountable_party_identifier
    ]
    assert others, "the world must hold other health systems for the control"
    assert not any(is_the_omitted_health_system(other) for other in others)
    absent_name = next(
        hs.health_system_name
        for hs in world.health_systems
        if hs.health_system_identifier == manifest.accountable_party_identifier
    )
    assert manifest.accountable_party == absent_name
    assert manifest.root_cause_relation == "authorization_request_for_cohort_member"


def test_manifest_identifier_is_deterministic_and_distinct() -> None:
    """V86, `TC-7`: equal at one seed and size; different across seeds and sizes."""
    first = _manifest(seed=42)
    again = _manifest(seed=42)
    assert first.manifest_identifier == again.manifest_identifier
    assert first.manifest_identifier == (
        f"ground-truth-manifest:seed-42:claims-{_SMALL}"
    )
    assert _manifest(seed=7).manifest_identifier != first.manifest_identifier
    other_size = SyntheticWorldGenerator().generate(
        GenerationRequest(seed=42, claim_count=_SMALL + 1)
    )[1]
    assert other_size.manifest_identifier != first.manifest_identifier


@pytest.mark.parametrize(
    "field",
    ["root_cause_relation", "accountable_party_identifier", "manifest_identifier"],
)
def test_read_requires_each_identity_field(field: str, tmp_path: Path) -> None:
    """V87, `SD2`: a stale payload without one of the three fields is loud.

    The control is check 15, unchanged, which round-trips all fourteen.
    """
    path = tmp_path / "manifest.json"
    payload = json.loads(serialize(_manifest()))
    del payload[field]
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ManifestMalformed) as caught:
        read(path, expected_definitions=eligibility.DEFINITION_NAMES)
    assert field in str(caught.value)


def test_the_resolved_claim_count_is_recorded() -> None:
    """V88, `BR1.6` (decided Q2): the claim count actually generated is recorded.

    Control: a request with `claim_count=None` records the configured default, so the
    default world's manifest changes only by the three new fields.
    """
    from meaninggate.synthetic_data.parameters import GeneratorParameters

    small = SyntheticWorldGenerator().generate(
        GenerationRequest(seed=7, claim_count=400)
    )[1]
    assert small.generator_parameters["claim_count"] == 400
    assert small.counts["claims"] == 400

    # About 0.9 s: generation only, no warehouse and no graph.
    default = SyntheticWorldGenerator().generate(
        GenerationRequest(seed=7, claim_count=None)
    )[1]
    assert GeneratorParameters().claim_count == 20000
    assert default.generator_parameters["claim_count"] == 20000
    assert default.counts["claims"] == 20000


def test_dollars_at_risk_sums_charges_over_the_first_pass_denied_population() -> None:
    """Human decision 2026-09-28 (option A): the dollar figure's population.

    Dollars at risk is the charged amount summed over the first-pass denied
    service-line population: the governed definition's NUMERATOR - denied lines,
    patient responsibility not counted, the first-pass exclusions applied. It is
    recomputed here from the world's records through this unit's own eligibility
    rules, never through the semantic layer.

    Control: the earlier rule (authorization-defect lines only) gives a different
    figure on the same world, so this test fails against it.
    """
    world, manifest = SyntheticWorldGenerator().generate(
        GenerationRequest(seed=7, claim_count=300)
    )
    claims = {claim.claim_identifier: claim for claim in world.claims}
    first_pass_denied = [
        line
        for line in world.claim_lines
        if eligibility.evaluate(
            eligibility.GOVERNED_DEFINITION_NAME, claims[line.claim_identifier], line
        ).in_numerator
    ]
    governed = next(
        d
        for d in manifest.definitions
        if d.definition_name == eligibility.GOVERNED_DEFINITION_NAME
    )
    assert len(first_pass_denied) == governed.numerator
    assert manifest.dollars_at_risk == sum(
        line.charge_amount for line in first_pass_denied
    )
    authorization_defect_only = sum(
        line.charge_amount
        for line in world.claim_lines
        if line.carc in eligibility.AUTHORIZATION_DEFECT_CARCS
    )
    assert authorization_defect_only != manifest.dollars_at_risk


# --- loop-back 1 step 55: BR2.1's evidence, the accumulator is push-only -------------


def _reader_methods(class_node: ast.ClassDef) -> list[str]:
    """Every method other than `close` that RETURNS a value: a reader.

    A reader is what would make a pull design representable, and a pull design
    would let the manifest be recomputed from the generated data after the fact.
    `close` is excluded because emitting the finished manifest is the terminal
    push, not a read during generation.
    """
    return [
        item.name
        for item in class_node.body
        if isinstance(item, ast.FunctionDef)
        and item.name != "close"
        and any(
            isinstance(node, ast.Return) and node.value is not None
            for node in ast.walk(item)
        )
    ]


def test_the_accumulator_is_push_only_with_no_reader_and_no_world() -> None:
    """`BR2.1`'s evidence (loop-back 1 step 55): a pull design is unrepresentable.

    Every public method either RECORDS one eligibility decision as it is made or
    closes and emits. There is no getter, no query method, and no attribute holding
    the world, so the manifest cannot be recomputed from the generated data - which
    is what keeps `VC-1`'s zero diff a comparison of two INDEPENDENT routes rather
    than of code against itself.

    No source change: the property already held and had no named assertion.

    Controls: a planted reader is flagged by the same scan, and the state scan is
    asserted non-empty, so it cannot pass by finding nothing.
    """
    tree = ast.parse((UNIT_ROOT / "manifest.py").read_text(encoding="utf-8"))
    (class_node,) = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.ClassDef) and node.name == "ManifestAccumulator"
    ]
    public = sorted(
        item.name
        for item in class_node.body
        if isinstance(item, ast.FunctionDef) and not item.name.startswith("_")
    )
    assert public == [
        "close",
        "record_count",
        "record_definition_membership",
        "record_dollars_at_risk",
        "record_logical_time",
        "record_root_cause",
    ]
    assert all(name == "close" or name.startswith("record_") for name in public)
    assert _reader_methods(class_node) == []

    accumulator = ManifestAccumulator(7, dict(DEFINITION_VERSIONS))
    held = vars(accumulator)
    assert held, "the state scan found nothing, so it would prove nothing"
    assert all(
        isinstance(value, int | str | bool | dict | type(None))
        for value in held.values()
    ), held
    assert not any(hasattr(value, "claims") for value in held.values()), held

    planted = ast.parse(
        "class ManifestAccumulator:\n"
        "    def numerator_for(self, name):\n"
        "        return self._numerators[name]\n"
    )
    (planted_class,) = [
        node for node in ast.walk(planted) if isinstance(node, ast.ClassDef)
    ]
    assert _reader_methods(planted_class) == ["numerator_for"]
