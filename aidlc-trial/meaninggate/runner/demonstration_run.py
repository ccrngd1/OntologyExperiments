"""The full run and the model-free run (`SD2` S1, `W1`, `W2`).

The start order is shared by every command: every check that needs no write runs
before any claim, and every claim before any work (`NFR9.5`). The header is printed
and flushed before the preflight, so a reader has been told what the run intended
before being told it cannot happen (`BR3.1`).

`EXPECTED_DURATION_MINUTES` is the full run's header range: the measured model-free
parts plus a per-call allowance for its model calls. The allowance is UNMEASURED,
because no live run has been made, and the README says so (`BR3.2`, `SD12`).
"""

from __future__ import annotations

from typing import Any

from meaninggate.foundations.output_vocabulary import TerminalCapabilityProfile
from meaninggate.runner import world_stages
from meaninggate.runner.command_line import DEFAULT_SEED, Invocation
from meaninggate.runner.composer.contrast_section import render_contrast_section
from meaninggate.runner.composer.governed_section import (
    render_governed_section,
    render_model_free_governed_section,
)
from meaninggate.runner.composer.run_section import render_run_section
from meaninggate.runner.composer.six_definitions_section import (
    render_six_definitions_section,
)
from meaninggate.runner.composer.text import heading, untrusted_inline
from meaninggate.runner.composer.ungoverned_section import (
    render_model_free_ungoverned_section,
    render_ungoverned_section,
)
from meaninggate.runner.composer.verification_section import (
    render_verification_section,
)
from meaninggate.runner.composer.views import (
    ContrastValues,
    GovernedValues,
    ModelFreeGovernedValues,
    ModelLine,
    PlannedCalls,
    ReferenceEntry,
    RunSectionValues,
    UngovernedValues,
)
from meaninggate.runner.dependencies import RunnerDependencies
from meaninggate.runner.display_values import (
    best_effort_absence_values,
    claim_value,
    governed_cells,
    judged_check_count,
    money_bounds,
    root_cause_and_party,
    shown_run,
    six_definitions_values,
    ungoverned_cells,
    verdict_cell,
)
from meaninggate.runner.exit_decision import (
    ExitReason,
    Outcome,
    all_good_words,
    check_failed_words,
    decide,
    model_free_check_failed_words,
    model_free_complete_words,
    thesis_not_demonstrated_words,
)
from meaninggate.runner.output_layout import (
    OutputLayout,
    claimed_warehouse,
    invocation_identifier,
)
from meaninggate.runner.output_stream import OutputStream
from meaninggate.runner.progress import ProgressReporter
from meaninggate.runner.refusals import StartRefused, credentials_not_found
from meaninggate.runner.verification_stage import (
    ClaimPath,
    governed_records,
    rows_by_identifier,
    verification_request,
    verification_values,
    verify,
)

#: The model-free run, measured end to end at code generation: 164.71 s on a
#: 16-vCPU AMD EPYC 9R14 host, CPython 3.12.13 (generation 1.0 s, load 5.6 s, gate
#: 143.9 s, verification 13.6 s). The range is that figure's whole minutes, rounded
#: down and up.
MODEL_FREE_DURATION_MINUTES: tuple[int, int] = (2, 3)
#: The full run: the measured 164.71 s plus an UNMEASURED allowance of 10 to 40
#: seconds for each of its 23 model calls, i.e. 394.7 s to 1,084.7 s, rounded down
#: and up to whole minutes.
EXPECTED_DURATION_MINUTES: tuple[int, int] = (6, 19)
#: The per-call allowance behind the range, labelled unmeasured wherever stated.
PER_CALL_ALLOWANCE_SECONDS: tuple[int, int] = (10, 40)


# --- the header ------------------------------------------------------------------


def _plan(model_free: bool) -> tuple[tuple[PlannedCalls, ...], int]:
    if model_free:
        return (), 0
    from meaninggate.runner.harness_stages import planned_calls

    governed, ungoverned = planned_calls()
    return (
        (
            PlannedCalls(
                "governed harness", governed, f"{governed} runs, for reproducibility"
            ),
            PlannedCalls(
                "ungoverned harness",
                ungoverned,
                f"{ungoverned} runs, for the distribution",
            ),
        ),
        governed + ungoverned,
    )


def header_values(*, seed: int, model_free: bool, raw: Any | None) -> RunSectionValues:
    from meaninggate.harnesses.question import CANONICAL_QUESTION
    from meaninggate.runner.model_settings import DEFAULT_REGION, DEFAULT_TEMPERATURE

    planned, total = _plan(model_free)
    model_line = None
    if raw is not None:
        model_line = ModelLine(
            model_identifier=untrusted_inline(raw.model_identifier or "(not set)"),
            temperature=untrusted_inline(
                DEFAULT_TEMPERATURE if raw.temperature is None else raw.temperature
            ),
            region=untrusted_inline(
                DEFAULT_REGION if raw.region is None else raw.region
            ),
        )
    return RunSectionValues(
        seed=seed,
        question_text=CANONICAL_QUESTION,
        question_label="Question, verbatim:",
        stage_count=6,
        total_call_count=total,
        planned_calls=planned,
        duration_range_minutes=(
            MODEL_FREE_DURATION_MINUTES if model_free else EXPECTED_DURATION_MINUTES
        ),
        model_line=model_line,
    )


# --- the run -------------------------------------------------------------------


def run_demonstration(
    invocation: Invocation,
    dependencies: RunnerDependencies,
    out: OutputStream,
    profile: TerminalCapabilityProfile,
    reporter: ProgressReporter,
    *,
    claim_count_for_tests: int | None = None,
) -> Outcome:
    """The full run, or the model-free run: one pipeline, two shapes (`SD2`)."""
    from meaninggate.runner.command_line import RunnerCommand

    model_free = invocation.command is RunnerCommand.MODEL_FREE
    colour = profile.colour_supported
    seed = invocation.seed
    layout = OutputLayout(
        dependencies.resolved_directory(),
        invocation_identifier(dependencies.clock(), seed),
    )
    reporter.invocation_identifier = layout.invocation_identifier

    raw = settings = None
    if not model_free:
        from meaninggate.runner.model_settings import read_raw

        raw = read_raw(dependencies.resolved_environment())  # P4
    out.lines(
        render_run_section(
            header_values(seed=seed, model_free=model_free, raw=raw), colour=colour
        )
    )  # P5, flushed
    if raw is not None:
        from meaninggate.runner.model_settings import validate

        settings = validate(raw)  # P6
        source = dependencies.credential_check(settings.region)  # P7
        if source.method is None:
            raise StartRefused(
                credentials_not_found(
                    untrusted_inline(source.unresolvable_because or ""),
                    source.error_class_name,
                )
            )
    layout.refuse_existing_run_directory()  # P8, writes nothing

    out.line()
    out.line(heading("PROGRESS", colour), flush=True)
    reporter.stage_started(
        1, "generating_world", f"Generating synthetic payor world (seed {seed})"
    )
    world, manifest = world_stages.generate_world(
        dependencies, seed, claim_count_for_tests
    )
    terms = world_stages.bind_terms(
        dependencies, world, seed=seed, default_seed=DEFAULT_SEED
    )  # a refusal here writes nothing
    layout.claim_run_directory()  # S1'
    world_stages.write_manifest(dependencies, manifest, layout.manifest_path)
    reporter.stage_finished(1, "generating_world", f"{len(world.claim_lines):,} lines")

    # Stage 2 starts before the claim, so a claim refusal is reported inside it.
    reporter.stage_started(2, "building_warehouse", "Building warehouse")
    with claimed_warehouse(
        layout.warehouse_path,
        (layout.run_directory, layout.manifest_path),
        layout.base_directory,
    ):
        warehouse, rows = world_stages.load_warehouse(
            dependencies, world, layout.warehouse_path
        )
        reporter.stage_finished(2, "building_warehouse", f"{rows:,} rows")

        reporter.stage_started(3, "validating_ontology", "Validating ontology")
        graph = world_stages.materialise_graph(dependencies, world)
        violations = world_stages.gate_world(dependencies, graph)
        reporter.stage_finished(3, "validating_ontology", f"{violations} violations")

        registry = dependencies.registry()
        if model_free:
            return _model_free_rest(
                dependencies,
                out,
                reporter,
                colour,
                seed=seed,
                layout=layout,
                world=world,
                terms=terms,
                warehouse=warehouse,
                graph=graph,
                registry=registry,
                claim_count=claim_count_for_tests,
            )
        assert settings is not None
        return _full_rest(
            dependencies,
            out,
            reporter,
            colour,
            seed=seed,
            layout=layout,
            world=world,
            terms=terms,
            settings=settings,
            warehouse=warehouse,
            graph=graph,
            registry=registry,
        )


def _verification_display(
    dependencies: RunnerDependencies,
    *,
    model_free: bool,
    seed: int,
    claim_count: int | None,
    layout: OutputLayout,
    terms: Any,
    warehouse: Any,
    graph: Any,
    registry: Any,
    answers: tuple[Any, ...],
) -> tuple[Any, Any]:
    """Stage 6's request on a fresh connection, then the display records (`S6'`)."""
    connection = warehouse.open_governed_connection()
    try:
        executor = dependencies.executor(connection, graph, registry)
        traversal = dependencies.traversal(graph)
        request = verification_request(
            model_free=model_free,
            manifest_path=layout.manifest_path,
            seed=seed,
            claim_count=claim_count,
            claim_path=ClaimPath(
                executor, traversal, terms.cohort_identifier, terms.policy_identifier
            ),
            run_record_path=None if model_free else layout.run_record_path,
            governed_answers=answers,
            scoring_results_path=layout.scoring_results_path,
            scoring_record_path=layout.scoring_record_path,
        )
        report = verify(dependencies, request, model_free=model_free)
        records = governed_records(
            executor, traversal, registry, terms.cohort_identifier
        )
    finally:
        connection.close()
    return report, records


def _stage_six(reporter: ProgressReporter, report: Any) -> None:
    reporter.stage_finished(
        6,
        "verifying_against_ground_truth",
        f"{judged_check_count(report.checks)} checks",
    )


def _full_rest(
    dependencies: RunnerDependencies,
    out: OutputStream,
    reporter: ProgressReporter,
    colour: bool,
    *,
    seed: int,
    layout: OutputLayout,
    world: Any,
    terms: Any,
    settings: Any,
    warehouse: Any,
    graph: Any,
    registry: Any,
) -> Outcome:
    from meaninggate.foundations.run_record import CommandName
    from meaninggate.runner import harness_stages

    governed_count, ungoverned_count = harness_stages.planned_calls()
    # S4 and S5' carry no stage number; naming them keeps a failure there from being
    # attributed to stage 3, which has already printed "done".
    reporter.enter("opening the run record")
    run = harness_stages.open_run(
        dependencies,
        settings=settings,
        identifier=layout.invocation_identifier,
        seed=seed,
        record_path=layout.run_record_path,
        command=CommandName.FULL_RUN,
        question_text=harness_stages.canonical_question(),
        expected_calls=governed_count + ungoverned_count,
    )
    results = harness_stages.run_harnesses(
        dependencies,
        run=run,
        warehouse=warehouse,
        graph=graph,
        registry=registry,
        bindings=terms.bindings,
        reporter=reporter,
        clock=dependencies.clock,
    )
    reporter.enter("closing the run record")
    harness_stages.close_run(run, results, dependencies.clock)  # S5', before S6

    reporter.stage_started(
        6, "verifying_against_ground_truth", "Verifying against ground truth"
    )
    report, records = _verification_display(
        dependencies,
        model_free=False,
        seed=seed,
        claim_count=None,
        layout=layout,
        terms=terms,
        warehouse=warehouse,
        graph=graph,
        registry=registry,
        answers=results.governed_answers,
    )
    _stage_six(reporter, report)
    return _compose(
        dependencies,
        out,
        colour,
        model_free=False,
        seed=seed,
        layout=layout,
        world=world,
        report=report,
        records=records,
        registry=registry,
        results=results,
        absence_attempt=results.absence_attempt,
    )


def _model_free_rest(
    dependencies: RunnerDependencies,
    out: OutputStream,
    reporter: ProgressReporter,
    colour: bool,
    *,
    seed: int,
    layout: OutputLayout,
    world: Any,
    terms: Any,
    warehouse: Any,
    graph: Any,
    registry: Any,
    claim_count: int | None,
) -> Outcome:
    reporter.stage_started(4, "governed_harness", "Governed claim path (no model)")
    connection = warehouse.open_governed_connection()
    try:
        records = governed_records(
            dependencies.executor(connection, graph, registry),
            dependencies.traversal(graph),
            registry,
            terms.cohort_identifier,
        )
    finally:
        connection.close()
    reporter.stage_finished(
        4, "governed_harness", f"{len(records.six) + 1} governed records"
    )
    reporter.stage_not_run(5, "ungoverned_harness", "Ungoverned harness")
    # `AC7.3.7`: the warehouse-only attempt needs no model, so it runs here too, from
    # the one module permitted to reach the ungoverned harness. No client is built.
    from meaninggate.runner.harness_stages import best_effort_absence_attempt

    absence_attempt = best_effort_absence_attempt(warehouse)
    reporter.stage_started(
        6, "verifying_against_ground_truth", "Verifying against ground truth"
    )
    report, records = _verification_display(
        dependencies,
        model_free=True,
        seed=seed,
        claim_count=claim_count,
        layout=layout,
        terms=terms,
        warehouse=warehouse,
        graph=graph,
        registry=registry,
        answers=(),
    )
    _stage_six(reporter, report)
    return _compose(
        dependencies,
        out,
        colour,
        model_free=True,
        seed=seed,
        layout=layout,
        world=world,
        report=report,
        records=records,
        registry=registry,
        results=None,
        absence_attempt=absence_attempt,
    )


# --- composition, then the decision --------------------------------------------


def _compose(
    dependencies: RunnerDependencies,
    out: OutputStream,
    colour: bool,
    *,
    model_free: bool,
    seed: int,
    layout: OutputLayout,
    world: Any,
    report: Any,
    records: Any,
    registry: Any,
    results: Any | None,
    absence_attempt: Any,
) -> Outcome:
    from meaninggate.verification.catalogue import CheckIdentifier

    rows = rows_by_identifier(report)
    if model_free:
        reproducible = rows[
            CheckIdentifier.GOVERNED_CLAIM_PATH_REPRODUCIBLE_ACROSS_EVALUATIONS
        ]
        verifiable = rows[
            CheckIdentifier.GOVERNED_CLAIM_PATH_MATCHES_GROUND_TRUTH_MANIFEST
        ]
    else:
        reproducible = rows[CheckIdentifier.GOVERNED_CLAIM_SET_REPRODUCIBLE_ACROSS_RUNS]
        verifiable = rows[CheckIdentifier.GOVERNED_ANSWER_MATCHES_GROUND_TRUTH_MANIFEST]
    governed_count = 0 if results is None else len(results.governed_answers)
    contrast = ContrastValues(
        governed=governed_cells(
            world=world,
            records=records,
            reproducible_row=reproducible,
            verifiable_row=verifiable,
        ),
        ungoverned=None if model_free else ungoverned_cells(report.distribution),
        governed_run_count=governed_count,
    )
    sections: list[tuple[str, ...]] = [render_contrast_section(contrast, colour=colour)]
    if model_free:
        sections.append(render_model_free_ungoverned_section(colour=colour))
        root_cause, party, path = root_cause_and_party(world, records.absence_finding)
        sections.append(
            render_model_free_governed_section(
                ModelFreeGovernedValues(
                    claim_values=(
                        claim_value(
                            records.governed_rate.metric_name.value,
                            records.governed_rate,
                        ),
                        claim_value(
                            records.dollars_at_risk.metric_name.value,
                            records.dollars_at_risk,
                        ),
                    ),
                    root_cause=root_cause,
                    accountable_party=party,
                    root_cause_graph_path=path,
                    absence_attempt=best_effort_absence_values(absence_attempt),
                ),
                colour=colour,
            )
        )
    else:
        assert results is not None
        low, high = money_bounds(report.distribution)
        sections.append(
            render_ungoverned_section(
                UngovernedValues(
                    capability_lines=results.ungoverned_capability_lines,
                    iteration_count=report.distribution.ungoverned_iteration_count,
                    shown_run=shown_run(results.ungoverned_outcome),
                    distribution=report.distribution,
                    record_path=layout.display(layout.run_record_path),
                    money_low=low,
                    money_high=high,
                ),
                colour=colour,
            )
        )
        first = results.governed_answers[0]
        sections.append(
            render_governed_section(
                GovernedValues(
                    capability_lines=results.governed_capability_lines,
                    prose=first.prose,
                    governed_run_count=governed_count,
                    lineage_identifiers=tuple(
                        claim.lineage_identifier for claim in first.claim_set
                    ),
                    reference_entries=tuple(
                        ReferenceEntry(entry) for entry in first.reference_block_entries
                    ),
                    answer_verdict=verdict_cell(verifiable),
                    claim_set_verdict=verdict_cell(reproducible),
                    prose_identity_observed=rows[
                        CheckIdentifier.GOVERNED_PROSE_IDENTITY_ACROSS_RUNS
                    ].observed,
                    absence_attempt=best_effort_absence_values(absence_attempt),
                ),
                colour=colour,
            )
        )
    verification = verification_values(
        dependencies,
        report=report,
        model_free=model_free,
        seed=seed,
        claim_count=len(world.claims),
        layout=layout,
        governed_run_count=governed_count,
    )
    sections.append(render_verification_section(verification, colour=colour))
    reading = dependencies.read_spread(records.six)
    sections.append(
        render_six_definitions_section(
            six_definitions_values(records.six, registry, reading, seed), colour=colour
        )
    )
    for lines in sections:
        out.line()
        out.lines(lines)
    counts = verification.counts
    reason = decide(
        "model_free" if model_free else "full_run",
        failed_count=report.failed_count,
        thesis_outcome=report.thesis_outcome.value,
    )
    return Outcome(reason, _sentence(reason, counts.passed, counts.skipped, model_free))


def _sentence(reason: ExitReason, passed: int, skipped: int, model_free: bool) -> str:
    if reason is ExitReason.CHECK_FAILED:
        return model_free_check_failed_words() if model_free else check_failed_words()
    if reason is ExitReason.THESIS_NOT_DEMONSTRATED:
        return thesis_not_demonstrated_words()
    if reason is ExitReason.MODEL_FREE_COMPLETE:
        return model_free_complete_words(passed, skipped)
    return all_good_words(passed)
