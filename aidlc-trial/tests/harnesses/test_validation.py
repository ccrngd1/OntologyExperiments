"""Checks 47-55: the output gate `V1` and the one presentation site (`SD4`).

Check 53 was written FIRST, before `present` existed (the team's custom ordering):
its expected figures were fixed by the approved mockup and by ties measured at
review, so the test could exist before the code that produces them.
"""

from __future__ import annotations

import ast
import dataclasses
import datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest

from meaninggate.harnesses import presentation as presentation_module
from meaninggate.harnesses.governed import (
    GovernedAnswer,
    GovernedAnswerRejected,
    GovernedClaim,
    GovernedToolHarness,
    ToolEvidence,
    assemble_governed_answer,
    validate_governed_answer,
)
from meaninggate.harnesses.governed_terms import GovernedCohort, GovernedPolicyTopic
from meaninggate.harnesses.presentation import (
    CountFigure,
    DateFigure,
    MoneyFigure,
    RateFigure,
    figure_from_record,
    present,
)
from meaninggate.harnesses.question import CANONICAL_QUESTION
from meaninggate.semantic_layer.terms import (
    GOVERNED_METRIC,
    GOVERNED_METRIC_VERSION,
    MetricName,
    MetricVersion,
    TimeAnchor,
)
from tests.harnesses._support import (
    ABSENCE_CALL,
    PLANTED_LOSSLESS_REPR,
    PLANTED_PROGRESS_ORDINAL,
    PLANTED_RE_ROUNDING,
    POLICY_CALL,
    TOOL_CALLS,
    FakeClock,
    ScriptedTransport,
    build_governed_world,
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

# --- check 53 (N4): one rule per figure kind, half-even over the exact value --


def _float_rate(numerator: int, denominator: int) -> str:
    """The implementation `SD4` forbids: formatting a float."""
    return f"{numerator / denominator * 100:.1f}%"


def _half_up_rate(numerator: int, denominator: int) -> str:
    """The other rounding mode the mockup could not tell apart from half-even."""
    exact = Decimal(numerator) * 100 / Decimal(denominator)
    return f"{exact.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)}%"


def test_present_renders_each_kind_half_even_over_the_exact_value() -> None:
    # Rates: the two measured ties, and the float disagreement.
    assert present(RateFigure(numerator=45, denominator=400)) == "11.2%"
    assert present(RateFigure(numerator=37, denominator=400)) == "9.2%"
    assert present(RateFigure(numerator=23, denominator=80)) == "28.8%"
    # Money: millions of currency units, one decimal place.
    assert present(MoneyFigure(amount_minor_units=470_000_000)) == "$4.7M"
    # Counts and day counts: integers.
    assert present(CountFigure(count=9)) == "9"
    assert present(CountFigure(count=120)) == "120"
    # Dates: ISO 8601.
    assert present(DateFigure(value=datetime.date(2026, 4, 1))) == "2026-04-01"

    # The controls: each wrong implementation is DISTINGUISHED from `present`.
    # Half-up differs at both ties...
    assert _half_up_rate(45, 400) == "11.3%"
    assert _half_up_rate(37, 400) == "9.3%"
    # ...and a float implementation differs at 23/80, which is exactly 28.75.
    assert _float_rate(23, 80) == "28.7%"
    for numerator, denominator in ((45, 400), (37, 400)):
        assert present(RateFigure(numerator, denominator)) != _half_up_rate(
            numerator, denominator
        )
    assert present(RateFigure(23, 80)) != _float_rate(23, 80)


# --- the governed conversation every V1 check is built from ------------------------


@pytest.fixture(scope="module")
def world():
    return build_governed_world()


@pytest.fixture(scope="module")
def figures(world) -> dict[str, str]:
    """The presented strings, computed independently of the harness's own path."""
    rate = world.executor.compute(
        GOVERNED_METRIC, GOVERNED_METRIC_VERSION, time_anchor=TimeAnchor.SERVICE_DATE
    )
    money = world.executor.compute(
        MetricName.DOLLARS_AT_RISK,
        MetricVersion("1.0"),
        time_anchor=TimeAnchor.SERVICE_DATE,
    )
    rate_figure, money_figure = figure_from_record(rate), figure_from_record(money)
    assert rate_figure is not None and money_figure is not None
    return {"rate": present(rate_figure), "money": present(money_figure)}


def conversation(prose: str, *, calls=("rate", "absence", "policy", "money")) -> list:
    steps = [
        tool_response(f"g-{n}", *TOOL_CALLS[name])
        for n, name in enumerate(calls, start=1)
    ]
    return [*steps, text_response("g-final", prose)]


def ordered_prose(
    figures: dict[str, str], order=("rate", "absence", "policy", "money")
):
    """The good answer, with the markers the harness assigns for tool-call `order`."""
    marker = {name: f"[{n}]" for n, name in enumerate(order, start=1)}
    return (
        f"The first-pass line denial rate was {figures['rate']} {marker['rate']}. "
        f"It is costing us {figures['money']} {marker['money']}. "
        "Root cause: the plan's prior-notification requirement was not met for the "
        f"imaging cohort {marker['absence']}{marker['policy']}."
    )


def good_prose(figures: dict[str, str]) -> str:
    return ordered_prose(figures)


def rendered_good_prose(figures: dict[str, str]) -> str:
    """The same answer after the harness renumbers markers by first appearance."""
    return ordered_prose(figures, ("rate", "money", "absence", "policy"))


def answer_through_harness(world, tmp_path: Path, steps: list):
    transport = ScriptedTransport(steps)
    harness = GovernedToolHarness(
        model_client=scripted_client(transport),
        store=open_store(tmp_path),
        header=header(),
        clock=FakeClock(),
        registry=world.registry,
        executor=world.executor,
        traversal=world.traversal,
        term_bindings=world.bindings,
        run_count=1,
    )
    return harness, transport


def evidence_from(world) -> dict[str, ToolEvidence]:
    """The ledger for the RENDERED good answer, rebuilt from the REAL components."""
    rate = world.executor.compute(
        GOVERNED_METRIC, GOVERNED_METRIC_VERSION, time_anchor=TimeAnchor.SERVICE_DATE
    )
    money = world.executor.compute(
        MetricName.DOLLARS_AT_RISK,
        MetricVersion("1.0"),
        time_anchor=TimeAnchor.SERVICE_DATE,
    )
    from meaninggate.ontology.terms import (
        CohortIdentifier,
        ExpectedRelation,
        PolicyIdentifier,
    )
    from meaninggate.ontology.traversal import AbsenceQuery, PolicySubject

    cohort = world.bindings.cohort_identifier(GovernedCohort(ABSENCE_CALL["cohort"]))
    finding = world.traversal.conclude_from_absence(
        AbsenceQuery(
            ExpectedRelation.AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER,
            CohortIdentifier(cohort),
        )
    )
    policy = world.bindings.policy_identifier(GovernedPolicyTopic(POLICY_CALL["topic"]))
    citation = world.traversal.resolve_policy_citation(
        PolicySubject(PolicyIdentifier(policy), None)
    )
    assert finding is not None
    return {
        "[1]": ToolEvidence(
            "[1]", "query_metric", present(figure_from_record(rate)), metric_record=rate
        ),
        "[2]": ToolEvidence(
            "[2]",
            "query_metric",
            present(figure_from_record(money)),
            metric_record=money,
        ),
        "[3]": ToolEvidence("[3]", "traverse_graph", None, absence_finding=finding),
        "[4]": ToolEvidence("[4]", "search_policy", None, policy_citation=citation),
    }


def _answer(world, tmp_path: Path, prose: str, **kwargs) -> GovernedAnswer:
    harness, _ = answer_through_harness(world, tmp_path, conversation(prose, **kwargs))
    outcome = harness.answer(CANONICAL_QUESTION)
    assert isinstance(outcome, GovernedAnswer)
    return outcome


def _rejected(world, tmp_path: Path, prose: str, **kwargs) -> GovernedAnswerRejected:
    harness, _ = answer_through_harness(world, tmp_path, conversation(prose, **kwargs))
    with pytest.raises(GovernedAnswerRejected) as raised:
        harness.answer(CANONICAL_QUESTION)
    return raised.value


def _v1_rejection(answer: GovernedAnswer, evidence) -> GovernedAnswerRejected:
    with pytest.raises(GovernedAnswerRejected) as raised:
        validate_governed_answer(answer, evidence)
    return raised.value


# --- check 47 ----------------------------------------------------------------------


def test_v1_passes_a_well_formed_answer(world, figures, tmp_path) -> None:
    answer = _answer(world, tmp_path, good_prose(figures))
    assert answer.prose == rendered_good_prose(figures)
    assert [claim.reference_marker for claim in answer.claim_set] == [
        "[1]",
        "[2]",
        "[3]",
        "[4]",
    ], "ordered by first appearance in the prose"
    for claim in answer.claim_set:
        assert all(
            (
                claim.metric_version,
                claim.graph_path_identifier,
                claim.policy_citation_identifier,
                claim.lineage_identifier,
            )
        )
    assert len(answer.reference_block_entries) == 4
    assert answer.prose_rendering_digest.startswith("sha256:")
    # The same gate, called directly over an evidence ledger rebuilt independently.
    validate_governed_answer(answer, evidence_from(world))


# --- checks 48-52: each is a control for 47 ------------------------------------------

#: Review B2: one fixture PER SHAPE, each planted on its own into a good answer. A
#: combined fixture would pass even if all but one shape were missed.
UNMARKED_FIGURE_SHAPES: tuple[tuple[str, str, str], ...] = (
    # (shape, planted sentence, the WHOLE token V1 must report)
    ("bare integer", "Across 12 claims it rose.", "12"),
    ("signed percentage", "It fell -3.3% versus the baseline.", "-3.3%"),
    ("signed points", "That is a change of -3.3 points.", "-3.3"),
    ("positive sign", "It moved +2.1% in the period.", "+2.1%"),
    ("bracketed percentage", "The earlier figure was [9.0%].", "9.0%"),
    ("colon-joined percentage", "Earlier period:9.0% overall.", "9.0%"),
    ("leading-dot percentage", "An excess of .5% over the baseline.", ".5%"),
    ("letter-prefixed currency", "It costs US$4.7M.", "US$4.7M"),
    ("doubled currency sign", "It costs $$4.7M.", "$$4.7M"),
    # E37 (refusal-evaluation BR3.10(2)): a number glued to a closed-list currency
    # code, with or without a magnitude, and a number colon-joined to a lowercase
    # word. Each passed the tokeniser as an identifier before the change.
    ("currency-code amount", "It costs USD4.7M.", "USD4.7M"),
    ("currency-code integer", "It costs EUR12 in all.", "EUR12"),
    ("colon-labelled number", "Earlier denials:11.2 overall.", "11.2"),
    # A regression guard, not a control: "=" never joined an identifier, so this
    # was already a figure before the change.
    ("equals-labelled number", "Earlier rate=11.2 overall.", "11.2"),
)

#: The control in the other direction: identifiers and codes are NOT figures, so
#: the scanner is not simply flagging every digit.
IDENTIFIERS_ONLY = (
    "The codes involved are CARC-197 and policy v4.2, cited as "
    "citation:UMP0002:1.0 for HS0007 in cohort NC-2026-03. "
    # E37: a group code followed by words is still an identifier, and UMP0002 is
    # not a currency amount - the currency-code list is closed.
    "CO-197 points to missing authorization."
)


def test_v1_fails_an_unmarked_figure(world, figures, tmp_path) -> None:
    prose = good_prose(figures).replace(
        "It is costing", "Across 12 claims it is costing"
    )
    assert _rejected(world, tmp_path, prose).check == 1

    answer = _answer(world, tmp_path / "base", good_prose(figures))
    evidence = evidence_from(world)
    for label, sentence, token in UNMARKED_FIGURE_SHAPES:
        planted = dataclasses.replace(answer, prose=f"{answer.prose} {sentence}")
        rejected = _v1_rejection(planted, evidence)
        assert rejected.check == 1, label
        # The whole token is reported, so the refused figure is named exactly.
        assert rejected.detail == f"the figure {token!r} has no marker", label
        assert rejected.prose == planted.prose, "the rejected prose is kept (F7)"
    identifiers = dataclasses.replace(
        answer, prose=f"{answer.prose} {IDENTIFIERS_ONLY}"
    )
    validate_governed_answer(identifiers, evidence)


def test_v1_fails_a_dangling_marker_and_an_unreferenced_entry(
    world, figures, tmp_path
) -> None:
    dangling = good_prose(figures).replace("[2][3]", "[2][3][9]")
    assert _rejected(world, tmp_path, dangling).check == 2

    answer = _answer(world, tmp_path / "entry", good_prose(figures))
    evidence = evidence_from(world)
    unreferenced = dataclasses.replace(
        answer,
        prose=answer.prose.replace(f"It is costing us {figures['money']} [2]. ", ""),
    )
    rejected = _v1_rejection(unreferenced, evidence)
    assert rejected.check == 2 and "referenced by no marker" in rejected.detail

    # Review B3: an answer with NO claim, and an empty one, both fail - through the
    # harness on the canonical question, and at the gate itself.
    assert _rejected(world, tmp_path / "none", "I cannot say.", calls=()).check == 2
    for prose in ("I cannot say.", ""):
        empty = dataclasses.replace(
            answer, prose=prose, claim_set=(), reference_block_entries=()
        )
        assert _v1_rejection(empty, evidence).check == 2


def test_v1_fails_an_entry_missing_a_provenance_part(world, figures, tmp_path) -> None:
    answer = _answer(world, tmp_path, good_prose(figures))
    evidence = evidence_from(world)
    parts = (
        "metric_version",
        "graph_path_identifier",
        "policy_citation_identifier",
        "lineage_identifier",
    )
    for part in parts:
        blanked = dataclasses.replace(answer.claim_set[0], **{part: ""})
        planted = dataclasses.replace(
            answer, claim_set=(blanked, *answer.claim_set[1:])
        )
        rejected = _v1_rejection(planted, evidence)
        assert rejected.check == 3 and part in rejected.detail


def test_v1_fails_a_root_cause_without_path_or_citation(
    world, figures, tmp_path
) -> None:
    no_path = good_prose(figures).replace("[2][3]", "[3]")
    rejected = _rejected(world, tmp_path, no_path)
    assert rejected.check == 4 and "graph finding" in rejected.detail
    no_citation = good_prose(figures).replace("[2][3]", "[2]")
    rejected = _rejected(world, tmp_path / "two", no_citation)
    assert rejected.check == 4 and "policy citation" in rejected.detail

    # Review B3: an uncited causal claim, and a root cause worded without the
    # label, are both caught - the requirement is structural and unconditional.
    uncited = (
        f"The first-pass line denial rate was {figures['rate']} [1]. The cause is "
        "that the health system stopped submitting notifications."
    )
    for label, prose in (
        ("uncited causal claim", uncited),
        ("unlabelled, uncited", uncited.replace("The cause is that", "Root cause -")),
    ):
        rejected = _rejected(world, tmp_path / label, prose, calls=("rate",))
        assert rejected.check == 4, label
    # Structural in the other direction too: no label, but cited, passes.
    unlabelled = good_prose(figures).replace("Root cause:", "The cause is that")
    assert _answer(world, tmp_path / "unlabelled", unlabelled).claim_set


def test_v1_fails_a_figure_not_presented_by_its_tool(world, figures, tmp_path) -> None:
    # Through the harness: a figure no tool presented, marked as if it had been.
    fabricated = good_prose(figures).replace(f"{figures['rate']} [1]", "15% [1]")
    assert figures["rate"] != "15%"
    assert _rejected(world, tmp_path, fabricated).check == 5
    # A presented figure copied with something added in front is a DIFFERENT
    # figure: a sign, a currency prefix or a doubled sign must be part of the token
    # check 5 compares, or "-10.6%" would pass beside a tool that presented "10.6%"
    # (review B2: token widening, not only detection).
    answer = _answer(world, tmp_path / "base", good_prose(figures))
    evidence = evidence_from(world)
    for label, altered in (
        ("signed rate", f"-{figures['rate']} [1]"),
        ("positive-signed rate", f"+{figures['rate']} [1]"),
        ("letter-prefixed money", f"US{figures['money']} [2]"),
        ("doubled currency sign", f"${figures['money']} [2]"),
        # E37: the same glued forms, marked as if presented. Before the change
        # neither was a figure, so check 5 never compared it with the tool's.
        ("currency-code money", f"USD{figures['money'].lstrip('$')} [2]"),
        ("euro-code money", f"EUR{figures['money'].lstrip('$')} [2]"),
        ("colon-labelled rate", f"denials:{figures['rate'].rstrip('%')} [1]"),
    ):
        original = (
            f"{figures['rate']} [1]" if "rate" in label else (f"{figures['money']} [2]")
        )
        planted = dataclasses.replace(
            answer, prose=answer.prose.replace(original, altered)
        )
        assert planted.prose != answer.prose, label
        assert _v1_rejection(planted, evidence).check == 5, label
    # And the review's exact case, over a planted ledger: "15%[1]" beside "12.3%".
    # This fixture has no root-cause claim, so it is checked on the evaluation
    # path's terms (require_root_cause=False) to isolate check 5; the canonical
    # form of the same defect is the harness case just above.
    planted_evidence = {"[1]": ToolEvidence("[1]", "query_metric", "12.3%")}
    claim = GovernedClaim(
        "c", "a", "The rate was 15%[1].", "[1]", "4.2", "path:x", "citation:x", "lin-x"
    )
    answer = GovernedAnswer("a", "i", "The rate was 15%[1].", (claim,), (), "d")
    with pytest.raises(GovernedAnswerRejected) as raised:
        validate_governed_answer(answer, planted_evidence, require_root_cause=False)
    assert raised.value.check == 5
    # The same figure, correctly copied, passes: the check is exact, not hostile.
    passing = dataclasses.replace(answer, prose="The rate was 12.3%[1].")
    validate_governed_answer(passing, planted_evidence, require_root_cause=False)


# --- check 54 ----------------------------------------------------------------------


def test_non_numeric_claim_provenance_and_no_record_case(
    world, figures, tmp_path
) -> None:
    governed = world.executor.compute(
        GOVERNED_METRIC, GOVERNED_METRIC_VERSION, time_anchor=TimeAnchor.SERVICE_DATE
    )
    answers = {}
    for order in (
        ("rate", "absence", "policy", "money"),
        ("money", "absence", "policy", "rate"),
    ):
        prose = ordered_prose(figures, order)
        answers[order[0]] = _answer(world, tmp_path / order[0], prose, calls=order)
    rate_first, money_first = answers["rate"], answers["money"]
    for answer in (rate_first, money_first):
        by_marker = {claim.reference_marker: claim for claim in answer.claim_set}
        for marker in ("[3]", "[4]"):  # the finding and the citation
            # Version and lineage READ from the GOVERNED metric the claim explains.
            assert by_marker[marker].metric_version == governed.metric_version
            assert by_marker[marker].lineage_identifier == governed.lineage_identifier
        assert by_marker["[3]"].graph_path_identifier.startswith(
            "path:authorization_request"
        )
        assert by_marker["[4]"].policy_citation_identifier.startswith("citation:")
    # Review B4: the order the tools were called changes nothing a reader sees.
    assert money_first.prose == rate_first.prose
    assert money_first.reference_block_entries == rate_first.reference_block_entries
    assert money_first.prose_rendering_digest == rate_first.prose_rendering_digest

    # Control: the governed record was never retrieved - only the money one - so
    # the non-numeric claims are not emitted and the run fails.
    money_only = (
        f"It is costing us {figures['money']} [1]. Root cause: the prior-"
        "notification requirement was not met [2][3]."
    )
    rejected = _rejected(
        world, tmp_path / "none", money_only, calls=("money", "absence", "policy")
    )
    assert rejected.check == 2
    finding = evidence_from(world)["[3]"].absence_finding
    ledger = {
        "[1]": ToolEvidence("[1]", "traverse_graph", None, absence_finding=finding)
    }
    orphan = assemble_governed_answer(
        answer_identifier="a",
        iteration_identifier="i",
        prose="Root cause: not met [1].",
        evidence=ledger,
        retrieved=ledger,
    )
    assert orphan.claim_set == (), "no governed record retrieved: no claim is emitted"


# --- check 55: scan A1 ---------------------------------------------------------------

RECORD_NUMERIC_FIELDS = frozenset(
    {"numerator", "denominator", "unrounded_value", "amount_minor_units"}
)
LOSSY_CONVERSIONS = frozenset(
    {"round", "format", "int", "float", "str", "Decimal", "Fraction"}
)


def a1_sites(tree: ast.AST) -> list[tuple[str, int]]:
    """(enclosing function, line) of arithmetic or formatting on a record field.

    A CONSERVATIVE SYNTACTIC APPROXIMATION over the direct shape: attribute access
    of a record's numeric field inside arithmetic, `round`/`format`/a numeric
    conversion, or an f-string. A helper call, a dict or a tuple unpack escapes it,
    as `SD4` states. `repr` is lossless and permitted.
    """
    owner = enclosing_function_map(tree)
    parents = {
        child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)
    }
    sites = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Attribute) and node.attr in RECORD_NUMERIC_FIELDS):
            continue
        current: ast.AST = node
        while current in parents:
            parent = parents[current]
            if isinstance(
                parent, ast.BinOp | ast.UnaryOp | ast.AugAssign | ast.FormattedValue
            ):
                sites += [(owner[node], node.lineno)]
                break
            if isinstance(parent, ast.Call):
                name = parent.func.id if isinstance(parent.func, ast.Name) else ""
                if name in LOSSY_CONVERSIONS:
                    sites += [(owner[node], node.lineno)]
                break
            if isinstance(parent, ast.stmt):
                break
            current = parent
    return sites


def test_rounding_happens_only_in_present() -> None:
    allowlist = presentation_module.A1_ALLOWLIST  # read from the module
    assert allowlist == ("present",)
    inside, outside = [], []
    for path in unit_module_paths():
        for function, line in a1_sites(parse(path)):
            (inside if function in allowlist else outside).extend([(path.name, line)])
    assert outside == []
    assert inside, "non-vacuity: the scan sees present's own arithmetic"
    assert a1_sites(parse_source(PLANTED_RE_ROUNDING)) != []
    assert a1_sites(parse_source(PLANTED_LOSSLESS_REPR)) == []
    assert a1_sites(parse_source(PLANTED_PROGRESS_ORDINAL)) == []
