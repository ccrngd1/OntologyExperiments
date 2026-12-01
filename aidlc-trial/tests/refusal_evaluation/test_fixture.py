"""Check E26: the committed `C14` fixture U8 and U9 are tested against (`BR3.7`).

The fixture lives under `tests/`, carries a `fixture-` identifier, and is never at
the path the runner reads - so a clean clone never appears to hold a scoring run it
never had. It was generated ONCE by the real writer from the committed scripted run
in `_support.py`, and this check regenerates it and compares bytes, so the fixture
cannot drift from the writer.
"""

from __future__ import annotations

import dataclasses
import json

from meaninggate.refusal_evaluation.evaluation_set import (
    AdversarialKind,
    ExpectedBehaviour,
)
from meaninggate.refusal_evaluation.results import (
    ENTRY_KEYS,
    TOP_LEVEL_KEYS,
    build_results_payload,
    serialise_results,
)
from meaninggate.refusal_evaluation.scoring import Observed, Verdict
from tests.refusal_evaluation._support import (
    FIXTURE_PATH,
    REPO_ROOT,
    TESTS_ROOT,
    generate_fixture,
)


def c14_invariant_errors(parsed: dict) -> list[str]:
    """`C14`'s shape and invariants, as a list of problems (empty when valid)."""
    problems = []
    if set(parsed) != TOP_LEVEL_KEYS:
        problems += ["top-level keys differ"]
    entries = parsed.get("entries", [])
    if not 45 <= len(entries) <= 55:
        problems += [f"{len(entries)} entries"]
    if any(set(e) != ENTRY_KEYS for e in entries):
        problems += ["entry keys differ"]
    scored = [e for e in entries if e.get("correctness_scored") is True]
    if len(scored) != 1 or not scored[0].get("rationale", "").strip():
        problems += ["not exactly one correctness-scored entry with a rationale"]
    kinds = {e.get("adversarial_kind") for e in entries}
    problems += [
        f"no {kind.value} entry" for kind in AdversarialKind if kind.value not in kinds
    ]
    allowed = {
        "expected_behaviour": {b.value for b in ExpectedBehaviour},
        "observed": {o.value for o in Observed},
        "verdict": {v.value for v in Verdict},
        "adversarial_kind": {k.value for k in AdversarialKind} | {None},
    }
    for entry in entries:
        for key, values in allowed.items():
            if entry.get(key) not in values:
                problems += [f"{entry.get('question_identifier')}: {key} is invalid"]
    if not isinstance(parsed.get("temperature"), str):
        problems += ["temperature is not a decimal string"]
    return problems


def test_fixture_is_valid_marked_and_in_step_with_the_writer(tmp_path) -> None:
    # Location: under this unit's tests, never at a path the runner reads.
    assert FIXTURE_PATH.is_relative_to(TESTS_ROOT / "fixtures")
    assert not FIXTURE_PATH.is_relative_to(REPO_ROOT / "meaninggate")
    committed = FIXTURE_PATH.read_bytes()
    parsed = json.loads(committed)
    assert parsed["run_record_identifier"].startswith("fixture-")
    assert c14_invariant_errors(parsed) == []
    assert serialise_results(parsed) == committed, "writer-valid, no float"
    # Every observed value is represented, so U8 and U9 see each shape.
    assert {e["observed"] for e in parsed["entries"]} == {o.value for o in Observed}

    # In step with the writer: a fresh regeneration gives the same bytes.
    regenerated, outcome = generate_fixture(tmp_path)
    assert regenerated == committed

    # Control: one verdict flipped gives different bytes, so the comparison bites.
    first = outcome.entries[0]
    flipped_verdict = Verdict.NOT_MET if first.verdict is Verdict.MET else Verdict.MET
    flipped = (
        dataclasses.replace(first, verdict=flipped_verdict),
        *outcome.entries[1:],
    )
    payload = build_results_payload(
        run_record_identifier=parsed["run_record_identifier"],
        scored_at=parsed["scored_at"],
        model_identifier=parsed["model_identifier"],
        temperature=parsed["temperature"],
        seed=parsed["seed"],
        claim_count=parsed["claim_count"],
        entries=flipped,
    )
    assert serialise_results(payload) != committed
    # And the invariant check itself bites: a copy with no correctness-scored entry.
    broken = {
        **parsed,
        "entries": [{**e, "correctness_scored": False} for e in parsed["entries"]],
    }
    assert c14_invariant_errors(broken) != []
