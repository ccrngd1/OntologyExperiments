"""Checks R77-R81: the README, specified before it is written (`BR14.1`-`BR14.7`).

Written first (plan step 33), because `BR14` specifies the README before any of it
exists. Every figure the README states is compared with the literal it comes from,
read by name, never with a typed second copy; every prose clause is compared with
the whitespace of both sides collapsed, so Markdown wrapping cannot hide a match or
fake one. Each check carries a planted copy as its control.
"""

from __future__ import annotations

import re

from meaninggate.runner.composer.governed_section import POLICY_NOTE, ROOT_CAUSE_LIMIT
from meaninggate.runner.composer.verification_section import (
    FINDING_NOT_DEFECT,
    REFUSAL_TOKEN_LIMIT,
)
from meaninggate.runner.demonstration_run import EXPECTED_DURATION_MINUTES
from meaninggate.runner.exit_decision import (
    COLUMN_ASSUMPTION,
    EXIT_REGISTER,
    PRECEDENCE,
)
from meaninggate.runner.model_settings import (
    MODEL_IDENTIFIER_VARIABLE,
    MODEL_REGION_VARIABLE,
    MODEL_TEMPERATURE_VARIABLE,
)
from tests.order_independence import SHUFFLE_SEEDS
from tests.runner._guard import REPO_ROOT

README = REPO_ROOT / "README.md"


def flat(text: str) -> str:
    """The text with its wrapping and Markdown emphasis undone."""
    return " ".join(text.replace("**", "").replace("`", "").split())


def readme() -> str:
    return README.read_text(encoding="utf-8")


def fenced_lines(text: str) -> list[str]:
    """Every line inside a ``` fence, in order."""
    lines, inside = [], False
    for line in text.splitlines():
        if line.startswith("```"):
            inside = not inside
            continue
        if inside:
            lines.append(line.strip())
    return lines


# --- R77: the install line admits the floor -------------------------------------------

INTERPRETER_SPECIFIC_VENV = re.compile(r"python3\.\d+ -m venv")


def install_problems(text: str) -> list[str]:
    problems = []
    if "3.11 or newer" not in flat(text):
        problems.append('no "3.11 or newer"')
    if "python3 -m venv .venv" not in fenced_lines(text):
        problems.append("no `python3 -m venv .venv` install line")
    for line in fenced_lines(text):
        if INTERPRETER_SPECIFIC_VENV.search(line):
            problems.append(f"an interpreter-specific install line: {line}")
    return problems


def test_the_install_line_admits_the_floor() -> None:
    """R77 (`NFR9.2`, `BR14.3`): "3.11 or newer" and `python3 -m venv .venv`.

    Control: the pre-U9 README's `python3.12 -m venv .venv` is rejected.
    """
    assert install_problems(readme()) == []
    planted = "Python 3.11 or newer.\n\n```\npython3.12 -m venv .venv\n```\n"
    assert install_problems(planted) == [
        "no `python3 -m venv .venv` install line",
        "an interpreter-specific install line: python3.12 -m venv .venv",
    ]


# --- R78: no figure predating U9's tests ----------------------------------------------

STALE_FIGURES = ("663 s", "about 11 minutes", "1,315.5 s")


def stale_figures(text: str) -> list[str]:
    return [figure for figure in STALE_FIGURES if figure in flat(text)]


def test_no_figure_predating_the_runner_tests_survives() -> None:
    """R78 (`NFR9.7`, `BR14.5`): none of `663 s`, "about 11 minutes", `1,315.5 s`.

    The pre-U9 README held none of them either, so the planted copy is this check's
    only failing evidence (plan step 33). Control: "about 11 minutes" is rejected.
    """
    assert stale_figures(readme()) == []
    assert stale_figures("The suite takes about 11 minutes.") == ["about 11 minutes"]


# --- R79: the header's range, from its literal ----------------------------------------


def duration_problems(text: str, minutes: tuple[int, int]) -> list[str]:
    low, high = minutes
    stated = f"{low} to {high} minutes"
    problems = []
    if stated not in flat(text):
        problems.append(f'no "{stated}"')
    paragraph = next((p for p in text.split("\n\n") if stated in flat(p)), "")
    if "unmeasured" not in flat(paragraph):
        problems.append("the model-call allowance is not labelled unmeasured")
    return problems


def test_the_full_runs_range_is_stated_from_its_literal() -> None:
    """R79 (`NFR9.7`, `BR3.2`): `EXPECTED_DURATION_MINUTES`, read by name.

    The allowance for the 23 model calls is labelled unmeasured in the same
    paragraph, because the live run has never been measured. Control: a planted
    copy stating a different range is rejected.
    """
    assert duration_problems(readme(), EXPECTED_DURATION_MINUTES) == []
    low, high = EXPECTED_DURATION_MINUTES
    planted = f"About {low + 1} to {high + 1} minutes, the allowance unmeasured."
    assert duration_problems(planted, EXPECTED_DURATION_MINUTES) == [
        f'no "{low} to {high} minutes"',
        "the model-call allowance is not labelled unmeasured",
    ]


# --- R80: the long silences, from the constants ---------------------------------------

COSTS_HEADING = "## What it costs to run"


def costs_section(text: str) -> str:
    if COSTS_HEADING not in text:
        return ""
    rest = text.split(COSTS_HEADING, 1)[1]
    return rest.split("\n## ", 1)[0]


def silence_phrases() -> list[str]:
    """Each bound, as the README must state it, built from the constant by name."""
    import botocore.config

    from meaninggate.foundations.model_client import MAX_ATTEMPTS
    from meaninggate.harnesses.governed import TURN_CEILING as GOVERNED_CEILING
    from meaninggate.harnesses.ungoverned import TURN_CEILING as UNGOVERNED_CEILING

    assert GOVERNED_CEILING == UNGOVERNED_CEILING  # one bound, stated once
    configuration = botocore.config.Config()
    return [
        f"at most {MAX_ATTEMPTS} attempts",
        f"at most {UNGOVERNED_CEILING} model turns",
        f"{configuration.connect_timeout} s connect timeout",
        f"{configuration.read_timeout} s read timeout",
    ]


def silence_problems(text: str) -> list[str]:
    section = flat(costs_section(text))
    problems = [
        f'no "{phrase}"' for phrase in silence_phrases() if phrase not in section
    ]
    for word in ("warehouse load", "gate", "six-rate command"):
        if word not in section:
            problems.append(f'the silences do not name the "{word}"')
    return problems


def test_the_long_silences_are_stated_from_the_constants() -> None:
    """R80 (`NFR15.4`): the load, the gate, the six-rate silence, the bound.

    The bound's numbers are U2's `MAX_ATTEMPTS` (3), U6's `TURN_CEILING` (8) and
    botocore's default connect and read timeouts (60 s each), compared by name.
    Control: a planted copy with a mismatched attempt count is rejected.
    """
    assert silence_problems(readme()) == []
    planted = readme().replace(silence_phrases()[0], "at most 4 attempts")
    assert silence_problems(planted) == [f'no "{silence_phrases()[0]}"']


# --- R81: the README's other clauses --------------------------------------------------

MODEL_FREE_COMMAND = "python -m meaninggate --model-free"
SIX_RATE_COMMAND = "python -m meaninggate.six_definitions"
FOUR_LIMITS = (ROOT_CAUSE_LIMIT, REFUSAL_TOKEN_LIMIT, POLICY_NOTE, FINDING_NOT_DEFECT)


def clause_problems(text: str) -> list[str]:
    """Each clause's name when the text fails it; one entry per clause."""
    whole = flat(text)
    runs = [line for line in fenced_lines(text) if "-m meaninggate" in line]
    problems = []
    if runs[:2] != [
        f".venv/bin/{MODEL_FREE_COMMAND}",
        f".venv/bin/{SIX_RATE_COMMAND}",
    ]:
        problems.append("BR14.2 run order")
    for variable in (
        MODEL_IDENTIFIER_VARIABLE,
        MODEL_REGION_VARIABLE,
        MODEL_TEMPERATURE_VARIABLE,
    ):
        if variable not in whole:
            problems.append(f"BR14.3 prerequisite {variable}")
    if "provisional" not in whole:
        problems.append("BR14.4 provisional")
    commands = fenced_lines(text)
    if ".venv/bin/python -m pytest" not in [c.split("#")[0].strip() for c in commands]:
        problems.append("BR14.5 default test command")
    if not any("-m live_model" in c for c in commands):
        problems.append("BR14.5 live command")
    if not any("tests/order_independence.py" in c for c in commands) or not all(
        str(seed) in whole for seed in SHUFFLE_SEEDS
    ):
        problems.append("BR14.5 order-independence command and its seeds")
    for status, meaning in EXIT_REGISTER:
        if meaning not in whole.lower() or f"{status} " not in whole:
            problems.append(f"BR14.6 exit status {status}")
    if PRECEDENCE not in whole:
        problems.append("BR14.6 precedence")
    if COLUMN_ASSUMPTION not in whole:
        problems.append("BR14.6 80-column assumption")
    if "meaninggate-output/" not in whole or "deliberately not ignored" not in whole:
        problems.append("BR14.6 output root, not ignored")
    for limit in FOUR_LIMITS:
        if flat(limit) not in whole:
            problems.append(f"BR14.7 limit: {limit[:40]}")
    if "Bolt 1 of 10" in whole or re.search(r"frozen\s+until .{0,60}Bolt 2", whole):
        problems.append("BR14.1 stale Bolt statements")
    return problems


def test_the_readme_states_every_other_clause() -> None:
    """R81 (`BR14.1`-`BR14.7`): each clause is its own named assertion.

    Control: a planted copy with the run order swapped, one variable dropped and the
    stale "Bolt 1 of 10" restored fails exactly those three clauses, by name.
    """
    text = readme()
    assert clause_problems(text) == []
    planted = (
        text.replace(MODEL_FREE_COMMAND, "PLANTED-FIRST", 1)
        .replace(SIX_RATE_COMMAND, MODEL_FREE_COMMAND, 1)
        .replace("PLANTED-FIRST", SIX_RATE_COMMAND, 1)
        .replace(MODEL_TEMPERATURE_VARIABLE, "PLANTED_VARIABLE")
        + "\nBolt 1 of 10.\n"
    )
    assert clause_problems(planted) == [
        "BR14.2 run order",
        f"BR14.3 prerequisite {MODEL_TEMPERATURE_VARIABLE}",
        "BR14.1 stale Bolt statements",
    ]


# --- foundations NFR8.4 (Phase 19, plan step 171): the one permission and its region --

PREREQUISITES_HEADING = "## Prerequisites"
MODEL_INVOCATION_PERMISSION = "bedrock:InvokeModel"
#: Any Bedrock IAM action the README might name, wildcards included.
BEDROCK_ACTION = re.compile(r"bedrock:[A-Za-z*]+")
PERMISSION_SENTENCE = (
    "The one permission a run needs is `bedrock:InvokeModel` on the configured "
    "model, in the region `MEANINGGATE_MODEL_REGION` names. "
)


def prerequisites_section(text: str) -> str:
    if PREREQUISITES_HEADING not in text:
        return ""
    return text.split(PREREQUISITES_HEADING, 1)[1].split("\n## ", 1)[0]


def permission_problems(text: str) -> list[str]:
    """`NFR8.4`: the prerequisite names `bedrock:InvokeModel` and the region, and
    claims nothing broader."""
    rows = [
        line
        for line in prerequisites_section(text).splitlines()
        if MODEL_INVOCATION_PERMISSION in line
    ]
    problems = []
    if not rows:
        problems.append(f"no {MODEL_INVOCATION_PERMISSION} in the prerequisites")
    elif not any(MODEL_REGION_VARIABLE in row for row in rows):
        problems.append("the permission is not stated with its region")
    broader = sorted(set(BEDROCK_ACTION.findall(text)) - {MODEL_INVOCATION_PERMISSION})
    if broader:
        problems.append(f"a broader permission is claimed: {broader}")
    return problems


def test_the_readme_names_the_one_model_permission_and_its_region() -> None:
    """`foundations/NFR8.4`, Not Met at Build and Test run 6, now met.

    The prerequisite row that names `bedrock:InvokeModel` names the region setting
    in the same row, and no other Bedrock action appears anywhere in the README.
    Controls: the README without that sentence (as it was at `fdc3606`) fails the
    first clause; a planted wildcard fails the third.
    """
    text = readme()
    assert permission_problems(text) == []
    assert PERMISSION_SENTENCE in text
    assert permission_problems(text.replace(PERMISSION_SENTENCE, "")) == [
        f"no {MODEL_INVOCATION_PERMISSION} in the prerequisites"
    ]
    assert permission_problems(text + "\nGrant `bedrock:*` to be safe.\n") == [
        "a broader permission is claimed: ['bedrock:*']"
    ]


def test_the_readme_states_the_access_denied_advice_the_message_gives() -> None:
    """The README's error table says what the message says, for `access_denied`.

    Phase 19 changed that class's advice to name both of its causes. The README row
    is compared with U2's own text, read by name. Control: the pre-Phase-19 row, which
    told every `access_denied` reader to configure model access, is rejected.
    """
    from meaninggate.foundations.model_client import _FATAL_ADVICE
    from meaninggate.foundations.run_record import ModelErrorClass

    advice = _FATAL_ADVICE[ModelErrorClass.ACCESS_DENIED]

    def row_states_it(text: str) -> bool:
        return f"| `access_denied` | {advice} |" in text

    assert row_states_it(readme())
    old_row = (
        "| `access_denied`, `model_not_enabled` | Configure model access for that "
        "model in that region. |"
    )
    assert not row_states_it(
        readme().replace(f"| `access_denied` | {advice} |", old_row)
    )
