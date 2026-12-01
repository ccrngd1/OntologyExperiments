"""Claim provenance and claim-set identity (`SD10`, `BR2.1`-`BR2.4`, `BR2.8`).

A governed claim is compared by what governance makes reproducible: its four `VC-6`
parts. Claim text and reference markers are the model's wording and first-appearance
numbering, which vary at the temperature `NFR7` needs, so they are never part of a
signature. A signature is the SORTED tuple of provenances - a multiset - so two
answers that cite the same claims in another order are equal, and a duplicated claim
is not.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from meaninggate.verification.report import Finding
from meaninggate.verification.request import GovernedAnswerView, GovernedClaimView

GOVERNED_RUN_COUNT = 3


@dataclass(frozen=True, slots=True, order=True)
class ClaimProvenance:
    """One governed claim reduced to its four `VC-6` parts."""

    metric_version: str
    graph_path_identifier: str
    policy_citation_identifier: str
    lineage_identifier: str

    @classmethod
    def of(cls, claim: GovernedClaimView) -> ClaimProvenance:
        return cls(
            metric_version=claim.metric_version,
            graph_path_identifier=claim.graph_path_identifier,
            policy_citation_identifier=claim.policy_citation_identifier,
            lineage_identifier=claim.lineage_identifier,
        )

    def as_line(self) -> str:
        return "\t".join(
            (
                self.metric_version,
                self.graph_path_identifier,
                self.policy_citation_identifier,
                self.lineage_identifier,
            )
        )


@dataclass(frozen=True, slots=True)
class ClaimSetSignature:
    """The comparable form of one answer's claim set: a sorted multiset."""

    provenances: tuple[ClaimProvenance, ...]

    @classmethod
    def of(cls, provenances: Iterable[ClaimProvenance]) -> ClaimSetSignature:
        return cls(tuple(sorted(provenances)))

    @classmethod
    def of_answer(cls, answer: GovernedAnswerView) -> ClaimSetSignature:
        return cls.of(ClaimProvenance.of(claim) for claim in answer.claim_set)


def canonical_text(signature: ClaimSetSignature) -> str:
    """One line per provenance, the four fields tab-joined in a fixed order."""
    return "\n".join(provenance.as_line() for provenance in signature.provenances)


def claim_set_finding(
    answers: Sequence[GovernedAnswerView],
    *,
    governed_answered: int,
    governed_errors: int,
) -> Finding:
    """`BR2.2`, `BR2.3`: three answers, and one signature among them."""
    expected = f"{GOVERNED_RUN_COUNT} governed answers with one identical claim set"
    record_line = (
        f"run record: {governed_answered} governed iterations answered, "
        f"{governed_errors} ended in an error outcome"
    )
    if len(answers) < GOVERNED_RUN_COUNT:
        return Finding(
            expected=expected,
            observed=f"{len(answers)} governed answers handed over",
            details=(
                f"only {len(answers)} of {GOVERNED_RUN_COUNT} governed answers exist; "
                "two answers that agree prove nothing about three",
                record_line,
            ),
            differences=("fewer than three governed answers",),
        )
    signatures = [ClaimSetSignature.of_answer(answer) for answer in answers]
    distinct = sorted(set(signatures), key=canonical_text)
    details = [
        "governed answers (C16, read through this unit's protocol) compared by "
        "claim-set signature, a sorted multiset of four-part provenance",
        record_line,
    ]
    if len(distinct) == 1:
        details.append(
            f"{len(answers)} of {len(answers)} governed runs produced an identical "
            "claim set"
        )
        return Finding(
            expected=expected,
            observed=f"{len(answers)} of {len(answers)} identical",
            details=tuple(details),
        )
    counts = Counter(signatures)
    reference = counts.most_common(1)[0][0]
    differences: list[str] = []
    for answer, signature in zip(answers, signatures, strict=True):
        if signature == reference:
            continue
        extra = sorted(set(signature.provenances) - set(reference.provenances))
        missing = sorted(set(reference.provenances) - set(signature.provenances))
        differences.append(answer.iteration_identifier)
        details.append(
            f"{answer.iteration_identifier} differs: "
            f"{len(extra)} provenance(s) not in the others, {len(missing)} missing"
        )
        for provenance in extra:
            details.append(
                f"  differing provenance lineage {provenance.lineage_identifier} "
                f"path {provenance.graph_path_identifier}"
            )
    return Finding(
        expected=expected,
        observed=f"{len(distinct)} distinct claim sets across {len(answers)} runs",
        details=tuple(details),
        differences=tuple(differences),
    )


def _entry_marker(entry: str) -> str:
    return entry.split(" ", 1)[0]


def four_part_provenance_finding(answers: Sequence[GovernedAnswerView]) -> Finding:
    """`BR2.8`: four non-empty parts; each marker resolves to exactly one entry."""
    differences: list[str] = []
    details: list[str] = [
        "every claim of every governed answer checked for all four VC-6 parts and "
        "against its reference block"
    ]
    claim_count = 0
    for answer in answers:
        markers = Counter(
            _entry_marker(entry) for entry in answer.reference_block_entries
        )
        referenced: set[str] = set()
        for claim in answer.claim_set:
            claim_count += 1
            subject = f"{answer.iteration_identifier} {claim.reference_marker}"
            provenance = ClaimProvenance.of(claim)
            for part, value in (
                ("metric version", provenance.metric_version),
                ("graph path", provenance.graph_path_identifier),
                ("policy citation", provenance.policy_citation_identifier),
                ("lineage identifier", provenance.lineage_identifier),
            ):
                if not value.strip():
                    differences.append(f"{subject}: empty {part}")
            resolved = markers.get(claim.reference_marker, 0)
            if resolved != 1:
                differences.append(
                    f"{subject}: marker resolves to {resolved} reference entries"
                )
            referenced.add(claim.reference_marker)
        for marker in sorted(set(markers) - referenced):
            differences.append(
                f"{answer.iteration_identifier} {marker}: unreferenced entry"
            )
    details.extend(differences or [f"{claim_count} claims, each fully provenanced"])
    return Finding(
        expected="four provenance parts on every claim; one entry per marker",
        observed=(
            f"{len(differences)} provenance defects over {claim_count} claims"
            if differences
            else f"{claim_count} of {claim_count} claims fully provenanced"
        ),
        details=tuple(details),
        differences=tuple(differences),
    )


def prose_identity_finding(
    answers: Sequence[GovernedAnswerView], *, claim_sets_identical: bool
) -> Finding:
    """`BR2.4`: REPORTED from `prose_rendering_digest` only, never from prose."""
    digests = {answer.prose_rendering_digest for answer in answers}
    sets = "claim sets identical" if claim_sets_identical else "claim sets differ"
    return Finding(
        expected="not asserted",
        observed=f"{len(digests)} distinct prose rendering digests; {sets}",
        details=(
            f"prose rendering digests compared across {len(answers)} governed answers; "
            "wording may vary at the temperature NFR7 needs while governance does not",
        ),
    )
