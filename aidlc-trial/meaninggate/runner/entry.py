"""`main()` and `run_command()`: dispatch, the one broad handler, and the trailer.

Every path ends in 0, 1 or 2, and every path prints the trailer (`BR10.2`,
`BR10.3`). The handlers, in order:

- `StartRefused`: a refused start, printed as its error block; `could_not_start`;
- `typed_stage_errors()`: a typed stop, with its block; `could_not_complete`;
- `VerificationReportRefused`: a malformed report; `could_not_complete`;
- `KeyboardInterrupt` and `BrokenPipeError`, by name; `could_not_complete`;
- THE ONE BROAD HANDLER in the runner: an exception that has already propagated. It
  prints the traceback through U2's `render_untrusted`, the block and the trailer,
  exits 1, and never continues the run. It is not a handler around the gate, which
  stays unwrapped.

`claim_count_for_tests` is keyword-only and reaches only `run_command`; no parser
option reaches it, so the three default commands always use the generator's
default world (`BR1.3`). It exists for the pseudo-terminal test at 300 claims.
"""

from __future__ import annotations

import sys
import traceback

from meaninggate.foundations.output_vocabulary import (
    TerminalCapabilityProfile,
    resolve_terminal_capability,
)
from meaninggate.runner.command_line import (
    ArgumentsRefused,
    Invocation,
    RunnerCommand,
    help_text,
    parse_invocation,
    usage_lines,
)
from meaninggate.runner.composer.error_block import render_error_block
from meaninggate.runner.composer.text import untrusted_inline, untrusted_lines
from meaninggate.runner.composer.trailer import render_trailer
from meaninggate.runner.composer.views import ErrorBlockContent
from meaninggate.runner.dependencies import RunnerDependencies, default_dependencies
from meaninggate.runner.exit_decision import (
    ExitReason,
    could_not_complete_words,
    could_not_start_words,
    status_of,
)
from meaninggate.runner.output_stream import OutputStream
from meaninggate.runner.progress import ProgressReporter
from meaninggate.runner.refusals import (
    PreflightRefusal,
    StartRefused,
    alternative_intro,
    invalid_arguments,
)
from meaninggate.runner.stops import error_block_for, typed_stage_errors
from meaninggate.runner.verification_stage import VerificationReportRefused

_STAGE_TOTALS: dict[RunnerCommand, int] = {
    RunnerCommand.FULL_RUN: 6,
    RunnerCommand.MODEL_FREE: 6,
    RunnerCommand.SCORING_RUN: 4,
    RunnerCommand.SIX_DEFINITIONS: 0,
}
TRACEBACK_LABEL = "The error, as Python reported it:"


def main(argv: list[str] | None = None) -> int:
    """`python -m meaninggate`."""
    return run_command(
        sys.argv[1:] if argv is None else argv, dependencies=default_dependencies()
    )


def six_definitions_main(argv: list[str] | None = None) -> int:
    """`python -m meaninggate.six_definitions`."""
    return run_command(
        sys.argv[1:] if argv is None else argv,
        dependencies=default_dependencies(),
        six_definitions=True,
    )


def refusal_block(refusal: PreflightRefusal) -> ErrorBlockContent:
    return ErrorBlockContent(
        cause=refusal.cause,
        remedy_lines=refusal.remedy_lines,
        alternative_intro=(
            alternative_intro() if refusal.alternative_command is not None else None
        ),
        alternative_command=refusal.alternative_command,
    )


def _profile(
    invocation: Invocation, dependencies: RunnerDependencies, out: OutputStream
) -> TerminalCapabilityProfile:
    """`C1`'s one resolution, from the injected environment, never re-checked."""
    environment = dependencies.resolved_environment()
    return resolve_terminal_capability(
        is_a_terminal=out.isatty(),
        no_colour_env=environment.get("NO_COLOR"),
        term_env=environment.get("TERM"),
        force_colour=invocation.flags.force_colour,
        progress_mode=invocation.flags.progress_mode,
    )


def _dispatch(
    invocation: Invocation,
    dependencies: RunnerDependencies,
    out: OutputStream,
    profile: TerminalCapabilityProfile,
    reporter: ProgressReporter,
    claim_count_for_tests: int | None,
) -> tuple[ExitReason, str]:
    if invocation.command is RunnerCommand.SIX_DEFINITIONS:
        from meaninggate.runner.six_definitions_run import run_six_definitions

        outcome = run_six_definitions(
            invocation,
            dependencies,
            out,
            profile,
            reporter,
            claim_count_for_tests=claim_count_for_tests,
        )
    elif invocation.command is RunnerCommand.SCORING_RUN:
        from meaninggate.runner.scoring_run import run_scoring

        outcome = run_scoring(invocation, dependencies, out, profile, reporter)
    else:
        from meaninggate.runner.demonstration_run import run_demonstration

        outcome = run_demonstration(
            invocation,
            dependencies,
            out,
            profile,
            reporter,
            claim_count_for_tests=claim_count_for_tests,
        )
    return outcome.reason, outcome.sentence


def run_command(
    argv: list[str],
    *,
    dependencies: RunnerDependencies,
    claim_count_for_tests: int | None = None,
    six_definitions: bool = False,
) -> int:
    """One invocation. Returns its status, 0, 1 or 2; never raises for a run's error."""
    out = OutputStream(dependencies.resolved_stream())
    try:
        invocation = parse_invocation(argv, six_definitions=six_definitions)
    except ArgumentsRefused as refused:
        refusal = invalid_arguments(
            untrusted_inline(str(refused)),
            usage_lines(six_definitions=six_definitions),
        )
        out.lines(refusal.usage_lines)
        out.lines(render_error_block(refusal_block(refusal)))
        out.lines(render_trailer(could_not_start_words(refusal.trailer_cause)))
        return status_of(ExitReason.COULD_NOT_START)
    if invocation.help_requested:
        out.lines(help_text(six_definitions=six_definitions))
        return 0
    profile = _profile(invocation, dependencies, out)
    reporter = ProgressReporter(
        stream=out,
        stage_total=_STAGE_TOTALS[invocation.command],
        rewrite=profile.progress_updates_in_place,
        clock=dependencies.clock,
    )
    try:
        reason, sentence = _dispatch(
            invocation, dependencies, out, profile, reporter, claim_count_for_tests
        )
    except StartRefused as refused:
        reporter.close_open_line()
        out.lines(render_error_block(refusal_block(refused.refusal)))
        reason = ExitReason.COULD_NOT_START
        sentence = could_not_start_words(refused.refusal.trailer_cause)
    except typed_stage_errors() as error:
        reporter.close_open_line()
        out.lines(render_error_block(error_block_for(error, reporter.current_stage)))
        reason = ExitReason.COULD_NOT_COMPLETE
        sentence = could_not_complete_words(reporter.current_stage)
    except VerificationReportRefused as refused:
        reporter.close_open_line()
        out.lines(
            render_error_block(
                ErrorBlockContent(
                    cause=(
                        "the verification report was refused: "
                        f"{untrusted_inline(str(refused))}. Nothing was composed "
                        "from it."
                    )
                )
            )
        )
        reason = ExitReason.COULD_NOT_COMPLETE
        sentence = could_not_complete_words(reporter.current_stage)
    except KeyboardInterrupt:
        reporter.close_open_line()
        out.lines(render_error_block(ErrorBlockContent(cause="interrupted.")))
        reason = ExitReason.COULD_NOT_COMPLETE
        sentence = could_not_complete_words(reporter.current_stage)
    except BrokenPipeError:
        return status_of(ExitReason.COULD_NOT_COMPLETE)  # the reader went away
    except Exception as error:  # THE ONE BROAD HANDLER: never continues the run
        reporter.close_open_line()
        report = "".join(traceback.format_exception(error))
        out.lines(
            render_error_block(
                ErrorBlockContent(
                    cause=(
                        f"{reporter.current_stage} stopped with an unexpected "
                        f"{type(error).__name__}. This is a defect in the "
                        "demonstration, not a finding."
                    ),
                    diagnostic_label=TRACEBACK_LABEL,
                    diagnostic_lines=untrusted_lines(report, indent=4),
                )
            )
        )
        reason = ExitReason.COULD_NOT_COMPLETE
        sentence = could_not_complete_words(reporter.current_stage)
    try:
        out.lines(render_trailer(sentence))
    except BrokenPipeError:
        return status_of(ExitReason.COULD_NOT_COMPLETE)
    return status_of(reason)
