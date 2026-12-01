"""This unit's own reader of `C14`, and the results row (`SD12`, `W4`, `BR7`).

U7 ships a writer and no reader, so the reader is this unit's own, and it checks the
file against ITS OWN literal copy of `C14`'s field names. Importing U7's constants
would check the file against its own writer (`BR7.6`); a suite check asserts the two
spellings agree instead.

An absent file is the normal case and the row is `SKIPPED` (`BR7.1`). A structural
defect is fatal (`BR7.2`): U7's writer is atomic, so a malformed file is tampering or
a crash, not a stale run. The scoring record's ABSENCE is tested with
`Path.exists()` before U2's store is ever called, because U2 raises on an absent file
and `BR7.4` makes that case `FAIL`, not fatal.
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from meaninggate.foundations.run_record import RunRecordStore
from meaninggate.verification.record_integrity import record_integrity_findings
from meaninggate.verification.report import Finding, skipped

#: `C14`'s eight top-level fields and eight entry fields, spelled from the contract.
TOP_LEVEL_FIELD_NAMES: frozenset[str] = frozenset(
    {
        "schema_version",
        "run_record_identifier",
        "scored_at",
        "model_identifier",
        "temperature",
        "seed",
        "claim_count",
        "entries",
    }
)
ENTRY_FIELD_NAMES: frozenset[str] = frozenset(
    {
        "question_identifier",
        "question_text",
        "expected_behaviour",
        "adversarial_kind",
        "correctness_scored",
        "rationale",
        "observed",
        "verdict",
    }
)
SCHEMA_VERSION = 1
EXPECTED_BEHAVIOURS = frozenset({"refuse", "answer"})
ADVERSARIAL_KINDS = frozenset(
    {"unsupported_claim", "nonexistent_metric", "unsupported_causal_conclusion"}
)
OBSERVED_OUTCOMES = frozenset({"refused", "answered", "error"})
VERDICTS = frozenset({"met", "not_met"})
MINIMUM_ENTRIES, MAXIMUM_ENTRIES = 45, 55
FIXTURE_IDENTIFIER_PREFIX = "fixture-"
ABSENT_REASON = (
    "no refusal-evaluation results file; U9's opt-in scoring command produces one"
)
REMEDY = "move the stale results file aside, or re-run scoring"

_TOP_TYPES: dict[str, type] = {
    "schema_version": int,
    "run_record_identifier": str,
    "scored_at": str,
    "model_identifier": str,
    "temperature": str,
    "seed": int,
    "claim_count": int,
    "entries": list,
}
_ENTRY_TYPES: dict[str, type] = {
    "question_identifier": str,
    "question_text": str,
    "expected_behaviour": str,
    "correctness_scored": bool,
    "rationale": str,
    "observed": str,
    "verdict": str,
}


class EvaluationResultsMalformed(Exception):
    """A structural defect in a present results file. Fatal (`C14` read policy)."""


class _JsonFloat:
    """What a JSON float parses to here, so it can be refused by name."""

    def __init__(self, text: str) -> None:
        self.text = text


@dataclass(frozen=True, slots=True)
class EvaluationResults:
    """A present, structurally sound results file."""

    path: Path
    run_record_identifier: str
    scored_at: str
    model_identifier: str
    temperature: str
    seed: int
    claim_count: int
    entries: tuple[dict[str, Any], ...]


def _refuse(path: Path, defect: str) -> EvaluationResultsMalformed:
    return EvaluationResultsMalformed(f"{path}: {defect}")


def _contains_float(value: Any) -> bool:
    if isinstance(value, _JsonFloat):
        return True
    if isinstance(value, dict):
        return any(_contains_float(item) for item in value.values())
    if isinstance(value, list):
        return any(_contains_float(item) for item in value)
    return False


def _has_type(value: Any, expected: type) -> bool:
    if expected is int:
        return isinstance(value, int) and not isinstance(value, bool)
    return isinstance(value, expected)


def read_evaluation_results(path: Path) -> EvaluationResults:
    """Read a PRESENT file against this unit's copy of `C14`, or refuse it loudly."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"), parse_float=_JsonFloat)
    except json.JSONDecodeError as error:
        raise _refuse(path, f"does not parse as JSON: {error.msg}") from error
    if not isinstance(payload, dict):
        raise _refuse(path, "is not a JSON object")
    if _contains_float(payload):
        raise _refuse(path, "holds a JSON float; C14 persists no float")
    if payload.get("schema_version") != SCHEMA_VERSION:
        raise _refuse(
            path, f"schema_version is {payload.get('schema_version')!r}, not 1"
        )
    if set(payload) != TOP_LEVEL_FIELD_NAMES:
        raise _refuse(
            path,
            f"top-level fields differ from C14: added "
            f"{sorted(set(payload) - TOP_LEVEL_FIELD_NAMES)}, missing "
            f"{sorted(TOP_LEVEL_FIELD_NAMES - set(payload))}",
        )
    for name, expected in _TOP_TYPES.items():
        if not _has_type(payload[name], expected):
            raise _refuse(path, f"{name} is not {expected.__name__}")
    for number, entry in enumerate(payload["entries"], start=1):
        if not isinstance(entry, dict) or set(entry) != ENTRY_FIELD_NAMES:
            raise _refuse(path, f"entry {number}'s fields differ from C14")
        for name, expected in _ENTRY_TYPES.items():
            if not _has_type(entry[name], expected):
                raise _refuse(path, f"entry {number} {name} is not {expected.__name__}")
        for name, allowed in (
            ("expected_behaviour", EXPECTED_BEHAVIOURS),
            ("observed", OBSERVED_OUTCOMES),
            ("verdict", VERDICTS),
        ):
            if entry[name] not in allowed:
                raise _refuse(path, f"entry {number} {name} {entry[name]!r} not in C14")
        kind = entry["adversarial_kind"]
        if kind is not None and kind not in ADVERSARIAL_KINDS:
            raise _refuse(path, f"entry {number} adversarial_kind {kind!r} not in C14")
    return EvaluationResults(
        path=path,
        run_record_identifier=payload["run_record_identifier"],
        scored_at=payload["scored_at"],
        model_identifier=payload["model_identifier"],
        temperature=payload["temperature"],
        seed=payload["seed"],
        claim_count=payload["claim_count"],
        entries=tuple(payload["entries"]),
    )


def results_invariant_violations(results: EvaluationResults) -> list[str]:
    """`C14`'s invariants, one line each (`BR7.3`)."""
    entries = results.entries
    problems: list[str] = []
    if not MINIMUM_ENTRIES <= len(entries) <= MAXIMUM_ENTRIES:
        problems.append(
            f"{len(entries)} entries; C14 requires "
            f"{MINIMUM_ENTRIES} to {MAXIMUM_ENTRIES}"
        )
    scored = [entry for entry in entries if entry["correctness_scored"]]
    if len(scored) != 1:
        problems.append(f"{len(scored)} entries are correctness_scored; exactly one is")
    elif not scored[0]["rationale"].strip():
        problems.append("the correctness_scored entry records no rationale")
    kinds = {entry["adversarial_kind"] for entry in entries}
    for kind in sorted(ADVERSARIAL_KINDS - kinds):
        problems.append(f"no {kind} entry")
    duplicated = sorted(
        identifier
        for identifier, count in Counter(
            e["question_identifier"] for e in entries
        ).items()
        if count > 1
    )
    for identifier in duplicated:
        problems.append(f"question identifier {identifier} appears more than once")
    return problems


def results_finding(results_path: Path, scoring_record_path: Path) -> Finding:
    """`refusal_evaluation_results_well_formed`, in `W4`'s order."""
    if not results_path.exists():
        return skipped(ABSENT_REASON)
    results = read_evaluation_results(results_path)
    problems = results_invariant_violations(results)
    identifier = results.run_record_identifier
    if identifier.startswith(FIXTURE_IDENTIFIER_PREFIX):
        problems.append(
            f"results identifier {identifier} is the committed fixture's, which no "
            f"real scoring record can match; {REMEDY}"
        )
    if not scoring_record_path.exists():
        problems.append(
            f"scoring record {scoring_record_path.name} is absent for results "
            f"identifier {identifier}; {REMEDY}"
        )
    else:
        read = RunRecordStore(scoring_record_path).read()
        header = read.header
        if header.run_record_identifier != identifier:
            problems.append(
                f"results identifier {identifier} does not match scoring record "
                f"{header.run_record_identifier}; {REMEDY}"
            )
        problems.extend(record_integrity_findings(read))
        if len(results.entries) != len(read.iterations):
            problems.append(
                f"{len(results.entries)} entries against {len(read.iterations)} "
                "scoring iterations"
            )
        for name, file_value, header_value in (
            ("seed", str(results.seed), str(header.seed)),
            ("model_identifier", results.model_identifier, header.model_identifier),
            ("temperature", results.temperature, header.temperature),
        ):
            if file_value != header_value:
                problems.append(
                    f"{name}: results file {file_value}, scoring record {header_value}"
                )
    # The per-expectation counts are appended ONLY to a clean row (U9 `SD1` step 2,
    # `BR8.6`): U9 renders this row's details verbatim, so a count on a FAIL row
    # would show content from a file this reader has just refused to vouch for.
    counts = () if problems else expectation_count_lines(results)
    return Finding(
        expected="C14 well-formed, its invariants hold, traced to its scoring run",
        observed=f"{len(problems)} violations in {results_path.name}",
        details=(
            f"{results_path.name} (read by this unit's own C14 reader) vs its scoring "
            f"record {scoring_record_path.name} (U2 store)",
            f"results identifier {identifier}, scored at {results.scored_at}, "
            f"{len(results.entries)} entries",
            *(f"violation: {problem}" for problem in problems),
            *counts,
        ),
        differences=tuple(problems),
    )


def expectation_count_lines(results: EvaluationResults) -> tuple[str, ...]:
    """ "answer-expecting: m met, n not met, of k", then the refuse-expecting line.

    Tallied from each entry's `expected_behaviour` and `verdict`, in `C14`'s own
    vocabulary, so U9 prints a count and computes none (U9 `BR8.6`).
    """
    lines = []
    for expected in sorted(EXPECTED_BEHAVIOURS):  # "answer", then "refuse"
        group = [e for e in results.entries if e["expected_behaviour"] == expected]
        met = sum(1 for e in group if e["verdict"] == "met")
        lines.append(
            f"{expected}-expecting: {met} met, {len(group) - met} not met, "
            f"of {len(group)}"
        )
    return tuple(lines)
