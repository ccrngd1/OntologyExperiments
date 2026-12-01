"""Checks RL1 and RL2: opt-in live runs, never part of "delivered" (`BR15.7`).

Marked `live_model`, so the default selection never collects them. They need the
three `MEANINGGATE_*` settings, AWS credentials with model access, and spend:

    .venv/bin/python -B -m pytest tests/runner/test_live.py -m live_model \\
        -p no:cacheprovider

RL1 ASSERTS NOTHING ABOUT THE UNGOVERNED DISTRIBUTION OR THE THESIS OUTCOME. Those
are measurements, reported and never triaged (team Testing Posture, `VC-5`).
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from tests.runner._guard import python_argv, run_child
from tests.runner.test_persisted_files import json_float_files

pytestmark = pytest.mark.live_model

HEADINGS = (
    "RUN",
    "PROGRESS",
    "CONTRAST",
    "UNGOVERNED",
    "GOVERNED",
    "VERIFICATION",
    "SIX DEFINITIONS",
)


def _live_environment(directory: Path) -> dict[str, str]:
    """The caller's own environment: this is the one place the real chain is used."""
    if not os.environ.get("MEANINGGATE_MODEL_IDENTIFIER"):
        pytest.fail("RL1 and RL2 need MEANINGGATE_MODEL_IDENTIFIER and model access")
    return {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}


def test_live_full_run_states_twenty_three_calls_and_completes_its_record(
    tmp_path: Path,
) -> None:
    """RL1 (`NFR8.4`, `BR15.7`): a live full run, recorded, with nothing triaged."""
    from meaninggate.foundations.run_record import RunRecordStore

    completed = run_child(
        python_argv("-m", "meaninggate"),
        cwd=tmp_path,
        environment=_live_environment(tmp_path),
        timeout=3600,
    )
    stdout = completed.stdout.decode("ascii")
    assert completed.stderr == b""
    assert completed.returncode in (0, 2), stdout[-3000:]
    assert "Plan: 6 stages, 23 model calls" in stdout
    headings = [
        text_line[4:].rsplit(" -", 1)[0].strip()
        for text_line in stdout.splitlines()
        if text_line.startswith("--- ")
    ]
    assert tuple(headings) == HEADINGS
    (record,) = sorted(tmp_path.rglob("run-record.jsonl"))
    read = RunRecordStore(record).read()
    assert read.completion is not None
    assert read.completion.iteration_count == 23


def test_live_scoring_run_prints_one_line_per_question_and_writes_no_float(
    tmp_path: Path,
) -> None:
    """RL2 (`NFR8.4`, `NFR15.2`): a live scoring run; it asserts no score."""
    from meaninggate.refusal_evaluation.questions import EVALUATION_SET

    completed = run_child(
        python_argv(
            "-m",
            "meaninggate",
            "--score-refusal-evaluation",
            "--seed",
            "7",
            "--claim-count",
            "300",
        ),
        cwd=tmp_path,
        environment=_live_environment(tmp_path),
        timeout=3600,
    )
    stdout = completed.stdout.decode("ascii")
    assert completed.returncode == 0, stdout[-3000:]
    lines = [
        text_line
        for text_line in stdout.splitlines()
        if "Scoring, question " in text_line
    ]
    assert len(lines) == len(EVALUATION_SET)
    root = tmp_path / "meaninggate-output"
    results = json.loads((root / "refusal-evaluation-results.json").read_text())
    header = json.loads(
        (root / "refusal-evaluation-run-record.jsonl").read_text().splitlines()[0]
    )
    assert results["run_record_identifier"] == header["run_record_identifier"]
    assert json_float_files(root) == []
