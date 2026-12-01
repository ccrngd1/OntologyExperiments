"""The command surface (`C1`): four commands, two output flags, one stream (`SD3`).

`StdoutArgumentParser` raises `ArgumentsRefused` in place of argparse's `error` and
`exit`, so nothing is written to stderr, the status is never argparse's 2, and the
entry point prints the usage and the message through U2's `render_untrusted` on
stdout (`BR1.9`, `NFR14.1`). `--help` is handled here too, with a fixed text, so the
parser never writes at all and a wide terminal cannot widen the usage past 80.

No option reaches the claim count on the full, model-free or six-rate commands: it is
fixed at the generator's default (`BR1.3`). The scoring command requires both `--seed`
and `--claim-count`, with no defaults (`BR11.1`).
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from enum import StrEnum
from typing import NoReturn

from meaninggate.runner.exit_decision import help_lines

DEFAULT_SEED = 7
MAIN_PROGRAM = "python -m meaninggate"
SIX_DEFINITIONS_PROGRAM = "python -m meaninggate.six_definitions"
MAIN_USAGE = (
    "usage: python -m meaninggate [--model-free] [--seed N]",
    "                             [--color {auto,always,never}] [--no-color]",
    "                             [--progress {auto,inline,append}]",
    "       python -m meaninggate --score-refusal-evaluation --seed N",
    "                             --claim-count N [output options]",
    "       python -m meaninggate.six_definitions [--seed N] [output options]",
)
SIX_DEFINITIONS_USAGE = (
    "usage: python -m meaninggate.six_definitions [--seed N]",
    "                             [--color {auto,always,never}] [--no-color]",
    "                             [--progress {auto,inline,append}]",
)


class RunnerCommand(StrEnum):
    FULL_RUN = "full_run"
    MODEL_FREE = "model_free"
    SIX_DEFINITIONS = "six_definitions"
    SCORING_RUN = "scoring_run"


class ArgumentsRefused(Exception):
    """The arguments were not understood. Printed on stdout; the status is 1."""


@dataclass(frozen=True, slots=True)
class OutputFlags:
    colour: str = "auto"  # auto | always | never
    progress: str = "auto"  # auto | inline | append

    @property
    def force_colour(self) -> bool | None:
        return {"always": True, "never": False}.get(self.colour)

    @property
    def progress_mode(self) -> str | None:
        return None if self.progress == "auto" else self.progress


@dataclass(frozen=True, slots=True)
class Invocation:
    command: RunnerCommand
    seed: int
    claim_count: int | None  # the scoring command's only; None means U3's default
    flags: OutputFlags
    help_requested: bool = False


class StdoutArgumentParser(argparse.ArgumentParser):
    """argparse, raising where it would print to stderr and exit 2 (`D1`)."""

    def error(self, message: str) -> NoReturn:
        raise ArgumentsRefused(message)

    def exit(self, status: int = 0, message: str | None = None) -> NoReturn:
        if status != 0 or message:
            raise ArgumentsRefused(message or f"argument parsing ended with {status}")
        raise SystemExit(0)  # never reached: --help is handled without argparse


class _Integer:
    """An ASCII-digit integer. Named `int` so argparse's message names it so."""

    __name__ = "int"

    def __call__(self, text: str) -> int:
        if not (text.isascii() and text.isdigit()):
            raise ValueError(text)
        return int(text)


class _PositiveInteger(_Integer):
    __name__ = "positive int"

    def __call__(self, text: str) -> int:
        value = super().__call__(text)
        if value < 1:
            raise ValueError(text)
        return value


def _add_output_options(parser: StdoutArgumentParser) -> None:
    parser.add_argument("--seed", type=_Integer(), default=None)
    parser.add_argument(
        "--color", choices=("auto", "always", "never"), default=None, dest="colour"
    )
    parser.add_argument("--no-color", action="store_true", dest="no_colour")
    parser.add_argument(
        "--progress", choices=("auto", "inline", "append"), default="auto"
    )
    parser.add_argument("-h", "--help", action="store_true", dest="help_requested")


def build_main_parser() -> StdoutArgumentParser:
    parser = StdoutArgumentParser(
        prog=MAIN_PROGRAM, usage="\n".join(MAIN_USAGE), add_help=False
    )
    commands = parser.add_mutually_exclusive_group()
    commands.add_argument("--model-free", action="store_true", dest="model_free")
    commands.add_argument(
        "--score-refusal-evaluation", action="store_true", dest="scoring"
    )
    parser.add_argument("--claim-count", type=_PositiveInteger(), default=None)
    _add_output_options(parser)
    return parser


def build_six_definitions_parser() -> StdoutArgumentParser:
    parser = StdoutArgumentParser(
        prog=SIX_DEFINITIONS_PROGRAM,
        usage="\n".join(SIX_DEFINITIONS_USAGE),
        add_help=False,
    )
    _add_output_options(parser)
    return parser


def _flags(namespace: argparse.Namespace) -> OutputFlags:
    if namespace.no_colour and namespace.colour not in (None, "never"):
        raise ArgumentsRefused("argument --no-color: not allowed with --color")
    colour = "never" if namespace.no_colour else (namespace.colour or "auto")
    return OutputFlags(colour=colour, progress=namespace.progress)


def parse_invocation(argv: list[str], *, six_definitions: bool) -> Invocation:
    """The one parse. Raises `ArgumentsRefused` and prints nothing."""
    parser = build_six_definitions_parser() if six_definitions else build_main_parser()
    namespace = parser.parse_args(argv)
    flags = _flags(namespace)
    if six_definitions:
        command = RunnerCommand.SIX_DEFINITIONS
    elif namespace.scoring:
        command = RunnerCommand.SCORING_RUN
    elif namespace.model_free:
        command = RunnerCommand.MODEL_FREE
    else:
        command = RunnerCommand.FULL_RUN
    claim_count = getattr(namespace, "claim_count", None)
    if namespace.help_requested:
        return Invocation(command, DEFAULT_SEED, None, flags, help_requested=True)
    if command is RunnerCommand.SCORING_RUN:
        if namespace.seed is None or claim_count is None:
            raise ArgumentsRefused(
                "the scoring command requires both --seed and --claim-count"
            )
        return Invocation(command, namespace.seed, claim_count, flags)
    if claim_count is not None:
        raise ArgumentsRefused(
            "argument --claim-count: only the scoring command takes a claim count; "
            "the other commands always use the generator's default"
        )
    seed = DEFAULT_SEED if namespace.seed is None else namespace.seed
    return Invocation(command, seed, None, flags)


def usage_lines(*, six_definitions: bool) -> tuple[str, ...]:
    return SIX_DEFINITIONS_USAGE if six_definitions else MAIN_USAGE


def help_text(*, six_definitions: bool) -> tuple[str, ...]:
    """The fixed `--help` text, with the exit register from `exit_decision`."""
    if six_definitions:
        commands: tuple[str, ...] = (
            "Prints the six denial-rate definitions over one generated world, and a",
            "one-sentence result. No model, no credentials and no network.",
        )
    else:
        commands = (
            "Commands:",
            "  python -m meaninggate                the full run: 23 model calls,",
            "                                       the contrast and verification",
            "  python -m meaninggate --model-free   every stage that needs no model",
            "  python -m meaninggate.six_definitions",
            "                                       the six definitions only",
            "  python -m meaninggate --score-refusal-evaluation --seed N",
            "      --claim-count N                  the opt-in refusal evaluation",
        )
    options = (
        "Options:",
        "  --seed N                 the world's seed (default 7); required, with",
        "                           --claim-count, by the scoring command",
        "  --color {auto,always,never}, --no-color",
        "                           colour on the status tokens and section rules",
        "  --progress {auto,inline,append}",
        "                           rewrite the in-flight progress line, or append",
        "  -h, --help               this text",
    )
    return (
        *usage_lines(six_definitions=six_definitions),
        "",
        *commands,
        "",
        *options,
        "",
        *help_lines(),
    )
