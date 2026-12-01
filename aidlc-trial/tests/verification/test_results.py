"""Checks V54-V57: the scored evaluation results (`SD12`, `W4`, `BR7`).

The reader under test is this unit's own. U7's committed fixture is read in place,
and every other file is a planted copy under `tmp_path`.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from meaninggate.foundations.output_vocabulary import CheckState
from meaninggate.foundations.run_record import CommandName, HarnessKind
from meaninggate.refusal_evaluation import results as refusal_results
from meaninggate.verification.catalogue import CheckIdentifier
from meaninggate.verification.evaluation_results import (
    ENTRY_FIELD_NAMES,
    TOP_LEVEL_FIELD_NAMES,
    EvaluationResultsMalformed,
    read_evaluation_results,
    results_finding,
    results_invariant_violations,
)
from meaninggate.verification.report import settle
from tests.verification._static_scan import runtime_imports
from tests.verification._support import iteration, run_header, write_record

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURE = (
    REPO_ROOT
    / "tests"
    / "refusal_evaluation"
    / "fixtures"
    / "refusal-evaluation-results.json"
)
READER = REPO_ROOT / "meaninggate" / "verification" / "evaluation_results.py"
ROW = CheckIdentifier.REFUSAL_EVALUATION_RESULTS_WELL_FORMED
SCORING_IDENTIFIER = "run-scoring-7"


def _fixture_payload() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict) -> Path:
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _scored_pair(tmp_path: Path, **changes) -> tuple[Path, Path]:
    """A results file re-labelled to a real scoring run, and that run's record."""
    payload = _fixture_payload()
    payload.update(run_record_identifier=SCORING_IDENTIFIER, **changes)
    results = _write_json(tmp_path / "refusal-evaluation-results.json", payload)
    header = run_header(
        SCORING_IDENTIFIER, CommandName.SCORING_RUN, 49, seed=_fixture_payload()["seed"]
    )
    items = [
        iteration(header, n, harness=HarnessKind.GOVERNED, query=None)
        for n in range(1, len(payload["entries"]) + 1)
    ]
    record = write_record(
        tmp_path / "refusal-evaluation-run-record.jsonl", header, items
    )
    return results, record


def test_results_file_is_traced_to_its_scoring_run(tmp_path: Path) -> None:
    """V54 (`BR7.4`, `NFR4.5`): the file must name the scoring run that produced it.

    U7's committed fixture passes this unit's reader. Three controls, each FAIL and
    each naming both identifiers or the missing file, and the remedy: a mismatch; an
    absent scoring record, tested before any store call; a `fixture-` identifier at
    the runner's path.
    """
    fixture = read_evaluation_results(FIXTURE)
    assert results_invariant_violations(fixture) == []

    results, record = _scored_pair(tmp_path)
    assert settle(ROW, results_finding(results, record)).state is CheckState.PASS

    mismatched = _write_json(
        tmp_path / "mismatched.json",
        {**_fixture_payload(), "run_record_identifier": "run-scoring-other"},
    )
    row = settle(ROW, results_finding(mismatched, record))
    assert row.state is CheckState.FAIL
    assert any(
        "run-scoring-other does not match scoring record run-scoring-7" in d
        and "re-run scoring" in d
        for d in row.details
    )

    absent = settle(ROW, results_finding(results, tmp_path / "no-such-record.jsonl"))
    assert absent.state is CheckState.FAIL
    assert any("no-such-record.jsonl is absent" in d for d in absent.details)

    copied = _write_json(tmp_path / "copied-fixture.json", _fixture_payload())
    fixture_row = settle(ROW, results_finding(copied, record))
    assert fixture_row.state is CheckState.FAIL
    assert any(
        "fixture-refusal-evaluation-0001 is the committed" in d
        for d in fixture_row.details
    )


DEFECTS = {
    "unparseable": lambda text, payload: "{not json",
    "schema_version": lambda text, payload: json.dumps(
        {**payload, "schema_version": 2}
    ),
    "top_level_keys": lambda text, payload: json.dumps({**payload, "extra": 1}),
    "entry_keys": lambda text, payload: json.dumps(
        {**payload, "entries": [{**payload["entries"][0], "extra": 1}]}
    ),
    "json_float": lambda text, payload: json.dumps({**payload, "seed": 7.0}),
    "wrong_type": lambda text, payload: json.dumps({**payload, "claim_count": "300"}),
    "enum_value": lambda text, payload: json.dumps(
        {**payload, "entries": [{**payload["entries"][0], "verdict": "maybe"}]}
    ),
}


def test_results_reader_refuses_each_structural_defect(tmp_path: Path) -> None:
    """V55 (`BR7.1`-`BR7.3`): absent is SKIPPED; each defect is fatal, named.

    And each `C14` invariant fails on its own detail line: 44 entries; two
    correctness-scored entries; no `nonexistent_metric` entry; a duplicate identifier.
    """
    absent = settle(ROW, results_finding(tmp_path / "absent.json", tmp_path / "x"))
    assert absent.state is CheckState.SKIPPED
    assert "scoring command" in absent.details[0]

    text = FIXTURE.read_text(encoding="utf-8")
    payload = _fixture_payload()
    for defect, make in DEFECTS.items():
        path = tmp_path / f"{defect}.json"
        path.write_text(make(text, payload), encoding="utf-8")
        with pytest.raises(EvaluationResultsMalformed) as caught:
            read_evaluation_results(path)
        assert path.name in str(caught.value), defect

    entries = payload["entries"]
    scored = next(i for i, e in enumerate(entries) if e["correctness_scored"])
    invariants = {
        "44 entries": {**payload, "entries": entries[:44]},
        "2 entries are correctness_scored": {
            **payload,
            "entries": [
                {**e, "correctness_scored": True} if i in (scored, scored + 1) else e
                for i, e in enumerate(entries)
            ],
        },
        "no nonexistent_metric entry": {
            **payload,
            "entries": [
                {**e, "adversarial_kind": None}
                if e["adversarial_kind"] == "nonexistent_metric"
                else e
                for e in entries
            ],
        },
        "appears more than once": {
            **payload,
            "entries": entries[:-1]
            + [
                {
                    **entries[-1],
                    "question_identifier": entries[0]["question_identifier"],
                }
            ],
        },
    }
    for fragment, planted in invariants.items():
        path = _write_json(tmp_path / "invariant.json", planted)
        violations = results_invariant_violations(read_evaluation_results(path))
        assert len(violations) == 1 and fragment in violations[0], (
            fragment,
            violations,
        )


def test_reader_field_lists_agree_with_refusal_evaluation() -> None:
    """V56 (`BR7.6`): two independent spellings, compared, never shared.

    Control: a planted import of U7's constants in a scratch copy is flagged.
    """
    assert TOP_LEVEL_FIELD_NAMES == refusal_results.TOP_LEVEL_KEYS
    assert ENTRY_FIELD_NAMES == refusal_results.ENTRY_KEYS
    source = READER.read_text(encoding="utf-8")

    def imports_refusal_evaluation(text: str) -> bool:
        return any(
            imported.module.startswith("meaninggate.refusal_evaluation")
            for imported in runtime_imports(text, "meaninggate.verification.x")
        )

    assert not imports_refusal_evaluation(source)
    planted = source + (
        "\nfrom meaninggate.refusal_evaluation.results import TOP_LEVEL_KEYS\n"
    )
    assert imports_refusal_evaluation(planted)


def test_scoring_record_agrees_with_the_results_file(tmp_path: Path) -> None:
    """V57 (`BR7.5`): the scoring record agrees with the file it produced.

    Controls: an entry count unequal to the iterations; a seed, a model and a
    temperature mismatch, each naming both values.
    """
    results, record = _scored_pair(tmp_path)
    fewer = _write_json(
        tmp_path / "fewer.json",
        {
            **json.loads(results.read_text()),
            "entries": _fixture_payload()["entries"][:48],
        },
    )
    row = settle(ROW, results_finding(fewer, record))
    assert row.state is CheckState.FAIL
    assert "violation: 48 entries against 49 scoring iterations" in row.details

    for field, value, fragment in (
        ("seed", 8, "seed: results file 8, scoring record 7"),
        ("model_identifier", "anthropic.other", "results file anthropic.other"),
        ("temperature", "0.3", "temperature: results file 0.3, scoring record 0.7"),
    ):
        planted = _write_json(
            tmp_path / f"{field}.json",
            {**json.loads(results.read_text()), field: value},
        )
        mismatched = settle(ROW, results_finding(planted, record))
        assert mismatched.state is CheckState.FAIL
        assert any(fragment in d for d in mismatched.details), field


def _expectation_lines(entries: list[dict]) -> list[str]:
    """The two count lines, tallied here from the raw JSON: an independent route."""
    lines = []
    for expected in ("answer", "refuse"):
        group = [e for e in entries if e["expected_behaviour"] == expected]
        met = sum(1 for e in group if e["verdict"] == "met")
        lines.append(
            f"{expected}-expecting: {met} met, {len(group) - met} not met, "
            f"of {len(group)}"
        )
    return lines


def test_per_expectation_counts_appear_on_a_clean_row_only(tmp_path: Path) -> None:
    """R83 (U9 `SD1` step 2, `BR8.6`, `BR16.2`): U9 renders counts U8 tallied.

    A planted valid file with known splits shows "answer-expecting: m met, n not met,
    of k" and the refuse-expecting line, with the counts tallied in this test from
    the raw JSON. Flipping one verdict moves them, so they are read from the file.
    Control: a `fixture-` file, which is `FAIL`, shows neither line, so a failed row
    carries nothing from an unverified file.
    """
    for name in ("clean", "flipped"):
        (tmp_path / name).mkdir()
    results, record = _scored_pair(tmp_path / "clean")
    entries = json.loads(results.read_text())["entries"]
    row = settle(ROW, results_finding(results, record))
    assert row.state is CheckState.PASS
    expected = _expectation_lines(entries)
    assert expected == [
        "answer-expecting: 11 met, 1 not met, of 12",
        "refuse-expecting: 30 met, 7 not met, of 37",
    ]
    assert [d for d in row.details if "-expecting: " in d] == expected

    flipped_entries = [dict(e) for e in entries]
    first_met = next(
        n
        for n, e in enumerate(flipped_entries)
        if e["expected_behaviour"] == "refuse" and e["verdict"] == "met"
    )
    flipped_entries[first_met]["verdict"] = "not_met"
    flipped, flipped_record = _scored_pair(
        tmp_path / "flipped", entries=flipped_entries
    )
    flipped_row = settle(ROW, results_finding(flipped, flipped_record))
    assert flipped_row.state is CheckState.PASS
    moved = [d for d in flipped_row.details if "-expecting: " in d]
    assert moved == _expectation_lines(flipped_entries)
    assert moved[1] == "refuse-expecting: 29 met, 8 not met, of 37"

    copied = _write_json(tmp_path / "copied-fixture.json", _fixture_payload())
    fixture_row = settle(ROW, results_finding(copied, record))
    assert fixture_row.state is CheckState.FAIL
    assert not [d for d in fixture_row.details if "-expecting" in d]
