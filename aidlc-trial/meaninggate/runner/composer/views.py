"""What the composer is handed: read-only views and plain values (`SD2`, `BR2.11`).

The composer never sees a harness, the verifier, the semantic layer or the ontology.
The runner's `display_values` turns what those units returned into the values below,
and each section renders only what it is given. The Protocols describe `C15`'s rows
and distribution as the composer reads them, so nothing here imports U8.

Every figure a value carries is text another unit presented. The one exception is
`C15`'s floats, which the composer prints with `str()`: the shortest round-trip text
of U8's own value, never rounded here (`SD2`).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from meaninggate.foundations.output_vocabulary import CheckState


class CheckRowView(Protocol):
    """One `C15` `CheckResult`, read-only."""

    @property
    def name(self) -> str: ...

    @property
    def state(self) -> CheckState: ...

    @property
    def expected(self) -> str: ...

    @property
    def observed(self) -> str: ...

    @property
    def details(self) -> Sequence[str]: ...


class DistributionView(Protocol):
    """`C15`'s `DistributionObservation`, as amended, read-only."""

    @property
    def observation_identifier(self) -> str: ...

    @property
    def expected_distinct_value_count(self) -> int: ...

    @property
    def expected_spread_points(self) -> float: ...

    @property
    def ungoverned_iteration_count(self) -> int: ...

    @property
    def observed_distinct_value_count(self) -> int: ...

    @property
    def observed_spread_points(self) -> float | None: ...

    @property
    def observed_range_low(self) -> float | None: ...

    @property
    def observed_range_high(self) -> float | None: ...

    @property
    def observed_median(self) -> float | None: ...

    @property
    def statistics_undefined_reason(self) -> str | None: ...

    @property
    def successful_run_count(self) -> int: ...

    @property
    def no_rate_stated_count(self) -> int: ...

    @property
    def rated_run_count(self) -> int: ...

    @property
    def error_outcome_count(self) -> int: ...

    @property
    def turn_ceiling_without_answer_count(self) -> int: ...

    @property
    def distinct_authored_query_count(self) -> int: ...

    @property
    def same_query_different_answer_count(self) -> int: ...

    @property
    def distinct_provider_request_identifier_count(self) -> int: ...

    @property
    def retry_attempt_total(self) -> int: ...

    @property
    def histogram_buckets(self) -> Sequence[tuple[str, int]]: ...

    @property
    def dollar_figure_stated_count(self) -> int: ...

    @property
    def observed_dollar_range_low_minor_units(self) -> int | None: ...

    @property
    def observed_dollar_range_high_minor_units(self) -> int | None: ...

    @property
    def error_outcome_counts_by_class(self) -> Sequence[tuple[str, int]]: ...


# --- plain values, one per section -------------------------------------------------


@dataclass(frozen=True, slots=True)
class PlannedCalls:
    """One itemised line of the plan: "governed harness    3 calls  (...)"."""

    harness_label: str
    call_count: int
    purpose: str


@dataclass(frozen=True, slots=True)
class ModelLine:
    """The model, temperature and region, each already neutralised."""

    model_identifier: str
    temperature: str
    region: str


@dataclass(frozen=True, slots=True)
class RunSectionValues:
    seed: int
    question_text: str  # passed on verbatim; the section wraps a copy
    question_label: str  # "Question, verbatim:" or the scoring command's label
    stage_count: int
    total_call_count: int
    planned_calls: tuple[PlannedCalls, ...]
    duration_range_minutes: tuple[int, int]
    model_line: ModelLine | None


@dataclass(frozen=True, slots=True)
class VerdictCell:
    """A `C15` row reduced to what a verdict cell needs; the state is the row's own."""

    state: CheckState
    observed: str
    skipped_reason: str


@dataclass(frozen=True, slots=True)
class UngovernedCells:
    """The ungoverned column, from `C15` and U6's presentation of its bounds."""

    denial_rate: str
    dollars_at_risk: str
    reproducible: str


@dataclass(frozen=True, slots=True)
class GovernedCells:
    denial_rate: str
    dollars_at_risk: str
    root_cause: str
    accountable_party: str
    reproducible: VerdictCell
    verifiable: VerdictCell


@dataclass(frozen=True, slots=True)
class ContrastValues:
    governed: GovernedCells
    ungoverned: UngovernedCells | None  # None on a model-free run
    governed_run_count: int


@dataclass(frozen=True, slots=True)
class ShownRun:
    """The one ungoverned run shown, chosen by position, never by content."""

    ordinal: int
    answer_text: str


@dataclass(frozen=True, slots=True)
class UngovernedValues:
    capability_lines: tuple[str, ...]
    iteration_count: int
    shown_run: ShownRun | None
    distribution: DistributionView
    record_path: str
    money_low: str | None  # U6's present(MoneyFigure) of each bound, or None
    money_high: str | None


@dataclass(frozen=True, slots=True)
class ReferenceEntry:
    """One reference-block entry, verbatim from the governed answer."""

    text: str


@dataclass(frozen=True, slots=True)
class BestEffortAbsenceValues:
    """`AC7.3.7`: one recorded warehouse-only attempt at the root-cause question.

    Shown beside the governed traversal's finding, in the full run and in the
    model-free run alike - the attempt needs no model. It is ONE attempt, not a
    proof that no warehouse query could find the cause, and the section says so.
    """

    row_count: int
    column_names: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class GovernedValues:
    capability_lines: tuple[str, ...]
    prose: str
    governed_run_count: int
    lineage_identifiers: tuple[str, ...]
    reference_entries: tuple[ReferenceEntry, ...]
    answer_verdict: VerdictCell
    claim_set_verdict: VerdictCell
    prose_identity_observed: str
    absence_attempt: BestEffortAbsenceValues


@dataclass(frozen=True, slots=True)
class ClaimValue:
    """A governed claim value and its four provenance parts, for the model-free run."""

    label: str
    presented: str
    metric_version: str
    graph_path_identifier: str
    policy_citation_identifier: str
    lineage_identifier: str


@dataclass(frozen=True, slots=True)
class ModelFreeGovernedValues:
    claim_values: tuple[ClaimValue, ...]
    root_cause: str
    accountable_party: str
    root_cause_graph_path: str
    absence_attempt: BestEffortAbsenceValues


@dataclass(frozen=True, slots=True)
class EvaluationSubsection:
    """The lines beneath the results row (`BR8.6`-`BR8.9`); unit-local entity."""

    row_state: CheckState
    fixture_guarded: bool
    canonical_correctness_line: str | None
    refusal_token_limit_line: str | None
    absent_line: str | None
    scoring_command: str | None


@dataclass(frozen=True, slots=True)
class RowCounts:
    passed: int
    failed: int
    skipped: int
    reported: int


@dataclass(frozen=True, slots=True)
class VerificationValues:
    rows: tuple[CheckRowView, ...]
    results_row_index: int | None
    evaluation: EvaluationSubsection
    counts: RowCounts
    manifest_path: str
    model_free: bool
    exit_two_note: tuple[int, float] | None  # expected distinct and spread, from C15
    governed_run_count: int
    check_failed: bool


@dataclass(frozen=True, slots=True)
class DefinitionRow:
    identifier: str
    version: str
    grain: str
    governed: bool
    rate: str  # U6's present(RateFigure), or the undefined words
    denominator: str  # with a thousands comma, or "undefined"


@dataclass(frozen=True, slots=True)
class SixDefinitionsValues:
    rows: tuple[DefinitionRow, ...]
    shared_denominator_lines: tuple[str, ...]
    lowest_rate: str
    highest_rate: str
    ratio_text: str
    band_low: str
    band_high: str
    position: str
    seed: int


@dataclass(frozen=True, slots=True)
class ScoringValues:
    summary_lines: tuple[str, ...]
    results_path: str
    record_path: str
    run_record_identifier: str


@dataclass(frozen=True, slots=True)
class ErrorBlockContent:
    """A fatal condition that stops the run (interaction-spec ErrorBlock).

    Every string is ASCII already: untrusted values were neutralised by U2 before
    they were placed here.
    """

    cause: str
    remedy_lines: tuple[str, ...] = ()
    alternative_intro: str | None = None
    alternative_command: str | None = None
    diagnostic_label: str | None = None
    diagnostic_lines: tuple[str, ...] = ()
