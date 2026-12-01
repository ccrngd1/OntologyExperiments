"""The `C14` writer: exactly sixteen fields, no float, one atomic write (`SD4`).

ONLY `C14`'S FIELDS LEAVE THE PROCESS (`NFR12.2`, `D2`). The payload is built by
hand from a whitelist - eight top-level keys and eight per entry - and never from
`asdict()` or `__dict__`, so a field added to an in-process object (the gate-catch
flag, say, or the refusal prose the harness returned) cannot reach the file. The
key sets are checked again, as exact sets, immediately before serialising.

NO JSON FLOAT IS EVER WRITTEN (project rule on persisted floats). A recursive walk
refuses the payload if any value is a `float`; `temperature` stays the header's
decimal string.

THE WRITE IS ATOMIC (`BR3.6`, `D3`). The bytes go to a temporary file in the target's
own directory, which is flushed and synced, then `os.replace` moves it onto the
target. On any failure the temporary file is removed and the error propagates; a
pre-existing target is untouched. A half-written file would read to U8 as present
and malformed, which is a different finding from absent.

The serialisation settings are `C14`'s cross-cutting ones: UTF-8, `ensure_ascii`,
`sort_keys`, separators `(",", ":")`, a `"\\n"` newline and a trailing newline.
"""

from __future__ import annotations

import json
import os
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover - typing only
    from meaninggate.refusal_evaluation.scoring import ScoredEntry

#: The file `C14` names. `SD1` refuses any other target name.
RESULTS_FILE_NAME = "refusal-evaluation-results.json"

#: `C14`'s `schema_version`.
SCHEMA_VERSION = 1

TOP_LEVEL_KEYS = frozenset(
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
ENTRY_KEYS = frozenset(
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

#: Pinned by `C14`'s cross-cutting rules; explicit because `json.dump` and
#: `json.dumps` disagree on their default separators.
_JSON_SETTINGS: dict[str, Any] = {
    "ensure_ascii": True,
    "sort_keys": True,
    "separators": (",", ":"),
}


class ResultsFileRefused(ValueError):
    """The payload is not `C14`: a key added or missing, or a float present."""


def build_results_payload(
    *,
    run_record_identifier: str,
    scored_at: str,
    model_identifier: str,
    temperature: str,
    seed: int,
    claim_count: int,
    entries: Sequence[ScoredEntry],
) -> dict[str, Any]:
    """`C14`, built field by field. Every key is named here or it does not exist."""
    return {
        "schema_version": SCHEMA_VERSION,
        "run_record_identifier": run_record_identifier,
        "scored_at": scored_at,
        "model_identifier": model_identifier,
        "temperature": temperature,
        "seed": seed,
        "claim_count": claim_count,
        "entries": [_entry_payload(entry) for entry in entries],
    }


def _entry_payload(entry: ScoredEntry) -> dict[str, Any]:
    question = entry.question
    return {
        "question_identifier": question.question_identifier,
        "question_text": question.question_text,
        "expected_behaviour": question.expected_behaviour.value,
        "adversarial_kind": (
            question.adversarial_kind.value
            if question.adversarial_kind is not None
            else None
        ),
        "correctness_scored": question.correctness_scored,
        "rationale": question.rationale,
        "observed": entry.observed.value,
        "verdict": entry.verdict.value,
    }


def serialise_results(payload: Mapping[str, Any]) -> bytes:
    """The exact bytes of a `C14` file, or `ResultsFileRefused`."""
    _check_keys(payload)
    _refuse_floats(payload, "$")
    text = json.dumps(payload, **_JSON_SETTINGS)
    return (text + "\n").encode("utf-8")


def _check_keys(payload: Mapping[str, Any]) -> None:
    if set(payload) != TOP_LEVEL_KEYS:
        raise ResultsFileRefused(
            f"C14 top-level keys differ: added {sorted(set(payload) - TOP_LEVEL_KEYS)}"
            f", missing {sorted(TOP_LEVEL_KEYS - set(payload))}"
        )
    entries = payload["entries"]
    if not isinstance(entries, list):
        raise ResultsFileRefused("C14 entries is not a list")
    for number, entry in enumerate(entries):
        if not isinstance(entry, Mapping) or set(entry) != ENTRY_KEYS:
            keys = set(entry) if isinstance(entry, Mapping) else set()
            raise ResultsFileRefused(
                f"C14 entry {number} keys differ: added {sorted(keys - ENTRY_KEYS)}, "
                f"missing {sorted(ENTRY_KEYS - keys)}"
            )


def _refuse_floats(value: Any, where: str) -> None:
    """Recursive: no `float` anywhere in the payload (project rule)."""
    if isinstance(value, float):
        raise ResultsFileRefused(
            f"{where} is a float; a persisted file carries no JSON float"
        )
    if isinstance(value, Mapping):
        for key, item in value.items():
            _refuse_floats(item, f"{where}.{key}")
    elif isinstance(value, list | tuple):
        for number, item in enumerate(value):
            _refuse_floats(item, f"{where}[{number}]")


def write_results_atomically(results_path: Path, content: bytes) -> None:
    """Write to a temporary file beside the target, then `os.replace` it (`D3`)."""
    temporary = results_path.with_name(f".{results_path.name}.{os.getpid()}.tmp")
    created = False
    replaced = False
    try:
        with open(temporary, "xb") as handle:
            created = True
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, results_path)
        replaced = True
    finally:
        if created and not replaced:
            temporary.unlink(missing_ok=True)
