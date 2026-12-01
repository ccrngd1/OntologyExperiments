"""The metric result record (`C11`, `D5`, `BR3.3`-`BR3.6`).

A RECORD RATHER THAN A NUMBER, because a bare float cannot express an empty population
and a caller that cannot tell undefined from zero will publish a zero. That is precisely
the condition a governed denial-rate layer exists to surface, dressed up as a
publishable figure. The reference spike's `pct()` returns a well-formatted `0.0` on an
empty denominator; this unit does not inherit it.

TWO INVARIANTS THAT ARE ORTHOGONAL, and conflating them was a defect in an earlier
contract draft:

  * SELECTION - `result_kind` picks the quantity group; the other group's fields are all
  null. * UNDEFINEDNESS - the SELECTED group's value may still be null, with
  `undefined_reason` set.
    That is the explicit undefined, NOT malformedness. A dollars-at-risk metric over an
    empty population has a null amount and is honest; treating it as malformed would
    make the honest case indistinguishable from a bug.

`ResultKind` lives in `terms.py` as a PLAIN enumeration. `C11` declares
`@dataclass(frozen=True, slots=True)` on it, which parses and then raises
`AttributeError: 'dict' object has no attribute '_member_names'` at execution.
"""

from __future__ import annotations

from dataclasses import dataclass

from meaninggate.semantic_layer.terms import (
    CompiledQueryIdentifier,
    LineageIdentifier,
    MetricName,
    MetricResultIdentifier,
    MetricVersion,
    ResultKind,
)


class MalformedResult(Exception):
    """A record whose non-selected group has a value, or whose provenance is missing.

    Never raised for an empty population - that is the explicit undefined and a valid
    record.
    """


@dataclass(frozen=True, slots=True)
class MetricResultRecord:
    """What a governed caller gets instead of a number.

    All four provenance parts are required on EVERY record, including an undefined one:
    an undefined result is still a governed claim and still has to be citable (`VC-6`,
    `BR3.5`).
    """

    metric_result_identifier: MetricResultIdentifier
    metric_name: MetricName
    metric_version: MetricVersion  # VC-6 part 1
    graph_path_identifier: str  # VC-6 part 2
    policy_citation_identifier: str  # VC-6 part 3
    lineage_identifier: LineageIdentifier  # VC-6 part 4
    compiled_query_identifier: CompiledQueryIdentifier
    shared_denominator_definitions: tuple[MetricName, ...]

    result_kind: ResultKind

    # RATIO group - present iff result_kind is RATIO
    numerator: int | None = None
    denominator: int | None = None
    unrounded_value: float | None = None

    # MONEY group - present iff result_kind is MONEY
    amount_minor_units: int | None = None

    # Set whenever the SELECTED group's value is absent. Orthogonal to selection.
    undefined_reason: str | None = None

    def __post_init__(self) -> None:
        for field_name in (
            "metric_version",
            "graph_path_identifier",
            "policy_citation_identifier",
            "lineage_identifier",
            "compiled_query_identifier",
        ):
            if not str(getattr(self, field_name) or "").strip():
                raise MalformedResult(
                    f"{self.metric_name.value}: provenance field {field_name} is "
                    f"empty; all "
                    "four provenance parts are required on every record, including an "
                    "undefined one"
                )

        if self.result_kind is ResultKind.RATIO:
            if self.amount_minor_units is not None:
                raise MalformedResult(
                    f"{self.metric_name.value}: a ratio record carries a money amount; "
                    f"the "
                    "non-selected group's fields are always null"
                )
            if self.numerator is None or self.denominator is None:
                raise MalformedResult(
                    f"{self.metric_name.value}: a ratio record needs both integer "
                    f"counts "
                    "even when its value is undefined"
                )
            if self.denominator < 0 or self.numerator < 0:
                raise MalformedResult(f"{self.metric_name.value}: negative count")
            if self.denominator == 0 and self.unrounded_value is not None:
                raise MalformedResult(
                    f"{self.metric_name.value}: an empty population carries a value; "
                    f"that is "
                    "the never-a-zero rule stated as a shape"
                )
            if self.denominator > 0 and self.unrounded_value is not None:
                # THE INTEGERS ARE THE PRIMARY ORACLE; the value is the secondary
                # check. If they disagree the record is internally inconsistent and
                # the run fails loudly rather than carrying an uncitable figure.
                #
                # Added after review. Without it a record could be built with correct
                # integers and a wrong float and pass every other invariant - and the
                # executor is not the only construction site. A `dataclasses.replace`
                # mutating one of the three ratio fields produces exactly that,
                # silently.
                exact = self.numerator / self.denominator
                if self.unrounded_value != exact:
                    raise MalformedResult(
                        f"{self.metric_name.value}: unrounded_value "
                        f"{self.unrounded_value!r} disagrees with "
                        f"{self.numerator}/{self.denominator} = {exact!r}. The "
                        "integers are the primary oracle; the value is secondary."
                    )
        else:
            if any(
                value is not None
                for value in (self.numerator, self.denominator, self.unrounded_value)
            ):
                raise MalformedResult(
                    f"{self.metric_name.value}: a money record carries ratio fields; "
                    f"the "
                    "non-selected group's fields are always null"
                )

        if self.is_undefined and not (self.undefined_reason or "").strip():
            raise MalformedResult(
                f"{self.metric_name.value}: the selected group's value is absent with "
                f"no "
                "undefined_reason; an undefined result must say why"
            )
        if not self.is_undefined and self.undefined_reason:
            raise MalformedResult(
                f"{self.metric_name.value}: undefined_reason is set on a defined result"
            )

    @property
    def is_undefined(self) -> bool:
        """True when the SELECTED group's value is absent.

        There is deliberately NO accessor returning a bare number. A caller cannot get a
        figure out of this record without deciding what to render for this case, which
        is the
        whole point of returning a record (`BR3.3`, check 34).
        """
        if self.result_kind is ResultKind.RATIO:
            return self.unrounded_value is None
        return self.amount_minor_units is None
