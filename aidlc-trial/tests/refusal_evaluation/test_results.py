"""Checks E18-E25 and E41: the results file (`SD4`) and one characterisation.

E41 was written FIRST, before this unit's code existed (the team's custom ordering):
its outcome was measured by the infrastructure-design review, so the expected value
existed before anything that could produce it.
"""

from __future__ import annotations

import ast
import json
import subprocess
from pathlib import Path

import pytest

from meaninggate.foundations.run_record import (
    CommandName,
    HarnessKind,
    OutcomeKind,
    RunCompletion,
    RunIteration,
    RunRecord,
    RunRecordStore,
    completed_run_invariant_errors,
)
from meaninggate.refusal_evaluation import results as results_module
from meaninggate.refusal_evaluation.questions import EVALUATION_SET
from meaninggate.refusal_evaluation.results import (
    ENTRY_KEYS,
    TOP_LEVEL_KEYS,
    ResultsFileRefused,
    build_results_payload,
    serialise_results,
)
from meaninggate.refusal_evaluation.scoring import score_evaluation_set
from tests.harnesses._support import FakeClock
from tests.refusal_evaluation._support import (
    PLANTED_CREDENTIAL,
    PLANTED_SECOND_WRITE_OPEN,
    PLANTED_STORE_CONSTRUCTION,
    REFUSAL_TOKEN,
    REPO_ROOT,
    RESULTS_FILE_NAME,
    SCORING_RECORD_FILE_NAME,
    SCORING_SEED,
    RecordingAnswerer,
    SpyStore,
    committed_scripted_run,
    open_scoring_store,
    parse_source,
    parsed_unit_modules,
    scoring_header,
)

PINNED_JSON = {"ensure_ascii": True, "sort_keys": True, "separators": (",", ":")}
#: A claim count that differs from the header's seed, so the file's value can only
#: have come from the parameter.
DISTINCT_CLAIM_COUNT = 1234


def _run(directory: Path, answerer=None, *, store=None, clock=None):
    header = scoring_header()
    store = store or open_scoring_store(directory, header)
    clock = clock or FakeClock()
    outcome = score_evaluation_set(
        harness=answerer or RecordingAnswerer(script=committed_scripted_run()),
        store=store,
        header=header,
        seed=SCORING_SEED,
        claim_count=DISTINCT_CLAIM_COUNT,
        clock=clock,
        results_path=directory / RESULTS_FILE_NAME,
    )
    return outcome, store, clock, header


# --- E18 -------------------------------------------------------------------------


def test_written_file_is_exactly_c14(tmp_path) -> None:
    outcome, _, clock, header = _run(tmp_path)
    parsed = json.loads((tmp_path / RESULTS_FILE_NAME).read_text(encoding="utf-8"))
    assert set(parsed) == TOP_LEVEL_KEYS and len(TOP_LEVEL_KEYS) == 8
    assert all(set(e) == ENTRY_KEYS for e in parsed["entries"]) and len(ENTRY_KEYS) == 8
    assert parsed["schema_version"] == 1
    assert parsed["run_record_identifier"] == header.run_record_identifier
    assert parsed["seed"] == SCORING_SEED
    assert parsed["claim_count"] == DISTINCT_CLAIM_COUNT
    assert parsed["model_identifier"] == header.model_identifier
    assert parsed["temperature"] == header.temperature
    assert isinstance(parsed["temperature"], str)
    assert clock.calls == 2, "SD1: completed_at, then scored_at"
    assert parsed["scored_at"] == clock.issued[1]
    # NFR4.5: each entry's identifier and text, verbatim and in order.
    assert [
        (e["question_identifier"], e["question_text"]) for e in parsed["entries"]
    ] == [(q.question_identifier, q.question_text) for q in EVALUATION_SET]
    for entry, scored in zip(parsed["entries"], outcome.entries, strict=True):
        assert entry["observed"] == scored.observed.value
        assert entry["verdict"] == scored.verdict.value

    # Control: a planted ninth key, at either level, is refused by the writer.
    payload = build_results_payload(
        run_record_identifier="r",
        scored_at="t",
        model_identifier="m",
        temperature="0.7",
        seed=1,
        claim_count=2,
        entries=outcome.entries,
    )
    serialise_results(payload)  # the unplanted payload is accepted
    with pytest.raises(ResultsFileRefused):
        serialise_results({**payload, "gate_catches": 1})
    planted_entry = {**payload["entries"][0], "prose": "CANNOT ANSWER: planted"}
    with pytest.raises(ResultsFileRefused):
        serialise_results({**payload, "entries": [planted_entry]})


# --- E19 -------------------------------------------------------------------------


def test_byte_form_follows_the_file_contract(tmp_path) -> None:
    _run(tmp_path)
    written = (tmp_path / RESULTS_FILE_NAME).read_bytes()
    parsed = json.loads(written)
    assert written == (json.dumps(parsed, **PINNED_JSON) + "\n").encode("utf-8")
    assert written.isascii()
    assert written.endswith(b"\n") and written.count(b"\n") == 1
    # Control: the default separators produce different bytes.
    assert (json.dumps(parsed, sort_keys=True) + "\n").encode("utf-8") != written


# --- E20 -------------------------------------------------------------------------


def test_no_json_float_is_written(tmp_path) -> None:
    outcome, *_ = _run(tmp_path)
    payload = build_results_payload(
        run_record_identifier="r",
        scored_at="t",
        model_identifier="m",
        temperature="0.7",
        seed=1,
        claim_count=2,
        entries=outcome.entries,
    )
    with pytest.raises(ResultsFileRefused, match="float"):
        serialise_results({**payload, "temperature": 0.7})
    nested = {**payload["entries"][0], "rationale": 0.5}
    with pytest.raises(ResultsFileRefused, match="float"):
        serialise_results({**payload, "entries": [nested, *payload["entries"][1:]]})
    # Control: the same payload with a decimal string is accepted.
    assert b'"temperature":"0.7"' in serialise_results(payload)


# --- E21 -------------------------------------------------------------------------


def test_no_prose_or_credential_reaches_the_file(tmp_path) -> None:
    prose = f"{REFUSAL_TOKEN} the key {PLANTED_CREDENTIAL} is not a figure."
    answerer = RecordingAnswerer(refusal_prose=prose)
    _run(tmp_path, answerer)
    written = (tmp_path / RESULTS_FILE_NAME).read_bytes()
    assert PLANTED_CREDENTIAL.encode() not in written
    assert REFUSAL_TOKEN.encode() not in written, "no refusal prose at all"
    # Control: the string IS in what the double returned, so the search can hit.
    assert any(PLANTED_CREDENTIAL in returned for returned in answerer.returned_prose)


# --- E22 -------------------------------------------------------------------------


def _refuse_replace(*args, **kwargs):
    raise OSError("planted: the rename failed")


def test_the_write_is_atomic(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(results_module.os, "replace", _refuse_replace)
    # No target yet: the failed write leaves no target and no temporary file.
    fresh = tmp_path / "fresh"
    fresh.mkdir()
    with pytest.raises(OSError, match="planted"):
        _run(fresh)
    assert sorted(p.name for p in fresh.iterdir()) == [SCORING_RECORD_FILE_NAME]
    # A pre-existing target is byte-unchanged, and still no temporary file remains.
    existing = tmp_path / "existing"
    existing.mkdir()
    target = existing / RESULTS_FILE_NAME
    target.write_bytes(b"previous results\n")
    with pytest.raises(OSError, match="planted"):
        _run(existing)
    assert target.read_bytes() == b"previous results\n"
    assert sorted(p.name for p in existing.iterdir()) == sorted(
        [RESULTS_FILE_NAME, SCORING_RECORD_FILE_NAME]
    )
    # Control: the unpatched write produces the target.
    monkeypatch.undo()
    clean = tmp_path / "clean"
    clean.mkdir()
    _run(clean)
    assert (clean / RESULTS_FILE_NAME).exists()


# --- E23 -------------------------------------------------------------------------


def test_run_is_closed_before_the_file_is_written(tmp_path, monkeypatch) -> None:
    header = scoring_header()
    results_path = tmp_path / RESULTS_FILE_NAME
    spy = SpyStore(tmp_path / SCORING_RECORD_FILE_NAME, results_path)
    spy.open_run(header)
    outcome, store, *_ = _run(tmp_path, store=spy)
    assert store is spy, "the instance passed in is the one closed"
    assert spy.events == ["close_run"]
    assert spy.results_existed_at_close is False, "closed BEFORE the file existed"
    assert results_path.exists()

    # On a failed write the record is complete and there is no results file, which
    # U8 reports as absent - which is true.
    (tmp_path / "failed").mkdir()
    monkeypatch.setattr(results_module.os, "replace", _refuse_replace)
    failed_store = open_scoring_store(tmp_path / "failed", header)
    with pytest.raises(OSError):
        _run(tmp_path / "failed", store=failed_store)
    assert failed_store.read().completion is not None
    assert not (tmp_path / "failed" / RESULTS_FILE_NAME).exists()


# --- E24 -------------------------------------------------------------------------

WRITE_MODES = frozenset("wax+")


def write_sites(tree: ast.AST) -> dict[str, int]:
    """Write-mode opens, `close_run` calls on the `store` name, and other stores."""
    counts = {"write_open": 0, "close_run_on_store": 0, "other_close_run": 0}
    counts["store_construction"] = 0
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        function = node.func
        name = function.id if isinstance(function, ast.Name) else ""
        attribute = function.attr if isinstance(function, ast.Attribute) else ""
        if name == "open" or attribute in ("open", "fdopen"):
            candidates = [*node.args[1:2]]
            candidates += [k.value for k in node.keywords if k.arg == "mode"]
            modes = [
                a.value
                for a in candidates
                if isinstance(a, ast.Constant) and isinstance(a.value, str)
            ]
            if any(set(mode) & WRITE_MODES for mode in modes):
                counts["write_open"] += 1
        if attribute == "close_run":
            on_store = (
                isinstance(function.value, ast.Name) and function.value.id == "store"
            )
            counts["close_run_on_store" if on_store else "other_close_run"] += 1
        if name == "RunRecordStore" or attribute == "RunRecordStore":
            counts["store_construction"] += 1
    return counts


def _total(trees) -> dict[str, int]:
    totals: dict[str, int] = {}
    for tree in trees:
        for key, value in write_sites(tree).items():
            totals[key] = totals.get(key, 0) + value
    return totals


def test_one_write_and_one_close_on_the_passed_store() -> None:
    totals = _total(tree for _, tree in parsed_unit_modules())
    assert totals == {
        "write_open": 1,
        "close_run_on_store": 1,
        "other_close_run": 0,
        "store_construction": 0,
    }
    assert write_sites(parse_source(PLANTED_SECOND_WRITE_OPEN))["write_open"] == 2
    planted = write_sites(parse_source(PLANTED_STORE_CONSTRUCTION))
    assert planted["store_construction"] == 1 and planted["other_close_run"] == 1


# --- E25 -------------------------------------------------------------------------

OUTPUT_NAMES = (RESULTS_FILE_NAME, SCORING_RECORD_FILE_NAME)
FIXTURES_DIRECTORY = "tests/refusal_evaluation/fixtures/"


def listed_files() -> list[str]:
    """Every file that is tracked, or would be by `git add -A`: not ignored."""
    completed = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        timeout=60,
        check=True,
    )
    return completed.stdout.splitlines()


def test_neither_output_file_is_tracked() -> None:
    files = listed_files()
    named = [f for f in files if Path(f).name in OUTPUT_NAMES]
    assert [f for f in named if not f.startswith(FIXTURES_DIRECTORY)] == []
    # Control: the same query finds the committed fixture, so it is not vacuous.
    assert f"{FIXTURES_DIRECTORY}{RESULTS_FILE_NAME}" in named


# --- E41 -------------------------------------------------------------------------


def _scoring_header(identifier: str) -> RunRecord:
    return RunRecord(
        run_record_identifier=identifier,
        seed=3,
        question_text="refusal-evaluation-set:v1:sha256:characterisation",
        model_identifier="anthropic.claude-test-model",
        temperature="0.7",
        command_name=CommandName.SCORING_RUN,
        expected_model_call_count=45,
        started_at="2026-09-28T00:00:00Z",
    )


def _append(store: RunRecordStore, header: RunRecord, count: int) -> None:
    for number in range(1, count + 1):
        identifier = f"{header.run_record_identifier}:governed:{number:02d}"
        store.append_iteration(
            RunIteration(
                iteration_identifier=identifier,
                run_record_identifier=header.run_record_identifier,
                harness_kind=HarnessKind.GOVERNED,
                provider_request_identifier=f"provider-{identifier}",
                answer_value="CANNOT ANSWER: not in the governed tools.",
                outcome_kind=OutcomeKind.ANSWERED,
                model_identifier=header.model_identifier,
                temperature=header.temperature,
                invocation_timestamp="2026-09-28T00:00:01Z",
                token_usage=10,
                retry_attempts=0,
                error_class=None,
                authored_query_text=None,
            ),
            header,
        )


def test_characterisation_reader_accepts_an_appended_rerun(tmp_path: Path) -> None:
    """CHARACTERISATION - EXPECTED TO CHANGE. Pins a known U2 reader gap.

    Today's U2 reader accepts a record holding an abandoned five-iteration scoring
    run followed by a 45-iteration re-run as ONE complete scoring run: the store
    appends, and the reader never matches an iteration's run identifier against
    its header or the completion's `iteration_count` against the iterations
    present. The gap is closed by U9's start-time refusal of an existing scoring
    record (`NFR4.3`, owed) and caught by U8's count check (`BR3.9`, owed). When
    U2's reader is fixed, INVERT this test: the same record must then be refused.
    """
    path = tmp_path / "refusal-evaluation-run-record.jsonl"
    abandoned = _scoring_header("run-scoring-abandoned")
    first = RunRecordStore(path)
    first.open_run(abandoned)
    _append(first, abandoned, 5)  # then a fatal failure: no completion record

    rerun = _scoring_header("run-scoring-rerun")
    second = RunRecordStore(path)  # the operator re-ran onto the same file
    second.open_run(rerun)
    _append(second, rerun, 45)
    second.close_run(
        RunCompletion(rerun.run_record_identifier, "2026-09-28T01:00Z", 45)
    )

    read = RunRecordStore(path).read()
    assert read.is_complete
    assert completed_run_invariant_errors(read) == (), "the gap: nothing is reported"
    assert len(read.iterations) == 50
    assert read.completion is not None and read.completion.iteration_count == 45
    # The mismatch the reader does not see: five iterations belong to another run.
    foreign = [
        i
        for i in read.iterations
        if i.run_record_identifier != read.header.run_record_identifier
    ]
    assert len(foreign) == 5
