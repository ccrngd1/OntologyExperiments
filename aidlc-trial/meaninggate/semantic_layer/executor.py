"""Executes a compiled query and assembles the result record (`D1`, `BR3.1`-`BR3.9`).

THE ONLY MODULE IN THIS UNIT THAT HOLDS A DATABASE DRIVER, and it constructs no query
text - so it cannot alter what it runs, just as the compiler cannot execute what it
builds. Checks 59 and 61 are two separate scans over two separate allowlists, and that
split is what makes both halves checkable.

THE DIVISION HAPPENS HERE, IN PYTHON, NEVER IN THE QUERY (`BR3.2`). Measured on this
engine: division by zero does not raise - it returns infinity, and zero over zero
returns not-a-number. A rate computed in SQL over an empty population therefore yields a
value that formats as text and survives arithmetic. Keeping the division outside is what
lets the record carry an explicit undefined instead of a number.

AN ENGINE FAILURE IS NEVER AN UNDEFINED RESULT (`BR3.8`). An undefined result means the
question was asked correctly and the population was empty - an honest answer. A failure
means the question could not be asked. Collapsing them would let a broken warehouse look
like an empty one, which is the single case the undefined is reserved for.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from meaninggate.semantic_layer import value_sets
from meaninggate.semantic_layer.compiler import (
    CompiledMetricQuery,
    MetricQueryCompiler,
    StatementShape,
    TypedMetricRequest,
)
from meaninggate.semantic_layer.definitions import MetricDefinition
from meaninggate.semantic_layer.registry import MetricDefinitionRegistry
from meaninggate.semantic_layer.result import MetricResultRecord
from meaninggate.semantic_layer.terms import (
    MetricName,
    MetricResultIdentifier,
    MetricVersion,
    PopulationSource,
    ResultKind,
    TimeAnchor,
)

if TYPE_CHECKING:  # pragma: no cover - type-only, never executed
    from rdflib import Graph

#: The widest a progress line may be, and it is plain ASCII (`NFR15.3`). Bounded HERE
#: rather than delegated to the renderer, so the wrap-or-truncate decision is not left
#: unspecified in both units.
PROGRESS_WIDTH = 80

EMPTY_POPULATION = "the eligible population is empty"


class ExecutionError(Exception):
    """A query that could not be run, or a graph that could not answer.

    Distinct from an undefined result by TYPE, so a caller cannot mistake one for the
    other.
    """


@dataclass(frozen=True, slots=True)
class Provenance:
    """The two provenance parts this unit resolves through the ontology unit's "
    "traversal."""

    graph_path_identifier: str
    policy_citation_identifier: str


class MetricQueryExecutor:
    """Runs compiled queries and assembles records. Constructs no query text."""

    def __init__(
        self,
        *,
        warehouse: Any,
        graph: Graph | None = None,
        registry: MetricDefinitionRegistry | None = None,
        compiler: MetricQueryCompiler | None = None,
        report_progress: bool = False,
    ) -> None:
        """`graph` is accepted PRE-MATERIALISED rather than built here.

        Measured: materialising at the production world costs 2.44 s while loading the
        warehouse costs 79.02 s - the reverse of what this unit's design first assumed.
        So this is not a performance decision; it keeps the dependency explicit and lets
        one graph serve many metric calls.
        """
        self._warehouse = warehouse
        self._graph = graph
        self._registry = registry or MetricDefinitionRegistry()
        self._compiler = compiler or MetricQueryCompiler()
        self._report_progress = report_progress

    # --- progress -----------------------------------------------------------

    def _progress(self, message: str) -> None:
        """Stage-boundary progress, off by default (`NFR15.1`-`NFR15.3`, `D8`).

        Off by default because a reporter that prints unconditionally makes every other
        test noisy and pollutes the runner's own output. Routed through `foundations`'
        renderer, imported lazily so this unit's import closure stays narrow.
        """
        if not self._report_progress:
            return
        line = f"[metric] {message}"[:PROGRESS_WIDTH]
        try:
            from meaninggate.foundations.output_vocabulary import assert_ascii

            print(assert_ascii(line), flush=True)
        except ImportError:  # pragma: no cover - the renderer is present in this repo
            pass

    # --- execution ----------------------------------------------------------

    def compute(
        self,
        metric: MetricName,
        version: MetricVersion,
        *,
        time_anchor: TimeAnchor | None = None,
    ) -> MetricResultRecord:
        """Resolve, compile, execute, divide, and assemble. The governed path's one "
        "operation."""
        definition = self._registry.resolve(metric, version)
        request = TypedMetricRequest(
            metric=metric,
            version=version,
            time_anchor=time_anchor or definition.time_anchor,
        )
        self._progress(f"compiling {metric.value}")
        compiled = self._compiler.compile(request, definition)

        self._progress(f"executing {metric.value}")
        counts = self._execute(compiled)

        provenance = self._resolve_provenance(compiled, definition)
        return self._assemble(compiled, counts, provenance, definition)

    def _execute(self, compiled: CompiledMetricQuery) -> tuple[int, int]:
        """Run the statements and return two integers. NEVER divides."""
        try:
            if compiled.statement_shape is StatementShape.TWO_STATEMENTS_ONE_COLUMN:
                if self._graph is None:
                    raise ExecutionError(
                        f"{compiled.metric.value} has population source "
                        f"{PopulationSource.SEMANTIC_GRAPH.value} but no graph was "
                        f"supplied; "
                        "the executor accepts a pre-materialised graph and will not "
                        "build one"
                    )
                numerator_query, denominator_query = compiled.statements
                numerator = self._one_count(numerator_query)
                denominator = self._one_count(denominator_query)
                return numerator, denominator

            row = self._warehouse.execute(
                compiled.statements[0], list(compiled.parameter_sequence)
            ).fetchone()
            if row is None or len(row) < 2:
                raise ExecutionError(
                    f"{compiled.metric.value}: the engine returned {row!r}, not a "
                    f"numerator "
                    "and a denominator"
                )
            return int(row[0]), int(row[1])
        except ExecutionError:
            raise
        except Exception as error:
            # Surfaced with its cause and the metric named, NEVER converted into an
            # empty
            # population (`BR3.8`). An engine failure rendered as undefined would be
            # indistinguishable from the one honest case the undefined is reserved for.
            raise ExecutionError(
                f"{compiled.metric.value}: query execution failed against "
                f"{compiled.population_source.value}: {type(error).__name__}: {error}"
            ) from error

    def _one_count(self, query: str) -> int:
        assert self._graph is not None
        # Extract the binding by NAME via getattr rather than by subscript. rdflib types
        # a ResultRow as a tuple union, so mypy rejects a string subscript even though
        # it works at run time - and a positional read would break silently if the query
        # ever selected a second variable. The `ontology` unit hit the same edge and
        # resolved it the same way.
        for row in self._graph.query(query):
            total = getattr(row, "total", None)
            if total is None:
                raise ExecutionError(
                    f"graph query returned a row with no ?total binding: {query[:80]}"
                )
            return int(total)
        raise ExecutionError(f"graph query returned no row: {query[:80]}")

    def _resolve_provenance(
        self, compiled: CompiledMetricQuery, definition: MetricDefinition
    ) -> Provenance:
        """The two parts the ontology unit owns (`VC-6` parts 2 and 3, `BR3.5`).

        DRIVEN BY DEFINITION DATA, not guessed. The definition declares which reason
        code's governing policy it cites; this method finds a line carrying that code
        and resolves the path and the citation through the ontology unit's traversal. An
        earlier draft picked an arbitrary claim line and failed on the first end-to-end
        run, because an arbitrary line reaches no policy - the traversal only crosses
        from a line to a policy through a governed reason code.

        Resolved through that unit's traversal rather than re-implemented here: a second
        graph-walking path would make the four-part provenance two different things.
        """
        if self._graph is None:
            raise ExecutionError(
                f"{compiled.metric.value}: no graph supplied, so the graph path and "
                f"policy "
                "citation cannot be resolved. Every record carries all four provenance "
                "parts "
                "(VC-6); a placeholder would make the record uncitable while looking "
                "complete."
            )
        if definition.policy_reason_code_value_set is None:
            raise ExecutionError(
                f"{compiled.metric.value}: the definition declares no policy reason "
                f"code, so "
                "its citation has no route. Provenance is definition data (NFR4.1)."
            )

        from rdflib import RDF

        from meaninggate.ontology import model
        from meaninggate.ontology.terms import NodeIri, PolicyIdentifier, TraversalName
        from meaninggate.ontology.traversal import (
            PolicySubject,
            SemanticGraphTraversal,
            TraversalError,
            TraversalQuery,
        )

        value_set = value_sets.resolve(definition.policy_reason_code_value_set)
        codes = frozenset(value_set.member_codes)

        start_iri: str | None = None
        for line in self._graph.subjects(RDF.type, model.CLAIM_LINE_CLASS):
            for code in self._graph.objects(line, model.ADJUSTMENT_REASON_CODE):
                if str(code) in codes:
                    start_iri = str(line)
                    break
            if start_iri is not None:
                break

        if start_iri is None:
            raise ExecutionError(
                f"{compiled.metric.value}: the graph holds no claim line carrying a "
                f"reason "
                f"code from {value_set.value_set_name!r}, so the declared citation "
                f"route does "
                "not exist in this world. Refused rather than substituting a "
                "placeholder."
            )

        traversal = SemanticGraphTraversal(self._graph)
        try:
            path = traversal.resolve_path(
                TraversalQuery(TraversalName.LINE_TO_POLICY, NodeIri(start_iri))
            )
            policy_identifier = PolicyIdentifier(path.end_node_iri.rsplit("/", 1)[-1])
            citation = traversal.resolve_policy_citation(
                PolicySubject(policy_identifier, None)
            )
        except TraversalError as error:
            # Named type, never a broad handler. A traversal that cannot reach a policy
            # is a real failure, and reporting it as a missing field would make an
            # uncitable record look complete.
            raise ExecutionError(
                f"{compiled.metric.value}: provenance could not be resolved through "
                f"the "
                f"semantic graph: {error}"
            ) from error

        return Provenance(
            graph_path_identifier=path.graph_path_identifier,
            policy_citation_identifier=citation.policy_citation_identifier,
        )

    def _assemble(
        self,
        compiled: CompiledMetricQuery,
        counts: tuple[int, int],
        provenance: Provenance,
        definition: MetricDefinition,
    ) -> MetricResultRecord:
        numerator, denominator = counts
        material = f"{compiled.compiled_query_identifier}|{numerator}|{denominator}"
        digest = hashlib.blake2b(material.encode("ascii"), digest_size=8).hexdigest()
        result_identifier = MetricResultIdentifier(f"mr-{digest}")

        # Fields passed EXPLICITLY rather than unpacked from a dict. A `**common` dict
        # makes every field `object` to the type checker, so the record's own
        # annotations stop being enforced at the one place they matter most - the site
        # that builds it.
        if compiled.result_kind is ResultKind.MONEY:
            self._progress(f"{compiled.metric.value}: money result")
            return MetricResultRecord(
                metric_result_identifier=result_identifier,
                metric_name=compiled.metric,
                metric_version=definition.version,
                graph_path_identifier=provenance.graph_path_identifier,
                policy_citation_identifier=provenance.policy_citation_identifier,
                lineage_identifier=compiled.lineage_identifier,
                compiled_query_identifier=compiled.compiled_query_identifier,
                shared_denominator_definitions=compiled.shared_denominator_with,
                result_kind=ResultKind.MONEY,
                amount_minor_units=numerator if denominator > 0 else None,
                undefined_reason=None if denominator > 0 else EMPTY_POPULATION,
            )

        # THE DIVISION, in Python. Not in the query: the engine returns infinity for n/0
        # and not-a-number for 0/0 rather than raising - values that format as text and
        # survive arithmetic.
        if denominator == 0:
            self._progress(f"{compiled.metric.value}: undefined, empty population")
            return MetricResultRecord(
                metric_result_identifier=result_identifier,
                metric_name=compiled.metric,
                metric_version=definition.version,
                graph_path_identifier=provenance.graph_path_identifier,
                policy_citation_identifier=provenance.policy_citation_identifier,
                lineage_identifier=compiled.lineage_identifier,
                compiled_query_identifier=compiled.compiled_query_identifier,
                shared_denominator_definitions=compiled.shared_denominator_with,
                result_kind=ResultKind.RATIO,
                numerator=numerator,
                denominator=denominator,
                unrounded_value=None,
                undefined_reason=EMPTY_POPULATION,
            )

        self._progress(f"{compiled.metric.value}: {numerator}/{denominator}")
        return MetricResultRecord(
            metric_result_identifier=result_identifier,
            metric_name=compiled.metric,
            metric_version=definition.version,
            graph_path_identifier=provenance.graph_path_identifier,
            policy_citation_identifier=provenance.policy_citation_identifier,
            lineage_identifier=compiled.lineage_identifier,
            compiled_query_identifier=compiled.compiled_query_identifier,
            shared_denominator_definitions=compiled.shared_denominator_with,
            result_kind=ResultKind.RATIO,
            numerator=numerator,
            denominator=denominator,
            # UNROUNDED. Rounding happens at presentation only; the exact diff compares
            # this value with no tolerance, so rounding early leaves nothing to diff
            # (`BR3.6`).
            unrounded_value=numerator / denominator,
        )
