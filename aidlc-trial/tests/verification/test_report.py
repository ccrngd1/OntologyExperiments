"""Checks V46, V51, V64-V70 and V83: the report handed to U9 (`SD7`, `SD14`).

V64-V66 were written before `catalogue.py` and `report.py`, because `C15`'s amended
shape already existed. The module fixture below - the one real model-free `W2` on a
300-claim world - is shared by V46, V51, V67 and V83, so the budget counts one build.
"""

from __future__ import annotations

import contextlib
import io
import socket
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from meaninggate.foundations.output_vocabulary import CheckState
from meaninggate.foundations.run_record import CommandName
from meaninggate.synthetic_data.parameters import GeneratorParameters
from meaninggate.synthetic_data.records import ViolationShape
from meaninggate.verification.catalogue import (
    ALLOWED_STATES,
    CARRIES_A_VERDICT,
    FULL_RUN_ROWS,
    MODEL_FREE_ROWS,
    CheckIdentifier,
    ThesisOutcome,
    emitted_rows,
)
from meaninggate.verification.reference_shape import (
    CALIBRATED_CLAIM_COUNT,
    shape_finding,
)
from meaninggate.verification.report import (
    CheckResult,
    CheckResultRefused,
    Finding,
    VerificationReport,
    settle,
)
from meaninggate.verification.request import VerificationRequest
from meaninggate.verification.verifier import (
    verify_full_run,
    verify_model_free,
)
from tests.verification._support import (
    GOVERNED_SEED,
    answer_from,
    build_claim_path_world,
    correct_stub_gate,
    planted_row,
    planted_rows,
    records_at_rates,
    stub_full_run_request,
    stub_gate_worlds,
)

# A distribution stand-in for report-shape checks that do not read it. The report
# asserts only its presence here; the observation's own invariants are distribution
# checks (V58-V62).
PRESENT_DISTRIBUTION = SimpleNamespace(observation_identifier="planted")


def _full_report(rows: tuple[CheckResult, ...]) -> VerificationReport:
    return VerificationReport(
        checks=rows,
        distribution=PRESENT_DISTRIBUTION,  # type: ignore[arg-type]
        thesis_outcome=ThesisOutcome.NOT_DEMONSTRATED,
    )


def test_failed_count_counts_fail_only() -> None:
    """V64 (`BR11.3`): `REPORTED` and `SKIPPED` never count.

    Control: adding two `FAIL` rows gives 2.
    """
    rows = planted_rows()
    states = {row.state for row in rows}
    assert CheckState.REPORTED in states and CheckState.PASS in states
    skipped = tuple(
        replace(row, state=CheckState.SKIPPED, expected="", observed="")
        if row.check_identifier is CheckIdentifier.SIX_DEFINITIONS_KEEP_REFERENCE_SHAPE
        else row
        for row in rows
    )
    assert CheckState.SKIPPED in {row.state for row in skipped}
    assert _full_report(skipped).failed_count == 0

    failing = {
        CheckIdentifier.GOVERNED_ANSWER_MATCHES_GROUND_TRUTH_MANIFEST,
        CheckIdentifier.VALIDATION_GATE_ACCEPTS_CLEAN_DATA,
    }
    two_fail = tuple(
        replace(row, state=CheckState.FAIL) if row.check_identifier in failing else row
        for row in skipped
    )
    assert _full_report(two_fail).failed_count == 2


@pytest.mark.parametrize(
    "defect",
    [
        "no_details",
        "detail_begins_with_pass",
        "detail_begins_with_fail_after_spaces",
        "non_ascii",
        "embedded_newline",
        "empty_expected_on_a_verdict_row",
    ],
)
def test_malformed_rows_are_refused_at_construction(defect: str) -> None:
    """V65 (`BR11.2`, `NFR4.6`, `NFR14.1`): a malformed row cannot be built.

    The well-formed row is the control: it constructs.
    """
    row = planted_row(
        CheckIdentifier.SIX_DEFINITIONS_MATCH_GROUND_TRUTH_MANIFEST_EXACTLY
    )
    assert row.details
    changes: dict[str, dict[str, object]] = {
        "no_details": {"details": ()},
        "detail_begins_with_pass": {"details": ("PASS the figures agreed",)},
        "detail_begins_with_fail_after_spaces": {"details": ("  FAIL here",)},
        "non_ascii": {"details": ("café detail",)},
        "embedded_newline": {"details": ("one\ntwo",)},
        "empty_expected_on_a_verdict_row": {"expected": ""},
    }
    with pytest.raises(CheckResultRefused):
        replace(row, **changes[defect])  # type: ignore[arg-type]


def test_each_row_accepts_only_its_allowed_states() -> None:
    """V66 (`BR11.1`, `NFR4.7`): `settle` takes every state from the vocabulary.

    `settle` on the distribution row gives `REPORTED`. Controls: a `PASS` on the
    distribution row is refused, and so is a `REPORTED` on a verdict row.
    """
    distribution = CheckIdentifier.UNGOVERNED_DISTRIBUTION_AGAINST_THESIS_EXPECTATION
    settled = settle(
        distribution,
        Finding(
            expected=">=5 distinct, >=5pp spread",
            observed="5 distinct, 6.0pp spread",
            details=("statistics computed over 20 of 20",),
        ),
    )
    assert settled.state is CheckState.REPORTED
    assert not CARRIES_A_VERDICT[distribution]

    with pytest.raises(CheckResultRefused):
        replace(settled, state=CheckState.PASS)
    verdict_row = planted_row(CheckIdentifier.VALIDATION_GATE_ACCEPTS_CLEAN_DATA)
    with pytest.raises(CheckResultRefused):
        replace(verdict_row, state=CheckState.REPORTED)

    reported_rows = [
        i for i in CheckIdentifier if CheckState.REPORTED in ALLOWED_STATES[i]
    ]
    assert len(reported_rows) == 2
    assert sum(CheckState.FAIL in ALLOWED_STATES[i] for i in CheckIdentifier) == 12
    assert len(FULL_RUN_ROWS) == 11


# --- the one real verification, and the checks that read it ---------------------------


class _RefusedSocket(socket.socket):
    def __init__(self, *args, **kwargs):
        raise OSError("V67: network access is refused in this verification")


def _refuse_client(*args, **kwargs):
    raise RuntimeError("V67: a model client was constructed on the model-free path")


@pytest.fixture(scope="module")
def model_free_verification(tmp_path_factory):
    """V67's one real `W2`: a 300-claim world, progress on, streams redirected."""
    import boto3
    import boto3.session

    directory = tmp_path_factory.mktemp("model-free")
    world = build_claim_path_world(GOVERNED_SEED, manifest_directory=directory)
    assert world.manifest_path is not None
    request = VerificationRequest(
        command_name=CommandName.MODEL_FREE,
        manifest_path=world.manifest_path,
        generation_request=world.generation_request,
        governed_claim_path=world.handles,
        run_record_path=None,
        governed_answers=(),
        gate_fixture_seed=GOVERNED_SEED,
        scoring_results_path=directory / "refusal-evaluation-results.json",
        scoring_record_path=directory / "refusal-evaluation-run-record.jsonl",
    )
    stdout, stderr = io.StringIO(), io.StringIO()
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(socket, "socket", _RefusedSocket)
        patch.setattr(boto3, "client", _refuse_client)
        patch.setattr(boto3.session.Session, "client", _refuse_client)
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            report = verify_model_free(request, report_progress=True)
    world.connection.close()
    return report, stdout.getvalue(), stderr.getvalue()


def _row(report, identifier):
    return next(r for r in report.checks if r.check_identifier is identifier)


def test_model_free_verification_on_a_small_world(model_free_verification) -> None:
    """V67 (`BR11.4`, `NFR8.4`): the one real model-free verification.

    Sockets refused and client construction patched to raise. The emitted rows are
    the model-free tuple, 11 in catalogue order, and no comparing row fails.
    """
    report, _, _ = model_free_verification
    identifiers = tuple(row.check_identifier for row in report.checks)
    assert identifiers == MODEL_FREE_ROWS
    assert len(identifiers) == 11
    assert report.thesis_outcome is ThesisOutcome.NOT_EVALUATED
    assert report.distribution is None
    assert report.failed_count == 0, [
        (r.check_identifier.value, r.details)
        for r in report.checks
        if r.state.value == "FAIL"
    ]
    for identifier in (
        CheckIdentifier.GOVERNED_CLAIM_PATH_MATCHES_GROUND_TRUTH_MANIFEST,
        CheckIdentifier.SIX_DEFINITIONS_MATCH_GROUND_TRUTH_MANIFEST_EXACTLY,
    ):
        first = _row(report, identifier).details[0]
        assert " vs ground-truth manifest (U3" in first and "U5 records" in first


def test_real_gate_rejects_each_shape_alone_and_accepts_clean_data(
    model_free_verification,
) -> None:
    """V46 (`BR3.1`, `BR3.2`): U4's real gate, read from V67's report. V47 controls."""
    report, _, _ = model_free_verification
    rejects = _row(
        report, CheckIdentifier.VALIDATION_GATE_REJECTS_EACH_SEEDED_VIOLATION
    )
    assert rejects.state is CheckState.PASS
    for shape in ViolationShape:
        assert any(
            line.startswith(f"{shape.value}: non_conformant, naming {shape.value} ")
            and "rejected alone" in line
            for line in rejects.details
        ), shape
    accepts = _row(report, CheckIdentifier.VALIDATION_GATE_ACCEPTS_CLEAN_DATA)
    assert accepts.state is CheckState.PASS


def test_shape_row_applies_only_at_the_calibrated_size(model_free_verification) -> None:
    """V51 (`BR4.4`, `NFR5.4`): SKIPPED at 300 claims, naming 20,000.

    The six-definition row is still evaluated. Drift guard: the calibrated size is
    U3's default; control: it fails against a parameters object of 4,000 claims.
    """
    report, _, _ = model_free_verification
    shape = _row(report, CheckIdentifier.SIX_DEFINITIONS_KEEP_REFERENCE_SHAPE)
    assert shape.state is CheckState.SKIPPED
    assert "20,000" in shape.details[0]
    exact = _row(
        report, CheckIdentifier.SIX_DEFINITIONS_MATCH_GROUND_TRUTH_MANIFEST_EXACTLY
    )
    assert exact.state is CheckState.PASS
    assert CALIBRATED_CLAIM_COUNT == GeneratorParameters().claim_count
    assert CALIBRATED_CLAIM_COUNT != GeneratorParameters(claim_count=4000).claim_count


def test_progress_goes_to_stderr_and_is_off_by_default(
    model_free_verification, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """V83 (`NFR15.1`): one `[verify]` line per row on stderr; the gate's on stdout.

    The two streams are asserted separately, so the gate's lines are never credited to
    this unit. Off: a stub-driven run leaves both streams empty, and a spy gate
    receives `report_progress=False`.
    """
    report, stdout, stderr = model_free_verification
    lines = stderr.splitlines()
    assert lines == [f"[verify] {row.check_identifier.value}" for row in report.checks]
    assert all(line.isascii() and len(line) <= 80 for line in lines)
    assert "[gate]" in stdout and "[verify]" not in stdout
    assert "[gate]" not in stderr

    worlds = stub_gate_worlds()
    gate = correct_stub_gate(worlds)
    received: list[bool] = []

    def spy(progress: bool):
        received.append(progress)
        return gate

    capsys.readouterr()
    verify_full_run(
        stub_full_run_request(tmp_path),
        gate_factory=spy,
        gate_worlds_builder=lambda seed: worlds,
    )
    silent = capsys.readouterr()
    assert silent.out == "" and silent.err == ""
    assert received == [False]


def _stub_answers(tmp_path: Path):
    from meaninggate.verification.claim_path import evaluate_claim_path
    from tests.verification._support import stub_claim_path_handles

    evaluation = evaluate_claim_path(stub_claim_path_handles())
    fields = evaluation.field_provenances
    provenances = [
        (
            p.metric_version,
            p.graph_path_identifier,
            p.policy_citation_identifier,
            p.lineage_identifier,
        )
        for p in (
            fields["governed_denial_rate"],
            fields["dollars_at_risk"],
            fields["root_cause_relation"],
        )
    ]
    return [answer_from(f"run-full-1:governed:0{n}", provenances) for n in (1, 2, 3)]


def test_full_run_assembly_and_report_invariants(tmp_path: Path) -> None:
    """V68 (`BR11.4`): the full-run rows in catalogue order, and never twice.

    Controls: a VALIDATION_ERROR stub inserts `validation_gate_could_not_run`, giving
    12 rows; a report built with `not_evaluated` on a full run, or with a distribution
    on a model-free run, is refused.
    """
    request = stub_full_run_request(tmp_path, _stub_answers(tmp_path))
    worlds = stub_gate_worlds()
    report = verify_full_run(
        request,
        gate_factory=lambda progress: correct_stub_gate(worlds),
        gate_worlds_builder=lambda seed: worlds,
    )
    identifiers = tuple(row.check_identifier for row in report.checks)
    assert identifiers == FULL_RUN_ROWS
    assert len(set(identifiers)) == len(identifiers) == 11
    assert report.distribution is not None
    assert report.thesis_outcome is ThesisOutcome.NOT_DEMONSTRATED

    errored = verify_full_run(
        request,
        gate_factory=lambda progress: correct_stub_gate(worlds, error_on_first=True),
        gate_worlds_builder=lambda seed: worlds,
    )
    errored_ids = tuple(row.check_identifier for row in errored.checks)
    assert errored_ids == emitted_rows(FULL_RUN_ROWS, gate_could_not_run=True)
    assert len(errored_ids) == 12

    with pytest.raises(CheckResultRefused):
        VerificationReport(
            report.checks, report.distribution, ThesisOutcome.NOT_EVALUATED
        )
    model_free_rows = planted_rows(model_free=True)
    with pytest.raises(CheckResultRefused):
        VerificationReport(
            model_free_rows, report.distribution, ThesisOutcome.NOT_EVALUATED
        )
    assert VerificationReport(model_free_rows, None, ThesisOutcome.NOT_EVALUATED)


def test_no_prose_or_credential_reaches_a_row(tmp_path: Path) -> None:
    """V69 (`NFR12.2`): an ungoverned answer's prose reaches no row string.

    The credential-shaped string is assembled at run time, so no source file carries
    it; it is present in the planted record, so the search is not vacuous.
    """
    credential = "AK" + "IA" + "Z" * 16
    request = stub_full_run_request(
        tmp_path, _stub_answers(tmp_path), ungoverned_answer=f"Key {credential}: 28.7%."
    )
    assert request.run_record_path is not None
    assert credential in request.run_record_path.read_text(encoding="utf-8")
    worlds = stub_gate_worlds()
    report = verify_full_run(
        request,
        gate_factory=lambda progress: correct_stub_gate(worlds),
        gate_worlds_builder=lambda seed: worlds,
    )
    for row in report.checks:
        for text in (row.name, row.expected, row.observed, *row.details):
            assert credential not in text and "Key " not in text, row.check_identifier


def test_figures_are_formatted_in_the_report() -> None:
    """V70 (`NFR14.2`, `NFR5.3`): figures reach detail lines already formatted.

    The spread at two places, half-even, and rates from their `Decimal`. Control: a
    detail built from the float form differs.
    """
    from tests.verification._support import planted_ratio_record

    records = tuple(
        planted_ratio_record("first_pass_line_denial_rate", 12_801, 100_000)
        if r.metric_name.value == "first_pass_line_denial_rate"
        else r
        for r in records_at_rates((257, 228, 203, 158, 128, 76))
    )
    finding = shape_finding(records, world_claim_count=CALIBRATED_CLAIM_COUNT)
    row = settle(CheckIdentifier.SIX_DEFINITIONS_KEEP_REFERENCE_SHAPE, finding)
    governed = next(
        d for d in row.details if d.startswith("first_pass_line_denial_rate")
    )
    assert governed.startswith("first_pass_line_denial_rate: 12.80% within")
    assert "spread 3.38x within [2.87, 4.05]" in row.details
    from_float = f"{100 * 12_801 / 100_000}%"
    assert from_float == "12.801%"
    assert from_float not in governed
    assert f"{25.7 / 7.6}x" not in " ".join(row.details)
