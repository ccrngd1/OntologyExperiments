"""Stage 6: one request, one report, its shape refused if wrong (`SD2`, `BR8.3`).

The request is built from the run's own objects only: the manifest path U3 wrote,
the run's `GenerationRequest`, fresh handles over this run's warehouse and graph, the
cohort and policy U6 bound, the record path (full run only), the three answers as
returned and in order, `gate_fixture_seed` equal to the seed, and the two fixed
scoring paths. No field is a literal (`BR2.10`, `NFR3.1`).

The report is then checked against its command (`BR8.4`), its `FAIL` rows against
`failed_count` (`BR8.3`), and its error classes against `error_outcome_count`
(`BR6.5`). The `BR8.3` cross-check CANNOT fail against U8's built report, because U8
defines `failed_count` as that tally: it is a drift guard, not independent evidence.

The display values that follow - the governed records, the absence finding, the
spread reading and the `C14` file - are U5's, U4's and U8's own computations.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from meaninggate.foundations.output_vocabulary import CheckState
from meaninggate.runner.dependencies import RunnerDependencies
from meaninggate.verification.catalogue import ThesisOutcome


class VerificationReportRefused(Exception):
    """A report whose shape, tally or class sum is wrong for its command. Fatal."""


def refuse_malformed_report(report: Any, *, model_free: bool) -> None:
    """`BR8.4`, `BR8.3` and `BR6.5`, in that order. Raises; never repairs."""
    distribution = report.distribution
    if model_free and distribution is not None:
        raise VerificationReportRefused(
            "a model-free run's report carries a distribution"
        )
    if not model_free and distribution is None:
        raise VerificationReportRefused("a full run's report carries no distribution")
    evaluated = report.thesis_outcome is not ThesisOutcome.NOT_EVALUATED
    if model_free == evaluated:
        raise VerificationReportRefused(
            f"the thesis outcome {report.thesis_outcome.value} does not fit a "
            f"{'model-free' if model_free else 'full'} run"
        )
    # A DRIFT GUARD, not independent evidence: U8 defines failed_count as this tally.
    tallied = len([row for row in report.checks if row.state is CheckState.FAIL])
    if tallied != report.failed_count:
        raise VerificationReportRefused(
            f"failed_count is {report.failed_count} but {tallied} rows are FAIL"
        )
    if distribution is not None:
        by_class = _added(
            count for _, count in distribution.error_outcome_counts_by_class
        )
        if by_class != distribution.error_outcome_count:
            raise VerificationReportRefused(
                f"the error classes sum to {by_class}, not the "
                f"{distribution.error_outcome_count} error outcomes"
            )


def _added(counts: Iterable[int]) -> int:
    """The class counts added up, for the `BR6.5` cross-check only: a check that the
    report agrees with itself, never a statistic shown to a reader."""
    total = 0
    for count in counts:
        total += count
    return total


@dataclass(frozen=True, slots=True)
class ClaimPath:
    """The handles for one verification, over this run's warehouse and graph."""

    executor: Any
    traversal: Any
    cohort_identifier: str
    policy_identifier: str


def verification_request(
    *,
    model_free: bool,
    manifest_path: Path,
    seed: int,
    claim_count: int | None,
    claim_path: ClaimPath,
    run_record_path: Path | None,
    governed_answers: tuple[Any, ...],
    scoring_results_path: Path,
    scoring_record_path: Path,
) -> Any:
    from meaninggate.foundations.run_record import CommandName
    from meaninggate.synthetic_data.records import GenerationRequest
    from meaninggate.verification.request import (
        GovernedClaimPathHandles,
        VerificationRequest,
    )

    return VerificationRequest(
        command_name=CommandName.MODEL_FREE if model_free else CommandName.FULL_RUN,
        manifest_path=manifest_path,
        generation_request=GenerationRequest(seed, claim_count),
        governed_claim_path=GovernedClaimPathHandles(
            metric_executor=claim_path.executor,
            graph_traversal=claim_path.traversal,
            governed_cohort_identifier=claim_path.cohort_identifier,  # type: ignore[arg-type]
            governed_policy_identifier=claim_path.policy_identifier,  # type: ignore[arg-type]
        ),
        run_record_path=run_record_path,
        governed_answers=governed_answers,
        gate_fixture_seed=seed,
        scoring_results_path=scoring_results_path,
        scoring_record_path=scoring_record_path,
    )


def verify(dependencies: RunnerDependencies, request: Any, *, model_free: bool) -> Any:
    """U8's verifier, then the report's shape. Returns the report."""
    if model_free:
        report = dependencies.verify_model_free(request)
    else:
        report = dependencies.verify_full_run(request)
    refuse_malformed_report(report, model_free=model_free)
    return report


@dataclass(frozen=True, slots=True)
class GovernedRecords:
    """U5's records and U4's finding for display, computed by U5 and U4."""

    governed_rate: Any
    dollars_at_risk: Any
    six: tuple[Any, ...]
    absence_finding: Any


def governed_records(
    executor: Any, traversal: Any, registry: Any, cohort_identifier: str
) -> GovernedRecords:
    """The governed rate, dollars at risk, the six, and the absence finding.

    Each metric's version is the one the registry holds; the runner spells none.
    """
    from meaninggate.ontology.terms import ExpectedRelation
    from meaninggate.ontology.traversal import AbsenceQuery
    from meaninggate.semantic_layer.terms import (
        DENIAL_RATE_METRICS,
        GOVERNED_METRIC,
        MetricName,
    )

    versions = {d.metric: d.version for d in registry.definitions}
    six = tuple(executor.compute(name, versions[name]) for name in DENIAL_RATE_METRICS)
    governed = next(r for r in six if r.metric_name is GOVERNED_METRIC)
    dollars = executor.compute(
        MetricName.DOLLARS_AT_RISK, versions[MetricName.DOLLARS_AT_RISK]
    )
    finding = traversal.conclude_from_absence(
        AbsenceQuery(
            ExpectedRelation.AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER,
            cohort_identifier,  # type: ignore[arg-type]
        )
    )
    return GovernedRecords(governed, dollars, six, finding)


def six_records(executor: Any, registry: Any) -> tuple[Any, ...]:
    """The six only, for the dedicated command: no traversal, no binding."""
    from meaninggate.semantic_layer.terms import DENIAL_RATE_METRICS

    versions = {d.metric: d.version for d in registry.definitions}
    return tuple(executor.compute(name, versions[name]) for name in DENIAL_RATE_METRICS)


def rows_by_identifier(report: Any) -> dict[Any, Any]:
    """Every `C15` row, keyed by its `check_identifier` member: never by position."""
    return {row.check_identifier: row for row in report.checks}


def results_file(dependencies: RunnerDependencies, path: Path) -> Any | None:
    """U8's `C14` reader, when the file is present; this unit reads no file itself."""
    if not path.exists():
        return None
    return dependencies.read_evaluation_results(path)


def as_sequence(rows: Sequence[Any]) -> tuple[Any, ...]:
    return tuple(rows)


# --- the VERIFICATION section's values ---------------------------------------------


def scoring_command(seed: int, claim_count: int) -> str:
    return (
        f"python -m meaninggate --score-refusal-evaluation --seed {seed} "
        f"--claim-count {claim_count}"
    )


def evaluation_subsection(
    dependencies: RunnerDependencies,
    *,
    row: Any,
    results_path: Path,
    model_free: bool,
    seed: int,
    claim_count: int,
    answer_row: Any | None,
) -> Any:
    """`BR8.6`-`BR8.9`, from the results row's state and U8's own `C14` reader.

    The fixture guard is checked on the identifier U8's reader returns, independent
    of the row's state (`NFR4.4`). Nothing from a `FAIL` row's file is added.
    """
    from meaninggate.runner.composer.verification_section import (
        ABSENT_LINE,
        REFUSAL_TOKEN_LIMIT,
    )
    from meaninggate.runner.composer.views import EvaluationSubsection
    from meaninggate.verification.evaluation_results import FIXTURE_IDENTIFIER_PREFIX

    results = results_file(dependencies, results_path)
    guarded = results is not None and str(results.run_record_identifier).startswith(
        FIXTURE_IDENTIFIER_PREFIX
    )
    canonical = limit = absent = command = None
    if row.state is CheckState.SKIPPED:
        absent = ABSENT_LINE
        command = scoring_command(seed, claim_count)
    elif row.state is CheckState.PASS and results is not None and not guarded:
        limit = REFUSAL_TOKEN_LIMIT
        canonical = canonical_correctness_line(
            results,
            model_free=model_free,
            seed=seed,
            claim_count=claim_count,
            answer_row=answer_row,
        )
    return EvaluationSubsection(
        row_state=row.state,
        fixture_guarded=guarded,
        canonical_correctness_line=canonical,
        refusal_token_limit_line=limit,
        absent_line=absent,
        scoring_command=command,
    )


def canonical_correctness_line(
    results: Any,
    *,
    model_free: bool,
    seed: int,
    claim_count: int,
    answer_row: Any | None,
) -> str:
    """`BR8.7`: the verdict only on a full run over the same world."""
    scored = [e for e in results.entries if e.get("correctness_scored")]
    identifier = scored[0]["question_identifier"] if scored else "(none)"
    if model_free:
        return (
            f"Canonical entry {identifier}: correctness was not verified here, "
            "because the governed answer was not generated in this run."
        )
    if results.seed == seed and results.claim_count == claim_count and answer_row:
        return (
            f"Canonical entry {identifier}: {answer_row.state.value} by this run's "
            "ground-truth diff."
        )
    return (
        f"Canonical entry {identifier}: correctness was not verified on this world. "
        f"The results were scored at seed {results.seed} with "
        f"{results.claim_count:,} claims; this run used seed {seed} with "
        f"{claim_count:,} claims."
    )


def verification_values(
    dependencies: RunnerDependencies,
    *,
    report: Any,
    model_free: bool,
    seed: int,
    claim_count: int,
    layout: Any,
    governed_run_count: int,
) -> Any:
    from meaninggate.runner.composer.views import VerificationValues
    from meaninggate.runner.display_values import row_counts
    from meaninggate.verification.catalogue import CheckIdentifier

    rows = tuple(report.checks)
    identifiers = [row.check_identifier for row in rows]
    results_identifier = CheckIdentifier.REFUSAL_EVALUATION_RESULTS_WELL_FORMED
    results_index = identifiers.index(results_identifier)
    by_identifier = rows_by_identifier(report)
    answer_row = by_identifier.get(
        CheckIdentifier.GOVERNED_ANSWER_MATCHES_GROUND_TRUTH_MANIFEST
    )
    evaluation = evaluation_subsection(
        dependencies,
        row=rows[results_index],
        results_path=layout.scoring_results_path,
        model_free=model_free,
        seed=seed,
        claim_count=claim_count,
        answer_row=answer_row,
    )
    distribution = report.distribution
    exit_two = None
    if report.thesis_outcome is ThesisOutcome.NOT_DEMONSTRATED and not (
        report.failed_count
    ):
        exit_two = (
            distribution.expected_distinct_value_count,
            distribution.expected_spread_points,
        )
    return VerificationValues(
        rows=rows,
        results_row_index=results_index,
        evaluation=evaluation,
        counts=row_counts(rows, report.failed_count),
        manifest_path=layout.display(layout.manifest_path),
        model_free=model_free,
        exit_two_note=exit_two,
        governed_run_count=governed_run_count,
        check_failed=bool(report.failed_count),
    )
