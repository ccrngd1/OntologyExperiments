"""The two verification entry points U9 calls: `W1` (full run) and `W2` (model-free).

Each reads the oracle first and evaluates the governed claim path, then emits every
row of its mode in catalogue order. A row that fails never stops a later row from
running: the full account is always produced. A typed read error - from U3's
manifest reader, U2's store, or this unit's `C14` reader - is fatal and propagates;
it is never caught and turned into a row. Nothing is written to disk (`BR11.5`).

The model-free path takes only the claim-path handles and constructs no model
client (`NFR8.4`). Progress, when asked for, is one `[verify] <row>` line per row on
stderr (`SD14`, `D9`), and the same flag is passed to U4's gate.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from typing import TYPE_CHECKING

from meaninggate.foundations.run_record import (
    CommandName,
    HarnessKind,
    OutcomeKind,
    RunRecordStore,
)
from meaninggate.verification.catalogue import CheckIdentifier, ThesisOutcome
from meaninggate.verification.claim_path import (
    EVALUATION_COUNT,
    evaluate_claim_path,
    evaluations_reproducibility_finding,
)
from meaninggate.verification.distribution import (
    distribution_finding,
    observe_distribution,
    thesis_outcome,
)
from meaninggate.verification.evaluation_results import results_finding
from meaninggate.verification.gate_checks import (
    GateFixtureWorlds,
    ValidationGate,
    build_gate_fixture_worlds,
    gate_findings,
)
from meaninggate.verification.manifest_comparison import (
    claim_path_answer_finding,
    governed_answer_finding,
    read_manifest,
    resolved_claim_count,
    six_definitions_finding,
)
from meaninggate.verification.provenance import (
    ClaimSetSignature,
    claim_set_finding,
    four_part_provenance_finding,
    prose_identity_finding,
)
from meaninggate.verification.record_integrity import run_record_finding
from meaninggate.verification.reference_shape import shape_finding
from meaninggate.verification.report import (
    CheckResult,
    Finding,
    VerificationReport,
    settle,
    skipped,
)

if TYPE_CHECKING:  # pragma: no cover - typing only
    from meaninggate.semantic_layer.result import MetricResultRecord
    from meaninggate.verification.manifest_comparison import ManifestReading
    from meaninggate.verification.request import VerificationRequest

GateFactory = Callable[[bool], ValidationGate]
GateWorldsBuilder = Callable[[int], GateFixtureWorlds]

PROGRESS_WIDTH = 80
MODEL_FREE_PROSE_REASON = "no model access; the governed prose was not generated"
_ID = CheckIdentifier


def default_gate(report_progress: bool) -> ValidationGate:
    """U4's real gate, with the same progress flag (`SD14`)."""
    from meaninggate.ontology.gate import SemanticValidationGate

    return SemanticValidationGate(report_progress=report_progress)


class _Assembly:
    """Settles findings into rows in the order they are produced, with progress."""

    def __init__(self, report_progress: bool) -> None:
        self._report_progress = report_progress
        self.rows: list[CheckResult] = []

    def add(self, identifier: CheckIdentifier, finding: Finding) -> None:
        row = settle(identifier, finding)
        self.rows.append(row)
        if self._report_progress:
            line = f"[verify] {identifier.value}"[:PROGRESS_WIDTH]
            print(line.encode("ascii", "replace").decode("ascii"), file=sys.stderr)

    def ordered(self) -> tuple[CheckResult, ...]:
        position = {identifier: index for index, identifier in enumerate(_ID)}
        return tuple(sorted(self.rows, key=lambda row: position[row.check_identifier]))


def _gate_and_rest(
    assembly: _Assembly,
    request: VerificationRequest,
    six_records: tuple[MetricResultRecord, ...],
    manifest_reading: ManifestReading,
    *,
    gate: ValidationGate,
    gate_worlds: GateFixtureWorlds,
) -> None:
    """Steps 5 and 6 of `W1`/`W2`: the gate rows, and both six-definition rows."""
    for identifier, finding in gate_findings(gate, gate_worlds):
        assembly.add(identifier, finding)
    assembly.add(
        _ID.SIX_DEFINITIONS_MATCH_GROUND_TRUTH_MANIFEST_EXACTLY,
        six_definitions_finding(six_records, manifest_reading.manifest),
    )
    assembly.add(
        _ID.SIX_DEFINITIONS_KEEP_REFERENCE_SHAPE,
        shape_finding(
            six_records,
            world_claim_count=resolved_claim_count(request.generation_request),
        ),
    )


def verify_model_free(
    request: VerificationRequest,
    *,
    report_progress: bool = False,
    gate_factory: GateFactory = default_gate,
    gate_worlds_builder: GateWorldsBuilder = build_gate_fixture_worlds,
) -> VerificationReport:
    """`W2`: verify a model-free run. No model client is constructed anywhere here."""
    if request.command_name is not CommandName.MODEL_FREE:
        raise ValueError("verify_model_free needs a model_free request")
    reading = read_manifest(request.manifest_path)
    handles = request.governed_claim_path
    evaluations = [evaluate_claim_path(handles) for _ in range(EVALUATION_COUNT)]
    first = evaluations[0]
    assembly = _Assembly(report_progress)
    assembly.add(
        _ID.GOVERNED_CLAIM_PATH_MATCHES_GROUND_TRUTH_MANIFEST,
        claim_path_answer_finding(first, reading, request.generation_request),
    )
    assembly.add(
        _ID.GOVERNED_CLAIM_PATH_REPRODUCIBLE_ACROSS_EVALUATIONS,
        evaluations_reproducibility_finding(evaluations),
    )
    assembly.add(
        _ID.GOVERNED_CLAIMS_CARRY_FOUR_PART_PROVENANCE, skipped(MODEL_FREE_PROSE_REASON)
    )
    _gate_and_rest(
        assembly,
        request,
        first.six_definition_records,
        reading,
        gate=gate_factory(report_progress),
        gate_worlds=gate_worlds_builder(request.gate_fixture_seed),
    )
    assembly.add(
        _ID.UNGOVERNED_RUN_RECORD_WELL_FORMED_AND_COMPLETE, run_record_finding(None)
    )
    assembly.add(
        _ID.REFUSAL_EVALUATION_RESULTS_WELL_FORMED,
        results_finding(request.scoring_results_path, request.scoring_record_path),
    )
    assembly.add(
        _ID.UNGOVERNED_DISTRIBUTION_AGAINST_THESIS_EXPECTATION,
        distribution_finding(None, None),
    )
    assembly.add(
        _ID.GOVERNED_PROSE_IDENTITY_ACROSS_RUNS, skipped(MODEL_FREE_PROSE_REASON)
    )
    return VerificationReport(
        checks=assembly.ordered(),
        distribution=None,
        thesis_outcome=ThesisOutcome.NOT_EVALUATED,
    )


def verify_full_run(
    request: VerificationRequest,
    *,
    report_progress: bool = False,
    gate_factory: GateFactory = default_gate,
    gate_worlds_builder: GateWorldsBuilder = build_gate_fixture_worlds,
) -> VerificationReport:
    """`W1`: verify a full run, after U9 has appended its completion record."""
    if request.command_name is not CommandName.FULL_RUN:
        raise ValueError("verify_full_run needs a full_run request")
    if request.run_record_path is None:  # pragma: no cover - refused by the request
        raise ValueError("a full_run verification needs its run record path")
    reading = read_manifest(request.manifest_path)
    evaluation = evaluate_claim_path(request.governed_claim_path)
    record = RunRecordStore(request.run_record_path).read()
    governed = [i for i in record.iterations if i.harness_kind is HarnessKind.GOVERNED]
    answers = request.governed_answers
    signatures = {ClaimSetSignature.of_answer(answer) for answer in answers}

    assembly = _Assembly(report_progress)
    assembly.add(
        _ID.GOVERNED_ANSWER_MATCHES_GROUND_TRUTH_MANIFEST,
        governed_answer_finding(
            evaluation, reading, request.generation_request, answers
        ),
    )
    assembly.add(
        _ID.GOVERNED_CLAIM_SET_REPRODUCIBLE_ACROSS_RUNS,
        claim_set_finding(
            answers,
            governed_answered=sum(
                1 for i in governed if i.outcome_kind is OutcomeKind.ANSWERED
            ),
            governed_errors=sum(
                1 for i in governed if i.outcome_kind is OutcomeKind.ERROR
            ),
        ),
    )
    assembly.add(
        _ID.GOVERNED_CLAIMS_CARRY_FOUR_PART_PROVENANCE,
        four_part_provenance_finding(answers),
    )
    _gate_and_rest(
        assembly,
        request,
        evaluation.six_definition_records,
        reading,
        gate=gate_factory(report_progress),
        gate_worlds=gate_worlds_builder(request.gate_fixture_seed),
    )
    assembly.add(
        _ID.UNGOVERNED_RUN_RECORD_WELL_FORMED_AND_COMPLETE, run_record_finding(record)
    )
    assembly.add(
        _ID.REFUSAL_EVALUATION_RESULTS_WELL_FORMED,
        results_finding(request.scoring_results_path, request.scoring_record_path),
    )
    observation, statistics = observe_distribution(record)
    assembly.add(
        _ID.UNGOVERNED_DISTRIBUTION_AGAINST_THESIS_EXPECTATION,
        distribution_finding(observation, statistics),
    )
    assembly.add(
        _ID.GOVERNED_PROSE_IDENTITY_ACROSS_RUNS,
        prose_identity_finding(
            answers, claim_sets_identical=len(signatures) == 1 and len(answers) == 3
        ),
    )
    return VerificationReport(
        checks=assembly.ordered(),
        distribution=observation,
        thesis_outcome=thesis_outcome(statistics),
    )
