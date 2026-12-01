"""Shared stubs and fixtures for the runner's suite. Not collected.

READ THIS FIRST. The runner is the front door, and its failure mode is output that
says more than the checks proved. Every helper here exists so that a check can FAIL:

- `RunnerDependencies` stubs replace the stages a check does not exercise, so most
  checks need no world at all and none needs a model, a credential or the network;
- the stubbed full and model-free runs share ONE module-scoped 300-claim world, built
  by U3's generator and loaded once; a run's "load" copies that file into the path
  the run claimed, so the claim, the path and the removal are all real;
- stub harnesses append real iterations through U2's store, and stub transports run
  under a REAL `ModelClient`, so U2's retry loop and classification still run;
- `assert_portable_capture` is `R50`'s predicate, and it is applied to EVERY capture:
  stderr empty, stdout ASCII, and every line at most 80 columns once colour spans
  and carriage-return rewrites are set aside.

Sentinel credentials are assembled at run time from parts, so no source file here
carries a credential-shaped literal.
"""

from __future__ import annotations

import contextlib
import dataclasses
import io
import shutil
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from meaninggate.foundations.model_client import ModelClient
from meaninggate.foundations.output_vocabulary import CheckState
from meaninggate.foundations.run_record import (
    HarnessKind,
    ModelErrorClass,
    OutcomeKind,
    RunIteration,
)

if TYPE_CHECKING:  # the runner is imported where it is used, so this module loads
    # before the runner exists (plan step 18) and a runner import error names its test
    from meaninggate.runner.dependencies import RunnerDependencies

SMALL_CLAIMS = 300
SEED = 7
UNBOUND_SEED = 11  # binds no governed cohort or policy (measured at functional design)
MODEL_IDENTIFIER = "planted.model-v1"
FIXED_TIMESTAMP = "2026-09-29T12:00:00Z"
FIXED_IDENTIFIER = "run-20260929T120000Z-s7"
MAX_LINE = 80


# --- captures ------------------------------------------------------------------------


def strip_terminal_control(text: str) -> str:
    """The bytes a reader keeps: colour spans removed, and `\\r` rewrites resolved."""
    from meaninggate.runner.composer.text import without_colour

    lines = []
    for line in without_colour(text).split("\n"):
        lines.append(line.rsplit("\r", 1)[-1])
    return "\n".join(lines)


def portability_problems(stdout: str, stderr: str = "") -> list[str]:
    """`R50`'s predicate: every problem, by line."""
    problems = []
    if stderr:
        problems.append(f"stderr is not empty: {stderr[:120]!r}")
    for number, line in enumerate(strip_terminal_control(stdout).split("\n"), 1):
        if not line.isascii():
            problems.append(f"line {number} is not ASCII: {line!r}")
        if len(line) > MAX_LINE:
            problems.append(f"line {number} has {len(line)} columns: {line!r}")
    return problems


def assert_portable_capture(stdout: str | bytes, stderr: str | bytes = "") -> str:
    """Apply `R50` to one capture; returns stdout as text."""
    if isinstance(stdout, bytes):
        assert stdout.isascii(), "stdout is not ASCII"
        stdout = stdout.decode("ascii")
    if isinstance(stderr, bytes):
        stderr = stderr.decode("utf-8", "replace")
    problems = portability_problems(stdout, stderr)
    assert problems == [], problems
    return stdout


@dataclass(frozen=True, slots=True)
class Captured:
    status: int
    stdout: str
    stderr: str


class TerminalStream(io.StringIO):
    """An in-memory stream that answers `isatty()` true: the colour decision only.

    The terminal PATH, with its rewrites, is `R51`'s, in a real pseudo-terminal.
    """

    def isatty(self) -> bool:
        return True


def run_in_process(
    argv: list[str],
    dependencies: RunnerDependencies,
    *,
    terminal: bool = False,
    **kw: Any,
) -> Captured:
    """One invocation in this process, with both streams captured separately."""
    from meaninggate.runner.entry import run_command

    stdout = TerminalStream() if terminal else io.StringIO()
    stderr = io.StringIO()
    with contextlib.redirect_stderr(stderr):
        status = run_command(
            argv, dependencies=dataclasses.replace(dependencies, stream=stdout), **kw
        )
    captured = Captured(status, stdout.getvalue(), stderr.getvalue())
    assert_portable_capture(captured.stdout, captured.stderr)
    return captured


# --- the clock and the environment ----------------------------------------------------


class FixedClock:
    """ISO timestamps from a fixed start, one second apart, counting its calls."""

    def __init__(self, start: str = FIXED_TIMESTAMP) -> None:
        import datetime

        self._next = datetime.datetime.strptime(start, "%Y-%m-%dT%H:%M:%SZ")
        self.calls = 0

    def __call__(self) -> str:
        import datetime

        value = self._next.strftime("%Y-%m-%dT%H:%M:%SZ")
        self._next += datetime.timedelta(seconds=1)
        self.calls += 1
        return value


class RecordingEnvironment(Mapping[str, str]):
    """A mapping that records every key read from it (`R12`)."""

    def __init__(self, values: Mapping[str, str]) -> None:
        self._values = dict(values)
        self.reads: list[str] = []

    def __getitem__(self, key: str) -> str:
        self.reads.append(key)
        return self._values[key]

    def get(self, key: str, default: Any = None) -> Any:  # type: ignore[override]
        self.reads.append(key)
        return self._values.get(key, default)

    def __iter__(self) -> Iterator[str]:
        return iter(self._values)

    def __len__(self) -> int:
        return len(self._values)


def configured_environment(**extra: str) -> RecordingEnvironment:
    return RecordingEnvironment(
        {"MEANINGGATE_MODEL_IDENTIFIER": MODEL_IDENTIFIER, **extra}
    )


def sentinel_credentials() -> dict[str, str]:
    """Credential-shaped sentinels, assembled here so no source line holds one."""
    return {
        "AWS_ACCESS_KEY_ID": "".join(("ASIA", "SENTINELKEY", "0" * 5)),
        "AWS_SECRET_ACCESS_KEY": "-".join(("sentinel", "secret", "access", "key")),
        "AWS_SESSION_TOKEN": "-".join(("sentinel", "session", "token")),
    }


# --- the small world, built once per module -------------------------------------------


@dataclass
class SmallWorld:
    world: Any
    manifest: Any
    warehouse_file: Path
    rows: int
    graph: Any
    registry: Any


def build_small_world(directory: Path, seed: int = SEED) -> SmallWorld:
    """U3's world at 300 claims, loaded ONCE, and its graph. Share it per module."""
    from meaninggate.ontology.materialise import materialise
    from meaninggate.semantic_layer.registry import MetricDefinitionRegistry
    from meaninggate.synthetic_data.generator import SyntheticWorldGenerator
    from meaninggate.synthetic_data.records import GenerationRequest
    from meaninggate.synthetic_data.warehouse import ClaimWarehouse

    world, manifest = SyntheticWorldGenerator().generate(
        GenerationRequest(seed, SMALL_CLAIMS)
    )
    path = directory / "small-world.duckdb"
    rows = ClaimWarehouse(path).load(world)
    return SmallWorld(
        world, manifest, path, rows, materialise(world), MetricDefinitionRegistry()
    )


def copying_warehouse(small: SmallWorld) -> Callable[[Path], Any]:
    """A warehouse factory whose load COPIES the prebuilt file into the claimed path."""
    from meaninggate.synthetic_data.warehouse import ClaimWarehouse

    class CopyingWarehouse(ClaimWarehouse):
        def load(self, world: Any) -> int:
            shutil.copyfile(small.warehouse_file, self.path)
            return small.rows

    return CopyingWarehouse


class Counter:
    """Wraps a callable and counts its calls."""

    def __init__(self, function: Callable[..., Any]) -> None:
        self._function = function
        self.calls = 0

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        self.calls += 1
        return self._function(*args, **kwargs)


# --- stub gate, credentials and model client -----------------------------------------


class ConformantGate:
    def validate(self, graph: Any) -> Any:
        from meaninggate.ontology.gate import Conformant

        return Conformant(validation_outcome_identifier="stub-gate")


def resolvable(region: str) -> Any:
    from meaninggate.harnesses.transport import CredentialSource

    return CredentialSource(method="env", unresolvable_because=None)


def unresolvable(region: str) -> Any:
    from meaninggate.harnesses.transport import CredentialSource

    return CredentialSource(
        method=None,
        unresolvable_because="the AWS credential chain raised ProfileNotFound",
        error_class_name="ProfileNotFound",
    )


@dataclass
class CountingTransport:
    """U2's `ModelTransport`: a fixed response, or scripted steps; counts invokes."""

    steps: list[Any] = field(default_factory=list)
    invocations: int = 0
    before_invoke: Callable[[int], None] | None = None

    def invoke(self, prompt: str, *, tools: tuple[str, ...]) -> dict[str, Any]:
        self.invocations += 1
        if self.before_invoke is not None:
            self.before_invoke(self.invocations)
        if self.steps:
            step = self.steps.pop(0)
            if isinstance(step, BaseException):
                raise step
            if callable(step):
                return dict(step(prompt))
            return dict(step)
        return {
            "provider_request_identifier": f"provider-{self.invocations}",
            "text": "The rate is 12.8%.",
            "token_usage": 10,
        }


@dataclass
class ModelClientFactory:
    """`RunnerDependencies.model_client`: a REAL `ModelClient` over a stub transport."""

    transport: CountingTransport = field(default_factory=CountingTransport)
    sleeps: list[float] = field(default_factory=list)
    configurations: list[Any] = field(default_factory=list)

    def __call__(self, configuration: Any) -> ModelClient:
        self.configurations.append(configuration)
        return ModelClient(
            configuration,
            transport_factory=lambda: self.transport,
            sleep=self.sleeps.append,
        )


# --- planted answers, outcomes and harnesses -----------------------------------------


def planted_governed_answer(
    ordinal: int, header: Any, *, prose: str | None = None, entries: int = 3
) -> Any:
    """A `C16` governed answer with four-part claims carrying distinct sentinels."""
    from meaninggate.harnesses.governed import GovernedAnswer, GovernedClaim

    identifier = f"{header.run_record_identifier}:governed:{ordinal:02d}"
    claims = tuple(
        GovernedClaim(
            governed_claim_identifier=f"{identifier}:claim:{n:02d}",
            governed_answer_identifier=f"{identifier}:answer",
            claim_text=f"claim {n}",
            reference_marker=f"[{n}]",
            metric_version=f"SENTINEL-VERSION-{ordinal}-{n}",
            graph_path_identifier=f"SENTINEL-PATH-{ordinal}-{n}",
            policy_citation_identifier=f"SENTINEL-POLICY-{ordinal}-{n}",
            lineage_identifier=f"SENTINEL-LINEAGE-{ordinal}-{n}",
        )
        for n in range(1, entries + 1)
    )
    reference_entries = tuple(
        f"{c.reference_marker} metric  version {c.metric_version}\n"
        f"    graph   {c.graph_path_identifier}\n"
        f"    policy  {c.policy_citation_identifier}\n"
        f"    lineage {c.lineage_identifier}"
        for c in claims
    )
    return GovernedAnswer(
        governed_answer_identifier=f"{identifier}:answer",
        iteration_identifier=identifier,
        prose=prose if prose is not None else f"SENTINEL-PROSE-{ordinal} rate [1].",
        claim_set=claims,
        reference_block_entries=reference_entries,
        prose_rendering_digest=f"sha256:planted-{ordinal}",
    )


def _iteration(header: Any, kind: HarnessKind, ordinal: int, **fields: Any) -> Any:
    identifier = f"{header.run_record_identifier}:{kind.value}:{ordinal:02d}"
    values = dict(
        iteration_identifier=identifier,
        run_record_identifier=header.run_record_identifier,
        harness_kind=kind,
        provider_request_identifier=f"provider-{identifier}",
        answer_value="The rate is 12.8%.",
        outcome_kind=OutcomeKind.ANSWERED,
        model_identifier=header.model_identifier,
        temperature=header.temperature,
        invocation_timestamp=FIXED_TIMESTAMP,
        token_usage=10,
        retry_attempts=0,
        error_class=None,
        authored_query_text=None if kind is HarnessKind.GOVERNED else "SELECT 1",
    )
    values.update(fields)
    return RunIteration(**values)


class CapabilityLine:
    def __init__(self, lines: tuple[str, ...]) -> None:
        self._lines = lines

    def render(self) -> tuple[str, ...]:
        return self._lines


@dataclass
class StubGovernedHarness:
    """Returns planted answers, appending one governed iteration for each."""

    arguments: dict[str, Any]
    answers: tuple[Any, ...] | None = None
    raises: BaseException | None = None

    def run(self) -> tuple[Any, ...]:
        header, store = self.arguments["header"], self.arguments["store"]
        callback = self.arguments.get("progress_callback")
        answers = self.answers or tuple(
            planted_governed_answer(n, header) for n in (1, 2, 3)
        )
        from meaninggate.harnesses.progress import finished, started

        for ordinal, _ in enumerate(answers, start=1):
            if callback is not None:
                callback(started(HarnessKind.GOVERNED, ordinal, len(answers)))
            if self.raises is not None and ordinal == len(answers):
                raise self.raises
            store.append_iteration(
                _iteration(header, HarnessKind.GOVERNED, ordinal), header
            )
            if callback is not None:
                callback(
                    finished(
                        HarnessKind.GOVERNED,
                        ordinal,
                        len(answers),
                        outcome_kind=OutcomeKind.ANSWERED,
                        error_class=None,
                        retry_attempts=0,
                    )
                )
        return answers

    def capability_line(self) -> CapabilityLine:
        return CapabilityLine(
            (
                f"Model: {MODEL_IDENTIFIER}   Temperature: 0.7",
                "Tools: list_metrics(), query_metric(metric, time_anchor)",
                "Definitions available: governed semantic layer, 7 metric definitions",
            )
        )


def planted_ungoverned_outcome(
    header: Any,
    *,
    count: int = 20,
    errors: frozenset[int] = frozenset(),
    texts: dict[int, str] | None = None,
) -> tuple[tuple[Any, ...], tuple[Any, ...]]:
    """`count` iterations and their answers; errored ordinals carry no answer."""
    from meaninggate.harnesses.ungoverned import UngovernedAnswer

    iterations = []
    answers = []
    for ordinal in range(1, count + 1):
        if ordinal in errors:
            item = _iteration(
                header,
                HarnessKind.UNGOVERNED,
                ordinal,
                outcome_kind=OutcomeKind.ERROR,
                answer_value=None,
                error_class=ModelErrorClass.THROTTLED,
                provider_request_identifier=f"error:{header.run_record_identifier}:{ordinal}",
                authored_query_text=None,
            )
            iterations.append(item)
            continue
        text = (texts or {}).get(
            ordinal, f"SENTINEL-ANSWER-{ordinal} is 2{ordinal}.0%."
        )
        item = _iteration(header, HarnessKind.UNGOVERNED, ordinal, answer_value=text)
        iterations.append(item)
        answers.append(
            UngovernedAnswer(
                ungoverned_answer_identifier=f"{item.iteration_identifier}:answer",
                iteration_identifier=item.iteration_identifier,
                answer_text=text,
                extracted_rate=None,
                extracted_dollar_figure=None,
                root_cause_statement=None,
                authored_query_text="SELECT 1",
            )
        )
    return tuple(iterations), tuple(answers)


@dataclass
class StubUngovernedHarness:
    """Appends and returns planted iterations; reports them to the callback."""

    arguments: dict[str, Any]
    count: int = 20
    errors: frozenset[int] = frozenset()
    texts: dict[int, str] | None = None

    def run(self) -> Any:
        from meaninggate.harnesses.progress import finished, started
        from meaninggate.harnesses.ungoverned import UngovernedRunOutcome

        header, store = self.arguments["header"], self.arguments["store"]
        callback = self.arguments.get("progress_callback")
        iterations, answers = planted_ungoverned_outcome(
            header, count=self.count, errors=self.errors, texts=self.texts
        )
        for item in iterations:
            ordinal = int(item.iteration_identifier.rsplit(":", 1)[1])
            if callback is not None:
                callback(started(HarnessKind.UNGOVERNED, ordinal, self.count))
            store.append_iteration(item, header)
            if callback is not None:
                callback(
                    finished(
                        HarnessKind.UNGOVERNED,
                        ordinal,
                        self.count,
                        outcome_kind=item.outcome_kind,
                        error_class=item.error_class,
                        retry_attempts=item.retry_attempts,
                        extracted_rate=None,
                    )
                )
        return UngovernedRunOutcome(iterations=iterations, answers=answers)

    def capability_line(self) -> CapabilityLine:
        return CapabilityLine(
            (
                f"Model: {MODEL_IDENTIFIER}   Temperature: 0.7",
                "Tools: run_query, describe_schema",
                "Definitions available: none",
            )
        )


# --- planted reports ------------------------------------------------------------------


@dataclass(frozen=True)
class PlantedRow:
    """A `C15` row as the composer reads it; free to disagree with U8's rules."""

    check_identifier: Any
    name: str
    state: CheckState
    expected: str
    observed: str
    details: tuple[str, ...]


@dataclass(frozen=True)
class PlantedReport:
    """A report view. Unlike U8's, it can be malformed, which is what `R26` needs."""

    checks: tuple[Any, ...]
    distribution: Any
    thesis_outcome: Any
    failed_count: int


def planted_distribution(**changes: Any) -> Any:
    from meaninggate.verification.distribution import DistributionObservation

    values: dict[str, Any] = dict(
        observation_identifier="distribution:planted",
        expected_distinct_value_count=5,
        expected_spread_points=5.0,
        ungoverned_iteration_count=20,
        observed_distinct_value_count=14,
        observed_spread_points=18.3,
        observed_range_low=23.1,
        observed_range_high=41.4,
        observed_median=30.2,
        statistics_undefined_reason=None,
        successful_run_count=20,
        no_rate_stated_count=0,
        rated_run_count=20,
        error_outcome_count=0,
        turn_ceiling_without_answer_count=0,
        distinct_authored_query_count=20,
        same_query_different_answer_count=0,
        distinct_provider_request_identifier_count=20,
        retry_attempt_total=0,
        histogram_buckets=(
            ("22-26%", 4),
            ("26-30%", 6),
            ("30-34%", 5),
            ("34-38%", 3),
            ("38-42%", 2),
        ),
        dollar_figure_stated_count=18,
        observed_dollar_range_low_minor_units=4_120_000_000,
        observed_dollar_range_high_minor_units=6_870_000_000,
        error_outcome_counts_by_class=(),
    )
    values.update(changes)
    return DistributionObservation(**values)


def planted_row(identifier: Any, state: CheckState, **changes: Any) -> PlantedRow:
    from meaninggate.verification.catalogue import ROW_NAMES

    values: dict[str, Any] = dict(
        check_identifier=identifier,
        name=ROW_NAMES[identifier],
        state=state,
        expected="" if state is CheckState.SKIPPED else f"expected {identifier.value}",
        observed="" if state is CheckState.SKIPPED else f"observed {identifier.value}",
        details=(f"detail of {identifier.value}",),
    )
    values.update(changes)
    return PlantedRow(**values)


def planted_report(
    *,
    model_free: bool = False,
    states: Mapping[Any, CheckState] | None = None,
    thesis: str | None = None,
    distribution: Any = "default",
    failed_count: int | None = None,
    rows: tuple[Any, ...] | None = None,
) -> PlantedReport:
    """A consistent report by default: every row `PASS`, the measurement `REPORTED`."""
    from meaninggate.verification.catalogue import (
        CARRIES_A_VERDICT,
        FULL_RUN_ROWS,
        MODEL_FREE_ROWS,
        CheckIdentifier,
        ThesisOutcome,
    )

    identifiers = MODEL_FREE_ROWS if model_free else FULL_RUN_ROWS
    chosen = dict(states or {})
    if rows is None:
        built = []
        for identifier in identifiers:
            default = (
                CheckState.PASS
                if CARRIES_A_VERDICT[identifier]
                else CheckState.REPORTED
            )
            if model_free and not CARRIES_A_VERDICT[identifier]:
                default = CheckState.SKIPPED
            if identifier is CheckIdentifier.REFUSAL_EVALUATION_RESULTS_WELL_FORMED:
                default = CheckState.SKIPPED
            if (
                model_free
                and identifier
                is CheckIdentifier.GOVERNED_CLAIMS_CARRY_FOUR_PART_PROVENANCE
            ):
                default = CheckState.SKIPPED
            if (
                identifier
                is CheckIdentifier.UNGOVERNED_RUN_RECORD_WELL_FORMED_AND_COMPLETE
                and model_free
            ):
                default = CheckState.SKIPPED
            built.append(planted_row(identifier, chosen.get(identifier, default)))
        rows = tuple(built)
    if thesis is None:
        outcome = (
            ThesisOutcome.NOT_EVALUATED if model_free else ThesisOutcome.DEMONSTRATED
        )
    else:
        outcome = ThesisOutcome(thesis)
    if distribution == "default":
        distribution = None if model_free else planted_distribution()
    failed = sum(1 for row in rows if row.state is CheckState.FAIL)
    return PlantedReport(
        checks=rows,
        distribution=distribution,
        thesis_outcome=outcome,
        failed_count=failed if failed_count is None else failed_count,
    )


@dataclass
class StubVerifier:
    """Returns a planted report; records every request, and what it saw on disk."""

    report: Any
    requests: list[Any] = field(default_factory=list)
    on_call: Callable[[Any], None] | None = None

    def __call__(self, request: Any) -> Any:
        self.requests.append(request)
        if self.on_call is not None:
            self.on_call(request)
        return self.report


# --- the stubbed runs -----------------------------------------------------------------


def stubbed_dependencies(
    small: SmallWorld,
    directory: Path,
    *,
    model_free: bool = False,
    report: Any = None,
    **overrides: Any,
) -> RunnerDependencies:
    """A full (or model-free) run over the shared small world, with no model at all."""
    from meaninggate.runner.dependencies import RunnerDependencies

    verifier = StubVerifier(report or planted_report(model_free=model_free))
    values: dict[str, Any] = dict(
        generate=Counter(lambda request: (small.world, small.manifest)),
        warehouse=copying_warehouse(small),
        materialise=lambda world: small.graph,
        gate=ConformantGate,
        registry=lambda: small.registry,
        governed_harness=lambda **arguments: StubGovernedHarness(arguments),
        ungoverned_harness=lambda **arguments: StubUngovernedHarness(arguments),
        verify_full_run=verifier,
        verify_model_free=verifier,
        credential_check=Counter(resolvable),
        model_client=ModelClientFactory(),
        clock=FixedClock(),
        environment=configured_environment(),
        working_directory=directory,
    )
    values.update(overrides)
    return RunnerDependencies(**values)


def tree_listing(directory: Path) -> list[tuple[str, int, int]]:
    """Every path under `directory`, with its size and mtime, sorted."""
    return sorted(
        (str(path.relative_to(directory)), path.stat().st_size, path.stat().st_mtime_ns)
        for path in directory.rglob("*")
    )


def files_under(directory: Path) -> list[Path]:
    return sorted(path for path in directory.rglob("*") if path.is_file())
