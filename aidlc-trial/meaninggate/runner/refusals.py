"""The refusal catalogue: nine kinds, their messages, and `StartRefused` (`SD4`).

Every kind exits 1 as `could_not_start`. Each has one message builder here, so what a
stranger reads on a refused start is written in one place: the cause, the remedy, and
for the credential kinds the model-free command as a runnable line (`FR9.8`,
`AC4.3.1`). Values from outside the project - a path, an environment value, an
argument - arrive already neutralised by U2's `render_untrusted`.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

MODEL_FREE_COMMAND = "python -m meaninggate --model-free"
MODEL_IDENTIFIER_VARIABLE = "MEANINGGATE_MODEL_IDENTIFIER"
MOVE_ASIDE = "Move it aside, never delete it: it is evidence of an earlier run."


class RefusalKind(StrEnum):
    INVALID_ARGUMENTS = "invalid_arguments"
    MODEL_IDENTIFIER_NOT_CONFIGURED = "model_identifier_not_configured"
    MODEL_SETTING_INVALID = "model_setting_invalid"
    CREDENTIALS_NOT_FOUND = "credentials_not_found"
    RUN_DIRECTORY_EXISTS = "run_directory_exists"
    SCORING_RESULTS_EXIST = "scoring_results_exist"
    SCORING_RECORD_EXISTS = "scoring_record_exists"
    SEED_BINDS_NO_GOVERNED_TERM = "seed_binds_no_governed_term"
    WAREHOUSE_FILE_EXISTS = "warehouse_file_exists"


@dataclass(frozen=True, slots=True)
class PreflightRefusal:
    """A reason not to start. Every line is project text or already neutralised."""

    refusal_kind: RefusalKind
    cause: str
    remedy_lines: tuple[str, ...]
    alternative_command: str | None
    trailer_cause: str
    usage_lines: tuple[str, ...] = ()


class StartRefused(Exception):
    """A refused start. Carries its refusal; the entry point prints and exits 1."""

    def __init__(self, refusal: PreflightRefusal) -> None:
        super().__init__(refusal.cause)
        self.refusal = refusal


_ALTERNATIVE_INTRO = (
    "This needs no credentials, no network access and no spend, and it runs every "
    "stage that needs no model:"
)


def alternative_intro() -> str:
    return _ALTERNATIVE_INTRO


def invalid_arguments(message: str, usage_lines: tuple[str, ...]) -> PreflightRefusal:
    return PreflightRefusal(
        refusal_kind=RefusalKind.INVALID_ARGUMENTS,
        cause=f"the arguments were not understood: {message}.",
        remedy_lines=("Run with --help for the commands and their options.",),
        alternative_command=None,
        trailer_cause="the arguments were not understood; see the usage above",
        usage_lines=usage_lines,
    )


def model_identifier_not_configured() -> PreflightRefusal:
    return PreflightRefusal(
        refusal_kind=RefusalKind.MODEL_IDENTIFIER_NOT_CONFIGURED,
        cause=(
            f"no model is configured. {MODEL_IDENTIFIER_VARIABLE} is unset or blank, "
            "and this run needs model access."
        ),
        remedy_lines=(
            "To configure, set:",
            f"  {MODEL_IDENTIFIER_VARIABLE}=<a Bedrock model identifier>",
            "and, if they differ from the defaults, MEANINGGATE_MODEL_REGION "
            "(us-east-1) and MEANINGGATE_MODEL_TEMPERATURE (0.7, or unset to "
            "send no temperature at all).",
        ),
        alternative_command=MODEL_FREE_COMMAND,
        trailer_cause=(
            "no model access was configured; see the message above for what to set "
            "and for the command that needs none"
        ),
    )


def model_setting_invalid(variable: str, shown_value: str) -> PreflightRefusal:
    return PreflightRefusal(
        refusal_kind=RefusalKind.MODEL_SETTING_INVALID,
        cause=(
            f"{variable} is set to {shown_value}, which is not a valid value. It is "
            "checked here, before any work, so it cannot fail minutes later."
        ),
        remedy_lines=(
            "The identifier is printable ASCII with no whitespace; the region looks "
            "like us-east-1; the temperature is a decimal such as 0.7, or the "
            "literal unset to send no temperature at all.",
        ),
        alternative_command=MODEL_FREE_COMMAND,
        trailer_cause=(
            f"{variable} is not valid; see the message above for what to set and for "
            "the command that needs none"
        ),
    )


def credentials_not_found(
    unresolvable_because: str, error_class_name: str | None
) -> PreflightRefusal:
    because = (
        f" The AWS credential chain raised {error_class_name}."
        if error_class_name is not None
        else f" The check found {unresolvable_because}."
    )
    return PreflightRefusal(
        refusal_kind=RefusalKind.CREDENTIALS_NOT_FOUND,
        cause=(
            "no model credentials found. This run needs model access and cannot "
            f"continue.{because}"
        ),
        remedy_lines=(
            "To configure, set one of:",
            "  AWS_PROFILE=<profile-name>",
            "  AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY",
            "and confirm that the model is enabled in MEANINGGATE_MODEL_REGION.",
        ),
        alternative_command=MODEL_FREE_COMMAND,
        trailer_cause=(
            "no model access was configured; see the message above for what to set "
            "and for the command that needs none"
        ),
    )


def run_directory_exists(shown_path: str) -> PreflightRefusal:
    return PreflightRefusal(
        refusal_kind=RefusalKind.RUN_DIRECTORY_EXISTS,
        cause=f"the run directory {shown_path} already exists, so nothing was written.",
        remedy_lines=(MOVE_ASIDE, "A new run in a second or two gets a new name."),
        alternative_command=None,
        trailer_cause="its run directory already exists; see the message above",
    )


def scoring_results_exist(
    shown_path: str, shown_claimed_record: str | None = None
) -> PreflightRefusal:
    claimed = (
        ""
        if shown_claimed_record is None
        else f" This invocation had already claimed the empty record "
        f"{shown_claimed_record}, which is left in place."
    )
    return PreflightRefusal(
        refusal_kind=RefusalKind.SCORING_RESULTS_EXIST,
        cause=(
            f"the refusal-evaluation results file {shown_path} already exists, and a "
            f"scoring run would replace it.{claimed}"
        ),
        remedy_lines=(MOVE_ASIDE,),
        alternative_command=None,
        trailer_cause="a scoring results file already exists; see the message above",
    )


def scoring_record_exists(shown_path: str) -> PreflightRefusal:
    return PreflightRefusal(
        refusal_kind=RefusalKind.SCORING_RECORD_EXISTS,
        cause=(
            f"the scoring record {shown_path} already exists. It holds an earlier "
            "scoring run's recorded iterations, and appending to it would make two "
            "runs read as one."
        ),
        remedy_lines=(MOVE_ASIDE,),
        alternative_command=None,
        trailer_cause="a scoring record already exists; see the message above",
    )


def seed_binds_no_governed_term(
    seed: int, reason: str, default_seed: int
) -> PreflightRefusal:
    return PreflightRefusal(
        refusal_kind=RefusalKind.SEED_BINDS_NO_GOVERNED_TERM,
        cause=(
            f"the world generated at seed {seed} binds no governed cohort or policy: "
            f"{reason}. The governed question cannot be asked of it."
        ),
        remedy_lines=(f"Seed {default_seed}, the default, binds both.",),
        alternative_command=None,
        trailer_cause=f"seed {seed} binds no governed term; see the message above",
    )


def warehouse_file_exists(
    shown_path: str, left_in_place: tuple[str, ...] = ()
) -> PreflightRefusal:
    """Fires after the claims, so it names exactly what they left (`R17`)."""
    left = (
        " Already claimed by this invocation, and left in place: "
        + ", ".join(left_in_place)
        + "."
        if left_in_place
        else ""
    )
    return PreflightRefusal(
        refusal_kind=RefusalKind.WAREHOUSE_FILE_EXISTS,
        cause=(
            f"the warehouse file {shown_path} already exists, so this invocation "
            f"cannot claim it.{left}"
        ),
        remedy_lines=(
            "Another invocation may be using it. It sits under the ignored "
            "meaninggate-warehouse/ directory and holds no evidence.",
        ),
        alternative_command=None,
        trailer_cause="its warehouse file already exists; see the message above",
    )


#: One builder per kind (`R14`): the catalogue is closed at nine.
MESSAGE_BUILDERS: dict[RefusalKind, Callable[..., PreflightRefusal]] = {
    RefusalKind.INVALID_ARGUMENTS: invalid_arguments,
    RefusalKind.MODEL_IDENTIFIER_NOT_CONFIGURED: model_identifier_not_configured,
    RefusalKind.MODEL_SETTING_INVALID: model_setting_invalid,
    RefusalKind.CREDENTIALS_NOT_FOUND: credentials_not_found,
    RefusalKind.RUN_DIRECTORY_EXISTS: run_directory_exists,
    RefusalKind.SCORING_RESULTS_EXIST: scoring_results_exist,
    RefusalKind.SCORING_RECORD_EXISTS: scoring_record_exists,
    RefusalKind.SEED_BINDS_NO_GOVERNED_TERM: seed_binds_no_governed_term,
    RefusalKind.WAREHOUSE_FILE_EXISTS: warehouse_file_exists,
}
