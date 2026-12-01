"""The dedicated six-rate command, `python -m meaninggate.six_definitions` (`W3`).

It prints SIX DEFINITIONS and the trailer, and nothing else: no RUN, no PROGRESS, no
gate, no binding, no manifest, no verification and no model (`BR9.1`, `AC1.2.1`). It
imports nothing from the transport, the gate or the verifier; that import discipline
is the one lever on `AC1.2.4`'s 60-second margin that changes no requirement.
Nothing it prints is specific to the run, so two runs at one seed print identical
bytes (`BR9.6`). It exits 1 when U8's band check says "outside" (`BR9.9`).
"""

from __future__ import annotations

from meaninggate.foundations.output_vocabulary import TerminalCapabilityProfile
from meaninggate.runner import world_stages
from meaninggate.runner.command_line import Invocation
from meaninggate.runner.composer.six_definitions_section import (
    render_six_definitions_section,
)
from meaninggate.runner.dependencies import RunnerDependencies
from meaninggate.runner.display_values import six_definitions_values
from meaninggate.runner.exit_decision import (
    ExitReason,
    Outcome,
    decide,
    six_definitions_words,
)
from meaninggate.runner.output_layout import (
    OutputLayout,
    claimed_warehouse,
    invocation_identifier,
)
from meaninggate.runner.output_stream import OutputStream
from meaninggate.runner.progress import ProgressReporter
from meaninggate.runner.verification_stage import six_records


def run_six_definitions(
    invocation: Invocation,
    dependencies: RunnerDependencies,
    out: OutputStream,
    profile: TerminalCapabilityProfile,
    reporter: ProgressReporter,
    *,
    claim_count_for_tests: int | None = None,
) -> Outcome:
    seed = invocation.seed
    layout = OutputLayout(  # for the warehouse's name only: no output root is made
        dependencies.resolved_directory(),
        invocation_identifier(dependencies.clock(), seed),
    )
    reporter.enter("generating the world")
    world, _ = world_stages.generate_world(dependencies, seed, claim_count_for_tests)
    with claimed_warehouse(layout.warehouse_path):
        reporter.enter("loading the warehouse")
        warehouse, _ = world_stages.load_warehouse(
            dependencies, world, layout.warehouse_path
        )
        reporter.enter("computing the six definitions")
        graph = world_stages.materialise_graph(dependencies, world)
        registry = dependencies.registry()
        connection = warehouse.open_governed_connection()
        try:
            six = six_records(
                dependencies.executor(connection, graph, registry), registry
            )
        finally:
            connection.close()
    reading = dependencies.read_spread(six)
    out.lines(
        render_six_definitions_section(
            six_definitions_values(six, registry, reading, seed),
            colour=profile.colour_supported,
        )
    )
    reason = decide("six_definitions", spread_position=reading.position)
    return Outcome(
        reason,
        six_definitions_words(
            reading.ratio_text, within=reason is ExitReason.SIX_DEFINITIONS_COMPLETE
        ),
    )
