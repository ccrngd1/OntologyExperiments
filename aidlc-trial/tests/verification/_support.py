"""Shared planted inputs for this unit's tests. Not collected.

Everything here exists so that a check can FAIL: planted `C11` records, planted
`C16` answers read through this unit's own protocols, stub gates, stub and counting
executors, the small-world builder, and planted `C6` records written with the real
U2 store under `tmp_path`.

Every identifier is plainly invented (`NFR12.1`). Nothing is ever written into
`meaninggate/`.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from meaninggate.foundations.output_vocabulary import CheckState
from meaninggate.foundations.run_record import (
    CommandName,
    HarnessKind,
    ModelErrorClass,
    OutcomeKind,
    RunCompletion,
    RunIteration,
    RunRecord,
    RunRecordStore,
)
from meaninggate.ontology.terms import OutcomeKind as GateOutcomeKind
from meaninggate.semantic_layer.result import MetricResultRecord
from meaninggate.semantic_layer.terms import (
    CompiledQueryIdentifier,
    LineageIdentifier,
    MetricName,
    MetricResultIdentifier,
    MetricVersion,
    ResultKind,
)
from meaninggate.verification.catalogue import (
    ALLOWED_STATES,
    FULL_RUN_ROWS,
    MODEL_FREE_ROWS,
    CheckIdentifier,
)
from meaninggate.verification.report import CheckResult

REPO_ROOT = Path(__file__).resolve().parents[2]
SMALL_WORLD_CLAIMS = 300
#: Seeds 3 and 7 each bind exactly one governed cohort and one governed policy.
#: Measured: seeds 42, 11 and 5 bind none (no single advanced-imaging policy).
GOVERNED_SEED = 7
OTHER_GOVERNED_SEED = 3
MODEL_IDENTIFIER = "anthropic.claude-test-model"
TEMPERATURE = "0.7"


# --- planted report rows --------------------------------------------------------------


def planted_row(
    identifier: CheckIdentifier, state: CheckState | None = None
) -> CheckResult:
    """A well-formed row in the first state its identifier allows (or `state`)."""
    allowed = ALLOWED_STATES[identifier]
    chosen = state if state is not None else _preferred_state(allowed)
    skipped = chosen is CheckState.SKIPPED
    return CheckResult(
        check_identifier=identifier,
        name=f"planted {identifier.value}",
        state=chosen,
        expected="" if skipped else "planted expectation",
        observed="" if skipped else "planted observation",
        details=("planted detail line",),
    )


def _preferred_state(allowed: frozenset[CheckState]) -> CheckState:
    for state in (CheckState.PASS, CheckState.REPORTED, CheckState.FAIL):
        if state in allowed:
            return state
    return CheckState.SKIPPED


def planted_rows(model_free: bool = False) -> tuple[CheckResult, ...]:
    return tuple(
        planted_row(identifier)
        for identifier in (MODEL_FREE_ROWS if model_free else FULL_RUN_ROWS)
    )


# --- planted C11 records --------------------------------------------------------------

SIX_DEFINITION_NAMES: tuple[str, ...] = (
    "naive_header_with_front_end_rejections",
    "header_grain_with_duplicates_and_reversals",
    "line_grain_with_patient_responsibility_duplicates_and_reversals",
    "line_grain_excluding_reversals_and_duplicates",
    "first_pass_line_denial_rate",
    "authorization_defect_slice",
)


def planted_ratio_record(
    name: str,
    numerator: int,
    denominator: int,
    *,
    version: str = "1.0",
    lineage: str | None = None,
) -> MetricResultRecord:
    return MetricResultRecord(
        metric_result_identifier=MetricResultIdentifier(f"planted-{name}"),
        metric_name=MetricName(name),
        metric_version=MetricVersion(version),
        graph_path_identifier=f"path:planted:{name}",
        policy_citation_identifier="citation:PLANTED0:1.0",
        lineage_identifier=LineageIdentifier(lineage or f"lin-planted-{name}"),
        compiled_query_identifier=CompiledQueryIdentifier(f"cq-planted-{name}"),
        shared_denominator_definitions=(),
        result_kind=ResultKind.RATIO,
        numerator=numerator,
        denominator=denominator,
        unrounded_value=None if denominator == 0 else numerator / denominator,
        undefined_reason="no eligible population" if denominator == 0 else None,
    )


def planted_money_record(amount: int | None) -> MetricResultRecord:
    return MetricResultRecord(
        metric_result_identifier=MetricResultIdentifier("planted-dollars"),
        metric_name=MetricName.DOLLARS_AT_RISK,
        metric_version=MetricVersion("1.0"),
        graph_path_identifier="path:planted:dollars_at_risk",
        policy_citation_identifier="citation:PLANTED0:1.0",
        lineage_identifier=LineageIdentifier("lin-planted-dollars_at_risk"),
        compiled_query_identifier=CompiledQueryIdentifier("cq-planted-dollars"),
        shared_denominator_definitions=(),
        result_kind=ResultKind.MONEY,
        amount_minor_units=amount,
        undefined_reason="no eligible population" if amount is None else None,
    )


def records_at_rates(
    rates_per_thousand: Sequence[int], denominator: int = 100_000
) -> tuple[MetricResultRecord, ...]:
    """Six ratio records whose rates are `rate / 10` percent, exactly."""
    return tuple(
        planted_ratio_record(name, rate * denominator // 1000, denominator)
        for name, rate in zip(SIX_DEFINITION_NAMES, rates_per_thousand, strict=True)
    )


# --- planted C16 answers --------------------------------------------------------------


@dataclass(frozen=True)
class PlantedClaim:
    reference_marker: str
    metric_version: str
    graph_path_identifier: str
    policy_citation_identifier: str
    lineage_identifier: str
    claim_text: str = "a planted claim"


@dataclass(frozen=True)
class PlantedAnswer:
    iteration_identifier: str
    claim_set: tuple[PlantedClaim, ...]
    reference_block_entries: tuple[str, ...]
    prose_rendering_digest: str
    answer_value: str = ""


def claim_from(
    marker: str, provenance: tuple[str, str, str, str], text: str = "a planted claim"
) -> PlantedClaim:
    version, path, citation, lineage = provenance
    return PlantedClaim(marker, version, path, citation, lineage, text)


def entry_for(claim: PlantedClaim) -> str:
    return (
        f"{claim.reference_marker} metric  version {claim.metric_version}\n"
        f"    graph   {claim.graph_path_identifier}\n"
        f"    policy  {claim.policy_citation_identifier}\n"
        f"    lineage {claim.lineage_identifier}"
    )


def answer_from(
    iteration: str,
    provenances: Iterable[tuple[str, str, str, str]],
    digest: str = "sha256:planted",
) -> PlantedAnswer:
    claims = tuple(
        claim_from(f"[{number}]", provenance)
        for number, provenance in enumerate(provenances, start=1)
    )
    return PlantedAnswer(
        iteration_identifier=iteration,
        claim_set=claims,
        reference_block_entries=tuple(entry_for(claim) for claim in claims),
        prose_rendering_digest=digest,
    )


# --- stub gates -----------------------------------------------------------------------


@dataclass(frozen=True)
class StubOutcome:
    outcome_kind: GateOutcomeKind
    violated_shape_names: tuple[str, ...] = ()
    error_cause: str = ""


@dataclass
class StubGate:
    """Returns a scripted outcome per world, keyed by the graph object's `id()`."""

    outcomes: dict[int, StubOutcome]
    calls: list[int] = field(default_factory=list)
    raises: BaseException | None = None

    def validate(self, instances: Any, outcome_identifier: str = "gate-001") -> Any:
        self.calls.append(id(instances))
        if self.raises is not None:
            raise self.raises
        return self.outcomes[id(instances)]


# --- planted C6 records, written with the real U2 store -------------------------------


def run_header(
    identifier: str,
    command: CommandName,
    expected_calls: int,
    *,
    seed: int = GOVERNED_SEED,
) -> RunRecord:
    return RunRecord(
        run_record_identifier=identifier,
        seed=seed,
        question_text="planted question",
        model_identifier=MODEL_IDENTIFIER,
        temperature=TEMPERATURE,
        command_name=command,
        expected_model_call_count=expected_calls,
        started_at="2026-09-28T00:00:00Z",
    )


def iteration(
    header: RunRecord,
    number: int,
    *,
    harness: HarnessKind = HarnessKind.UNGOVERNED,
    answer_value: str | None = "The first-pass denial rate is 28.7%.",
    outcome: OutcomeKind = OutcomeKind.ANSWERED,
    query: str | None = "SELECT 1",
    retries: int = 0,
    run_identifier: str | None = None,
) -> RunIteration:
    identifier = f"{header.run_record_identifier}:{harness.value}:{number:02d}"
    return RunIteration(
        iteration_identifier=identifier,
        run_record_identifier=run_identifier or header.run_record_identifier,
        harness_kind=harness,
        provider_request_identifier=f"provider-{identifier}",
        answer_value=None if outcome is OutcomeKind.ERROR else answer_value,
        outcome_kind=outcome,
        model_identifier=header.model_identifier,
        temperature=header.temperature,
        invocation_timestamp="2026-09-28T00:00:01Z",
        token_usage=10,
        retry_attempts=retries,
        error_class=ModelErrorClass.THROTTLED if outcome is OutcomeKind.ERROR else None,
        authored_query_text=None if outcome is OutcomeKind.ERROR else query,
    )


def write_record(
    path: Path,
    header: RunRecord,
    iterations: Iterable[RunIteration],
    *,
    complete: bool = True,
    declared_count: int | None = None,
) -> Path:
    store = RunRecordStore(path)
    store.open_run(header)
    written = 0
    for item in iterations:
        store.append_iteration(item, header)
        written += 1
    if complete:
        store.close_run(
            RunCompletion(
                header.run_record_identifier,
                "2026-09-28T01:00:00Z",
                written if declared_count is None else declared_count,
            )
        )
    return path


def full_run_iterations(
    header: RunRecord, ungoverned: int = 20, governed: int = 3
) -> list[RunIteration]:
    items = [iteration(header, n) for n in range(1, ungoverned + 1)]
    items += [
        iteration(header, n, harness=HarnessKind.GOVERNED, query=None)
        for n in range(1, governed + 1)
    ]
    return items


# --- the small governed world ------------------------------------------------------


@dataclass
class ClaimPathWorld:
    """Real U3, U4 and U5 components over one small world."""

    world: Any
    manifest: Any
    manifest_path: Path | None
    generation_request: Any
    connection: Any
    graph: Any
    handles: Any


def load_warehouse(world: Any) -> Any:
    """The small world's warehouse, in memory, through U3's own DDL and flattening."""
    import duckdb

    from meaninggate.synthetic_data import warehouse

    connection = duckdb.connect(":memory:")
    connection.execute(warehouse.ddl())
    rows = warehouse.flatten(world)
    placeholders = ", ".join("?" for _ in range(len(rows[0])))
    connection.executemany(
        f"INSERT INTO {warehouse.TABLE_NAME} VALUES ({placeholders})", rows
    )
    return connection


def build_claim_path_world(
    seed: int = GOVERNED_SEED,
    *,
    claim_count: int = SMALL_WORLD_CLAIMS,
    registry: Any = None,
    manifest_directory: Path | None = None,
) -> ClaimPathWorld:
    """Generate, load and materialise one small world, and bind its handles.

    The governed cohort and policy are bound from THIS world, through U6's term
    binding - the route U9 will use - so a different seed cannot pass through a
    shared constant (`BR2.6`).
    """
    from meaninggate.harnesses.governed_terms import (
        GovernedCohort,
        GovernedPolicyTopic,
        bind_governed_terms,
    )
    from meaninggate.ontology.materialise import materialise
    from meaninggate.ontology.traversal import SemanticGraphTraversal
    from meaninggate.semantic_layer.executor import MetricQueryExecutor
    from meaninggate.synthetic_data.generator import SyntheticWorldGenerator
    from meaninggate.synthetic_data.manifest import write
    from meaninggate.synthetic_data.records import GenerationRequest
    from meaninggate.verification.request import GovernedClaimPathHandles

    request = GenerationRequest(seed=seed, claim_count=claim_count)
    world, manifest = SyntheticWorldGenerator().generate(request)
    manifest_path = None
    if manifest_directory is not None:
        manifest_path = manifest_directory / "ground-truth-manifest.json"
        write(manifest, manifest_path)
    connection = load_warehouse(world)
    graph = materialise(world)
    bindings = bind_governed_terms(world)
    handles = GovernedClaimPathHandles(
        metric_executor=MetricQueryExecutor(
            warehouse=connection, graph=graph, registry=registry
        ),
        graph_traversal=SemanticGraphTraversal(graph),
        governed_cohort_identifier=bindings.cohort_identifier(
            GovernedCohort.ADVANCED_IMAGING_NOTIFICATION_COHORT
        ),
        governed_policy_identifier=bindings.policy_identifier(
            GovernedPolicyTopic.ADVANCED_IMAGING_PRIOR_NOTIFICATION
        ),
    )
    return ClaimPathWorld(
        world, manifest, manifest_path, request, connection, graph, handles
    )


class CountingExecutor:
    """Forwards to a REAL executor and counts calls per metric (`V40`)."""

    def __init__(self, executor: Any) -> None:
        self._executor = executor
        self.calls: dict[str, int] = {}

    def compute(self, metric: Any, version: Any, *, time_anchor: Any = None) -> Any:
        self.calls[metric.value] = self.calls.get(metric.value, 0) + 1
        return self._executor.compute(metric, version, time_anchor=time_anchor)


class DriftingExecutor:
    """Forwards to a real executor, but a later evaluation's dollars figure moves.

    Stands in for an engine whose unordered result rows come back in a different
    order on each call, so an aggregate taken over "the first row" differs.
    """

    def __init__(self, executor: Any) -> None:
        self._executor = executor
        self._dollars_calls = 0

    def compute(self, metric: Any, version: Any, *, time_anchor: Any = None) -> Any:
        from dataclasses import replace

        record = self._executor.compute(metric, version, time_anchor=time_anchor)
        if metric.value != "dollars_at_risk":
            return record
        self._dollars_calls += 1
        if self._dollars_calls == 1:
            return record
        return replace(record, amount_minor_units=record.amount_minor_units + 1)


@dataclass
class StubExecutor:
    """Returns planted records by metric name."""

    records: dict[str, MetricResultRecord]

    def compute(self, metric: Any, version: Any, *, time_anchor: Any = None) -> Any:
        return self.records[metric.value]


@dataclass
class StubTraversal:
    finding: Any
    citation: Any

    def conclude_from_absence(self, query: Any) -> Any:
        return self.finding

    def resolve_policy_citation(self, subject: Any) -> Any:
        return self.citation


# --- stub-driven verification requests ---------------------------------------------


def stub_gate_worlds() -> Any:
    from meaninggate.synthetic_data.records import ViolationShape
    from meaninggate.verification.gate_checks import GateFixtureWorlds

    return GateFixtureWorlds(
        clean=object(), single_shape=tuple((s, object()) for s in ViolationShape)
    )


def correct_stub_gate(worlds: Any, *, error_on_first: bool = False) -> StubGate:
    outcomes = {
        id(graph): StubOutcome(GateOutcomeKind.NON_CONFORMANT, (shape.value,))
        for shape, graph in worlds.single_shape
    }
    outcomes[id(worlds.clean)] = StubOutcome(GateOutcomeKind.CONFORMANT)
    if error_on_first:
        outcomes[id(worlds.single_shape[0][1])] = StubOutcome(
            GateOutcomeKind.VALIDATION_ERROR, error_cause="ParserError: planted"
        )
    return StubGate(outcomes)


def stub_claim_path_handles() -> Any:
    """Handles over planted records: fast, model-free, not the truth."""
    from meaninggate.ontology.terms import (
        CohortIdentifier,
        ExpectedRelation,
        PolicyIdentifier,
        SectionIdentifier,
    )
    from meaninggate.ontology.traversal import AbsenceFinding, PolicyCitation
    from meaninggate.verification.request import GovernedClaimPathHandles

    records = {
        name: planted_ratio_record(
            name, 56, 530, version="4.2" if name.startswith("first") else "1.0"
        )
        for name in SIX_DEFINITION_NAMES
    }
    records["dollars_at_risk"] = planted_money_record(2_494_377)
    finding = AbsenceFinding(
        absence_finding_identifier="absence:NC0002",
        expected_relation=ExpectedRelation.AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER,
        cohort_identifier=CohortIdentifier("NC0002"),
        conclusion="the prior-notification requirement was not met",
        accountable_party="HS0007",
        graph_path_identifier="path:absence:NC0002:HS0007",
    )
    citation = PolicyCitation(
        policy_citation_identifier="citation:UMP0002:1.0",
        medical_policy_document_identifier="MPD0002",
        section_identifier=SectionIdentifier("1.0"),
        utilization_management_policy_identifier=PolicyIdentifier("UMP0002"),
        quoted_span="a planted quoted span",
    )
    return GovernedClaimPathHandles(
        metric_executor=StubExecutor(records),
        graph_traversal=StubTraversal(finding, citation),
        governed_cohort_identifier=CohortIdentifier("NC0002"),
        governed_policy_identifier=PolicyIdentifier("UMP0002"),
    )


def small_manifest(directory: Path, seed: int = GOVERNED_SEED) -> tuple[Path, Any]:
    """A real small-world manifest written under `directory`, and its request."""
    from meaninggate.synthetic_data.generator import SyntheticWorldGenerator
    from meaninggate.synthetic_data.manifest import write
    from meaninggate.synthetic_data.records import GenerationRequest

    request = GenerationRequest(seed=seed, claim_count=SMALL_WORLD_CLAIMS)
    _, manifest = SyntheticWorldGenerator().generate(request)
    path = directory / "ground-truth-manifest.json"
    write(manifest, path)
    return path, request


def stub_full_run_request(
    tmp_path: Path, answers: Sequence[Any] = (), ungoverned_answer: str | None = None
) -> Any:
    from meaninggate.verification.request import VerificationRequest

    manifest_path, generation_request = small_manifest(tmp_path)
    header = run_header("run-full-1", CommandName.FULL_RUN, 23)
    items = full_run_iterations(header)
    if ungoverned_answer is not None:
        items[0] = iteration(header, 1, answer_value=ungoverned_answer)
    record = write_record(tmp_path / "run-record.jsonl", header, items)
    return VerificationRequest(
        command_name=CommandName.FULL_RUN,
        manifest_path=manifest_path,
        generation_request=generation_request,
        governed_claim_path=stub_claim_path_handles(),
        run_record_path=record,
        governed_answers=tuple(answers),
        gate_fixture_seed=GOVERNED_SEED,
        scoring_results_path=tmp_path / "refusal-evaluation-results.json",
        scoring_record_path=tmp_path / "refusal-evaluation-run-record.jsonl",
    )
