"""The semantic validation gate: three outcomes, three named exceptions, one `try`.

THIS MODULE'S JOB IS TO BE A GATE THAT CANNOT PASS WHILE BEING BROKEN. Every structural
choice below removes a way it could look green while detecting nothing, and each was
established by execution rather than reasoning:

  - The shapes are a DATA FILE with named node-level shapes, so a violation can be
    NAMED. With the ordinary `sh:property` idiom `pyshacl` reports `sh:sourceShape` as a
    blank node, which is not a name, and `C10`'s `violated_shape_names` becomes
    unsatisfiable.
  - Three outcomes with a DISCRIMINATOR, so `U8` can tell a real violation from a gate
    that could not run without importing three types or using `isinstance`.
  - THREE named exception types from three libraries, never a broad `except`. The
    two-type version was tested and found incomplete.
  - A load-time PRE-PARSE of every `sh:select` body, so an invalid SPARQL body names the
    offending shape instead of surfacing somewhere inside validation.

NEVER WRAP THE VALIDATION INVOCATION IN A BARE OR BROAD `except`. A gate that "fails"
because its shapes file would not parse satisfies `VC-4`'s letter while proving nothing.
There is exactly one `try` on the VALIDATION PATH — the one wrapping `pyshacl.validate`
— and it names its types. This module has three `try` blocks in total: that one, the
load-time SELECT pre-parse (`ParseException`), and the progress renderer's optional
import (`ImportError`). None has a bare or broad handler, and an AST scan asserts that
over the whole module, because a rule this easy to violate by accident needs a
mechanical guard rather than a comment.

WHAT PROPAGATES, AND WHY THAT IS CORRECT. A fourth failure mode exists: an `sh:select`
body whose SPARQL is syntactically valid but uses an undeclared namespace prefix
raises a BARE `Exception`. It cannot be named without the broad `except` `BR2.3`
forbids, so propagation there is FORCED by the library rather than chosen. Returning a
`ValidationError` for an unrecognised fault would claim the gate understood something it
did not.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from importlib.resources import files

import pyshacl
from pyparsing.exceptions import ParseException
from pyshacl.errors import ConstraintLoadError
from rdflib import RDF, SH, Graph, URIRef
from rdflib.plugins.parsers.notation3 import BadSyntax
from rdflib.plugins.sparql import prepareQuery

from meaninggate.ontology.terms import OutcomeKind

SHAPES_RESOURCE = "shapes.ttl"

# The exception types the gate maps to a ValidationError, with the library each comes
# from. All three are DIRECT pins in requirements.txt - rdflib 7.6.0, pyshacl 0.40.1,
# pyparsing 3.3.3 - so naming them is not reaching into an unpinned transitive
# dependency. The tuple IS the contract: it grows when a new mode is MEASURED, never by
# widening to `except Exception`.
SHAPES_FAILURE_TYPES: tuple[type[BaseException], ...] = (
    BadSyntax,  # rdflib: the Turtle will not parse
    ConstraintLoadError,  # pyshacl: parses, but is not valid SHACL
    ParseException,  # pyparsing: an sh:select body is not valid SPARQL
)


@dataclass(frozen=True, slots=True)
class Conformant:
    """The data satisfies every shape."""

    validation_outcome_identifier: str
    outcome_kind: OutcomeKind = OutcomeKind.CONFORMANT
    exit_status: int = 0


@dataclass(frozen=True, slots=True)
class NonConformant:
    """The DESIGNED failure `VC-4` tests for.

    `violated_shape_names` is why every shape must be a named node shape: these are the
    IRI local names `pyshacl` reported, and a blank node could not populate them.
    """

    validation_outcome_identifier: str
    violated_shape_names: tuple[str, ...]
    violation_count: int
    focus_nodes: tuple[str, ...] = field(default=())
    outcome_kind: OutcomeKind = OutcomeKind.NON_CONFORMANT
    exit_status: int = 1


@dataclass(frozen=True, slots=True)
class ValidationError:
    """The gate itself could not run. NEVER reported as a caught semantic violation."""

    validation_outcome_identifier: str
    error_cause: str
    outcome_kind: OutcomeKind = OutcomeKind.VALIDATION_ERROR
    exit_status: int = 1


GateOutcome = Conformant | NonConformant | ValidationError


def load_shapes_text() -> str:
    """Read the packaged shapes file.

    `importlib.resources` rather than a filesystem path, verified to work from an
    arbitrary working directory — which is what `LC-2`'s clean-clone run needs. A
    path relative to `__file__` would work too; this also works if the package is ever
    zipped.
    """
    return files(__package__).joinpath(SHAPES_RESOURCE).read_text(encoding="utf-8")


def _preparse_select_bodies(shapes: Graph) -> None:
    """Validate every `sh:select` body before `pyshacl` ever runs one.

    THIS IS WHAT MAKES AN INVALID SPARQL BODY ATTRIBUTABLE. Without it the failure
    surfaces from somewhere inside validation with no indication of which shape is
    broken; with it, the shape's own IRI is in the message.

    Raises `ParseException` — deliberately the same type `pyshacl` would eventually
    raise, so the caller's single handler covers both routes.
    """
    for shape, _, constraint in shapes.triples((None, SH.sparql, None)):
        for _, _, select in shapes.triples((constraint, SH.select, None)):
            try:
                prepareQuery(str(select))
            except ParseException as error:
                shape_name = str(shape).rsplit("#", 1)[-1]
                raise ParseException(
                    f"shape {shape_name!r} has an sh:select body that is not valid "
                    f"SPARQL: {error}"
                ) from error


class SemanticValidationGate:
    """Validates an instance graph against the packaged shapes.

    STANDALONE (`BR2.8`): reaches the formal model and `synthetic-data`'s records, and
    nothing from the traversal, the semantic layer or either harness. That is what lets
    `VC-4` be proved before any governed-answer machinery exists, and an import-graph
    walk asserts it.
    """

    def __init__(
        self, shapes_text: str | None = None, *, report_progress: bool = False
    ) -> None:
        self._shapes_text = shapes_text
        self._report_progress = report_progress

    def _progress(self, message: str) -> None:
        """Stage-boundary progress (`D7`, `NFR15.1`).

        Measured: the four-shape gate costs 8.83 s at 1,200 claims and roughly 148 s at
        the default 20,000-claim world. A silent multi-minute pass reads as a hang,
        which is a credibility problem for a demo whose whole claim is rigour.

        Routed through `foundations`' renderer, imported lazily so the gate's import
        closure stays narrow and so an unavailable renderer degrades to silence rather
        than to a crash.
        """
        if not self._report_progress:
            return
        try:
            from meaninggate.foundations.output_vocabulary import assert_ascii

            print(assert_ascii(f"[gate] {message}"), flush=True)
        except ImportError:  # pragma: no cover - the renderer is present in this repo
            pass

    def validate(
        self, instances: Graph, outcome_identifier: str = "gate-001"
    ) -> GateOutcome:
        """Run the gate. Returns exactly one of three outcomes.

        The single `try` on the validation path. It names three types; anything else
        propagates.
        """
        self._progress("loading shapes")
        try:
            shapes_text = self._shapes_text
            if shapes_text is None:
                shapes_text = load_shapes_text()
            shapes = Graph().parse(data=shapes_text, format="turtle")
            _preparse_select_bodies(shapes)
            self._progress("validating")
            conforms, results_graph, _ = pyshacl.validate(
                instances, shacl_graph=shapes, inference="none"
            )
        except SHAPES_FAILURE_TYPES as error:
            self._progress("validation error")
            return ValidationError(
                validation_outcome_identifier=outcome_identifier,
                error_cause=f"{type(error).__name__}: {error}",
            )

        if conforms:
            self._progress("conformant")
            return Conformant(validation_outcome_identifier=outcome_identifier)

        names: list[str] = []
        focus: list[str] = []
        count = 0
        for result in results_graph.subjects(RDF.type, SH.ValidationResult):
            count += 1
            for source in results_graph.objects(result, SH.sourceShape):
                if isinstance(source, URIRef):
                    names.append(str(source).rsplit("#", 1)[-1])
                else:
                    # A blank sourceShape means a shape was authored with a top-level
                    # sh:property despite NFR16.1. Surfacing it as a sentinel rather
                    # than dropping it keeps the gate honest about what it cannot name.
                    names.append("<unnameable-blank-node-shape>")
            for node in results_graph.objects(result, SH.focusNode):
                focus.append(str(node).rsplit("/", 1)[-1])

        self._progress(f"non-conformant: {count} violation(s)")
        return NonConformant(
            validation_outcome_identifier=outcome_identifier,
            violated_shape_names=tuple(sorted(set(names))),
            violation_count=count,
            focus_nodes=tuple(sorted(set(focus))),
        )
