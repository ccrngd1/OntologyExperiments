"""Checks V40-V45: run-to-run identity (`SD10`).

Identity is compared as a provenance multiset, never as prose. The three model-free
evaluations are three executions (V40), and the cross-run comparison is made across
two fresh interpreters, with a different-seed control (V41, V42), so no comparison
here is one expression compared with itself in one process.
"""

from __future__ import annotations

import ast
from pathlib import Path

from meaninggate.foundations.output_vocabulary import CheckState
from meaninggate.verification.catalogue import CheckIdentifier
from meaninggate.verification.provenance import (
    ClaimProvenance,
    ClaimSetSignature,
    canonical_text,
    claim_set_finding,
    four_part_provenance_finding,
    prose_identity_finding,
)
from meaninggate.verification.report import settle
from tests.verification._support import PlantedAnswer, answer_from, claim_from

REPO_ROOT = Path(__file__).resolve().parents[2]
PROVENANCE_MODULE = REPO_ROOT / "meaninggate" / "verification" / "provenance.py"

RATE = ("4.2", "path:line_to_policy:LN1", "citation:UMP0002:1.0", "lin-rate")
DOLLARS = ("1.0", "path:line_to_policy:LN1", "citation:UMP0002:1.0", "lin-dollars")
ABSENCE = ("4.2", "path:absence:NC0002:HS0007", "citation:UMP0002:1.0", "lin-rate")


def _answers(*provenance_sets: tuple[tuple[str, str, str, str], ...]):
    return tuple(
        answer_from(f"run-1:governed:{n:02d}", provenances)
        for n, provenances in enumerate(provenance_sets, start=1)
    )


def test_signature_is_a_provenance_multiset() -> None:
    """V43 (`BR2.1`-`BR2.3`): wording is not identity; provenance is.

    Controls: one changed lineage identifier, and one duplicated claim, each give a
    different signature; three answers with one differing provenance fail the row,
    naming it; two answers fail it, stating the counts.
    """
    first = ClaimSetSignature.of(
        [ClaimProvenance.of(claim_from("[1]", RATE, "the rate is 10.6%"))]
    )
    reworded = ClaimSetSignature.of(
        [ClaimProvenance.of(claim_from("[2]", RATE, "a rate of 10.6% was found"))]
    )
    assert first == reworded

    changed = ClaimSetSignature.of(
        [ClaimProvenance.of(claim_from("[1]", RATE[:3] + ("lin-other",)))]
    )
    assert changed != first
    duplicated = ClaimSetSignature.of([ClaimProvenance.of(claim_from("[1]", RATE))] * 2)
    assert duplicated != first
    reordered = ClaimSetSignature.of(
        [ClaimProvenance.of(claim_from("[1]", p)) for p in (DOLLARS, RATE)]
    )
    in_order = ClaimSetSignature.of(
        [ClaimProvenance.of(claim_from("[1]", p)) for p in (RATE, DOLLARS)]
    )
    assert reordered == in_order
    assert canonical_text(in_order).splitlines()[0].split("\t") == list(DOLLARS)

    same = _answers((RATE, DOLLARS), (DOLLARS, RATE), (RATE, DOLLARS))
    identical = settle(
        CheckIdentifier.GOVERNED_CLAIM_SET_REPRODUCIBLE_ACROSS_RUNS,
        claim_set_finding(same, governed_answered=3, governed_errors=0),
    )
    assert identical.state is CheckState.PASS

    differing = _answers(
        (RATE, DOLLARS), (RATE, DOLLARS), (RATE, DOLLARS[:3] + ("lin-drift",))
    )
    failed = settle(
        CheckIdentifier.GOVERNED_CLAIM_SET_REPRODUCIBLE_ACROSS_RUNS,
        claim_set_finding(differing, governed_answered=3, governed_errors=0),
    )
    assert failed.state is CheckState.FAIL
    assert any("run-1:governed:03" in line for line in failed.details)
    assert any("lin-drift" in line for line in failed.details)

    two = settle(
        CheckIdentifier.GOVERNED_CLAIM_SET_REPRODUCIBLE_ACROSS_RUNS,
        claim_set_finding(same[:2], governed_answered=2, governed_errors=1),
    )
    assert two.state is CheckState.FAIL
    assert two.observed == "2 governed answers handed over"
    assert any("2 governed iterations answered, 1 ended" in d for d in two.details)


def _names_read(tree: ast.AST, function: str) -> set[str]:
    node = next(
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.FunctionDef) and n.name == function
    )
    return {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)}


def test_prose_identity_is_reported_from_the_digest_only() -> None:
    """V44 (`BR2.4`): the row reads only digests, and never counts as a failure.

    Control: a report holding the row with differing digests keeps its failed count,
    because the row is REPORTED.
    """
    tree = ast.parse(PROVENANCE_MODULE.read_text(encoding="utf-8"))
    read = _names_read(tree, "prose_identity_finding")
    assert "prose_rendering_digest" in read
    assert not read & {"answer_value", "prose", "claim_text"}

    answers = [
        PlantedAnswer("run-1:governed:01", (), (), "sha256:aaa"),
        PlantedAnswer("run-1:governed:02", (), (), "sha256:bbb"),
        PlantedAnswer("run-1:governed:03", (), (), "sha256:aaa"),
    ]
    row = settle(
        CheckIdentifier.GOVERNED_PROSE_IDENTITY_ACROSS_RUNS,
        prose_identity_finding(answers, claim_sets_identical=True),
    )
    assert row.state is CheckState.REPORTED
    assert row.observed.startswith("2 distinct prose rendering digests")


def test_every_claim_carries_four_part_provenance() -> None:
    """V45 (`BR2.8`, `NFR4.1`): every claim, every marker, every entry.

    Three controls, each FAIL and naming its subject: an empty lineage identifier; a
    marker resolving to two entries; an unreferenced entry.
    """
    good = _answers((RATE, DOLLARS, ABSENCE))
    row = settle(
        CheckIdentifier.GOVERNED_CLAIMS_CARRY_FOUR_PART_PROVENANCE,
        four_part_provenance_finding(good),
    )
    assert row.state is CheckState.PASS

    (answer,) = _answers((RATE, DOLLARS[:3] + ("",)))
    empty = four_part_provenance_finding([answer])
    assert empty.differences == ("run-1:governed:01 [2]: empty lineage identifier",)

    (answer,) = _answers((RATE,))
    twice = PlantedAnswer(
        answer.iteration_identifier,
        answer.claim_set,
        answer.reference_block_entries * 2,
        answer.prose_rendering_digest,
    )
    assert four_part_provenance_finding([twice]).differences == (
        "run-1:governed:01 [1]: marker resolves to 2 reference entries",
    )

    (answer,) = _answers((RATE, DOLLARS))
    orphan = PlantedAnswer(
        answer.iteration_identifier,
        answer.claim_set[:1],
        answer.reference_block_entries,
        answer.prose_rendering_digest,
    )
    assert four_part_provenance_finding([orphan]).differences == (
        "run-1:governed:01 [2]: unreferenced entry",
    )


def test_three_evaluations_are_three_executions() -> None:
    """V40 (`BR2.5`, `NFR2.1`): each evaluation calls the executor afresh.

    Control: an executor whose later answers drift makes the reproducibility row FAIL,
    naming the first differing field.
    """
    from dataclasses import replace

    from meaninggate.verification.claim_path import (
        METRIC_VERSIONS,
        evaluate_claim_path,
        evaluations_reproducibility_finding,
    )
    from tests.verification._support import (
        CountingExecutor,
        DriftingExecutor,
        build_claim_path_world,
    )

    world = build_claim_path_world()
    counting = CountingExecutor(world.handles.metric_executor)
    handles = replace(world.handles, metric_executor=counting)
    evaluations = [evaluate_claim_path(handles) for _ in range(3)]
    assert counting.calls == dict.fromkeys(METRIC_VERSIONS, 3)
    row = settle(
        CheckIdentifier.GOVERNED_CLAIM_PATH_REPRODUCIBLE_ACROSS_EVALUATIONS,
        evaluations_reproducibility_finding(evaluations),
    )
    assert row.state is CheckState.PASS

    drifting = replace(
        world.handles, metric_executor=DriftingExecutor(world.handles.metric_executor)
    )
    drifted = settle(
        CheckIdentifier.GOVERNED_CLAIM_PATH_REPRODUCIBLE_ACROSS_EVALUATIONS,
        evaluations_reproducibility_finding(
            [evaluate_claim_path(drifting) for _ in range(3)]
        ),
    )
    assert drifted.state is CheckState.FAIL
    assert any(
        "dollars_at_risk_record.amount_minor_units" in line for line in drifted.details
    )


SIGNATURE_PROBE = """
import sys

from meaninggate.verification.claim_path import evaluate_claim_path
from meaninggate.verification.provenance import ClaimSetSignature, canonical_text
from tests.verification._support import build_claim_path_world

world = build_claim_path_world(int(sys.argv[1]))
evaluation = evaluate_claim_path(world.handles)
print("cohort", world.handles.governed_cohort_identifier)
print(canonical_text(ClaimSetSignature.of(evaluation.verified_provenances)))
"""


def _signature_text(outputs: str) -> tuple[str, str]:
    first, _, rest = outputs.partition("\n")
    return first.removeprefix("cohort "), rest


def test_two_fresh_interpreters_print_identical_signatures(tmp_path: Path) -> None:
    """V41 (`BR2.6`, `NFR2.2`): two fresh interpreters at one seed agree, byte for byte.

    Started concurrently, each builds its own world and binds its own cohort. The
    control is V42.
    """
    from tests.verification._children import python_argv, start_child
    from tests.verification._support import GOVERNED_SEED

    children = [
        start_child(
            python_argv("-c", SIGNATURE_PROBE, str(GOVERNED_SEED)), cwd=tmp_path
        )
        for _ in range(2)
    ]
    outputs = []
    for child in children:
        stdout, stderr = child.communicate(timeout=120)
        assert child.returncode == 0, stderr
        outputs.append(stdout)
    assert outputs[0] == outputs[1]
    cohort, text = _signature_text(outputs[0])
    assert cohort and cohort in text
    assert len(text.splitlines()) >= 3


def test_a_different_seed_prints_a_different_signature(tmp_path: Path) -> None:
    """V42 (`BR2.6`): the control for V41. Another seed, another cohort, another text.

    Seeds 3 and 7 each bind a single governed cohort; 42, 11 and 5 bind none.
    """
    from tests.verification._children import python_argv, run_child
    from tests.verification._support import GOVERNED_SEED, OTHER_GOVERNED_SEED

    texts = []
    for seed in (GOVERNED_SEED, OTHER_GOVERNED_SEED):
        completed = run_child(
            python_argv("-c", SIGNATURE_PROBE, str(seed)), cwd=tmp_path, timeout=120
        )
        assert completed.returncode == 0, completed.stderr
        texts.append(_signature_text(completed.stdout))
    (cohort_a, text_a), (cohort_b, text_b) = texts
    assert text_a != text_b
    assert cohort_a != cohort_b
