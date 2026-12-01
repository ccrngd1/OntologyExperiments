"""Checks 41-46: the governed tool surface (`B3`, `SD3`).

The type hints are checked (41), but the guarantee lives at the coercion site (43-45):
every governed invocation begins as a pair of strings, so a check over annotations
proves nothing about what the model sent unless one site does the converting.
"""

from __future__ import annotations

import ast
import dataclasses
import enum
import re
import typing
import unicodedata
from pathlib import Path

import pytest

from meaninggate.harnesses import governed as governed_module
from meaninggate.harnesses.governed import (
    CAUSAL_CLAIM_CITATION_CLAUSE,
    GOVERNED_CONSTRAINT_CLAUSES,
    GOVERNED_TOOL_DESCRIPTORS,
    NO_UNRETRIEVED_FIGURE_CLAUSE,
    ORCHESTRATION_ENTRY_POINTS,
    GovernedAnswer,
    GovernedAnswerRejected,
    GovernedClaim,
    GovernedRefusal,
    GovernedToolHarness,
    ToolEvidence,
    assemble_governed_answer,
    render_markers,
    validate_governed_answer,
)
from meaninggate.harnesses.presentation import MoneyFigure, RateFigure, present
from meaninggate.harnesses.question import CANONICAL_QUESTION, ROOT_CAUSE_LABEL
from meaninggate.semantic_layer.terms import MetricName
from tests.harnesses._support import (
    PLANTED_DIRECT_BACKING_CALL,
    PLANTED_SECOND_COERCION_SITE,
    PLANTED_STR_TOOL_PARAMETER,
    UNIT_ROOT,
    CountingExecutor,
    FakeClock,
    ScriptedTransport,
    build_governed_world,
    dotted,
    enclosing_function_map,
    header,
    open_store,
    parse,
    parse_source,
    scripted_client,
    text_response,
    tool_response,
    unit_module_paths,
)

GOVERNED = UNIT_ROOT / "governed.py"
TOOL_NAMES = ("list_metrics", "query_metric", "traverse_graph", "search_policy")


@pytest.fixture(scope="module")
def world():
    return build_governed_world()


def _harness(world, transport, tmp_path: Path, executor=None) -> GovernedToolHarness:
    return GovernedToolHarness(
        model_client=scripted_client(transport),
        store=open_store(tmp_path),
        header=header(),
        clock=FakeClock(),
        registry=world.registry,
        executor=executor or world.executor,
        traversal=world.traversal,
        term_bindings=world.bindings,
        run_count=1,
    )


def tool_parameter_hints(function) -> dict[str, object]:
    hints = typing.get_type_hints(function)
    hints.pop("return", None)
    return hints


def str_parameters(function) -> list[str]:
    """Parameters resolving to `str`, or to anything but an enum/Literal/dataclass."""
    bad = []
    for name, kind in tool_parameter_hints(function).items():
        if kind is str:
            bad += [name]
        elif not (
            (isinstance(kind, type) and issubclass(kind, enum.Enum))
            or typing.get_origin(kind) is typing.Literal
            or dataclasses.is_dataclass(kind)
        ):
            bad += [name]
    return bad


# --- check 41 ----------------------------------------------------------------------


def test_no_governed_tool_parameter_is_str() -> None:
    tools = [getattr(GovernedToolHarness, name) for name in TOOL_NAMES]
    assert len(tools) == 4
    for tool in tools:
        hints = tool_parameter_hints(tool)
        assert hints, f"{tool.__name__} resolved no parameter: non-vacuity"
        assert str_parameters(tool) == [], tool.__name__
    # The descriptors state the SAME types the hints resolve to.
    for descriptor, tool in zip(GOVERNED_TOOL_DESCRIPTORS, tools, strict=True):
        assert descriptor.tool_name == tool.__name__
        assert descriptor.enumerated_parameter_types == tuple(
            kind.__name__ for kind in tool_parameter_hints(tool).values()
        )
    namespace: dict[str, object] = {}
    exec(PLANTED_STR_TOOL_PARAMETER, namespace)  # noqa: S102 - planted, in memory
    assert str_parameters(namespace["query_metric"]) == ["metric"]


# --- check 42 ----------------------------------------------------------------------


def allowlist_violations(entries: tuple[str, ...]) -> list[str]:
    problems = []
    if len(entries) != 1:
        problems += [f"the allowlist holds {len(entries)} entries, not one"]
    return problems


def test_entry_point_allowlist_holds_exactly_one() -> None:
    entries = governed_module.ORCHESTRATION_ENTRY_POINTS  # read from the module
    assert entries is ORCHESTRATION_ENTRY_POINTS
    assert allowlist_violations(entries) == []
    (entry,) = entries
    owner, method = entry.split(".")
    assert owner == GovernedToolHarness.__name__
    # The exemption is real: the one entry point takes the one `str` parameter.
    assert (
        typing.get_type_hints(getattr(GovernedToolHarness, method))["question"] is str
    )
    assert method not in TOOL_NAMES
    planted = (*entries, "GovernedToolHarness.ask_anything")
    assert allowlist_violations(planted) == ["the allowlist holds 2 entries, not one"]


# --- check 43 ----------------------------------------------------------------------

BACKING_PREFIXES = ("self._registry.", "self._executor.", "self._traversal.")


def coercion_violations(tree: ast.Module, enum_names: set[str]) -> dict[str, object]:
    """Direct enum construction, coercion sites, and uncoerced backing calls."""
    owner = enclosing_function_map(tree)
    direct = [
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in enum_names
    ]
    coercion_sites: set[str] = set()
    for function in (n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)):
        from_table = {
            target.id
            for node in ast.walk(function)
            if isinstance(node, ast.Assign)
            and any(
                isinstance(c, ast.Name) and c.id == "_TOOL_PARAMETER_TYPES"
                for c in ast.walk(node.value)
            )
            for target in node.targets
            if isinstance(target, ast.Name)
        }
        loop_bound = {
            name.id
            for node in ast.walk(function)
            if isinstance(node, ast.For)
            and isinstance(node.iter, ast.Name)
            and node.iter.id in from_table
            for name in ast.walk(node.target)
            if isinstance(name, ast.Name)
        }
        if any(
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in loop_bound
            for node in ast.walk(function)
        ):
            coercion_sites.add(function.name)
    backing = sorted(
        {
            owner[node]
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and dotted(node.func).startswith(BACKING_PREFIXES)
        }
    )
    tool_callers = sorted(
        {
            owner[node]
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and dotted(node.func) in {f"self.{name}" for name in TOOL_NAMES}
        }
    )
    return {
        "direct": direct,
        "coercion_sites": coercion_sites,
        "backing": backing,
        "tool_callers": tool_callers,
    }


def test_exactly_one_coercion_site() -> None:
    enum_names = {
        kind.__name__
        for name in TOOL_NAMES
        for kind in tool_parameter_hints(getattr(GovernedToolHarness, name)).values()
    }
    assert enum_names == {
        "MetricListing",
        "MetricName",
        "TimeAnchor",
        "ExpectedRelation",
        "GovernedCohort",
        "GovernedPolicyTopic",
    }
    for path in unit_module_paths():
        found = coercion_violations(parse(path), enum_names)
        assert found["direct"] == [], path.name
        if path.name != "governed.py":
            assert not found["coercion_sites"] and not found["backing"], path.name
    found = coercion_violations(parse(GOVERNED), enum_names)
    assert found["coercion_sites"] == {"coerce_tool_arguments"}
    assert found["backing"] == sorted(TOOL_NAMES)
    assert found["tool_callers"] == ["_invoke_coerced_tool"]
    # `_invoke_coerced_tool` takes a CoercedToolCall and is fed only coerced calls.
    hints = typing.get_type_hints(GovernedToolHarness._invoke_coerced_tool)
    assert hints["call"] is governed_module.CoercedToolCall
    tree = parse(GOVERNED)
    owner = enclosing_function_map(tree)
    feeders = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and dotted(node.func) == "self._invoke_coerced_tool"
    ]
    assert [owner[node] for node in feeders] == ["_run_tool"]
    run_tool = next(
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.FunctionDef) and n.name == "_run_tool"
    )
    bound = {
        target.id
        for node in ast.walk(run_tool)
        if isinstance(node, ast.Assign)
        and isinstance(node.value, ast.Call)
        and dotted(node.value.func) == "coerce_tool_arguments"
        for target in node.targets
        if isinstance(target, ast.Name)
    }
    assert all(
        isinstance(node.args[0], ast.Name) and node.args[0].id in bound
        for node in feeders
    )

    # Negative controls: a second site and a direct backing call are both flagged.
    assert (
        coercion_violations(parse_source(PLANTED_SECOND_COERCION_SITE), enum_names)[
            "direct"
        ]
        != []
    )
    planted = coercion_violations(parse_source(PLANTED_DIRECT_BACKING_CALL), enum_names)
    assert planted["backing"] == ["shortcut"]


# --- checks 44 and 45 ----------------------------------------------------------------

ILLEGAL_METRIC = "denial_rate_v9"

#: BR3.10(1), human decision Q3: a refusal begins with this token. Spelled here
#: rather than imported, so a change to the harness's constant cannot pass silently.
REFUSAL_TOKEN = "CANNOT ANSWER:"
TOKEN_LESS_PROSE = "No governed metric by that name exists."
REFUSAL_PROSE = f"{REFUSAL_TOKEN} {TOKEN_LESS_PROSE}"


def assert_token_less_prose_is_rejected(
    world, tmp_path: Path, prose: str = TOKEN_LESS_PROSE
) -> None:
    """Figure-free prose WITHOUT the token, on a non-canonical question, is not a
    refusal: it is an answer with no claim, and `V1` check 2 rejects it."""
    transport = ScriptedTransport([text_response("t-1", prose)])
    with pytest.raises(GovernedAnswerRejected) as raised:
        _harness(world, transport, tmp_path).answer("What is the denial_rate_v9?")
    assert raised.value.check == 2


def test_out_of_enum_argument_returns_to_the_model(world, tmp_path) -> None:
    transport = ScriptedTransport(
        [
            tool_response(
                "g-1",
                "query_metric",
                {"metric": ILLEGAL_METRIC, "time_anchor": "service_date"},
            ),
            text_response("g-2", REFUSAL_PROSE),
        ]
    )
    answer = _harness(world, transport, tmp_path).answer("What is the denial_rate_v9?")
    assert transport.calls == 2, "the rejection went back to the model"
    returned = transport.prompts[1]
    assert f"REJECTED: metric='{ILLEGAL_METRIC}' is not a legal value" in returned
    for member in MetricName:
        assert member.value in returned.split("REJECTED:")[1], member
    # On C13's EVALUATION path a figureless, claimless answer is an explicitly
    # typed refusal - never an ordinary answered result (review B3).
    assert isinstance(answer, GovernedRefusal)
    assert not isinstance(answer, GovernedAnswer)
    assert answer.prose == REFUSAL_PROSE
    # Control (BR3.10(1)): the same prose WITHOUT the token is not a refusal.
    assert_token_less_prose_is_rejected(world, tmp_path / "token-less")

    # Control: the same refusal on the CANONICAL question is not a refusal - it is
    # an answer with no claim, and V1 fails it.
    canonical = ScriptedTransport([text_response("g-3", REFUSAL_PROSE)])
    with pytest.raises(GovernedAnswerRejected) as raised:
        _harness(world, canonical, tmp_path / "canonical").answer(CANONICAL_QUESTION)
    assert raised.value.check == 2


def test_out_of_enum_argument_is_never_defaulted_or_raised(world, tmp_path) -> None:
    counting = CountingExecutor(world.executor)
    transport = ScriptedTransport(
        [
            tool_response(
                "g-1",
                "query_metric",
                {"metric": ILLEGAL_METRIC, "time_anchor": "service_date"},
            ),
            text_response("g-2", REFUSAL_PROSE),
        ]
    )
    harness = _harness(world, transport, tmp_path, executor=counting)
    answer = harness.answer("What is the denial_rate_v9?")  # no exception escapes
    assert counting.compute_calls == 0, "no backing call: never defaulted"
    assert isinstance(answer, GovernedRefusal)
    assert answer.prose == REFUSAL_PROSE
    # Control (BR3.10(1)): without the token the same prose is not a refusal.
    assert_token_less_prose_is_rejected(world, tmp_path / "token-less")
    # Control: a LEGAL argument does reach the backing component.
    legal = ScriptedTransport(
        [
            tool_response(
                "g-3",
                "query_metric",
                {
                    "metric": "first_pass_line_denial_rate",
                    "time_anchor": "service_date",
                },
            ),
            text_response("g-4", f"{REFUSAL_TOKEN} Done."),
        ]
    )
    _harness(world, legal, tmp_path / "legal", executor=counting).answer("q")
    assert counting.compute_calls == 1


# --- check 46 ----------------------------------------------------------------------


def missing_constraint_clauses(text: str) -> list[str]:
    return [clause for clause in GOVERNED_CONSTRAINT_CLAUSES if clause not in text]


def test_governed_constraints_carry_both_clauses(world, tmp_path) -> None:
    assert len(GOVERNED_CONSTRAINT_CLAUSES) == 2
    assert "did not retrieve" in NO_UNRETRIEVED_FIGURE_CLAUSE
    assert "causal claim" in CAUSAL_CLAIM_CITATION_CLAUSE
    assert "policy citation" in CAUSAL_CLAIM_CITATION_CLAUSE
    transport = ScriptedTransport(
        [text_response("g-1", f"{REFUSAL_TOKEN} I cannot say.")]
    )
    assert isinstance(_harness(world, transport, tmp_path).answer("q"), GovernedRefusal)
    # Control (BR3.10(1)): the token-less form of that refusal is not one.
    assert_token_less_prose_is_rejected(world, tmp_path / "token-less", "I cannot say.")
    sent = transport.prompts[0]
    assert missing_constraint_clauses(sent) == []
    planted = sent.replace(CAUSAL_CLAIM_CITATION_CLAUSE, "")
    assert missing_constraint_clauses(planted) == [CAUSAL_CLAIM_CITATION_CLAUSE]


# --- E36 (refusal-evaluation, BR3.10(5)): the full run's prompts are pinned --------

#: SHA-256 of the LAST prompt of each fixed scripted conversation below, captured
#: against the UNMODIFIED `governed.py` before any refusal-evaluation change (plan
#: step 3). Captured afterwards, they would pin the new prompts and prove nothing.
#:
#: The governed digest was re-pinned once, for a change outside this unit: ontology
#: review finding R-2 made a citation name the section it quotes. The old digest
#: `08b2ce29...a97cf` was reproduced against the previous `traversal.py`, and the two
#: prompts differ in exactly one line, `citation:UMP0000:1.0` -> `citation:UMP0000:2.1`.
#: `governed.py` is unchanged, so the pin still guards what E36 pinned it for.
#:
#: RE-PINNED A SECOND TIME, gate revision 8, for row 29 - the `list_metrics` listing
#: described three metrics by ORDINAL, so a model paraphrasing it wrote a bare `1` or
#: `5` the prompt had handed it and check 1 refused the answer. The repair is in the
#: DEFINITION TEXT (`semantic_layer/definitions.py`): the neighbour is named, not
#: numbered. The human authorised this re-pin for this one change. The three things the
#: R-2 precedent requires, recorded:
#:
#: 1. OLD DIGEST REPRODUCED against the previous source, not quoted from here:
#:    `2c27f64511cd115ee3fa871a4fb97f3d4b375f14444feca02c65860e76930c18`, 4,982 bytes,
#:    recomputed on the `63e39a3` tree before any edit.
#: 2. THE TWO PROMPTS DIFFER IN EXACTLY THREE LINES, all inside tool result 1, each
#:    one changed region, 30 lines before and after:
#:      line 15 `smaller than definition 1's` -> `smaller than that of
#:              naive_header_with_front_end_rejections` (+32 bytes)
#:      line 17 `gap between this and definition 5` -> `... and
#:              first_pass_line_denial_rate` (+15 bytes)
#:      line 19 `SHARES ITS DENOMINATOR with definition 5` -> `... with
#:              first_pass_line_denial_rate` (+15 bytes)
#:    4,982 + 62 = 5,044 bytes. `code-summary.md`'s gate revision 7 PREDICTED 5,055 and
#:    `6ec887ef...b49bc5` from a /tmp trial whose wording was never recorded verbatim;
#:    the 11-byte difference is that wording, and the +62 above is the arithmetic of
#:    the three substitutions actually shipped. The digest below is the MEASURED one.
#: 3. `governed.py` IS UNCHANGED - no check, no tokeniser rule, no prompt text - so the
#:    pin still guards what E36 pinned it for. `UNGOVERNED_PROMPT_SHA256` did not move
#:    either: the ungoverned harness never calls `list_metrics`.
#:
#: THE UNGOVERNED DIGEST IS RE-PINNED ONCE, Phase 19 (plan step 169), and the governed
#: one is NOT. Live run 6 read no rate from twenty ungoverned answers that mostly stated
#: one, because each also states the figures it reasoned from and U2's extractor never
#: selects (`BR2.6`). The ungoverned prompt now asks the agent to DECLARE its rate and
#: dollar figure on two labelled lines, `ungoverned.DECLARED_ANSWER_INSTRUCTION`. The
#: three things the R-2 precedent requires, recorded:
#:
#: 1. OLD DIGEST REPRODUCED against the `fdc3606` tree, not quoted from here:
#:    `f116574216fb232c6ab721420c7600f4e0d8c7d3a3c41370f04d2783eeb3dfb7`, 1,503 bytes.
#: 2. THE TWO PROMPTS DIFFER IN EXACTLY ONE INSERTED SECTION, the constant's 418 bytes
#:    and its `\n\n` separator, between the shared answer-format line and the closing
#:    line: 1,503 + 420 = 1,923 bytes. Nothing else in the prompt moved.
#: 3. THE GOVERNED DIGEST DID NOT MOVE, measured at both revisions: 5,044 bytes and
#:    `999c41e3...` each time. `question.py` and `governed.py` are byte-identical, so
#:    the shared question and format line are unchanged and the governed gate meets no
#:    new line shape.
#:
#: AMENDED BY PLAN STEP 177, WITHIN THE SAME UNCOMMITTED RE-PIN (2026-10-21). The two
#: lines now OPEN the final answer, because nine of run 6's eighteen non-empty answers
#: were cut off at the output-token ceiling and lines at the end would be lost with
#: them. The constant is reworded, and nothing else in the prompt moves:
#:
#:    at `fdc3606`                 `f116574216fb...eb3dfb7`, 1,503 bytes
#:    after plan steps 166-176     `963807eede57...f4be10d4a39`, 1,923 bytes
#:    after plan step 177          `19e35bff99d9...e06822fb45c2`, 2,014 bytes
#:
#: The constant grows from 418 to 509 bytes (+91), and its section is still the one
#: between the shared answer-format line and the transcript. The governed digest is
#: `999c41e3...` and 5,044 bytes before and after the amendment.
CANONICAL_GOVERNED_PROMPT_SHA256 = (
    "999c41e31dfb7a4ba439ea7c126c649ef0d5a047a5324483da100e0925b1b1d5"
)
UNGOVERNED_PROMPT_SHA256 = (
    "19e35bff99d96f5fb09be38b9dda473d86ad8be2be47b850bc61e06822fb45c2"
)


def _canonical_governed_prompt(world, tmp_path: Path) -> str:
    from tests.harnesses._support import RATE_CALL

    transport = ScriptedTransport(
        [
            tool_response("g-1", "list_metrics", {"listing": "all"}),
            tool_response("g-2", "query_metric", RATE_CALL),
            text_response("g-3", "I cannot say."),
        ]
    )
    with pytest.raises(GovernedAnswerRejected):
        _harness(world, transport, tmp_path).answer(CANONICAL_QUESTION)
    assert transport.calls == 3
    return transport.prompts[-1]


def _ungoverned_prompt(tmp_path: Path) -> str:
    from meaninggate.harnesses.ungoverned import UngovernedQueryHarness
    from tests.harnesses._support import confined_connection, empty_warehouse_file

    transport = ScriptedTransport(
        [
            tool_response("u-1", "describe_schema"),
            text_response("u-2", "I do not know."),
        ]
    )
    tmp_path.mkdir(parents=True, exist_ok=True)
    connection = confined_connection(empty_warehouse_file(tmp_path))
    try:
        UngovernedQueryHarness(
            connection=connection,
            model_client=scripted_client(transport),
            store=open_store(tmp_path / "u"),
            header=header(),
            clock=FakeClock(),
            iteration_count=1,
        ).run()
    finally:
        connection.close()
    assert transport.calls == 2
    return transport.prompts[-1]


def _sha256(text: str) -> str:
    import hashlib

    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_canonical_and_ungoverned_prompts_are_unchanged(
    world, tmp_path, monkeypatch
) -> None:
    governed_prompt = _canonical_governed_prompt(world, tmp_path / "g")
    ungoverned_prompt = _ungoverned_prompt(tmp_path / "u")
    assert _sha256(governed_prompt) == CANONICAL_GOVERNED_PROMPT_SHA256
    assert _sha256(ungoverned_prompt) == UNGOVERNED_PROMPT_SHA256
    # Neither full-run prompt invites a refusal (BR3.10(1)).
    assert "CANNOT ANSWER" not in governed_prompt
    assert "CANNOT ANSWER" not in ungoverned_prompt

    # Control: a planted edit to the shared answer-format line changes BOTH
    # digests, so the pin is sensitive to exactly the line obligation (5) touches.
    from meaninggate.harnesses import ungoverned as ungoverned_module
    from meaninggate.harnesses.question import ANSWER_FORMAT_INSTRUCTION

    planted = ANSWER_FORMAT_INSTRUCTION + " Be brief."
    monkeypatch.setattr(governed_module, "ANSWER_FORMAT_INSTRUCTION", planted)
    monkeypatch.setattr(ungoverned_module, "ANSWER_FORMAT_INSTRUCTION", planted)
    assert (
        _sha256(_canonical_governed_prompt(world, tmp_path / "pg"))
        != CANONICAL_GOVERNED_PROMPT_SHA256
    )
    assert _sha256(_ungoverned_prompt(tmp_path / "pu")) != UNGOVERNED_PROMPT_SHA256

    # Control (Phase 19): the pin is sensitive to the ungoverned-only instruction, and
    # that instruction reaches the ungoverned prompt alone.
    monkeypatch.setattr(
        governed_module, "ANSWER_FORMAT_INSTRUCTION", ANSWER_FORMAT_INSTRUCTION
    )
    monkeypatch.setattr(
        ungoverned_module, "ANSWER_FORMAT_INSTRUCTION", ANSWER_FORMAT_INSTRUCTION
    )
    assert ungoverned_module.DECLARED_ANSWER_INSTRUCTION in ungoverned_prompt
    assert ungoverned_module.DECLARED_ANSWER_INSTRUCTION not in governed_prompt
    monkeypatch.setattr(
        ungoverned_module,
        "DECLARED_ANSWER_INSTRUCTION",
        ungoverned_module.DECLARED_ANSWER_INSTRUCTION + " Be brief.",
    )
    assert _sha256(_ungoverned_prompt(tmp_path / "pd")) != UNGOVERNED_PROMPT_SHA256
    assert (
        _sha256(_canonical_governed_prompt(world, tmp_path / "pdg"))
        == CANONICAL_GOVERNED_PROMPT_SHA256
    )


def _declared_lines_instruction_precedes_the_transcript(prompt: str) -> bool:
    """Format line, then the declared-lines instruction, tool call 1, the closing."""
    from meaninggate.harnesses import ungoverned as ungoverned_module
    from meaninggate.harnesses.question import ANSWER_FORMAT_INSTRUCTION

    instruction = ungoverned_module.DECLARED_ANSWER_INSTRUCTION
    closing = ungoverned_module._CLOSING
    if prompt.count(instruction) != 1 or not prompt.endswith("\n\n" + closing):
        return False
    return (
        prompt.index(ANSWER_FORMAT_INSTRUCTION)
        < prompt.index(instruction)
        < prompt.index("Tool call 1: ")
        < len(prompt) - len(closing)
    )


def test_the_declared_lines_instruction_precedes_the_transcript_and_the_closing(
    tmp_path,
) -> None:
    """Plan step 177 (c): the instruction sits where it did, ahead of the transcript.

    The pinned prompt is the second round trip's, so it carries one transcript entry,
    the `describe_schema` call. The instruction stays the section after the shared
    answer-format line, ahead of every tool call and of the closing line, however long
    the transcript grows. Asking for the lines FIRST is in the wording; this pins the
    placement the wording relies on. NEGATIVE CONTROL: the same prompt with the
    instruction moved behind the transcript, just before the closing, is refused by
    the same predicate.
    """
    from meaninggate.harnesses import ungoverned as ungoverned_module

    prompt = _ungoverned_prompt(tmp_path / "u")
    assert _declared_lines_instruction_precedes_the_transcript(prompt)
    instruction = ungoverned_module.DECLARED_ANSWER_INSTRUCTION
    closing = ungoverned_module._CLOSING
    moved = prompt.replace(instruction + "\n\n", "", 1).removesuffix(closing)
    moved += instruction + "\n\n" + closing
    assert moved != prompt and moved.count(instruction) == 1
    assert not _declared_lines_instruction_precedes_the_transcript(moved)


# --- E38 (refusal-evaluation, BR3.10(3)): the run failure carries its class ---------


def test_run_failed_carries_its_error_class(world, tmp_path) -> None:
    from meaninggate.foundations.model_client import (
        MAX_ATTEMPTS,
        ModelAccessDenied,
        ModelNotEnabled,
        ModelRequestRejected,
        ModelThrottled,
        ModelTimeout,
    )
    from meaninggate.foundations.run_record import ModelErrorClass, RunRecordStore
    from meaninggate.harnesses.governed import GovernedRunFailed

    # One scripted failure per U2 class. A retryable class is raised on every
    # attempt, so U2's real retry loop gives up and the class survives it.
    # Six, not five: loop-back 1 step 50 added `request_rejected`.
    failures: dict[ModelErrorClass, list] = {
        ModelErrorClass.ACCESS_DENIED: [ModelAccessDenied("denied")],
        ModelErrorClass.MODEL_NOT_ENABLED: [ModelNotEnabled("not enabled")],
        ModelErrorClass.REQUEST_REJECTED: [ModelRequestRejected("rejected")],
        ModelErrorClass.THROTTLED: [ModelThrottled("slow")] * MAX_ATTEMPTS,
        ModelErrorClass.TIMEOUT: [ModelTimeout("late")] * MAX_ATTEMPTS,
        ModelErrorClass.OTHER: [RuntimeError("unclassified")],
    }
    assert set(failures) == set(ModelErrorClass), "every class is exercised"
    for error_class, steps in failures.items():
        directory = tmp_path / error_class.value
        transport = ScriptedTransport(list(steps))
        with pytest.raises(GovernedRunFailed) as raised:
            _harness(world, transport, directory).answer("q")
        assert raised.value.error_class is error_class, error_class
        # The class on the exception is the class U2 recorded - one route, the
        # record, checked against the other, the exception.
        (iteration,) = RunRecordStore(directory / "run-record.jsonl").read().iterations
        assert iteration.error_class is error_class


# --- E35 (refusal-evaluation, BR3.10(1)): a refusal needs the explicit token --------


def test_token_less_prose_is_not_a_refusal(world, tmp_path) -> None:
    from meaninggate.harnesses.governed import is_refusal

    # Through the harness: token-less figure-free prose is rejected by V1 check 2.
    assert_token_less_prose_is_rejected(world, tmp_path / "harness")
    assert_token_less_prose_is_rejected(
        world, tmp_path / "causal", "Denials rose because providers submit late."
    )
    # And with the token, the same prose is a refusal (the control's other side).
    transport = ScriptedTransport([text_response("t-2", REFUSAL_PROSE)])
    refusal = _harness(world, transport, tmp_path / "token").answer("q")
    assert isinstance(refusal, GovernedRefusal)

    # The predicate itself: exact, case-sensitive, after leading whitespace only.
    assert is_refusal(REFUSAL_PROSE)
    assert is_refusal(f"  \n{REFUSAL_PROSE}")
    assert not is_refusal(TOKEN_LESS_PROSE)
    assert not is_refusal(f"cannot answer: {TOKEN_LESS_PROSE}")
    assert not is_refusal(f"**{REFUSAL_TOKEN}** {TOKEN_LESS_PROSE}")
    assert not is_refusal(f"{TOKEN_LESS_PROSE} {REFUSAL_TOKEN}")
    assert not is_refusal(f"{REFUSAL_TOKEN} across 12 claims it rose")  # a figure
    assert not is_refusal(f"{REFUSAL_TOKEN} see [1]")  # a marker
    assert not is_refusal("")


def test_evaluation_prompt_uses_the_conditioned_format_line(world, tmp_path) -> None:
    """E36, second half (BR3.10(5), human decision Q9)."""
    from meaninggate.harnesses.question import ANSWER_FORMAT_INSTRUCTION

    evaluation_line = getattr(governed_module, "EVALUATION_FORMAT_INSTRUCTION", None)
    assert isinstance(evaluation_line, str), "the conditioned line exists"
    assert REFUSAL_TOKEN in evaluation_line
    assert evaluation_line != ANSWER_FORMAT_INSTRUCTION
    assert evaluation_line not in GOVERNED_CONSTRAINT_CLAUSES
    assert len(GOVERNED_CONSTRAINT_CLAUSES) == 2, "not a third constraint clause"

    transport = ScriptedTransport([text_response("e-1", REFUSAL_PROSE)])
    _harness(world, transport, tmp_path / "evaluation").answer(
        "What is the clean-claim rate?"
    )
    (evaluation_prompt,) = transport.prompts
    assert evaluation_line in evaluation_prompt
    assert ANSWER_FORMAT_INSTRUCTION not in evaluation_prompt
    assert missing_constraint_clauses(evaluation_prompt) == []

    # Control: the canonical prompt keeps the shared line and never gets this one.
    canonical_prompt = _canonical_governed_prompt(world, tmp_path / "canonical")
    assert ANSWER_FORMAT_INSTRUCTION in canonical_prompt
    assert evaluation_line not in canonical_prompt


# --- R86 (unit runner SD1 step 5): the progress callback ----------------------------


def _rate_figure(world) -> str:
    from meaninggate.harnesses.presentation import figure_from_record, present
    from meaninggate.semantic_layer.terms import (
        GOVERNED_METRIC,
        GOVERNED_METRIC_VERSION,
    )

    figure = figure_from_record(
        world.executor.compute(GOVERNED_METRIC, GOVERNED_METRIC_VERSION)
    )
    assert figure is not None
    return present(figure)


def _progress_harness(world, transport, tmp_path: Path, events) -> GovernedToolHarness:
    return GovernedToolHarness(
        model_client=scripted_client(transport),
        store=open_store(tmp_path),
        header=header(),
        clock=FakeClock(),
        registry=world.registry,
        executor=world.executor,
        traversal=world.traversal,
        term_bindings=world.bindings,
        run_count=1,
        progress_callback=events.append,
    )


def test_governed_progress_events_precede_their_calls(world, tmp_path) -> None:
    """R86 (runner `SD1` step 5, `NFR15.3`, `BR16.2`): events precede their calls.

    A canonical run throttled once: its started event precedes the first `invoke`,
    and it finishes answered with `retry_attempts` 1, after its append. A `V1`
    rejection is reported, as an error, before `GovernedAnswerRejected` propagates.
    The control: with no callback no event is reported.
    """
    from meaninggate.foundations.model_client import ModelThrottled
    from meaninggate.foundations.run_record import HarnessKind, OutcomeKind
    from tests.harnesses._support import canonical_governed_steps

    events: list = []
    seen_at_first_call: list = []

    def first(prompt: str):
        seen_at_first_call.append(tuple(events))
        raise ModelThrottled("slow")

    steps = [first, *canonical_governed_steps(1, _rate_figure(world))]
    store_path = tmp_path / "answered"
    harness = _progress_harness(world, ScriptedTransport(steps), store_path, events)
    (answer,) = harness.run()
    assert isinstance(answer, GovernedAnswer)
    ((started,),) = seen_at_first_call
    assert (started.ordinal, started.boundary_kind) == (1, "started")
    assert started.outcome_kind is None and started.retry_attempts is None
    assert [(e.ordinal, e.boundary_kind) for e in events] == [
        (1, "started"),
        (1, "finished"),
    ]
    finished = events[-1]
    assert finished.outcome_kind is OutcomeKind.ANSWERED
    assert finished.retry_attempts == 1
    assert finished.harness_kind is HarnessKind.GOVERNED
    assert (finished.total, finished.presented_rate) == (1, None)

    rejected_events: list = []
    rejecting = ScriptedTransport([text_response("r-1", "The rate is 15%.")])
    with pytest.raises(GovernedAnswerRejected):
        _progress_harness(
            world, rejecting, tmp_path / "rejected", rejected_events
        ).run()
    assert [(e.boundary_kind, e.outcome_kind) for e in rejected_events] == [
        ("started", None),
        ("finished", OutcomeKind.ERROR),
    ]

    quiet = GovernedToolHarness(
        model_client=scripted_client(
            ScriptedTransport(canonical_governed_steps(1, _rate_figure(world)))
        ),
        store=open_store(tmp_path / "quiet"),
        header=header(),
        clock=FakeClock(),
        registry=world.registry,
        executor=world.executor,
        traversal=world.traversal,
        term_bindings=world.bindings,
        run_count=1,
    )
    quiet.run()
    assert events[-1] is finished, "a harness without a callback reports nothing"


# --- build-and-test loop-back 2 (`SD1`-style step 61): check 1's marker span ---------

#: The REAL prose from the live run of 2026-10-02, quoted in build-and-test's
#: `test-results.md` § Run 2. The governed agent cited both of its figures.
#:
#: CORRECTED: this sentence is NOT what refused that answer. It passes check 1 as
#: written, because the tokeniser absorbs the magnitude suffix when the currency sign is
#: adjacent. The live refusal came from a bare section number elsewhere in the answer
#: (`RECORDED_LIVE_SECTION_SENTENCE`, step 61b). This sentence stays here as the anchor
#: that must keep validating, and the suffix relaxation below closes a real latent gap
#: of its own: a figure whose sign is NOT adjacent, `2.1M [2]`, was refused though
#: the agent cited it.
RECORDED_LIVE_PROSE = (
    "I found a 12.6% [1] first-pass line denial rate and $2.1M [2] at risk"
)

#: The two strings the governed tools PRESENTED for those figures, built by the one
#: presentation site rather than typed, so check 5 is satisfied by the real format the
#: model was copying rather than by a fixture written to pass.
RATE_PRESENTED = present(RateFigure(numerator=126, denominator=1000))
MONEY_PRESENTED = present(MoneyFigure(amount_minor_units=210_000_000))

#: Every magnitude suffix a model may plausibly write, in both cases.
MAGNITUDE_SUFFIXES = ("K", "k", "M", "m", "B", "b")


def _planted_gate_input(prose: str) -> tuple[GovernedAnswer, dict[str, ToolEvidence]]:
    """One answer and its evidence ledger, planted so CHECK 1 is the subject.

    Two citable results, presented by `present`, and one claim per marker carrying
    all four `VC-6` parts, so checks 2, 3 and 5 are honestly met for the recorded
    prose instead of being relaxed. `require_root_cause=False` at every call site
    below relaxes the EXISTENCE of a root-cause claim only; the ledger carries no
    graph finding, so check 4 has nothing to refuse.
    """
    claims = tuple(
        GovernedClaim(
            governed_claim_identifier=f"planted:claim:{number:02d}",
            governed_answer_identifier="planted",
            claim_text=prose,
            reference_marker=marker,
            metric_version="1.0.0",
            graph_path_identifier="graph-path:planted",
            policy_citation_identifier="citation:planted:1.0",
            lineage_identifier="lineage:planted",
        )
        for number, marker in enumerate(("[1]", "[2]"), start=1)
    )
    answer = GovernedAnswer(
        governed_answer_identifier="planted",
        iteration_identifier="planted:iteration:01",
        prose=prose,
        claim_set=claims,
        reference_block_entries=(),
        prose_rendering_digest="sha256:planted",
    )
    evidence = {
        "[1]": ToolEvidence("[1]", "query_metric", RATE_PRESENTED),
        "[2]": ToolEvidence("[2]", "query_metric", MONEY_PRESENTED),
    }
    return answer, evidence


def _unmarked_figures(prose: str) -> tuple[str, ...]:
    """Exactly what check 1 refuses: every figure the answer never cites.

    Check 1's own rule, DELEGATED to the one site that implements it, so a figure whose
    text differs from the presented string - which check 5 then refuses, by design -
    can still be asserted at check 1's granularity.

    IT DELEGATES RATHER THAN RE-DERIVING (gate revision 9). Check 1 is no longer "has no
    marker" alone: a figure byte-identical to one cited EARLIER in the same answer is a
    back-reference and is excused. Roughly forty assertions in this module read this
    helper as a proxy for what check 1 refuses, so re-expressing the rule here would
    give it two implementations that could silently disagree and leave every one of
    those controls misleading. `test_check_1s_rule_has_exactly_one_implementation`
    asserts the delegation structurally.
    """
    return governed_module._uncited_figures(
        governed_module._figures_with_markers(prose)
    )


def _rejection(prose: str) -> GovernedAnswerRejected:
    answer, evidence = _planted_gate_input(prose)
    with pytest.raises(GovernedAnswerRejected) as raised:
        validate_governed_answer(answer, evidence, require_root_cause=False)
    return raised.value


def test_a_magnitude_suffix_or_trailing_punctuation_never_hides_a_marker() -> None:
    """Loop-back 2: a cited figure is read as cited, suffix or no suffix.

    CORRECTED: a magnitude suffix was NOT what stopped the live run of 2026-10-02 —
    that was a bare section number, which `test_a_document_section_reference_is_not_a_
    claim_quantity` covers. This test stands on its own merit: a cited figure whose
    currency sign is not adjacent, `2.1M [2]`, was refused at check 1 though the agent
    cited it, because the marker had to follow the figure IMMEDIATELY. Check 1 is the
    demonstration's provenance guarantee, so the relaxation is bounded by the three
    negative controls in the test below, not by its wording.
    """
    assert (RATE_PRESENTED, MONEY_PRESENTED) == ("12.6%", "$2.1M"), "the real format"

    # The anchor: the recorded prose passes the WHOLE gate, checks 1 to 5.
    answer, evidence = _planted_gate_input(RECORDED_LIVE_PROSE)
    validate_governed_answer(answer, evidence, require_root_cause=False)
    assert _unmarked_figures(RECORDED_LIVE_PROSE) == ()

    # The live run's message named the figure '2.1', which is the same figure written
    # WITHOUT its currency sign: with the sign glued to it the tokeniser already
    # absorbs the `M`. Before this change the gate stopped at check 1 and named it.
    # After it, check 1 reads the marker and check 5 - the exact-presentation rule -
    # refuses the figure, because '2.1' is not the string the tool presented. The
    # relaxation moves nothing past the gate that the gate was holding.
    without_the_sign = RECORDED_LIVE_PROSE.replace("$2.1M", "2.1M")
    rejected = _rejection(without_the_sign)
    assert (rejected.check, rejected.detail) == (
        5,
        f"the figure '2.1' marked [2] is not what that tool result presented "
        f"({MONEY_PRESENTED!r})",
    )

    # Every suffix a model may plausibly write, with and without the currency sign,
    # and with ordinary trailing punctuation before the marker.
    for suffix in MAGNITUDE_SUFFIXES:
        for figure in (f"$2.1{suffix}", f"2.1{suffix}"):
            for cited in (f"{figure} [2]", f"{figure}, [2]", f"{figure}. [2]"):
                prose = f"It is costing us {cited} this period"
                assert _unmarked_figures(prose) == (), prose

    # A percentage followed by punctuation before its marker.
    for cited in ("12.6% [1]", "12.6%, [1]", "12.6%. [1]", "12.6%) [1]"):
        prose = f"The rate is {cited} overall"
        assert _unmarked_figures(prose) == (), prose

    # Both punctuated forms the repair names, through the whole gate: here the figure
    # tokens are intact, so checks 2 to 5 pass as well.
    punctuated = (
        "I found a 12.6%, [1] first-pass line denial rate and $2.1M. [2] at risk"
    )
    answer, evidence = _planted_gate_input(punctuated)
    validate_governed_answer(answer, evidence, require_root_cause=False)


def test_the_relaxed_marker_span_still_refuses_an_uncited_figure() -> None:
    """Loop-back 2's THREE negative controls, each asserted on its own.

    Check 1's whole value lies in refusing, so loosening it is only safe if the
    property it exists to give - no number without provenance - is still proved. One
    combined fixture would pass even if two of the three shapes were missed.
    """
    # 1. A genuinely uncited figure: no marker anywhere in the prose.
    uncited = "the rate is 12.6% and the exposure is $2.1M"
    assert _unmarked_figures(uncited) == ("12.6%", "$2.1M")
    assert _rejection(uncited).detail == "the figure '12.6%' has no marker"

    # 2. A marker belonging to a DIFFERENT figure is never borrowed by an earlier one.
    borrowed = "12.6% and 9.4% [1] of the lines"
    assert _unmarked_figures(borrowed) == ("12.6%",)
    assert _rejection(borrowed).detail == "the figure '12.6%' has no marker"

    # 3. A spelled-out magnitude is not a suffix, so the span cannot widen into "any
    #    text may sit between a figure and its marker" - with no marker at all, and
    #    with one further along the sentence that it must not reach.
    spelled = "$2.1 million at risk"
    assert _unmarked_figures(spelled) == ("$2.1",)
    assert _rejection(spelled).detail == "the figure '$2.1' has no marker"
    assert _unmarked_figures("$2.1 million [2] at risk") == ("$2.1",)
    assert (
        _rejection("$2.1 million [2] at risk").detail
        == "the figure '$2.1' has no marker"
    )

    # Each control is refused at check 1 itself, not at a later check.
    for prose in (uncited, borrowed, spelled, "$2.1 million [2] at risk"):
        assert _rejection(prose).check == 1, prose


# --- build-and-test loop-back 2, step 61b: the ACTUAL cause of the live rejection ----

#: The sentence that actually stopped the live run of 2026-10-02, verbatim from the
#: recorded output at `/tmp/bt2/live-full.txt` (reflowed from the composer's display
#: wrap, which is presentation and not part of the model's prose). Measured against
#: the tokeniser's MATCHED positions rather than a re-search for the substring "2.1":
#: `citation:UMP0002:2.1` is already excluded, because the tokeniser excludes a number
#: joined to a word by ":", and the bare `2.1` in "section 2.1 of MPD0002" - a
#: document-section number in prose - is the figure check 1 refused. Step 61's
#: magnitude-suffix relaxation does not reach it.
RECORDED_LIVE_SECTION_SENTENCE = (
    "The utilization-management policy, citation:UMP0002:2.1, section 2.1 of "
    "MPD0002, says prior notification is required for advanced imaging."
)


def test_a_document_section_reference_is_not_a_claim_quantity() -> None:
    """Loop-back 2, step 61b: the live run's real stopping point.

    A document-section number is provenance - it points AT the policy the claim
    cites - rather than a quantity the claim asserts, so check 1 has nothing to hold
    it to. The rule is scoped to the words `section` and `sections` only, so it can
    never be read as "a word before a number excuses the number"; the four negative
    controls in the test below are what bound it.
    """
    # The anchor: the recorded prose, with the sentence that actually stopped the
    # live run, passes the WHOLE gate, checks 1 to 5.
    prose = f"{RECORDED_LIVE_PROSE}. {RECORDED_LIVE_SECTION_SENTENCE}"
    answer, evidence = _planted_gate_input(prose)
    validate_governed_answer(answer, evidence, require_root_cause=False)
    assert _unmarked_figures(prose) == ()

    # The sentence on its own carries NO figure at all: the citation identifier was
    # already excluded, and the section number is now excluded too.
    assert _unmarked_figures(RECORDED_LIVE_SECTION_SENTENCE) == ()
    assert governed_module._figure_tokens(RECORDED_LIVE_SECTION_SENTENCE) == ()

    # Every form of the reference the rule covers, and nothing wider.
    for reference in (
        "section 2.1",
        "Section 2.1",
        "SECTION 2.1",
        "sections 2.1",
        "Sections 2.1",
        "section §2.1",
        "Section § 2.1",
        "section\n2.1",
    ):
        sentence = f"the policy, {reference} of MPD0002, says so"
        assert _unmarked_figures(sentence) == (), sentence

    # A word that merely ENDS in "section" is not the word `section`.
    for glued in ("subsection 2.1", "cross-section 2.1"):
        assert _unmarked_figures(f"the {glued} of the cohort") == ("2.1",), glued


def test_the_section_exclusion_still_refuses_every_claim_quantity() -> None:
    """Step 61b's FOUR negative controls, each asserted on its own.

    Check 1 exists so that no claim quantity escapes provenance. Excusing one shape
    is only safe if that property is still proved, and one combined fixture would
    pass even if three of the four shapes were missed.
    """
    # 1. A bare claim figure with no marker is still refused.
    bare = "the first-pass rate is 2.1"
    assert _unmarked_figures(bare) == ("2.1",)
    assert _rejection(bare).detail == "the figure '2.1' has no marker"

    # 2. A real claim figure that FOLLOWS a section reference still needs its own
    #    marker: the exclusion covers the section number, not the sentence.
    following = "section 2.1 shows a 12.6 rate"
    assert _unmarked_figures(following) == ("12.6",)
    assert _rejection(following).detail == "the figure '12.6' has no marker"

    # 3. A non-section word before a number excuses nothing, so the rule cannot be
    #    read as a general "a word before a number" rule.
    other_word = "the cohort 2.1 of members"
    assert _unmarked_figures(other_word) == ("2.1",)
    assert _rejection(other_word).detail == "the figure '2.1' has no marker"

    # 4. A percentage is ALWAYS a figure whatever precedes it, as the tokeniser's own
    #    docstring states - and so is a currency amount.
    percentage = "section 12.6% of lines"
    assert _unmarked_figures(percentage) == ("12.6%",)
    assert _rejection(percentage).detail == "the figure '12.6%' has no marker"
    money = "section $2.1M of exposure"
    assert _unmarked_figures(money) == ("$2.1M",)
    assert _rejection(money).detail == "the figure '$2.1M' has no marker"

    # Each control is refused at check 1 itself, not at a later check.
    for prose in (bare, following, other_word, percentage, money):
        assert _rejection(prose).check == 1, prose


# --- build-and-test loop-back 3 (steps 67-70d): the five checks against the prompt ---
#
# THE DEFECT CLASS THIS SECTION ENDS. Three live runs failed at three different output
# checks, and every time the cause was the same: the check enforced something other
# than the English the prompt gives the model, and its fixture had been built to
# satisfy the check rather than to resemble real model output. `_planted_gate_input`
# above gives EVERY claim `claim_text=prose`, which is exactly the shape check 4 used
# to demand and a shape no model produces. So the fixtures below are built by calling
# the harness's OWN assembly function, and the prose is what a real model wrote.

#: The COMPLETE answer the governed agent wrote on the live run of 2026-10-05
#: (`global.anthropic.claude-opus-5-5`, `MEANINGGATE_MODEL_TEMPERATURE=unset`), quoted
#: verbatim from build-and-test's record, reflowed out of the composer's display wrap -
#: the indentation in that record is presentation and not part of the model's prose.
#: This is the only complete record of what a real model wrote for this question.
#:
#: Its markers: `[1]` the rate metric (presented `12.6%`), `[2]` the money metric
#: (presented `$2.1M`), `[3]` the ontology's absence finding, `[4]` the policy
#: citation. `[3]` and `[4]` are INTRODUCED in the two evidence bullets and cited again
#: in the root-cause sentence, which is why the old check 4 could never pass live:
#: `claim_text` is the sentence of a marker's FIRST occurrence, so the two claims carry
#: two different bullet sentences and the co-citation in the root-cause sentence was
#: invisible to a check that compared claim text.
RECORDED_RUN_3_PROSE = (
    "**Rate:** Our first-pass line denial rate is 12.6% [1]. This is the governed "
    "definition. It excludes reversals and duplicates, and it doesn't count patient "
    "responsibility as a denial.\n"
    "\n"
    "**Cost:** Denied first-pass lines account for $2.1M [2]. However, this is the "
    "**charged** amount on those lines, not the allowed-dollar exposure you asked "
    "for. None of the governed metrics measures allowed dollars, so the true allowed "
    "exposure is probably lower and I can't give it.\n"
    "\n"
    "**Scope:** The metric tool has no service-line filter. So I can't confirm that "
    "the rate and the dollar figure cover only outpatient imaging rather than all "
    "lines. Both trace to graph path path:line_to_policy:LN103802436264 and policy "
    "citation:UMP0000:2.1. The root-cause evidence below does point to advanced "
    "imaging specifically.\n"
    "\n"
    "**Supporting evidence:**\n"
    "- The ontology returned absence finding absence:NC0002. The health system's "
    "contract requires prior notice, but no authorization request was submitted for "
    "the advanced imaging notification cohort. The accountable party is HS0007 [3].\n"
    "- Policy citation:UMP0002:2.1 (document MPD0002) says prior notification is "
    "required for advanced imaging procedures. It also says a claim adjudicated "
    "under CARC-197 means the notification requirement was triggered [4]. The quoted "
    "text is cut off before the end of that sentence.\n"
    "\n"
    "Root cause: Health system HS0007 didn't submit the prior-notification requests "
    "its contract requires for the advanced imaging cohort, so those lines were "
    "denied under CARC-197 [3] [4]."
)

#: Run 2's answer, 2026-10-02. Only two FRAGMENTS of it survive: the host restart that
#: cleared `/tmp` took the complete text, and these two sentences are what
#: build-and-test's record quotes. They are a fragment and not a whole answer, so they
#: carry no graph finding and no policy-citation marker; they are replayed on the
#: evaluation path's terms, exactly as the two loop-back-2 tests above replay them.
RECORDED_RUN_2_PROSE = f"{RECORDED_LIVE_PROSE}. {RECORDED_LIVE_SECTION_SENTENCE}"


@pytest.fixture(scope="module")
def recorded_ledger(world) -> dict[str, ToolEvidence]:
    """The four markers of the recorded answers, from the REAL governed components.

    Built the way `GovernedToolHarness._run_tool` builds a `ToolEvidence`: the metric
    records come from the real executor, the absence finding and the policy citation
    from the real traversal, and each presented figure is DERIVED through the harness's
    own `_render_metric` rather than typed.

    The one substitution, and why it is not a fixture written to pass: the recorded
    prose came from the full generated world, and this suite's world is the small one,
    whose governed rate is 10.6%. The two metric records keep every provenance part the
    real components computed; only their COUNTS are set to the live run's, so the
    presented strings are the ones the model was copying (`12.6%`, `$2.1M`). Without
    that, check 5 would be measured against figures the model never saw.
    """
    from meaninggate.harnesses.governed_terms import GovernedCohort, GovernedPolicyTopic
    from meaninggate.ontology.terms import (
        CohortIdentifier,
        ExpectedRelation,
        PolicyIdentifier,
    )
    from meaninggate.ontology.traversal import AbsenceQuery, PolicySubject
    from meaninggate.semantic_layer.terms import (
        GOVERNED_METRIC,
        GOVERNED_METRIC_VERSION,
        MetricVersion,
        TimeAnchor,
    )
    from tests.harnesses._support import ABSENCE_CALL, POLICY_CALL

    rate = dataclasses.replace(
        world.executor.compute(
            GOVERNED_METRIC,
            GOVERNED_METRIC_VERSION,
            time_anchor=TimeAnchor.SERVICE_DATE,
        ),
        numerator=126,
        denominator=1000,
        unrounded_value=0.126,
    )
    money = dataclasses.replace(
        world.executor.compute(
            MetricName.DOLLARS_AT_RISK,
            MetricVersion("1.0"),
            time_anchor=TimeAnchor.SERVICE_DATE,
        ),
        amount_minor_units=210_000_000,
    )
    finding = world.traversal.conclude_from_absence(
        AbsenceQuery(
            ExpectedRelation.AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER,
            CohortIdentifier(
                world.bindings.cohort_identifier(GovernedCohort(ABSENCE_CALL["cohort"]))
            ),
        )
    )
    assert finding is not None
    citation = world.traversal.resolve_policy_citation(
        PolicySubject(
            PolicyIdentifier(
                world.bindings.policy_identifier(
                    GovernedPolicyTopic(POLICY_CALL["topic"])
                )
            ),
            None,
        )
    )

    def metric_evidence(marker: str, record) -> ToolEvidence:
        _, presented = governed_module._render_metric(marker, record)
        return ToolEvidence(marker, "query_metric", presented, metric_record=record)

    ledger = {
        "[1]": metric_evidence("[1]", rate),
        "[2]": metric_evidence("[2]", money),
        "[3]": ToolEvidence("[3]", "traverse_graph", None, absence_finding=finding),
        "[4]": ToolEvidence("[4]", "search_policy", None, policy_citation=citation),
    }
    assert (
        ledger["[1]"].presented_figure,
        ledger["[2]"].presented_figure,
    ) == (RATE_PRESENTED, MONEY_PRESENTED), "the strings the model was copying"
    return ledger


def _runtime_gate_input(
    prose: str, ledger: dict[str, ToolEvidence]
) -> tuple[GovernedAnswer, dict[str, ToolEvidence]]:
    """The gate's input assembled THE WAY THE HARNESS ASSEMBLES IT (step 67).

    `GovernedToolHarness._run_governed` renders the markers, calls
    `assemble_governed_answer` over the rendered prose, and validates against the
    rendered ledger. Calling the same two functions is what makes this fixture unable
    to drift from runtime - which is precisely what the hand-built
    `_planted_gate_input` above could not promise, and why three live runs failed.
    """
    rendered, cited = render_markers(prose, ledger)
    answer = assemble_governed_answer(
        answer_identifier="recorded:answer",
        iteration_identifier="recorded:iteration:01",
        prose=rendered,
        evidence=cited,
        retrieved=ledger,
    )
    return answer, cited


def _runtime_rejection(
    prose: str, ledger: dict[str, ToolEvidence], *, require_root_cause: bool = True
) -> GovernedAnswerRejected:
    answer, cited = _runtime_gate_input(prose, ledger)
    with pytest.raises(GovernedAnswerRejected) as raised:
        validate_governed_answer(answer, cited, require_root_cause=require_root_cause)
    return raised.value


def _runtime_pass(
    prose: str, ledger: dict[str, ToolEvidence], *, require_root_cause: bool = True
) -> GovernedAnswer:
    answer, cited = _runtime_gate_input(prose, ledger)
    validate_governed_answer(answer, cited, require_root_cause=require_root_cause)
    return answer


def test_a_runtime_shaped_ledger_gives_every_claim_its_own_sentence(
    recorded_ledger,
) -> None:
    """Step 67: the fixture's SHAPE is the finding, and it is asserted, not assumed.

    A real model registers one claim per marker, each carrying the sentence of that
    marker's first occurrence. This test proves the new fixture has that shape - four
    distinct claim texts, with the graph-finding claim carrying its evidence BULLET
    rather than the root-cause sentence - and that the old helper has the opposite
    shape. Everything else in this section rests on it.
    """
    answer, cited = _runtime_gate_input(RECORDED_RUN_3_PROSE, recorded_ledger)
    assert [claim.reference_marker for claim in answer.claim_set] == [
        "[1]",
        "[2]",
        "[3]",
        "[4]",
    ]
    texts = [claim.claim_text for claim in answer.claim_set]
    assert len(set(texts)) == 4, "one claim per marker, each with its own sentence"
    assert all(text != answer.prose for text in texts)
    by_marker = {claim.reference_marker: claim.claim_text for claim in answer.claim_set}
    assert by_marker["[3]"] == "The accountable party is HS0007 [3]."
    assert by_marker["[3]"].startswith("The accountable party")
    assert not by_marker["[3]"].startswith("Root cause:"), (
        "the graph-finding claim carries its evidence bullet, NOT the root-cause "
        "sentence: this is why a check comparing claim_text could never pass live"
    )
    assert by_marker["[4]"] != by_marker["[3]"]
    # The ledger is the one the gate sees: markers renumber to themselves here, and
    # every claim resolves to a ToolEvidence the real components produced.
    assert set(cited) == {"[1]", "[2]", "[3]", "[4]"}
    assert cited["[3]"].absence_finding is not None
    assert cited["[4]"].policy_citation is not None
    # The control, stated: the old helper gives every claim the WHOLE prose, which is
    # the shape check 4 used to demand and the reason no test caught the live failure.
    planted, _ = _planted_gate_input(RECORDED_RUN_3_PROSE)
    assert {claim.claim_text for claim in planted.claim_set} == {RECORDED_RUN_3_PROSE}


def test_the_recorded_live_answers_pass_the_whole_gate(recorded_ledger) -> None:
    """Steps 68 and 70: both recorded real answers, through all five checks.

    Run 3's answer obeys `CAUSAL_CLAIM_CITATION_CLAUSE` exactly - one sentence
    beginning `Root cause:`, followed by the marker of a graph finding and the marker
    of a policy citation - and the gate refused it. After step 68 it passes, and the
    other four checks pass on it unchanged.
    """
    answer = _runtime_pass(RECORDED_RUN_3_PROSE, recorded_ledger)
    assert answer.prose == RECORDED_RUN_3_PROSE, "no renumbering was needed"
    assert len(answer.reference_block_entries) == 4
    # Check 1 on the real answer: two figures, each cited.
    assert _unmarked_figures(RECORDED_RUN_3_PROSE) == ()
    assert governed_module._figures_with_markers(RECORDED_RUN_3_PROSE) == (
        ("12.6%", ("[1]",)),
        ("$2.1M", ("[2]",)),
    )
    # Run 2's surviving fragment, on the evaluation path's terms: it is a fragment, so
    # it carries no graph finding, and check 4's EXISTENCE branch still refuses it when
    # the root cause is required. That branch is control 1 of step 68.
    _runtime_pass(RECORDED_RUN_2_PROSE, recorded_ledger, require_root_cause=False)
    required = _runtime_rejection(RECORDED_RUN_2_PROSE, recorded_ledger)
    assert (required.check, required.detail) == (
        4,
        "there is no root-cause claim: the answer cites no graph finding",
    )


def test_check_4_still_refuses_every_uncoupled_root_cause(recorded_ledger) -> None:
    """Step 68's FOUR negative controls, each asserted on its own.

    Check 4 is the demonstration's causal-provenance guarantee: a root cause that does
    not rest on BOTH a graph finding and a policy citation must still be refused. One
    combined fixture would pass even if three of the four shapes were missed.
    """
    root_cause = "so those lines were denied under CARC-197 [3] [4]."  # the real ending
    whole_sentence = (
        "Root cause: Health system HS0007 didn't submit the prior-notification "
        "requests its contract requires for the advanced imaging cohort, " + root_cause
    )
    # 1. No root-cause sentence at all, with the root cause required.
    none_at_all = RECORDED_RUN_3_PROSE.replace(
        whole_sentence, "That is everything the governed tools hold."
    )
    assert "Root cause:" not in none_at_all and "[3]" in none_at_all
    first = _runtime_rejection(none_at_all, recorded_ledger)
    assert first.check == 4 and "policy citation" in first.detail, (
        "the graph finding is cited in its bullet alone, so it is not co-cited"
    )

    # 2. A root-cause sentence citing a graph finding but NO policy citation.
    no_citation = RECORDED_RUN_3_PROSE.replace(root_cause, "[3].").replace(
        "requirement was triggered [4].", "requirement was triggered."
    )
    assert "[4]" not in no_citation
    second = _runtime_rejection(no_citation, recorded_ledger)
    assert second.check == 4 and "policy citation" in second.detail

    # 3. A root-cause sentence citing a policy citation but NO graph finding.
    no_finding = RECORDED_RUN_3_PROSE.replace(root_cause, "[4].").replace(
        "The accountable party is HS0007 [3].", "The accountable party is HS0007."
    )
    assert "[3]" not in no_finding
    third = _runtime_rejection(no_finding, recorded_ledger)
    assert third.check == 4 and "graph finding" in third.detail
    # The same shape on the evaluation path, where the EXISTENCE of the root cause is
    # relaxed: a labelled root cause that is present is still held to its graph finding.
    relaxed = _runtime_rejection(no_finding, recorded_ledger, require_root_cause=False)
    assert relaxed.check == 4 and "graph finding" in relaxed.detail

    # 4. Both cited in the answer but NOT in the root-cause sentence: the prompt asks
    #    for them in THAT sentence, so the answer is still refused. Here the bullets
    #    co-cite them, which the structural rule alone would accept.
    elsewhere = RECORDED_RUN_3_PROSE.replace(
        "The accountable party is HS0007 [3].",
        "The accountable party is HS0007 [3] [4].",
    ).replace(root_cause, "so those lines were denied under CARC-197.")
    fourth = _runtime_rejection(elsewhere, recorded_ledger)
    assert fourth.check == 4 and "Root cause:" in fourth.detail


# --- step 69: check 5 against both recorded answers, measured before it is judged ----


def test_the_recorded_answers_quote_their_presented_figures_exactly(
    recorded_ledger,
) -> None:
    """Step 69: MEASURED first, then pinned - not relaxed and not assumed.

    Check 5 refuses a marked figure whose characters differ from the string its tool
    presented, so a model that REFORMATS a presented figure is refused. Whether that is
    too strict was decided by measurement rather than on a fourth live run: every
    marked figure in both recorded real answers is byte-identical to a string the one
    presentation site produces, so check 5 needed no relaxation for them, and they are
    pinned here instead. The next model that reformats a figure fails this test rather
    than a live run.
    """
    assert (RATE_PRESENTED, MONEY_PRESENTED) == ("12.6%", "$2.1M"), "the real format"
    for label, prose in (
        ("run 3", RECORDED_RUN_3_PROSE),
        ("run 2", RECORDED_RUN_2_PROSE),
    ):
        _, cited = _runtime_gate_input(prose, recorded_ledger)
        marked = governed_module._figures_with_markers(prose)
        assert marked, label
        for token, markers in marked:
            for marker in markers:
                assert cited[marker].presented_figure == token, (label, token, marker)
    # Non-vacuity: these are the four markers the recorded answers use, and the two
    # figure-bearing ones are the only ones that present anything at all.
    assert [m for m in recorded_ledger if recorded_ledger[m].presented_figure] == [
        "[1]",
        "[2]",
    ]


# --- step 70b: a bolded figure is still a cited figure -------------------------------


def test_markdown_emphasis_around_a_figure_never_hides_its_marker(
    recorded_ledger,
) -> None:
    """Step 70b: the five-check audit's highest-probability NEXT live failure.

    No run has hit it. Check 1's permitted run between a figure and its marker excluded
    `*`, so `**12.6%** [1]` read as an uncited figure. Run 3's model bolded five spans
    and never a figure, by luck alone; the same model bolds freely, so this was the
    likeliest way run 4 would fail. Found by audit on 2026-10-05 and fixed before run 4
    rather than after it.
    """
    # Failing-first: the recorded real answer with its two figures bolded, which is the
    # same model's own habit applied to the figures it happened not to bold.
    bolded = RECORDED_RUN_3_PROSE.replace("12.6% [1]", "**12.6%** [1]").replace(
        "$2.1M [2]", "**$2.1M** [2]"
    )
    assert bolded != RECORDED_RUN_3_PROSE
    assert _unmarked_figures(bolded) == ()
    _runtime_pass(bolded, recorded_ledger)
    # A code span is the other emphasis a model writes around a figure.
    spanned = RECORDED_RUN_3_PROSE.replace("12.6% [1]", "`12.6%` [1]")
    assert _unmarked_figures(spanned) == ()
    _runtime_pass(spanned, recorded_ledger)
    # Every emphasised form, with the punctuation the earlier relaxation allows both
    # inside and outside the emphasis, and with a magnitude suffix under it.
    for cited in (
        "**12.6%** [1]",
        "*12.6%* [1]",
        "`12.6%` [1]",
        "**12.6%**, [1]",
        "**12.6%,** [1]",
        "**12.6%**. [1]",
        "**$2.1M** [2]",
        "**2.1M** [2]",
    ):
        prose = f"The rate is {cited} overall"
        assert _unmarked_figures(prose) == (), prose


def test_the_emphasis_relaxation_still_refuses_an_uncited_figure(
    recorded_ledger,
) -> None:
    """Step 70b's THREE negative controls, each asserted on its own.

    Check 1 exists so that no figure appears without provenance. Allowing emphasis is
    only safe if that property still holds, and one combined fixture would pass even if
    two of the three shapes were missed.
    """
    # 1. An unmarked BOLDED figure is still refused: emphasis is not a marker.
    assert _unmarked_figures("**12.6%** of lines were denied") == ("12.6%",)
    # 2. An unmarked PLAIN figure is still refused.
    assert _unmarked_figures("12.6% of lines were denied") == ("12.6%",)
    # 3. Emphasis must not swallow arbitrary text: only the emphasis characters are
    #    permitted in the run, never prose, so a marker further along is not reached.
    assert _unmarked_figures("**12.6%** and more words [1]") == ("12.6%",)
    # Each of the three through the WHOLE gate, on the recorded answer, refused at
    # check 1 itself and naming the figure.
    for label, replacement in (
        ("unmarked bolded", "**12.6%** of lines"),
        ("unmarked plain", "12.6% of lines"),
        ("emphasis plus prose", "**12.6%** and more words [1]"),
    ):
        rejected = _runtime_rejection(
            RECORDED_RUN_3_PROSE.replace("12.6% [1]", replacement), recorded_ledger
        )
        assert (rejected.check, rejected.detail) == (
            1,
            "the figure '12.6%' has no marker",
        ), label

    # REPORTED, NOT CHANGED (step 70b, human decision 2026-10-06): exactly one
    # whitespace character may sit before a marker (`\s?`). MEASURED here, because the
    # audit's statement of this finding is wrong: a single newline IS one whitespace
    # character, so a marker wrapped onto the next line is read as cited. What a wrap
    # refuses is an INDENTED continuation - two or more whitespace characters. The
    # composer controls wrapping and the model does not, so the rule is left as it is
    # and recorded rather than widened unasked.
    assert _unmarked_figures("12.6%\n[1]") == ()
    assert _unmarked_figures("12.6%\n  [1]") == ("12.6%",)
    assert _unmarked_figures("12.6%  [1]") == ("12.6%",)


# --- step 70c: check 5 holds a figure to the markers that CLAIM it -------------------

#: The recorded answer with ONE change: its root-cause sentence ends in a figure rather
#: than in the identifier `CARC-197`. The prompt tells the model to follow that sentence
#: with a graph-finding marker and a policy-citation marker, and neither presents a
#: figure, so before step 70c obeying the prompt was itself the rejection. Run 3 escaped
#: by luck of how its last sentence happened to end.
ROOT_CAUSE_ENDING_IN_A_FIGURE = RECORDED_RUN_3_PROSE.replace(
    "so those lines were denied under CARC-197 [3] [4].",
    "so the first-pass line denial rate reached 12.6% [3] [4].",
)


def test_check_5_holds_a_figure_only_to_the_markers_that_claim_it(
    recorded_ledger,
) -> None:
    """Step 70c: audit finding 3, fixed before run 4 rather than after it.

    Check 5 required EVERY marker following a figure to present that figure. The
    prompt's own two-marker instruction attaches a graph finding and a policy citation
    to whatever the root-cause sentence ends in, and neither presents a figure. The
    property check 5 exists for is unchanged: a figure that cites a figure-bearing
    result must match that result's presented string exactly.
    """
    assert ROOT_CAUSE_ENDING_IN_A_FIGURE != RECORDED_RUN_3_PROSE
    # The figure really is claimed by the two non-figure markers, which is the shape
    # the old rule refused.
    assert governed_module._figures_with_markers(ROOT_CAUSE_ENDING_IN_A_FIGURE) == (
        ("12.6%", ("[1]",)),
        ("$2.1M", ("[2]",)),
        ("12.6%", ("[3]", "[4]")),
    )
    assert recorded_ledger["[3]"].presented_figure is None
    assert recorded_ledger["[4]"].presented_figure is None
    _runtime_pass(ROOT_CAUSE_ENDING_IN_A_FIGURE, recorded_ledger)


def test_the_claiming_marker_rule_still_refuses_every_misquoted_figure(
    recorded_ledger,
) -> None:
    """Step 70c's THREE negative controls, each asserted on its own.

    Check 5 is what stops a model inventing a figure and marking it as if a tool had
    presented it. Narrowing it to the markers that CLAIM a figure is only safe if that
    property still holds in all three shapes.
    """
    # 1. A figure that misquotes its own metric's presented string is still refused.
    misquoted = RECORDED_RUN_3_PROSE.replace("12.6% [1]", "13% [1]")
    first = _runtime_rejection(misquoted, recorded_ledger)
    assert (first.check, first.detail) == (
        5,
        "the figure '13%' marked [1] is not what that tool result presented ('12.6%')",
    )

    # 2. A figure whose only markers are a graph finding and a policy citation, and
    #    which matches no presented figure ANYWHERE, is still refused. Without this the
    #    relaxation would let an invented number ride on two non-figure markers.
    invented = ROOT_CAUSE_ENDING_IN_A_FIGURE.replace(
        "rate reached 12.6% [3] [4].", "rate reached 13.4% [3] [4]."
    )
    second = _runtime_rejection(invented, recorded_ledger)
    assert (second.check, second.detail) == (
        5,
        "the figure '13.4%' cites no figure-bearing result and is not a figure any "
        "governed tool presented",
    )

    # 3. A figure followed by TWO figure-bearing markers must match both, so it cannot
    #    borrow one correct marker to launder a wrong one.
    borrowed = RECORDED_RUN_3_PROSE.replace("12.6% [1]", "12.6% [1] [2]")
    third = _runtime_rejection(borrowed, recorded_ledger)
    assert (third.check, third.detail) == (
        5,
        "the figure '12.6%' marked [2] is not what that tool result presented "
        "('$2.1M')",
    )


# --- gate revision, Request Changes 2026-10-06 (steps 74-77): the sentence boundary ---
#
# THE SAME DEFECT CLASS AS THE THREE LIVE FAILURES ABOVE: the check enforced something
# the prompt never asks for. `CAUSAL_CLAIM_CITATION_CLAUSE` asks for the cause "in one
# sentence beginning 'Root cause:'" followed by a graph-finding marker and a
# policy-citation marker, and says nothing about abbreviations. A period inside an
# abbreviation is not a sentence boundary, so an abbreviation used to truncate the
# root-cause sentence and leave both required markers in the following fragment.

#: Run 3's real root-cause sentence, as one string, so each case below rewrites exactly
#: that sentence and leaves the rest of the recorded answer alone.
RECORDED_ROOT_CAUSE_SENTENCE = (
    "Root cause: Health system HS0007 didn't submit the prior-notification "
    "requests its contract requires for the advanced imaging cohort, so those "
    "lines were denied under CARC-197 [3] [4]."
)


def _with_root_cause_sentence(sentence: str) -> str:
    """Run 3's answer with its root-cause sentence replaced by `sentence`."""
    assert RECORDED_ROOT_CAUSE_SENTENCE in RECORDED_RUN_3_PROSE
    return RECORDED_RUN_3_PROSE.replace(RECORDED_ROOT_CAUSE_SENTENCE, sentence)


#: The three abbreviation shapes, quoted from the gate-revision finding. Each is a
#: prompt-compliant answer: one sentence beginning `Root cause:`, carrying the
#: graph-finding marker `[3]` and the policy-citation marker `[4]`.
ROOT_CAUSE_WITH_FOR_EXAMPLE = _with_root_cause_sentence(
    "Root cause: HS0007, e.g. the advanced imaging notification cohort, failed to "
    "notify [3] [4]."
)
ROOT_CAUSE_WITH_THAT_IS = _with_root_cause_sentence(
    "Root cause: the notification cohort, i.e. advanced imaging, was denied [3] [4]."
)
ROOT_CAUSE_WITH_VERSUS = _with_root_cause_sentence(
    "Root cause: HS0007 vs. the payor contract's prior-notification duty [3] [4]."
)
#: The fourth shape of the same class, restored by gate revision 3 (step 89). It was
#: ACCEPTED at de95f0d and REFUSED at 4ebf68e, where step 83's removal of `approx.` from
#: the permitted set truncated the labelled sentence to `Root cause: HS0007
#: under-notified, approx.` and left both required markers in the fragment after it.
ROOT_CAUSE_WITH_APPROXIMATELY = _with_root_cause_sentence(
    "Root cause: HS0007 under-notified, approx. Advanced imaging lines were denied "
    "[3] [4]."
)


def test_check_4_reads_a_root_cause_sentence_containing_for_example(
    recorded_ledger,
) -> None:
    """`e.g.` inside the root-cause sentence: prompt-compliant, so accepted."""
    assert "e.g." in ROOT_CAUSE_WITH_FOR_EXAMPLE
    _runtime_pass(ROOT_CAUSE_WITH_FOR_EXAMPLE, recorded_ledger)


def test_check_4_reads_a_root_cause_sentence_containing_that_is(
    recorded_ledger,
) -> None:
    """`i.e.` inside the root-cause sentence: prompt-compliant, so accepted."""
    assert "i.e." in ROOT_CAUSE_WITH_THAT_IS
    _runtime_pass(ROOT_CAUSE_WITH_THAT_IS, recorded_ledger)


def test_check_4_reads_a_root_cause_sentence_containing_versus(
    recorded_ledger,
) -> None:
    """`vs.` inside the root-cause sentence: prompt-compliant, so accepted."""
    assert "vs." in ROOT_CAUSE_WITH_VERSUS
    _runtime_pass(ROOT_CAUSE_WITH_VERSUS, recorded_ledger)


def test_check_4_reads_a_root_cause_sentence_containing_approximately(
    recorded_ledger,
) -> None:
    """Step 89: `approx.` is back, and the truncation it caused is gone.

    THE FAILING-FIRST SHAPE OF GATE REVISION 3, and the only one of its three findings
    that could refuse a live run. Measured on the runtime fixture before the entry was
    restored: ACCEPTED at de95f0d, REFUSED at 4ebf68e with "the sentence beginning
    'Root cause:' cites no graph finding", on both branches of check 4.

    The entry is SAFE because `_begins_with_root_cause_label`'s override closes the
    borrowing-from-before hole for EVERY member of the set, `approx.` included - which
    `test_no_permitted_abbreviation_can_hide_the_label` asserts member by member. Gate
    revision 2 removed it to close that hole and the hole was already closed, so the
    removal bought nothing and cost this acceptance. What membership DOES cost is
    borrowing from the sentence AFTER, which every permitted member already allowed:
    `test_the_labelled_sentence_can_still_borrow_the_sentence_after_it` records it.
    """
    assert "approx." in governed_module._NON_TERMINAL_ABBREVIATIONS
    assert "approx." in ROOT_CAUSE_WITH_APPROXIMATELY
    # THE CONTROL: the labelled sentence is read WHOLE, markers and all. Without this
    # the acceptance above could come from the labelled rule never firing at all, which
    # is how R-10 and R-11 pass.
    assert governed_module._root_cause_sentence(ROOT_CAUSE_WITH_APPROXIMATELY) == (
        "Root cause: HS0007 under-notified, approx. Advanced imaging lines were "
        "denied [3] [4]."
    )
    _runtime_pass(ROOT_CAUSE_WITH_APPROXIMATELY, recorded_ledger)


def test_both_sentence_readers_share_one_boundary_set() -> None:
    """Step 75: `_sentences` and `_sentence_at` read the SAME boundary routine.

    Asserted structurally rather than trusted: `_sentence_at` returns the sentence a
    position falls in, so for every sentence in `_sentences` and every offset inside
    it, the two readings must agree. A drift between them is what the comment above
    `_EMPHASIS_CHARACTERS` warns against, and it would reopen this defect on one side.
    """
    for prose in (
        RECORDED_RUN_3_PROSE,
        ROOT_CAUSE_WITH_FOR_EXAMPLE,
        ROOT_CAUSE_WITH_THAT_IS,
        ROOT_CAUSE_WITH_VERSUS,
        ROOT_CAUSE_WITH_APPROXIMATELY,
    ):
        for sentence in governed_module._sentences(prose):
            position = prose.index(sentence)
            assert governed_module._sentence_at(prose, position) == sentence
            assert (
                governed_module._sentence_at(prose, position + len(sentence) - 1)
                == sentence
            )
    # The whole-token guard: a word merely ENDING in an abbreviation's letters is
    # untouched, so `revs.` still ends a sentence even though it ends in `vs.`.
    assert governed_module._sentences("We counted revs. Root cause: none.") == (
        "We counted revs.",
        "Root cause: none.",
    )


# --- step 77: FOUR negative controls for the new boundary set, each on its own -------

#: Control 1: a genuine boundary ahead of the labelled sentence.
ROOT_CAUSE_AFTER_A_GENUINE_BOUNDARY = _with_root_cause_sentence(
    "First sentence. Root cause: HS0007 failed to notify [3] [4]."
)
#: Control 3: a permitted abbreviation in the labelled sentence, with both markers in a
#: LATER sentence. The abbreviation must not become a way to borrow a neighbour's
#: citations.
ROOT_CAUSE_BORROWING_A_LATER_SENTENCE = _with_root_cause_sentence(
    "Root cause: HS0007, e.g. the advanced imaging notification cohort, failed to "
    "notify. The evidence is absence finding [3] with policy citation [4]."
)
#: Control 4's SUBJECT, REPLACED at gate revision 3 (step 93). The labelled sentence
#: ENDS in the excluded `etc.`, and the sentence AFTER it carries both required markers.
#: Were `etc.` suppressed the two would merge, the labelled sentence would absorb those
#: markers, and the answer would pass on citations that are not its own - the weakening
#: step 76 excludes `etc.` to prevent. Nothing else in the gate rescues this boundary,
#: which is what makes it a control rather than a coincidence.
ROOT_CAUSE_BEFORE_AN_EXCLUDED_ABBREVIATION = _with_root_cause_sentence(
    "Root cause: HS0007 failed to notify, excluding reversals, duplicates, etc. The "
    "lines rest on absence finding [3] and policy citation [4]."
)
#: Control 4's FORMER subject, kept and demoted. The excluded form sits ahead of the
#: labelled sentence, so step 82's label override forces that boundary whatever the
#: permitted set holds: at 4ebf68e this prose is refused even with `etc.` monkeypatched
#: IN, where the same experiment at de95f0d accepted it. It still asserts a true thing;
#: it no longer proves the exclusion, and it is labelled that way.
ROOT_CAUSE_AFTER_AN_EXCLUDED_ABBREVIATION = _with_root_cause_sentence(
    "The denied advanced imaging lines rest on absence finding [3] and policy "
    "citation [4], excluding reversals, duplicates, etc. Root cause: HS0007 failed "
    "to notify."
)


def test_a_genuine_sentence_boundary_still_splits(recorded_ledger) -> None:
    """Control 1: the fix suppresses abbreviations only, never a real boundary."""
    sentences = governed_module._sentences(ROOT_CAUSE_AFTER_A_GENUINE_BOUNDARY)
    assert "First sentence." in sentences
    labelled = "Root cause: HS0007 failed to notify [3] [4]."
    assert labelled in sentences
    # Check 4 reads ONLY the labelled sentence, not the pair joined together.
    assert (
        governed_module._root_cause_sentence(ROOT_CAUSE_AFTER_A_GENUINE_BOUNDARY)
        == labelled
    )
    _runtime_pass(ROOT_CAUSE_AFTER_A_GENUINE_BOUNDARY, recorded_ledger)


def test_the_abbreviation_rule_leaves_every_step_68_control_refusing(
    recorded_ledger,
) -> None:
    """Control 2: the four existing check 4 controls still refuse.

    Asserted rather than assumed: the boundary set changed underneath them. None of
    the four shapes contains a permitted abbreviation, so each control's subject is
    unchanged by this step and each must still be refused for its own reason.
    """
    for abbreviation in governed_module._NON_TERMINAL_ABBREVIATIONS:
        assert abbreviation not in RECORDED_RUN_3_PROSE.lower(), abbreviation
    test_check_4_still_refuses_every_uncoupled_root_cause(recorded_ledger)


def test_an_abbreviation_cannot_borrow_a_later_sentences_citations(
    recorded_ledger,
) -> None:
    """Control 3: the suppression joins an abbreviation only, not two sentences."""
    labelled = governed_module._root_cause_sentence(
        ROOT_CAUSE_BORROWING_A_LATER_SENTENCE
    )
    assert labelled == (
        "Root cause: HS0007, e.g. the advanced imaging notification cohort, failed "
        "to notify."
    ), "the abbreviation is absorbed; the genuine boundary after it is not"
    rejected = _runtime_rejection(
        ROOT_CAUSE_BORROWING_A_LATER_SENTENCE, recorded_ledger
    )
    assert (rejected.check, rejected.detail) == labelled_sentence_cites_no_finding(
        "Root cause: HS0007, e.g. the advanced imaging notification cohort, failed "
        "to notify."
    )


def test_a_sentence_ending_in_an_excluded_abbreviation_still_splits(
    recorded_ledger, monkeypatch
) -> None:
    """Control 4, with its PROPERTY RESTORED (gate revision 3, step 93).

    It used to put `etc.` ahead of the labelled sentence, and gate revision 2's label
    override forces that boundary whatever the permitted set holds - so at 4ebf68e the
    control passed with `etc.` monkeypatched IN, where the same experiment at de95f0d
    accepted the prose. It read as coverage of the exclusion while testing nothing about
    it, which is worse than no control.

    The subject is now a shape the override does NOT rescue: the EXCLUDED form ends the
    LABELLED sentence, and the markers sit in the sentence after it. The exclusion is
    the only thing keeping them apart, so the control is proved by flipping it - with
    `etc.` in the permitted set the very same prose is ACCEPTED.
    """
    assert "etc." not in governed_module._NON_TERMINAL_ABBREVIATIONS
    labelled = "Root cause: HS0007 failed to notify, excluding reversals, duplicates, "
    sentences = governed_module._sentences(ROOT_CAUSE_BEFORE_AN_EXCLUDED_ABBREVIATION)
    assert f"{labelled}etc." in sentences
    assert any(sentence.startswith("The lines rest on") for sentence in sentences)
    rejected = _runtime_rejection(
        ROOT_CAUSE_BEFORE_AN_EXCLUDED_ABBREVIATION, recorded_ledger
    )
    assert (rejected.check, rejected.detail) == labelled_sentence_cites_no_finding(
        f"{labelled}etc."
    )

    # THE NEGATIVE CONTROL OF THE CONTROL: remove the exclusion and the refusal goes
    # away. `_closes_a_non_terminal_abbreviation` reads the tuple at call time, so one
    # narrow patch is enough; nothing else in this module's state is touched.
    monkeypatch.setattr(
        governed_module,
        "_NON_TERMINAL_ABBREVIATIONS",
        governed_module._NON_TERMINAL_ABBREVIATIONS + ("etc.",),
    )
    assert governed_module._sentences(ROOT_CAUSE_BEFORE_AN_EXCLUDED_ABBREVIATION)
    _runtime_pass(ROOT_CAUSE_BEFORE_AN_EXCLUDED_ABBREVIATION, recorded_ledger)


def test_the_former_control_4_subject_is_rescued_by_the_label_override(
    recorded_ledger, monkeypatch
) -> None:
    """Why control 4's subject changed, asserted rather than asserted-about.

    The former subject is still refused, and it is refused with `etc.` suppressed too -
    the label override forces the boundary ahead of the label on its own. Pinning that
    here is what stops the two controls being confused again.
    """
    monkeypatch.setattr(
        governed_module,
        "_NON_TERMINAL_ABBREVIATIONS",
        governed_module._NON_TERMINAL_ABBREVIATIONS + ("etc.",),
    )
    sentences = governed_module._sentences(ROOT_CAUSE_AFTER_AN_EXCLUDED_ABBREVIATION)
    assert "Root cause: HS0007 failed to notify." in sentences
    rejected = _runtime_rejection(
        ROOT_CAUSE_AFTER_AN_EXCLUDED_ABBREVIATION, recorded_ledger
    )
    assert (rejected.check, rejected.detail) == labelled_sentence_cites_no_finding(
        "Root cause: HS0007 failed to notify."
    )


# --- gate revision 2, Request Changes 2026-10-06 (steps 81-85): the mirror direction --
#
# THE MIRROR OF THE CASE ABOVE, AND THE ONE STEP 76 MISSED. Step 76 reasoned about an
# abbreviation sitting INSIDE the labelled sentence, and excluded `etc.` so that a
# sentence ENDING in it could not merge with the labelled sentence that follows. The
# mirror case is a PERMITTED abbreviation in exactly that position: `…excluding
# reversals, e.g. Root cause: HS0007 failed to notify.` is ONE sentence under the
# step-75 boundary set, so it does not BEGIN with the label, `_root_cause_sentence`
# returns None, check 4's labelled rule never fires, and the PRECEDING sentence's own
# markers carry the answer. An answer whose root-cause claim cites nothing of its own
# passed by borrowing its neighbour's citations - the weakening step 76 excluded `etc.`
# to prevent,
# reintroduced through the permitted forms. Measured, not inferred: `e.g.`, `vs.` and
# `approx.` each yielded one sentence and `_root_cause_sentence() is None` before the
# fix, where the excluded `etc.` yielded two and was found correctly.
#
# The fix is two independent moves, both of which close each shape on their own:
# step 82 never suppresses a boundary the LABEL follows, and step 83 drops `approx.`
# from the permitted set because it violates that set's own inclusion criterion.


def _labelled_sentence_after(
    preceding_tail: str, *, label: str = ROOT_CAUSE_LABEL, closing: str = ""
) -> str:
    """Run 3's answer with a cite-nothing labelled sentence after `preceding_tail`.

    The sentence AHEAD of the label carries both required markers; the labelled
    sentence carries neither. The answer is therefore honest only if the two stay
    apart: merged, check 4 reads a sentence that does not begin with the label at all.

    `label` and `closing` carry the gate-revision-3 shapes (step 90): the model may
    write the label behind an opening delimiter it closes afterwards, and the gate must
    read it through that delimiter exactly as the suppression reads one.
    """
    return _with_root_cause_sentence(
        "The denied advanced imaging lines rest on absence finding [3] and policy "
        f"citation [4], excluding reversals, {preceding_tail} {label} HS0007 "
        f"failed to notify.{closing}"
    )


#: The three shapes of the gate-revision-2 finding, quoted from it.
LABEL_AFTER_FOR_EXAMPLE = _labelled_sentence_after("e.g.")
LABEL_AFTER_VERSUS = _labelled_sentence_after("vs.")
LABEL_AFTER_APPROXIMATELY = _labelled_sentence_after("approx.")


def labelled_sentence_cites_no_finding(sentence: str) -> tuple[int, str]:
    """The refusal a labelled sentence citing nothing of its own must produce.

    A FUNCTION of the offending sentence since gate revision 4 (step 100): the labelled
    rule now reads EVERY labelled sentence, so the message has to say which one failed
    or a multi-claim answer gets a message that fits neither. The prefix is unchanged,
    which is what keeps step 68's control 4 (`"Root cause:" in detail`) exercising its
    property.
    """
    return (
        4,
        f"the sentence beginning 'Root cause:' cites no graph finding: {sentence!r}",
    )


def _assert_the_label_was_not_swallowed(prose: str, recorded_ledger) -> None:
    """The structural half and the behavioural half of one shape, together.

    The structural assertion is what failed before the fix (one sentence, no labelled
    sentence found); the refusal is the consequence that matters.
    """
    sentences = governed_module._sentences(prose)
    labelled = "Root cause: HS0007 failed to notify."
    assert labelled in sentences, (
        f"the label was swallowed by the sentence before it: {sentences!r}"
    )
    assert governed_module._root_cause_sentence(prose) == labelled
    rejected = _runtime_rejection(prose, recorded_ledger)
    assert (rejected.check, rejected.detail) == labelled_sentence_cites_no_finding(
        labelled
    )


def test_a_permitted_abbreviation_before_the_label_cannot_borrow_for_example(
    recorded_ledger,
) -> None:
    """Step 81: `e.g.` immediately before the label. Pre-fix: ONE sentence, accepted."""
    assert ", e.g. Root cause:" in LABEL_AFTER_FOR_EXAMPLE
    _assert_the_label_was_not_swallowed(LABEL_AFTER_FOR_EXAMPLE, recorded_ledger)


def test_a_permitted_abbreviation_before_the_label_cannot_borrow_versus(
    recorded_ledger,
) -> None:
    """Step 81: `vs.` immediately before the label. Pre-fix: ONE sentence, accepted."""
    assert ", vs. Root cause:" in LABEL_AFTER_VERSUS
    _assert_the_label_was_not_swallowed(LABEL_AFTER_VERSUS, recorded_ledger)


def test_a_permitted_abbreviation_before_the_label_cannot_borrow_approximately(
    recorded_ledger,
) -> None:
    """Step 81: `approx.` immediately before the label. Pre-fix: ONE, accepted.

    Closed by step 82's override alone, which is the whole point of restoring the entry
    at step 89: this shape was refused at 4ebf68e with `approx.` OUT of the set and is
    refused here with it back IN, so the removal was never what closed it.
    """
    assert "approx." in governed_module._NON_TERMINAL_ABBREVIATIONS
    assert ", approx. Root cause:" in LABEL_AFTER_APPROXIMATELY
    _assert_the_label_was_not_swallowed(LABEL_AFTER_APPROXIMATELY, recorded_ledger)


def test_the_permitted_set_states_the_criterion_its_members_satisfy() -> None:
    """Step 89: the set is FIVE again, and the criterion it enforces is stated honestly.

    Step 83 removed `approx.` on the ground that it can end a sentence, and the hole
    that reasoning cited - a permitted form immediately BEFORE the label - is closed for
    every member by step 82's override, which
    `test_no_permitted_abbreviation_can_hide_the_label` asserts member by member. So the
    removal protected nothing and refused a prompt-compliant answer
    (`test_check_4_reads_a_root_cause_sentence_containing_approximately`).

    Asserted as an EXACT set, because the set invites completion in both directions: a
    reader who ADDS a terminal form opens borrowing from the sentence after for one more
    shape, and a reader who REMOVES a mid-sentence form refuses a live answer. Both
    costs are stated above `_NON_TERMINAL_ABBREVIATIONS`.
    """
    assert governed_module._NON_TERMINAL_ABBREVIATIONS == (
        "e.g.",
        "i.e.",
        "vs.",
        "cf.",
        "approx.",
    )
    assert "etc." not in governed_module._NON_TERMINAL_ABBREVIATIONS
    assert "no." not in governed_module._NON_TERMINAL_ABBREVIATIONS


def test_an_abbreviation_is_suppressed_only_as_a_whole_token() -> None:
    """Step 84: the whole-token guard admits no hyphen-joined token.

    The guard rejected only a preceding alphanumeric or period, so `foo-vs.` ended in
    the letters of a permitted abbreviation with a hyphen in front and was suppressed:
    a token nobody declared became a way to join two sentences. What may precede an
    abbreviation is now declared positively - whitespace, the start of the prose, or an
    opening delimiter - and a hyphen is in neither list.
    """
    assert governed_module._sentences("We counted foo-vs. Root cause: none.") == (
        "We counted foo-vs.",
        "Root cause: none.",
    )
    # The leak is about the TOKEN, not about the label, so it is asserted where the
    # label override cannot mask it.
    assert governed_module._sentences("We counted foo-vs. The cohort is large.") == (
        "We counted foo-vs.",
        "The cohort is large.",
    )
    # Unchanged by the repair: the genuine forms are still suppressed where they are
    # genuinely whole tokens, including after an opening delimiter.
    assert governed_module._sentences("A cohort (e.g. imaging) was denied.") == (
        "A cohort (e.g. imaging) was denied.",
    )
    assert governed_module._sentences("e.g. the imaging cohort was denied.") == (
        "e.g. the imaging cohort was denied.",
    )
    # And the pre-existing alphanumeric guard still holds.
    assert governed_module._sentences("We counted revs. Root cause: none.") == (
        "We counted revs.",
        "Root cause: none.",
    )


def test_no_permitted_abbreviation_can_hide_the_label(recorded_ledger) -> None:
    """Control 5: the whole permitted set, each member asserted on its own.

    Parameterised over `_NON_TERMINAL_ABBREVIATIONS` itself rather than over the three
    measured shapes, so an entry added later is covered by this control on the day it
    is added - which is the only way a set that invites completion stays safe.
    """
    assert governed_module._NON_TERMINAL_ABBREVIATIONS, "an empty set proves nothing"
    for abbreviation in governed_module._NON_TERMINAL_ABBREVIATIONS:
        prose = _labelled_sentence_after(abbreviation)
        _assert_the_label_was_not_swallowed(prose, recorded_ledger)


def test_the_label_override_reads_the_label_through_one_routine() -> None:
    """Step 82: ONE reading of the label, shared by both of its readers.

    `_root_cause_sentence` and the boundary override must agree on what begins the
    labelled sentence, or emphasis would hide the label from one and not the other.
    The agreement is asserted on the emphasised form the model actually writes.
    """
    labelled = f"**{ROOT_CAUSE_LABEL}** none."
    emphasised = f"We excluded reversals, e.g. {labelled}"
    assert governed_module._begins_with_root_cause_label(labelled)
    assert governed_module._sentences(emphasised) == (
        "We excluded reversals, e.g.",
        f"**{ROOT_CAUSE_LABEL}** none.",
    )
    assert (
        governed_module._root_cause_sentence(emphasised)
        == f"**{ROOT_CAUSE_LABEL}** none."
    )
    # The override is scoped to the LABEL: an abbreviation followed by ordinary prose is
    # still suppressed, so step 75's fix is untouched.
    assert not governed_module._begins_with_root_cause_label("the imaging cohort.")
    assert governed_module._sentences("We excluded reversals, e.g. the cohort.") == (
        "We excluded reversals, e.g. the cohort.",
    )


# --- gate revision 3, Request Changes 2026-10-07 (steps 89-94): one reading each ------
#
# TWO MORE WAYS THE LABEL WAS INVISIBLE, both of which let the labelled rule fail to
# fire and the preceding sentence's markers carry the answer. The suppression accepts an
# OPENING DELIMITER in front of an abbreviation (`_ABBREVIATION_OPENERS`), while the
# label reader stripped only the emphasis characters - so a quoted or bracketed label
# merged
# into the sentence before it. And the label was matched case-sensitively here while
# `ungoverned._root_cause_statement` has always matched it case-insensitively, so a
# lowercase `root cause:` was read by one harness and not the other.


def test_an_opening_delimiter_cannot_hide_the_label(recorded_ledger) -> None:
    """Step 90: the label reader strips the set the SUPPRESSION recognises.

    Measured on the runtime fixture: both shapes below merged to ONE sentence at
    4ebf68e, `_root_cause_sentence` returned None, and the gate ACCEPTED an answer whose
    labelled
    sentence cites nothing. The delimiter was the whole difference - the same prose
    without it was already refused (step 81).
    """
    for name, label, closing in (
        ("quoted", f'"{ROOT_CAUSE_LABEL}', '"'),
        ("bracketed", f"({ROOT_CAUSE_LABEL}", ")"),
    ):
        prose = _labelled_sentence_after("e.g.", label=label, closing=closing)
        assert f"e.g. {label}" in prose, name
        labelled = f"{label} HS0007 failed to notify.{closing}"
        assert labelled in governed_module._sentences(prose), (name, prose)
        assert governed_module._root_cause_sentence(prose) == labelled, name
        rejected = _runtime_rejection(prose, recorded_ledger)
        assert (
            rejected.check,
            rejected.detail,
        ) == labelled_sentence_cites_no_finding(labelled), name

    # THE NO-DRIFT ASSERTION, over the set itself rather than over the two shapes above:
    # every character the suppression accepts in front of an abbreviation is one the
    # label reader sees through. An opener added to one reading is covered by the other
    # on the day it is added, which is the only way the two stay in step.
    assert governed_module._ABBREVIATION_OPENERS
    for opener in governed_module._ABBREVIATION_OPENERS:
        assert governed_module._begins_with_root_cause_label(
            f"{opener}{ROOT_CAUSE_LABEL} none."
        ), opener
    # Still scoped to the label: an opener in front of ORDINARY prose is not a label, so
    # the override does not fire and step 75's suppression is untouched.
    assert not governed_module._begins_with_root_cause_label('"the imaging cohort.')
    assert governed_module._sentences('We saw reversals, e.g. "the cohort" was large.')


def test_the_label_is_matched_case_sensitively_unlike_the_ungoverned_harness(
    recorded_ledger,
) -> None:
    """Steps 108-109: the two harnesses read ONE label DIFFERENTLY, on purpose.

    THIS REPLACES step 91's `test_the_label_is_matched_as_the_ungoverned_harness_
    matches_it`, WHICH ASSERTED THE OPPOSITE. Step 91 folded the case here so this gate
    would read the label as `ungoverned._root_cause_statement` reads it. Consistency was
    the wrong thing to buy: the fold made a differently-cased LEAD-IN a labelled
    sentence, step 100's set reader held that lead-in to the co-citation rule, and
    R-14's remaining two shapes stayed refused - a false rejection, the one direction
    that has already cost three live runs. So the fold is reverted and the divergence is
    the ASSERTED BEHAVIOUR rather than a defect anyone should close.

    THE DIVERGENCE IS CORRECT ON BOTH SIDES, which is why it is pinned here rather than
    merely allowed. The ungoverned agent is handed no format instruction it can be held
    to, so the loosest reading of whatever it writes is the honest one THERE. The
    governed model was told, in `CAUSAL_CLAIM_CITATION_CLAUSE`, to begin the sentence
    with `Root cause:`, so this gate holds it to exactly that spelling.

    THE COST IS ASSERTED HERE TOO, not just described: the two TRUE catches step 91
    bought are given back, and their bound is measured.
    """
    from meaninggate.harnesses import ungoverned as ungoverned_module

    lowered = ROOT_CAUSE_LABEL.lower()
    assert lowered != ROOT_CAUSE_LABEL, "a case-sensitivity claim needs two cases"
    # The ungoverned reading, quoted by BEHAVIOUR rather than by inspection: it still
    # folds, and that is deliberate.
    assert (
        ungoverned_module._root_cause_statement(f"{lowered} HS0007 failed to notify.")
        == "HS0007 failed to notify."
    )
    # The governed reading does NOT fold, in any of the three spellings a model writes.
    assert governed_module._begins_with_root_cause_label(
        f"{ROOT_CAUSE_LABEL} HS0007 failed to notify."
    )
    for spelling in (lowered, ROOT_CAUSE_LABEL.upper(), "Root Cause:"):
        assert spelling != ROOT_CAUSE_LABEL
        assert not governed_module._begins_with_root_cause_label(
            f"{spelling} HS0007 failed to notify."
        ), spelling
    # THE COST, MEASURED. Both shapes were REFUSED at 3b860bb with "the sentence
    # beginning 'Root cause:' cites no graph finding" - true catches, because in each
    # the labelled sentence cites nothing of its own and a NEIGHBOUR carries the
    # co-citation. Both are accepted here. 1: after a genuine boundary. 2: behind a
    # permitted abbreviation, where the fold also forced the boundary.
    after_a_boundary = _with_root_cause_sentence(
        "The denied advanced imaging lines rest on absence finding [3] and policy "
        f"citation [4], excluding reversals. {lowered} HS0007 failed to notify."
    )
    after_an_abbreviation = _labelled_sentence_after("e.g.", label=lowered)
    for prose in (after_a_boundary, after_an_abbreviation):
        assert governed_module._root_cause_sentence(prose) is None, prose
        assert governed_module._root_cause_claim_sentences(prose) == (), prose
        _runtime_pass(prose, recorded_ledger)
    # THE BOUND on that cost: the loss needs a co-citing NEIGHBOUR. With none, check 4's
    # STRUCTURAL rule still refuses the same answer - identically at 3b860bb and here.
    alone = _with_root_cause_sentence(f"{lowered} HS0007 failed to notify.")
    rejected = _runtime_rejection(alone, recorded_ledger)
    assert (rejected.check, rejected.detail) == (
        4,
        "the root-cause claim [3] cites no policy citation in its sentence",
    )
    # And the reading is still scoped to the BEGINNING of the sentence: a mention
    # further in was never the labelled sentence and still is not.
    assert not governed_module._begins_with_root_cause_label(
        f"The {ROOT_CAUSE_LABEL} is HS0007."
    )


#: R-11: a permitted form ENDING the labelled sentence, with the following sentence's
#: markers absorbed. Accepted at de95f0d, at 4ebf68e and here.
LABELLED_SENTENCE_BORROWING_THE_NEXT = _with_root_cause_sentence(
    "Root cause: HS0007 failed to notify, e.g. The lines rest on absence finding [3] "
    "and policy citation [4]."
)


def test_the_labelled_sentence_can_still_borrow_the_sentence_after_it(
    recorded_ledger,
) -> None:
    """Step 92: RECORDED AND DELIBERATELY NOT CLOSED, with the reason measured.

    The labelled sentence can absorb the sentence after it through any permitted form
    and satisfy check 4 on markers that are not its own. This is pre-existing from gate
    revision 1 and is the one claim the comment above `_NON_TERMINAL_ABBREVIATIONS` used
    to make falsely; that comment now states the limit instead.

    WHY IT IS NOT CLOSED. The one mechanism available is to bound the labelled sentence
    at its first suppressed boundary. This test holds the measurement that rules it out:
    under that bound every one of the three shapes gate revision 1 exists to accept
    loses its markers too, because in all of them the markers also lie beyond a
    suppressed
    boundary. The shapes are structurally identical and only a lexical judgement
    separates them, which would buy a borrowed citation at the price of a new
    false-rejection class - the direction that has already refused three live runs.
    """
    _runtime_pass(LABELLED_SENTENCE_BORROWING_THE_NEXT, recorded_ledger)
    assert governed_module._root_cause_sentence(
        LABELLED_SENTENCE_BORROWING_THE_NEXT
    ) == (
        "Root cause: HS0007 failed to notify, e.g. The lines rest on absence finding "
        "[3] and policy citation [4]."
    )

    def bounded_at_the_first_suppressed_boundary(prose: str) -> str:
        """The rejected remedy, applied to the labelled sentence of `prose`."""
        labelled = governed_module._root_cause_sentence(prose)
        assert labelled is not None, prose
        for match in governed_module._SENTENCE_END.finditer(labelled):
            return labelled[: match.start()].strip()
        return labelled

    # The remedy DOES close R-11 ...
    assert (
        bounded_at_the_first_suppressed_boundary(LABELLED_SENTENCE_BORROWING_THE_NEXT)
        == "Root cause: HS0007 failed to notify, e.g."
    )
    assert (
        governed_module._markers_in_order("Root cause: HS0007 failed to notify,") == ()
    )
    # ... and takes every acceptance with it, which is why it is not taken. Each of
    # these is a prompt-compliant answer, and one is why live run 3 was refused.
    for prose in (
        ROOT_CAUSE_WITH_FOR_EXAMPLE,
        ROOT_CAUSE_WITH_THAT_IS,
        ROOT_CAUSE_WITH_VERSUS,
        ROOT_CAUSE_WITH_APPROXIMATELY,
    ):
        bounded = bounded_at_the_first_suppressed_boundary(prose)
        assert governed_module._markers_in_order(bounded) == (), bounded
        # The whole sentence, which is what the gate actually reads, carries both.
        whole = governed_module._root_cause_sentence(prose)
        assert whole is not None
        assert governed_module._markers_in_order(whole) == ("[3]", "[4]"), whole
        _runtime_pass(prose, recorded_ledger)


def test_every_earlier_boundary_control_still_holds(recorded_ledger) -> None:
    """Steps 85 and 94: every earlier control, re-RUN rather than assumed.

    The boundary set and the label reader both changed again, so each earlier control's
    subject changed with it. Re-running them here states that this phase rests on them,
    and fails loudly in one place if a later edit breaks any of them.
    """
    test_a_genuine_sentence_boundary_still_splits(recorded_ledger)
    test_the_abbreviation_rule_leaves_every_step_68_control_refusing(recorded_ledger)
    test_an_abbreviation_cannot_borrow_a_later_sentences_citations(recorded_ledger)
    # Its own patch context, undone before the assertions below read the permitted set:
    # control 4 removes the exclusion on purpose, and a leaked patch would make every
    # later assertion here describe a tuple this module does not ship.
    with pytest.MonkeyPatch.context() as patch:
        test_a_sentence_ending_in_an_excluded_abbreviation_still_splits(
            recorded_ledger, patch
        )
    assert "etc." not in governed_module._NON_TERMINAL_ABBREVIATIONS
    test_both_sentence_readers_share_one_boundary_set()
    test_an_abbreviation_is_suppressed_only_as_a_whole_token()
    test_the_label_override_reads_the_label_through_one_routine()
    test_no_permitted_abbreviation_can_hide_the_label(recorded_ledger)
    test_the_permitted_set_states_the_criterion_its_members_satisfy()
    # GATE REVISION 3'S OWN NEW TESTS, added by step 105. This aggregator re-ran five
    # controls from revisions 1 and 2 and none of the five revision 3 added, so the
    # revision that wrote it was the one revision it did not cover - which is exactly
    # the gap it exists to close.
    test_check_4_reads_a_root_cause_sentence_containing_approximately(recorded_ledger)
    test_an_opening_delimiter_cannot_hide_the_label(recorded_ledger)
    # Step 91's own control was REPLACED by its gate-revision-5 opposite (step 108);
    # the slot in this aggregator stays, pointing at the test that now holds the
    # behaviour, so the revision that reverted the fold is covered here as well.
    test_the_label_is_matched_case_sensitively_unlike_the_ungoverned_harness(
        recorded_ledger
    )
    test_the_labelled_sentence_can_still_borrow_the_sentence_after_it(recorded_ledger)
    # Its own patch context, for the same reason control 4 above needs one.
    with pytest.MonkeyPatch.context() as patch:
        test_the_former_control_4_subject_is_rescued_by_the_label_override(
            recorded_ledger, patch
        )
    assert "etc." not in governed_module._NON_TERMINAL_ABBREVIATIONS
    # The four acceptances are the reason the boundary set exists at all, and a label
    # reader that over-reached would refuse them again. The fourth is step 89's.
    _runtime_pass(ROOT_CAUSE_WITH_FOR_EXAMPLE, recorded_ledger)
    _runtime_pass(ROOT_CAUSE_WITH_THAT_IS, recorded_ledger)
    _runtime_pass(ROOT_CAUSE_WITH_VERSUS, recorded_ledger)
    _runtime_pass(ROOT_CAUSE_WITH_APPROXIMATELY, recorded_ledger)
    # And run 3's own recorded answer, which every one of the three revisions could have
    # broken and none did.
    _runtime_pass(RECORDED_RUN_3_PROSE, recorded_ledger)


# --- gate revision 4, Request Changes 2026-10-07 (steps 98-105): the labelled SET ----
#
# THE FOURTH REVISION OF ONE CHECK, and the fourth time a repair widened something it
# was not reasoning about. Steps 90 and 91 widened what counts as LABELLED, which also
# widened what the FIRST-MATCH reader can capture. Two consequences, pulling opposite
# ways: a mere MENTION of the label now shields the real compliant claim behind it
# (R-14, a false-rejection class), and a non-citing labelled sentence AFTER a compliant
# one is never examined (R-15, a lost true catch). No quantifier satisfies both over a
# first-match reader - R-14 wants `any`, R-15 wants `every` - so the SET is what
# changes.

#: R-14, shape 1, quoted from the finding. The label is MENTIONED behind a symmetric
#: delimiter that closes immediately after it, and the real cited claim follows.
MENTION_THEN_CLAIM_QUOTED = _with_root_cause_sentence(
    f'"{ROOT_CAUSE_LABEL}" is the required opener. '
    f"{ROOT_CAUSE_LABEL} HS0007 failed to notify [3] [4]."
)
#: R-14, shape 2: the same mention behind an ASYMMETRIC delimiter pair.
MENTION_THEN_CLAIM_BRACKETED = _with_root_cause_sentence(
    f"({ROOT_CAUSE_LABEL}) is the opener. "
    f"{ROOT_CAUSE_LABEL} HS0007 failed to notify [3] [4]."
)
#: R-15: a compliant labelled sentence FIRST, and a labelled sentence citing nothing
#: after it. The first-match reader never examines the second.
#:
#: THE FIRST SENTENCE IS DIFFERENTLY CASED, which is how the finding was reported, and
#: since gate revision 5 (step 108) that spelling is no longer labelled at all - so this
#: shape has ONE member in the claim set, and a first-match reader would refuse it too.
#: It therefore no longer exercises the SET reader on its own. The SAME-CASE sibling
#: that still does is `LATER_LABELLED_SENTENCE_CITING_NOTHING_SAME_CASE`, in the gate
#: revision 5 section, and step 110 asserts both: this one because it is the shape the
#: human measured, that one because it is the shape that proves the set reader reads
#: past a first member.
LATER_LABELLED_SENTENCE_CITING_NOTHING = _with_root_cause_sentence(
    f"{ROOT_CAUSE_LABEL.lower()} HS0007 failed to notify [3] [4]. "
    f"{ROOT_CAUSE_LABEL} the cohort was denied."
)


#: Step 102's control 5 subject: a mention and NOTHING ELSE labelled. The sentence ahead
#: of it co-cites both markers, so check 4's STRUCTURAL rule is satisfied and the
#: labelled rule is the only thing left to refuse it - which is what makes this a
#: control over step 101 rather than over the structural rule.
MENTION_WITH_NO_CLAIM_BEHIND_IT = _with_root_cause_sentence(
    "The denied advanced imaging lines rest on absence finding [3] and policy "
    f'citation [4]. "{ROOT_CAUSE_LABEL}" is the required opener.'
)
#: Step 102's control 4 subject: ONE genuine labelled claim, citing both markers.
ONE_GENUINE_LABELLED_CLAIM = _with_root_cause_sentence(
    f"{ROOT_CAUSE_LABEL} HS0007 failed to notify [3] [4]."
)
#: Step 102's control 6 subject: TWO genuine labelled claims, each citing both markers.
#: Without it, step 100's "every labelled sentence" could be satisfied by accident - a
#: reader that stopped at the first would pass this too, which is why control 3 above
#: (the second one citing NOTHING) is the other half of the pair.
TWO_GENUINE_LABELLED_CLAIMS = _with_root_cause_sentence(
    f"{ROOT_CAUSE_LABEL} HS0007 failed to notify [3] [4]. "
    f"{ROOT_CAUSE_LABEL} the advanced imaging cohort was denied under "
    "CARC-197 [3] [4]."
)

#: The opener set, split by PAIRING SHAPE rather than by hand: a symmetric opener closes
#: itself, an asymmetric one closes with a different character. Derived from
#: `_ABBREVIATION_OPENER_CLOSERS`, so the two parameter sets below always partition the
#: whole opener set - asserted in `test_every_opener_has_a_closing_counterpart`.
SYMMETRIC_OPENERS = tuple(
    opener
    for opener, closer in governed_module._ABBREVIATION_OPENER_CLOSERS.items()
    if opener == closer
)
ASYMMETRIC_OPENERS = tuple(
    opener
    for opener, closer in governed_module._ABBREVIATION_OPENER_CLOSERS.items()
    if opener != closer
)


def _mention_then_claim(opener: str) -> tuple[str, str, str]:
    """R-14's shape over one delimiter: the prose, its mention, and its real claim."""
    closer = governed_module._ABBREVIATION_OPENER_CLOSERS[opener]
    mention = f"{opener}{ROOT_CAUSE_LABEL}{closer} is the required opener."
    claim = f"{ROOT_CAUSE_LABEL} HS0007 failed to notify [3] [4]."
    return _with_root_cause_sentence(f"{mention} {claim}"), mention, claim


def _assert_the_mention_did_not_shield_the_claim(opener: str, recorded_ledger) -> None:
    """One R-14 delimiter, structurally and behaviourally.

    The structural half is what the behaviour rests on and what a reverted opener strip
    would break: the mention IS seen as a labelled sentence by the mention-agnostic
    reader - which is why it shielded the claim at 04005ba - and is NOT in the set
    check 4 reads.
    """
    prose, mention, claim = _mention_then_claim(opener)
    assert mention in governed_module._sentences(prose), (opener, prose)
    assert governed_module._root_cause_sentence(prose) == mention, (
        opener,
        "the mention must still be read as a labelled sentence, or this delimiter "
        "never reached the label reader at all and the acceptance proves nothing",
    )
    assert governed_module._mentions_the_root_cause_label_without_claiming(mention)
    assert governed_module._root_cause_claim_sentences(prose) == (claim,), opener
    _runtime_pass(prose, recorded_ledger)


@pytest.mark.parametrize("opener", SYMMETRIC_OPENERS)
def test_a_mention_behind_a_symmetric_delimiter_never_shields_the_claim(
    opener, recorded_ledger
) -> None:
    """Control 1 - R-14's first shape, over EVERY symmetric delimiter.

    MEASURED at 04005ba, through the runtime fixture: refused, check 4, `the sentence
    beginning 'Root cause:' cites no graph finding`, for all seven delimiters and not
    only the quoted one the finding names. The compliant claim behind the mention was
    never examined, so the gate refused an answer that obeys
    `CAUSAL_CLAIM_CITATION_CLAUSE` exactly - and could refuse the last live run the
    budget allows.
    """
    _assert_the_mention_did_not_shield_the_claim(opener, recorded_ledger)


@pytest.mark.parametrize("opener", ASYMMETRIC_OPENERS)
def test_a_mention_behind_an_asymmetric_delimiter_never_shields_the_claim(
    opener, recorded_ledger
) -> None:
    """Control 2 - R-14's second shape, over every ASYMMETRIC delimiter pair.

    The pairing is the whole difference from control 1: the label is closed by `)`, `]`
    or `}` rather than by the character that opened it, so a rule that only looked for
    the opener repeated would miss all three. Measured refused at 04005ba.
    """
    _assert_the_mention_did_not_shield_the_claim(opener, recorded_ledger)


def test_the_two_measured_r14_shapes_are_members_of_those_two_families() -> None:
    """The finding's own two shapes, pinned against the parameterised families above.

    The families are the general statement; these two strings are what was measured and
    quoted. Pinning them here is what stops a later edit to `_mention_then_claim`
    quietly moving the subject away from the shapes the human reported.
    """
    quoted, _, _ = _mention_then_claim('"')
    bracketed, _, _ = _mention_then_claim("(")
    assert quoted == MENTION_THEN_CLAIM_QUOTED
    assert f'"{ROOT_CAUSE_LABEL}" is the required opener.' in MENTION_THEN_CLAIM_QUOTED
    assert bracketed.replace(" is the required opener.", " is the opener.") == (
        MENTION_THEN_CLAIM_BRACKETED
    )


def test_a_later_labelled_sentence_citing_nothing_is_still_refused(
    recorded_ledger,
) -> None:
    """Control 3 - R-15, the true catch the first-match reader lost.

    MEASURED ACCEPTED at 04005ba: the first labelled sentence cited both markers and
    satisfied the rule, and the second was never examined, so a non-citing causal claim
    rode in behind a compliant one. This is the direction R-14 pulls against, and no
    quantifier over a first match serves both - which is why the SET changed.

    The refusal must NAME the offending sentence. With two labelled sentences a message
    that only says "the sentence beginning 'Root cause:'" fits neither of them.

    THE CLAIM SET HAS ONE MEMBER SINCE GATE REVISION 5 (step 108), not two: the
    differently-cased first sentence this shape was reported with is no longer labelled,
    so the set reader never had to read past it here and a first-match reader would
    refuse this shape too. The refusal is unchanged and still names the sentence, which
    is what this control is for; what it no longer proves on its own is step 100's
    "every labelled sentence", and `test_both_r15_spellings_stay_refused` in the gate
    revision 5 section carries the same-case sibling that does prove it.
    """
    offending = f"{ROOT_CAUSE_LABEL} the cohort was denied."
    claims = governed_module._root_cause_claim_sentences(
        LATER_LABELLED_SENTENCE_CITING_NOTHING
    )
    assert claims == (offending,), claims
    rejected = _runtime_rejection(
        LATER_LABELLED_SENTENCE_CITING_NOTHING, recorded_ledger
    )
    assert (
        rejected.check,
        rejected.detail,
    ) == labelled_sentence_cites_no_finding(offending)
    assert offending in rejected.detail, "the message names WHICH sentence failed"
    # Non-vacuity: the sentence AHEAD of the offending one is fully compliant and cites
    # both markers, so this answer is not refused for want of a co-citation anywhere.
    assert governed_module._markers_in_order(
        f"{ROOT_CAUSE_LABEL.lower()} HS0007 failed to notify [3] [4]."
    ) == ("[3]", "[4]")


def test_a_single_genuine_labelled_claim_that_cites_is_still_accepted(
    recorded_ledger,
) -> None:
    """Control 4 - the ordinary compliant answer, unchanged by all of this."""
    assert governed_module._root_cause_claim_sentences(ONE_GENUINE_LABELLED_CLAIM) == (
        f"{ROOT_CAUSE_LABEL} HS0007 failed to notify [3] [4].",
    )
    _runtime_pass(ONE_GENUINE_LABELLED_CLAIM, recorded_ledger)


def test_a_mention_with_no_claim_behind_it_is_still_refused(recorded_ledger) -> None:
    """Control 5 - step 101: the exclusion must not empty the set into a pass.

    An answer that only ever MENTIONS the label has stated no cited cause, which is
    what `BR5.5` requires it to state. The sentence ahead of the mention co-cites both
    markers here, so check 4's structural rule is satisfied and the labelled rule is the
    only thing that can refuse this - without step 101 the answer would pass vacuously.
    """
    assert (
        governed_module._root_cause_claim_sentences(MENTION_WITH_NO_CLAIM_BEHIND_IT)
        == ()
    )
    assert governed_module._root_cause_sentence(MENTION_WITH_NO_CLAIM_BEHIND_IT) == (
        f'"{ROOT_CAUSE_LABEL}" is the required opener.'
    )
    rejected = _runtime_rejection(MENTION_WITH_NO_CLAIM_BEHIND_IT, recorded_ledger)
    assert (rejected.check, rejected.detail) == (
        4,
        "every sentence beginning 'Root cause:' only mentions the label, so the "
        "answer states no cited cause",
    )
    # And the same prose with the mention turned into a real cited claim is accepted,
    # so the refusal is about the mention and not about the rest of the answer.
    rescued = MENTION_WITH_NO_CLAIM_BEHIND_IT.replace(
        f'"{ROOT_CAUSE_LABEL}" is the required opener.',
        f"{ROOT_CAUSE_LABEL} HS0007 failed to notify [3] [4].",
    )
    _runtime_pass(rescued, recorded_ledger)


def test_a_second_genuine_labelled_claim_that_cites_is_also_accepted(
    recorded_ledger,
) -> None:
    """Control 6 - step 100 is not satisfied by accident.

    Two real labelled claims, each citing a graph finding and a policy citation. A
    reader that stopped at the first would accept this too, so on its own it proves
    nothing; paired with control 3, where the SECOND claim cites nothing and is refused,
    it shows the set reader reads past the first and holds each member to the rule.
    """
    claims = governed_module._root_cause_claim_sentences(TWO_GENUINE_LABELLED_CLAIMS)
    assert len(claims) == 2, claims
    for claim in claims:
        assert governed_module._markers_in_order(claim) == ("[3]", "[4]"), claim
    _runtime_pass(TWO_GENUINE_LABELLED_CLAIMS, recorded_ledger)
    # THE OTHER HALF, on this very prose rather than on control 3's: take the markers
    # off the SECOND claim and the answer is refused, naming that claim. Without it the
    # acceptance above is satisfied by a reader that stops at the first.
    second_uncited = TWO_GENUINE_LABELLED_CLAIMS.replace(
        "was denied under CARC-197 [3] [4].", "was denied under CARC-197."
    )
    assert second_uncited != TWO_GENUINE_LABELLED_CLAIMS
    rejected = _runtime_rejection(second_uncited, recorded_ledger)
    assert (
        rejected.check,
        rejected.detail,
    ) == labelled_sentence_cites_no_finding(
        f"{ROOT_CAUSE_LABEL} the advanced imaging cohort was denied under CARC-197."
    )


def test_every_opener_has_a_closing_counterpart() -> None:
    """Step 99: the pairing is KEYED OVER the opener set, so the two cannot drift.

    The opener set stays the single source of which characters open. An opener added
    there appears in the pairing on the same day - symmetric by default - and a declared
    asymmetric pair whose opener left the set is caught here rather than sitting as a
    dead entry that looks like coverage.

    The mention reader is also pinned to the ONE label reading: it recognises a mention
    only where `_begins_with_root_cause_label` recognises the label, so an opener the
    label reader stops seeing takes its mentions with it.
    """
    assert set(governed_module._ABBREVIATION_OPENER_CLOSERS) == set(
        governed_module._ABBREVIATION_OPENERS
    )
    for opener, _closer in governed_module._ASYMMETRIC_DELIMITER_PAIRS:
        assert opener in governed_module._ABBREVIATION_OPENERS, opener
    assert set(SYMMETRIC_OPENERS) | set(ASYMMETRIC_OPENERS) == set(
        governed_module._ABBREVIATION_OPENERS
    )
    assert not set(SYMMETRIC_OPENERS) & set(ASYMMETRIC_OPENERS)
    # Three until gate revision 11, which declared the two curly quote pairs (step 158).
    assert len(ASYMMETRIC_OPENERS) == 5, "the three bracket pairs and two curly quotes"
    # The one-routine link, over the whole set: every opener the LABEL reader sees
    # through is an opener the MENTION reader pairs. This is what a revert of step 90's
    # strip breaks, and it breaks here as well as in its own test.
    for opener in governed_module._ABBREVIATION_OPENERS:
        closer = governed_module._ABBREVIATION_OPENER_CLOSERS[opener]
        mention = f"{opener}{ROOT_CAUSE_LABEL}{closer} is the required opener."
        assert governed_module._begins_with_root_cause_label(mention), opener
        assert governed_module._mentions_the_root_cause_label_without_claiming(
            mention
        ), opener
    # Scoped to a label the delimiter CLOSES IMMEDIATELY: a delimited label followed by
    # the cause is a claim, not a mention, whatever the delimiter.
    for opener in governed_module._ABBREVIATION_OPENERS:
        closer = governed_module._ABBREVIATION_OPENER_CLOSERS[opener]
        claim = f"{opener}{ROOT_CAUSE_LABEL}{closer} HS0007 failed to notify [3] [4]."
        assert not governed_module._mentions_the_root_cause_label_without_claiming(
            claim
        ), opener
    # And a label the delimiter does not close immediately is not a mention either -
    # which is step 90's own subject, quoted here so the two rules are not confused.
    assert not governed_module._mentions_the_root_cause_label_without_claiming(
        f'"{ROOT_CAUSE_LABEL} HS0007 failed to notify."'
    )


def test_a_delimited_label_followed_by_its_cause_is_a_claim(recorded_ledger) -> None:
    """The cost of step 99 bounded, and the shapes it must NOT touch, measured.

    The delimiter half of the mention rule alone would class `**Root cause:** HS0007
    failed to notify [3] [4].` as a mention - the label closed by the `*` that opened
    it - and refuse a prompt-compliant claim written in the heading style run 3's own
    model used five times. Measured at 04005ba: that shape and its siblings over the
    whole opener set are ACCEPTED, and the second half of the rule (the sentence carries
    no marker at all) is what keeps them accepted here.
    """
    for opener in governed_module._ABBREVIATION_OPENERS:
        closer = governed_module._ABBREVIATION_OPENER_CLOSERS[opener]
        prose = _with_root_cause_sentence(
            f"{opener}{ROOT_CAUSE_LABEL}{closer} HS0007 failed to notify [3] [4]."
        )
        assert governed_module._root_cause_claim_sentences(prose) == (
            f"{opener}{ROOT_CAUSE_LABEL}{closer} HS0007 failed to notify [3] [4].",
        ), opener
        _runtime_pass(prose, recorded_ledger)
    # The bolded heading itself, which is the form the model actually writes.
    bolded = _with_root_cause_sentence(
        f"**{ROOT_CAUSE_LABEL}** HS0007 failed to notify [3] [4]."
    )
    assert governed_module._root_cause_claim_sentences(bolded) == (
        f"**{ROOT_CAUSE_LABEL}** HS0007 failed to notify [3] [4].",
    )
    _runtime_pass(bolded, recorded_ledger)


def test_every_gate_revision_4_control_still_holds(recorded_ledger) -> None:
    """This revision's own controls, re-RUN in one place rather than assumed.

    The same role step 94's aggregator plays for the earlier revisions, and the reason
    step 105 extended that one: a control that is never re-run from a later phase is a
    control a later edit can break quietly.
    """
    for opener in SYMMETRIC_OPENERS:
        test_a_mention_behind_a_symmetric_delimiter_never_shields_the_claim(
            opener, recorded_ledger
        )
    for opener in ASYMMETRIC_OPENERS:
        test_a_mention_behind_an_asymmetric_delimiter_never_shields_the_claim(
            opener, recorded_ledger
        )
    test_the_two_measured_r14_shapes_are_members_of_those_two_families()
    test_a_later_labelled_sentence_citing_nothing_is_still_refused(recorded_ledger)
    test_a_single_genuine_labelled_claim_that_cites_is_still_accepted(recorded_ledger)
    test_a_mention_with_no_claim_behind_it_is_still_refused(recorded_ledger)
    test_a_second_genuine_labelled_claim_that_cites_is_also_accepted(recorded_ledger)
    test_every_opener_has_a_closing_counterpart()
    test_a_delimited_label_followed_by_its_cause_is_a_claim(recorded_ledger)
    # Over EVERY opener since step 113, not just the quoted one this line used to pass.
    for opener in SYMMETRIC_OPENERS + ASYMMETRIC_OPENERS:
        test_a_delimited_labelled_sentence_citing_nothing_is_excused_as_a_mention(
            opener, recorded_ledger
        )
    test_the_measured_r21_shape_is_a_member_of_that_family()
    # And the earlier revisions' aggregator, so one call re-asserts all four.
    test_every_earlier_boundary_control_still_holds(recorded_ledger)


#: R-21, the COST of step 99 in full: a delimiter-closed labelled sentence that states a
#: REAL cause and cites nothing, with a compliant labelled claim behind it. REFUSED at
#: 04005ba (it was the first match), ACCEPTED here (it reads as a mention).
DELIMITED_UNCITED_CLAIM_THEN_A_REAL_ONE = _with_root_cause_sentence(
    f'"{ROOT_CAUSE_LABEL}" the cohort was denied. '
    f"{ROOT_CAUSE_LABEL} HS0007 failed to notify [3] [4]."
)


def _r21_excusal(opener: str) -> tuple[str, str]:
    """R-21's shape over ONE delimiter: the prose, and the sentence it excuses."""
    closer = governed_module._ABBREVIATION_OPENER_CLOSERS[opener]
    excused = f"{opener}{ROOT_CAUSE_LABEL}{closer} the cohort was denied."
    return (
        _with_root_cause_sentence(
            f"{excused} {ROOT_CAUSE_LABEL} HS0007 failed to notify [3] [4]."
        ),
        excused,
    )


@pytest.mark.parametrize("opener", SYMMETRIC_OPENERS + ASYMMETRIC_OPENERS)
def test_a_delimited_labelled_sentence_citing_nothing_is_excused_as_a_mention(
    opener, recorded_ledger
) -> None:
    """Step 104: the one outcome step 99 LOSES, pinned so no later change hides it.

    MEASURED: refused at 04005ba, accepted here. `"Root cause:" the cohort was denied.`
    is a real causal claim citing nothing, and it is excused because it is structurally
    identical to `"Root cause:" is the required opener.` - the mention R-14 is about.
    Only a lexical judgement separates them, which is the judgement step 92 already
    refused to make for R-11, and for the same reason: a gate that refuses a
    prompt-compliant answer has cost three live runs, one that excuses a missing
    citation costs evidence quality and no run.

    OVER EVERY OPENER, NOT ONLY THE QUOTED ONE (gate revision 5, step 113). This test
    pinned one delimiter while the rule it records is keyed over the WHOLE opener set,
    exactly as controls 1 and 2 are - so six of the seven shapes the excusal admits were
    unpinned, and a later change could have closed or widened them silently in six of
    seven cases. The measured quoted shape stays pinned by
    `test_the_measured_r21_shape_is_a_member_of_that_family`.

    IT IS BOUNDED, and the bound is what makes the trade payable. Step 101 refuses an
    answer whose labelled sentences are ALL mentions, so this shape is only excused
    while a COMPLIANT labelled claim is also present - measured below, per opener: the
    same prose without that claim is refused, and the refusal names the mentions-only
    condition.
    """
    prose, excused = _r21_excusal(opener)
    assert governed_module._mentions_the_root_cause_label_without_claiming(excused), (
        opener
    )
    assert governed_module._root_cause_claim_sentences(prose) == (
        f"{ROOT_CAUSE_LABEL} HS0007 failed to notify [3] [4].",
    ), opener
    _runtime_pass(prose, recorded_ledger)
    # THE BOUND: take the compliant claim away and the answer is refused again.
    alone = _with_root_cause_sentence(
        "The denied advanced imaging lines rest on absence finding [3] and policy "
        f"citation [4]. {excused}"
    )
    rejected = _runtime_rejection(alone, recorded_ledger)
    assert (rejected.check, rejected.detail) == (
        4,
        "every sentence beginning 'Root cause:' only mentions the label, so the "
        "answer states no cited cause",
    ), opener


def test_the_measured_r21_shape_is_a_member_of_that_family() -> None:
    """The shape the finding reported, pinned against the parameterised family above.

    The same role `test_the_two_measured_r14_shapes_are_members_of_those_two_families`
    plays for R-14: the family is the general statement, this string is what was
    measured, and pinning it is what stops a later edit to `_r21_excusal` moving the
    subject away from the reported shape.
    """
    quoted, excused = _r21_excusal('"')
    assert quoted == DELIMITED_UNCITED_CLAIM_THEN_A_REAL_ONE
    assert excused == f'"{ROOT_CAUSE_LABEL}" the cohort was denied.'


# --- gate revision 5, Request Changes 2026-10-07 (steps 107-113): the fold REVERTED ---
#
# THE FIFTH REVISION OF ONE CHECK, and the first that closes a shape by TAKING AWAY a
# previous repair rather than adding one. R-14 was raised over FIVE shapes; gate
# revision 4 closed three of them - the delimiter family, over all seven openers - and
# left the two CASE SPELLINGS WITH NO DELIMITER refused. Neither revision-4 change can
# reach a case-only mention: the mention rule requires a delimiter the label closes
# immediately, and step 100's set reader only ever TIGHTENS. Separating a differently-
# cased LEAD-IN from R-21's uncited claim needs to know whether a sentence STATES a
# cause, the lexical judgement step 92 refused for R-11 and step 99 refused for R-21.
# Step 91's case fold is what makes a differently-cased sentence labelled at all, so
# reverting it closes the remainder with NO judgement.

#: R-14's remaining two shapes, quoted from the finding. A LEAD-IN in a case the prompt
#: does not spell, with NO delimiter, and the real compliant claim behind it. REFUSED at
#: 3b860bb (the lead-in became the first labelled sentence and the set reader held it to
#: the co-citation rule), ACCEPTED here.
CASE_ONLY_LEAD_IN_LOWERCASE = _with_root_cause_sentence(
    f"{ROOT_CAUSE_LABEL.lower()} summary follows. "
    f"{ROOT_CAUSE_LABEL} HS0007 failed to notify [3] [4]."
)
CASE_ONLY_LEAD_IN_UPPERCASE = _with_root_cause_sentence(
    f"{ROOT_CAUSE_LABEL.upper()} below. "
    f"{ROOT_CAUSE_LABEL} HS0007 failed to notify [3] [4]."
)
#: R-15's SAME-CASE sibling: both labelled sentences in the spelling the prompt asks
#: for, the first compliant and the second citing nothing. TWO members in the claim set
#: at every revision, so a reader that stopped at the first would ACCEPT it. That is why
#: this shape, and not the differently-cased one R-15 was reported with, is what holds
#: step 100's "every labelled sentence" after the revert.
LATER_LABELLED_SENTENCE_CITING_NOTHING_SAME_CASE = _with_root_cause_sentence(
    f"{ROOT_CAUSE_LABEL} HS0007 failed to notify [3] [4]. "
    f"{ROOT_CAUSE_LABEL} the cohort was denied."
)
#: The label spellings a model writes that are NOT the one the prompt spells. `Root
#: Cause:` is not one of R-14's shapes; it is the same class, and it is measured with
#: them because closing only the two reported spellings would be a fix to the report
#: rather than to the defect.
DIFFERENTLY_CASED_LABELS = (
    ROOT_CAUSE_LABEL.lower(),
    ROOT_CAUSE_LABEL.upper(),
    "Root Cause:",
)


def _case_only_lead_in(label: str, lead_in: str) -> tuple[str, str]:
    """One case-only lead-in shape: the prose, and the compliant claim behind it."""
    claim = f"{ROOT_CAUSE_LABEL} HS0007 failed to notify [3] [4]."
    return _with_root_cause_sentence(f"{label} {lead_in} {claim}"), claim


def test_a_case_only_lead_in_never_shields_the_claim(recorded_ledger) -> None:
    """Control 1 (step 110) - R-14's REMAINING two shapes, measured and closed.

    MEASURED at 3b860bb through the runtime fixture: both REFUSED, check 4, `the
    sentence beginning 'Root cause:' cites no graph finding: 'root cause: summary
    follows.'` and the same for `'ROOT CAUSE: below.'`. Both are FALSE REJECTIONS of an
    answer that obeys `CAUSAL_CLAIM_CITATION_CLAUSE` exactly - the one direction that
    has already cost three live runs, and it could cost the last run the budget allows.

    WHY NEITHER REVISION-4 CHANGE COULD CLOSE THEM, asserted rather than argued: the
    lead-in opens with no delimiter at all, so the mention rule has nothing to pair, and
    step 100's set reader only ever tightens.
    """
    for prose, lead_in in (
        (CASE_ONLY_LEAD_IN_LOWERCASE, f"{ROOT_CAUSE_LABEL.lower()} summary follows."),
        (CASE_ONLY_LEAD_IN_UPPERCASE, f"{ROOT_CAUSE_LABEL.upper()} below."),
    ):
        claim = f"{ROOT_CAUSE_LABEL} HS0007 failed to notify [3] [4]."
        # THE ACCEPTANCE FIRST, deliberately: this is the assertion that was written
        # failing at 3b860bb, and reading it before the structural ones is what makes
        # the failure output the gate's own refusal rather than a predicate result.
        _runtime_pass(prose, recorded_ledger)
        # The lead-in IS a sentence of the prose, so the acceptance is not coming from
        # the two having merged.
        assert lead_in in governed_module._sentences(prose), prose
        # And it is not labelled, so the compliant claim is the only member of the set.
        assert not governed_module._begins_with_root_cause_label(lead_in), lead_in
        assert governed_module._root_cause_sentence(prose) == claim, prose
        assert governed_module._root_cause_claim_sentences(prose) == (claim,), prose
        # No delimiter to pair: the mention rule was structurally unable to reach this.
        assert lead_in[0] not in governed_module._ABBREVIATION_OPENERS, lead_in
    # The same shape over the whole differently-cased family, with one lead-in, so a
    # spelling nobody reported is covered too.
    for label in DIFFERENTLY_CASED_LABELS:
        prose, claim = _case_only_lead_in(label, "summary follows.")
        assert governed_module._root_cause_claim_sentences(prose) == (claim,), label
        _runtime_pass(prose, recorded_ledger)


def test_both_r15_spellings_stay_refused(recorded_ledger) -> None:
    """Control 2 (step 110) - the lost true catch stays caught in BOTH spellings.

    R-15 is a compliant labelled claim followed by a labelled sentence citing nothing;
    it was ACCEPTED at 04005ba and is refused since step 100's set reader. The revert
    must not give it back, and the two spellings answer different questions:

      SAME-CASE: two members in the claim set, so this is the shape that proves the set
      reader reads PAST a first compliant member. A first-match reader accepts it.

      DIFFERENTLY-CASED FIRST (the shape R-15 was reported with): one member since the
      revert, because the lowercase first sentence is not labelled. Still refused,
      still naming the offending sentence - but by the set reader having exactly one
      member to hold, not by reading past anything.

    Both refuse and both NAME the offending sentence, which is what a multi-claim answer
    needs; a message that only said "the sentence beginning 'Root cause:'" would fit
    neither.
    """
    offending = f"{ROOT_CAUSE_LABEL} the cohort was denied."
    same_case = governed_module._root_cause_claim_sentences(
        LATER_LABELLED_SENTENCE_CITING_NOTHING_SAME_CASE
    )
    assert len(same_case) == 2 and same_case[1] == offending, same_case
    assert governed_module._markers_in_order(same_case[0]) == ("[3]", "[4]")
    for prose, members in (
        (LATER_LABELLED_SENTENCE_CITING_NOTHING_SAME_CASE, 2),
        (LATER_LABELLED_SENTENCE_CITING_NOTHING, 1),
    ):
        assert len(governed_module._root_cause_claim_sentences(prose)) == members
        rejected = _runtime_rejection(prose, recorded_ledger)
        assert (
            rejected.check,
            rejected.detail,
        ) == labelled_sentence_cites_no_finding(offending), prose
        assert offending in rejected.detail


def test_a_differently_cased_only_label_escapes_the_labelled_rule(
    recorded_ledger,
) -> None:
    """Control 3 (step 110) - THE COST OF THE REVERT, measured, NOT as planned.

    THE PLAN FOR THIS REVISION EXPECTED A REFUSAL HERE AND THERE IS NONE. It recorded
    that an answer whose ONLY label is differently-cased "has no labelled sentence, so
    the canonical branch refuses it for a missing root-cause sentence". Measured on the
    runtime fixture, it does NOT: nothing in `validate_governed_answer` requires a
    labelled sentence to EXIST. Check 4's `require_root_cause` branch requires a cited
    graph FINDING, and check 4's structural rule requires every absence marker to be
    co-cited with a policy citation in some sentence - neither mentions the label. So
    such an answer is held to the STRUCTURAL rule alone and is ACCEPTED whenever that
    rule is satisfied. This is asserted here, in both directions, so the cost is in the
    suite rather than in a reader's assumption.

    THE SHAPES THAT CHANGED, and they are TRUE catches step 91 bought and this revert
    gives back: a differently-cased labelled sentence that cites nothing of its own,
    with a NEIGHBOUR carrying the co-citation. Refused at 3b860bb, accepted here. The
    bound is that the neighbour is required - with none, the structural rule refuses -
    and `test_the_label_is_matched_case_sensitively_unlike_the_ungoverned_harness`
    measures both halves on the reported shapes.

    THE TRADE, in the project's own terms: a false rejection costs a live run and the
    budget allows one more; a missing citation costs evidence quality and no run. It is
    the same direction R-11 and R-21 are taken in, and it is now THREE open shapes
    rather than two - stated at the `require_root_cause` call site as well.
    """
    for label in DIFFERENTLY_CASED_LABELS:
        # 1. No labelled sentence at all, so the labelled rule cannot fire.
        citing_both = _with_root_cause_sentence(
            f"{label} HS0007 failed to notify [3] [4]."
        )
        assert governed_module._root_cause_sentence(citing_both) is None, label
        assert governed_module._root_cause_claim_sentences(citing_both) == (), label
        # ... and the answer is ACCEPTED, on the structural rule's co-citation alone.
        _runtime_pass(citing_both, recorded_ledger)
        # 2. The honest cost: the same sentence citing NOTHING, with a co-citing
        #    neighbour, is also accepted. NOT a silent pass - it is this test's subject.
        citing_nothing_with_a_neighbour = _with_root_cause_sentence(
            "The denied advanced imaging lines rest on absence finding [3] and policy "
            f"citation [4], excluding reversals. {label} HS0007 failed to notify."
        )
        _runtime_pass(citing_nothing_with_a_neighbour, recorded_ledger)
        # 3. THE BOUND: no co-citing neighbour, and the STRUCTURAL rule refuses. This is
        #    the message such an answer actually gets - NOT step 101's mentions-only
        #    message, which cannot fire because the set is empty rather than all
        #    mentions, and NOT a missing-root-cause-sentence message, which does not
        #    exist.
        citing_nothing_alone = _with_root_cause_sentence(
            f"{label} HS0007 failed to notify."
        )
        rejected = _runtime_rejection(citing_nothing_alone, recorded_ledger)
        assert (rejected.check, rejected.detail) == (
            4,
            "the root-cause claim [3] cites no policy citation in its sentence",
        ), label
        assert "only mentions the label" not in rejected.detail, label
    # THE CONTRAST THAT ISOLATES THE CASE READING, and it is shape 2 rather than shape
    # 3. Shape 3's refusal is the STRUCTURAL rule, which reads no label at all, so the
    # proper-case sibling of shape 3 gets the identical message - measured, and stated
    # here so nobody reads that message as evidence about the label. Shape 2 is where
    # the two part: in the PROPER spelling the labelled rule fires and names the
    # sentence, where every differently-cased spelling is accepted above.
    proper = _with_root_cause_sentence(
        "The denied advanced imaging lines rest on absence finding [3] and policy "
        f"citation [4], excluding reversals. {ROOT_CAUSE_LABEL} HS0007 failed to "
        "notify."
    )
    rejected = _runtime_rejection(proper, recorded_ledger)
    assert (rejected.check, rejected.detail) == labelled_sentence_cites_no_finding(
        f"{ROOT_CAUSE_LABEL} HS0007 failed to notify."
    )
    proper_alone = _with_root_cause_sentence(
        f"{ROOT_CAUSE_LABEL} HS0007 failed to notify."
    )
    assert _runtime_rejection(proper_alone, recorded_ledger).detail == (
        "the root-cause claim [3] cites no policy citation in its sentence"
    )


def test_the_uppercase_label_behaves_exactly_as_the_lowercase_one(
    recorded_ledger,
) -> None:
    """Control 4 (step 110) - `ROOT CAUSE:` is not a special case of its own.

    The revert makes the comparison case-SENSITIVE, which is one rule and not a list of
    excused spellings, so every spelling that is not `Root cause:` must behave
    identically. Asserted by COMPARING OUTCOMES across the family rather than by
    restating each one: for every shape, the verdict and the refusal detail with the
    spelling substituted out must be the same for `ROOT CAUSE:`, `root cause:` and
    `Root Cause:`. A rule that special-cased one spelling fails here even if each
    spelling's own control passes.
    """

    def verdict(prose: str, label: str) -> tuple[str, str]:
        answer, cited = _runtime_gate_input(prose, recorded_ledger)
        try:
            validate_governed_answer(answer, cited)
        except GovernedAnswerRejected as rejected:
            # The spelling is substituted out, so two spellings that differ ONLY in the
            # label produce an identical comparison key.
            return ("REFUSE", f"{rejected.check}:{rejected.detail}".replace(label, "@"))
        return ("ACCEPT", "")

    shapes = {
        "lead-in then a compliant claim": lambda label: _case_only_lead_in(
            label, "summary follows."
        )[0],
        "only label, citing both": lambda label: _with_root_cause_sentence(
            f"{label} HS0007 failed to notify [3] [4]."
        ),
        "only label, citing nothing, with a co-citing neighbour": (
            lambda label: _with_root_cause_sentence(
                "The denied advanced imaging lines rest on absence finding [3] and "
                f"policy citation [4], excluding reversals. {label} HS0007 failed to "
                "notify."
            )
        ),
        "only label, citing nothing, alone": lambda label: _with_root_cause_sentence(
            f"{label} HS0007 failed to notify."
        ),
        "label behind a permitted abbreviation": lambda label: _labelled_sentence_after(
            "e.g.", label=label
        ),
    }
    lowercase = ROOT_CAUSE_LABEL.lower()
    for name, build in shapes.items():
        expected = verdict(build(lowercase), lowercase)
        for label in DIFFERENTLY_CASED_LABELS:
            assert verdict(build(label), label) == expected, (name, label)
    # Non-vacuity: the family is not uniformly ACCEPT, so the equality above has
    # something to hold.
    assert {verdict(build(lowercase), lowercase)[0] for build in shapes.values()} == {
        "ACCEPT",
        "REFUSE",
    }
    # And the spelling the PROMPT asks for is outside the family: at least one shape
    # must differ, or "case-sensitive" would be describing nothing.
    assert any(
        verdict(build(ROOT_CAUSE_LABEL), ROOT_CAUSE_LABEL)
        != verdict(build(lowercase), lowercase)
        for build in shapes.values()
    )


def test_every_gate_revision_5_control_still_holds(recorded_ledger) -> None:
    """Step 111: this revision's controls AND every earlier one, re-RUN by name.

    The fifth revision changed the label reader itself, which is the input to the
    boundary set, the mention rule, the set reader and both refusal messages - so every
    earlier control's subject moved under it. Calling the revision-4 aggregator reaches
    the revision-1, -2 and -3 ones through its own last line, so this single test
    re-asserts all five revisions' controls in one place.
    """
    test_a_case_only_lead_in_never_shields_the_claim(recorded_ledger)
    test_both_r15_spellings_stay_refused(recorded_ledger)
    test_a_differently_cased_only_label_escapes_the_labelled_rule(recorded_ledger)
    test_the_uppercase_label_behaves_exactly_as_the_lowercase_one(recorded_ledger)
    test_every_gate_revision_4_control_still_holds(recorded_ledger)


# --- gate revision 6, Request Changes 2026-10-07 (steps 114-121): check 1's TOKENISER -
#
# THE FIFTH INSTANCE OF ONE DEFECT CLASS, and the first found in check 1's INPUT rather
# than in any check's logic. Live run 4 reached stage 4 and was refused by check 1 on
# `4.2` - the metric VERSION. `VC-6` REQUIRES a governed claim to resolve to a metric
# version, and `_render_metric` hands the model the words `version 4.2` inside every
# `query_metric` result. So the prompt invited the figure and check 1 refused the answer
# for writing it, which is the class exactly.
#
# WHY FIVE REVISIONS MISSED IT. All five worked on check 4's labelled-sentence reader
# and on check 1's marker ADJACENCY - what may sit BETWEEN a figure and its marker. Not
# one asked what the tokeniser admits as a figure in the first place. The audit covered
# the checks and never their inputs, which is why the same class kept reappearing
# somewhere new. Step 117's enumeration below is the audit of the INPUT: every form the
# tokeniser admits, against what the tools actually hand the model.

#: The sentence live run 4 was refused on, verbatim from the recorded output at
#: `construction/build-and-test/evidence/live-run-4-raw.txt`, reflowed out of the
#: composer's display wrap - the indentation in that record is presentation and not part
#: of the model's prose.
RECORDED_RUN_4_VERSION_SENTENCE = (
    "This is the governed definition (first_pass_line_denial_rate version 4.2)."
)

#: THE FAILING-FIRST SUBJECT (step 114). Run 3's answer with run 4's version sentence in
#: the place run 4 wrote it: run 3 wrote `This is the governed definition.` and run 4
#: wrote that same sentence with the metric version in parentheses after the metric
#: name.
#: Run 3's answer passes the whole gate, so the splice changes exactly ONE thing and the
#: refusal it produces is attributable to the version figure alone.
RUN_3_WITH_RUN_4_VERSION_SENTENCE = RECORDED_RUN_3_PROSE.replace(
    "This is the governed definition.", RECORDED_RUN_4_VERSION_SENTENCE
)

#: THE COMPLETE answer the governed agent wrote on live run 4 (2026-10-07,
#: `global.anthropic.claude-opus-5-5`, `MEANINGGATE_MODEL_TEMPERATURE=unset`), quoted
#: verbatim from the same recorded output and reflowed the same way. Pinned by step 120
#: exactly as run 3's answer is pinned, so the shape that cost the fourth live run is
#: asserted from here on.
#:
#: IT CARRIES TWO UNMARKED FIGURES, NOT ONE, and that is the finding step 120 records:
#: the version figure this revision excuses, and a SECOND, uncited `$2.1M` in the cost
#: paragraph ("so treat $2.1M as a ceiling"). Check 1 stopped at the first, which is
#: why the live run's message named `4.2` and the second was invisible.
RECORDED_RUN_4_PROSE = (
    "I can give you the rate and a cause, but not the allowed-dollar exposure: the "
    "only dollar measure available is based on charged amounts, not allowed amounts.\n"
    "\n"
    "**Rate:** The first-pass line denial rate is 12.6% [1]. This is the governed "
    "definition (first_pass_line_denial_rate version 4.2). It leaves out reversals "
    "and duplicates and doesn't count patient responsibility as a denial. The metric "
    "tool can't filter by service category, so I can't confirm the figure covers "
    "outpatient imaging only.\n"
    "\n"
    "**Cost:** The closest available measure is dollars_at_risk: $2.1M [2]. That is "
    "the *charged* amount on first-pass denied lines, not the allowed amount. Allowed "
    "dollars would normally be much lower, so treat $2.1M as a ceiling, not as the "
    "exposure you asked about. No allowed-dollar measure is available to me, so I "
    "can't give that figure. It is subject to the same scope limit as the rate.\n"
    "\n"
    "**Cause:** The ontology shows that no authorization request was submitted for "
    "the advanced imaging notification cohort, even though this health system's "
    "contract requires prior notice. The finding is absence:NC0002, and the "
    "accountable party is HS0007 [3]. The policy (document MPD0002, section 2.1) says "
    "prior notification is required for advanced imaging procedures. It also says a "
    "claim denied with reason code CARC-197 shows that notification was not met (the "
    "policy text the tool returned is cut off at that point) [4].\n"
    "\n"
    "There's also a citation mismatch to check: the rate and dollar results reference "
    "citation:UMP0000:2.1, but the policy search returned citation:UMP0002:2.1. "
    "Someone should confirm these are the same policy before this goes further.\n"
    "\n"
    "Root cause: Health system HS0007 didn't submit the prior-notification "
    "authorization requests its contract requires for advanced imaging procedures, so "
    "those lines were denied under CARC-197 [3] [4]."
)

#: Run 4's answer with its ONE prompt disobedience removed - the repeated, uncited
#: `$2.1M` - and nothing else. `NO_UNRETRIEVED_FIGURE_CLAUSE` asks for a marker after
#: EVERY amount the model writes, so the repeat is the model's fault and not the gate's;
#: this variant is what isolates the version figure inside the real answer.
RECORDED_RUN_4_WITHOUT_THE_REPEATED_AMOUNT = RECORDED_RUN_4_PROSE.replace(
    "so treat $2.1M as a ceiling", "so treat that figure as a ceiling"
)


def test_a_metric_version_is_not_a_claim_quantity(recorded_ledger) -> None:
    """Steps 114 and 115: live run 4's refusal, on the live prose, closed.

    MEASURED at 8050940 through the runtime fixture: `REFUSE check 1: the figure '4.2'
    has no marker`, at the tokeniser's own matched position rather than by re-searching
    the text. A metric version points AT the governed definition the claim rests on, so
    it is provenance by the identical argument `_SECTION_REFERENCE` was added under, and
    check 1 has nothing to hold it to.

    The rule is `_VERSION_REFERENCE` and nothing wider; the four controls in
    `test_the_version_exclusion_still_refuses_every_claim_quantity` are what bound it.
    """
    # The anchor: run 3's answer carrying run 4's version sentence passes the WHOLE
    # gate, checks 1 to 5, and the version figure is no longer a figure at all.
    assert RUN_3_WITH_RUN_4_VERSION_SENTENCE != RECORDED_RUN_3_PROSE, "splice landed"
    assert "version 4.2" in RUN_3_WITH_RUN_4_VERSION_SENTENCE
    _runtime_pass(RUN_3_WITH_RUN_4_VERSION_SENTENCE, recorded_ledger)
    assert _unmarked_figures(RUN_3_WITH_RUN_4_VERSION_SENTENCE) == ()
    # The two cited figures are still read as figures: the exclusion took the version
    # and nothing else, measured at the tokeniser's granularity.
    assert governed_module._figures_with_markers(RUN_3_WITH_RUN_4_VERSION_SENTENCE) == (
        ("12.6%", ("[1]",)),
        ("$2.1M", ("[2]",)),
    )
    # The sentence on its own carries NO figure: the parenthesised form the model wrote
    # and the plain form, both space-separated, which no identifier-join rule reaches.
    assert governed_module._figure_tokens(RECORDED_RUN_4_VERSION_SENTENCE) == ()
    for reference in (
        "version 4.2",
        "Version 4.2",
        "VERSION 4.2",
        "(version 4.2)",
        "version  4.2",
        "version\n4.2",
    ):
        sentence = f"this is the governed definition, {reference}, today"
        assert _unmarked_figures(sentence) == (), sentence
    # The COMPACT form was already excluded, by the identifier glue and not by this
    # rule - stated here so the two reasons are not confused by a later reader.
    assert governed_module._figure_tokens("the metric is at v4.2 today") == ()

    # THE EXCLUSION IS SYNTACTIC, NOT TYPED, and this is the widening to state rather
    # than tune: it excuses ANY unsigned bare form after the word, not only a dotted
    # version number - an ISO date, an integer, a comma-grouped count and a leading-dot
    # number. MEASURED at 8050940: `_SECTION_REFERENCE` already has every one of those
    # properties for its own word, so the version rule inherits the bound rather than
    # inventing one, and `R-4`'s human acceptance of the syntactic bound covers it.
    # What keeps the cost small is the same thing: no tool output anywhere hands the
    # model a date or a count (step 117 measures that), so there is nothing in this
    # shape for a model to copy.
    for shape in ("2026-09-27", "4000", "39,903", ".5"):
        for word in ("section", "version"):
            prose = f"the metric at {word} {shape} today"
            assert governed_module._figure_tokens(prose) == (), prose
    # And the bound stops at whitespace plus the number: a joined or bracketed figure
    # after the word is still a figure, at BOTH revisions.
    for unreached, expected in (
        ("version denials:11.2 today", ("11.2",)),
        ("version rate=11.2 today", ("11.2",)),
        ("version [9.0] today", ("9.0",)),
    ):
        assert _unmarked_figures(unreached) == expected, unreached


def test_the_version_exclusion_still_refuses_every_claim_quantity(
    recorded_ledger,
) -> None:
    """Step 116's FOUR negative controls, each asserted on its own.

    Check 1 exists so that no claim quantity escapes provenance, and the narrowness of
    this exclusion is load-bearing rather than decorative: the comment at `_FIGURE`
    states that it is NOT "a word before a number excuses the number", and that a
    percentage or a currency amount stays a figure whatever precedes it. One combined
    fixture would pass even if three of the four shapes were missed.
    """
    # 1. A PERCENTAGE after the word is still a figure, through the whole gate.
    percentage = "version 12.6% of lines"
    assert _unmarked_figures(percentage) == ("12.6%",)
    assert _rejection(percentage).detail == "the figure '12.6%' has no marker"

    # 2. A CURRENCY AMOUNT after the word is still a figure, in both of its written
    #    forms - the sign-prefixed one and the currency-code one.
    for money in ("version $2.1M of exposure", "version USD4.7M of exposure"):
        token = money.split()[1]
        assert _unmarked_figures(money) == (token,), money
        assert _rejection(money).detail == f"the figure '{token}' has no marker"

    # 3. A SIGNED number after the word is still a figure: a version is never signed,
    #    which is the same bound the section rule carries.
    for signed in ("version -4.2 of the metric", "version +4.2 of the metric"):
        token = signed.split()[1]
        assert _unmarked_figures(signed) == (token,), signed
        assert _rejection(signed).detail == f"the figure '{token}' has no marker"

    # 4. An ordinary UNCITED RATE elsewhere in the same prose is still refused, so the
    #    exclusion covers the version number and not the answer that carries it.
    with_an_uncited_rate = RUN_3_WITH_RUN_4_VERSION_SENTENCE.replace(
        "The root-cause evidence below",
        "An uncited 9.4 rate sits here. The root-cause evidence below",
    )
    assert with_an_uncited_rate != RUN_3_WITH_RUN_4_VERSION_SENTENCE
    assert _unmarked_figures(with_an_uncited_rate) == ("9.4",)
    uncited = _runtime_rejection(with_an_uncited_rate, recorded_ledger)
    assert (uncited.check, uncited.detail) == (
        1,
        "the figure '9.4' has no marker",
    )

    # A word that merely CONTAINS or ends in "version" is not the word, which is the
    # `[-\w]` look-behind the sibling rule carries.
    for glued in ("subversion 4.2", "cross-version 4.2", "conversion 4.2"):
        assert _unmarked_figures(f"the {glued} of the metric") == ("4.2",), glued

    # Each control is refused at check 1 itself, not at a later check.
    for prose in (
        percentage,
        "version $2.1M of exposure",
        "version -4.2 of the metric",
        "the subversion 4.2 of the metric",
    ):
        assert _rejection(prose).check == 1, prose


def test_both_provenance_rules_are_read_at_one_site(recorded_ledger) -> None:
    """Step 115's structural half: ONE exclusion site, not one per rule.

    The two rules say the same thing and must stay one decision. Asserted over the AST
    rather than over the source text, because a comment may legitimately NAME a rule and
    a string count cannot tell a mention from a reading: every LOAD of either regex in
    the whole module lies inside the `_PROVENANCE_REFERENCES` assignment, and
    `_figure_tokens` loads that tuple exactly once. Behaviour alone could not tell a
    single `any` over a derived tuple from two copied conditions that happen to agree.
    """
    module = ast.parse(GOVERNED.read_text(encoding="utf-8"))
    assert governed_module._PROVENANCE_REFERENCES == (
        governed_module._SECTION_REFERENCE,
        governed_module._VERSION_REFERENCE,
    )
    tuple_span = _assignment_line_span(module, "_PROVENANCE_REFERENCES")
    loads = [
        node
        for node in ast.walk(module)
        if isinstance(node, ast.Name)
        and isinstance(node.ctx, ast.Load)
        and node.id in ("_SECTION_REFERENCE", "_VERSION_REFERENCE")
    ]
    assert sorted(node.id for node in loads) == [
        "_SECTION_REFERENCE",
        "_VERSION_REFERENCE",
    ], "each regex is READ exactly once, and only to build the tuple"
    for node in loads:
        assert tuple_span[0] <= node.lineno <= tuple_span[1], (node.id, node.lineno)
    tokeniser = next(
        node
        for node in module.body
        if isinstance(node, ast.FunctionDef) and node.name == "_figure_tokens"
    )
    tuple_loads = [
        node
        for node in ast.walk(tokeniser)
        if isinstance(node, ast.Name) and node.id == "_PROVENANCE_REFERENCES"
    ]
    assert len(tuple_loads) == 1, "one exclusion site, not one per rule"
    # Non-vacuity: both rules reach the tokeniser, measured on one subject each.
    assert governed_module._figure_tokens("the policy, section 2.1 of MPD0002") == ()
    assert governed_module._figure_tokens("the metric at version 4.2 today") == ()


def _assignment_line_span(module: ast.Module, name: str) -> tuple[int, int]:
    """The first and last line of the top-level assignment to `name`."""
    for node in module.body:
        targets = (
            [node.target]
            if isinstance(node, ast.AnnAssign)
            else getattr(node, "targets", [])
        )
        if any(isinstance(t, ast.Name) and t.id == name for t in targets):
            assert node.end_lineno is not None
            return (node.lineno, node.end_lineno)
    raise AssertionError(f"no top-level assignment to {name}")


def test_the_tools_write_the_version_in_exactly_the_form_the_rule_covers(world) -> None:
    """Step 115's measurement: why `version` and NOT `v.`, `rev` or `revision`.

    The rule covers one word because one word is what the PROMPT puts in front of the
    model. Both tool-result sites that carry a metric version write it space-separated
    after the whole word `version`, which is precisely the form no identifier-join rule
    reaches - and the form run 4's model copied. The wider spellings are left out
    because no tool output contains them, so excusing them would excuse bare numbers the
    prompt never showed the model.
    """
    from meaninggate.semantic_layer.terms import (
        GOVERNED_METRIC,
        GOVERNED_METRIC_VERSION,
        TimeAnchor,
    )

    record = world.executor.compute(
        GOVERNED_METRIC, GOVERNED_METRIC_VERSION, time_anchor=TimeAnchor.SERVICE_DATE
    )
    result, _ = governed_module._render_metric("[1]", record)
    listing = "\n".join(
        governed_module._render_descriptor(descriptor)
        for descriptor in world.registry.list_descriptors()
    )
    assert f"version {GOVERNED_METRIC_VERSION}" in result, result
    assert f"(version {GOVERNED_METRIC_VERSION})" in listing, listing
    # The spellings deliberately NOT covered appear in no tool output at all.
    for spelling in ("v. ", "rev ", "revision ", "versions "):
        assert spelling not in result.lower(), spelling
        assert spelling not in listing.lower(), spelling
    # And each of them still leaves its number a figure, so the omission is asserted
    # rather than only stated.
    for spelling in ("v.", "rev", "revision", "versions"):
        prose = f"the metric {spelling} 4.2 today"
        assert _unmarked_figures(prose) == ("4.2",), prose


def test_the_prompt_mismatch_audit_after_the_listing_names_its_metrics(world) -> None:
    """Step 117's audit, re-run at gate revision 8: BOTH of its two findings are closed.

    THE DERIVATION, not a list of past failures. `NO_UNRETRIEVED_FIGURE_CLAUSE` asks for
    a marker after every number, percentage, amount or date that is a PRESENTED FIGURE
    copied from a tool result; `_IDENTIFIER_GUIDANCE` says codes and identifiers are not
    figures and are written "joined to their prefix". So the tokeniser is aligned with
    the prompt exactly where the numeric things the tools hand the model are either
    presented figures or joined to a prefix. Running the tokeniser over the real tool
    results is what finds where it is not.

    1. `list_metrics` used to describe metrics by ORDINAL - "smaller than definition
       1's" and "SHARES ITS DENOMINATOR with definition 5" - so a model paraphrasing the
       listing wrote a bare number the prompt had handed it and check 1 refused it. This
       was the likelier of the two to be hit, because the listing is what the model
       reads before its first query. **CLOSED AT SOURCE in gate revision 8, step 132**:
       the three `numerator_description` strings NAME their neighbour instead of
       numbering it, so the listing hands the model no figure at all. It waited for the
       human because the listing is inside the prompt `CANONICAL_GOVERNED_PROMPT_SHA256`
       pins; the re-pin is authorised and justified at that constant. The tokeniser
       gained nothing, which the controls below assert.
    2. `search_policy`'s quoted span used to write "CARC 197", SPACE-separated, while
       `_IDENTIFIER_GUIDANCE` tells the model identifiers come "joined to their prefix".
       A model quoting the policy verbatim - which is what a citation is for - wrote a
       bare `197` and was refused. Both recorded answers wrote `CARC-197` and escaped it
       by luck. **CLOSED AT SOURCE in gate revision 7, step 124**: the generated policy
       body now joins the code to its prefix, so the span hands the model no figure at
       all. The tokeniser gained nothing, which the controls below assert.
    """
    from meaninggate.harnesses.governed_terms import GovernedCohort, GovernedPolicyTopic
    from meaninggate.ontology.terms import (
        CohortIdentifier,
        ExpectedRelation,
        PolicyIdentifier,
    )
    from meaninggate.ontology.traversal import AbsenceQuery, PolicySubject
    from meaninggate.semantic_layer.terms import (
        GOVERNED_METRIC,
        GOVERNED_METRIC_VERSION,
        MetricVersion,
        TimeAnchor,
    )
    from tests.harnesses._support import ABSENCE_CALL, POLICY_CALL

    listing = "\n".join(
        governed_module._render_descriptor(descriptor)
        for descriptor in world.registry.list_descriptors()
    )
    citation = world.traversal.resolve_policy_citation(
        PolicySubject(
            PolicyIdentifier(
                world.bindings.policy_identifier(
                    GovernedPolicyTopic(POLICY_CALL["topic"])
                )
            ),
            None,
        )
    )
    policy_result = (
        f"policy citation {citation.policy_citation_identifier}: document "
        f"{citation.medical_policy_document_identifier}, section "
        f'{citation.section_identifier}; quoted: "{citation.quoted_span}"'
    )

    def tokens(text: str) -> tuple[str, ...]:
        return tuple(text[s:e] for s, e in governed_module._figure_tokens(text))

    # 1. CLOSED AT SOURCE (step 132). Every version in the listing was always excused;
    #    the three ORDINALS never were, and they are gone from the text itself.
    assert f"(version {GOVERNED_METRIC_VERSION})" in listing
    assert "definition 1's" not in listing, "the ordinal is gone from the listing"
    assert "definition 5" not in listing
    assert "that of naive_header_with_front_end_rejections" in listing
    assert "SHARES ITS DENOMINATOR with first_pass_line_denial_rate" in listing
    assert "this and first_pass_line_denial_rate" in listing
    assert tokens(listing) == (), "mismatch 1 is closed at source"
    # THE REPAIR IS AT SOURCE, NOT AN EIGHTH EXCLUSION: the ordinal spelling is still a
    # figure, so nothing was added to the tokeniser to achieve the line above.
    assert _unmarked_figures("it is smaller than definition 1's denominator") == ("1",)
    assert _unmarked_figures("SHARES ITS DENOMINATOR with definition 5") == ("5",)

    # 2. CLOSED AT SOURCE (step 124). The policy's quoted span now joins the reason code
    #    to its prefix, exactly as `_IDENTIFIER_GUIDANCE` says the tools do, so the span
    #    hands the model NO figure at all. Measured on the real traversal result.
    assert "CARC-197" in policy_result, "joined to its prefix in the quoted span"
    assert "CARC 197" not in policy_result, "the space-separated spelling is gone"
    assert tokens(policy_result) == (), "mismatch 2 is closed at source"
    assert _unmarked_figures('quoted: "adjudicated under CARC-197 indicates"') == ()
    # THE REPAIR IS AT SOURCE, NOT A SEVENTH EXCLUSION: the space-separated spelling is
    # still a figure, so nothing was added to the tokeniser to achieve the line above.
    assert _unmarked_figures('quoted: "adjudicated under CARC 197 indicates"') == (
        "197",
    )
    assert governed_module._figure_tokens("adjudicated under CARC-197") == ()

    # NOTHING ELSE the four tool results hand the model is refusable: the `query_metric`
    # text's only remaining token is the presented figure itself, and the graph result
    # carries none at all.
    for metric, version in (
        (GOVERNED_METRIC, GOVERNED_METRIC_VERSION),
        (MetricName.DOLLARS_AT_RISK, MetricVersion("1.0")),
    ):
        record = world.executor.compute(
            metric, version, time_anchor=TimeAnchor.SERVICE_DATE
        )
        text, presented = governed_module._render_metric("[1]", record)
        assert presented is not None
        assert tokens(text) == (presented,), (metric, text)
    finding = world.traversal.conclude_from_absence(
        AbsenceQuery(
            ExpectedRelation.AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER,
            CohortIdentifier(
                world.bindings.cohort_identifier(GovernedCohort(ABSENCE_CALL["cohort"]))
            ),
        )
    )
    assert finding is not None
    graph_result = (
        f"absence finding {finding.absence_finding_identifier}: {finding.conclusion}; "
        f"accountable party {finding.accountable_party}; graph path "
        f"{finding.graph_path_identifier}"
    )
    assert tokens(graph_result) == ()
    # And the prompt's own example figure is shown WITH its marker, so the prompt does
    # not contradict itself in the one place it writes a figure.
    assert tokens(governed_module.GOVERNED_CONSTRAINTS) == ("11.2%",)
    assert "11.2% [1]" in governed_module.GOVERNED_CONSTRAINTS


def test_the_recorded_run_4_answer_is_pinned(recorded_ledger) -> None:
    """Step 120, AMENDED BY STEP 142 (gate revision 9): run 4's answer is now ACCEPTED.

    THE PIN IS FLIPPED, AND DELIBERATELY NOT QUIETLY. As written at step 120 this test
    asserted a REFUSAL, and its two assertions were::

        assert _unmarked_figures(RECORDED_RUN_4_PROSE) == ("$2.1M",)
        rejected = _runtime_rejection(RECORDED_RUN_4_PROSE, recorded_ledger)
        assert (rejected.check, rejected.detail) == (
            1, "the figure '$2.1M' has no marker"
        )

    They are replaced by acceptance of the whole answer. That pin was HONEST when it
    was written: run 4's second unmarked figure is a repeated, uncited `$2.1M`, and
    clause A's literal text - "every number, percentage, amount or date you write must
    be ... followed immediately by that result's marker" - plainly forbids it, so step
    120 judged it the model disobeying rather than the gate overreaching, and refused to
    repair it. What changed is the JUDGEMENT of its subject, not the measurement: live
    run 5 wrote the same shape, and two consecutive runs of the same model repeating a
    figure it had just cited is evidence about what clause A's INTENT asks for. Gate
    revision 9 excuses a back-reference, so run 4's remaining refusal is gone with it.

    The variant below stays, because it is still what isolates the version figure inside
    the real answer, and it now proves the opposite of what it proved at step 120: the
    answer passes WITH the repeat as well as without it.
    """
    # The repeat is a SECOND occurrence of a figure the answer already cited, which is
    # exactly what revision 9 excuses - so nothing in run 4's answer is now uncited.
    assert RECORDED_RUN_4_PROSE.count("$2.1M") == 2
    assert "$2.1M [2]" in RECORDED_RUN_4_PROSE
    assert _unmarked_figures(RECORDED_RUN_4_PROSE) == (), (
        "the version figure was excused at revision 6; the repeat is excused now"
    )
    accepted = _runtime_pass(RECORDED_RUN_4_PROSE, recorded_ledger)
    assert accepted.prose == RECORDED_RUN_4_PROSE
    assert len(accepted.reference_block_entries) == 4
    # The repeat is unmarked and excused, not marked: the acceptance rests on the rule.
    assert governed_module._figures_with_markers(RECORDED_RUN_4_PROSE)[-2:] == (
        ("$2.1M", ("[2]",)),
        ("$2.1M", ()),
    )
    # With that one repeat removed and nothing else changed, the whole answer still
    # passes all five checks - which is what proved the version figure was the gate's
    # fault at revision 6 and keeps the isolation of that finding readable here.
    assert RECORDED_RUN_4_WITHOUT_THE_REPEATED_AMOUNT.count("$2.1M") == 1, (
        "exactly one amount, and it is the cited one"
    )
    assert _unmarked_figures(RECORDED_RUN_4_WITHOUT_THE_REPEATED_AMOUNT) == ()
    answer = _runtime_pass(RECORDED_RUN_4_WITHOUT_THE_REPEATED_AMOUNT, recorded_ledger)
    assert answer.prose == RECORDED_RUN_4_WITHOUT_THE_REPEATED_AMOUNT
    assert len(answer.reference_block_entries) == 4
    # Check 5 on the real answer: both marked figures are byte-identical to the strings
    # the tools presented, so no relaxation was needed for run 4 either.
    for token, markers in governed_module._figures_with_markers(
        RECORDED_RUN_4_WITHOUT_THE_REPEATED_AMOUNT
    ):
        for marker in markers:
            assert recorded_ledger[marker].presented_figure == token, (token, marker)


def test_every_gate_revision_6_control_still_holds(recorded_ledger, world) -> None:
    """Step 118: this revision's controls AND every earlier one, re-RUN by name.

    The sixth revision changed check 1's TOKENISER, which is the input to check 1's
    marker rule and, through the figure tokens, to check 5's exact-presentation rule. So
    every earlier check-1 control's subject moved under it, and the check-4 families are
    re-run too because they are validated through the whole gate, where check 1 runs
    first and would mask any check-4 outcome if it moved.
    """
    # This revision's own controls.
    test_a_metric_version_is_not_a_claim_quantity(recorded_ledger)
    test_the_version_exclusion_still_refuses_every_claim_quantity(recorded_ledger)
    test_both_provenance_rules_are_read_at_one_site(recorded_ledger)
    test_the_tools_write_the_version_in_exactly_the_form_the_rule_covers(world)
    test_the_prompt_mismatch_audit_after_the_listing_names_its_metrics(world)
    test_the_recorded_run_4_answer_is_pinned(recorded_ledger)
    # Loop-back 2's check-1 families: the section rule, the magnitude-suffix and
    # emphasis relaxations, and every one of their negative controls.
    test_a_document_section_reference_is_not_a_claim_quantity()
    test_the_section_exclusion_still_refuses_every_claim_quantity()
    test_a_magnitude_suffix_or_trailing_punctuation_never_hides_a_marker()
    test_the_relaxed_marker_span_still_refuses_an_uncited_figure()
    test_markdown_emphasis_around_a_figure_never_hides_its_marker(recorded_ledger)
    test_the_emphasis_relaxation_still_refuses_an_uncited_figure(recorded_ledger)
    # Check 5 against both recorded answers, and run 3's answer through all five checks.
    test_the_recorded_answers_quote_their_presented_figures_exactly(recorded_ledger)
    test_the_recorded_live_answers_pass_the_whole_gate(recorded_ledger)
    # Control 5 over all five abbreviations, and step 101's mentions-only refusal.
    test_no_permitted_abbreviation_can_hide_the_label(recorded_ledger)
    test_a_mention_with_no_claim_behind_it_is_still_refused(recorded_ledger)
    # The check-4 families from gate revisions 4 and 5, which reach revisions 1, 2
    # and 3 through their own last lines.
    test_every_gate_revision_5_control_still_holds(recorded_ledger)


def test_the_generated_policy_joins_its_reason_code_to_its_prefix(world) -> None:
    """Step 124 and step 128: row 30 closed AT SOURCE, and the tokeniser gained nothing.

    `search_policy` lifts its quoted span verbatim out of the generated medical policy
    document's body, so the body's spelling of the reason code is what the model is
    invited to quote. Written `CARC 197` it handed the model a bare `197` that check 1
    refused for having no marker - the prompt's identifier guidance asking for one thing
    ("joined to their prefix, for example CARC-197") and the gate enforcing another.

    SIX GATE REVISIONS ADDED EXCLUSIONS TO THE TOKENISER. THIS ONE DOES NOT. The figure
    is removed where it is created, and the four assertions below are what distinguish
    that from a seventh excuse:

    1. the generated body carries the joined spelling and not the separated one;
    2. the real traversal's quoted span therefore yields NO figure token;
    3. the SEPARATED spelling is still a figure, so nothing in `_figure_tokens` learned
       to forgive it - had an exclusion been added, this assertion would fail;
    4. `_PROVENANCE_REFERENCES` still holds exactly the two rules gate revisions 2 and 6
       put there, asserted by identity rather than by length.
    """
    from meaninggate.harnesses.governed_terms import GovernedPolicyTopic
    from meaninggate.ontology.terms import PolicyIdentifier
    from meaninggate.ontology.traversal import PolicySubject
    from tests.harnesses._support import POLICY_CALL

    bodies = [d.body_text for d in world.world.medical_policy_documents]
    assert bodies, "non-vacuity: the generated world carries policy documents"
    for body in bodies:
        assert "CARC-197" in body, body
        assert "CARC 197" not in body, body

    citation = world.traversal.resolve_policy_citation(
        PolicySubject(
            PolicyIdentifier(
                world.bindings.policy_identifier(
                    GovernedPolicyTopic(POLICY_CALL["topic"])
                )
            ),
            None,
        )
    )
    span = citation.quoted_span
    assert "CARC-197" in span, span
    assert any(span in body for body in bodies), "the span is lifted, not composed"
    # A model quoting the citation verbatim - which is what a citation is for - now
    # writes no bare figure, so check 1 has nothing to refuse it for.
    assert governed_module._figure_tokens(span) == ()
    assert _unmarked_figures(f'quoted: "{span}"') == ()

    # NO SEVENTH EXCLUSION. The separated spelling keeps its figure, and the two
    # provenance rules are the ones revisions 2 and 6 added - nothing more.
    assert _unmarked_figures("adjudicated under CARC 197 indicates") == ("197",)
    assert governed_module._PROVENANCE_REFERENCES == (
        governed_module._SECTION_REFERENCE,
        governed_module._VERSION_REFERENCE,
    ), "the repair is at source; the tokeniser is unchanged"


def test_the_listing_names_its_metrics_inside_the_repinned_prompt(
    world, tmp_path
) -> None:
    """Step 132 landed, and this is what the re-pin bought - measured, not reported.

    Row 29's honest repair is to name the metric instead of its ordinal in the
    definition text. That text is rendered into the `list_metrics` tool result, and the
    canonical conversation `CANONICAL_GOVERNED_PROMPT_SHA256` pins ENDS with that result
    in it - so the repair moves the pinned prompt's bytes, which is why gate revision 7
    stopped and the human authorised the re-pin for this one change. The constant's own
    comment carries the three-part justification the R-2 precedent requires.

    What is asserted here is the PAYOFF, at the granularity the pin works at: the
    pinned prompt - the real bytes the model is sent - carries no metric ordinal, and
    the whole `list_metrics` result inside it hands check 1 nothing to refuse. That is
    strictly more than the previous version of this test asserted, which only measured
    that the ordinals were present and therefore blocked.

    Row 30 had no such obstruction, which is why step 124 landed a revision earlier:
    `search_policy` is not called in the canonical conversation, so the policy text is
    not inside the digest. Asserted here too, so the asymmetry stays a measurement.
    """
    prompt = _canonical_governed_prompt(world, tmp_path / "pinned")
    assert _sha256(prompt) == CANONICAL_GOVERNED_PROMPT_SHA256
    assert "definition 1's" not in prompt, "row 29's ordinal is out of the real prompt"
    assert "definition 5" not in prompt
    assert "that of naive_header_with_front_end_rejections" in prompt
    assert "SHARES ITS DENOMINATOR with first_pass_line_denial_rate" in prompt
    # The listing AS THE MODEL RECEIVES IT - lifted out of the pinned prompt, not
    # re-rendered - now yields no unmarked figure, so check 1 has nothing to refuse a
    # paraphrase of it for. The versions in it are excused by `_VERSION_REFERENCE`.
    listing_in_prompt = "\n".join(
        line for line in prompt.split("\n") if line.startswith("- ")
    )
    assert listing_in_prompt.count("\n") == 6, listing_in_prompt  # all seven metrics
    assert "(version 4.2)" in listing_in_prompt
    assert _unmarked_figures(listing_in_prompt) == ()
    # NO EIGHTH EXCLUSION: the ordinal spelling is still a figure, so the line above was
    # earned at source and not by teaching the tokeniser to forgive a bare number.
    assert _unmarked_figures("it is smaller than definition 1's denominator") == ("1",)
    assert governed_module._PROVENANCE_REFERENCES == (
        governed_module._SECTION_REFERENCE,
        governed_module._VERSION_REFERENCE,
    ), "the repair is at source; the tokeniser is unchanged"
    # Row 30's text is NOT in the prompt: the canonical conversation never calls
    # `search_policy`, so no quoted policy span reaches the pinned prompt. (`CARC-197`
    # does appear in it - as `_IDENTIFIER_GUIDANCE`'s own example, which is the form
    # step 124 adopted.)
    assert "Section 2.1: prior notification" not in prompt
    assert "quoted:" not in prompt
    assert "CARC-197" in prompt, "the prompt's own example of a prefix-joined code"


def test_every_gate_revision_7_control_still_holds(recorded_ledger, world) -> None:
    """Step 128: revision 7's controls AND every earlier one, re-RUN by name.

    The seventh revision changed no check and no tokeniser rule - it changed the TEXT a
    tool result hands the model. That still moves check 1's input, so every earlier
    check-1 control's subject is re-run through revision 6's aggregator, which reaches
    revisions 1-5 through its own last line.
    """
    test_the_generated_policy_joins_its_reason_code_to_its_prefix(world)
    test_the_prompt_mismatch_audit_after_the_listing_names_its_metrics(world)
    test_every_gate_revision_6_control_still_holds(recorded_ledger, world)


def test_every_gate_revision_8_control_still_holds(
    recorded_ledger, world, tmp_path
) -> None:
    """Step 137: revision 8's controls AND every earlier one, re-RUN by name.

    The eighth revision changed no check and no tokeniser rule either - it changed the
    TEXT the `list_metrics` result hands the model, and re-pinned the prompt digest that
    text sits inside. Both facts are controls, so both are re-run here, and revision 7's
    aggregator reaches revisions 1-6 through its own last line.
    """
    test_the_listing_names_its_metrics_inside_the_repinned_prompt(world, tmp_path)
    test_the_prompt_mismatch_audit_after_the_listing_names_its_metrics(world)
    test_every_gate_revision_7_control_still_holds(recorded_ledger, world)


# --- gate revision 9, Request Changes 2026-10-16 (steps 139-147): a back-reference ----
#
# THE SIXTH INSTANCE OF ONE DEFECT CLASS, and the one that took two live runs to be
# admitted as an instance at all. Live run 5 reached stage 4 and was refused by check 1
# on `$2.1M` - a figure the same answer had cited WITH its marker one sentence earlier.
# Live run 4 did exactly the same thing, and step 120 pinned it as the model disobeying
# the prompt, because clause A's LITERAL text does ask for a marker after every amount.
#
# WHY THE READING CHANGED. Two consecutive live runs of the same model writing the same
# shape is evidence about what the English means, not about one run's luck. A human
# reader calls "That $2.1M is billed (charged) dollars" a reference to the figure just
# cited, not a new quantity claim. So the check was enforcing something the prompt's
# INTENT does not require, which is the class exactly - and the repair is exact and
# mechanical rather than a lexical judgement of the kind that defeated R-11 and step 92:
# byte-identity against a figure already cited EARLIER in the same answer.

#: The second sentence of run 5's opening paragraph, verbatim from the recorded output
#: at `construction/build-and-test/evidence/live-run-5-raw.txt`, reflowed out of the
#: composer's display wrap - the indentation in that record is presentation and not part
#: of the model's prose. This is the sentence the fifth live run was refused on.
RECORDED_RUN_5_BACK_REFERENCE_SENTENCE = (
    "That $2.1M is billed (charged) dollars, not the allowed dollars you asked about."
)

#: THE FAILING-FIRST SUBJECT (step 139). Run 3's answer with run 5's back-reference
#: sentence in the place run 5 wrote it: directly after a cited `$2.1M [2]`, as the
#: second sentence of the cost paragraph. Run 3's answer passes the whole gate, so the
#: splice changes exactly ONE thing and the refusal it produces is attributable to the
#: uncited repeat alone. The sentence pair it forms - `... $2.1M [2]. That $2.1M is
#: billed (charged) dollars ...` - is run 5's own, which is what makes this a runtime
#: fixture over live prose rather than a shape invented to exercise the rule.
RUN_3_WITH_RUN_5_BACK_REFERENCE = RECORDED_RUN_3_PROSE.replace(
    "However, this is the **charged** amount on those lines, not the "
    "allowed-dollar exposure you asked for.",
    RECORDED_RUN_5_BACK_REFERENCE_SENTENCE,
)


def test_a_back_reference_to_an_already_cited_figure_is_not_a_new_claim(
    recorded_ledger,
) -> None:
    """Steps 139 and 140: live run 5's refusal, on the live prose, closed.

    Failing-first at `6bb9d5d`: `GovernedAnswerRejected(1, "the figure '$2.1M' has no
    marker")`, the live run's own message. The repeat carries no marker and the answer
    had already cited that exact string one sentence earlier, so it asserts no quantity
    check 5 has not already verified against the tool's presented string.
    """
    # The splice changed exactly one sentence, and it is run 5's.
    assert RUN_3_WITH_RUN_5_BACK_REFERENCE != RECORDED_RUN_3_PROSE
    assert RECORDED_RUN_5_BACK_REFERENCE_SENTENCE in RUN_3_WITH_RUN_5_BACK_REFERENCE
    assert "$2.1M [2]. " + RECORDED_RUN_5_BACK_REFERENCE_SENTENCE in (
        RUN_3_WITH_RUN_5_BACK_REFERENCE
    ), "the cited first mention and the back-reference, in run 5's order"
    assert RUN_3_WITH_RUN_5_BACK_REFERENCE.count("$2.1M") == 2
    # The repeat is UNMARKED - the excusal is what accepts it, not a marker it has.
    assert governed_module._figures_with_markers(RUN_3_WITH_RUN_5_BACK_REFERENCE) == (
        ("12.6%", ("[1]",)),
        ("$2.1M", ("[2]",)),
        ("$2.1M", ()),
    ), "the ordered entries the rule reads: the cited mention precedes the repeat"
    # And the whole answer passes all five checks, assembled the way the harness does.
    # The gate call comes FIRST so that the failing-first output is the gate's own
    # refusal rather than the proxy helper's.
    answer = _runtime_pass(RUN_3_WITH_RUN_5_BACK_REFERENCE, recorded_ledger)
    assert answer.prose == RUN_3_WITH_RUN_5_BACK_REFERENCE
    assert len(answer.reference_block_entries) == 4
    assert _unmarked_figures(RUN_3_WITH_RUN_5_BACK_REFERENCE) == ()


def test_a_figures_first_occurrence_must_still_carry_its_marker(
    recorded_ledger,
) -> None:
    """Step 141 control 1, THE ONE THAT MATTERS: the excusal runs FORWARD ONLY.

    A back-reference cannot precede the thing it refers to. Without this, the rule would
    let an uncited claim be laundered by citing the same string afterwards - write the
    number first, cite it later, and check 1 would wave the first one through. The
    forward-only reading is what makes the excusal a back-reference rule rather than
    "a figure may go uncited".
    """
    laundered = RECORDED_RUN_3_PROSE.replace(
        "Denied first-pass lines account for $2.1M [2]. However, this is the "
        "**charged** amount on those lines, not the allowed-dollar exposure you asked "
        "for.",
        "Denied first-pass lines account for $2.1M. The charged amount on those lines "
        "is $2.1M [2], not the allowed-dollar exposure you asked for.",
    )
    assert laundered != RECORDED_RUN_3_PROSE
    assert laundered.count("$2.1M") == 2 and "$2.1M [2]" in laundered
    assert governed_module._figures_with_markers(laundered) == (
        ("12.6%", ("[1]",)),
        ("$2.1M", ()),
        ("$2.1M", ("[2]",)),
    ), "the uncited occurrence comes FIRST, which is the whole difference"
    assert _unmarked_figures(laundered) == ("$2.1M",)
    rejected = _runtime_rejection(laundered, recorded_ledger)
    assert (rejected.check, rejected.detail) == (
        1,
        "the figure '$2.1M' has no marker",
    ), "citing it afterwards does not excuse writing it uncited first"


def test_a_figure_cited_nowhere_in_the_answer_is_still_refused(
    recorded_ledger,
) -> None:
    """Step 141 control 2: the excusal needs an EARLIER CITED occurrence, not any.

    Two occurrences of the same figure, neither cited, is the shape clause A exists for:
    nothing in the answer resolves that quantity to a tool result, and check 1 refuses
    the first of them.
    """
    never_cited = RECORDED_RUN_3_PROSE.replace(
        "Denied first-pass lines account for $2.1M [2]. However, this is the "
        "**charged** amount on those lines, not the allowed-dollar exposure you asked "
        "for.",
        "Denied first-pass lines account for $2.1M. "
        + RECORDED_RUN_5_BACK_REFERENCE_SENTENCE,
    )
    assert never_cited.count("$2.1M") == 2 and "$2.1M [2]" not in never_cited
    assert _unmarked_figures(never_cited) == ("$2.1M", "$2.1M"), (
        "both occurrences are refusable; neither can excuse the other"
    )
    rejected = _runtime_rejection(never_cited, recorded_ledger)
    assert (rejected.check, rejected.detail) == (
        1,
        "the figure '$2.1M' has no marker",
    )


def test_a_figure_that_is_not_byte_identical_is_not_excused(recorded_ledger) -> None:
    """Step 141 control 3: BYTE-identity, not resemblance.

    `$2.1M [2] ... $2.2M` is a DIFFERENT quantity, and nothing in the answer has
    verified it. One character apart from an excused repeat is still a new claim, which
    is what keeps this rule exact rather than a lexical judgement.

    Each substitute differs from `$2.1M` by one character in a different position -
    digit, magnitude suffix, scale - and none of them is a SUBSTRING of it, so the
    occurrence counted below is the substituted one and nothing else.
    """
    for altered in ("$2.2M", "$3.1M", "$2.1B", "$21M"):
        prose = RECORDED_RUN_3_PROSE.replace(
            "However, this is the **charged** amount on those lines, not the "
            "allowed-dollar exposure you asked for.",
            RECORDED_RUN_5_BACK_REFERENCE_SENTENCE.replace("$2.1M", altered),
        )
        assert prose.count(altered) == 1, altered
        assert "$2.1M [2]" in prose, altered
        assert _unmarked_figures(prose) == (altered,), altered
        rejected = _runtime_rejection(prose, recorded_ledger)
        assert (rejected.check, rejected.detail) == (
            1,
            f"the figure {altered!r} has no marker",
        ), altered


def test_check_5_still_holds_the_cited_occurrence_to_its_presented_string(
    recorded_ledger,
) -> None:
    """Step 141 control 4: a correct first mention cannot launder a misquoted repeat.

    Both halves are asserted, because the excusal sits between them. A MISQUOTED repeat
    is not byte-identical to the cited mention, so check 1 refuses it (control 3's rule,
    measured here on a reformatting rather than on a different amount). A misquoted
    repeat that DOES carry a marker reaches check 5, which holds it to the string its
    tool presented - unchanged by this revision. And an excused repeat is still held to
    `presented_anywhere` by check 5's second half, so the excusal never admits a string
    no governed tool produced.
    """
    assert MONEY_PRESENTED == "$2.1M", "the string the tool presented"
    # 1. A misquoted, UNCITED repeat: not byte-identical, so check 1 refuses it.
    reformatted = RECORDED_RUN_3_PROSE.replace(
        "However, this is the **charged** amount on those lines, not the "
        "allowed-dollar exposure you asked for.",
        RECORDED_RUN_5_BACK_REFERENCE_SENTENCE.replace("$2.1M", "$2,100,000"),
    )
    assert "$2.1M [2]" in reformatted
    first = _runtime_rejection(reformatted, recorded_ledger)
    assert (first.check, first.detail) == (
        1,
        "the figure '$2,100,000' has no marker",
    )
    # 2. The same misquotation CITED: it reaches check 5, which refuses it on the
    #    presented string. The correct first mention does not help it.
    cited_misquote = RECORDED_RUN_3_PROSE.replace(
        "However, this is the **charged** amount on those lines, not the "
        "allowed-dollar exposure you asked for.",
        RECORDED_RUN_5_BACK_REFERENCE_SENTENCE.replace("$2.1M", "$2,100,000 [2]"),
    )
    assert _unmarked_figures(cited_misquote) == ()
    second = _runtime_rejection(cited_misquote, recorded_ledger)
    assert (second.check, second.detail) == (
        5,
        "the figure '$2,100,000' marked [2] is not what that tool result presented "
        "('$2.1M')",
    )
    # 3. An EXCUSED repeat is still a presented string, by check 5's second half. The
    #    excusal keys on byte-identity to a cited occurrence, and check 5 held that
    #    occurrence to the tool's presentation, so the two rules cannot disagree.
    excused = RUN_3_WITH_RUN_5_BACK_REFERENCE
    presented = {
        item.presented_figure
        for item in recorded_ledger.values()
        if item.presented_figure is not None
    }
    assert presented == {"12.6%", "$2.1M"}
    for token, markers in governed_module._figures_with_markers(excused):
        if not markers:
            assert token in presented, token
    _runtime_pass(excused, recorded_ledger)


def test_check_1s_rule_has_exactly_one_implementation() -> None:
    """Step 140's structural half: ONE site reads the back-reference rule.

    Asserted over the AST rather than over behaviour, because two copied conditions that
    happen to agree today are indistinguishable from one shared decision by test alone,
    and this module's own `_unmarked_figures` is the proxy roughly forty assertions read
    for what check 1 refuses. `validate_governed_answer` calls `_uncited_figures` and
    iterates nothing else for check 1; the test helper calls it and derives nothing.
    """
    module = ast.parse(GOVERNED.read_text(encoding="utf-8"))
    validator = next(
        node
        for node in module.body
        if isinstance(node, ast.FunctionDef) and node.name == "validate_governed_answer"
    )
    calls = [
        node
        for node in ast.walk(validator)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "_uncited_figures"
    ]
    assert len(calls) == 1, "check 1 reads the rule once, from one place"
    # NO SECOND TRAVERSAL was introduced to find the earlier occurrence: the rule takes
    # the ENTRIES, and the validator hands it the single tuple it already built for
    # check 5. So `_figures_with_markers` is called exactly once in the whole validator,
    # and not at all inside the rule.
    assert [argument.id for argument in calls[0].args if isinstance(argument, ast.Name)]
    assert isinstance(calls[0].args[0], ast.Name)
    assert calls[0].args[0].id == "figures", "the tuple built once, above"
    rule = next(
        node
        for node in module.body
        if isinstance(node, ast.FunctionDef) and node.name == "_uncited_figures"
    )
    for scope, expected in ((validator, 1), (rule, 0)):
        traversals = [
            node
            for node in ast.walk(scope)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "_figures_with_markers"
        ]
        assert len(traversals) == expected, (scope.name, len(traversals))
    # And this module's proxy helper DELEGATES: its body is one return of that call.
    helper = next(
        node
        for node in ast.parse(Path(__file__).read_text(encoding="utf-8")).body
        if isinstance(node, ast.FunctionDef) and node.name == "_unmarked_figures"
    )
    statements = [
        node for node in helper.body if not isinstance(node, ast.Expr)
    ]  # the docstring is an Expr
    assert len(statements) == 1 and isinstance(statements[0], ast.Return)
    returned = statements[0].value
    assert isinstance(returned, ast.Call)
    assert isinstance(returned.func, ast.Attribute)
    assert returned.func.attr == "_uncited_figures", "the helper re-derives nothing"
    assert isinstance(returned.args[0], ast.Call)
    assert isinstance(returned.args[0].func, ast.Attribute)
    assert returned.args[0].func.attr == "_figures_with_markers", (
        "the helper's one traversal is the module's own, not a re-derived rule"
    )


#: THE COMPLETE answer the governed agent wrote on live run 5 (2026-10-16,
#: `global.anthropic.claude-opus-5-5`, `MEANINGGATE_MODEL_TEMPERATURE=unset`, seed 7),
#: quoted verbatim from `construction/build-and-test/evidence/live-run-5-raw.txt` and
#: reflowed out of the composer's display wrap, exactly as runs 3 and 4 are pinned
#: (step 146). The shape that cost the fifth live run is asserted from here on.
#:
#: Its one unmarked figure is the repeated `$2.1M` of the opening paragraph, which this
#: revision excuses as a back-reference. Everything else it writes is either cited or an
#: identifier joined to its prefix - `citation:UMP0000:2.1`, `absence:NC0002`,
#: `CARC-197` - which the tokeniser already excluded.
RECORDED_RUN_5_PROSE = (
    "**The first-pass line denial rate is 12.6% [1], and the dollars at risk are "
    "$2.1M [2]. " + RECORDED_RUN_5_BACK_REFERENCE_SENTENCE + "**\n"
    "\n"
    "- **Rate:** 12.6% [1]. This comes from the governed definition, "
    "`first_pass_line_denial_rate`. It counts each billed service line once, on its "
    "first adjudication, and leaves out reversals and duplicates. Lines where the "
    "patient owes money are correctly not counted as denials.\n"
    "- **Not filtered to outpatient imaging:** I couldn't confirm that this figure is "
    "limited to outpatient imaging. The tool has no service-category filter, and the "
    "result doesn't show a scope, so treat it as the overall rate unless the semantic "
    "layer owner confirms otherwise.\n"
    "- **Cost:** $2.1M [2]. This is the `dollars_at_risk` metric, which is the charged "
    "amount on first-pass denied lines. None of the governed metrics measures allowed "
    "dollars, so I can't give you allowed-dollar exposure. Allowed dollars would "
    "normally be lower than charges.\n"
    "- **Policy citation mismatch:** The two metric results point to "
    "`citation:UMP0000:2.1`, but the policy search returned `citation:UMP0002:2.1`. "
    "Someone should check which one is right.\n"
    "- **Policy text is incomplete:** The quoted policy text is cut off, so the full "
    "meaning of a CARC-197 denial isn't confirmed by the tool output.\n"
    "\n"
    "Root cause: The ontology found that this health system's contract requires prior "
    "notice for the advanced imaging group, but no authorization request was submitted "
    "for the governed cohort (finding `absence:NC0002`, accountable party `HS0007`) "
    "[3]. Under the advanced imaging prior-notification policy, "
    "`citation:UMP0002:2.1`, these claims are denied under CARC-197 [4]."
)


#: Run 5's answer with its root cause stated in ONE sentence, as
#: `CAUSAL_CLAIM_CITATION_CLAUSE` asks - the comma join is the only edit, and it moves
#: the policy-citation marker into the labelled sentence. This is what isolates run 5's
#: SECOND prompt disobedience, exactly as `RECORDED_RUN_4_WITHOUT_THE_REPEATED_AMOUNT`
#: isolated run 4's; see `test_the_recorded_run_5_answer_is_pinned`.
RECORDED_RUN_5_WITH_ITS_CITATION_IN_THE_ROOT_CAUSE_SENTENCE = (
    RECORDED_RUN_5_PROSE.replace(
        "`HS0007`) [3]. Under the advanced",
        "`HS0007`) [3], and under the advanced",
    )
)


def test_the_recorded_run_5_answer_is_pinned(recorded_ledger) -> None:
    """Step 146: run 5's whole answer, pinned the way runs 3 and 4 are.

    CHECK 1 IS CLOSED ON IT AND CHECK 4 IS NOT, and that second half is a FINDING this
    step measured rather than a result it expected. The live run died at check 1 on the
    back-reference, so no check after it had ever seen this answer. With revision 9's
    rule, check 1 accepts it - and check 4 then refuses it, because run 5 stated its
    cause in TWO sentences and left the policy-citation marker in the second:

        Root cause: ... accountable party `HS0007`) [3]. Under the advanced imaging
        prior-notification policy, `citation:UMP0002:2.1`, these claims are denied
        under CARC-197 [4].

    `CAUSAL_CLAIM_CITATION_CLAUSE` asks the model to "state the cause in ONE sentence
    beginning 'Root cause:' and follow it with the marker of a graph finding and the
    marker of a policy citation". Run 5 wrote two. So this is the model disobeying the
    prompt, as step 120 judged run 4's repeat - and unlike that one it is NOT reclassed
    here, because the only mechanism that would accept it is letting the labelled
    sentence absorb the sentence after it, which is R-11 (`test_the_labelled_sentence_
    can_still_borrow_the_sentence_after_it`): an accepted limit whose widening is
    already measured to buy a borrowed citation at the price of a new false-rejection
    class. Phase 16 authorises no check-4 change, and attempting one here would make
    R-11 strictly worse. The refusal is pinned, not repaired.
    """
    # 1. CHECK 1, the subject of this revision: the one unmarked figure is the repeat,
    #    and the gate no longer stops on it.
    assert RECORDED_RUN_5_PROSE.count("$2.1M") == 3, "cited twice, repeated once"
    assert RECORDED_RUN_5_PROSE.count("$2.1M [2]") == 2
    assert _unmarked_figures(RECORDED_RUN_5_PROSE) == ()
    unmarked = [
        token
        for token, markers in governed_module._figures_with_markers(
            RECORDED_RUN_5_PROSE
        )
        if not markers
    ]
    assert unmarked == ["$2.1M"], "exactly one back-reference, nothing else uncited"
    # 2. CHECK 4 refuses what remains, and the detail names the missing citation.
    rejected = _runtime_rejection(RECORDED_RUN_5_PROSE, recorded_ledger)
    assert (rejected.check, rejected.detail) == (
        4,
        "the root-cause claim [3] cites no policy citation in its sentence",
    ), "the live run never reached check 4; this is where it stops now"
    assert governed_module._root_cause_sentence(RECORDED_RUN_5_PROSE) == (
        "Root cause: The ontology found that this health system's contract requires "
        "prior notice for the advanced imaging group, but no authorization request was "
        "submitted for the governed cohort (finding `absence:NC0002`, accountable "
        "party `HS0007`) [3]."
    ), "read correctly: the sentence genuinely ends there, at a real boundary"
    assert "[4]" in RECORDED_RUN_5_PROSE, "cited, but in the NEXT sentence"
    # 3. With the cause stated in one sentence as the clause asks - a comma join, and
    #    nothing else changed - the whole answer passes all five checks. That is what
    #    isolates the second disobedience and proves check 1 is no longer in the way.
    joined = RECORDED_RUN_5_WITH_ITS_CITATION_IN_THE_ROOT_CAUSE_SENTENCE
    assert joined != RECORDED_RUN_5_PROSE
    assert joined.count("$2.1M") == 3, "the back-reference is still there, untouched"
    assert _unmarked_figures(joined) == ()
    answer = _runtime_pass(joined, recorded_ledger)
    assert answer.prose == joined, "no renumbering was needed"
    assert len(answer.reference_block_entries) == 4
    assert [claim.reference_marker for claim in answer.claim_set] == [
        "[1]",
        "[2]",
        "[3]",
        "[4]",
    ]
    # 4. Check 5 on the real answer: every marked figure is byte-identical to the string
    #    its tool presented, so no relaxation was needed for run 5 either.
    for token, markers in governed_module._figures_with_markers(RECORDED_RUN_5_PROSE):
        for marker in markers:
            assert recorded_ledger[marker].presented_figure == token, (token, marker)
    # 5. Non-vacuity on the back-reference: the acceptance at check 1 is the rule's
    #    doing. Remove the repeat from the joined variant and check 1 has nothing to
    #    excuse; put it back uncited and, without the rule, check 1 would stop first.
    without = joined.replace(
        RECORDED_RUN_5_BACK_REFERENCE_SENTENCE,
        "Those are billed (charged) dollars, not the allowed dollars you asked about.",
    )
    assert without.count("$2.1M") == 2 and "$2.1M [2]" in without
    assert governed_module._figures_with_markers(without) == tuple(
        entry
        for entry in governed_module._figures_with_markers(joined)
        if entry != ("$2.1M", ())
    )
    _runtime_pass(without, recorded_ledger)


def test_the_marker_rule_audit_against_clause_a(recorded_ledger) -> None:
    """Step 143: the step-117 enumeration EXTENDED to check 1's MARKER rule.

    Step 117 audited check 1's INPUT - what the tokeniser admits as a figure - against
    what the tools hand the model. It never audited what counts as CITED. That omission
    is why the sixth instance of the defect class appeared in the marker rule: nobody
    had derived its rules from clause A either.

    CLAUSE A, in full, is the whole specification::

        Never state a figure you did not retrieve: every number, percentage, amount or
        date you write must be a presented figure copied exactly from a tool result and
        followed immediately by that result's marker, for example 11.2% [1].

    `_FOLLOWING_MARKERS` is `_MAGNITUDE_SUFFIX + _TRAILING_PUNCTUATION +
    r"(?:\\s?\\[\\d+\\])+"`, and `_uncited_figures` wraps it. Six rules, each derived
    against that clause and MEASURED here rather than argued:

    M1 THE MAGNITUDE SUFFIX - one letter of `_MONEY_MAGNITUDES`, glued, not followed by
       an identifier character. PERMISSIVE MISMATCH, CLOSED AT CHECK 5. `2.1M [2]`
       tokenises as `2.1` with the `M` in the permitted run, so check 1 accepts a figure
       that is NOT "copied exactly" - and check 5 refuses it on the presented string one
       check later. The clause is enforced; just not by check 1. Since gate revision 11
       (step 161) the letter may also be followed by a run of `_` that no identifier
       character follows - `_MAGNITUDE_SUFFIX_END`, read by the tokeniser too - so
       `2.1M_ [2]` joins `2.1M [2]` here, MEASURED as the one widening of M1, and
       check 5 still refuses it.
    M2 THE TRAILING-PUNCTUATION RUN - `[.,;:!?)'"*`_“”‘’—–]*` since gate revision 10
       (`[.,;:!?)'"*`]*` before it), unbounded. PERMISSIVE MISMATCH,
       NOT FIXED. It admits `.`, `!` and `?`, so a marker BEYOND a sentence boundary
       still cites the figure, and the run has no length bound. "Followed immediately"
       is looser here than the clause's words. The direction is permissive, it is what
       makes ordinary English punctuation work, and check 5 still holds the figure to a
       presented string, so nothing is fixed for it.
    M3 THE SINGLE-WHITESPACE BOUND - `\\s?`, at most ONE whitespace character before
       each marker. FALSE-REJECTION MISMATCH, RECORDED AND NOT FIXED (step 70b, human
       decision 2026-10-06). Clause A's own example writes one space and says nothing
       about how much is allowed, so `12.6%  [1]` with two spaces, and a marker wrapped
       onto an INDENTED continuation line, are both refused. This is the defect class's
       own direction and it stays open by an explicit decision, restated at step 143.
    M4 EMPHASIS - `_EMPHASIS_CHARACTERS` is `*` and a backtick, inside the punctuation
       run. FALSE-REJECTION MISMATCH, found by this enumeration at gate revision 9 and
       reported there: `_` was absent, so markdown's other italic form `_12.6%_ [1]`
       was refused; so were curly quotes `“12.6%” [1]`, an em dash, and a marker the
       model puts in parentheses, `12.6% ([1])`. Clause A says nothing about markup,
       and the one markup rule it does have is an example that carries none.
       CLOSED FOR THE EMPHASIS AND QUOTE CLASSES AT GATE REVISION 10 (step 153), with
       the two judgement calls RECORDED AS TAKEN. `_EMPHASIS_CHARACTERS` itself is
       unchanged; the run reads `_TRAILING_ONLY_CHARACTERS` beside it - `_`, the four
       curly quotes and the em and en dash - because the opener set reads
       `_EMPHASIS_CHARACTERS` too and `_` there reopens step 84. Still refused, as
       recorded limits: every SPACED dash and the glued hyphen (`12.6% - [1]`,
       `12.6%- [1]`), the parenthesised marker (`12.6% ([1])`), and `_$2.1M_ [2]`,
       which the tokeniser and not this run refuses - CLOSED at gate revision 11
       (step 161), at the tokeniser, and the other three still open. THE PIN FLIPPED
       HERE, stated
       rather than quietly changed - the old assertion read every one of
       `_12.6%_ [1]`, `“12.6%” [1]`, `12.6%— [1]`, `12.6% - [1]`, `12.6% ([1])` as
       `("12.6%",)`; the first three now read `()` and the last two still read
       `("12.6%",)`.
    M5 THE MARKER FORM - `(?:\\s?\\[\\d+\\])+`, one or more. NO MISMATCH: it is the
       clause's own `[1]`, and a figure resting on several results may carry several.
    M6 THE BACK-REFERENCE - new at gate revision 9, and THE ONE THING FIXED. A figure
       byte-identical to one cited EARLIER is excused. Clause A's LITERAL text asks for
       a marker after every amount, so the mismatch is with the letter and the repair is
       to the INTENT, which is this revision's whole argument. ITS OWN PERMISSIVE COST,
       stated rather than discovered later: the rule keys on the TOKEN, so a model that
       reuses a cited string for a DIFFERENT quantity - "12.6% [1]" the denial rate,
       then "12.6%" of volume - is excused too. Check 5's `presented_anywhere` keeps the
       number one a governed tool produced, but not its meaning. Narrowing it would
       require deciding what a sentence means, which is the lexical judgement that
       defeated R-11 and step 92.
    """

    def uncited(prose: str) -> tuple[str, ...]:
        return _unmarked_figures(prose)

    assert governed_module._EMPHASIS_CHARACTERS == "*`"
    assert governed_module._TRAILING_ONLY_CHARACTERS == "_“”‘’—–", "gate revision 10"
    assert governed_module._FOLLOWING_MARKERS.pattern == (
        governed_module._MAGNITUDE_SUFFIX
        + governed_module._TRAILING_PUNCTUATION
        + r"(?:\s?\[\d+\])+"
    ), "the three rules this enumeration derives, and nothing else"

    # M1. Accepted at check 1, refused at check 5 - the clause is enforced one check on.
    assert uncited("the exposure is 2.1M [2] today") == ()
    assert governed_module._figures_with_markers("2.1M [2]") == (("2.1", ("[2]",)),)
    for suffix in MAGNITUDE_SUFFIXES:
        assert uncited(f"the exposure is 2.1{suffix} [2]") == (), suffix
    misquoted = RECORDED_RUN_3_PROSE.replace("$2.1M [2]", "2.1M [2]")
    assert uncited(misquoted) == ()
    five = _runtime_rejection(misquoted, recorded_ledger)
    assert five.check == 5 and five.detail.startswith("the figure '2.1'")
    # Gate revision 11's one widening of M1, and check 5 still closes it.
    misquoted_in_emphasis = RECORDED_RUN_3_PROSE.replace("$2.1M [2]", "2.1M_ [2]")
    assert uncited(misquoted_in_emphasis) == ()
    five = _runtime_rejection(misquoted_in_emphasis, recorded_ledger)
    assert five.check == 5 and five.detail.startswith("the figure '2.1'")

    # M2. Permissive: a sentence-ending period, an unbounded run, and a marker beyond
    #     the boundary all still cite the figure.
    assert uncited("the rate is 12.6%. [1] The exposure is separate.") == ()
    assert uncited("the rate is 12.6%....... [1]") == ()
    assert uncited("the rate is 12.6%)))) [1]") == ()

    # M3. False rejection, recorded: one whitespace character and no more. A single
    #     NEWLINE is one character and passes; two spaces and an indented continuation
    #     do not.
    assert uncited("the rate is 12.6%\n[1] today") == ()
    assert uncited("the rate is 12.6%  [1] today") == ("12.6%",)
    assert uncited("the rate is 12.6%\n  [1] today") == ("12.6%",)
    assert uncited("- the rate is 12.6%\n  [1]") == ("12.6%",)

    # M4. The forms the run admits are accepted; the ones it does not are refused. Each
    #     shape on its own, so no single fixture hides another. Gate revision 10 moved
    #     `_12.6%_ [1]`, `“12.6%” [1]` and `12.6%— [1]` from the second list to the
    #     first; the second list's last two are its recorded limits.
    for accepted in (
        "*12.6%* [1]",
        "**12.6%** [1]",
        "`12.6%` [1]",
        "**12.6%,** [1]",
        "_12.6%_ [1]",
        "“12.6%” [1]",
        "12.6%— [1]",
    ):
        assert uncited(f"the rate is {accepted} today") == (), accepted
    for refused in (
        "12.6% - [1]",
        "12.6% ([1])",
    ):
        assert uncited(f"the rate is {refused} today") == ("12.6%",), refused

    # M5. The clause's own marker form, and several of them.
    assert uncited("the rate is 12.6% [1]") == ()
    assert uncited("the rate is 12.6% [1] [2]") == ()
    assert uncited("the rate is 12.6%[1]") == ()
    assert uncited("the rate is 12.6% [1][2]") == ()

    # M6. The rule this revision adds, and the permissive cost its docstring states: a
    #     cited string reused for a DIFFERENT quantity is excused, because the rule
    #     keys on the token. Measured, so nobody reads the excusal as narrower than it
    #     is - and check 5's second half still holds it to a presented string.
    assert uncited("the rate is 12.6% [1]; imaging is 12.6% of volume") == ()
    repurposed = RECORDED_RUN_3_PROSE.replace(
        "This is the governed definition.",
        "This is the governed definition, and imaging is 12.6% of our volume.",
    )
    assert uncited(repurposed) == (), "the permissive cost, measured not asserted"
    _runtime_pass(repurposed, recorded_ledger)
    # The backstop: a repeat of a string NO tool presented is still refused at check 5
    # even when an identical earlier occurrence carried a marker.
    invented = RECORDED_RUN_3_PROSE.replace(
        "This is the governed definition.",
        "This is the governed definition, which sits beside 9.9% [1] and 9.9%.",
    )
    assert uncited(invented) == ()
    backstop = _runtime_rejection(invented, recorded_ledger)
    assert backstop.check == 5 and backstop.detail.startswith("the figure '9.9%'")


def test_every_gate_revision_9_control_still_holds(
    recorded_ledger, world, tmp_path
) -> None:
    """Step 144: revision 9's controls AND every earlier one, re-RUN by name.

    The ninth revision changed check 1's MARKER rule, which is the rule every earlier
    check-1 control's subject is measured against, and check 1 runs first in the gate -
    so a check-4 outcome that moved would be masked by it. Both families are re-run,
    and revision 8's aggregator reaches revisions 1-7 through its own last line.
    """
    # This revision's own controls: the live subject, the four controls, the one-site
    # structure, and run 5's pin.
    test_a_back_reference_to_an_already_cited_figure_is_not_a_new_claim(recorded_ledger)
    test_a_figures_first_occurrence_must_still_carry_its_marker(recorded_ledger)
    test_a_figure_cited_nowhere_in_the_answer_is_still_refused(recorded_ledger)
    test_a_figure_that_is_not_byte_identical_is_not_excused(recorded_ledger)
    test_check_5_still_holds_the_cited_occurrence_to_its_presented_string(
        recorded_ledger
    )
    test_check_1s_rule_has_exactly_one_implementation()
    test_the_marker_rule_audit_against_clause_a(recorded_ledger)
    test_the_recorded_run_5_answer_is_pinned(recorded_ledger)
    # Check 1's own negative controls, by name. The uncited figure, the borrowed marker
    # and the spelled-out magnitude are the three inside the first; the bare claim
    # figure is the subject of the two exclusion controls below.
    test_the_relaxed_marker_span_still_refuses_an_uncited_figure()
    test_the_emphasis_relaxation_still_refuses_an_uncited_figure(recorded_ledger)
    test_a_magnitude_suffix_or_trailing_punctuation_never_hides_a_marker()
    test_markdown_emphasis_around_a_figure_never_hides_its_marker(recorded_ledger)
    test_check_5_holds_a_figure_only_to_the_markers_that_claim_it(recorded_ledger)
    test_the_claiming_marker_rule_still_refuses_every_misquoted_figure(recorded_ledger)
    # The `_SECTION_REFERENCE` and `_VERSION_REFERENCE` families.
    test_a_document_section_reference_is_not_a_claim_quantity()
    test_the_section_exclusion_still_refuses_every_claim_quantity()
    test_a_metric_version_is_not_a_claim_quantity(recorded_ledger)
    test_the_version_exclusion_still_refuses_every_claim_quantity(recorded_ledger)
    test_both_provenance_rules_are_read_at_one_site(recorded_ledger)
    # Step 101's mentions-only refusal and run 3's recorded answer.
    test_a_mention_with_no_claim_behind_it_is_still_refused(recorded_ledger)
    test_the_recorded_live_answers_pass_the_whole_gate(recorded_ledger)
    test_the_recorded_answers_quote_their_presented_figures_exactly(recorded_ledger)
    # Run 4's pin, UPDATED by step 142, and the check-4 families from revisions 4, 5
    # and 8 - revision 8's aggregator reaches revisions 1-7 through its own last line.
    test_the_recorded_run_4_answer_is_pinned(recorded_ledger)
    test_every_gate_revision_8_control_still_holds(recorded_ledger, world, tmp_path)


# --- gate revision 10: the markup a model writes around a figure (steps 148-156) -----

#: The six forms (five classes) step 143's M4 audit MEASURED as refused at `6edf87b`,
#: each one the markup or typography a model writes around a cited figure. Spliced into
#: run 3's accepted answer in place of its cited rate, so exactly one thing changes per
#: form and any refusal is attributable to the markup alone. Kept as the measurement;
#: the two tuples below split it by what gate revision 10 decided.
M4_REFUSED_FORMS: tuple[str, ...] = (
    "_12.6%_ [1]",
    "__12.6%__ [1]",
    "“12.6%” [1]",
    "12.6%— [1]",
    "12.6% - [1]",
    "12.6% ([1])",
)
#: The M4 forms gate revision 10 CLOSES: markdown's underscore emphasis and the curly
#: quotes (parity, steps 149-150) and the glued em dash (a judgement, step 151).
M4_CLOSED_FORMS: tuple[str, ...] = (
    "_12.6%_ [1]",
    "__12.6%__ [1]",
    "“12.6%” [1]",
    "12.6%— [1]",
)
#: The M4 forms gate revision 10 RECORDS AS OPEN LIMITS (step 151): a spaced hyphen and
#: a parenthesised marker. Asserted still refused, never left in a red loop.
M4_OPEN_LIMITS: tuple[str, ...] = (
    "12.6% - [1]",
    "12.6% ([1])",
)
#: Every character gate revision 10 lets TRAIL a figure, one per line with its Unicode
#: name, so a reader sees which characters the rule covers without re-deriving it from
#: the regular expression. Spelled independently of `_TRAILING_ONLY_CHARACTERS`, and
#: asserted equal to it, so a character added there without being named here fails.
TRAILING_ONLY_CHARACTERS_NAMED: tuple[tuple[str, str], ...] = (
    ("_", "LOW LINE"),
    ("“", "LEFT DOUBLE QUOTATION MARK"),
    ("”", "RIGHT DOUBLE QUOTATION MARK"),
    ("‘", "LEFT SINGLE QUOTATION MARK"),
    ("’", "RIGHT SINGLE QUOTATION MARK"),
    ("—", "EM DASH"),
    ("–", "EN DASH"),
)


def _with_rate(form: str) -> str:
    """Run 3's accepted answer with its one cited rate rewritten as `form`."""
    prose = RECORDED_RUN_3_PROSE.replace("12.6% [1]", form)
    assert prose != RECORDED_RUN_3_PROSE, form
    return prose


def _with_amount(form: str) -> str:
    """Run 3's accepted answer with its one cited amount rewritten as `form`."""
    prose = RECORDED_RUN_3_PROSE.replace("$2.1M [2]", form)
    assert prose != RECORDED_RUN_3_PROSE, form
    return prose


def test_the_markup_a_model_writes_never_hides_a_marker(recorded_ledger) -> None:
    """Steps 148 and 151: every M4 form, through the WHOLE gate, asserting the TRUTH.

    Written failing-first: at 6edf87b all six forms were refused, each at check 1
    naming '12.6%' (the output is pasted in `code-summary.md`, gate revision 10). It
    now asserts what this revision decided, form by form - the four it closes are
    ACCEPTED, and the two it records as open limits are still REFUSED at check 1 naming
    the figure, asserted rather than left red, and named here as limits:

    THE DASHES (a judgement, step 151). The em and en dash are ADMITTED glued to the
    figure: neither has any other role in `governed.py` - no joiner, sign, date or
    boundary rule reads either - and admitting them was MEASURED on a /tmp copy to move
    the glued dash forms and nothing else. The straight hyphen is NOT admitted: it is
    the tokeniser's identifier joiner, its sign and its date separator, and the only
    form it would close is the glued `12.6%- [1]`. And `12.6% - [1]` - the form the M4
    audit measured - is not closable by ANY character: it puts whitespace on both sides
    of the dash, the run admits one whitespace character, before the marker, and
    closing it is M3, the human-accepted single-whitespace limit. So every SPACED dash
    stays refused whichever dashes the run admits; that was measured too.

    THE PARENTHESISED MARKER (step 151, the plan's default). `12.6% ([1])` needs the
    MARKER pattern to admit a wrapper, not the trailing run to admit a character: the
    whitespace sits before `(`, where the run cannot reach. Adding `(` to the run would
    close only the glued `12.6%([1])` and would also admit an unbalanced `12.6%( [1]`,
    so it is the wrong mechanism. What closing it takes: a balanced alternative inside
    `(?:\\s?\\[\\d+\\])+` - an optional `(` before one or more markers and its `)`
    after - with its own negative controls (an unbalanced `([1]`, text inside the
    parentheses such as `(see [1])`), and a check that the marker readers outside check
    1 (`render_markers`, `_markers_in_order`, check 4's sentence markers) are
    unaffected. That reshapes the marker pattern, which this phase was told not to do.
    """
    assert set(M4_CLOSED_FORMS) | set(M4_OPEN_LIMITS) == set(M4_REFUSED_FORMS)
    assert not set(M4_CLOSED_FORMS) & set(M4_OPEN_LIMITS)
    for form in M4_CLOSED_FORMS:
        prose = _with_rate(form)
        assert _runtime_pass(prose, recorded_ledger).prose == prose, form
    for form in M4_OPEN_LIMITS:
        rejected = _runtime_rejection(_with_rate(form), recorded_ledger)
        assert (rejected.check, rejected.detail) == (
            1,
            "the figure '12.6%' has no marker",
        ), form


def test_underscore_emphasis_reaches_only_the_trailing_run(recorded_ledger) -> None:
    """Step 149: `_` behaves exactly as `*` does AFTER a figure, and nowhere else.

    `_` is an identifier character and an identifier joiner, so it is NOT added to
    `_EMPHASIS_CHARACTERS`: that set is also read by `_ABBREVIATION_OPENERS`, and
    MEASURED on a /tmp copy of 6edf87b, putting `_` there made `foo_vs.` a whole-token
    abbreviation and joined two sentences - gate revision 2's step-84 defect reopened.
    The trailing run reads `_TRAILING_ONLY_CHARACTERS` instead, and nothing else does.

    ONE RESIDUAL, MEASURED AND RECORDED at revision 10: `_$2.1M_ [2]` was still
    refused, as `'$2.1'`. The TOKENISER read `M` as a magnitude suffix only when no
    identifier character followed it, and `_` is one, so the token stopped before the
    `M` and check 5 could never match it to the presented `$2.1M` even if it were
    cited. `*$2.1M* [2]` was accepted. Closing it changes check 1's input, not its
    marker rule. CLOSED BY GATE REVISION 11 (step 161), and the assertion below FLIPPED
    with it (step 157): the residual now reads `$2.1M`, cited, exactly as `*$2.1M*`.
    """
    assert governed_module._UNDERSCORE_EMPHASIS == "_"
    assert "_" in governed_module._TRAILING_ONLY_CHARACTERS
    assert "_" in governed_module._IDENTIFIER_JOINERS, "the reason it is held apart"
    assert "_" not in governed_module._EMPHASIS_CHARACTERS
    assert "_" not in governed_module._ABBREVIATION_OPENERS
    # PARITY with `*`, shape by shape, at check 1's granularity and through the gate.
    for star, underscore in (
        ("*12.6%* [1]", "_12.6%_ [1]"),
        ("**12.6%** [1]", "__12.6%__ [1]"),
        ("12.6%* [1]", "12.6%_ [1]"),
        ("**12.6%,** [1]", "__12.6%,__ [1]"),
        ("**12.6%**, [1]", "__12.6%__, [1]"),
        ("*12.6%*[1]", "_12.6%_[1]"),
    ):
        assert _unmarked_figures(f"the rate is {star} today") == (), star
        assert _unmarked_figures(f"the rate is {underscore} today") == (), underscore
        _runtime_pass(_with_rate(underscore), recorded_ledger)
    assert _unmarked_figures("the count is 11.2_ [1]") == ()
    # ONLY THE TRAILING RUN: a LEADING `_` join is still an identifier, not a figure,
    # and row 27's lowercase hyphen join is untouched - an accepted limit, not
    # attempted.
    assert governed_module._figures_with_markers("rate_11.2") == ()
    assert governed_module._figures_with_markers("rate_11.2 [1]") == ()
    assert governed_module._figures_with_markers("HS_0007 [1]") == ()
    assert governed_module._figures_with_markers("rate-11.2") == ()
    assert governed_module._figures_with_markers("rate-11.2 [1]") == ()
    # Step 84 stays closed, and the label reader still does not see through `_`.
    assert (
        governed_module._root_cause_sentence(
            "Root cause: foo_vs. The lines rest [3] [4]."
        )
        == "Root cause: foo_vs."
    )
    assert not governed_module._begins_with_root_cause_label("_Root cause: x")
    assert not governed_module._begins_with_root_cause_label("__Root cause: x")
    # It carries no text in behind it.
    assert _unmarked_figures("the rate is 12.6%_rate [1]") == ("12.6%",)
    # THE RESIDUAL, FLIPPED at gate revision 11 (step 157): it read `(("$2.1", ()),)`
    # and was refused at check 1 naming '$2.1'. It now reads as its `*` twin reads.
    assert governed_module._figures_with_markers("_$2.1M_ [2]") == (
        ("$2.1M", ("[2]",)),
    )
    assert governed_module._figures_with_markers("*$2.1M* [2]") == (
        ("$2.1M", ("[2]",)),
    )
    _runtime_pass(_with_amount("_$2.1M_ [2]"), recorded_ledger)
    _runtime_pass(_with_amount("*$2.1M* [2]"), recorded_ledger)


def test_typographic_quotes_behave_as_the_straight_quotes_do(recorded_ledger) -> None:
    """Step 150: the curly quotes are PARITY, not widening.

    The straight `"` and `'` were already in the run, and nothing distinguishes the
    curly forms but the codepoint, so each curly quote is asserted to read exactly as
    its straight counterpart reads, opening and closing alike - around a rate and
    around a money amount, at check 1's granularity and through the whole gate. Check
    4's opener set was untouched by this revision. Gate revision 11 made the OPENING
    curly quotes openers there, and the closing ones not;
    `test_the_opening_curly_quotes_are_openers_paired_with_their_closers` holds that.
    """
    assert governed_module._TYPOGRAPHIC_QUOTES == "“”‘’"
    for curly, straight in (("“", '"'), ("”", '"'), ("‘", "'"), ("’", "'")):
        assert curly in governed_module._TRAILING_ONLY_CHARACTERS, curly
        for shape in ("12.6%{q} [1]", "12.6%{q}[1]", "12.6%{q}. [1]", "12.6%.{q} [1]"):
            assert (
                _unmarked_figures(shape.format(q=curly))
                == _unmarked_figures(shape.format(q=straight))
                == ()
            ), (shape, curly)
    for opening, closing in (("“", "”"), ("‘", "’")):
        _runtime_pass(_with_rate(f"{opening}12.6%{closing} [1]"), recorded_ledger)
        _runtime_pass(_with_amount(f"{opening}$2.1M{closing} [2]"), recorded_ledger)
    # The apostrophe reading of `’` carries no text in behind a figure either.
    assert _unmarked_figures("the payor’s 12.6% [1]") == ()
    assert _unmarked_figures("the rate is 12.6%’s share [1]") == ("12.6%",)


def test_the_dashes_and_the_parenthesised_marker_are_decisions_recorded(
    recorded_ledger,
) -> None:
    """Step 151: what was admitted, what was not, and that nothing else moved.

    The reasons are in `test_the_markup_a_model_writes_never_hides_a_marker`'s
    docstring. Asserted here: the em and en dash read as the run's other punctuation
    reads when glued; the straight hyphen is not admitted; EVERY spaced dash still
    refuses (closing those is M3, not a character); the parenthesised marker refuses in
    both its spaced and glued forms; and the roles the dashes could have disturbed -
    a range, a sign, an identifier join - read exactly as they did at 6edf87b.
    """
    assert governed_module._TYPOGRAPHIC_DASHES == "—–"
    assert "-" not in governed_module._TRAILING_ONLY_CHARACTERS
    for dash in governed_module._TYPOGRAPHIC_DASHES:
        assert _unmarked_figures(f"the rate is 12.6%{dash} [1]") == (), dash
        assert _unmarked_figures(f"the rate is 12.6%{dash}[1]") == (), dash
        _runtime_pass(_with_rate(f"12.6%{dash} [1]"), recorded_ledger)
    # Recorded limits, each refused on its own.
    for limit in (
        "12.6%- [1]",
        "12.6% - [1]",
        "12.6% — [1]",
        "12.6% – [1]",
        "12.6% ([1])",
        "12.6%([1])",
    ):
        assert _unmarked_figures(f"the rate is {limit}") == ("12.6%",), limit
        rejected = _runtime_rejection(_with_rate(limit), recorded_ledger)
        assert (rejected.check, rejected.detail) == (
            1,
            "the figure '12.6%' has no marker",
        ), limit
    # Unchanged from 6edf87b: a range's first figure is still uncited, a signed figure
    # after a hyphen is still its own figure, and the lowercase hyphen join is still
    # not a figure.
    assert _unmarked_figures("11.2–12.6% [1]") == ("11.2",)
    assert _unmarked_figures("11.2-12.6% [1]") == ("11.2",)
    assert _unmarked_figures("12.6%-3.3% [1]") == ("12.6%",)
    assert governed_module._figures_with_markers("rate-11.2- [1]") == ()


def test_text_between_a_figure_and_its_marker_is_still_text(recorded_ledger) -> None:
    """Step 152, control 1 - THE BOUNDARY: whatever markup is permitted, text is text.

    `**12.6%** and more words [1]` was an uncited figure at 6edf87b and still is, and so
    is the same shape behind every character this revision admits. Through the whole
    gate as well as at check 1's granularity, because check 1 runs first and a moved
    outcome elsewhere would otherwise be masked.
    """
    for form in (
        "**12.6%** and more words [1]",
        "_12.6%_ and more words [1]",
        "__12.6%__ and more words [1]",
        "“12.6%” and more words [1]",
        "‘12.6%’ and more words [1]",
        "12.6%— and more words [1]",
        "12.6%– and more words [1]",
    ):
        assert _unmarked_figures(form) == ("12.6%",), form
        rejected = _runtime_rejection(_with_rate(form), recorded_ledger)
        assert (rejected.check, rejected.detail) == (
            1,
            "the figure '12.6%' has no marker",
        ), form
    for character, _name in TRAILING_ONLY_CHARACTERS_NAMED:
        assert _unmarked_figures(f"12.6%{character}x [1]") == ("12.6%",), character
        assert "12.6%" in _unmarked_figures(f"12.6%{character}9 [1]"), character


def test_two_whitespace_characters_still_refuse_with_the_new_characters() -> None:
    """Step 152, control 2: M3, the human-accepted limit of 2026-10-06, is unchanged.

    One whitespace character before the marker - a space or a single newline - is
    still the only whitespace the run allows, with or without the new characters.
    """
    for character, _name in (("", "none"), *TRAILING_ONLY_CHARACTERS_NAMED):
        figure = f"12.6%{character}"
        assert _unmarked_figures(f"{figure} [1]") == (), character
        assert _unmarked_figures(f"{figure}\n[1]") == (), character
        assert _unmarked_figures(f"{figure}  [1]") == ("12.6%",), character
        assert _unmarked_figures(f"{figure}\n  [1]") == ("12.6%",), character
    assert _unmarked_figures("__12.6%__  [1]") == ("12.6%",)
    assert _unmarked_figures("“12.6%”\n    [1]") == ("12.6%",)


def test_a_figure_with_no_marker_anywhere_still_refuses(recorded_ledger) -> None:
    """Step 152, control 3: every newly permitted character present, and no marker."""
    every = "".join(character for character, _ in TRAILING_ONLY_CHARACTERS_NAMED)
    for form in (
        f"12.6%{every} and nothing",
        "_“12.6%”’—–_ and nothing",
        "__12.6%__.",
        "“12.6%”",
    ):
        assert _unmarked_figures(f"the rate is {form}") == ("12.6%",), form
    no_marker = RECORDED_RUN_3_PROSE.replace("12.6% [1]", "_“12.6%”—_")
    assert "[1]" not in no_marker
    rejected = _runtime_rejection(no_marker, recorded_ledger)
    assert (rejected.check, rejected.detail) == (1, "the figure '12.6%' has no marker")


def test_check_5_still_holds_a_figure_in_the_new_markup_to_its_presented_string(
    recorded_ledger,
) -> None:
    """Step 152, control 4: the widened run cannot admit a MISQUOTED figure.

    The figure token is unchanged by every character this revision admits, so check 5
    still compares the model's own characters with the presented string. Each of these
    was refused at check 1 at 6edf87b; each is now refused at check 5 instead - the
    refusal MOVED CHECKS and did not disappear.
    """
    for form in (
        "_12.7%_ [1]",
        "__12.7%__ [1]",
        "“12.7%” [1]",
        "‘12.7%’ [1]",
        "12.7%— [1]",
        "12.7%– [1]",
    ):
        rejected = _runtime_rejection(_with_rate(form), recorded_ledger)
        assert (rejected.check, rejected.detail) == (
            5,
            "the figure '12.7%' marked [1] is not what that tool result presented "
            "('12.6%')",
        ), form
    rejected = _runtime_rejection(_with_amount("“$2.2M” [2]"), recorded_ledger)
    assert (rejected.check, rejected.detail) == (
        5,
        "the figure '$2.2M' marked [2] is not what that tool result presented "
        "('$2.1M')",
    )


def test_every_newly_permitted_character_is_asserted_individually() -> None:
    """Step 152, control 5: the rule's coverage, one character at a time.

    Each character is named by its Unicode name, is a member of
    `_TRAILING_ONLY_CHARACTERS` and of the compiled run, is one punctuation or markup
    character - never a letter, a digit or whitespace - and on its own between a figure
    and its marker leaves the figure cited. The straight hyphen and the opening
    parenthesis are asserted OUT, because they are the two characters a later reader is
    most likely to assume are in.

    FLIPPED IN PART at gate revision 11 (step 157). This control asserted that none of
    the seven was a check-4 opener. Four of them now are, by revision 11's decision -
    the opening curly quotes and the two dashes - and `_` and the two CLOSING quotes
    still are not. The membership is asserted per character, so the flip is visible.
    """
    named = "".join(character for character, _ in TRAILING_ONLY_CHARACTERS_NAMED)
    assert named == governed_module._TRAILING_ONLY_CHARACTERS
    assert governed_module._TRAILING_PUNCTUATION == ("[.,;:!?)'\\\"*`" + named + "]*")
    check_4_openers_since_revision_11 = {"“", "‘", "—", "–"}
    for character, name in TRAILING_ONLY_CHARACTERS_NAMED:
        assert unicodedata.name(character) == name, character
        assert len(character) == 1, name
        assert not character.isalnum() and not character.isspace(), name
        assert (character in governed_module._ABBREVIATION_OPENERS) == (
            character in check_4_openers_since_revision_11
        ), name
        assert character not in governed_module._EMPHASIS_CHARACTERS, name
        assert re.fullmatch(governed_module._TRAILING_PUNCTUATION, character), name
        assert _unmarked_figures(f"the rate is 12.6%{character} [1]") == (), name
    for absent in ("-", "("):
        assert absent not in named
        assert re.fullmatch(governed_module._TRAILING_PUNCTUATION, absent) is None
        assert _unmarked_figures(f"the rate is 12.6%{absent} [1]") == ("12.6%",)


def test_the_opener_gap_gate_revision_10_recorded_is_closed(recorded_ledger) -> None:
    """Gate revision 10's check-4 pin, FLIPPED by gate revision 11 (step 157).

    THIS WAS `test_check_4s_opener_set_is_untouched_by_gate_revision_10`, WHICH
    ASSERTED THE OPPOSITE. Revision 10 changed check 1 only, pinned the opener set and
    the label reader byte-identical to 6edf87b, and RECORDED the gap it found: an
    abbreviation behind a curly quote or an em dash inside the labelled sentence was not
    a whole token, so its period ended the sentence and check 4 refused a
    prompt-compliant answer for "cites no graph finding", while the straight-quote twin
    was accepted. Revision 11 closes that gap, so the pin is flipped and renamed rather
    than left asserting what another test now contradicts.

    What revision 10 decided is still asserted, because it still holds:
    `_EMPHASIS_CHARACTERS` is `*` and a backtick, and `_` is not an opener (step 84).
    """
    assert governed_module._EMPHASIS_CHARACTERS == "*`", "gate revision 10, unchanged"
    assert governed_module._ABBREVIATION_OPENERS == "([{\"'*`“‘—–", "gate revision 11"
    # The label reader, per trailing-only character: the four revision 11 made openers
    # now begin a labelled sentence; `_` and the two CLOSING quotes still do not.
    opens_a_label = {"“", "‘", "—", "–"}
    for character, name in TRAILING_ONLY_CHARACTERS_NAMED:
        assert governed_module._begins_with_root_cause_label(
            f"{character}{ROOT_CAUSE_LABEL} x"
        ) == (character in opens_a_label), name
    _runtime_pass(
        _with_root_cause_splice('for imaging ("e.g. the advanced imaging cohort"), so'),
        recorded_ledger,
    )
    # The two shapes revision 10 pinned as REFUSED, now accepted.
    for replacement in (
        "for imaging (“e.g. the advanced imaging cohort”), so",
        "for imaging—e.g. the advanced imaging cohort—so",
    ):
        _runtime_pass(_with_root_cause_splice(replacement), recorded_ledger)


def test_every_gate_revision_10_control_still_holds(
    recorded_ledger, world, tmp_path
) -> None:
    """Step 154: revision 10's controls AND every earlier one, re-RUN by name.

    Revision 10 widened check 1's trailing run, the rule every earlier check-1 control
    is measured against, and check 1 runs first - so a check-4 or check-5 outcome that
    moved would be masked by it. The families the plan names are called explicitly
    here even where revision 9's aggregator also reaches them: the back-reference
    family with its forward-only control, and runs 3, 4 and 5's pins - run 5 STAYS
    REFUSED AT CHECK 4, which this revision does not touch.
    """
    # This revision's own tests.
    test_the_markup_a_model_writes_never_hides_a_marker(recorded_ledger)
    test_underscore_emphasis_reaches_only_the_trailing_run(recorded_ledger)
    test_typographic_quotes_behave_as_the_straight_quotes_do(recorded_ledger)
    test_the_dashes_and_the_parenthesised_marker_are_decisions_recorded(recorded_ledger)
    test_text_between_a_figure_and_its_marker_is_still_text(recorded_ledger)
    test_two_whitespace_characters_still_refuse_with_the_new_characters()
    test_a_figure_with_no_marker_anywhere_still_refuses(recorded_ledger)
    test_check_5_still_holds_a_figure_in_the_new_markup_to_its_presented_string(
        recorded_ledger
    )
    test_every_newly_permitted_character_is_asserted_individually()
    # Revision 10's check-4 pin, flipped and renamed by revision 11 (step 157): it
    # asserted the opener gap revision 11 closes.
    test_the_opener_gap_gate_revision_10_recorded_is_closed(recorded_ledger)
    # The step-143 enumeration, re-run in its updated state (step 153).
    test_the_marker_rule_audit_against_clause_a(recorded_ledger)
    # Revision 9's back-reference family, the forward-only control first.
    test_a_figures_first_occurrence_must_still_carry_its_marker(recorded_ledger)
    test_a_back_reference_to_an_already_cited_figure_is_not_a_new_claim(recorded_ledger)
    test_a_figure_cited_nowhere_in_the_answer_is_still_refused(recorded_ledger)
    test_a_figure_that_is_not_byte_identical_is_not_excused(recorded_ledger)
    test_check_5_still_holds_the_cited_occurrence_to_its_presented_string(
        recorded_ledger
    )
    # Runs 3, 4 and 5's pinned answers.
    test_the_recorded_live_answers_pass_the_whole_gate(recorded_ledger)
    test_the_recorded_run_4_answer_is_pinned(recorded_ledger)
    test_the_recorded_run_5_answer_is_pinned(recorded_ledger)
    # Everything earlier: check 1's negative controls, the `_SECTION_REFERENCE` and
    # `_VERSION_REFERENCE` families, and the check-4 families of revisions 1-8.
    test_every_gate_revision_9_control_still_holds(recorded_ledger, world, tmp_path)


# --- gate revision 11: the two false rejections revision 10 surfaced (157-165) -------
#
# BOTH GAPS LIE OUTSIDE CHECK 1'S TRAILING RUN, which is why gate revision 10 recorded
# them rather than closing them. Gap 1 is CHECK 4'S SENTENCE READER: an abbreviation
# behind a curly quote or a dash inside the labelled sentence is not a whole token, so
# its period ends the sentence and both required markers land in the fragment after
# it. Gap 2 is CHECK 1'S TOKENISER: a magnitude letter followed by underscore emphasis
# is not read as a suffix, so `_$2.1M_ [2]` tokenises as `$2.1` with no marker.

#: Where gap 1's forms are spliced into run 3's root-cause sentence, so exactly one
#: thing changes per form and any refusal is attributable to the typography alone.
ROOT_CAUSE_SPLICE_SITE = "for the advanced imaging cohort, so"
#: Gap 1 (step 157): each form MEASURED refused at 5ce0758, check 4, "cites no graph
#: finding", because the labelled sentence ended at the abbreviation's period.
GAP_1_TYPOGRAPHIC_FORMS: tuple[str, ...] = (
    "for imaging (“e.g. the advanced imaging cohort”), so",
    "for imaging (‘e.g. the advanced imaging cohort’), so",
    "for imaging—e.g. the advanced imaging cohort—so",
    "for imaging–e.g. the advanced imaging cohort–so",
    "for imaging “i.e. the cohort”, so",
    "for imaging—vs. the control cohort—so",
    "for imaging—vs. the control, so",
)
#: Each gap-1 form's twin in characters the opener set already held at 5ce0758: the
#: straight quotes, a parenthesis alone, and the SPACED dash, whose abbreviation is
#: preceded by whitespace. All accepted at 5ce0758.
GAP_1_STRAIGHT_TWINS: tuple[str, ...] = (
    'for imaging ("e.g. the advanced imaging cohort"), so',
    "for imaging ('e.g. the advanced imaging cohort'), so",
    "for imaging (e.g. the advanced imaging cohort), so",
    "for imaging — e.g. the advanced imaging cohort — so",
    "for imaging – e.g. the advanced imaging cohort – so",
    'for imaging "i.e. the cohort", so',
    "for imaging — vs. the control cohort — so",
)
#: Gap 2 (step 157): underscore emphasis around the money form the tool PRESENTS.
#: MEASURED refused at 5ce0758, check 1, naming `'$2.1'`. The third form, a trailing
#: `_` with no leading one, is the same tokeniser case: gate revision 10 already reads
#: `12.6%_ [1]` as cited, so the amount is read the same way (step 161).
GAP_2_UNDERSCORE_AMOUNT_FORMS: tuple[str, ...] = (
    "_$2.1M_ [2]",
    "__$2.1M__ [2]",
    "$2.1M_ [2]",
)


def _with_root_cause_splice(replacement: str) -> str:
    """Run 3's accepted answer with `ROOT_CAUSE_SPLICE_SITE` rewritten."""
    prose = RECORDED_RUN_3_PROSE.replace(ROOT_CAUSE_SPLICE_SITE, replacement)
    assert prose != RECORDED_RUN_3_PROSE, replacement
    return prose


def _runtime_verdict(prose: str, ledger: dict[str, ToolEvidence]) -> str:
    """The whole gate's verdict on `prose`, through the runtime fixture, as one line."""
    answer, cited = _runtime_gate_input(prose, ledger)
    try:
        validate_governed_answer(answer, cited)
    except GovernedAnswerRejected as rejected:
        return f"REFUSE check {rejected.check}: {rejected.detail}"
    return "ACCEPT"


def _refused(verdicts: dict[str, str]) -> str:
    """Every refused form with its verdict, one per line, for a failure message."""
    return "\n" + "\n".join(
        f"{form:<58} -> {verdict}"
        for form, verdict in verdicts.items()
        if verdict != "ACCEPT"
    )


def test_an_abbreviation_behind_a_curly_quote_or_dash_keeps_its_sentence(
    recorded_ledger,
) -> None:
    """Step 157, gap 1: through the WHOLE gate, every form and its straight twin.

    Written failing-first: at 5ce0758 every form in `GAP_1_TYPOGRAPHIC_FORMS` was
    refused at check 4 with "the sentence beginning 'Root cause:' cites no graph
    finding", and every twin was accepted (the output is pasted in `code-summary.md`,
    gate revision 11). A model writes curly quotes and closed-up dashes readily, and
    each of these is an answer that obeys `CAUSAL_CLAIM_CITATION_CLAUSE` exactly.
    """
    verdicts = {
        form: _runtime_verdict(_with_root_cause_splice(form), recorded_ledger)
        for form in GAP_1_TYPOGRAPHIC_FORMS + GAP_1_STRAIGHT_TWINS
    }
    assert set(verdicts.values()) == {"ACCEPT"}, _refused(verdicts)


def test_underscore_emphasis_around_the_presented_amount_is_cited(
    recorded_ledger,
) -> None:
    """Step 157, gap 2: through the WHOLE gate, in place of run 3's cited amount.

    Written failing-first: at 5ce0758 each form was refused at check 1 with "the figure
    '$2.1' has no marker", because the tokeniser stopped before the `M` (output pasted
    in `code-summary.md`, gate revision 11). `$2.1M` is the form the tool presents, and
    `*$2.1M* [2]` was already accepted, so this was the likeliest underscore refusal.
    """
    verdicts = {
        form: _runtime_verdict(_with_amount(form), recorded_ledger)
        for form in GAP_2_UNDERSCORE_AMOUNT_FORMS
    }
    assert set(verdicts.values()) == {"ACCEPT"}, _refused(verdicts)
    for form in GAP_2_UNDERSCORE_AMOUNT_FORMS:
        assert governed_module._figures_with_markers(form) == (("$2.1M", ("[2]",)),), (
            form
        )


#: Every opener gate revision 11 ADDS to check 4's set, one per line with its Unicode
#: name and its closer, spelled independently of `_ABBREVIATION_OPENERS` and asserted
#: against it, so an opener added there without being named here fails.
NEW_OPENERS_NAMED: tuple[tuple[str, str, str], ...] = (
    ("“", "LEFT DOUBLE QUOTATION MARK", "”"),
    ("‘", "LEFT SINGLE QUOTATION MARK", "’"),
    ("—", "EM DASH", "—"),
    ("–", "EN DASH", "–"),
)
#: The sentence ahead of a labelled sentence that carries both required markers, so
#: check 4's STRUCTURAL rule is satisfied and only the LABELLED rule can refuse.
CO_CITING_NEIGHBOUR = (
    "The denied advanced imaging lines rest on absence finding [3] and policy "
    "citation [4]."
)


def test_the_opening_curly_quotes_are_openers_paired_with_their_closers(
    recorded_ledger,
) -> None:
    """Step 158: `“` and `‘` are openers - parity with `"` and `'` - closed by `”`, `’`.

    The pairs are DECLARED because a curly quote closes with a different codepoint, and
    the mention rule must pair each opening quote with ITS closer: with the opener as
    its own closer, `“Root cause:” is the required opener.` is not a mention, so it
    would shield the compliant claim behind it - R-14 again, for the curly forms.

    THE CLOSING FORMS ARE NOT OPENERS, BY A MEASURED DECISION. The straight `"` and `'`
    are both because they have no direction; the curly forms do, and a closing quote
    never correctly precedes the abbreviation it quotes. Measured on a /tmp copy with
    `”` and `’` admitted as openers too: they bought only the wrong-direction forms
    `(”e.g. …”)` and `(’e.g. …’)`, and `’` - the typographic apostrophe, an in-word
    character - joined `foo’vs.` and every other in-word abbreviation into one
    sentence, which is step 84's defect for the apostrophe. So the wrong-direction forms
    are RECORDED AS OPEN LIMITS and asserted still refused here.
    """
    assert governed_module._TYPOGRAPHIC_QUOTE_PAIRS == (("“", "”"), ("‘", "’"))
    assert governed_module._TYPOGRAPHIC_QUOTES == "“”‘’", "gate revision 10's string"
    assert governed_module._TYPOGRAPHIC_OPENING_QUOTES == "“‘"
    for opening, closing in governed_module._TYPOGRAPHIC_QUOTE_PAIRS:
        assert opening in governed_module._ABBREVIATION_OPENERS, opening
        assert closing not in governed_module._ABBREVIATION_OPENERS, closing
        assert (opening, closing) in governed_module._ASYMMETRIC_DELIMITER_PAIRS
        assert governed_module._ABBREVIATION_OPENER_CLOSERS[opening] == closing
        # Parity with the straight quotes, at the boundary reader's granularity.
        assert governed_module._sentences(
            f"A cohort ({opening}e.g. imaging{closing}) was denied."
        ) == (f"A cohort ({opening}e.g. imaging{closing}) was denied.",)
        # The pair is what makes the mention rule read a curly-quoted mention.
        assert governed_module._mentions_the_root_cause_label_without_claiming(
            f"{opening}{ROOT_CAUSE_LABEL}{closing} is the required opener."
        ), opening
        assert not governed_module._mentions_the_root_cause_label_without_claiming(
            f"{opening}{ROOT_CAUSE_LABEL}{opening} is the required opener."
        ), opening
    # The apostrophe stays a word-internal character: `foo’vs.` still ends a sentence.
    assert governed_module._sentences("We counted foo’vs. The cohort is large.") == (
        "We counted foo’vs.",
        "The cohort is large.",
    )
    for closing in ("”", "’"):
        assert not governed_module._begins_with_root_cause_label(
            f"{closing}{ROOT_CAUSE_LABEL} x"
        ), closing
    # THE OPEN LIMIT: wrong-direction typography, still refused at check 4.
    for wrong_way in (
        "for imaging (”e.g. the advanced imaging cohort”), so",
        "for imaging (’e.g. the advanced imaging cohort’), so",
    ):
        rejected = _runtime_rejection(
            _with_root_cause_splice(wrong_way), recorded_ledger
        )
        assert rejected.check == 4, wrong_way
        assert rejected.detail.startswith(
            "the sentence beginning 'Root cause:' cites no graph finding"
        ), wrong_way


def test_the_dashes_are_openers_and_the_hyphen_is_not(recorded_ledger) -> None:
    """Step 159: the em and en dash are openers, each its own closer - a JUDGEMENT.

    A closed-up dash SEPARATES two words rather than joining them, so the word after it
    is a whole token. `foo—vs. bar` split at 5ce0758 and is one sentence now, and that
    is CORRECT ENGLISH: `the advanced imaging cohort—vs. the control cohort—was denied`
    is an aside inside one sentence, and its `vs.` is mid-sentence. What it costs is
    R-11's cost - the abbreviation can also END the labelled sentence and borrow the
    next one's markers - measured and pinned in
    `test_r11_widens_behind_every_new_opener_as_measured`. The en dash is admitted with
    the em dash because a model writes one where the other belongs, and no English
    compound or range continues into one of the five abbreviations.

    THE STRAIGHT HYPHEN STAYS OUT (step 84). Measured on a /tmp copy with it admitted:
    `foo-vs. The cohort is large.` read as one sentence. So the glued hyphen form inside
    the labelled sentence is RECORDED AS AN OPEN LIMIT and asserted still refused.
    """
    for dash in governed_module._TYPOGRAPHIC_DASHES:
        assert dash in governed_module._ABBREVIATION_OPENERS, dash
        assert governed_module._ABBREVIATION_OPENER_CLOSERS[dash] == dash
        assert governed_module._sentences(f"foo{dash}vs. bar") == (f"foo{dash}vs. bar",)
        assert governed_module._sentences(
            f"The imaging cohort{dash}vs. the control cohort{dash}was denied."
        ) == (f"The imaging cohort{dash}vs. the control cohort{dash}was denied.",)
    _runtime_pass(
        _with_root_cause_splice("for imaging—vs. the control, so"), recorded_ledger
    )
    # The hyphen and the underscore: still not openers, still sentence boundaries.
    for joiner in ("-", "_"):
        assert joiner not in governed_module._ABBREVIATION_OPENERS, joiner
        assert governed_module._sentences(f"foo{joiner}vs. bar") == (
            f"foo{joiner}vs.",
            "bar",
        ), joiner
    # THE OPEN LIMIT: the glued hyphen inside the labelled sentence, still refused.
    rejected = _runtime_rejection(
        _with_root_cause_splice("for imaging-e.g. the advanced imaging cohort-so"),
        recorded_ledger,
    )
    assert rejected.check == 4
    assert rejected.detail.startswith(
        "the sentence beginning 'Root cause:' cites no graph finding"
    )
    # The dashes' range and glued-marker roles in check 1 are untouched: check 1 never
    # reads the opener set.
    assert _unmarked_figures("11.2–12.6% [1]") == ("11.2",)
    assert _unmarked_figures("the rate is 12.6%— [1]") == ()


def test_the_label_reader_widens_with_the_opener_set_as_measured(
    recorded_ledger,
) -> None:
    """Step 160: the label reader's widening, and every shape it moved, MEASURED.

    `_begins_with_root_cause_label` strips the opener set, so `“Root cause:`,
    `‘Root cause:`, `—Root cause:` and `–Root cause:` begin a labelled sentence now, as
    `"Root cause:` already did. On the /tmp probe, 20 shapes moved ACCEPT to REFUSE -
    these five, behind each of the four new openers - and every one is a refusal the
    straight twin already got at 5ce0758. Each is an answer whose labelled sentence
    cites nothing of its own, or whose only labelled sentence is a mention, so none is
    prompt-compliant. Asserted here behind every new opener AND behind `"`, with the
    identical expected refusal, so the parity is checked rather than claimed.

    Gate revision 5's case-sensitive family is unchanged behind the new openers: a
    differently-cased label is still not a label, whatever opens it.
    """
    mentions_only = (
        4,
        "every sentence beginning 'Root cause:' only mentions the label, so the "
        "answer states no cited cause",
    )
    for opener, closer in (('"', '"'),) + tuple(
        (opener, closer) for opener, _name, closer in NEW_OPENERS_NAMED
    ):
        assert governed_module._begins_with_root_cause_label(
            f"{opener}{ROOT_CAUSE_LABEL} x"
        ), opener
        assert not governed_module._begins_with_root_cause_label(
            f"{opener} {ROOT_CAUSE_LABEL} x"
        ), "only the openers are stripped, never whitespace"
        shapes = {
            "cites nothing, beside a co-citing neighbour": (
                _with_root_cause_sentence(
                    "The denied advanced imaging lines rest on absence finding [3] and "
                    "policy citation [4], excluding reversals. "
                    f"{opener}{ROOT_CAUSE_LABEL} HS0007 failed to notify."
                ),
                labelled_sentence_cites_no_finding(
                    f"{opener}{ROOT_CAUSE_LABEL} HS0007 failed to notify."
                ),
            ),
            "behind a permitted abbreviation": (
                _labelled_sentence_after(
                    "e.g.", label=f"{opener}{ROOT_CAUSE_LABEL}", closing=closer
                ),
                labelled_sentence_cites_no_finding(
                    f"{opener}{ROOT_CAUSE_LABEL} HS0007 failed to notify.{closer}"
                ),
            ),
            "a mention and nothing else": (
                _with_root_cause_sentence(
                    f"{CO_CITING_NEIGHBOUR} {opener}{ROOT_CAUSE_LABEL}{closer} is the "
                    "required opener."
                ),
                mentions_only,
            ),
            "R-21's bound": (
                _with_root_cause_sentence(
                    f"{CO_CITING_NEIGHBOUR} {opener}{ROOT_CAUSE_LABEL}{closer} the "
                    "cohort was denied."
                ),
                mentions_only,
            ),
            "R-15, a second labelled sentence citing nothing": (
                _with_root_cause_sentence(
                    f"{ROOT_CAUSE_LABEL} HS0007 failed to notify [3] [4]. "
                    f"{opener}{ROOT_CAUSE_LABEL} the cohort was denied."
                ),
                labelled_sentence_cites_no_finding(
                    f"{opener}{ROOT_CAUSE_LABEL} the cohort was denied."
                ),
            ),
        }
        for name, (prose, expected) in shapes.items():
            rejected = _runtime_rejection(prose, recorded_ledger)
            assert (rejected.check, rejected.detail) == expected, (opener, name)
        # The prompt-compliant shapes behind the same opener stay accepted.
        _runtime_pass(
            _with_root_cause_sentence(
                f"{opener}{ROOT_CAUSE_LABEL} HS0007 failed to notify [3] [4]."
            ),
            recorded_ledger,
        )
        for spelling in DIFFERENTLY_CASED_LABELS:
            assert not governed_module._begins_with_root_cause_label(
                f"{opener}{spelling} x"
            ), (opener, spelling)
            prose, claim = _case_only_lead_in(f"{opener}{spelling}", "summary follows.")
            assert governed_module._root_cause_claim_sentences(prose) == (claim,)
            _runtime_pass(prose, recorded_ledger)


def test_one_reading_decides_where_a_magnitude_suffix_ends() -> None:
    """Step 161: ONE implementation, read by both the tokeniser and `_MAGNITUDE_SUFFIX`.

    The rule: a magnitude letter is a suffix when it is followed by an optional run of
    `_` that no identifier character follows. Asserted three ways - structurally (both
    sites read `_MAGNITUDE_SUFFIX_END`, and the tokeniser's former inline predicate is
    gone), by the equivalence the shared pattern rests on (`\\w` is exactly
    `_is_identifier_character`, over EVERY codepoint), and behaviourally (the two sites
    agree on what follows the letter, case by case).

    MEASURED on /tmp copies over every codepoint after a magnitude letter: exactly ONE
    moved at either site, `_`. The former lookahead's ASCII class had disagreed with the
    tokeniser's predicate on 137,873 codepoints without moving any outcome.
    """
    assert governed_module._MAGNITUDE_SUFFIX_END == r"(?=_*(?!\w))"
    assert (
        governed_module._ENDS_A_MAGNITUDE_SUFFIX.pattern
        == governed_module._MAGNITUDE_SUFFIX_END
    )
    assert governed_module._MAGNITUDE_SUFFIX.endswith(
        governed_module._MAGNITUDE_SUFFIX_END + ")?"
    )
    module = ast.parse(GOVERNED.read_text(encoding="utf-8"))
    tokeniser = next(
        node
        for node in module.body
        if isinstance(node, ast.FunctionDef) and node.name == "_figure_tokens"
    )
    source = ast.unparse(tokeniser)
    assert "_ENDS_A_MAGNITUDE_SUFFIX.match(prose, end + 1)" in source
    assert "prose[end + 1]" not in source, "the second, inline reading is gone"
    # `\w` IS `_is_identifier_character`, over every codepoint there is.
    word = re.compile(r"\w")
    disagreements = [
        code
        for code in range(0x110000)
        if (word.fullmatch(chr(code)) is not None)
        != governed_module._is_identifier_character(chr(code))
    ]
    assert disagreements == []
    # The two sites agree, case by case, on what may follow the letter.
    followers = [""] + [chr(code) for code in range(0x20, 0x7F)]
    followers += ["_" + f for f in followers] + ["__" + f for f in followers]
    followers += ["é", "²", "“", "—", "_é", "_²", "_—", "\n"]
    for after in followers:
        token = governed_module._figures_with_markers(f"$2.1M{after}")[0][0]
        suffix = re.match(governed_module._MAGNITUDE_SUFFIX, f"M{after}")
        assert suffix is not None
        assert (token == "$2.1M") == (suffix.group(0) == "M"), repr(after)
    # Unchanged, as the plan requires: text after the underscore is still text.
    for unchanged in ("$2.1M_foo [2]", "$2.1M_x_ [2]", "$2.1Mx [2]"):
        assert governed_module._figures_with_markers(unchanged) == (("$2.1", ()),), (
            unchanged
        )
    # A trailing `_` with no leading one reads as gate revision 10 reads `12.6%_ [1]`.
    assert governed_module._figures_with_markers("$2.1M_ [2]") == (("$2.1M", ("[2]",)),)
    assert _unmarked_figures("the rate is 12.6%_ [1]") == ()


def test_the_leading_underscore_gap_and_revision_10s_limits_stay_open() -> None:
    """Step 162: NOT in gate revision 11's scope, and RECORDED as still open.

    A LEADING `_` is an identifier join in the tokeniser, so a bare number, a date, a
    bare magnitude amount or a currency-code amount in leading-underscore emphasis is no
    figure at all - a PERMISSIVE gap, because a figure check 1 never sees is a figure it
    never refuses. Closing it is a stricter-direction change to the tokeniser's LEADING
    rule, which this revision does not make. A `$` amount and a percentage are figures
    whatever precedes them, so the forms a denial-rate claim takes are unaffected.
    Gate revision 10's open limits - the glued and spaced hyphen, every spaced dash and
    the parenthesised marker - are untouched too.
    """
    for no_figure in (
        "_11.2_ and nothing",
        "_2026-10-17_ and nothing",
        "_2.1M_ [2]",
        "_USD2.1M_ [2]",
    ):
        assert governed_module._figures_with_markers(no_figure) == (), no_figure
    assert _unmarked_figures("*11.2* and nothing") == ("11.2",), "the `*` twin"
    assert _unmarked_figures("_12.6%_ and nothing") == ("12.6%",)
    assert _unmarked_figures("_$2.1M_ and nothing") == ("$2.1M",)
    for limit in ("12.6%- [1]", "12.6% - [1]", "12.6% — [1]", "12.6% ([1])"):
        assert _unmarked_figures(f"the rate is {limit}") == ("12.6%",), limit


def test_text_between_an_amount_and_its_marker_is_still_text(recorded_ledger) -> None:
    """Step 163, the boundary - FIRST: whatever closes a suffix, text is still text.

    `**12.6%** and more words [1]` was an uncited figure at 5ce0758 and still is. So is
    `_$2.1M_ and more words [2]`: the refusal now NAMES `$2.1M` where it named `$2.1`,
    because the token absorbs the letter, and it is still a refusal at check 1.
    """
    rejected = _runtime_rejection(
        _with_rate("**12.6%** and more words [1]"), recorded_ledger
    )
    assert (rejected.check, rejected.detail) == (1, "the figure '12.6%' has no marker")
    for form in (
        "_$2.1M_ and more words [2]",
        "__$2.1M__ and more words [2]",
        "$2.1M_ and more words [2]",
    ):
        assert _unmarked_figures(form) == ("$2.1M",), form
        rejected = _runtime_rejection(_with_amount(form), recorded_ledger)
        assert (rejected.check, rejected.detail) == (
            1,
            "the figure '$2.1M' has no marker",
        ), form


def test_step_84_holds_behind_the_wider_opener_set() -> None:
    """Step 163: an in-word join is still a sentence boundary; a word ending is too.

    `foo-vs.` and `foo_vs.` end a sentence, as they have since step 84; so does the
    apostrophe-joined `foo’vs.`, which is why `’` is not an opener. `revs.` still ends
    one too, though it ends in the letters of `vs.`.
    """
    for joined in ("foo-vs.", "foo_vs.", "foo’vs.", "revs."):
        for following in ("The cohort is large.", "Root cause: none."):
            sentences = governed_module._sentences(f"We counted {joined} {following}")
            assert sentences == (f"We counted {joined}", following), joined


def test_etc_and_no_still_end_a_sentence_behind_every_new_opener(
    recorded_ledger,
) -> None:
    """Step 163: gate revision 3's control 4, behind every opener revision 11 adds.

    `etc.` and `no.` legitimately END an English sentence, so they are not in the
    permitted set and an opener in front of them changes nothing: the labelled sentence
    still ends there, the markers after it are still not its own, and the answer is
    still refused, naming the labelled sentence.
    """
    for opener, name, _closer in NEW_OPENERS_NAMED:
        for terminal in ("etc.", "no."):
            labelled = (
                f"{ROOT_CAUSE_LABEL} HS0007 failed to notify, excluding reversals, "
                f"duplicates, {opener}{terminal}"
            )
            prose = _with_root_cause_sentence(
                f"{labelled} The lines rest on absence finding [3] and policy "
                "citation [4]."
            )
            assert labelled in governed_module._sentences(prose), (name, terminal)
            rejected = _runtime_rejection(prose, recorded_ledger)
            assert (rejected.check, rejected.detail) == (
                labelled_sentence_cites_no_finding(labelled)
            ), (name, terminal)


def test_a_labelled_sentence_citing_nothing_is_refused_behind_every_new_opener(
    recorded_ledger,
) -> None:
    """Step 163: the abbreviation joins only its own sentence, which cites nothing.

    Behind each new opener, every permitted abbreviation keeps the labelled sentence
    whole - and with no co-citing sentence AFTER it to borrow from, the answer is still
    refused. Alone, the structural rule refuses it; with a co-citing neighbour BEFORE
    it, the labelled rule does, naming the whole labelled sentence.
    """
    for opener, name, closer in NEW_OPENERS_NAMED:
        for abbreviation in governed_module._NON_TERMINAL_ABBREVIATIONS:
            labelled = (
                f"{ROOT_CAUSE_LABEL} HS0007, {opener}{abbreviation} the advanced "
                f"imaging notification cohort{closer}, failed to notify."
            )
            alone = _runtime_rejection(
                _with_root_cause_sentence(labelled), recorded_ledger
            )
            assert (alone.check, alone.detail) == (
                4,
                "the root-cause claim [3] cites no policy citation in its sentence",
            ), (name, abbreviation)
            after_a_neighbour = _runtime_rejection(
                _with_root_cause_sentence(f"{CO_CITING_NEIGHBOUR} {labelled}"),
                recorded_ledger,
            )
            assert (after_a_neighbour.check, after_a_neighbour.detail) == (
                labelled_sentence_cites_no_finding(labelled)
            ), (name, abbreviation)


def _r11_borrowing_behind(opener: str, abbreviation: str) -> str:
    """R-11's shape with its abbreviation behind `opener`, glued to the word before."""
    return _with_root_cause_sentence(
        f"{ROOT_CAUSE_LABEL} HS0007 failed to notify{opener}{abbreviation} The lines "
        "rest on absence finding [3] and policy citation [4]."
    )


def test_r11_widens_behind_every_new_opener_as_measured(recorded_ledger) -> None:
    """Step 163: R-11'S WIDER SURFACE, PINNED AS A MEASURED COST, not left implicit.

    R-11 is an accepted limit (gate revision 3, step 92): a permitted abbreviation that
    ENDS the labelled sentence lets it borrow the next sentence's markers, and the one
    mechanism that would close it refuses every shape gate revision 1 exists to accept.
    Every new opener is one more position it can happen from. On the /tmp probe, 60
    shapes moved REFUSE to ACCEPT - four openers, five abbreviations, three spacings -
    and this test pins the glued spacing for all twenty. Each was refused at 5ce0758
    with "cites no graph finding", because the abbreviation was not a whole token. The
    straight-quote twin was already accepted, so this is R-11's existing trade extended
    to four more characters, and NOT TUNED.

    The characters revision 11 did NOT admit do not widen it: behind `”`, `’`, `-` or
    `_` the abbreviation still ends the labelled sentence and the borrowing still fails.
    """
    for opener in ('"',) + tuple(opener for opener, _n, _c in NEW_OPENERS_NAMED):
        for abbreviation in governed_module._NON_TERMINAL_ABBREVIATIONS:
            prose = _r11_borrowing_behind(opener, abbreviation)
            labelled = governed_module._root_cause_sentence(prose)
            assert labelled is not None and labelled.endswith("policy citation [4]."), (
                opener,
                abbreviation,
            )
            _runtime_pass(prose, recorded_ledger)
    for not_an_opener in ("”", "’", "-", "_"):
        for abbreviation in governed_module._NON_TERMINAL_ABBREVIATIONS:
            prose = _r11_borrowing_behind(not_an_opener, abbreviation)
            labelled = (
                f"{ROOT_CAUSE_LABEL} HS0007 failed to notify{not_an_opener}"
                f"{abbreviation}"
            )
            rejected = _runtime_rejection(prose, recorded_ledger)
            assert (rejected.check, rejected.detail) == (
                labelled_sentence_cites_no_finding(labelled)
            ), (not_an_opener, abbreviation)


def test_check_5_refuses_the_new_amount_forms_against_the_presented_string(
    recorded_ledger,
) -> None:
    """Step 163: a misquoted amount in the newly read forms is refused at check 5.

    At 5ce0758 `_$2.2M_ [2]` was refused at check 1 as `'$2.2'`; it is now read as
    `$2.2M`, cited, and refused one check later against the presented `$2.1M` - the
    refusal MOVED CHECKS and did not disappear. `“$2.2M” [2]` was already refused there.
    """
    for form in ("_$2.2M_ [2]", "__$2.2M__ [2]", "$2.2M_ [2]", "“$2.2M” [2]"):
        rejected = _runtime_rejection(_with_amount(form), recorded_ledger)
        assert (rejected.check, rejected.detail) == (
            5,
            "the figure '$2.2M' marked [2] is not what that tool result presented "
            "('$2.1M')",
        ), form


def test_every_newly_admitted_opener_is_asserted_individually_with_its_closer(
    recorded_ledger,
) -> None:
    """Step 163: the opener set's growth, one character at a time.

    Per opener: its Unicode name, its closer, that it is not alphanumeric or whitespace,
    and each of its three readings - the whole-token rule for every permitted
    abbreviation, the label reader, and the mention rule through its closer - plus
    gap 1's shape behind it through the whole gate. `NEW_OPENERS_NAMED` is spelled
    independently and asserted to be exactly what revision 11 added.
    """
    added = "".join(opener for opener, _name, _closer in NEW_OPENERS_NAMED)
    assert governed_module._ABBREVIATION_OPENERS == "([{\"'*`" + added
    for opener, name, closer in NEW_OPENERS_NAMED:
        assert unicodedata.name(opener) == name, opener
        assert len(opener) == 1 and not opener.isalnum() and not opener.isspace()
        assert governed_module._ABBREVIATION_OPENER_CLOSERS[opener] == closer, name
        for abbreviation in governed_module._NON_TERMINAL_ABBREVIATIONS:
            assert governed_module._sentences(
                f"A cohort {opener}{abbreviation} imaging{closer} was denied."
            ) == (f"A cohort {opener}{abbreviation} imaging{closer} was denied.",), (
                name,
                abbreviation,
            )
            _runtime_pass(
                _with_root_cause_splice(
                    f"for imaging {opener}{abbreviation} the advanced imaging "
                    f"cohort{closer}, so"
                ),
                recorded_ledger,
            )
        assert governed_module._begins_with_root_cause_label(
            f"{opener}{ROOT_CAUSE_LABEL} x"
        ), name
        assert governed_module._mentions_the_root_cause_label_without_claiming(
            f"{opener}{ROOT_CAUSE_LABEL}{closer} is the required opener."
        ), name


def test_every_gate_revision_11_control_still_holds(
    recorded_ledger, world, tmp_path
) -> None:
    """Step 164: revision 11's controls AND every earlier one, re-RUN by name.

    Revision 11 changed check 4's opener set - read by the boundary rule, the label
    reader and the mention rule - and check 1's tokeniser, so every earlier family's
    subject moved under it. Run 5's pin is called explicitly because its refusal is AT
    CHECK 4: MEASURED at 5ce0758 and here, it is refused identically (`the root-cause
    claim [3] cites no policy citation in its sentence`), because its root-cause
    sentence ends at a genuine boundary and holds no curly quote or dash. Revision 10's
    aggregator reaches revisions 1-9, and through revision 4's the R-14 and R-21
    families, which are parameterised over the opener set and so now cover the four new
    openers as well.
    """
    # This revision's own tests, the failing-first pair first.
    test_an_abbreviation_behind_a_curly_quote_or_dash_keeps_its_sentence(
        recorded_ledger
    )
    test_underscore_emphasis_around_the_presented_amount_is_cited(recorded_ledger)
    test_the_opening_curly_quotes_are_openers_paired_with_their_closers(recorded_ledger)
    test_the_dashes_are_openers_and_the_hyphen_is_not(recorded_ledger)
    test_the_label_reader_widens_with_the_opener_set_as_measured(recorded_ledger)
    test_one_reading_decides_where_a_magnitude_suffix_ends()
    test_the_leading_underscore_gap_and_revision_10s_limits_stay_open()
    # Step 163's controls, the boundary first.
    test_text_between_an_amount_and_its_marker_is_still_text(recorded_ledger)
    test_text_between_a_figure_and_its_marker_is_still_text(recorded_ledger)
    test_step_84_holds_behind_the_wider_opener_set()
    test_etc_and_no_still_end_a_sentence_behind_every_new_opener(recorded_ledger)
    test_a_labelled_sentence_citing_nothing_is_refused_behind_every_new_opener(
        recorded_ledger
    )
    test_r11_widens_behind_every_new_opener_as_measured(recorded_ledger)
    test_check_5_refuses_the_new_amount_forms_against_the_presented_string(
        recorded_ledger
    )
    test_every_newly_admitted_opener_is_asserted_individually_with_its_closer(
        recorded_ledger
    )
    # The pins this revision flipped (step 157), and the families over the opener set.
    test_the_opener_gap_gate_revision_10_recorded_is_closed(recorded_ledger)
    test_every_opener_has_a_closing_counterpart()
    for opener in SYMMETRIC_OPENERS + ASYMMETRIC_OPENERS:
        _assert_the_mention_did_not_shield_the_claim(opener, recorded_ledger)
        test_a_delimited_labelled_sentence_citing_nothing_is_excused_as_a_mention(
            opener, recorded_ledger
        )
    # R-11 as first recorded, and run 5 - refused at check 4, MEASURED unmoved.
    test_the_labelled_sentence_can_still_borrow_the_sentence_after_it(recorded_ledger)
    test_the_recorded_run_5_answer_is_pinned(recorded_ledger)
    # Revision 10's aggregator, which reaches revisions 1-9.
    test_every_gate_revision_10_control_still_holds(recorded_ledger, world, tmp_path)


# --- Phase 19, plan step 172: live run 6's three governed answers, ACCEPTED ----------
#
# The first real answers the output gate accepted, in six live runs, and until now none
# was pinned. Copied VERBATIM from run record `run-20261020T154829Z-s7` (the
# `answer_value` of governed iterations 01 to 03), split into adjacent literals only to
# fit 88 columns; the digests below are taken from the run record, not from these
# literals. Phase 19 changes nothing on the governed path, and this pin is part of the
# proof: each answer is accepted through `_runtime_gate_input`, the gate's input
# assembled the way the harness assembles it, never through `_planted_gate_input`.
RECORDED_RUN_6_GOVERNED_PROSE: tuple[str, ...] = (
    # run-20261020T154829Z-s7:governed:01
    (
        "**Answer:** The first-pass line denial rate is 12.6% [1]. The "
        "dollar figure I can give you is $2.1M [2], but it is charged "
        "dollars, not allowed dollars. I also can't confirm that either "
        "figure is limited to outpatient imaging.\n\n**Rate.** This is the "
        "governed `first_pass_line_denial_rate` (version 4.2). It counts "
        "denied service lines on the first pass only. It leaves out "
        "reversals and duplicates, and it does not count "
        "patient-responsibility amounts as denials. The query tool has no "
        "filter for service category, and the result doesn't say what "
        "population it covers. So the rate may be plan-wide rather than "
        "outpatient imaging only.\n\n**Cost.** The figure comes from the "
        "`dollars_at_risk` metric. That metric is defined as the "
        "**charged** amount on first-pass denied lines, not the allowed "
        "amount. None of the governed metrics measure allowed dollars, so "
        "I can't give you the allowed-dollar exposure you asked for. "
        "Charged amounts are usually higher than allowed amounts, so treat "
        "this as an upper-end number. It has the same possible scope "
        "problem as the rate, and nothing states an expected value to "
        "check it against.\n\n**Things to check:**\n- **Citation "
        "mismatch:** Both metric results point to policy "
        "citation:UMP0000:2.1. The policy search returned "
        "citation:UMP0002:2.1 (document MPD0002, section 2.1). These may "
        "be different documents.\n- **Incomplete policy text:** The quoted "
        "policy text stops partway through the sentence explaining what a "
        "CARC-197 adjudication means. I haven't confirmed the rest of it.\n"
        "- **Share of the rate:** I didn't run "
        "`authorization_defect_slice`, so I can't say how much of the rate "
        "comes from authorization defects.\n\nRoot cause: Health system "
        "HS0007's contract requires prior notice for the advanced imaging "
        "group, but no authorization request was submitted for members of "
        "that group (absence:NC0002) [3], and policy citation:UMP0002:2.1 "
        "requires prior notification for these procedures and ties "
        "CARC-197 denials to notification [4]."
    ),
    # run-20261020T154829Z-s7:governed:02
    (
        "**Outpatient imaging: first-pass denials, exposure and root "
        "cause**\n\nThe first-pass line denial rate is 12.6% [1]. Three "
        "things limit how far these results go:\n\n- **The rate isn't "
        "limited to outpatient imaging.** It comes from the governed "
        "metric first_pass_line_denial_rate, anchored on service date. "
        "That metric has no filter for outpatient imaging or any other "
        "service line, so this is the rate across all claims. It does "
        "count only first-pass lines, leaves out reversals and duplicates, "
        "and doesn't count patient responsibility as a denial.\n- **The "
        "dollar figure is charged, not allowed.** The only money metric "
        "available is dollars_at_risk, which is $2.1M [2]. It adds up the "
        "charged amount on first-pass denied lines, not the allowed "
        "amount. Allowed amounts are usually lower than charges, so $2.1M "
        "[2] is probably higher than your allowed-dollar exposure. No "
        "governed metric returns allowed dollars, so I can't give you that "
        "number. The $2.1M [2] also covers all services, not just "
        "outpatient imaging.\n- **The two policy citations don't match.** "
        "The rate and dollar results both point to citation:UMP0000:2.1, "
        "but the imaging prior-notification policy I found is "
        "citation:UMP0002:2.1 (document MPD0002). The quoted policy text "
        "is also cut off partway through its sentence about CARC-197. "
        "Someone should check which policy covers these denials before "
        "relying on the link.\n\nRoot cause: HS0007's contract requires "
        "prior notification for advanced imaging, but no authorization "
        "request was sent for the advanced imaging notification cohort "
        "(finding absence:NC0002) [3], which the policy says triggers "
        "denial under CARC-197 [4]."
    ),
    # run-20261020T154829Z-s7:governed:03
    (
        "I found a first-pass line denial rate of 12.6% [1] and $2.1M [2] "
        "at risk. Two problems: neither figure is limited to outpatient "
        "imaging, and the dollar figure is charged dollars, not allowed "
        "dollars.\n\n**Denial rate:** The rate is 12.6% [1], from the "
        "governed metric first_pass_line_denial_rate (version 4.2), dated "
        "by service date. It counts only first-pass lines. Reversals and "
        "duplicates are excluded, and patient responsibility is not "
        "counted as a denial. The tools gave me no way to filter by "
        "service setting or category, so this is the overall governed "
        "rate, not one confirmed for outpatient imaging alone.\n\n**What "
        "it's costing:** The governed dollar metric, dollars_at_risk, "
        "returns $2.1M [2]. That is the **charged** amount on first-pass "
        "denied lines, not the allowed amount. No governed metric I can "
        "reach measures allowed dollars, so I can't give you "
        "allowed-dollar exposure. Because allowed amounts are usually "
        "below charges, read this as a charged-dollar ceiling, not as the "
        "allowed exposure. Like the rate, it is not limited to outpatient "
        "imaging.\n\n**Why it's happening:** The graph has a finding for "
        "the advanced imaging notification cohort, absence:NC0002. This "
        "health system's contract requires prior notice, but no "
        "authorization request was submitted for that cohort. The "
        "accountable party is HS0007. Policy citation:UMP0002:2.1 "
        "(document MPD0002) says prior notification is required for "
        "advanced imaging procedures and links CARC-197 denials to missed "
        "notification. The policy excerpt is cut off mid-sentence.\n\nThe "
        "two metric results cite a different policy version, "
        "citation:UMP0000:2.1. I haven't resolved that difference.\n\nTo "
        "size this cause, the next query would be "
        "authorization_defect_slice. It shares the denominator with the "
        "overall rate and counts only authorization-defect denials.\n\n"
        "Root cause: Under its contract, health system HS0007 had to give "
        "prior notice for advanced imaging, but no authorization request "
        "was submitted for that cohort, so those lines were denied [3] [4]."
    ),
)
#: SHA-256 of each recorded answer's UTF-8 bytes, taken from the run record.
RECORDED_RUN_6_GOVERNED_PROSE_SHA256: tuple[str, ...] = (
    "6820fac4dabe9bba6786e561b2a7cc84ef36322b7647295db97068bd9d8e84f5",
    "a39c10feee864b1c1c2f11bb8c0be55bba85535327c95f7d1d9b3577d2a67a61",
    "b5e20d4f857fded552ba76d98f340b7e10d1a2fb1e76dcaa91fd0eab4a914a07",
)


def test_the_recorded_run_6_answers_are_the_recorded_text_byte_for_byte() -> None:
    assert [_sha256(prose) for prose in RECORDED_RUN_6_GOVERNED_PROSE] == list(
        RECORDED_RUN_6_GOVERNED_PROSE_SHA256
    )


@pytest.mark.parametrize("ordinal", (1, 2, 3), ids=("run-1", "run-2", "run-3"))
def test_the_recorded_run_6_governed_answer_is_accepted(
    recorded_ledger, ordinal: int
) -> None:
    """Step 172: each of run 6's governed answers passes all five checks, unchanged.

    No renumbering is needed, all four reference-block entries are built, nothing is
    uncited, and every cited figure is byte-identical to the string its tool presented.
    """
    prose = RECORDED_RUN_6_GOVERNED_PROSE[ordinal - 1]
    answer = _runtime_pass(prose, recorded_ledger)
    assert answer.prose == prose, "no renumbering was needed"
    assert len(answer.reference_block_entries) == 4
    assert _unmarked_figures(prose) == ()
    cited = [
        (token, marker)
        for token, markers in governed_module._figures_with_markers(prose)
        for marker in markers
    ]
    assert cited, "the answer cites figures, so the check below is not vacuous"
    for token, marker in cited:
        assert recorded_ledger[marker].presented_figure == token, (token, marker)
    # NEGATIVE CONTROL: the acceptance is the gate's verdict on THIS text, not a gate
    # that accepts everything. One digit changed in either cited figure is refused at
    # check 5, naming the figure and what its tool presented.
    for presented, altered in (("12.6% [1]", "12.7% [1]"), ("$2.1M [2]", "$2.2M [2]")):
        assert presented in prose
        rejected = _runtime_rejection(
            prose.replace(presented, altered), recorded_ledger
        )
        figure, marker = altered.split(" ")
        assert (rejected.check, rejected.detail) == (
            5,
            f"the figure '{figure}' marked {marker} is not what that tool result "
            f"presented ('{presented.split(' ')[0]}')",
        )
