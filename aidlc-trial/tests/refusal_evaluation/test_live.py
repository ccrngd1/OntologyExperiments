"""`EL1`: an opt-in LIVE scoring run over the committed set. Never in the default run.

Marked `live_model`, which the project's `addopts` excludes, so a clean clone goes
green with no credentials, no network and no spend (`NFR8.2`). Run explicitly:

    PYTHONPATH=. .venv/bin/python -m pytest tests/refusal_evaluation/test_live.py \\
        -m live_model -p no:cacheprovider

It builds the seed-3 world exactly as U6's `L1` does - the world that holds the
canonical question's cohort, not seed 42 (harnesses `F2`) - and configures the model
from the environment the same way, through U6's own helpers.

THIS IS A MEASUREMENT, NOT AN ASSERTION ABOUT THE SCORE. It asserts that the record
passes `C6`'s scoring-run invariants and that the results file has `C14`'s shape.
Whatever the governed agent does with the questions is reported, never triaged.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from meaninggate.foundations.run_record import (
    CommandName,
    RunRecord,
    RunRecordStore,
    completed_run_invariant_errors,
)

pytestmark = pytest.mark.live_model

LIVE_SEED = 3
LIVE_CLAIM_COUNT = 2000


def test_live_scoring_run_is_well_formed(tmp_path: Path) -> None:
    from meaninggate.harnesses import (
        GovernedToolHarness,
        bind_governed_terms,
        build_model_client,
    )
    from meaninggate.refusal_evaluation import (
        EVALUATION_SET,
        evaluation_set_identifier,
        render_scoring_summary,
        score_evaluation_set,
    )
    from meaninggate.refusal_evaluation.results import ENTRY_KEYS, TOP_LEVEL_KEYS
    from tests.harnesses.test_live import _configuration, _wall_clock, _world

    configuration = _configuration()
    world, _warehouse, registry, executor, traversal = _world(tmp_path, LIVE_SEED)
    header = RunRecord(
        run_record_identifier="run-live-el1",
        seed=LIVE_SEED,
        question_text=evaluation_set_identifier(),
        model_identifier=configuration.model_identifier,
        temperature=configuration.temperature,
        command_name=CommandName.SCORING_RUN,
        expected_model_call_count=len(EVALUATION_SET),
        started_at=_wall_clock(),
    )
    store = RunRecordStore(tmp_path / "refusal-evaluation-run-record.jsonl")
    store.open_run(header)
    harness = GovernedToolHarness(
        model_client=build_model_client(configuration),
        store=store,
        header=header,
        clock=_wall_clock,
        registry=registry,
        executor=executor,
        traversal=traversal,
        term_bindings=bind_governed_terms(world),
        run_count=len(EVALUATION_SET),
    )
    outcome = score_evaluation_set(
        harness=harness,
        store=store,
        header=header,
        seed=LIVE_SEED,
        claim_count=LIVE_CLAIM_COUNT,
        clock=_wall_clock,
        results_path=tmp_path / "refusal-evaluation-results.json",
        report_progress=True,
    )

    read = store.read()
    assert completed_run_invariant_errors(read) == ()
    assert len(read.iterations) == len(EVALUATION_SET)
    parsed = json.loads(outcome.results_path.read_text(encoding="utf-8"))
    assert set(parsed) == TOP_LEVEL_KEYS
    assert all(set(entry) == ENTRY_KEYS for entry in parsed["entries"])
    assert len(parsed["entries"]) == len(EVALUATION_SET)
    print(f"\nEL1 scoring record: {store.path}")
    for line in render_scoring_summary(outcome.summary):
        print(line)
