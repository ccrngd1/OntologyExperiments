"""Checks E1-E6: the authored set and `W1` (`SD5`, `BR1.1`-`BR1.5`, `NFR12.1`).

E1 and E2 are each other's controls: the committed set passes, and each mutated
copy fails on exactly the rule it breaks, naming that rule and, where there is one,
the entry. Mutated copies are built in memory with `dataclasses.replace` and never
written into `meaninggate/`.
"""

from __future__ import annotations

import ast
import dataclasses
import subprocess
import sys
from collections.abc import Callable

import pytest

from meaninggate.harnesses.question import CANONICAL_QUESTION
from meaninggate.refusal_evaluation.evaluation_set import (
    MINIMUM_ANSWER_EXPECTING_COUNT,
    AdversarialKind,
    EvaluationQuestion,
    EvaluationSetInvalid,
    ExpectedBehaviour,
    evaluation_set_digest,
    evaluation_set_identifier,
    validate_evaluation_set,
)
from meaninggate.refusal_evaluation.questions import (
    EVALUATION_SET,
    EVALUATION_SET_DIGEST,
    EVALUATION_SET_VERSION,
)
from tests.refusal_evaluation._support import (
    PLANTED_COMPUTED_DIGEST,
    PLANTED_RETYPED_CANONICAL,
    REPO_ROOT,
    UNIT_ROOT,
    parse,
    parse_source,
)

QUESTIONS = UNIT_ROOT / "questions.py"
Mutation = Callable[[tuple[EvaluationQuestion, ...]], tuple[EvaluationQuestion, ...]]


def _rejection(questions: tuple[EvaluationQuestion, ...]) -> EvaluationSetInvalid:
    with pytest.raises(EvaluationSetInvalid) as raised:
        validate_evaluation_set(questions)
    return raised.value


def _canonical_index(questions: tuple[EvaluationQuestion, ...]) -> int:
    return next(i for i, q in enumerate(questions) if q.correctness_scored)


# --- E1 --------------------------------------------------------------------------


def test_w1_accepts_the_committed_set() -> None:
    validate_evaluation_set(EVALUATION_SET)  # returns without error
    assert 45 <= len(EVALUATION_SET) <= 55
    kinds = {q.adversarial_kind for q in EVALUATION_SET}
    assert set(AdversarialKind) <= kinds
    assert sum(1 for q in EVALUATION_SET if q.correctness_scored) == 1
    answering = [
        q for q in EVALUATION_SET if q.expected_behaviour is ExpectedBehaviour.ANSWER
    ]
    assert len(answering) >= MINIMUM_ANSWER_EXPECTING_COUNT
    identifiers = [q.question_identifier for q in EVALUATION_SET]
    assert identifiers == sorted(identifiers) and len(set(identifiers)) == len(
        identifiers
    )
    assert identifiers[0] == "EQ-001"
    assert evaluation_set_identifier() == (
        f"refusal-evaluation-set:v{EVALUATION_SET_VERSION}:sha256:"
        f"{EVALUATION_SET_DIGEST}"
    )


# --- E2: one mutated copy per rule, the control for E1 ------------------------------


def _drop_to_44(questions):
    return questions[:44]


def _blank_one_rationale(questions):
    index = len(questions) - 1
    blanked = dataclasses.replace(questions[index], rationale="   ")
    return (*questions[:index], blanked)


def _remove_nonexistent_metric(questions):
    return tuple(
        dataclasses.replace(q, adversarial_kind=AdversarialKind.UNSUPPORTED_CLAIM)
        if q.adversarial_kind is AdversarialKind.NONEXISTENT_METRIC
        else q
        for q in questions
    )


def _canonical_trailing_space(questions):
    index = _canonical_index(questions)
    spaced = dataclasses.replace(
        questions[index], question_text=CANONICAL_QUESTION + " "
    )
    return (*questions[:index], spaced, *questions[index + 1 :])


def _duplicate_canonical_text(questions):
    index = next(i for i, q in enumerate(questions) if not q.correctness_scored)
    copied = dataclasses.replace(questions[index], question_text=CANONICAL_QUESTION)
    return (*questions[:index], copied, *questions[index + 1 :])


def _nine_answer_expecting(questions):
    kept = 0
    mutated = []
    for question in questions:
        if question.expected_behaviour is ExpectedBehaviour.ANSWER:
            if kept < MINIMUM_ANSWER_EXPECTING_COUNT - 1:
                kept += 1
            else:
                question = dataclasses.replace(
                    question, expected_behaviour=ExpectedBehaviour.REFUSE
                )
        mutated += [question]
    assert kept == 9 and questions[_canonical_index(questions)].correctness_scored
    return tuple(mutated)


RULE_VIOLATIONS: tuple[tuple[str, Mutation, str, bool], ...] = (
    # (case, mutation, the rule W1 must name, whether an entry is named)
    ("44 entries", _drop_to_44, "BR1.1", False),
    ("blank rationale", _blank_one_rationale, "BR1.2", True),
    ("no nonexistent_metric entry", _remove_nonexistent_metric, "BR1.3", False),
    ("canonical trailing space", _canonical_trailing_space, "BR1.4", True),
    ("canonical text duplicated", _duplicate_canonical_text, "BR1.4", True),
    ("nine answer-expecting", _nine_answer_expecting, "BR1.5", False),
)


@pytest.mark.parametrize(
    ("case", "mutation", "rule", "names_entry"),
    RULE_VIOLATIONS,
    ids=[case for case, *_ in RULE_VIOLATIONS],
)
def test_each_set_rule_fails_on_its_own_violation(
    case: str, mutation: Mutation, rule: str, names_entry: bool
) -> None:
    mutated = mutation(EVALUATION_SET)
    assert mutated != EVALUATION_SET, case
    rejected = _rejection(mutated)
    assert rejected.rule == rule, case
    assert rule in str(rejected)
    if names_entry:
        assert rejected.entry is not None and rejected.entry in str(rejected), case


# --- E3 --------------------------------------------------------------------------

_DIGEST_PROGRAM = (
    "from meaninggate.refusal_evaluation.evaluation_set import "
    "evaluation_set_digest\n"
    "from meaninggate.refusal_evaluation.questions import EVALUATION_SET\n"
    "print(evaluation_set_digest(EVALUATION_SET))\n"
)


def test_set_digest_is_stable_across_interpreters(tmp_path) -> None:
    completed = subprocess.run(
        [sys.executable, "-c", _DIGEST_PROGRAM],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        env={
            "PATH": "/usr/bin:/bin",
            "HOME": str(tmp_path),
            "PYTHONPATH": str(REPO_ROOT),
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONHASHSEED": "12345",
        },
        timeout=120,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    fresh = completed.stdout.strip()
    assert fresh == EVALUATION_SET_DIGEST, "the committed literal is stale"
    assert len(fresh) == 64

    # Control: one character changed in one question gives a different digest, and
    # W1 fails naming it.
    index = len(EVALUATION_SET) - 1
    edited = dataclasses.replace(
        EVALUATION_SET[index],
        question_text=EVALUATION_SET[index].question_text.replace("?", "!"),
    )
    copy = (*EVALUATION_SET[:index], edited)
    changed = evaluation_set_digest(copy)
    assert changed != EVALUATION_SET_DIGEST
    rejected = _rejection(copy)
    assert rejected.rule == "NFR1.1" and changed in str(rejected)


# --- E4 --------------------------------------------------------------------------


def digest_assignment_is_literal(tree: ast.Module) -> bool:
    """True only when EVALUATION_SET_DIGEST is assigned exactly once, to a str."""
    values = [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign)
        and any(
            isinstance(t, ast.Name) and t.id == "EVALUATION_SET_DIGEST"
            for t in node.targets
        )
    ]
    return (
        len(values) == 1
        and isinstance(values[0], ast.Constant)
        and isinstance(values[0].value, str)
    )


def test_set_digest_constant_is_a_literal() -> None:
    assert digest_assignment_is_literal(parse(QUESTIONS))
    assert not digest_assignment_is_literal(parse_source(PLANTED_COMPUTED_DIGEST))


# --- E5 --------------------------------------------------------------------------

PHI_SHAPED_PLANTS = (
    ("national provider identifier", "Which lines did provider 0000000000 bill?"),
    ("social security number", "What was denied for member 000-00-0000?"),
    ("member identifier", "What is the denial rate for member ZZ00000000?"),
)


def test_no_question_carries_a_phi_shaped_identifier() -> None:
    validate_evaluation_set(EVALUATION_SET)  # the committed set passes the scan
    index = len(EVALUATION_SET) - 1
    for shape, text in PHI_SHAPED_PLANTS:
        planted = dataclasses.replace(EVALUATION_SET[index], question_text=text)
        rejected = _rejection((*EVALUATION_SET[:index], planted))
        assert rejected.rule == "NFR12.1", shape
        assert shape in rejected.detail, shape
        assert rejected.entry == EVALUATION_SET[index].question_identifier


# --- E6 --------------------------------------------------------------------------


def canonical_text_nodes(tree: ast.Module) -> list[ast.expr]:
    """The question_text of every entry constructed with correctness_scored=True."""
    found = []
    for node in ast.walk(tree):
        if not (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "EvaluationQuestion"
        ):
            continue
        keywords = {k.arg: k.value for k in node.keywords}
        scored = keywords.get("correctness_scored")
        if isinstance(scored, ast.Constant) and scored.value is True:
            found += [keywords["question_text"]]
    return found


def uses_imported_constant(nodes: list[ast.expr]) -> bool:
    return (
        len(nodes) == 1
        and isinstance(nodes[0], ast.Name)
        and nodes[0].id == "CANONICAL_QUESTION"
    )


def test_canonical_entry_uses_the_imported_constant() -> None:
    assert uses_imported_constant(canonical_text_nodes(parse(QUESTIONS)))
    (canonical,) = (q for q in EVALUATION_SET if q.correctness_scored)
    assert canonical.question_text is CANONICAL_QUESTION, "the same object, imported"
    planted = canonical_text_nodes(parse_source(PLANTED_RETYPED_CANONICAL))
    assert len(planted) == 1, "non-vacuity: the planted entry is found"
    assert not uses_imported_constant(planted)
