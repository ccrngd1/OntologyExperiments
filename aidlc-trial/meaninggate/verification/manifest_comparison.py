"""Correctness against the oracle: the answer fields and the six definitions (`SD9`).

The ground-truth manifest is READ, through U3's reader, and never produced,
recomputed or supplemented here (`BR1.2`). The oracle's five typed read errors
propagate unchanged: nothing here names them in an `except` (`BR1.1`).

Every comparison is exact. Integers are compared first and win; the `repr` string is
compared second. Root cause and accountable party are compared by IDENTITY, because
the manifest's display text and the traversal's text denote the same health system
without being string-equal (`BR1.4`). Every top-level manifest field is accounted for,
either as compared or as recorded envelope, so a comparison whose scope silently
shrinks fails rather than passing (`BR1.6`).
"""

from __future__ import annotations

import json
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from meaninggate.synthetic_data.manifest import read as read_ground_truth_manifest
from meaninggate.synthetic_data.parameters import GeneratorParameters
from meaninggate.verification.provenance import ClaimProvenance
from meaninggate.verification.report import Finding
from meaninggate.verification.request import GovernedAnswerView

if TYPE_CHECKING:  # pragma: no cover - typing only
    from meaninggate.ontology.traversal import AbsenceFinding
    from meaninggate.semantic_layer.result import MetricResultRecord
    from meaninggate.synthetic_data.manifest import GroundTruthManifest
    from meaninggate.synthetic_data.records import GenerationRequest

#: This unit's own spelling of U5's six definition names (`BR1.1`, `BR1.8`), never
#: read from the manifest itself.
EXPECTED_DEFINITION_NAMES: tuple[str, ...] = (
    "naive_header_with_front_end_rejections",
    "header_grain_with_duplicates_and_reversals",
    "line_grain_with_patient_responsibility_duplicates_and_reversals",
    "line_grain_excluding_reversals_and_duplicates",
    "first_pass_line_denial_rate",
    "authorization_defect_slice",
)
GOVERNED_DEFINITION_NAME = "first_pass_line_denial_rate"

#: The four answer fields (`BR1.4`).
ANSWER_FIELDS: tuple[str, ...] = (
    "governed_denial_rate",
    "dollars_at_risk",
    "root_cause_relation",
    "accountable_party_identifier",
)
#: Every compared field: the answer fields, the definitions, and the two fields the
#: run's generation request is compared with (`BR1.6`, decided `Q2`).
COMPARED_FIELDS: tuple[str, ...] = ANSWER_FIELDS + (
    "definitions",
    "seed",
    "generator_parameters",
)
#: The recorded envelope, each field with its reason (`BR1.6`, decided `Q3`).
ENVELOPE_FIELDS: dict[str, str] = {
    "schema_version": "checked on read by U3's reader",
    "field_count": "checked here: it must equal the accounted field count",
    "counts": "a description of the world, not a truth claim about the answer",
    "generated_at_logical_time": "a logical tick, not a truth claim",
    "root_cause": "display text of root_cause_relation",
    "accountable_party": "display text of accountable_party_identifier",
    "manifest_identifier": "provenance of the manifest itself",
}
FIRST_DETAIL = (
    "governed claim path (U5 records, U4 traversal) vs ground-truth manifest "
    "(U3, emitted during generation)"
)


class ClaimPathValues(Protocol):
    """What the comparison reads from one model-free claim-path evaluation."""

    @property
    def governed_rate_record(self) -> MetricResultRecord: ...

    @property
    def dollars_at_risk_record(self) -> MetricResultRecord: ...

    @property
    def six_definition_records(self) -> Sequence[MetricResultRecord]: ...

    @property
    def absence_finding(self) -> AbsenceFinding | None: ...

    @property
    def verified_provenances(self) -> Collection[ClaimProvenance]: ...

    @property
    def field_provenances(self) -> Mapping[str, ClaimProvenance]: ...


@dataclass(frozen=True, slots=True)
class ManifestFieldAccounting:
    """How every top-level manifest field was used (decided `Q3`)."""

    manifest_field_count: int
    manifest_field_names: frozenset[str]
    compared_field_names: frozenset[str]
    envelope_field_names: frozenset[str]
    unaccounted_field_names: frozenset[str]

    @classmethod
    def of(cls, present: Collection[str], field_count: int) -> ManifestFieldAccounting:
        names = frozenset(present)
        compared = names & frozenset(COMPARED_FIELDS)
        envelope = names & frozenset(ENVELOPE_FIELDS)
        return cls(
            manifest_field_count=field_count,
            manifest_field_names=names,
            compared_field_names=compared,
            envelope_field_names=envelope,
            unaccounted_field_names=names - compared - envelope,
        )

    @property
    def accounted_count(self) -> int:
        return len(self.compared_field_names | self.envelope_field_names)


@dataclass(frozen=True, slots=True)
class ManifestReading:
    """The oracle as read: U3's object, and the top-level keys actually present."""

    manifest: GroundTruthManifest
    present_field_names: frozenset[str]


def read_manifest(path: Path) -> ManifestReading:
    """U3's fail-closed reader, then the file's own top-level keys, read-only."""
    manifest = read_ground_truth_manifest(
        path, expected_definitions=EXPECTED_DEFINITION_NAMES
    )
    keys = json.loads(path.read_text(encoding="utf-8")).keys()
    return ManifestReading(manifest, frozenset(keys))


@dataclass(frozen=True, slots=True)
class FieldComparison:
    field_name: str
    expected: str
    observed: str
    agrees: bool

    def line(self) -> str:
        verdict = "agrees" if self.agrees else "differs"
        return (
            f"{self.field_name}: manifest {self.expected}, governed {self.observed} "
            f"({verdict})"
        )


def _rate_text(record: MetricResultRecord) -> str:
    if record.unrounded_value is None:
        return (
            f"{record.numerator}/{record.denominator} undefined "
            f"({record.undefined_reason})"
        )
    return f"{record.numerator}/{record.denominator} = {record.unrounded_value!r}"


def _governed_rate_comparison(
    values: ClaimPathValues, manifest: GroundTruthManifest
) -> FieldComparison:
    record = values.governed_rate_record
    truth = next(
        d for d in manifest.definitions if d.definition_name == GOVERNED_DEFINITION_NAME
    )
    expected = (
        f"{truth.numerator}/{truth.denominator} = {manifest.governed_denial_rate}"
    )
    if record.unrounded_value is None:
        return FieldComparison(
            "governed_denial_rate",
            expected,
            f"{record.metric_name.value} undefined ({record.undefined_reason})",
            False,
        )
    integers = (record.numerator, record.denominator) == (
        truth.numerator,
        truth.denominator,
    )
    text = repr(record.unrounded_value) == manifest.governed_denial_rate
    return FieldComparison(
        "governed_denial_rate", expected, _rate_text(record), integers and text
    )


def answer_field_comparisons(
    values: ClaimPathValues, manifest: GroundTruthManifest
) -> tuple[FieldComparison, ...]:
    """The four answer fields, each compared exactly (`BR1.4`)."""
    dollars = values.dollars_at_risk_record
    finding = values.absence_finding
    return (
        _governed_rate_comparison(values, manifest),
        FieldComparison(
            "dollars_at_risk",
            str(manifest.dollars_at_risk),
            "undefined"
            if dollars.amount_minor_units is None
            else str(dollars.amount_minor_units),
            dollars.amount_minor_units is not None
            and dollars.amount_minor_units == manifest.dollars_at_risk,
        ),
        FieldComparison(
            "root_cause_relation",
            manifest.root_cause_relation,
            "no absence finding"
            if finding is None
            else finding.expected_relation.value,
            finding is not None
            and finding.expected_relation.value == manifest.root_cause_relation,
        ),
        FieldComparison(
            "accountable_party_identifier",
            manifest.accountable_party_identifier,
            "no absence finding" if finding is None else finding.accountable_party,
            finding is not None
            and finding.accountable_party == manifest.accountable_party_identifier,
        ),
    )


def resolved_claim_count(request: GenerationRequest) -> int:
    """The claim count the run actually generated (decided `Q2`)."""
    if request.claim_count is not None:
        return request.claim_count
    return GeneratorParameters().claim_count


def _accounting_lines(
    reading: ManifestReading, request: GenerationRequest
) -> tuple[list[str], list[str]]:
    manifest = reading.manifest
    accounting = ManifestFieldAccounting.of(
        reading.present_field_names, manifest.field_count
    )
    lines: list[str] = []
    differences: list[str] = []
    seed_agrees = manifest.seed == request.seed
    lines.append(
        f"seed: manifest {manifest.seed}, generation request {request.seed} "
        f"({'agrees' if seed_agrees else 'differs'})"
    )
    if not seed_agrees:
        differences.append("seed")
    recorded = manifest.generator_parameters.get("claim_count")
    requested = resolved_claim_count(request)
    count_agrees = recorded == requested
    lines.append(
        f"generator_parameters.claim_count: manifest {recorded}, generation request "
        f"{requested} ({'agrees' if count_agrees else 'differs'})"
    )
    if not count_agrees:
        differences.append("generator_parameters.claim_count")
    for name in sorted(accounting.unaccounted_field_names):
        lines.append(f"{name}: neither compared nor recorded envelope")
        differences.append(f"unaccounted {name}")
    lines.append(
        f"{accounting.accounted_count} of {accounting.manifest_field_count} manifest "
        "fields accounted for"
    )
    if accounting.accounted_count != accounting.manifest_field_count:
        differences.append("field_count")
    if accounting.accounted_count != len(accounting.manifest_field_names):
        differences.append("unaccounted fields")
    return lines, differences


def claim_path_answer_finding(
    values: ClaimPathValues, reading: ManifestReading, request: GenerationRequest
) -> Finding:
    """`governed_claim_path_matches_ground_truth_manifest` (model-free)."""
    comparisons = answer_field_comparisons(values, reading.manifest)
    accounting_lines, differences = _accounting_lines(reading, request)
    differences = [c.field_name for c in comparisons if not c.agrees] + differences
    lines = [FIRST_DETAIL, *(c.line() for c in comparisons)]
    lines.append(f"{len(comparisons)} of {len(ANSWER_FIELDS)} answer fields compared")
    lines.extend(accounting_lines)
    return Finding(
        expected="the four answer fields exactly as the manifest records them",
        observed=f"{len(differences)} differences",
        details=tuple(lines),
        differences=tuple(differences),
    )


def governed_answer_finding(
    values: ClaimPathValues,
    reading: ManifestReading,
    request: GenerationRequest,
    answers: Sequence[GovernedAnswerView],
) -> Finding:
    """`governed_answer_matches_ground_truth_manifest` (full run, `BR1.5`).

    A field is compared for an answer only when one of that answer's claims is bound,
    by its full four-part provenance, to the record or finding that carries it.
    """
    comparisons = answer_field_comparisons(values, reading.manifest)
    accounting_lines, differences = _accounting_lines(reading, request)
    differences = [c.field_name for c in comparisons if not c.agrees] + differences
    lines = [
        "governed answers (C16, bound by four-part provenance to U5 records and the "
        "U4 traversal) vs ground-truth manifest (U3, emitted during generation)",
        *(c.line() for c in comparisons),
    ]
    verified = set(values.verified_provenances)
    fields_by_provenance: dict[ClaimProvenance, set[str]] = {}
    for field_name, provenance in values.field_provenances.items():
        fields_by_provenance.setdefault(provenance, set()).add(field_name)
    if not answers:
        differences.append("no governed answer")
        lines.append("no governed answer was handed over, so no field was compared")
    fewest = len(ANSWER_FIELDS)
    for answer in answers:
        stated: set[str] = set()
        for claim in answer.claim_set:
            provenance = ClaimProvenance.of(claim)
            if provenance not in verified:
                differences.append(
                    f"unverified claim {answer.iteration_identifier} "
                    f"{claim.reference_marker}"
                )
                lines.append(
                    f"{answer.iteration_identifier} {claim.reference_marker}: claim "
                    "not bound to any verified provenance"
                )
                continue
            stated |= fields_by_provenance.get(provenance, set())
        for field_name in ANSWER_FIELDS:
            if field_name not in stated:
                lines.append(
                    f"{answer.iteration_identifier} {field_name}: not stated by the "
                    "governed answer"
                )
        compared = len(stated & set(ANSWER_FIELDS))
        fewest = min(fewest, compared)
        if compared < len(ANSWER_FIELDS):
            differences.append(
                f"{answer.iteration_identifier} compares {compared} of "
                f"{len(ANSWER_FIELDS)} answer fields"
            )
    if not answers:
        fewest = 0
    lines.append(f"{fewest} of {len(ANSWER_FIELDS)} answer fields compared")
    lines.extend(accounting_lines)
    return Finding(
        expected="every answer states the four answer fields exactly as recorded",
        observed=f"{len(differences)} differences",
        details=tuple(lines),
        differences=tuple(differences),
    )


def six_definitions_finding(
    records: Sequence[MetricResultRecord], manifest: GroundTruthManifest
) -> Finding:
    """`BR1.8`: each definition exactly, matched by this unit's spelling of the name."""
    by_name = {record.metric_name.value: record for record in records}
    truths = {d.definition_name: d for d in manifest.definitions}
    lines = [
        "six governed definitions (U5 records) vs ground-truth manifest (U3, emitted "
        "during generation), matched by name"
    ]
    differences: list[str] = []
    matching = 0
    for name in EXPECTED_DEFINITION_NAMES:
        record, truth = by_name.get(name), truths.get(name)
        if record is None or truth is None:
            differences.append(f"{name} missing")
            side = "records" if record is None else "manifest"
            lines.append(f"{name}: missing from the {side}")
            continue
        integers = (record.numerator, record.denominator) == (
            truth.numerator,
            truth.denominator,
        )
        if record.unrounded_value is None or truth.unrounded_value is None:
            agrees = (
                integers
                and record.unrounded_value is None
                and truth.unrounded_value is None
                and record.undefined_reason == truth.undefined_reason
            )
        else:
            agrees = integers and repr(record.unrounded_value) == truth.unrounded_value
        matching += int(integers)
        truth_text = (
            f"{truth.numerator}/{truth.denominator} = {truth.unrounded_value}"
            if truth.unrounded_value is not None
            else f"{truth.numerator}/{truth.denominator} undefined "
            f"({truth.undefined_reason})"
        )
        lines.append(
            f"{name}: manifest {truth_text}, governed {_rate_text(record)} "
            f"({'agrees' if agrees else 'differs'})"
        )
        if not agrees:
            differences.append(name)
    lines.append(
        f"{matching} of {len(EXPECTED_DEFINITION_NAMES)} numerators and denominators "
        "match exactly"
    )
    return Finding(
        expected="each definition's integers and exact value as the manifest records",
        observed=f"{len(EXPECTED_DEFINITION_NAMES) - len(differences)} of "
        f"{len(EXPECTED_DEFINITION_NAMES)} match exactly",
        details=tuple(lines),
        differences=tuple(differences),
    )
