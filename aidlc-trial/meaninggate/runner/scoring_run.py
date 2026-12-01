"""The opt-in scoring command (`W4`, `SD2` S2).

`python -m meaninggate --score-refusal-evaluation --seed N --claim-count N`. It never
runs from the full or model-free run, so those stay at their stated call counts.

The scoring record is claimed with exclusive create before any model call, and the
results file is refused if it exists, before and after that claim, because U7's
writer replaces a file in place (`BR11.3`, `NFR4.5`). A failure after the claim leaves
the record with no completion: that is the record that the run stopped, and later
runs refuse to append to it. Nothing under the output root is deleted.

It exits 0 once the results are written, whatever the scores (`BR11.6`).
"""

from __future__ import annotations

from meaninggate.foundations.output_vocabulary import TerminalCapabilityProfile
from meaninggate.runner import world_stages
from meaninggate.runner.command_line import DEFAULT_SEED, Invocation
from meaninggate.runner.composer.run_section import render_run_section
from meaninggate.runner.composer.scoring_section import render_scoring_section
from meaninggate.runner.composer.text import heading, untrusted_inline
from meaninggate.runner.composer.views import (
    ModelLine,
    PlannedCalls,
    RunSectionValues,
    ScoringValues,
)
from meaninggate.runner.dependencies import RunnerDependencies
from meaninggate.runner.exit_decision import (
    Outcome,
    decide,
    scoring_complete_words,
)
from meaninggate.runner.model_settings import (
    DEFAULT_REGION,
    DEFAULT_TEMPERATURE,
    read_raw,
    validate,
)
from meaninggate.runner.output_layout import (
    OutputLayout,
    claimed_warehouse,
    invocation_identifier,
)
from meaninggate.runner.output_stream import OutputStream
from meaninggate.runner.progress import ProgressReporter
from meaninggate.runner.refusals import StartRefused, credentials_not_found

#: The scoring command's header range: generation and load, plus the same
#: UNMEASURED per-call allowance as the full run, for each evaluation question.
SCORING_DURATION_MINUTES: tuple[int, int] = (9, 34)


def run_scoring(
    invocation: Invocation,
    dependencies: RunnerDependencies,
    out: OutputStream,
    profile: TerminalCapabilityProfile,
    reporter: ProgressReporter,
    *,
    claim_count_for_tests: int | None = None,
) -> Outcome:
    from meaninggate.foundations.run_record import CommandName
    from meaninggate.refusal_evaluation.evaluation_set import (
        evaluation_set_identifier,
    )
    from meaninggate.refusal_evaluation.questions import EVALUATION_SET
    from meaninggate.refusal_evaluation.scoring import render_scoring_summary
    from meaninggate.runner import harness_stages

    colour = profile.colour_supported
    seed = invocation.seed
    claim_count = invocation.claim_count
    assert claim_count is not None  # required by the parser (`BR11.1`)
    layout = OutputLayout(
        dependencies.resolved_directory(),
        invocation_identifier(dependencies.clock(), seed),
    )
    reporter.invocation_identifier = layout.invocation_identifier
    question_count = len(EVALUATION_SET)
    raw = read_raw(dependencies.resolved_environment())
    out.lines(
        render_run_section(
            RunSectionValues(
                seed=seed,
                question_text=evaluation_set_identifier(),
                question_label="Question set, by its identifier:",
                stage_count=4,
                total_call_count=question_count,
                planned_calls=(
                    PlannedCalls(
                        "governed harness",
                        question_count,
                        "one per evaluation question",
                    ),
                ),
                duration_range_minutes=SCORING_DURATION_MINUTES,
                model_line=ModelLine(
                    model_identifier=untrusted_inline(
                        raw.model_identifier or "(not set)"
                    ),
                    temperature=untrusted_inline(
                        # `is None`, as `demonstration_run.header_values` does: with
                        # `or`, an EMPTY variable was shown as 0.7 here and as empty
                        # there, so one command displayed a temperature nobody set
                        # before refusing it (build-and-test loop-back 1, step 51).
                        DEFAULT_TEMPERATURE
                        if raw.temperature is None
                        else raw.temperature
                    ),
                    region=untrusted_inline(raw.region or DEFAULT_REGION),
                ),
            ),
            colour=colour,
        )
    )
    settings = validate(raw)
    source = dependencies.credential_check(settings.region)
    if source.method is None:
        raise StartRefused(
            credentials_not_found(
                untrusted_inline(source.unresolvable_because or ""),
                source.error_class_name,
            )
        )
    layout.refuse_existing_scoring_files()  # P8, writes nothing

    out.line()
    out.line(heading("PROGRESS", colour), flush=True)
    reporter.stage_started(
        1, "generating_world", f"Generating synthetic payor world (seed {seed})"
    )
    world, _ = world_stages.generate_world(dependencies, seed, claim_count)
    terms = world_stages.bind_terms(
        dependencies, world, seed=seed, default_seed=DEFAULT_SEED
    )
    layout.claim_scoring_record()  # S1'; the results re-check follows at stage 3
    reporter.stage_finished(1, "generating_world", f"{len(world.claim_lines):,} lines")

    # Stage 2 starts before the claim, so a claim refusal is reported inside it.
    reporter.stage_started(2, "building_warehouse", "Building warehouse")
    with claimed_warehouse(
        layout.warehouse_path, (layout.scoring_record_path,), layout.base_directory
    ):
        warehouse, rows = world_stages.load_warehouse(
            dependencies, world, layout.warehouse_path
        )
        graph = world_stages.materialise_graph(dependencies, world)
        reporter.stage_finished(2, "building_warehouse", f"{rows:,} rows")

        reporter.stage_started(3, "governed_harness", "Governed harness")
        layout.refuse_results_after_claim()  # before any model call (`D3`)
        registry = dependencies.registry()
        run = harness_stages.open_run(
            dependencies,
            settings=settings,
            identifier=layout.invocation_identifier,
            seed=seed,
            record_path=layout.scoring_record_path,
            command=CommandName.SCORING_RUN,
            question_text=evaluation_set_identifier(),
            expected_calls=question_count,
        )
        connection = warehouse.open_governed_connection()
        try:
            harness = dependencies.governed_harness(
                model_client=run.client,
                store=run.store,
                header=run.header,
                clock=dependencies.clock,
                registry=registry,
                executor=dependencies.executor(connection, graph, registry),
                traversal=dependencies.traversal(graph),
                term_bindings=terms.bindings,
                report_progress=False,
                progress_callback=reporter.scoring_harness_iteration,
            )
            reporter.stage_finished(3, "governed_harness", "ready")
            outcome = dependencies.score_evaluation_set(
                harness=harness,
                store=run.store,
                header=run.header,
                seed=seed,
                claim_count=claim_count,
                clock=dependencies.clock,
                results_path=layout.scoring_results_path,
                report_progress=False,
                progress_callback=reporter.scoring_question,
            )
        finally:
            connection.close()
    out.line()
    out.lines(
        render_scoring_section(
            ScoringValues(
                summary_lines=tuple(render_scoring_summary(outcome.summary)),
                results_path=layout.display(layout.scoring_results_path),
                record_path=layout.display(layout.scoring_record_path),
                run_record_identifier=outcome.run_record_identifier,
            ),
            colour=colour,
        )
    )
    return Outcome(decide("scoring_run"), scoring_complete_words())
