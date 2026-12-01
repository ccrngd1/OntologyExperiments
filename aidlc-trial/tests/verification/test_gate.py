"""Check V47: each gate row can fail, with a stub gate (`BR3.3`, `BR3.4`).

`gate_checks` takes the gate and the four worlds as parameters, so these stubs need
no real world. The real gate's two directions are V46, read from V67's report.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from meaninggate.foundations.output_vocabulary import CheckState
from meaninggate.ontology.terms import OutcomeKind
from meaninggate.synthetic_data.records import ViolationShape
from meaninggate.verification.catalogue import CheckIdentifier
from meaninggate.verification.gate_checks import (
    VALIDATION_ERROR_SENTENCE,
    GateFixtureWorlds,
    gate_findings,
)
from meaninggate.verification.report import settle
from tests.verification._support import StubGate, StubOutcome

REPO_ROOT = Path(__file__).resolve().parents[2]
GATE_CHECKS = REPO_ROOT / "meaninggate" / "verification" / "gate_checks.py"


def _worlds() -> GateFixtureWorlds:
    return GateFixtureWorlds(
        clean=object(),
        single_shape=tuple((shape, object()) for shape in ViolationShape),
    )


def _gate(worlds: GateFixtureWorlds, case: str) -> StubGate:
    outcomes: dict[int, StubOutcome] = {}
    for shape, graph in worlds.single_shape:
        outcomes[id(graph)] = StubOutcome(OutcomeKind.NON_CONFORMANT, (shape.value,))
    outcomes[id(worlds.clean)] = StubOutcome(OutcomeKind.CONFORMANT)
    first = worlds.single_shape[0][1]
    if case == "always_conformant":
        outcomes = {key: StubOutcome(OutcomeKind.CONFORMANT) for key in outcomes}
    elif case == "wrong_shape":
        outcomes[id(first)] = StubOutcome(
            OutcomeKind.NON_CONFORMANT, (worlds.single_shape[1][0].value,)
        )
    elif case == "extra_shape":
        # Review finding R-2. The gate names its own shape AND a second one. Without
        # this case the exact-match test could be weakened to a membership test with
        # the suite still green, and a gate that over-reports would read as correct.
        outcomes[id(first)] = StubOutcome(
            OutcomeKind.NON_CONFORMANT,
            (worlds.single_shape[0][0].value, worlds.single_shape[1][0].value),
        )
    elif case == "rejects_clean":
        outcomes[id(worlds.clean)] = StubOutcome(
            OutcomeKind.NON_CONFORMANT, ("denied_line_without_reason_code",)
        )
    elif case == "validation_error":
        outcomes[id(first)] = StubOutcome(
            OutcomeKind.VALIDATION_ERROR, error_cause="ParserError: planted shapes"
        )
    gate = StubGate(outcomes)
    if case == "raises":
        gate.raises = RuntimeError("the planted gate raised")
    return gate


def _states(worlds: GateFixtureWorlds, gate: StubGate) -> dict[CheckIdentifier, object]:
    return {
        identifier: settle(identifier, finding)
        for identifier, finding in gate_findings(gate, worlds)
    }


REJECTS = CheckIdentifier.VALIDATION_GATE_REJECTS_EACH_SEEDED_VIOLATION
ACCEPTS = CheckIdentifier.VALIDATION_GATE_ACCEPTS_CLEAN_DATA
COULD_NOT_RUN = CheckIdentifier.VALIDATION_GATE_COULD_NOT_RUN


@pytest.mark.parametrize(
    "case",
    [
        "always_conformant",
        "wrong_shape",
        "extra_shape",
        "rejects_clean",
        "validation_error",
        "raises",
    ],
)
def test_each_gate_row_can_fail_with_a_stub_gate(case: str) -> None:
    """V47: the control for V46. Each case is one row's registered control.

    Also by AST: `gate_checks.py` branches on `outcome_kind` only, with no
    `isinstance` and no `try` anywhere.
    """
    tree = ast.parse(GATE_CHECKS.read_text(encoding="utf-8"))
    called = {
        node.func.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }
    assert "isinstance" not in called and "type" not in called
    assert not any(isinstance(node, ast.Try) for node in ast.walk(tree))

    worlds = _worlds()
    correct = _states(worlds, _gate(worlds, "correct"))
    assert {i: r.state for i, r in correct.items()} == {
        REJECTS: CheckState.PASS,
        ACCEPTS: CheckState.PASS,
    }
    gate = _gate(worlds, case)
    if case == "raises":
        with pytest.raises(RuntimeError, match="the planted gate raised"):
            gate_findings(gate, worlds)
        return
    rows = _states(worlds, gate)
    states = {identifier: row.state for identifier, row in rows.items()}
    if case in {"always_conformant", "wrong_shape", "extra_shape"}:
        assert states == {REJECTS: CheckState.FAIL, ACCEPTS: CheckState.PASS}
    elif case == "rejects_clean":
        assert states == {REJECTS: CheckState.PASS, ACCEPTS: CheckState.FAIL}
    else:
        assert states == {
            COULD_NOT_RUN: CheckState.FAIL,
            REJECTS: CheckState.SKIPPED,
            ACCEPTS: CheckState.SKIPPED,
        }
        assert VALIDATION_ERROR_SENTENCE in rows[COULD_NOT_RUN].details
        assert any(
            "ParserError: planted shapes" in d for d in rows[COULD_NOT_RUN].details
        )
        assert len(gate.calls) == 4
