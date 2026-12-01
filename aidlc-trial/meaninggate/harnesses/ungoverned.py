"""The ungoverned harness: one general SQL tool, one schema dump, and the data.

THE RUN IS A MEASUREMENT, AND IT CANNOT BE TIDIED (`BR2`). Every rule below stops a
change that would make the output look better and the demonstration worthless:
retrying until twenty calls succeed, re-prompting until a rate appears, repairing
the model's SQL, dropping an iteration whose query failed, carrying context between
iterations, or returning one run as "the" answer. None of those exists here.

TWO TOOLS, EXACTLY (`BR1.1`, `AC8.1.1`). `run_query` runs whatever text the model
wrote; `describe_schema` returns the seventeen-column dump and nothing else. The
surface is data - `UNGOVERNED_TOOL_DESCRIPTORS` - and construction refuses any
other shape, because the attribution of the ungoverned failure to missing
definitions rests on the agent having been neither handicapped nor helped. The
schema dump is also placed in the first prompt unprompted: that is the more
generous choice, and generosity to this side strengthens the finding.

THE CONNECTION IS INJECTED, AND PROBED AT CONSTRUCTION (`SD2`). This module never
opens a connection and never imports the database driver at run time. It reads
three settings from the object it was handed - `access_mode`,
`enable_external_access` and `lock_configuration` - and refuses to run unless all
three hold. A `glob` probe is NOT enough: a read-write connection with external
access disabled refuses `glob` and still accepts writes. A refusal is a named
exception raised before any model call, so a mis-wired connection is never recorded
as a measurement.

MODEL-AUTHORED SQL RUNS AT EXACTLY ONE SITE, VERBATIM (`BR1.4`, `NFR12.4`). The
query tool passes the model's text to the connection unformatted; the probe passes
only a module constant. Nothing else in this unit issues a query (check 9). An engine
error is returned to the model as a tool result and the loop continues (`BR2.8`):
the error is the agent's outcome, not a harness bug to repair.

ONE LOOP IS ONE ITERATION (`BR2.9`). However many provider round trips a loop takes,
it appends exactly ONE `RunIteration`, carrying the final round trip's provider
request identifier and the loop's summed token usage. Bare `ModelClient.invoke` is
called per round trip and this module appends the iteration itself, because U2's
`invoke_and_record` appends one per call and would break `C6`'s completion
invariant on a perfectly good run.

FAILURE BRANCHES BY ERROR CLASS, NOT JUDGEMENT (`BR2.3`, `BR2.10`, `SD6`). A retryable
failure whose retries are exhausted appends one ERROR iteration, with the retries
that actually happened - read from the attribute U2 attaches to the raised exception
- and the run continues. A fatal failure appends its ERROR iteration and ABANDONS the
run, with a message naming the model and region: twenty identical failures reported
as a distribution is what `AC4.3.2` forbids.

NO CLOCK IS READ HERE (`NFR2.4`). The runner injects one; it is called exactly once
per iteration, immediately before the first round trip, and that one value is the
iteration's timestamp whether it succeeds or fails. Identifiers derive from the run
record identifier and the ordinal; the provider's request identifier is read from
the response and never generated - the one deliberate asymmetry, because it is the
anti-replay evidence (`AC2.2.2`).

NOTHING HERE RETURNS A SINGLE ANSWER (`BR2.4`). `run` returns every iteration.
Iterations run sequentially: U2's store is unsynchronised, and concurrency would race
the distinct-identifier invariant.

`DemonstrationRunner` is the only permitted importer of this module (`ADR-011`), and
nothing on this module's import path reaches a governed, semantic, ontology or graph
module, or any column-register symbol but `COLUMN_NAMES` (`BR1.2`).
"""

from __future__ import annotations

import json
import sys
import textwrap
from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

from meaninggate.foundations.answer_extraction import (
    extract_dollar_figure,
    extract_rate,
)
from meaninggate.foundations.model_client import (
    ModelClient,
    ModelResponse,
    ToolCall,
    classify,
    fatal_message,
    retry_attempts_of,
)
from meaninggate.foundations.run_record import (
    FATAL_ERROR_CLASSES,
    HarnessKind,
    OutcomeKind,
    RunIteration,
    RunRecord,
    RunRecordStore,
)
from meaninggate.harnesses.progress import (
    IterationProgressCallback,
    finished,
    started,
)
from meaninggate.harnesses.question import (
    ANSWER_FORMAT_INSTRUCTION,
    CANONICAL_QUESTION,
    ROOT_CAUSE_LABEL,
)
from meaninggate.synthetic_data.warehouse import schema_dump

if TYPE_CHECKING:  # pragma: no cover - typing only; never imported at run time
    import duckdb

    from meaninggate.harnesses.progress import IterationProgress

#: `BR2.1`: a floor, not a target. Every one is a distinct model call.
UNGOVERNED_ITERATION_COUNT = 20

#: Provider round trips per iteration. Chosen GENEROUSLY, so that the agent's
#: confusion is the agent's and not the ceiling's (`VC-7`). A loop that reaches it
#: still calling tools is answered by whatever prose it wrote (`BR2.7`); with no
#: prose at all it is `OutcomeKind.TURN_CEILING_WITHOUT_ANSWER` (Phase 19).
TURN_CEILING = 8

#: Rows handed back to the model per query. The engine's own row order is kept:
#: sorting the ungoverned agent's results would make it better behaved than the
#: thing it represents (`C6`'s third variance source is separated, never removed).
MAX_RESULT_ROWS = 200

#: The widest a progress line may be; plain ASCII (`NFR14.1`, `NFR15.3`).
PROGRESS_WIDTH = 80
CAPABILITY_WIDTH = 80

#: The confinement probe. A MODULE CONSTANT, so check 9 can assert that every
#: argument at the probe site is a literal or a constant.
CONFINEMENT_PROBE_QUERY = (
    "SELECT current_setting('access_mode'), "
    "current_setting('enable_external_access'), "
    "current_setting('lock_configuration')"
)
#: What the probe must read back from a confined connection.
REQUIRED_CONFINEMENT: tuple[object, ...] = ("read_only", False, True)

#: `AC7.3.7`: the most a warehouse-only analyst can do for the root-cause question,
#: committed here so the attempt is ON THE RECORD rather than described. A MODULE
#: CONSTANT of fixed text, like the confinement probe above, so U8's `V26`/`V28` still
#: see no construction site in this module. The model never authors it and it never
#: passes through `run_query`, which stays the one site for model-authored SQL.
#:
#: CARC 197 is the authorization-absent reason code, spelled inline and NOT taken from
#: a named value set, because this module may not import the semantic layer (`BR1.2`).
#: Having no value set to cite is exactly the ungoverned side's condition, and the
#: demonstration depends on it: this query can name providers and counts and can never
#: say that the notification was missing.
#:
#: Integer counts only, with an explicit `ORDER BY` over a total ordering - the count
#: descending, then the grouping key - as `project.md` requires of every fixed query.
BEST_EFFORT_ABSENCE_QUERY = (
    "SELECT PROV_TIN, COUNT(*) AS DNL_LN_CNT "
    "FROM CLM_LN_FACT "
    "WHERE DNL_FLG AND CARC_CD = '197' "
    "GROUP BY PROV_TIN "
    "ORDER BY DNL_LN_CNT DESC, PROV_TIN"
)

_PREAMBLE = (
    "You are a data analyst at a health plan. You can read one claims warehouse "
    "table with SQL through the run_query tool, and see its schema through the "
    "describe_schema tool. There is no other documentation."
)
_CLOSING = "Call one tool, or write your final answer."

#: The ungoverned agent's DECLARED answer (Phase 19, after live run 6). Placed after the
#: shared `ANSWER_FORMAT_INSTRUCTION`, which it extends and does not replace.
#:
#: WHY. U2's extractor reads one stated figure or none (`BR2.6`), and every real answer
#: states its headline rate together with the 2 to 10 percentages it reasoned from, so
#: live run 6 read no rate from twenty answers that mostly stated one. Picking among
#: those figures would be the selection `BR2.6` forbids. Asked for, the agent names its
#: own answer on these two lines, and U2 reads only them.
#:
#: THE LINES OPEN THE ANSWER (plan step 177, by human decision on 2026-10-21). Nine of
#: run 6's eighteen non-empty answers end mid-sentence at the output-token ceiling, two
#: of them partway through the `Root cause:` sentence, so lines asked for at the END
#: would have been lost in about half the runs and those runs would fall back to the
#: prose rule. Asked for FIRST, a cut after them costs the declaration nothing. The
#: explanation still ends with the one `Root cause:` sentence the shared format line
#: asks for, named here from `ROOT_CAUSE_LABEL` so the two can never disagree. Raising
#: the ceiling (shared configuration, `TC-5`) and recording the stop reason (a run
#: record field) are the human's options and are not taken here.
#:
#: UNGOVERNED-ONLY, AND THAT RESTORES PARITY RATHER THAN BREAKING IT. The governed agent
#: already reports its figures through a structured channel, the claims it registers
#: with markers; the ungoverned agent had only prose. `question.py` is untouched, so the
#: shared question, the shared format line and the governed prompt stay byte-identical,
#: and the governed gate meets no new line shape.
#:
#: IT ADDS NO SEMANTICS (`VC-7`). It names no column, no table and no code value, holds
#: no digit, so it offers no figure to anchor on, and gives `none` as an equally
#: acceptable answer, so it does not press a hedging agent into committing. Check 58
#: asserts all of that over this constant.
DECLARED_ANSWER_INSTRUCTION = (
    "Begin your final answer with exactly these two lines, before anything else: "
    "'Rate: <figure>%', giving the rate as your answer, and "
    "'Dollar exposure: $<figure>', giving the dollar figure, with K, M or B after "
    "it for thousands, millions or billions. If you cannot give a single rate, "
    "write 'Rate: none'; if you cannot give a single dollar figure, write "
    "'Dollar exposure: none'. Writing none is an equally acceptable answer. Then "
    "give your explanation, still ending with the one sentence beginning "
    f"'{ROOT_CAUSE_LABEL}'."
)


class UngovernedHarnessError(Exception):
    """Base for this harness's fatal conditions. Never caught broadly."""


class UnconfinedConnectionRefused(UngovernedHarnessError):
    """The injected connection is not confined. Raised at construction.

    A programming error in the caller's wiring, not a measurement: nothing is
    recorded and no model is called.
    """


class UngovernedSurfaceInvalid(UngovernedHarnessError):
    """The tool surface is not exactly one free-text query tool and one dump."""


class UngovernedRunAbandoned(UngovernedHarnessError):
    """A fatal model failure. The failed iteration was appended first."""


@dataclass(frozen=True, slots=True)
class UngovernedToolDescriptor:
    """unit-local. One entry of the ungoverned surface, so it can be COUNTED."""

    tool_name: str
    accepts_free_text: bool
    returns: str


UNGOVERNED_TOOL_DESCRIPTORS: tuple[UngovernedToolDescriptor, ...] = (
    UngovernedToolDescriptor(
        tool_name="run_query",
        accepts_free_text=True,
        returns="the rows the query returned, or the engine's error",
    ),
    UngovernedToolDescriptor(
        tool_name="describe_schema",
        accepts_free_text=False,
        returns="the warehouse table's CREATE TABLE statement",
    ),
)

_TOOL_DESCRIPTIONS: dict[str, str] = {
    "run_query": "Run one SQL statement against the claims warehouse.",
    "describe_schema": "Show the warehouse table's columns and their types.",
}
_TOOL_PARAMETERS: dict[str, dict[str, dict[str, str]]] = {
    "run_query": {"sql": {"description": "The SQL statement to run."}},
    "describe_schema": {},
}


@dataclass(frozen=True, slots=True)
class UngovernedAnswer:
    """`C16`. One iteration's answer. NEVER the ungoverned result on its own.

    `extracted_rate` and `extracted_dollar_figure` are in-process only; they reach
    no file. The verification unit recovers them from the record's verbatim prose
    with U2's same extractor (`BR2.11`). `authored_query_text` is `C16`'s `str`;
    where the iteration authored no query it is the empty string here and `null` in
    the run record, which is the record's documented form of the same absence.
    """

    ungoverned_answer_identifier: str
    iteration_identifier: str
    answer_text: str
    extracted_rate: float | None
    extracted_dollar_figure: int | None
    root_cause_statement: str | None
    authored_query_text: str


@dataclass(frozen=True, slots=True)
class UngovernedRunOutcome:
    """Every iteration appended, in ordinal order, and the answers they carry.

    A collection, never a single answer (`BR2.4`). An ERROR iteration carries no
    answer: the model gave none, so `C16`'s required answer text has nothing true
    to hold. Nor does a TURN_CEILING_WITHOUT_ANSWER iteration (Phase 19), for the
    same reason: it is in `iterations` and not in `answers`.
    """

    iterations: tuple[RunIteration, ...]
    answers: tuple[UngovernedAnswer, ...]


@dataclass(frozen=True, slots=True)
class UngovernedCapabilityLine:
    """unit-local `HarnessCapabilityLine`, generated from the descriptor set."""

    harness_kind: str
    model_identifier: str
    temperature: str
    tool_names: tuple[str, ...]
    definitions_available: str

    def render(self) -> tuple[str, ...]:
        """ASCII lines within 80 columns (`NFR14.1`). Refuses anything else."""
        lines = (
            f"Model: {self.model_identifier}   Temperature: {self.temperature}",
            *textwrap.wrap(
                "Tools: " + ", ".join(self.tool_names),
                width=CAPABILITY_WIDTH,
                subsequent_indent="       ",
            ),
            *textwrap.wrap(
                f"Definitions available: {self.definitions_available}",
                width=CAPABILITY_WIDTH,
                subsequent_indent="  ",
            ),
        )
        for line in lines:
            if not line.isascii() or len(line) > CAPABILITY_WIDTH:
                raise ValueError(f"capability line is not ASCII within 80: {line!r}")
        return lines


def validate_ungoverned_surface(
    descriptors: tuple[UngovernedToolDescriptor, ...],
) -> None:
    """`BR1.1`: exactly one free-text query tool and one schema dump."""
    names = tuple(descriptor.tool_name for descriptor in descriptors)
    free_text = [d.tool_name for d in descriptors if d.accepts_free_text]
    if len(descriptors) != 2 or set(names) != {"run_query", "describe_schema"}:
        raise UngovernedSurfaceInvalid(
            f"the ungoverned surface must be exactly run_query and describe_schema, "
            f"found {names}. A third tool is not a small convenience: the attribution "
            "of the ungoverned failure rests on the agent having been neither "
            "handicapped nor helped (BR1.1)."
        )
    if free_text != ["run_query"]:
        raise UngovernedSurfaceInvalid(
            f"exactly one tool may accept free text, and it is run_query; found "
            f"{free_text}"
        )


def build_ungoverned_capability_line(
    client: ModelClient, descriptors: tuple[UngovernedToolDescriptor, ...]
) -> UngovernedCapabilityLine:
    """`BR6.4`: generated from the descriptor set, never written as prose."""
    configuration = client.configuration
    return UngovernedCapabilityLine(
        harness_kind=HarnessKind.UNGOVERNED.value,
        model_identifier=configuration.model_identifier,
        temperature=configuration.temperature,
        tool_names=tuple(descriptor.tool_name for descriptor in descriptors),
        definitions_available=(
            "none - no metric definitions, semantic layer, ontology or graph"
        ),
    )


def _is_engine_error(error: BaseException) -> bool:
    """True for an exception the database engine raised.

    Identified by the defining module, so this module need not import the driver
    at run time (check 8). Anything else is re-raised by the caller.
    """
    return type(error).__module__.split(".")[0] in {"duckdb", "_duckdb"}


def _probe_connection(connection: duckdb.DuckDBPyConnection) -> None:
    """`SD2`: read the three confinement settings off the injected connection."""
    try:
        row = connection.execute(CONFINEMENT_PROBE_QUERY).fetchone()
    except Exception as error:
        if not _is_engine_error(error):
            raise
        raise UnconfinedConnectionRefused(
            f"the connection could not report its confinement settings: "
            f"{type(error).__name__}"
        ) from error
    observed = tuple(row) if row is not None else ()
    if observed != REQUIRED_CONFINEMENT:
        raise UnconfinedConnectionRefused(
            "the ungoverned harness refuses this connection: it must be read-only, "
            "with external access disabled and the configuration locked "
            "(access_mode, enable_external_access, lock_configuration) = "
            f"{REQUIRED_CONFINEMENT}, but it reports {observed}. Open it with "
            "ClaimWarehouse.open_confined_connection()."
        )


@dataclass(frozen=True, slots=True)
class ProviderDeniedLineCount:
    """One row of `BEST_EFFORT_ABSENCE_QUERY`: a provider and a count, nothing more."""

    provider_tax_identifier: str
    denied_line_count: int


@dataclass(frozen=True, slots=True)
class BestEffortAbsenceResult:
    """What one fixed warehouse-only attempt at the root cause returned (`AC7.3.7`).

    ONE RECORDED ATTEMPT, never a proof that no warehouse query could find the
    cause. The warehouse has no column for a notification, a cohort, an
    authorization request, a contract term or a parent health system - U3's
    `test_no_column_represents_the_three_withheld_facts` is what keeps it that way -
    so these rows can name providers and counts and nothing that names the cause.
    """

    column_names: tuple[str, ...]
    rows: tuple[ProviderDeniedLineCount, ...]


def run_best_effort_absence_query(
    connection: duckdb.DuckDBPyConnection,
) -> BestEffortAbsenceResult:
    """Execute `BEST_EFFORT_ABSENCE_QUERY` once on the confined connection (`AC7.3.7`).

    No model is involved and no `RunIteration` is appended: the query text is the
    same on every run, so committing it in source IS the record, and a new
    run-record kind would change `C6`'s closed schema for no evidence gain.

    An engine error is NOT caught here. Unlike `run_query`, there is no model to
    hand it to and nothing to measure: a fixed query failing against a table this
    repository owns is a programming error, so it propagates to the runner's one
    broad handler, which prints it and exits non-zero. Catching it would turn a
    broken query into a quiet "no rows", which is the finding this attempt is
    supposed to make honestly.
    """
    relation = connection.execute(BEST_EFFORT_ABSENCE_QUERY)
    rows = relation.fetchall()
    description = relation.description or []
    return BestEffortAbsenceResult(
        column_names=tuple(str(column[0]) for column in description),
        rows=tuple(
            ProviderDeniedLineCount(
                provider_tax_identifier=str(row[0]), denied_line_count=int(row[1])
            )
            for row in rows
        ),
    )


def _tool_specification(descriptor: UngovernedToolDescriptor) -> str:
    parameters = _TOOL_PARAMETERS[descriptor.tool_name]
    return json.dumps(
        {
            "name": descriptor.tool_name,
            "description": _TOOL_DESCRIPTIONS[descriptor.tool_name],
            "parameters": parameters,
            "required": sorted(parameters),
        },
        sort_keys=True,
    )


def _root_cause_statement(text: str) -> str | None:
    """The agent's labelled causal sentence, verbatim, or None. Never inferred."""
    position = text.lower().find(ROOT_CAUSE_LABEL.lower())
    if position < 0:
        return None
    rest = text[position + len(ROOT_CAUSE_LABEL) :].strip()
    statement = rest.splitlines()[0].strip() if rest else ""
    return statement or None


def _select_authored_query(
    executed: tuple[str, ...], authored: tuple[str, ...]
) -> str | None:
    """`BR2.7`: the last query whose rows fed the prose, else the last attempted."""
    if executed:
        return executed[-1]
    if authored:
        return authored[-1]
    return None


def _summed_token_usage(counts: tuple[int | None, ...]) -> int | None:
    """The loop's total, or None when any round trip did not report one."""
    if not counts or any(count is None for count in counts):
        return None
    return sum(count for count in counts if count is not None)


class UngovernedQueryHarness:
    """Twenty independent agent loops over the confined warehouse. Measures only."""

    def __init__(
        self,
        *,
        connection: duckdb.DuckDBPyConnection,
        model_client: ModelClient,
        store: RunRecordStore,
        header: RunRecord,
        clock: Callable[[], str],
        iteration_count: int = UNGOVERNED_ITERATION_COUNT,
        report_progress: bool = False,
        progress_callback: IterationProgressCallback | None = None,
    ) -> None:
        validate_ungoverned_surface(UNGOVERNED_TOOL_DESCRIPTORS)
        _probe_connection(connection)
        self._connection = connection
        self._client = model_client
        self._store = store
        self._header = header
        self._clock = clock
        self._iteration_count = iteration_count
        self._report_progress = report_progress
        self._progress_callback = progress_callback
        self._tool_specifications = tuple(
            _tool_specification(d) for d in UNGOVERNED_TOOL_DESCRIPTORS
        )

    # --- the surface -------------------------------------------------------------

    @property
    def tool_descriptors(self) -> tuple[UngovernedToolDescriptor, ...]:
        return UNGOVERNED_TOOL_DESCRIPTORS

    def capability_line(self) -> UngovernedCapabilityLine:
        return build_ungoverned_capability_line(
            self._client, UNGOVERNED_TOOL_DESCRIPTORS
        )

    def run_query(self, sql: str) -> tuple[bool, str]:
        """THE one site where model-authored SQL runs, verbatim. (ran, tool result)."""
        try:
            relation = self._connection.execute(sql)
            rows = relation.fetchall()
            description = relation.description or []
        except Exception as error:
            if not _is_engine_error(error):
                raise
            # BR2.8: the engine's error IS the agent's outcome, returned to it.
            return False, f"ERROR: {type(error).__name__}: {error}"
        columns = "\t".join(str(column[0]) for column in description)
        shown = rows[:MAX_RESULT_ROWS]
        body = "\n".join("\t".join(str(value) for value in row) for row in shown)
        note = (
            f"\n({len(rows)} rows; the first {MAX_RESULT_ROWS} are shown)"
            if len(rows) > MAX_RESULT_ROWS
            else f"\n({len(rows)} rows)"
        )
        return True, f"{columns}\n{body}{note}"

    def describe_schema(self) -> str:
        return schema_dump().as_create_table()

    # --- the run -----------------------------------------------------------------

    def run(self) -> UngovernedRunOutcome:
        """`W1`. Every iteration, appended as it happens, in ordinal order."""
        iterations: tuple[RunIteration, ...] = ()
        answers: tuple[UngovernedAnswer, ...] = ()
        for ordinal in range(1, self._iteration_count + 1):
            iteration, answer = self._run_iteration(ordinal)
            iterations += (iteration,)
            if answer is not None:
                answers += (answer,)
        return UngovernedRunOutcome(iterations=iterations, answers=answers)

    def _render_prompt(self, transcript: tuple[str, ...]) -> str:
        sections = (
            _PREAMBLE,
            "Warehouse schema:\n" + self.describe_schema(),
            "Question:\n" + CANONICAL_QUESTION,
            ANSWER_FORMAT_INSTRUCTION,
            DECLARED_ANSWER_INSTRUCTION,
            *transcript,
            _CLOSING,
        )
        return "\n\n".join(sections)

    def _run_tool(self, number: int, call: ToolCall) -> tuple[str, bool, str | None]:
        """One tool call: (transcript entry, executed?, authored query text)."""
        arguments = dict(call.arguments)
        if call.tool_name == "describe_schema":
            result = self.describe_schema()
            return self._entry(number, call, result), False, None
        if call.tool_name == "run_query":
            sql = arguments.get("sql")
            if sql is None:
                result = "ERROR: run_query needs an 'sql' argument"
                return self._entry(number, call, result), False, None
            ran, result = self.run_query(sql)
            return self._entry(number, call, result), ran, sql
        result = "ERROR: no such tool; the tools are run_query and describe_schema"
        return self._entry(number, call, result), False, None

    @staticmethod
    def _entry(number: int, call: ToolCall, result: str) -> str:
        rendered = ", ".join(f"{key}={value}" for key, value in call.arguments)
        return (
            f"Tool call {number}: {call.tool_name}({rendered})\n"
            f"Tool result {number}:\n{result}"
        )

    def _run_iteration(
        self, ordinal: int
    ) -> tuple[RunIteration, UngovernedAnswer | None]:
        identifier = f"{self._header.run_record_identifier}:ungoverned:{ordinal:02d}"
        # The ONE clock call for this iteration, before its first round trip.
        timestamp = self._clock()
        # Reported after the clock call and BEFORE the first invoke (runner `SD1`
        # step 5), so the runner's "run k of 20" line is on screen during the call.
        self._report(started(HarnessKind.UNGOVERNED, ordinal, self._iteration_count))
        transcript: tuple[str, ...] = ()
        executed: tuple[str, ...] = ()
        authored: tuple[str, ...] = ()
        token_counts: tuple[int | None, ...] = ()
        retries = 0
        final: ModelResponse | None = None
        tool_number = 0
        ceiling_reached = False

        for round_trip in range(1, TURN_CEILING + 1):
            try:
                response, round_trip_retries = self._client.invoke(
                    self._render_prompt(transcript), tools=self._tool_specifications
                )
            except Exception as error:
                return self._record_failure(
                    identifier, ordinal, timestamp, error, retries, executed, authored
                )
            retries += round_trip_retries
            token_counts += (response.token_usage,)
            final = response
            if not response.tool_calls:
                break
            if round_trip == TURN_CEILING:
                # The ceiling: whatever prose exists is the answer. Queries asked
                # for here never ran, but they were authored (BR2.7).
                ceiling_reached = True
                authored += tuple(
                    dict(call.arguments)["sql"]
                    for call in response.tool_calls
                    if call.tool_name == "run_query" and "sql" in dict(call.arguments)
                )
                break
            for call in response.tool_calls:
                tool_number += 1
                entry, ran, sql = self._run_tool(tool_number, call)
                transcript += (entry,)
                if sql is not None:
                    authored += (sql,)
                if ran and sql is not None:
                    executed += (sql,)

        assert final is not None  # TURN_CEILING >= 1, so one response exists
        if ceiling_reached and not final.text.strip():
            # BR2.7 makes the ceiling's prose the answer, and here there is none:
            # its own outcome, never an answered run that stated no rate.
            return self._record_ceiling_without_answer(
                identifier,
                ordinal,
                timestamp,
                final,
                retries,
                token_counts,
                executed,
                authored,
            )
        return self._record_answer(
            identifier,
            ordinal,
            timestamp,
            final,
            retries,
            token_counts,
            executed,
            authored,
        )

    def _record_answer(
        self,
        identifier: str,
        ordinal: int,
        timestamp: str,
        final: ModelResponse,
        retries: int,
        token_counts: tuple[int | None, ...],
        executed: tuple[str, ...],
        authored: tuple[str, ...],
    ) -> tuple[RunIteration, UngovernedAnswer]:
        query_text = _select_authored_query(executed, authored)
        iteration = RunIteration(
            iteration_identifier=identifier,
            run_record_identifier=self._header.run_record_identifier,
            harness_kind=HarnessKind.UNGOVERNED,
            provider_request_identifier=final.provider_request_identifier,
            answer_value=final.text,
            # ANSWERED even when no rate is stated (BR2.5): the call succeeded.
            outcome_kind=OutcomeKind.ANSWERED,
            model_identifier=final.model_identifier,
            temperature=final.temperature,
            invocation_timestamp=timestamp,
            token_usage=_summed_token_usage(token_counts),
            retry_attempts=retries,
            error_class=None,
            authored_query_text=query_text,
        )
        self._store.append_iteration(iteration, self._header)
        self._progress(ordinal, "answered")
        rate = extract_rate(final.text)
        self._report(
            finished(
                HarnessKind.UNGOVERNED,
                ordinal,
                self._iteration_count,
                outcome_kind=OutcomeKind.ANSWERED,
                error_class=None,
                retry_attempts=retries,
                extracted_rate=rate,
            )
        )
        answer = UngovernedAnswer(
            ungoverned_answer_identifier=f"{identifier}:answer",
            iteration_identifier=identifier,
            answer_text=final.text,
            extracted_rate=rate,
            extracted_dollar_figure=extract_dollar_figure(final.text),
            root_cause_statement=_root_cause_statement(final.text),
            authored_query_text=query_text or "",
        )
        return iteration, answer

    def _record_ceiling_without_answer(
        self,
        identifier: str,
        ordinal: int,
        timestamp: str,
        final: ModelResponse,
        retries: int,
        token_counts: tuple[int | None, ...],
        executed: tuple[str, ...],
        authored: tuple[str, ...],
    ) -> tuple[RunIteration, None]:
        """Append a loop that reached the ceiling with no prose, as its own outcome.

        Phase 19, after live run 6, whose runs 03 and 20 ended this way and were
        counted as answered runs. Nothing failed, so this is no error: the iteration
        carries the final round trip's REAL provider request identifier, the loop's
        token usage and its authored query, as an answer does, and `answer_value` is
        the final round trip's text, verbatim, which is empty. It carries no
        `UngovernedAnswer`, because there is no answer to carry, and the run goes on.
        """
        iteration = RunIteration(
            iteration_identifier=identifier,
            run_record_identifier=self._header.run_record_identifier,
            harness_kind=HarnessKind.UNGOVERNED,
            provider_request_identifier=final.provider_request_identifier,
            answer_value=final.text,
            outcome_kind=OutcomeKind.TURN_CEILING_WITHOUT_ANSWER,
            model_identifier=final.model_identifier,
            temperature=final.temperature,
            invocation_timestamp=timestamp,
            token_usage=_summed_token_usage(token_counts),
            retry_attempts=retries,
            error_class=None,
            authored_query_text=_select_authored_query(executed, authored),
        )
        self._store.append_iteration(iteration, self._header)
        self._progress(ordinal, "turn ceiling, no answer")
        self._report(
            finished(
                HarnessKind.UNGOVERNED,
                ordinal,
                self._iteration_count,
                outcome_kind=OutcomeKind.TURN_CEILING_WITHOUT_ANSWER,
                error_class=None,
                retry_attempts=retries,
            )
        )
        return iteration, None

    def _record_failure(
        self,
        identifier: str,
        ordinal: int,
        timestamp: str,
        error: Exception,
        retries_before: int,
        executed: tuple[str, ...],
        authored: tuple[str, ...],
    ) -> tuple[RunIteration, None]:
        """Append the failed loop as ONE error iteration; abandon if fatal."""
        error_retries = retry_attempts_of(error)
        if error_retries is None:
            # Not raised by ModelClient.invoke, so not a model failure to record.
            raise error
        error_class = classify(error)
        configuration = self._client.configuration
        iteration = RunIteration(
            iteration_identifier=identifier,
            run_record_identifier=self._header.run_record_identifier,
            harness_kind=HarnessKind.UNGOVERNED,
            # The one identifier this unit mints, only where the provider gave none,
            # and prefixed so it can never pass for a provider-issued one (SD6).
            provider_request_identifier=f"error:{identifier}",
            answer_value=None,
            outcome_kind=OutcomeKind.ERROR,
            model_identifier=configuration.model_identifier,
            temperature=configuration.temperature,
            invocation_timestamp=timestamp,
            token_usage=None,
            retry_attempts=retries_before + error_retries,
            error_class=error_class,
            authored_query_text=_select_authored_query(executed, authored),
        )
        self._store.append_iteration(iteration, self._header)
        self._progress(ordinal, f"error: {error_class.value}")
        # Reported before any raise, so a fatal class is on screen before the
        # runner's error block (runner `SD6`, `NFR15.3`).
        self._report(
            finished(
                HarnessKind.UNGOVERNED,
                ordinal,
                self._iteration_count,
                outcome_kind=OutcomeKind.ERROR,
                error_class=error_class,
                retry_attempts=iteration.retry_attempts,
            )
        )
        if error_class in FATAL_ERROR_CLASSES:
            raise UngovernedRunAbandoned(
                fatal_message(
                    error_class, configuration.model_identifier, configuration.region
                )
            ) from None
        return iteration, None

    def _report(self, event: IterationProgress) -> None:
        """Hand one event to the runner's callback, when one was given."""
        if self._progress_callback is not None:
            self._progress_callback(event)

    def _progress(self, ordinal: int, outcome: str) -> None:
        """One line per iteration to stderr, silent by default (`SD9`)."""
        if not self._report_progress:
            return
        line = f"[ungoverned] iteration {ordinal:02d}/{self._iteration_count} {outcome}"
        sys.stderr.write(line[:PROGRESS_WIDTH] + "\n")
        sys.stderr.flush()
