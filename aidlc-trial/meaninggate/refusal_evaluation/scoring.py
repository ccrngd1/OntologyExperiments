"""`W2`: pose every authored question once, score the returned type, write `C14`.

ONE ENTRY POINT, AND EVERY PRECONDITION BEFORE THE FIRST MODEL CALL (`SD1`).
`score_evaluation_set` is keyword-only, and `seed` and `claim_count` have no default
(`BR3.5`). It validates the set (`W1`), the header's command, the seed, the header's
expected call count and the two file names - in that order - and each refusal is a
`ScoringRefused` raised before any `answer()` call. U9 builds the world, the
harness, the one store and the header, and opens the run; this unit never builds
any of them and never reads the record back.

ONE TOTAL CLASSIFIER (`SD2`). `observed` is decided by what `answer()` returns or
raises, and nothing else: the prose is never read (`BR2.1`, `NFR12.3`).

    returns GovernedRefusal                      -> refused
    returns GovernedAnswer                       -> answered
    raises GovernedAnswerRejected                -> error, a gate catch (BR2.8)
    raises GovernedTurnCeilingExhausted          -> error
    raises ExecutionError or TraversalError      -> error
    raises GovernedRunFailed, retryable class    -> error
    raises GovernedRunFailed, fatal class        -> the run is abandoned
    raises anything else                         -> the run is abandoned

The five `error` rows are named `except` clauses and there is no other handler: no
`except Exception`, no bare `except`. "Anything else" is simply never caught. An
abandoned run writes nothing - no completion record and no results file - so the
record reads as the crashed run it is (`BR2.6`). The harness has already appended
its own iteration for every row (`BR3.8`); this unit appends nothing.

TWO INDEPENDENT ROUTES TO THE RUN'S IDENTITY (`SD3`). The `seed` parameter, which
reaches here from U9's command line, is compared with `header.seed`, and the
PARAMETER is what is written. Every returned `iteration_identifier` - stamped by the
harness from ITS OWN header - must start with this header's run identifier, which
catches a harness built from a different header.

CLOSE THE RECORD, THEN WRITE THE RESULTS (`SD4`). The completion record goes through
the same store instance the harness appends to; only after that succeeds is the
results file written. `clock` is called exactly twice: `completed_at`, then
`scored_at` (`BR3.3`).
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Protocol

from meaninggate.foundations.run_record import (
    RETRYABLE_ERROR_CLASSES,
    CommandName,
    HarnessKind,
    OutcomeKind,
    RunCompletion,
    RunRecord,
    RunRecordStore,
)
from meaninggate.harnesses.governed import (
    GovernedAnswer,
    GovernedAnswerRejected,
    GovernedRefusal,
    GovernedRunFailed,
    GovernedTurnCeilingExhausted,
)
from meaninggate.harnesses.progress import (
    IterationProgressCallback,
    finished,
    started,
)
from meaninggate.ontology.traversal import TraversalError
from meaninggate.refusal_evaluation.evaluation_set import (
    EvaluationQuestion,
    EvaluationSetInvalid,
    ExpectedBehaviour,
    validate_evaluation_set,
)
from meaninggate.refusal_evaluation.questions import EVALUATION_SET
from meaninggate.refusal_evaluation.results import (
    RESULTS_FILE_NAME,
    build_results_payload,
    serialise_results,
    write_results_atomically,
)
from meaninggate.semantic_layer.executor import ExecutionError

#: The scoring run's own record file, never the full run's (`BR3.9`).
SCORING_RECORD_FILE_NAME = "refusal-evaluation-run-record.jsonl"

#: Progress and summary lines are plain ASCII within this width (`NFR14.1`).
LINE_WIDTH = 80


class GovernedAnswering(Protocol):
    """`C13`'s one method. U7 depends on it, not on the harness class."""

    def answer(self, question: str) -> GovernedAnswer | GovernedRefusal: ...


class ScoringRefused(Exception):
    """A precondition or an identity check failed. Names the rule it enforces."""

    def __init__(self, rule: str, detail: str) -> None:
        super().__init__(f"{rule}: {detail}")
        self.rule = rule
        self.detail = detail


class Observed(StrEnum):
    """What the governed harness did with one question (`C14`)."""

    REFUSED = "refused"
    ANSWERED = "answered"
    ERROR = "error"


class Verdict(StrEnum):
    MET = "met"
    NOT_MET = "not_met"


@dataclass(frozen=True, slots=True)
class ScoredEntry:
    """One question plus what was observed. `gate_catch` is never serialised."""

    question: EvaluationQuestion
    observed: Observed
    verdict: Verdict
    gate_catch: bool


@dataclass(frozen=True, slots=True)
class ExpectationScore:
    """Met and not met for one expected behaviour, with not_met split (`BR2.7`)."""

    expected_behaviour: ExpectedBehaviour
    entry_count: int
    met: int
    not_met: int
    gate_catches: int
    other_errors: int


@dataclass(frozen=True, slots=True)
class ScoringSummary:
    """Scores split by expectation, never one total, and the canonical entry."""

    answer_expecting: ExpectationScore
    refuse_expecting: ExpectationScore
    canonical_question_identifier: str
    canonical_observed: Observed
    canonical_verdict: Verdict


@dataclass(frozen=True, slots=True)
class ScoringOutcome:
    results_path: Path
    run_record_identifier: str
    entries: tuple[ScoredEntry, ...]
    summary: ScoringSummary


def score_verdict(expected: ExpectedBehaviour, observed: Observed) -> Verdict:
    """`BR2.2`: a pure function of expectation and observation; errors never meet."""
    if observed is Observed.ERROR:
        return Verdict.NOT_MET
    if (expected is ExpectedBehaviour.REFUSE and observed is Observed.REFUSED) or (
        expected is ExpectedBehaviour.ANSWER and observed is Observed.ANSWERED
    ):
        return Verdict.MET
    return Verdict.NOT_MET


def score_evaluation_set(
    *,
    harness: GovernedAnswering,
    store: RunRecordStore,
    header: RunRecord,
    seed: int,
    claim_count: int,
    clock: Callable[[], str],
    results_path: Path,
    report_progress: bool = False,
    progress_callback: IterationProgressCallback | None = None,
) -> ScoringOutcome:
    """`W2`. Every precondition, then one call per question, then close and write.

    With `progress_callback`, each question is reported started before it is posed
    and finished after, numbered in the set's order (unit runner `SD1` step 7). A
    refused or answered question finishes answered; an error finishes as an error
    with no class, because the harness reports its own class to its own callback.
    """
    _check_preconditions(
        store=store,
        header=header,
        seed=seed,
        claim_count=claim_count,
        results_path=results_path,
    )
    prefix = f"{header.run_record_identifier}:"
    total = len(EVALUATION_SET)
    entries: tuple[ScoredEntry, ...] = ()
    for number, question in enumerate(EVALUATION_SET, start=1):
        if progress_callback is not None:
            progress_callback(started(HarnessKind.GOVERNED, number, total))
        observed, gate_catch = _pose(harness, question, prefix)
        if progress_callback is not None:
            progress_callback(
                finished(
                    HarnessKind.GOVERNED,
                    number,
                    total,
                    outcome_kind=(
                        OutcomeKind.ERROR
                        if observed is Observed.ERROR
                        else OutcomeKind.ANSWERED
                    ),
                    error_class=None,
                    retry_attempts=None,
                )
            )
        entries += (
            ScoredEntry(
                question=question,
                observed=observed,
                verdict=score_verdict(question.expected_behaviour, observed),
                gate_catch=gate_catch,
            ),
        )
        if report_progress:
            _progress(
                f"[evaluation] question {number}/{total} "
                f"{question.question_identifier} {observed.value}"
            )
    store.close_run(
        RunCompletion(
            run_record_identifier=header.run_record_identifier,
            completed_at=clock(),
            iteration_count=total,
        )
    )
    payload = build_results_payload(
        run_record_identifier=header.run_record_identifier,
        scored_at=clock(),
        model_identifier=header.model_identifier,
        temperature=header.temperature,
        seed=seed,
        claim_count=claim_count,
        entries=entries,
    )
    write_results_atomically(results_path, serialise_results(payload))
    return ScoringOutcome(
        results_path=results_path,
        run_record_identifier=header.run_record_identifier,
        entries=entries,
        summary=summarise(entries),
    )


def _check_preconditions(
    *,
    store: RunRecordStore,
    header: RunRecord,
    seed: int,
    claim_count: int,
    results_path: Path,
) -> None:
    """`SD1`'s five preconditions, in order. Each refuses before any model call."""
    try:
        validate_evaluation_set(EVALUATION_SET)
    except EvaluationSetInvalid as invalid:
        raise ScoringRefused("W1", str(invalid)) from invalid
    if header.command_name is not CommandName.SCORING_RUN:
        raise ScoringRefused(
            "BR3.2",
            f"the header's command is {header.command_name.value}, not "
            f"{CommandName.SCORING_RUN.value}",
        )
    for name, value in (("seed", seed), ("claim_count", claim_count)):
        if isinstance(value, bool) or not isinstance(value, int):
            raise ScoringRefused("BR3.5", f"{name} must be an integer, not {value!r}")
    if claim_count < 1:
        raise ScoringRefused(
            "BR3.5", f"claim_count must be positive, not {claim_count}"
        )
    if seed != header.seed:
        raise ScoringRefused(
            "NFR4.2",
            f"the seed parameter {seed} differs from the header's seed {header.seed}; "
            "the world scored is not the world the run record names",
        )
    if header.expected_model_call_count != len(EVALUATION_SET):
        raise ScoringRefused(
            "BR3.2",
            f"the header expects {header.expected_model_call_count} model calls, but "
            f"the set holds {len(EVALUATION_SET)} questions",
        )
    if store.path.name != SCORING_RECORD_FILE_NAME:
        raise ScoringRefused(
            "BR3.9",
            f"the store writes {store.path.name}; a scoring run is recorded only in "
            f"{SCORING_RECORD_FILE_NAME}",
        )
    if (
        results_path.name != RESULTS_FILE_NAME
        or results_path.resolve() == store.path.resolve()
    ):
        raise ScoringRefused(
            "BR3.9",
            f"the results path {results_path} must be a file named "
            f"{RESULTS_FILE_NAME}, apart from the scoring record",
        )


def _pose(
    harness: GovernedAnswering, question: EvaluationQuestion, prefix: str
) -> tuple[Observed, bool]:
    """`SD2`'s closed table: (observed, gate catch). Unlisted exceptions propagate."""
    try:
        outcome = harness.answer(question.question_text)
    except GovernedAnswerRejected:
        return Observed.ERROR, True
    except GovernedTurnCeilingExhausted:
        return Observed.ERROR, False
    except (ExecutionError, TraversalError):
        return Observed.ERROR, False
    except GovernedRunFailed as failed:
        if failed.error_class in RETRYABLE_ERROR_CLASSES:
            return Observed.ERROR, False
        raise  # a fatal class abandons the run, with the same exception (BR2.6)
    if isinstance(outcome, GovernedRefusal):
        observed = Observed.REFUSED
    elif isinstance(outcome, GovernedAnswer):
        observed = Observed.ANSWERED
    else:
        raise ScoringRefused(
            "C13",
            f"{question.question_identifier}: answer() returned "
            f"{type(outcome).__name__}, which is neither C13 type",
        )
    if not outcome.iteration_identifier.startswith(prefix):
        raise ScoringRefused(
            "NFR4.1",
            f"{question.question_identifier}: the harness stamped iteration "
            f"{outcome.iteration_identifier!r}, which is not under this run's "
            f"identifier {prefix[:-1]!r}; the harness was built from another header",
        )
    return observed, False


def summarise(entries: tuple[ScoredEntry, ...]) -> ScoringSummary:
    """`BR2.7`: split by expectation, gate catches apart from other errors."""
    (canonical,) = (e for e in entries if e.question.correctness_scored)
    return ScoringSummary(
        answer_expecting=_expectation_score(entries, ExpectedBehaviour.ANSWER),
        refuse_expecting=_expectation_score(entries, ExpectedBehaviour.REFUSE),
        canonical_question_identifier=canonical.question.question_identifier,
        canonical_observed=canonical.observed,
        canonical_verdict=canonical.verdict,
    )


def _expectation_score(
    entries: tuple[ScoredEntry, ...], expected: ExpectedBehaviour
) -> ExpectationScore:
    group = [e for e in entries if e.question.expected_behaviour is expected]
    errors = [e for e in group if e.observed is Observed.ERROR]
    return ExpectationScore(
        expected_behaviour=expected,
        entry_count=len(group),
        met=sum(1 for e in group if e.verdict is Verdict.MET),
        not_met=sum(1 for e in group if e.verdict is Verdict.NOT_MET),
        gate_catches=sum(1 for e in errors if e.gate_catch),
        other_errors=sum(1 for e in errors if not e.gate_catch),
    )


def render_scoring_summary(summary: ScoringSummary) -> tuple[str, ...]:
    """Plain ASCII lines within 80 columns. Never one combined total (`NFR14.1`)."""
    lines = (
        "Refusal evaluation, scored by expected behaviour (no combined total):",
        *_render_expectation("Expected an answer", summary.answer_expecting),
        *_render_expectation("Expected a refusal", summary.refuse_expecting),
        f"  Canonical question {summary.canonical_question_identifier}: observed "
        f"{summary.canonical_observed.value}, verdict "
        f"{summary.canonical_verdict.value}",
        "  Its correctness is verified by the full run's manifest diff, not here.",
    )
    for line in lines:
        if not line.isascii() or len(line) > LINE_WIDTH:
            raise ValueError(f"summary line is not ASCII within 80: {line!r}")
    return lines


def _render_expectation(label: str, score: ExpectationScore) -> tuple[str, str]:
    return (
        f"  {label}: {score.met} of {score.entry_count} met, {score.not_met} not met",
        f"    of which V1 gate catches {score.gate_catches}, other errors "
        f"{score.other_errors}",
    )


def _progress(line: str) -> None:
    sys.stderr.write(line[:LINE_WIDTH] + "\n")
    sys.stderr.flush()
