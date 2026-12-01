"""Serves definitions by name AND version; refuses at LOAD TIME (`BR1.6`, `D4`).

THIS MODULE CONSTRUCTS NO QUERY TEXT (`BR1.8`). It has the highest change rate in the
package, because definitions are edited while the demonstration is tuned, and query
construction inside a frequently edited module is where an interpolation eventually
appears. Check 57 asserts the transitive import closure rooted here reaches neither the
compiler nor the predicate emitter.

THE REFUSALS ARE THE POINT. Two of them fire at construction rather than at query time,
because a definition set that violates an invariant should fail while someone is looking
at it:

  * More than one definition declaring the semantic graph. Nobody required this; it
  exists so
    a later mistake fails loudly rather than quietly putting a second query language on
    the
    governed path (`D4`).
  * A definition whose grain and exclusions disagree - a header-grain definition
  excluding on a
    line-grain column would silently change the aggregation's meaning rather than the
    population.
"""

from __future__ import annotations

from dataclasses import dataclass

from meaninggate.semantic_layer import definitions as definition_module
from meaninggate.semantic_layer import value_sets
from meaninggate.semantic_layer.definitions import MetricDefinition
from meaninggate.semantic_layer.terms import (
    Grain,
    MetricName,
    MetricVersion,
    PopulationSource,
    ResultKind,
    TimeAnchor,
    WarehouseColumn,
)

#: Columns whose stored value is a CLAIM-level fact even though the table is line grain.
#: An exclusion over one of these in a line-grain definition would filter on the claim's
#: property while appearing to filter on the line's.
_HEADER_GRAIN_COLUMNS: frozenset[WarehouseColumn] = frozenset(
    {
        WarehouseColumn.CLAIM_IDENTIFIER,
        WarehouseColumn.CLAIM_STATUS_CODE,
        WarehouseColumn.HEADER_DENIAL_FLAG,
        WarehouseColumn.RECEIVED_DATE,
    }
)


class RegistryError(Exception):
    """Base for every fatal registry condition. Never caught broadly."""


class DefinitionNotFound(RegistryError):
    """The requested (name, version) pair is not held.

    Serving a neighbouring version would make `metric_version` on the result record a
    lie, and that field is one of the four provenance parts.
    """


class DefinitionSetInvalid(RegistryError):
    """The definition set violates an invariant, detected at construction."""


@dataclass(frozen=True, slots=True)
class MetricDescriptor:
    """What the governed model is told a metric IS (`C12`, `BR4.3`, `AC7.1.1`).

    All seven descriptive fields plus the return kind. `confusable_neighbours` is the
    field that lets the model choose between two defensible definitions on stated
    grounds, which is the whole point of a semantic layer - without it this is a query
    builder.

    Derived from the same definition data the compiler uses, so there is no second
    human-written description that could drift from what the query actually does.
    """

    metric: MetricName
    version: MetricVersion
    grain: Grain
    numerator_description: str
    exclusions: tuple[str, ...]
    time_anchor: TimeAnchor
    owner: str
    confusable_neighbours: tuple[MetricName, ...]
    returns: ResultKind


class MetricDefinitionRegistry:
    """Holds the definitions and serves them. Constructs no query text."""

    def __init__(self, definitions: tuple[MetricDefinition, ...] | None = None) -> None:
        chosen = (
            definition_module.ALL_DEFINITIONS if definitions is None else definitions
        )
        self._validate(chosen)
        self._by_key: dict[tuple[MetricName, MetricVersion], MetricDefinition] = {
            (definition.metric, definition.version): definition for definition in chosen
        }
        self._definitions = chosen

    @staticmethod
    def _validate(definitions: tuple[MetricDefinition, ...]) -> None:
        if not definitions:
            raise DefinitionSetInvalid("the definition set is empty")

        keys = [(d.metric, d.version) for d in definitions]
        if len(set(keys)) != len(keys):
            raise DefinitionSetInvalid(f"duplicate (metric, version) pair in {keys}")

        graph_sourced = [
            d.metric.value
            for d in definitions
            if d.population_source is PopulationSource.SEMANTIC_GRAPH
        ]
        if len(graph_sourced) > 1:
            raise DefinitionSetInvalid(
                f"{len(graph_sourced)} definitions declare the semantic graph as their "
                f"population source: {graph_sourced}. Exactly one may (D4). A second "
                f"one "
                "means either the warehouse contract changed or a mistake was made, "
                "and "
                "both deserve a failure rather than a silent accommodation."
            )

        for definition in definitions:
            for predicate in definition.exclusions + definition.numerator_any_of:
                if (
                    definition.grain is Grain.SERVICE_LINE
                    and predicate.column in _HEADER_GRAIN_COLUMNS
                    and predicate.column is not WarehouseColumn.HEADER_DENIAL_FLAG
                ):
                    raise DefinitionSetInvalid(
                        f"{definition.metric.value} is line grain but references "
                        f"{predicate.column.value}, which stores a CLAIM-level fact. "
                        "Testing it at line grain filters on the claim's property "
                        "while "
                        "appearing to filter on the line's - measured as definition "
                        "3's "
                        "numerator inflating from 191 to 403."
                    )
                if predicate.value_set_name is not None:
                    value_sets.resolve(predicate.value_set_name)

            for neighbour in definition.confusable_neighbours:
                if neighbour not in {d.metric for d in definitions}:
                    raise DefinitionSetInvalid(
                        f"{definition.metric.value} names confusable neighbour "
                        f"{neighbour.value}, which the set does not hold"
                    )

            for partner in definition.shared_denominator_with:
                other = next((d for d in definitions if d.metric is partner), None)
                if other is None:
                    raise DefinitionSetInvalid(
                        f"{definition.metric.value} shares a denominator with "
                        f"{partner.value}, which the set does not hold"
                    )
                if definition.metric not in other.shared_denominator_with:
                    raise DefinitionSetInvalid(
                        f"{definition.metric.value} names {partner.value} as sharing "
                        f"its "
                        "denominator but the reverse is not declared; the sharing is "
                        "recorded on BOTH definitions (BR1.4) so a reader never has to "
                        "reconstruct it from the order of the code"
                    )

    def resolve(self, metric: MetricName, version: MetricVersion) -> MetricDefinition:
        """Resolve by name AND version, naming both in the refusal (`BR1.6`)."""
        try:
            return self._by_key[(metric, version)]
        except KeyError as error:
            held = sorted(v for (m, v) in self._by_key if m is metric)
            raise DefinitionNotFound(
                f"no definition for metric {metric.value!r} at version {version!r}; "
                f"versions held for that metric: {held or 'none'}"
            ) from error

    def describe(self, definition: MetricDefinition) -> MetricDescriptor:
        """Project a definition to what the governed model is told (`BR4.3`)."""
        return MetricDescriptor(
            metric=definition.metric,
            version=definition.version,
            grain=definition.grain,
            numerator_description=definition.numerator_description,
            exclusions=definition.exclusion_descriptions,
            time_anchor=definition.time_anchor,
            owner=definition.owner,
            confusable_neighbours=definition.confusable_neighbours,
            returns=definition.result_kind,
        )

    def list_descriptors(self) -> tuple[MetricDescriptor, ...]:
        return tuple(self.describe(d) for d in self._definitions)

    @property
    def definitions(self) -> tuple[MetricDefinition, ...]:
        return self._definitions

    def metric_names(self) -> frozenset[str]:
        """The metric name VALUES this registry holds, for the cross-unit set check."""
        return frozenset(d.metric.value for d in self._definitions)
