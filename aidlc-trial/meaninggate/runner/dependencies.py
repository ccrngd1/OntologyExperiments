"""`RunnerDependencies`: every seam a test replaces, with lazy defaults (`SD11`).

Each default imports its unit inside the call, never at import. That is what keeps
the model-free and six-rate commands from importing `harnesses.transport` or `boto3`
(`R65`), keeps the six-rate command away from the gate and the verifier, and keeps
importing the runner free of side effects (`BR2.13`).

The stream, the environment mapping, the clock and the working directory are seams
too, so a stubbed run reads nothing ambient and writes only under a test's own
directory.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, TextIO

from meaninggate.runner.clock import Clock, utc_now

if TYPE_CHECKING:  # pragma: no cover - typing only
    from meaninggate.foundations.model_client import (
        ModelClient,
        ModelInvocationConfiguration,
    )
    from meaninggate.harnesses.transport import CredentialSource


def _generate(request: Any) -> tuple[Any, Any]:
    from meaninggate.synthetic_data.generator import SyntheticWorldGenerator

    return SyntheticWorldGenerator().generate(request)


def _write_manifest(manifest: Any, path: Path) -> None:
    from meaninggate.synthetic_data.manifest import write

    write(manifest, path)


def _warehouse(path: Path) -> Any:
    from meaninggate.synthetic_data.warehouse import ClaimWarehouse

    return ClaimWarehouse(path)


def _materialise(world: Any) -> Any:
    from meaninggate.ontology.materialise import materialise

    return materialise(world)


def _gate() -> Any:
    from meaninggate.ontology.gate import SemanticValidationGate

    return SemanticValidationGate(report_progress=False)


def _bind_governed_terms(world: Any) -> Any:
    from meaninggate.harnesses.governed import bind_governed_terms

    return bind_governed_terms(world)


def _registry() -> Any:
    from meaninggate.semantic_layer.registry import MetricDefinitionRegistry

    return MetricDefinitionRegistry()


def _executor(connection: Any, graph: Any, registry: Any) -> Any:
    from meaninggate.semantic_layer.executor import MetricQueryExecutor

    return MetricQueryExecutor(
        warehouse=connection, graph=graph, registry=registry, report_progress=False
    )


def _traversal(graph: Any) -> Any:
    from meaninggate.ontology.traversal import SemanticGraphTraversal

    return SemanticGraphTraversal(graph)


def _governed_harness(**arguments: Any) -> Any:
    from meaninggate.harnesses.governed import GovernedToolHarness

    return GovernedToolHarness(**arguments)


def _ungoverned_harness(**arguments: Any) -> Any:
    from meaninggate.runner.harness_stages import ungoverned_harness

    return ungoverned_harness(**arguments)


def _verify_full_run(request: Any) -> Any:
    from meaninggate.verification.verifier import verify_full_run

    return verify_full_run(request, report_progress=False)


def _verify_model_free(request: Any) -> Any:
    from meaninggate.verification.verifier import verify_model_free

    return verify_model_free(request, report_progress=False)


def _score_evaluation_set(**arguments: Any) -> Any:
    from meaninggate.refusal_evaluation.scoring import score_evaluation_set

    return score_evaluation_set(**arguments)


def _credential_check(region: str) -> CredentialSource:
    from meaninggate.harnesses.transport import resolve_credential_source

    return resolve_credential_source(region)


def _model_client(configuration: ModelInvocationConfiguration) -> ModelClient:
    from meaninggate.harnesses.transport import build_model_client

    return build_model_client(configuration)


def _read_spread(records: Any) -> Any:
    from meaninggate.verification.reference_shape import read_spread

    return read_spread(records)


def _read_evaluation_results(path: Path) -> Any:
    from meaninggate.verification.evaluation_results import read_evaluation_results

    return read_evaluation_results(path)


@dataclass(frozen=True, slots=True)
class RunnerDependencies:
    """The seams. Each default is one lazily imported call into its owner."""

    generate: Callable[[Any], tuple[Any, Any]] = _generate
    write_manifest: Callable[[Any, Path], None] = _write_manifest
    warehouse: Callable[[Path], Any] = _warehouse
    materialise: Callable[[Any], Any] = _materialise
    gate: Callable[[], Any] = _gate
    bind_governed_terms: Callable[[Any], Any] = _bind_governed_terms
    registry: Callable[[], Any] = _registry
    executor: Callable[[Any, Any, Any], Any] = _executor
    traversal: Callable[[Any], Any] = _traversal
    governed_harness: Callable[..., Any] = _governed_harness
    ungoverned_harness: Callable[..., Any] = _ungoverned_harness
    verify_full_run: Callable[[Any], Any] = _verify_full_run
    verify_model_free: Callable[[Any], Any] = _verify_model_free
    score_evaluation_set: Callable[..., Any] = _score_evaluation_set
    credential_check: Callable[[str], Any] = _credential_check
    model_client: Callable[[Any], Any] = _model_client
    read_spread: Callable[[Any], Any] = _read_spread
    read_evaluation_results: Callable[[Path], Any] = _read_evaluation_results
    clock: Clock = utc_now
    environment: Mapping[str, str] | None = None
    stream: TextIO | None = None
    working_directory: Path | None = None

    def resolved_environment(self) -> Mapping[str, str]:
        return os.environ if self.environment is None else self.environment

    def resolved_stream(self) -> TextIO:
        return sys.stdout if self.stream is None else self.stream

    def resolved_directory(self) -> Path:
        return Path.cwd() if self.working_directory is None else self.working_directory


def default_dependencies() -> RunnerDependencies:
    return RunnerDependencies()
