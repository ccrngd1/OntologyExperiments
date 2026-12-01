"""Checks V29-V32: the U3 change seen from this unit's side (`SD2`).

The manifest now records the root cause and the accountable party by IDENTITY, so
this unit can compare them with U4's traversal exactly (`BR1.4`). Two things make
that comparison honest rather than circular:

- U3 spells the relation literal itself; it never imports it from U4 (`V30`). An
  imported literal would make `V29`'s equality a tautology.
- The display text is shown NOT to be string-equal to the traversal's text (`V31`),
  so the identity fields are shown to be necessary, not decorative.

Written before the change, because `C4`'s amended 14-field shape already existed.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from meaninggate.ontology.materialise import materialise
from meaninggate.ontology.terms import CohortIdentifier, ExpectedRelation
from meaninggate.ontology.traversal import AbsenceQuery, SemanticGraphTraversal
from meaninggate.synthetic_data import generator
from meaninggate.synthetic_data.generator import SyntheticWorldGenerator
from meaninggate.synthetic_data.manifest import MANIFEST_TOP_LEVEL_FIELDS, write
from meaninggate.synthetic_data.records import GenerationRequest
from tests.verification._static_scan import runtime_imports

REPO_ROOT = Path(__file__).resolve().parents[2]
GENERATOR_PATH = REPO_ROOT / "meaninggate" / "synthetic_data" / "generator.py"
MANIFEST_PATH = REPO_ROOT / "meaninggate" / "synthetic_data" / "manifest.py"
SMALL_WORLD_CLAIMS = 300
IDENTITY_FIELDS = (
    "root_cause_relation",
    "accountable_party_identifier",
    "manifest_identifier",
)


def relation_literal(source: str) -> str:
    """The string assigned to `ROOT_CAUSE_RELATION`, read by syntax."""
    for node in ast.walk(ast.parse(source)):
        if (
            isinstance(node, ast.Assign)
            and any(
                isinstance(t, ast.Name) and t.id == "ROOT_CAUSE_RELATION"
                for t in node.targets
            )
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
        ):
            return node.value.value
    raise AssertionError("ROOT_CAUSE_RELATION is not assigned a string literal")


def relation_agrees_with_the_ontology(literal: str) -> bool:
    return literal == ExpectedRelation.AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER.value


def test_root_cause_relation_literal_equals_the_ontology_member() -> None:
    """V29 (`BR1.4`): U3's literal equals U4's member, by value.

    Control: the same comparison fails on the literal parsed from a scratch copy of
    `generator.py` with one character changed.
    """
    source = GENERATOR_PATH.read_text(encoding="utf-8")
    assert relation_literal(source) == generator.ROOT_CAUSE_RELATION
    assert relation_agrees_with_the_ontology(generator.ROOT_CAUSE_RELATION)
    assert generator.ROOT_CAUSE_RELATION == "authorization_request_for_cohort_member"

    changed = source.replace(
        '"authorization_request_for_cohort_member"',
        '"authorization_request_for_cohort_membex"',
        1,
    )
    assert changed != source
    assert not relation_agrees_with_the_ontology(relation_literal(changed))


def _imports_the_ontology(source: str, module_name: str) -> list[str]:
    return [
        imported.module
        for imported in runtime_imports(source, module_name)
        if imported.module.startswith("meaninggate.ontology")
    ]


def test_synthetic_data_does_not_import_the_ontology() -> None:
    """V30 (`BR1.4`): the equality in V29 is not a tautology.

    Control: a planted `from meaninggate.ontology.terms import ExpectedRelation` in a
    scratch copy of `generator.py` is flagged.
    """
    for path, name in (
        (GENERATOR_PATH, "meaninggate.synthetic_data.generator"),
        (MANIFEST_PATH, "meaninggate.synthetic_data.manifest"),
    ):
        assert _imports_the_ontology(path.read_text(encoding="utf-8"), name) == []

    planted = (
        GENERATOR_PATH.read_text(encoding="utf-8")
        + "\n\ndef _planted():\n"
        + "    from meaninggate.ontology.terms import ExpectedRelation\n"
        + "    return ExpectedRelation\n"
    )
    assert _imports_the_ontology(planted, "meaninggate.synthetic_data.generator") == [
        "meaninggate.ontology.terms"
    ]


def _identity_disagreements(manifest, finding) -> list[str]:
    problems = []
    if finding is None:
        return ["the traversal found nothing to conclude"]
    if manifest.root_cause_relation != finding.expected_relation.value:
        problems.append(
            f"relation {manifest.root_cause_relation!r} != "
            f"{finding.expected_relation.value!r}"
        )
    if manifest.accountable_party_identifier != finding.accountable_party:
        problems.append(
            f"accountable party {manifest.accountable_party_identifier!r} != "
            f"{finding.accountable_party!r}"
        )
    return problems


@pytest.mark.parametrize("seed", [3, 7, 42])
def test_identity_fields_agree_with_the_traversal_at_three_seeds(seed: int) -> None:
    """V31 (`BR1.4`, `NFR3.1`): identity agrees where the display text does not.

    Control: another world's accountable health system fails the same comparison.
    """
    world, manifest = SyntheticWorldGenerator().generate(
        GenerationRequest(seed=seed, claim_count=SMALL_WORLD_CLAIMS)
    )
    traversal = SemanticGraphTraversal(materialise(world))
    cohort = CohortIdentifier(
        world.notification_cohorts[0].notification_cohort_identifier
    )
    finding = traversal.conclude_from_absence(
        AbsenceQuery(ExpectedRelation.AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER, cohort)
    )
    assert finding is not None
    assert _identity_disagreements(manifest, finding) == []

    # The display text denotes the same thing and is NOT string-equal, which is why
    # the identity fields exist.
    assert manifest.root_cause != finding.conclusion
    assert manifest.accountable_party != finding.accountable_party

    other = next(
        hs.health_system_identifier
        for hs in world.health_systems
        if hs.health_system_identifier != finding.accountable_party
    )
    from dataclasses import replace

    stranger = replace(manifest, accountable_party_identifier=other)
    assert _identity_disagreements(stranger, finding) != []


def test_manifest_carries_fourteen_fields_and_the_generated_claim_count(
    tmp_path: Path,
) -> None:
    """V32 (`NFR3.5`, `BR1.6`, decided `Q2`): 14 fields, and the count generated."""
    _, manifest = SyntheticWorldGenerator().generate(
        GenerationRequest(seed=7, claim_count=SMALL_WORLD_CLAIMS)
    )
    path = tmp_path / "ground-truth-manifest.json"
    write(manifest, path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert len(payload) == 14
    assert set(IDENTITY_FIELDS) <= set(MANIFEST_TOP_LEVEL_FIELDS)
    assert payload["generator_parameters"]["claim_count"] == SMALL_WORLD_CLAIMS
    assert payload["counts"]["claims"] == SMALL_WORLD_CLAIMS
