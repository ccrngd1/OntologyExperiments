"""`VL1`: a live run's three governed answers. Opt-in; never part of "delivered".

Marked `live_model`, which the project's `addopts` excludes, so the default selection
needs no model, no credentials and no spend (`NFR8.2`, `BR9.6`). Run explicitly:

    PYTHONPATH=. .venv/bin/python -B -m pytest tests/verification/test_live.py \\
        -m live_model -p no:cacheprovider

The model is configured from the environment, here only, as U6's live checks are:
`MEANINGGATE_MODEL_IDENTIFIER` (required), `MEANINGGATE_MODEL_REGION` (default
us-east-1) and `MEANINGGATE_MODEL_TEMPERATURE` (default 0.7).

IT ASSERTS NOTHING ABOUT THE UNGOVERNED DISTRIBUTION OR THE THESIS OUTCOME. Those are
measurements, reported, never triaged as defects (`VC-5`).
"""

from __future__ import annotations

import datetime
import os
from pathlib import Path

import pytest

from meaninggate.foundations.model_client import ModelInvocationConfiguration
from meaninggate.foundations.run_record import (
    CommandName,
    RunCompletion,
    RunRecord,
    RunRecordStore,
    completed_run_invariant_errors,
)
from meaninggate.verification.provenance import ClaimSetSignature
from meaninggate.verification.record_integrity import record_integrity_findings

pytestmark = pytest.mark.live_model

LIVE_SEED = 3  # binds exactly one governed cohort and policy
LIVE_CLAIM_COUNT = 2000
GOVERNED_RUN_COUNT = 3


def _configuration() -> ModelInvocationConfiguration:
    model = os.environ.get("MEANINGGATE_MODEL_IDENTIFIER")
    if not model:
        pytest.fail("set MEANINGGATE_MODEL_IDENTIFIER to run the live check")
    return ModelInvocationConfiguration(
        configuration_identifier="cfg-live-verification",
        model_identifier=model,
        temperature=os.environ.get("MEANINGGATE_MODEL_TEMPERATURE", "0.7"),
        region=os.environ.get("MEANINGGATE_MODEL_REGION", "us-east-1"),
        max_tokens=2048,
    )


def _wall_clock() -> str:
    """The injected clock, read here by the caller and never inside the harness."""
    return datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def test_live_governed_answers_agree_and_their_record_is_complete(
    tmp_path: Path,
) -> None:
    """VL1 (`BR2.7`, `NFR2.5`): three live answers, one record, one signature."""
    from meaninggate.harnesses import (
        CANONICAL_QUESTION,
        GovernedToolHarness,
        bind_governed_terms,
        build_model_client,
    )
    from meaninggate.ontology.materialise import materialise
    from meaninggate.ontology.traversal import SemanticGraphTraversal
    from meaninggate.semantic_layer.executor import MetricQueryExecutor
    from meaninggate.semantic_layer.registry import MetricDefinitionRegistry
    from meaninggate.synthetic_data.generator import SyntheticWorldGenerator
    from meaninggate.synthetic_data.records import GenerationRequest
    from meaninggate.synthetic_data.warehouse import ClaimWarehouse

    configuration = _configuration()
    world, _ = SyntheticWorldGenerator().generate(
        GenerationRequest(seed=LIVE_SEED, claim_count=LIVE_CLAIM_COUNT)
    )
    warehouse = ClaimWarehouse(tmp_path / "warehouse.duckdb")
    warehouse.load(world)
    graph = materialise(world)
    registry = MetricDefinitionRegistry()
    header = RunRecord(
        run_record_identifier="run-live-vl1",
        seed=LIVE_SEED,
        question_text=CANONICAL_QUESTION,
        model_identifier=configuration.model_identifier,
        temperature=configuration.temperature,
        command_name=CommandName.SCORING_RUN,
        expected_model_call_count=GOVERNED_RUN_COUNT,
        started_at=_wall_clock(),
    )
    store = RunRecordStore(tmp_path / "run-record.jsonl")
    store.open_run(header)
    answers = GovernedToolHarness(
        model_client=build_model_client(configuration),
        store=store,
        header=header,
        clock=_wall_clock,
        registry=registry,
        executor=MetricQueryExecutor(
            warehouse=warehouse.open_governed_connection(),
            graph=graph,
            registry=registry,
        ),
        traversal=SemanticGraphTraversal(graph),
        term_bindings=bind_governed_terms(world),
        run_count=GOVERNED_RUN_COUNT,
    ).run()
    read = store.read()
    store.close_run(
        RunCompletion(header.run_record_identifier, _wall_clock(), len(read.iterations))
    )

    read = store.read()
    # BR5.2 and BR5.3 only: U2's completed-run invariants are for a 23-call full run
    # or a 45-55 call scoring run, and this record deliberately holds three calls.
    u2_invariants = set(completed_run_invariant_errors(read))
    ownership_and_completion = [
        problem
        for problem in record_integrity_findings(read)
        if problem not in u2_invariants
    ]
    assert ownership_and_completion == []
    assert len(answers) == GOVERNED_RUN_COUNT
    signatures = {ClaimSetSignature.of_answer(answer) for answer in answers}
    assert len(signatures) == 1
