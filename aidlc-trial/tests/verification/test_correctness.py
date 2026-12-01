"""Checks V33-V39: correctness against the oracle (`SD9`).

V33, V34, V37 and V39 were written before `manifest_comparison.py`, because the
ground-truth manifest is the oracle and its shape (`C4`, 14 fields) already existed.
Every comparison here must be able to fail in BOTH directions: an integer that differs
under an agreeing string, and a string that differs under agreeing integers.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from pathlib import Path

import pytest

from meaninggate.ontology.terms import CohortIdentifier, ExpectedRelation
from meaninggate.ontology.traversal import AbsenceFinding
from meaninggate.semantic_layer.result import MetricResultRecord
from meaninggate.synthetic_data.generator import SyntheticWorldGenerator
from meaninggate.synthetic_data.manifest import (
    MANIFEST_TOP_LEVEL_FIELDS,
    DefinitionGroundTruth,
    GroundTruthManifest,
    exact_value,
    write,
)
from meaninggate.synthetic_data.records import GenerationRequest
from meaninggate.verification.manifest_comparison import (
    ENVELOPE_FIELDS,
    ManifestFieldAccounting,
    ManifestReading,
    claim_path_answer_finding,
    governed_answer_finding,
    read_manifest,
    six_definitions_finding,
)
from meaninggate.verification.provenance import ClaimProvenance
from tests.verification._support import (
    SIX_DEFINITION_NAMES,
    answer_from,
    planted_money_record,
    planted_ratio_record,
)

PLANTED_COUNTS = {
    "naive_header_with_front_end_rejections": (75, 300),
    "header_grain_with_duplicates_and_reversals": (64, 289),
    "line_grain_with_patient_responsibility_duplicates_and_reversals": (101, 581),
    "line_grain_excluding_reversals_and_duplicates": (70, 530),
    "first_pass_line_denial_rate": (56, 530),
    "authorization_defect_slice": (29, 530),
}
PLANTED_DOLLARS = 2_494_377
PARTY = "HS0007"


def _provenance(record: MetricResultRecord) -> ClaimProvenance:
    return ClaimProvenance(
        str(record.metric_version),
        record.graph_path_identifier,
        record.policy_citation_identifier,
        str(record.lineage_identifier),
    )


@dataclass(frozen=True)
class PlantedClaimPath:
    """A planted claim-path evaluation: the values the comparison reads."""

    governed_rate_record: MetricResultRecord
    dollars_at_risk_record: MetricResultRecord
    six_definition_records: tuple[MetricResultRecord, ...]
    absence_finding: AbsenceFinding | None
    verified_provenances: frozenset[ClaimProvenance] = frozenset()
    field_provenances: dict[str, ClaimProvenance] = field(default_factory=dict)


def planted_claim_path(**changes) -> PlantedClaimPath:
    six = tuple(
        planted_ratio_record(
            name,
            *PLANTED_COUNTS[name],
            version="4.2" if name.startswith("first") else "1.0",
        )
        for name in SIX_DEFINITION_NAMES
    )
    governed = next(
        r for r in six if r.metric_name.value == "first_pass_line_denial_rate"
    )
    dollars = planted_money_record(PLANTED_DOLLARS)
    finding = AbsenceFinding(
        absence_finding_identifier="absence:NC0002",
        expected_relation=ExpectedRelation.AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER,
        cohort_identifier=CohortIdentifier("NC0002"),
        conclusion="the prior-notification requirement was not met",
        accountable_party=PARTY,
        graph_path_identifier="path:absence:NC0002:HS0007",
    )
    absence = replace(
        _provenance(governed), graph_path_identifier=finding.graph_path_identifier
    )
    path = PlantedClaimPath(
        governed_rate_record=governed,
        dollars_at_risk_record=dollars,
        six_definition_records=six,
        absence_finding=finding,
        verified_provenances=frozenset(
            {_provenance(governed), _provenance(dollars), absence}
        ),
        field_provenances={
            "governed_denial_rate": _provenance(governed),
            "dollars_at_risk": _provenance(dollars),
            "root_cause_relation": absence,
            "accountable_party_identifier": absence,
        },
    )
    return replace(path, **changes)


def planted_manifest(**changes) -> GroundTruthManifest:
    definitions = tuple(
        DefinitionGroundTruth(
            definition_name=name,
            version="4.2" if name.startswith("first") else "1.0",
            numerator=numerator,
            denominator=denominator,
            unrounded_value=exact_value(numerator, denominator),
            undefined_reason=None,
        )
        for name, (numerator, denominator) in sorted(PLANTED_COUNTS.items())
    )
    manifest = GroundTruthManifest(
        schema_version=1,
        seed=7,
        generated_at_logical_time=1,
        field_count=14,
        governed_denial_rate=exact_value(56, 530),
        dollars_at_risk=PLANTED_DOLLARS,
        root_cause="prior-notification requirement not met",
        accountable_party="Invented Health System",
        root_cause_relation="authorization_request_for_cohort_member",
        accountable_party_identifier=PARTY,
        manifest_identifier="ground-truth-manifest:seed-7:claims-300",
        generator_parameters={"claim_count": 300},
        counts={"claims": 300},
        definitions=definitions,
    )
    return replace(manifest, **changes)


def planted_reading(manifest: GroundTruthManifest | None = None, extra=()):
    return ManifestReading(
        manifest or planted_manifest(),
        frozenset(MANIFEST_TOP_LEVEL_FIELDS) | frozenset(extra),
    )


REQUEST = GenerationRequest(seed=7, claim_count=300)


def _as_tuple(provenance: ClaimProvenance) -> tuple[str, str, str, str]:
    return (
        provenance.metric_version,
        provenance.graph_path_identifier,
        provenance.policy_citation_identifier,
        provenance.lineage_identifier,
    )


@pytest.mark.parametrize(
    "case",
    [
        "agreeing",
        "integer_differs",
        "string_differs",
        "dollars_differs",
        "party_differs",
        "null_finding",
        "undefined_record",
    ],
)
def test_answer_fields_are_compared_exactly_both_ways(case: str) -> None:
    """V33 (`BR1.4`, `NFR3.1`): exact, both ways, and by identity.

    The controls are the one-sided cases: the string agrees and an integer differs;
    the integers agree and the string differs. Either passing would show the
    comparison is one-sided.
    """
    path = planted_claim_path()
    manifest = planted_manifest()
    governed = path.governed_rate_record
    expected_difference: str | None = None
    if case == "integer_differs":
        # 56/530 and 112/1060 have the same quotient, so the string still agrees.
        path = replace(
            path,
            governed_rate_record=planted_ratio_record(
                "first_pass_line_denial_rate", 112, 1060, version="4.2"
            ),
        )
        assert (
            repr(path.governed_rate_record.unrounded_value)
            == manifest.governed_denial_rate
        )
        expected_difference = "governed_denial_rate"
    elif case == "string_differs":
        manifest = replace(manifest, governed_denial_rate="0.1056603773584906")
        assert governed.numerator == 56
        expected_difference = "governed_denial_rate"
    elif case == "dollars_differs":
        path = replace(
            path, dollars_at_risk_record=planted_money_record(PLANTED_DOLLARS + 1)
        )
        expected_difference = "dollars_at_risk"
    elif case == "party_differs":
        manifest = replace(manifest, accountable_party_identifier="HS0003")
        expected_difference = "accountable_party_identifier"
    elif case == "null_finding":
        path = replace(path, absence_finding=None)
        expected_difference = "root_cause_relation"
    elif case == "undefined_record":
        path = replace(
            path,
            governed_rate_record=planted_ratio_record(
                "first_pass_line_denial_rate", 0, 0, version="4.2"
            ),
        )
        expected_difference = "governed_denial_rate"

    finding = claim_path_answer_finding(path, planted_reading(manifest), REQUEST)
    if expected_difference is None:
        assert finding.differences == ()
        assert finding.details[0].startswith("governed claim path (U5 records")
        assert "4 of 4 answer fields compared" in finding.details
        assert "14 of 14 manifest fields accounted for" in finding.details
    else:
        assert expected_difference in finding.differences
    if case == "null_finding":
        assert "accountable_party_identifier" in finding.differences


def test_six_definitions_are_matched_by_name() -> None:
    """V34 (`BR1.8`, `NFR3.2`): by name, never by position; undefined needs both.

    Controls: the manifest's definitions reordered still PASS; one side undefined
    FAILS; both undefined with different reasons FAIL.
    """
    path = planted_claim_path()
    manifest = planted_manifest()
    assert (
        six_definitions_finding(path.six_definition_records, manifest).differences == ()
    )
    reversed_manifest = replace(
        manifest, definitions=tuple(reversed(manifest.definitions))
    )
    agreeing = six_definitions_finding(path.six_definition_records, reversed_manifest)
    assert agreeing.differences == ()
    assert "6 of 6 numerators and denominators match exactly" in agreeing.details

    name = "authorization_defect_slice"
    one_side = tuple(
        planted_ratio_record(name, 0, 0) if r.metric_name.value == name else r
        for r in path.six_definition_records
    )
    assert six_definitions_finding(one_side, manifest).differences == (name,)

    undefined_truth = tuple(
        replace(
            d,
            numerator=0,
            denominator=0,
            unrounded_value=None,
            undefined_reason="a different reason",
        )
        if d.definition_name == name
        else d
        for d in manifest.definitions
    )
    both = six_definitions_finding(
        one_side, replace(manifest, definitions=undefined_truth)
    )
    assert both.differences == (name,)
    same_reason = tuple(
        replace(d, undefined_reason="no eligible population")
        if d.definition_name == name
        else d
        for d in undefined_truth
    )
    assert (
        six_definitions_finding(
            one_side, replace(manifest, definitions=same_reason)
        ).differences
        == ()
    )


def test_every_manifest_field_is_accounted_for(tmp_path: Path) -> None:
    """V37 (`BR1.6`, `NFR3.5`): 14 of 14 on a real manifest; every drift is loud.

    Controls: a planted extra field fails, naming it; `field_count` off by one fails;
    an answer stating three of four fields fails; a recorded claim count of 20000
    against a request for 400 fails.
    """
    _, manifest = SyntheticWorldGenerator().generate(REQUEST)
    path = tmp_path / "ground-truth-manifest.json"
    write(manifest, path)
    reading = read_manifest(path)
    accounting = ManifestFieldAccounting.of(
        reading.present_field_names, manifest.field_count
    )
    assert accounting.accounted_count == 14 == manifest.field_count
    assert accounting.unaccounted_field_names == frozenset()
    assert set(ENVELOPE_FIELDS) | {
        "definitions",
        "seed",
        "generator_parameters",
        "governed_denial_rate",
        "dollars_at_risk",
        "root_cause_relation",
        "accountable_party_identifier",
    } == set(json.loads(path.read_text()))

    claim_path = planted_claim_path()
    extra = claim_path_answer_finding(
        claim_path, planted_reading(extra={"hidden_field"}), REQUEST
    )
    assert "unaccounted hidden_field" in extra.differences
    assert any(line.startswith("hidden_field:") for line in extra.details)

    off_by_one = claim_path_answer_finding(
        claim_path, planted_reading(planted_manifest(field_count=13)), REQUEST
    )
    assert "field_count" in off_by_one.differences

    rate, dollars, absence = (
        claim_path.field_provenances[f]
        for f in ("governed_denial_rate", "dollars_at_risk", "root_cause_relation")
    )
    three = answer_from("run-1:governed:01", [_as_tuple(rate), _as_tuple(absence)])
    stated = governed_answer_finding(claim_path, planted_reading(), REQUEST, [three])
    assert "run-1:governed:01 compares 3 of 4 answer fields" in stated.differences
    assert "run-1:governed:01 dollars_at_risk: not stated by the governed answer" in (
        stated.details
    )
    four = answer_from(
        "run-1:governed:01", [_as_tuple(p) for p in (rate, dollars, absence)]
    )
    assert (
        governed_answer_finding(
            claim_path, planted_reading(), REQUEST, [four]
        ).differences
        == ()
    )

    stale_count = claim_path_answer_finding(
        claim_path,
        planted_reading(planted_manifest(generator_parameters={"claim_count": 20000})),
        GenerationRequest(seed=7, claim_count=400),
    )
    assert "generator_parameters.claim_count" in stale_count.differences


def test_every_claim_is_bound_to_a_verified_provenance() -> None:
    """V39 (`BR1.5`, `NFR4.2`): every claim bound, by its full provenance.

    Controls: a claim whose provenance is not verified is named by its marker; an
    answer omitting the dollar figure compares 3 of 4 and fails.
    """
    path = planted_claim_path()
    provenances = [
        path.field_provenances[f]
        for f in ("governed_denial_rate", "dollars_at_risk", "root_cause_relation")
    ]
    as_tuple = [
        (
            p.metric_version,
            p.graph_path_identifier,
            p.policy_citation_identifier,
            p.lineage_identifier,
        )
        for p in provenances
    ]
    answers = [answer_from(f"run-1:governed:0{n}", as_tuple) for n in (1, 2, 3)]
    bound = governed_answer_finding(path, planted_reading(), REQUEST, answers)
    assert bound.differences == ()

    forged = as_tuple[:2] + [as_tuple[2][:3] + ("lin-forged",)]
    unbound = governed_answer_finding(
        path, planted_reading(), REQUEST, [answer_from("run-1:governed:01", forged)]
    )
    assert "unverified claim run-1:governed:01 [3]" in unbound.differences

    no_dollars = [as_tuple[0], as_tuple[2]]
    three = governed_answer_finding(
        path, planted_reading(), REQUEST, [answer_from("run-1:governed:01", no_dollars)]
    )
    assert "3 of 4 answer fields compared" in three.details
    assert three.differences

    none = governed_answer_finding(path, planted_reading(), REQUEST, [])
    assert "no governed answer" in none.differences


def _mutated_registry():
    """U5's registry with ONE exclusion of the governed definition removed.

    Dropping the duplicate-submission exclusion admits every duplicate line into
    `first_pass_line_denial_rate`'s population, so at least one eligibility outcome
    changes whenever the world holds a duplicate.
    """
    from meaninggate.semantic_layer import definitions as definition_module
    from meaninggate.semantic_layer.registry import MetricDefinitionRegistry
    from meaninggate.semantic_layer.terms import MetricName

    governed = MetricName.FIRST_PASS_LINE_DENIAL_RATE
    original = next(
        d for d in definition_module.ALL_DEFINITIONS if d.metric is governed
    )
    mutated = replace(
        original,
        exclusions=original.exclusions[:1],
        exclusion_descriptions=original.exclusion_descriptions[:1],
    )
    return MetricDefinitionRegistry(
        tuple(
            mutated if d.metric is governed else d
            for d in definition_module.ALL_DEFINITIONS
        )
    )


def test_correctness_rows_fail_through_a_mutated_executor(tmp_path: Path) -> None:
    """V35 (`BR1.9`, `NFR3.3`): the zero diff is proved able to fail.

    FIRST, the mutation must change a numerator or denominator relative to the
    unmutated executor: a mutation that changes nothing fails here, loudly, rather
    than letting the rows below pass vacuously. Only then are both correctness rows
    asserted FAIL, with a non-zero difference, against the unmutated manifest.
    """
    from meaninggate.verification.claim_path import evaluate_claim_path
    from tests.verification._support import build_claim_path_world

    clean = build_claim_path_world(manifest_directory=tmp_path)
    mutated = build_claim_path_world(registry=_mutated_registry())
    clean_record = evaluate_claim_path(clean.handles).governed_rate_record
    mutated_evaluation = evaluate_claim_path(mutated.handles)
    mutated_record = mutated_evaluation.governed_rate_record
    assert (mutated_record.numerator, mutated_record.denominator) != (
        clean_record.numerator,
        clean_record.denominator,
    ), "THE MUTATION CHANGED NOTHING: the rows below would pass vacuously"

    assert clean.manifest_path is not None
    reading = read_manifest(clean.manifest_path)
    answer = claim_path_answer_finding(
        mutated_evaluation, reading, clean.generation_request
    )
    assert "governed_denial_rate" in answer.differences
    six = six_definitions_finding(
        mutated_evaluation.six_definition_records, reading.manifest
    )
    assert six.differences == ("first_pass_line_denial_rate",)

    agreeing = claim_path_answer_finding(
        evaluate_claim_path(clean.handles), reading, clean.generation_request
    )
    assert agreeing.differences == ()


def test_an_empty_population_is_fail_never_zero() -> None:
    """V38 (`BR1.3`, `NFR3.6`): an undefined governed record is FAIL, never zero.

    U3's degeneracy guard refuses an empty governed world, so a stub executor is the
    only route. Control: the same stub with a defined record passes.
    """
    from meaninggate.ontology.terms import PolicyIdentifier
    from meaninggate.verification.catalogue import CheckIdentifier
    from meaninggate.verification.claim_path import evaluate_claim_path
    from meaninggate.verification.report import settle
    from meaninggate.verification.request import GovernedClaimPathHandles
    from tests.verification._support import StubExecutor, StubTraversal

    planted = planted_claim_path()
    records = {r.metric_name.value: r for r in planted.six_definition_records}
    records["dollars_at_risk"] = planted.dollars_at_risk_record

    def handles(record_set):
        return GovernedClaimPathHandles(
            metric_executor=StubExecutor(record_set),
            graph_traversal=StubTraversal(planted.absence_finding, None),
            governed_cohort_identifier=CohortIdentifier("NC0002"),
            governed_policy_identifier=PolicyIdentifier("UMP0002"),
        )

    identifier = CheckIdentifier.GOVERNED_CLAIM_PATH_MATCHES_GROUND_TRUTH_MANIFEST
    defined = evaluate_claim_path(handles(records))
    assert (
        settle(
            identifier, claim_path_answer_finding(defined, planted_reading(), REQUEST)
        ).state.value
        == "PASS"
    )

    empty = dict(records)
    empty["first_pass_line_denial_rate"] = planted_ratio_record(
        "first_pass_line_denial_rate", 0, 0, version="4.2"
    )
    row = settle(
        identifier,
        claim_path_answer_finding(
            evaluate_claim_path(handles(empty)), planted_reading(), REQUEST
        ),
    )
    assert row.state.value == "FAIL"
    governed_line = next(d for d in row.details if d.startswith("governed_denial_rate"))
    assert "first_pass_line_denial_rate undefined" in governed_line


MANIFEST_DEFECTS = [
    "ManifestNotFound",
    "ManifestMalformed",
    "ManifestVersionMismatch",
    "ManifestIncomplete",
    "ManifestInconsistent",
]


@pytest.mark.parametrize("error_class", MANIFEST_DEFECTS)
def test_a_manifest_read_failure_is_fatal_and_never_a_row(
    error_class: str, tmp_path: Path
) -> None:
    """V36 (`BR1.1`, `NFR3.4`): each of U3's five typed errors propagates unchanged.

    It propagates from the verifier's entry point, and no report exists.
    """
    from meaninggate.synthetic_data import manifest as manifest_module
    from meaninggate.verification.verifier import verify_full_run
    from tests.verification._support import (
        correct_stub_gate,
        stub_full_run_request,
        stub_gate_worlds,
    )

    request = stub_full_run_request(tmp_path)
    path = request.manifest_path
    payload = json.loads(path.read_text(encoding="utf-8"))
    if error_class == "ManifestNotFound":
        path.unlink()
    elif error_class == "ManifestMalformed":
        path.write_text("{not json", encoding="utf-8")
    elif error_class == "ManifestVersionMismatch":
        path.write_text(json.dumps({**payload, "schema_version": 2}), encoding="utf-8")
    elif error_class == "ManifestIncomplete":
        payload["definitions"] = payload["definitions"][:-1]
        path.write_text(json.dumps(payload), encoding="utf-8")
    else:
        payload["definitions"][0]["unrounded_value"] = "0.5"
        path.write_text(json.dumps(payload), encoding="utf-8")

    worlds = stub_gate_worlds()
    gate = correct_stub_gate(worlds)
    report = None
    with pytest.raises(getattr(manifest_module, error_class)):
        report = verify_full_run(
            request,
            gate_factory=lambda progress: gate,
            gate_worlds_builder=lambda seed: worlds,
        )
    assert report is None
    assert gate.calls == [], "the gate ran before the oracle was read"
