"""The semantic layer: metric definitions as data, compiled deterministically.

A LAZY PUBLIC SURFACE (PEP 562). Importing this package loads NO submodule. The
`ontology` unit found that an eager surface defeats its own import-boundary checks:
importing any submodule executes the package's `__init__` first, so eager re-exports put
every module into `sys.modules` the instant anything imported one. Check 57 asserts the
registry's closure reaches no query construction, and that assertion is only meaningful
if the surface stays lazy.

`__all__` IS A LITERAL rather than `sorted(_EXPORTS)`. A computed form cannot be
resolved statically, so the linter reports every `TYPE_CHECKING` import as unused. The
cost of the literal is that it can drift from `_EXPORTS`, so a drift guard asserts it
does not.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

_EXPORTS: dict[str, str] = {
    # terms
    "MetricName": "terms",
    "MetricVersion": "terms",
    "ResultKind": "terms",
    "Grain": "terms",
    "PopulationSource": "terms",
    "TimeAnchor": "terms",
    "CodeSystem": "terms",
    "WarehouseColumn": "terms",
    "Comparison": "terms",
    "DENIAL_RATE_METRICS": "terms",
    "GOVERNED_METRIC": "terms",
    "GOVERNED_METRIC_VERSION": "terms",
    # value sets
    "NamedValueSet": "value_sets",
    "ALL_VALUE_SETS": "value_sets",
    # definitions
    "MetricDefinition": "definitions",
    "Predicate": "definitions",
    "ALL_DEFINITIONS": "definitions",
    # registry
    "MetricDefinitionRegistry": "registry",
    "MetricDescriptor": "registry",
    "DefinitionNotFound": "registry",
    "DefinitionSetInvalid": "registry",
    "RegistryError": "registry",
    # compiler
    "MetricQueryCompiler": "compiler",
    "TypedMetricRequest": "compiler",
    "CompiledMetricQuery": "compiler",
    "CompilerFaults": "compiler",
    "StatementShape": "compiler",
    "CompilationError": "compiler",
    # executor
    "MetricQueryExecutor": "executor",
    "ExecutionError": "executor",
    # result
    "MetricResultRecord": "result",
    "MalformedResult": "result",
}

__all__ = [
    "ALL_DEFINITIONS",
    "ALL_VALUE_SETS",
    "CodeSystem",
    "CompilationError",
    "CompiledMetricQuery",
    "CompilerFaults",
    "Comparison",
    "DENIAL_RATE_METRICS",
    "DefinitionNotFound",
    "DefinitionSetInvalid",
    "ExecutionError",
    "GOVERNED_METRIC",
    "GOVERNED_METRIC_VERSION",
    "Grain",
    "MalformedResult",
    "MetricDefinition",
    "MetricDefinitionRegistry",
    "MetricDescriptor",
    "MetricName",
    "MetricQueryCompiler",
    "MetricQueryExecutor",
    "MetricResultRecord",
    "MetricVersion",
    "NamedValueSet",
    "PopulationSource",
    "Predicate",
    "RegistryError",
    "ResultKind",
    "StatementShape",
    "TimeAnchor",
    "TypedMetricRequest",
    "WarehouseColumn",
]

if TYPE_CHECKING:  # pragma: no cover - type-only, never executed at runtime
    from meaninggate.semantic_layer.compiler import (
        CompilationError,
        CompiledMetricQuery,
        CompilerFaults,
        MetricQueryCompiler,
        StatementShape,
        TypedMetricRequest,
    )
    from meaninggate.semantic_layer.definitions import (
        ALL_DEFINITIONS,
        MetricDefinition,
        Predicate,
    )
    from meaninggate.semantic_layer.executor import ExecutionError, MetricQueryExecutor
    from meaninggate.semantic_layer.registry import (
        DefinitionNotFound,
        DefinitionSetInvalid,
        MetricDefinitionRegistry,
        MetricDescriptor,
        RegistryError,
    )
    from meaninggate.semantic_layer.result import MalformedResult, MetricResultRecord
    from meaninggate.semantic_layer.terms import (
        DENIAL_RATE_METRICS,
        GOVERNED_METRIC,
        GOVERNED_METRIC_VERSION,
        CodeSystem,
        Comparison,
        Grain,
        MetricName,
        MetricVersion,
        PopulationSource,
        ResultKind,
        TimeAnchor,
        WarehouseColumn,
    )
    from meaninggate.semantic_layer.value_sets import ALL_VALUE_SETS, NamedValueSet


def __getattr__(name: str) -> Any:
    """Resolve a public name by importing only the module that defines it."""
    module_name = _EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from importlib import import_module

    module = import_module(f"{__name__}.{module_name}")
    return getattr(module, name)


def __dir__() -> list[str]:
    return sorted(__all__)
