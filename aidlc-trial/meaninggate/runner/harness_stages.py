"""Stages 4-5 of a full run, and the scoring command's harness (`SD2`, `SD6`).

THE ONE MODULE THAT IMPORTS THE UNGOVERNED HARNESS DIRECTLY. `ADR-011` makes the
runner its only permitted importer, and keeping the import in this one module is what
makes U8's `V20` bite in both directions: every direct importer lies here.

One configuration, and one client built once by U6's `build_model_client`, serve both
harnesses (`BR2.3`). Each harness gets the injected clock, `report_progress=False`,
the runner's progress callback, and its own connection, opened and closed in turn:
at most one connection to the warehouse file is open at any time (`BR2.2`). The
completion is counted from the harnesses' return values, never from the file
(`BR2.8`).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import meaninggate.harnesses.governed as governed_module
import meaninggate.harnesses.ungoverned as ungoverned_module
from meaninggate.foundations.model_client import ModelInvocationConfiguration
from meaninggate.foundations.run_record import (
    CommandName,
    RunCompletion,
    RunRecord,
    RunRecordStore,
)
from meaninggate.harnesses.question import CANONICAL_QUESTION
from meaninggate.harnesses.ungoverned import UngovernedQueryHarness
from meaninggate.runner.clock import Clock
from meaninggate.runner.dependencies import RunnerDependencies
from meaninggate.runner.model_settings import ModelAccessSettings


def ungoverned_harness(**arguments: Any) -> UngovernedQueryHarness:
    """The default ungoverned-harness factory, reached through `RunnerDependencies`."""
    return UngovernedQueryHarness(**arguments)


def planned_calls() -> tuple[int, int]:
    """(`GOVERNED_RUN_COUNT`, `UNGOVERNED_ITERATION_COUNT`), read from U6 when called.

    Read through the modules at call time, never bound at import, so the header's
    count cannot drift from the harnesses (`BR2.7`, `R36`).
    """
    return (
        governed_module.GOVERNED_RUN_COUNT,
        ungoverned_module.UNGOVERNED_ITERATION_COUNT,
    )


@dataclass(frozen=True, slots=True)
class OpenedRun:
    configuration: ModelInvocationConfiguration
    client: Any
    store: RunRecordStore
    header: RunRecord


def configuration_for(
    settings: ModelAccessSettings, identifier: str
) -> ModelInvocationConfiguration:
    return ModelInvocationConfiguration(
        configuration_identifier=f"configuration:{identifier}",
        model_identifier=settings.model_identifier,
        temperature=settings.temperature,
        region=settings.region,
        max_tokens=settings.max_tokens,
    )


def open_run(
    dependencies: RunnerDependencies,
    *,
    settings: ModelAccessSettings,
    identifier: str,
    seed: int,
    record_path: Path,
    command: CommandName,
    question_text: str,
    expected_calls: int,
) -> OpenedRun:
    """One configuration, one client, and line 0 of the record (`BR2.3`, `BR2.7`)."""
    configuration = configuration_for(settings, identifier)
    client = dependencies.model_client(configuration)
    header = RunRecord(
        run_record_identifier=identifier,
        seed=seed,
        question_text=question_text,
        model_identifier=configuration.model_identifier,
        temperature=configuration.temperature,
        command_name=command,
        expected_model_call_count=expected_calls,
        started_at=dependencies.clock(),
    )
    store = RunRecordStore(record_path)
    store.open_run(header)
    return OpenedRun(configuration, client, store, header)


def best_effort_absence_attempt(warehouse: Any) -> Any:
    """`AC7.3.7`: one fixed warehouse-only attempt at the root-cause question.

    Run from HERE because this module is the runner's one permitted importer of the
    ungoverned harness (`ADR-011`, U8's `V20`), and the query lives there - the one
    module besides the semantic compiler that may hold free-form SQL.

    It needs no model, so the model-free run shows it too: a reader without model
    access then sees both halves of the contrast. Its connection is opened and
    closed here, so at most one connection to the warehouse file is ever open
    (`BR2.2`).
    """
    connection = warehouse.open_confined_connection()
    try:
        return ungoverned_module.run_best_effort_absence_query(connection)
    finally:
        connection.close()


@dataclass(frozen=True, slots=True)
class HarnessResults:
    governed_answers: tuple[Any, ...]
    governed_capability_lines: tuple[str, ...]
    ungoverned_outcome: Any
    ungoverned_capability_lines: tuple[str, ...]
    absence_attempt: Any


def run_harnesses(
    dependencies: RunnerDependencies,
    *,
    run: OpenedRun,
    warehouse: Any,
    graph: Any,
    registry: Any,
    bindings: Any,
    reporter: Any,
    clock: Clock,
) -> HarnessResults:
    """Governed first, then ungoverned, each on its own connection in turn."""
    governed_connection = warehouse.open_governed_connection()
    try:
        executor = dependencies.executor(governed_connection, graph, registry)
        governed = dependencies.governed_harness(
            model_client=run.client,
            store=run.store,
            header=run.header,
            clock=clock,
            registry=registry,
            executor=executor,
            traversal=dependencies.traversal(graph),
            term_bindings=bindings,
            report_progress=False,
            progress_callback=reporter.governed_iteration,
        )
        answers = tuple(governed.run())
        governed_lines = tuple(governed.capability_line().render())
    finally:
        governed_connection.close()
    confined_connection = warehouse.open_confined_connection()
    try:
        ungoverned = dependencies.ungoverned_harness(
            connection=confined_connection,
            model_client=run.client,
            store=run.store,
            header=run.header,
            clock=clock,
            report_progress=False,
            progress_callback=reporter.ungoverned_iteration,
        )
        outcome = ungoverned.run()
        ungoverned_lines = tuple(ungoverned.capability_line().render())
    finally:
        confined_connection.close()
    # After the harness's own connection is closed, so only one is ever open.
    absence = best_effort_absence_attempt(warehouse)
    return HarnessResults(answers, governed_lines, outcome, ungoverned_lines, absence)


def close_run(run: OpenedRun, results: HarnessResults, clock: Clock) -> RunCompletion:
    """The completion, counted from the two harnesses' return values (`BR2.8`)."""
    completion = RunCompletion(
        run_record_identifier=run.header.run_record_identifier,
        completed_at=clock(),
        iteration_count=len(results.ungoverned_outcome.iterations)
        + len(results.governed_answers),
    )
    run.store.close_run(completion)
    return completion


def canonical_question() -> str:
    return CANONICAL_QUESTION
