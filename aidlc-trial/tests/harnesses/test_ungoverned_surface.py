"""Checks 29-40: the ungoverned tool surface and its honesty rules (`BR1`, `BR2`).

Each check here guards a change that would make the ungoverned output look better
while making the finding worthless: a third tool, a reachable data dictionary, a
rate chosen among several, a branch on an extracted figure, a representative answer.
"""

from __future__ import annotations

import ast
import dataclasses
import typing
from pathlib import Path

import pytest

from meaninggate.foundations.answer_extraction import (
    extract_dollar_figure,
    extract_rate,
)
from meaninggate.foundations.run_record import OutcomeKind, RunIteration
from meaninggate.harnesses.ungoverned import (
    UNGOVERNED_TOOL_DESCRIPTORS,
    UngovernedAnswer,
    UngovernedQueryHarness,
    UngovernedSurfaceInvalid,
    UngovernedToolDescriptor,
    validate_ungoverned_surface,
)
from tests.harnesses._support import (
    PLANTED_BRANCH_ON_RATE,
    PLANTED_LOCAL_PERCENT_REGEX,
    PLANTED_REPRESENTATIVE_ACCESSOR,
    PLANTED_SPREAD_ASSERTION,
    UNIT_ROOT,
    FakeClock,
    ScriptedTransport,
    build_governed_world,
    confined_connection,
    dotted,
    empty_warehouse_file,
    header,
    import_closure,
    import_from_statements,
    open_store,
    parse,
    parse_source,
    path_for_module,
    scripted_client,
    text_response,
    tool_response,
    tool_specifications,
    unit_module_paths,
    unit_test_paths,
)
from tests.synthetic_data._u4_support import WITHHELD_FACT_FRAGMENTS

UNGOVERNED = UNIT_ROOT / "ungoverned.py"
GOVERNED = UNIT_ROOT / "governed.py"


@pytest.fixture
def connection(tmp_path: Path):
    handle = confined_connection(empty_warehouse_file(tmp_path))
    yield handle
    handle.close()


def _run(connection, tmp_path: Path, steps, iterations: int = 1):
    transport = ScriptedTransport(list(steps))
    store = open_store(tmp_path)
    harness = UngovernedQueryHarness(
        connection=connection,
        model_client=scripted_client(transport),
        store=store,
        header=header(),
        clock=FakeClock(),
        iteration_count=iterations,
    )
    return harness.run(), transport, store


# --- check 29 ----------------------------------------------------------------------


def test_ungoverned_surface_is_exactly_two_tools(connection, tmp_path: Path) -> None:
    assert UNGOVERNED_TOOL_DESCRIPTORS, "the descriptor set is empty"
    assert len(UNGOVERNED_TOOL_DESCRIPTORS) == 2
    validate_ungoverned_surface(UNGOVERNED_TOOL_DESCRIPTORS)
    _, transport, _ = _run(connection, tmp_path, [text_response("p-1", "No idea.")])
    sent = tool_specifications(transport.tool_sets[0])
    assert [spec["name"] for spec in sent] == ["run_query", "describe_schema"]

    planted = (
        *UNGOVERNED_TOOL_DESCRIPTORS,
        UngovernedToolDescriptor("lookup_definition", False, "a metric definition"),
    )
    with pytest.raises(UngovernedSurfaceInvalid):
        validate_ungoverned_surface(planted)


# --- checks 30-32 --------------------------------------------------------------------

GOVERNED_PREFIXES = (
    "meaninggate.semantic_layer",
    "meaninggate.ontology",
    "meaninggate.graph",
    "meaninggate.verification",
    "meaninggate.harnesses.governed",
    "meaninggate.harnesses.governed_terms",
    "meaninggate.harnesses.presentation",
)


def _governed(name: str) -> bool:
    return any(name == p or name.startswith(p + ".") for p in GOVERNED_PREFIXES)


def test_ungoverned_closure_reaches_no_governed_module() -> None:
    closure = import_closure(UNGOVERNED)
    assert "meaninggate.synthetic_data.warehouse" in closure, "non-vacuity"
    assert "meaninggate.foundations.model_client" in closure
    assert sorted(name for name in closure if _governed(name)) == []


ALLOWED_REGISTER_SYMBOLS = frozenset({"COLUMN_NAMES"})
REGISTER = "meaninggate.synthetic_data.column_register"


def register_violations(statements) -> list[str]:
    return [
        f"{path.name} imports {sorted(set(names) - ALLOWED_REGISTER_SYMBOLS)}"
        for path, module, names in statements
        if module == REGISTER and not set(names) <= ALLOWED_REGISTER_SYMBOLS
    ]


def test_only_column_names_is_imported_from_the_register(tmp_path: Path) -> None:
    closure = import_closure(UNGOVERNED)
    paths = [path_for_module(name) for name in sorted(closure)]
    statements = import_from_statements(p for p in paths if p is not None)
    register_imports = [s for s in statements if s[1] == REGISTER]
    assert register_imports, "non-vacuity: warehouse's own register import was found"
    assert register_violations(statements) == []
    # Nor is the whole module imported by name anywhere on the path.
    for path in (p for p in paths if p is not None):
        for node in ast.walk(parse(path)):
            if isinstance(node, ast.Import):
                assert REGISTER not in {a.name for a in node.names}, path

    planted = tmp_path / "planted.py"
    planted.write_text(f"from {REGISTER} import REGISTER_BY_COLUMN\n")
    found = register_violations(import_from_statements([planted]))
    assert found == ["planted.py imports ['REGISTER_BY_COLUMN']"]


def test_harnesses_share_no_import_edge_or_base_class() -> None:
    from meaninggate.harnesses.governed import GovernedToolHarness

    ungoverned_closure = import_closure(UNGOVERNED)
    governed_closure = import_closure(GOVERNED)
    assert "meaninggate.harnesses.ungoverned" in ungoverned_closure  # resolved
    assert "meaninggate.harnesses.governed" in governed_closure  # resolved
    assert "meaninggate.harnesses.governed" not in ungoverned_closure
    assert "meaninggate.harnesses.ungoverned" not in governed_closure
    shared = set(UngovernedQueryHarness.__mro__) & set(GovernedToolHarness.__mro__)
    assert shared == {object}
    # The only modules both harnesses reach inside this unit are the question and,
    # since unit runner SD1 step 5, the iteration progress event both report.
    shared_modules = {
        name
        for name in ungoverned_closure & governed_closure
        if name.startswith("meaninggate.harnesses.")
    }
    assert shared_modules == {
        "meaninggate.harnesses.question",
        "meaninggate.harnesses.progress",
    }
    # And the event module is itself a leaf: it reaches no harness, no adapter and
    # nothing governed, so sharing it adds no edge between the two harnesses.
    progress_closure = import_closure(UNIT_ROOT / "progress.py")
    assert {
        name for name in progress_closure if name.startswith("meaninggate.harnesses.")
    } == {"meaninggate.harnesses.progress"}
    assert not {
        name
        for name in progress_closure
        if name.startswith(("meaninggate.ontology", "meaninggate.semantic_layer"))
    }


# --- check 33 ----------------------------------------------------------------------


def assert_answered_without_rate(
    iteration: RunIteration, answer: UngovernedAnswer
) -> None:
    assert iteration.outcome_kind is OutcomeKind.ANSWERED
    assert iteration.error_class is None
    assert answer.extracted_rate is None
    assert answer.answer_text == iteration.answer_value


HEDGE = "I cannot tell which of these columns defines a denial, so I will not guess."


def test_an_answer_with_no_rate_is_recorded_answered(
    connection, tmp_path: Path
) -> None:
    outcome, _, store = _run(connection, tmp_path, [text_response("p-1", HEDGE)])
    (iteration,) = store.read().iterations
    (answer,) = outcome.answers
    assert_answered_without_rate(iteration, answer)
    assert iteration.answer_value == HEDGE, "the prose is kept verbatim"
    # Control: the same answer classified as ERROR is caught by the assertion.
    wrong = dataclasses.replace(iteration, outcome_kind=OutcomeKind.ERROR)
    with pytest.raises(AssertionError):
        assert_answered_without_rate(wrong, answer)


# --- checks 34 and 35 ----------------------------------------------------------------


def test_extraction_takes_one_figure_or_none() -> None:
    assert extract_rate("The denial rate was 34.5% last quarter.") == 34.5
    assert extract_rate("Header grain gives 34.5%, line grain gives 11.2%.") is None
    assert extract_rate(HEDGE) is None
    assert extract_dollar_figure("That is costing us $4.7M.") == 470_000_000
    assert extract_dollar_figure("Somewhere between $1.2M and $4.7M.") is None


_REGEX_FUNCTIONS = frozenset(
    {"compile", "search", "match", "fullmatch", "findall", "finditer", "sub", "split"}
)


#: The one percent-bearing pattern this unit may hold, and why: `V1`'s tokeniser
#: FINDS figure tokens in governed prose so they can be compared, as strings, with
#: the presented strings. It never yields a number, so it is not an extractor; the
#: guard below asserts no match in that module is ever converted to one.
V1_TOKENISER = ("governed.py", "_FIGURE")
NUMERIC_CONVERSIONS = frozenset({"float", "int", "Decimal", "Fraction"})


def percentage_regexes(tree: ast.AST, filename: str = "") -> list[str]:
    """Percent-bearing regex literals, except the one named V1 tokeniser."""
    allowed: set[int] = set()
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Assign)
            and (filename, getattr(node.targets[0], "id", "")) == V1_TOKENISER
        ):
            allowed |= {id(child) for child in ast.walk(node.value)}
    found = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and id(node) not in allowed
            and isinstance(node.func, ast.Attribute)
            and dotted(node.func.value) == "re"
            and node.func.attr in _REGEX_FUNCTIONS
            and node.args
        ):
            text = "".join(
                part.value
                for part in ast.walk(node.args[0])
                if isinstance(part, ast.Constant) and isinstance(part.value, str)
            )
            if "%" in text or "percent" in text.lower():
                found += [text]
    return found


def match_groups_converted_to_numbers(tree: ast.AST) -> list[int]:
    return [
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in NUMERIC_CONVERSIONS
        and any(
            isinstance(child, ast.Attribute) and child.attr == "group"
            for argument in node.args
            for child in ast.walk(argument)
        )
    ]


def test_this_unit_has_no_extractor_of_its_own() -> None:
    for path in unit_module_paths():
        assert percentage_regexes(parse(path), path.name) == [], path.name
    assert percentage_regexes(parse_source(PLANTED_LOCAL_PERCENT_REGEX)) != []
    # The allowlisted tokeniser exists (non-vacuity) and nothing turns it into a number.
    governed = parse(GOVERNED)
    assert any(
        isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "_FIGURE"
        for n in governed.body
    )
    assert match_groups_converted_to_numbers(governed) == []
    assert match_groups_converted_to_numbers(
        parse_source("def f(m):\n    return float(m.group(1))\n")
    ) == [2]
    # The call resolves to the ONE shared function, U2's.
    imports = import_from_statements([UNGOVERNED])
    assert (
        UNGOVERNED,
        "meaninggate.foundations.answer_extraction",
        ("extract_dollar_figure", "extract_rate"),
    ) in imports
    tree = parse(UNGOVERNED)
    called = {
        node.func.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }
    assert {"extract_rate", "extract_dollar_figure"} <= called


# --- check 36 ----------------------------------------------------------------------

EXTRACTORS = frozenset({"extract_rate", "extract_dollar_figure"})
EXTRACTED_ATTRIBUTES = frozenset({"extracted_rate", "extracted_dollar_figure"})


#: Calls that carry a figure through unchanged or aggregate it. Any OTHER call is a
#: boundary: an object built with an extracted figure among its arguments is not
#: the figure, and branching on that object is not branching on the figure.
PASSTHROUGH_CALLS = frozenset(
    {"list", "tuple", "float", "int", "round", "abs", "iter", "next", "reversed"}
)


def _derives_from_extractor(node: ast.AST, tainted: set[str]) -> bool:
    """True when `node`'s VALUE is an extracted figure, or computed from one."""
    if isinstance(node, ast.Call):
        name = (
            node.func.id
            if isinstance(node.func, ast.Name)
            else (node.func.attr if isinstance(node.func, ast.Attribute) else "")
        )
        if name in EXTRACTORS:
            return True
        if name in PASSTHROUGH_CALLS or name in AGGREGATES:
            return any(
                _derives_from_extractor(a, tainted)
                for a in [*node.args, *(k.value for k in node.keywords)]
            )
        return False
    if isinstance(node, ast.Attribute):
        return node.attr in EXTRACTED_ATTRIBUTES
    if isinstance(node, ast.Name):
        return node.id in tainted
    if isinstance(node, ast.Lambda | ast.FunctionDef):
        return False
    return any(
        _derives_from_extractor(child, tainted) for child in ast.iter_child_nodes(node)
    )


def extractor_tainted_names(tree: ast.AST) -> set[str]:
    """Names bound, directly or through another tainted name, from the extractor."""
    tainted: set[str] = set()
    changed = True
    while changed:
        changed = False
        for node in ast.walk(tree):
            targets: list[ast.AST] = []
            value: ast.AST | None = None
            if isinstance(node, ast.Assign):
                targets, value = list(node.targets), node.value
            elif isinstance(node, ast.AnnAssign | ast.AugAssign | ast.NamedExpr):
                targets, value = [node.target], node.value
            elif isinstance(node, ast.comprehension):
                targets, value = [node.target], node.iter
            if value is None or not _derives_from_extractor(value, tainted):
                continue
            for target in targets:
                for name in ast.walk(target):
                    if isinstance(name, ast.Name) and name.id not in tainted:
                        tainted.add(name.id)
                        changed = True
    return tainted


def branches_on_extracted_figures(tree: ast.AST) -> list[int]:
    tainted = extractor_tainted_names(tree)
    lines = []
    for node in ast.walk(tree):
        tests: list[ast.AST] = []
        if isinstance(node, ast.If | ast.While | ast.IfExp):
            tests = [node.test]
        elif isinstance(node, ast.Assert):
            tests = [node.test]
        elif isinstance(node, ast.comprehension):
            tests = list(node.ifs)
        elif isinstance(node, ast.Match):
            tests = [node.subject]
        elif isinstance(node, ast.Compare | ast.BoolOp):
            tests = [node]
        if any(_derives_from_extractor(test, tainted) for test in tests):
            lines += [node.lineno]
    return sorted(set(lines))


def test_no_branch_on_an_extracted_figure() -> None:
    tree = parse(UNGOVERNED)
    called = [
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Name)
        and n.func.id in EXTRACTORS
    ]
    assert len(called) == 2, "non-vacuity: the scan sees the extractor calls"
    for path in unit_module_paths():
        assert branches_on_extracted_figures(parse(path)) == [], path.name
    assert branches_on_extracted_figures(parse_source(PLANTED_BRANCH_ON_RATE)) != []


# --- check 37 ----------------------------------------------------------------------

AGGREGATES = frozenset(
    {
        "len",
        "set",
        "frozenset",
        "max",
        "min",
        "sum",
        "sorted",
        "Counter",
        "median",
        "mean",
        "stdev",
        "pstdev",
        "variance",
        "quantiles",
        "mode",
    }
)


def _aggregate_calls(node: ast.AST) -> list[ast.Call]:
    return [
        child
        for child in ast.walk(node)
        if isinstance(child, ast.Call)
        and (
            (isinstance(child.func, ast.Name) and child.func.id in AGGREGATES)
            or (isinstance(child.func, ast.Attribute) and child.func.attr in AGGREGATES)
        )
    ]


def distribution_shape_assertions(tree: ast.AST) -> tuple[list[int], int]:
    """(flagged assertion lines, aggregate assertions seen at all).

    Scoped to operands that derive from the EXTRACTOR'S OUTPUT. A distinct-count
    assertion over identifiers or timestamps is not a statement about the
    distribution and is not flagged.
    """
    flagged, seen = [], 0
    for function in (n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)):
        tainted = extractor_tainted_names(function)
        for node in ast.walk(function):
            if not isinstance(node, ast.Assert):
                continue
            aggregates = _aggregate_calls(node.test)
            seen += bool(aggregates)
            if any(
                _derives_from_extractor(argument, tainted)
                for call in aggregates
                for argument in [*call.args, *(k.value for k in call.keywords)]
            ):
                flagged += [node.lineno]
    return flagged, seen


def test_no_test_asserts_the_distribution_shape() -> None:
    paths = unit_test_paths()
    assert Path(__file__) in paths
    for path in paths:
        flagged, _ = distribution_shape_assertions(parse(path))
        assert flagged == [], path.name
    planted, _ = distribution_shape_assertions(parse_source(PLANTED_SPREAD_ASSERTION))
    assert planted != []
    # Scoped: checks 21 and 25 DO make distinct-count assertions, and they are
    # seen by the scan and not flagged.
    measurement = parse(
        UNIT_ROOT.parents[1] / "tests" / "harnesses" / "test_measurement.py"
    )
    for name in (
        "test_a_full_scripted_run_passes_the_completed_run_invariants",
        "test_each_iteration_takes_one_clock_reading",
    ):
        (function,) = [
            n
            for n in ast.walk(measurement)
            if isinstance(n, ast.FunctionDef) and n.name == name
        ]
        flagged, seen = distribution_shape_assertions(
            ast.Module(body=[function], type_ignores=[])
        )
        assert seen >= 1, f"{name} makes no aggregate assertion; the control is vacuous"
        assert flagged == [], name


# --- check 38 ----------------------------------------------------------------------


def single_answer_accessors(cls: type) -> list[str]:
    found = []
    for name, member in vars(cls).items():
        if name.startswith("_"):
            continue
        function = member.fget if isinstance(member, property) else member
        if not callable(function):
            continue
        hints = typing.get_type_hints(function)
        if hints.get("return") is UngovernedAnswer:
            found += [name]
    return found


def test_no_accessor_returns_a_single_ungoverned_answer() -> None:
    public = [name for name in vars(UngovernedQueryHarness) if not name.startswith("_")]
    assert {"run", "run_query", "describe_schema", "capability_line"} <= set(public)
    assert single_answer_accessors(UngovernedQueryHarness) == []
    namespace: dict[str, object] = {}
    exec(PLANTED_REPRESENTATIVE_ACCESSOR, namespace)  # noqa: S102 - planted, in memory
    planted = namespace["Planted"]
    assert isinstance(planted, type)
    assert single_answer_accessors(planted) == ["representative_answer"]


# --- checks 39 and 40 -----------------------------------------------------------------

BAD_QUERY = "SELECT nonexistent_column FROM CLM_LN_FACT"
GOOD_QUERY = "SELECT COUNT(*) FROM CLM_LN_FACT"


def test_authored_query_is_recorded_when_it_failed(connection, tmp_path: Path) -> None:
    _, _, store = _run(
        connection,
        tmp_path,
        [
            tool_response("p-1", "run_query", {"sql": BAD_QUERY}),
            text_response("p-2", "The query failed, so I cannot give a rate."),
        ],
    )
    (iteration,) = store.read().iterations
    assert iteration.authored_query_text == BAD_QUERY

    # BR2.7's first clause: a query that RAN is preferred over a later failure.
    _, _, store_two = _run(
        connection,
        tmp_path / "two",
        [
            tool_response("p-3", "run_query", {"sql": GOOD_QUERY}),
            tool_response("p-4", "run_query", {"sql": BAD_QUERY}),
            text_response("p-5", "Zero rows."),
        ],
    )
    assert store_two.read().iterations[0].authored_query_text == GOOD_QUERY

    # Control: a loop that authors no query records null.
    _, _, store_three = _run(
        connection, tmp_path / "three", [text_response("p-6", "No query needed.")]
    )
    assert store_three.read().iterations[0].authored_query_text is None


def test_engine_error_returns_to_the_model(connection, tmp_path: Path) -> None:
    outcome, transport, store = _run(
        connection,
        tmp_path,
        [
            tool_response("p-1", "run_query", {"sql": BAD_QUERY}),
            text_response("p-2", "The column does not exist. Root cause: unknown."),
        ],
    )
    assert transport.calls == 2, "the iteration did not end at the engine error"
    assert "Tool result 1:\nERROR: BinderException" in transport.prompts[1]
    (iteration,) = store.read().iterations
    assert iteration.outcome_kind is OutcomeKind.ANSWERED
    assert iteration.provider_request_identifier == "p-2"
    assert outcome.answers[0].root_cause_statement == "unknown."


# --- loop-back 1 step 53 / AC7.3.7: one recorded warehouse-only attempt -------------


@pytest.fixture(scope="module")
def governed_world():
    return build_governed_world()


def withheld_fact_mentions(column_names, rows) -> list[str]:
    """Every column name or value that betrays one of U3's three withheld facts.

    Held to `_u4_support.WITHHELD_FACT_FRAGMENTS`, the SAME list U3's check 29
    holds the warehouse's columns to, so this check cannot drift from it.
    """
    texts = [
        *column_names,
        *(row.provider_tax_identifier for row in rows),
        *(str(row.denied_line_count) for row in rows),
    ]
    return [
        f"{text} matches {fragment}"
        for text in texts
        for fragment in WITHHELD_FACT_FRAGMENTS
        if fragment in text.upper()
    ]


def test_the_warehouse_only_absence_attempt_returns_providers_and_counts_only(
    governed_world, tmp_path: Path
) -> None:
    """`AC7.3.7` (loop-back 1 step 53): the most a warehouse-only analyst can do.

    The question is why the denials happened. The warehouse has no column for a
    notification, a cohort, an authorization request, a contract term or a parent
    health system - U3's `test_no_column_represents_the_three_withheld_facts` is
    what keeps it that way - so the best fixed query available returns providers
    and denied-line counts and NOTHING that names the cause.

    The governed side, over the SAME world, does conclude: `conclude_from_absence`
    returns a finding with its accountable party. That contrast is the point, and
    both halves are asserted here rather than described.

    Negative control: a planted result carrying a `NOTIFICATION_MISSING` column
    fails the same predicate, so the predicate is not vacuous.
    """
    from meaninggate.harnesses.governed_terms import GovernedCohort
    from meaninggate.harnesses.ungoverned import (
        BEST_EFFORT_ABSENCE_QUERY,
        ProviderDeniedLineCount,
        run_best_effort_absence_query,
    )
    from meaninggate.ontology.traversal import AbsenceQuery, ExpectedRelation
    from meaninggate.synthetic_data.warehouse import ClaimWarehouse

    warehouse = ClaimWarehouse(tmp_path / "world.duckdb")
    warehouse.load(governed_world.world)
    connection = warehouse.open_confined_connection()
    try:
        result = run_best_effort_absence_query(connection)
    finally:
        connection.close()

    assert result.column_names == ("PROV_TIN", "DNL_LN_CNT"), (
        "the projection is the query's own two columns"
    )
    assert len(result.rows) >= 1, "the small world has authorization-defect denials"
    assert all(isinstance(row.denied_line_count, int) for row in result.rows)
    assert withheld_fact_mentions(result.column_names, result.rows) == []
    assert "ORDER BY" in BEST_EFFORT_ABSENCE_QUERY, "a total ordering, per project.md"
    counts = [
        (-row.denied_line_count, row.provider_tax_identifier) for row in result.rows
    ]
    assert counts == sorted(counts), "count descending, then the grouping key"

    finding = governed_world.traversal.conclude_from_absence(
        AbsenceQuery(
            expected_relation=ExpectedRelation.AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER,
            cohort_identifier=governed_world.bindings.cohort_identifier(
                GovernedCohort.ADVANCED_IMAGING_NOTIFICATION_COHORT
            ),
        )
    )
    assert finding is not None, "the governed path concludes where the warehouse cannot"
    assert finding.accountable_party

    planted = (ProviderDeniedLineCount("TIN000093", 1),)
    assert withheld_fact_mentions(("PROV_TIN", "NOTIFICATION_MISSING"), planted) != []
