"""Checks 56-63: determinism, presentation, isolation and the default path.

Check 61 is the proof that a prospective customer can clone and see green with no
credentials: it runs the WHOLE default selection in a child interpreter with every
credential source removed and socket creation refused. It roughly doubles the
default command's time, which `cicd-pipeline.md` records as the accepted cost.
Checks 61 and 62 each start one child and deselect BOTH by node ID, so neither can
recurse; no environment sentinel is used, so nothing a developer's shell leaks can
make the top-level run skip them.
"""

from __future__ import annotations

import ast
import dataclasses
import re
import subprocess
import sys
from pathlib import Path

import pytest

from meaninggate.harnesses.governed import (
    GOVERNED_TOOL_DESCRIPTORS,
    GovernedAnswer,
    GovernedAnswerRejected,
    GovernedToolDescriptor,
    GovernedToolHarness,
    build_governed_capability_line,
)
from meaninggate.harnesses.question import CANONICAL_QUESTION
from meaninggate.harnesses.ungoverned import (
    DECLARED_ANSWER_INSTRUCTION,
    UNGOVERNED_TOOL_DESCRIPTORS,
    UngovernedQueryHarness,
    UngovernedToolDescriptor,
    build_ungoverned_capability_line,
)
from meaninggate.synthetic_data.column_register import COLUMN_NAMES
from meaninggate.synthetic_data.records import AdjustmentGroupCode, ClaimStatusCode
from meaninggate.synthetic_data.warehouse import TABLE_NAME
from tests.harnesses._support import (
    PLANTED_RECORDED_RESPONSE_READ,
    REPO_ROOT,
    RUN_RECORD_IDENTIFIER,
    UNIT_ROOT,
    FakeClock,
    ScriptedTransport,
    build_governed_world,
    canonical_governed_steps,
    confined_connection,
    dotted,
    empty_warehouse_file,
    header,
    import_closure,
    imported_module_names,
    open_store,
    parse,
    parse_source,
    scripted_client,
    text_response,
    tool_response,
    unit_module_paths,
    unit_test_paths,
)

THIS_FILE = "tests/harnesses/test_determinism.py"
CHECK_61 = f"{THIS_FILE}::test_default_selection_needs_no_credentials_or_network"
CHECK_62 = f"{THIS_FILE}::test_unit_tests_pass_in_reverse_order_and_read_no_recordings"
#: What check 61's child deselects (unit runner SD1 step 6, decided Q10). The runner's
#: default-world module runs the 20,000-claim world under its own guard, which already
#: proves what this child would re-prove, so it runs once per default pass.
CHECK_61_DESELECTED: tuple[str, ...] = (
    CHECK_61,
    CHECK_62,
    "tests/runner/test_default_world.py",
)
RATE_CALL = {"metric": "first_pass_line_denial_rate", "time_anchor": "service_date"}


@pytest.fixture(scope="module")
def world():
    return build_governed_world()


@pytest.fixture(scope="module")
def rate_figure(world) -> str:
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


def _governed(world, transport, tmp_path: Path, runs: int = 3, progress=False):
    return GovernedToolHarness(
        model_client=scripted_client(transport),
        store=open_store(tmp_path),
        header=header(),
        clock=FakeClock(),
        registry=world.registry,
        executor=world.executor,
        traversal=world.traversal,
        term_bindings=world.bindings,
        run_count=runs,
        report_progress=progress,
    )


def governed_run(run: int, rate_figure: str, suffix: str = "") -> list:
    """A canonical conversation; `suffix` is appended to the final prose."""
    steps = canonical_governed_steps(run, rate_figure)
    final = dict(steps[-1])
    final["text"] = final["text"] + suffix
    return [*steps[:-1], final]


# --- check 56 ----------------------------------------------------------------------


def test_three_governed_runs_give_one_digest(world, rate_figure, tmp_path) -> None:
    steps = [s for run in range(3) for s in governed_run(run, rate_figure)]
    answers = _governed(world, ScriptedTransport(steps), tmp_path).run()
    digests = {answer.prose_rendering_digest for answer in answers}
    assert len(answers) == 3 and len(digests) == 1
    assert len({answer.governed_answer_identifier for answer in answers}) == 3

    # Control: a planted per-run variation in the prose changes the digest.
    words = ("one", "two", "three")
    varied = [
        s
        for run in range(3)
        for s in governed_run(run, rate_figure, f" This is run {words[run]}.")
    ]
    varied_answers = _governed(world, ScriptedTransport(varied), tmp_path / "v").run()
    assert len({a.prose_rendering_digest for a in varied_answers}) == 3

    # Control (review B3): three runs that exhaust the turn ceiling are FAILED
    # runs. None is recorded as answered, so no shared digest of three empty
    # answers can exist for U8's identity check to pass on. Each leaves exactly one
    # ERROR iteration (refusal-evaluation BR3.10(4)), and none an answered one.
    from meaninggate.foundations.run_record import OutcomeKind
    from meaninggate.harnesses.governed import (
        TURN_CEILING,
        GovernedTurnCeilingExhausted,
    )

    for run in range(3):
        stalled = [
            tool_response(f"c{run}-{n}", "list_metrics", {"listing": "all"})
            for n in range(TURN_CEILING)
        ]
        harness = _governed(world, ScriptedTransport(stalled), tmp_path / f"c{run}")
        with pytest.raises(GovernedTurnCeilingExhausted):
            harness.run()
        iterations = harness_store_iterations(tmp_path / f"c{run}")
        assert [i.outcome_kind for i in iterations] == [OutcomeKind.ERROR]
        assert not any(i.outcome_kind is OutcomeKind.ANSWERED for i in iterations)


def harness_store_iterations(directory: Path) -> tuple:
    from meaninggate.foundations.run_record import RunRecordStore

    return RunRecordStore(directory / "run-record.jsonl").read().iterations


# --- check 57 ----------------------------------------------------------------------


def claim_order_violations(answer: GovernedAnswer) -> list[str]:
    """The ordering key - first marker position - must be unique and increasing."""
    positions = [answer.prose.find(c.reference_marker) for c in answer.claim_set]
    problems = []
    if len(set(positions)) != len(positions):
        problems += ["two claims share an ordering key"]
    if positions != sorted(positions):
        problems += ["claims are not in first-appearance order"]
    return problems


def test_claim_set_is_totally_ordered(world, rate_figure, tmp_path) -> None:
    prose = (
        f"The rate was {rate_figure} [1]. Root cause: the prior-notification "
        "requirement was not met [2][3]."
    )
    steps = [
        tool_response("g-1", "query_metric", RATE_CALL),
        tool_response(
            "g-2",
            "traverse_graph",
            {
                "expected_relation": "authorization_request_for_cohort_member",
                "cohort": "advanced_imaging_notification_cohort",
            },
        ),
        tool_response(
            "g-3", "search_policy", {"topic": "advanced_imaging_prior_notification"}
        ),
        text_response("g-4", prose),
    ]
    (answer,) = _governed(world, ScriptedTransport(steps), tmp_path, runs=1).run()
    assert len(answer.claim_set) == 3
    assert claim_order_violations(answer) == []
    duplicate = dataclasses.replace(
        answer,
        claim_set=(answer.claim_set[0], answer.claim_set[0], *answer.claim_set[1:]),
    )
    assert "two claims share an ordering key" in claim_order_violations(duplicate)


# --- check 58 ----------------------------------------------------------------------

_QUESTION = re.compile(r"Question:\n(.*?)\n\n", re.DOTALL)


def columns_named(question: str) -> list[str]:
    return [name for name in COLUMN_NAMES if name in question]


#: The single capitals `DECLARED_ANSWER_INSTRUCTION` may hold: the magnitude letters of
#: a dollar figure. Every other single capital could be a warehouse code value - the
#: adjustment types are `D`, `P` and `R` - and is reported.
MAGNITUDE_LETTERS = frozenset({"K", "M", "B"})


def schema_vocabulary_named(text: str) -> list[str]:
    """Every column, table or code value `text` names, and every digit it holds.

    Phase 19 (plan step 169): the ungoverned-only answer instruction is held to the
    question's `VC-7` rule and more. No column and no table, as for the question; no
    group-code or claim-status-code value; no single capital but a magnitude letter;
    and no digit, which covers every CLP02, CARC and procedure code value and also
    means the instruction offers no figure for an agent to anchor on.
    """
    found = columns_named(text)
    if TABLE_NAME in text:
        found.append(TABLE_NAME)
    codes = {code.value for code in AdjustmentGroupCode} | {
        code.value for code in ClaimStatusCode
    }
    tokens = re.findall(r"[A-Za-z0-9_]+", text)
    found += [token for token in tokens if token in codes]
    found += [
        token
        for token in tokens
        if len(token) == 1 and token.isupper() and token not in MAGNITUDE_LETTERS
    ]
    found += re.findall(r"\d", text)
    return found


def test_both_harnesses_ask_one_question_naming_no_column(world, tmp_path) -> None:
    ungoverned_transport = ScriptedTransport([text_response("u-1", "I do not know.")])
    connection = confined_connection(empty_warehouse_file(tmp_path))
    try:
        UngovernedQueryHarness(
            connection=connection,
            model_client=scripted_client(ungoverned_transport),
            store=open_store(tmp_path / "u"),
            header=header(),
            clock=FakeClock(),
            iteration_count=1,
        ).run()
    finally:
        connection.close()
    governed_transport = ScriptedTransport([text_response("g-1", "I do not know.")])
    # The canonical governed run REJECTS an answer with no claim (review B3); the
    # prompt it was sent is what this check compares.
    with pytest.raises(GovernedAnswerRejected):
        _governed(world, governed_transport, tmp_path / "g", runs=1).run()

    (ungoverned_question,) = _QUESTION.findall(ungoverned_transport.prompts[0])
    (governed_question,) = _QUESTION.findall(governed_transport.prompts[0])
    assert ungoverned_question.encode() == governed_question.encode()
    assert governed_question.encode() == CANONICAL_QUESTION.encode()
    assert len(COLUMN_NAMES) == 17
    assert columns_named(CANONICAL_QUESTION) == []
    assert columns_named("What share of CLP02_CD 4 lines were denied?") == ["CLP02_CD"]

    # Phase 19: the ungoverned-only instruction reaches that prompt alone, and names
    # nothing from the schema. One planted control per family the scan catches.
    assert DECLARED_ANSWER_INSTRUCTION in ungoverned_transport.prompts[0]
    assert DECLARED_ANSWER_INSTRUCTION not in governed_transport.prompts[0]
    assert schema_vocabulary_named(DECLARED_ANSWER_INSTRUCTION) == []
    assert schema_vocabulary_named("Read DNL_FLG first.") == ["DNL_FLG"]
    assert schema_vocabulary_named(f"Query {TABLE_NAME} once.") == [TABLE_NAME]
    assert schema_vocabulary_named("Count the CO lines.") == ["CO"]
    assert schema_vocabulary_named("Lines of type D are denials.") == ["D"]
    assert schema_vocabulary_named("Rate: 12.6%") == ["1", "2", "6"]


# --- check 59 ----------------------------------------------------------------------


def test_capability_lines_are_generated_ascii_and_comparable(world, tmp_path) -> None:
    client = scripted_client(ScriptedTransport([]))
    ungoverned = build_ungoverned_capability_line(client, UNGOVERNED_TOOL_DESCRIPTORS)
    governed = build_governed_capability_line(
        client, GOVERNED_TOOL_DESCRIPTORS, len(world.registry.definitions)
    )
    for line in (*ungoverned.render(), *governed.render()):
        assert line.isascii() and len(line) <= 80, line
    assert (ungoverned.model_identifier, ungoverned.temperature) == (
        governed.model_identifier,
        governed.temperature,
    )
    assert ungoverned.definitions_available != governed.definitions_available
    assert ungoverned.tool_names == ("run_query", "describe_schema")
    assert len(governed.tool_names) == 4
    assert "7 metric definitions" in governed.definitions_available
    # The harnesses' own lines are these generated lines.
    assert (
        _governed(world, ScriptedTransport([]), tmp_path).capability_line() == governed
    )

    # Control: adding a descriptor changes the generated line, on both sides.
    extra_governed = GovernedToolDescriptor("peek", ("MetricName",), "X", "y")
    assert (
        build_governed_capability_line(
            client, (*GOVERNED_TOOL_DESCRIPTORS, extra_governed), 7
        ).render()
        != governed.render()
    )
    extra_ungoverned = UngovernedToolDescriptor("peek", False, "y")
    assert (
        build_ungoverned_capability_line(
            client, (*UNGOVERNED_TOOL_DESCRIPTORS, extra_ungoverned)
        ).render()
        != ungoverned.render()
    )


# --- check 60 ----------------------------------------------------------------------


def _full_run(world, rate_figure, tmp_path: Path, progress: bool):
    steps = [text_response(f"u{n}", f"{n}.5%") for n in range(20)]
    steps += [s for run in range(3) for s in governed_run(run, rate_figure)]
    transport = ScriptedTransport(steps)
    client = scripted_client(transport)
    store = open_store(tmp_path)
    connection = confined_connection(empty_warehouse_file(tmp_path))
    try:
        UngovernedQueryHarness(
            connection=connection,
            model_client=client,
            store=store,
            header=header(),
            clock=FakeClock(),
            report_progress=progress,
        ).run()
    finally:
        connection.close()
    GovernedToolHarness(
        model_client=client,
        store=store,
        header=header(),
        clock=FakeClock(),
        registry=world.registry,
        executor=world.executor,
        traversal=world.traversal,
        term_bindings=world.bindings,
        report_progress=progress,
    ).run()
    return store


def test_progress_goes_to_stderr_and_is_silent_by_default(
    world, rate_figure, tmp_path, capsys
) -> None:
    store = _full_run(world, rate_figure, tmp_path / "on", progress=True)
    captured = capsys.readouterr()
    lines = captured.err.splitlines()
    assert captured.out == ""
    assert len([line for line in lines if line.startswith("[ungoverned]")]) == 20
    assert len([line for line in lines if line.startswith("[governed]")]) == 3
    assert all(line.isascii() and len(line) <= 80 for line in lines)
    record = store.path.read_text(encoding="utf-8")
    assert all(line not in record for line in lines), "progress never enters the record"

    _full_run(world, rate_figure, tmp_path / "off", progress=False)
    silent = capsys.readouterr()
    assert silent.err == "" and silent.out == ""


# --- check 61 ----------------------------------------------------------------------

SOCKET_GUARD = """
import os
import socket
import sys


def _refuse(*args, **kwargs):
    raise OSError("MEANINGGATE-SOCKET-GUARD: network access is refused in this run")


class _RefusedSocket(socket.socket):
    def __init__(self, *args, **kwargs):
        _refuse()


socket.socket = _RefusedSocket
socket.create_connection = _refuse
_report = os.environ.get("MEANINGGATE_GUARD_REPORT")
if _report and not os.path.exists(_report):
    with open(_report, "w", encoding="ascii") as handle:
        handle.write(f"{sys.prefix}\\n{sys.version_info[0]}.{sys.version_info[1]}\\n")
"""

PLANTED_LIVE_TEST = """
import socket

import pytest


@pytest.mark.live_model
def test_planted_live_call():
    socket.create_connection(("bedrock-runtime.us-east-1.amazonaws.com", 443))
"""


def _guarded_environment(tmp_path: Path) -> dict[str, str]:
    guard = tmp_path / "guard"
    guard.mkdir(exist_ok=True)
    (guard / "sitecustomize.py").write_text(SOCKET_GUARD)
    empty = tmp_path / "empty-aws-file"
    empty.write_text("")
    # Built from nothing: no AWS_* variable of the developer's shell reaches it.
    return {
        "PATH": "/usr/bin:/bin",
        "HOME": str(tmp_path),
        "PYTHONPATH": f"{guard}:{REPO_ROOT}",
        "PYTHONDONTWRITEBYTECODE": "1",
        "AWS_CONFIG_FILE": str(empty),
        "AWS_SHARED_CREDENTIALS_FILE": str(empty),
        "AWS_EC2_METADATA_DISABLED": "true",
        "MEANINGGATE_GUARD_REPORT": str(tmp_path / "guard-report.txt"),
    }


def test_default_selection_needs_no_credentials_or_network(tmp_path) -> None:
    environment = _guarded_environment(tmp_path)
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-p",
            "no:cacheprovider",
            "-q",
            *(part for node in CHECK_61_DESELECTED for part in ("--deselect", node)),
        ],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        env=environment,
        timeout=1500,
        check=False,
    )
    assert completed.returncode == 0, (
        completed.stdout[-4000:] + completed.stderr[-2000:]
    )
    assert re.search(r"\d+ passed", completed.stdout)
    prefix, version = (tmp_path / "guard-report.txt").read_text().splitlines()
    assert Path(prefix) == REPO_ROOT / ".venv", "the child ran under the project venv"
    major, minor = (int(part) for part in version.split("."))
    assert (major, minor) >= (3, 11)

    # Control: a live-marked test run the same way FAILS on the guard - so the
    # guard is armed in the child, and the green run above means something.
    planted = tmp_path / "test_planted_live.py"
    planted.write_text(PLANTED_LIVE_TEST)
    live = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-p",
            "no:cacheprovider",
            "-q",
            "-c",
            str(REPO_ROOT / "pyproject.toml"),
            "--rootdir",
            str(REPO_ROOT),
            "-m",
            "live_model",
            str(planted),
        ],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        env=environment,
        timeout=300,
        check=False,
    )
    assert live.returncode != 0
    assert "MEANINGGATE-SOCKET-GUARD" in live.stdout + live.stderr


# --- check 62 ----------------------------------------------------------------------

RECORDING_READS = frozenset(
    {"open", "io.open", "json.load", "pickle.load", "pickle.loads"}
)
RECORDING_METHODS = frozenset({"read_text", "read_bytes"})


def recording_reads(tree: ast.AST) -> list[str]:
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = dotted(node.func)
            method = node.func.attr if isinstance(node.func, ast.Attribute) else ""
            if (
                name in RECORDING_READS
                or method in RECORDING_METHODS
                or (method == "open" and name != "open")
            ):
                found += [f"{name or method}() at line {node.lineno}"]
        elif isinstance(node, ast.Import):
            found += [f"import {a.name}" for a in node.names if a.name == "pickle"]
    return found


def test_unit_tests_pass_in_reverse_order_and_read_no_recordings(tmp_path) -> None:
    for path in unit_module_paths():
        assert recording_reads(parse(path)) == [], path.name
    assert recording_reads(parse_source(PLANTED_RECORDED_RESPONSE_READ)) != []

    files = [str(path.relative_to(REPO_ROOT)) for path in reversed(unit_test_paths())]
    assert len(files) >= 8
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-p",
            "no:cacheprovider",
            "-q",
            "--deselect",
            CHECK_61,
            "--deselect",
            CHECK_62,
            *files,
        ],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        env={
            "PATH": "/usr/bin:/bin",
            "HOME": str(tmp_path),
            "PYTHONPATH": str(REPO_ROOT),
            "PYTHONDONTWRITEBYTECODE": "1",
        },
        timeout=900,
        check=False,
    )
    assert completed.returncode == 0, completed.stdout[-4000:]
    assert re.search(r"\d+ passed", completed.stdout)


# --- check 63 (N1) -------------------------------------------------------------------

TRANSPORT = UNIT_ROOT / "transport.py"


def test_neither_harness_imports_the_adapter() -> None:
    ungoverned = import_closure(UNIT_ROOT / "ungoverned.py")
    governed = import_closure(UNIT_ROOT / "governed.py")
    adapter = import_closure(TRANSPORT)
    for closure, name in (
        (ungoverned, "meaninggate.harnesses.ungoverned"),
        (governed, "meaninggate.harnesses.governed"),
        (adapter, "meaninggate.harnesses.transport"),
    ):
        assert name in closure, f"{name} did not resolve"
    assert "meaninggate.harnesses.transport" not in ungoverned
    assert "meaninggate.harnesses.transport" not in governed
    assert "meaninggate.harnesses.ungoverned" not in adapter
    assert "meaninggate.harnesses.governed" not in adapter
    # Non-vacuity: the adapter's import of U2's protocol module was found.
    assert "meaninggate.foundations.model_client" in imported_module_names(TRANSPORT)
    assert (
        "meaninggate.foundations.model_client.ModelTransport"
        in imported_module_names(TRANSPORT)
    )


# --- E39 (refusal-evaluation, BR3.10(4)): every failure path leaves one iteration ---


class _FailingExecutor:
    """Forwards nothing: every compute raises U5's `ExecutionError`."""

    def compute(self, *args, **kwargs):
        from meaninggate.semantic_layer.executor import ExecutionError

        raise ExecutionError("planted: the query could not be run")


class _FailingTraversal:
    """Every absence query raises U4's `TraversalError`."""

    def conclude_from_absence(self, query):
        from meaninggate.ontology.traversal import TraversalError

        raise TraversalError("planted: the traversal could not complete")

    def resolve_policy_citation(self, subject):  # pragma: no cover - not reached
        raise AssertionError("not reached")


def test_each_failure_path_appends_one_error_iteration(world, tmp_path) -> None:
    from meaninggate.foundations.run_record import OutcomeKind
    from meaninggate.harnesses.governed import (
        TURN_CEILING,
        GovernedTurnCeilingExhausted,
    )
    from meaninggate.ontology.traversal import TraversalError
    from meaninggate.semantic_layer.executor import ExecutionError

    absence = {
        "expected_relation": "authorization_request_for_cohort_member",
        "cohort": "advanced_imaging_notification_cohort",
    }
    cases = {
        # path: (steps, raised type, the provider id the error must carry, overrides)
        "gate rejection": (
            [text_response("gate-final", "Across 12 claims the rate rose.")],
            GovernedAnswerRejected,
            "gate-final",
            {},
        ),
        "turn ceiling": (
            [
                tool_response(f"ceiling-{n}", "list_metrics", {"listing": "all"})
                for n in range(1, TURN_CEILING + 1)
            ],
            GovernedTurnCeilingExhausted,
            f"ceiling-{TURN_CEILING}",
            {},
        ),
        "execution error": (
            [tool_response("exec-1", "query_metric", RATE_CALL)],
            ExecutionError,
            "exec-1",
            {"executor": _FailingExecutor()},
        ),
        "traversal error": (
            [tool_response("trav-1", "traverse_graph", absence)],
            TraversalError,
            "trav-1",
            {"traversal": _FailingTraversal()},
        ),
    }
    for label, (steps, raised, provider_identifier, overrides) in cases.items():
        directory = tmp_path / label.replace(" ", "-")
        store = open_store(directory)
        harness = GovernedToolHarness(
            model_client=scripted_client(ScriptedTransport(list(steps))),
            store=store,
            header=header(),
            clock=FakeClock(),
            registry=world.registry,
            executor=overrides.get("executor", world.executor),
            traversal=overrides.get("traversal", world.traversal),
            term_bindings=world.bindings,
            run_count=1,
        )
        with pytest.raises(raised):
            harness.answer("What share of lines were denied last quarter?")
        (iteration,) = store.read().iterations
        assert iteration.outcome_kind is OutcomeKind.ERROR, label
        assert iteration.error_class is None, label
        assert iteration.answer_value is None, label
        assert iteration.provider_request_identifier == provider_identifier, label
        assert iteration.iteration_identifier == f"{RUN_RECORD_IDENTIFIER}:governed:01"


# --- R87 (unit runner SD1 step 6): check 61's deselection literal --------------------


def test_check_61_deselects_the_runner_default_world_module() -> None:
    """R87 (runner `SD1` step 6, `NFR9.8`, `BR16.2`): one literal, three deselections.

    The runner's default-world module runs the 20,000-claim world twice; its own guard
    already proves what check 61's child would re-prove, so the child deselects it by
    path. Check 61's child arguments are built from `CHECK_61_DESELECTED`, and check
    62's are not changed. Measured: pytest 9.1.1 returns 0 for a `--deselect` of an
    absent path, so this lands before the module exists. R74 is the collection-level
    control once it does.
    """
    assert CHECK_61_DESELECTED == (
        CHECK_61,
        CHECK_62,
        "tests/runner/test_default_world.py",
    )
    tree = parse(REPO_ROOT / THIS_FILE)
    (check_61,) = (
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == CHECK_61.rsplit("::", 1)[1]
    )
    first_child = next(
        node
        for node in ast.walk(check_61)
        if isinstance(node, ast.Call) and dotted(node.func) == "subprocess.run"
    )
    names = {n.id for n in ast.walk(first_child) if isinstance(n, ast.Name)}
    assert "CHECK_61_DESELECTED" in names, "check 61's child reads the literal"
    (check_62,) = (
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == CHECK_62.rsplit("::", 1)[1]
    )
    assert "CHECK_61_DESELECTED" not in {
        n.id for n in ast.walk(check_62) if isinstance(n, ast.Name)
    }, "check 62's arguments are unchanged"
