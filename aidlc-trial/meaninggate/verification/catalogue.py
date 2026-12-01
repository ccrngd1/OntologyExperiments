"""The closed catalogue of rows this unit can emit (`C15` amendment 1, `SD7`).

`CheckIdentifier`'s declaration order IS the catalogue order, and every report emits
its rows in that order. The catalogue is also the first part of the negative-control
register's universe (`BR10.2`): a new row cannot ship without a register entry.

Every table here is a literal, keyed by identifier, so a reader sees which rows can
carry a verdict and which states each row may take without executing anything.
"""

from __future__ import annotations

from enum import StrEnum

from meaninggate.foundations.output_vocabulary import CheckState


class CheckIdentifier(StrEnum):
    """One member per row, in report order. Domain-faithful names."""

    GOVERNED_ANSWER_MATCHES_GROUND_TRUTH_MANIFEST = (
        "governed_answer_matches_ground_truth_manifest"
    )
    GOVERNED_CLAIM_PATH_MATCHES_GROUND_TRUTH_MANIFEST = (
        "governed_claim_path_matches_ground_truth_manifest"
    )
    GOVERNED_CLAIM_SET_REPRODUCIBLE_ACROSS_RUNS = (
        "governed_claim_set_reproducible_across_runs"
    )
    GOVERNED_CLAIM_PATH_REPRODUCIBLE_ACROSS_EVALUATIONS = (
        "governed_claim_path_reproducible_across_evaluations"
    )
    GOVERNED_CLAIMS_CARRY_FOUR_PART_PROVENANCE = (
        "governed_claims_carry_four_part_provenance"
    )
    VALIDATION_GATE_COULD_NOT_RUN = "validation_gate_could_not_run"
    VALIDATION_GATE_REJECTS_EACH_SEEDED_VIOLATION = (
        "validation_gate_rejects_each_seeded_violation"
    )
    VALIDATION_GATE_ACCEPTS_CLEAN_DATA = "validation_gate_accepts_clean_data"
    SIX_DEFINITIONS_MATCH_GROUND_TRUTH_MANIFEST_EXACTLY = (
        "six_definitions_match_ground_truth_manifest_exactly"
    )
    SIX_DEFINITIONS_KEEP_REFERENCE_SHAPE = "six_definitions_keep_reference_shape"
    UNGOVERNED_RUN_RECORD_WELL_FORMED_AND_COMPLETE = (
        "ungoverned_run_record_well_formed_and_complete"
    )
    REFUSAL_EVALUATION_RESULTS_WELL_FORMED = "refusal_evaluation_results_well_formed"
    UNGOVERNED_DISTRIBUTION_AGAINST_THESIS_EXPECTATION = (
        "ungoverned_distribution_against_thesis_expectation"
    )
    GOVERNED_PROSE_IDENTITY_ACROSS_RUNS = "governed_prose_identity_across_runs"


class ThesisOutcome(StrEnum):
    """`C15` amendment 2: separate from pass and fail, drives exit 2, never exit 1.

    `NOT_EVALUATED` holds if and only if the run is model-free: a model-free run has
    no distribution, so "not demonstrated" would be false and a bool could only lie.
    """

    DEMONSTRATED = "demonstrated"
    NOT_DEMONSTRATED = "not_demonstrated"
    NOT_EVALUATED = "not_evaluated"


_ID = CheckIdentifier
_VERDICT = frozenset({CheckState.PASS, CheckState.FAIL})
_VERDICT_OR_SKIPPED = frozenset({CheckState.PASS, CheckState.FAIL, CheckState.SKIPPED})
_MEASUREMENT = frozenset({CheckState.REPORTED, CheckState.SKIPPED})

#: Whether a row carries a verdict. Only the distribution row and the prose row do
#: not, so `REPORTED` is reachable on those two alone (`BR11.1`).
CARRIES_A_VERDICT: dict[CheckIdentifier, bool] = {
    _ID.GOVERNED_ANSWER_MATCHES_GROUND_TRUTH_MANIFEST: True,
    _ID.GOVERNED_CLAIM_PATH_MATCHES_GROUND_TRUTH_MANIFEST: True,
    _ID.GOVERNED_CLAIM_SET_REPRODUCIBLE_ACROSS_RUNS: True,
    _ID.GOVERNED_CLAIM_PATH_REPRODUCIBLE_ACROSS_EVALUATIONS: True,
    _ID.GOVERNED_CLAIMS_CARRY_FOUR_PART_PROVENANCE: True,
    _ID.VALIDATION_GATE_COULD_NOT_RUN: True,
    _ID.VALIDATION_GATE_REJECTS_EACH_SEEDED_VIOLATION: True,
    _ID.VALIDATION_GATE_ACCEPTS_CLEAN_DATA: True,
    _ID.SIX_DEFINITIONS_MATCH_GROUND_TRUTH_MANIFEST_EXACTLY: True,
    _ID.SIX_DEFINITIONS_KEEP_REFERENCE_SHAPE: True,
    _ID.UNGOVERNED_RUN_RECORD_WELL_FORMED_AND_COMPLETE: True,
    _ID.REFUSAL_EVALUATION_RESULTS_WELL_FORMED: True,
    _ID.UNGOVERNED_DISTRIBUTION_AGAINST_THESIS_EXPECTATION: False,
    _ID.GOVERNED_PROSE_IDENTITY_ACROSS_RUNS: False,
}

#: The states each row may take, refused at construction otherwise (`SD7`).
ALLOWED_STATES: dict[CheckIdentifier, frozenset[CheckState]] = {
    _ID.GOVERNED_ANSWER_MATCHES_GROUND_TRUTH_MANIFEST: _VERDICT,
    _ID.GOVERNED_CLAIM_PATH_MATCHES_GROUND_TRUTH_MANIFEST: _VERDICT,
    _ID.GOVERNED_CLAIM_SET_REPRODUCIBLE_ACROSS_RUNS: _VERDICT,
    _ID.GOVERNED_CLAIM_PATH_REPRODUCIBLE_ACROSS_EVALUATIONS: _VERDICT,
    _ID.GOVERNED_CLAIMS_CARRY_FOUR_PART_PROVENANCE: _VERDICT_OR_SKIPPED,
    # Emitted only when a gate run returned VALIDATION_ERROR, and then always FAIL.
    _ID.VALIDATION_GATE_COULD_NOT_RUN: frozenset({CheckState.FAIL}),
    _ID.VALIDATION_GATE_REJECTS_EACH_SEEDED_VIOLATION: _VERDICT_OR_SKIPPED,
    _ID.VALIDATION_GATE_ACCEPTS_CLEAN_DATA: _VERDICT_OR_SKIPPED,
    _ID.SIX_DEFINITIONS_MATCH_GROUND_TRUTH_MANIFEST_EXACTLY: _VERDICT,
    _ID.SIX_DEFINITIONS_KEEP_REFERENCE_SHAPE: _VERDICT_OR_SKIPPED,
    _ID.UNGOVERNED_RUN_RECORD_WELL_FORMED_AND_COMPLETE: _VERDICT_OR_SKIPPED,
    _ID.REFUSAL_EVALUATION_RESULTS_WELL_FORMED: _VERDICT_OR_SKIPPED,
    _ID.UNGOVERNED_DISTRIBUTION_AGAINST_THESIS_EXPECTATION: _MEASUREMENT,
    _ID.GOVERNED_PROSE_IDENTITY_ACROSS_RUNS: _MEASUREMENT,
}

#: What each row checked, in domain terms, as U9 prints it.
ROW_NAMES: dict[CheckIdentifier, str] = {
    _ID.GOVERNED_ANSWER_MATCHES_GROUND_TRUTH_MANIFEST: (
        "governed answer matches the ground-truth manifest"
    ),
    _ID.GOVERNED_CLAIM_PATH_MATCHES_GROUND_TRUTH_MANIFEST: (
        "governed claim path matches the ground-truth manifest"
    ),
    _ID.GOVERNED_CLAIM_SET_REPRODUCIBLE_ACROSS_RUNS: (
        "governed claim set is identical across three runs"
    ),
    _ID.GOVERNED_CLAIM_PATH_REPRODUCIBLE_ACROSS_EVALUATIONS: (
        "governed claim path is identical across three evaluations"
    ),
    _ID.GOVERNED_CLAIMS_CARRY_FOUR_PART_PROVENANCE: (
        "every governed claim carries four-part provenance"
    ),
    _ID.VALIDATION_GATE_COULD_NOT_RUN: "validation gate could not run",
    _ID.VALIDATION_GATE_REJECTS_EACH_SEEDED_VIOLATION: (
        "validation gate rejects each seeded violation alone"
    ),
    _ID.VALIDATION_GATE_ACCEPTS_CLEAN_DATA: "validation gate accepts clean data",
    _ID.SIX_DEFINITIONS_MATCH_GROUND_TRUTH_MANIFEST_EXACTLY: (
        "six definitions match the ground-truth manifest exactly"
    ),
    _ID.SIX_DEFINITIONS_KEEP_REFERENCE_SHAPE: (
        "six definitions keep the reference shape"
    ),
    _ID.UNGOVERNED_RUN_RECORD_WELL_FORMED_AND_COMPLETE: (
        "ungoverned run record is well-formed and complete"
    ),
    _ID.REFUSAL_EVALUATION_RESULTS_WELL_FORMED: (
        "refusal evaluation results are well-formed"
    ),
    _ID.UNGOVERNED_DISTRIBUTION_AGAINST_THESIS_EXPECTATION: (
        "ungoverned distribution (thesis expectation, not a check)"
    ),
    _ID.GOVERNED_PROSE_IDENTITY_ACROSS_RUNS: (
        "governed prose identity across runs (observation, not a check)"
    ),
}

#: The rows each mode emits, in catalogue order, before a validation error inserts
#: `validation_gate_could_not_run` (`BR11.4`).
FULL_RUN_ROWS: tuple[CheckIdentifier, ...] = (
    _ID.GOVERNED_ANSWER_MATCHES_GROUND_TRUTH_MANIFEST,
    _ID.GOVERNED_CLAIM_SET_REPRODUCIBLE_ACROSS_RUNS,
    _ID.GOVERNED_CLAIMS_CARRY_FOUR_PART_PROVENANCE,
    _ID.VALIDATION_GATE_REJECTS_EACH_SEEDED_VIOLATION,
    _ID.VALIDATION_GATE_ACCEPTS_CLEAN_DATA,
    _ID.SIX_DEFINITIONS_MATCH_GROUND_TRUTH_MANIFEST_EXACTLY,
    _ID.SIX_DEFINITIONS_KEEP_REFERENCE_SHAPE,
    _ID.UNGOVERNED_RUN_RECORD_WELL_FORMED_AND_COMPLETE,
    _ID.REFUSAL_EVALUATION_RESULTS_WELL_FORMED,
    _ID.UNGOVERNED_DISTRIBUTION_AGAINST_THESIS_EXPECTATION,
    _ID.GOVERNED_PROSE_IDENTITY_ACROSS_RUNS,
)
MODEL_FREE_ROWS: tuple[CheckIdentifier, ...] = (
    _ID.GOVERNED_CLAIM_PATH_MATCHES_GROUND_TRUTH_MANIFEST,
    _ID.GOVERNED_CLAIM_PATH_REPRODUCIBLE_ACROSS_EVALUATIONS,
    _ID.GOVERNED_CLAIMS_CARRY_FOUR_PART_PROVENANCE,
    _ID.VALIDATION_GATE_REJECTS_EACH_SEEDED_VIOLATION,
    _ID.VALIDATION_GATE_ACCEPTS_CLEAN_DATA,
    _ID.SIX_DEFINITIONS_MATCH_GROUND_TRUTH_MANIFEST_EXACTLY,
    _ID.SIX_DEFINITIONS_KEEP_REFERENCE_SHAPE,
    _ID.UNGOVERNED_RUN_RECORD_WELL_FORMED_AND_COMPLETE,
    _ID.REFUSAL_EVALUATION_RESULTS_WELL_FORMED,
    _ID.UNGOVERNED_DISTRIBUTION_AGAINST_THESIS_EXPECTATION,
    _ID.GOVERNED_PROSE_IDENTITY_ACROSS_RUNS,
)


def emitted_rows(
    mode_rows: tuple[CheckIdentifier, ...], *, gate_could_not_run: bool
) -> tuple[CheckIdentifier, ...]:
    """The mode's rows, with `validation_gate_could_not_run` at its catalogue place."""
    rows = set(mode_rows)
    if gate_could_not_run:
        rows.add(_ID.VALIDATION_GATE_COULD_NOT_RUN)
    return tuple(identifier for identifier in CheckIdentifier if identifier in rows)
