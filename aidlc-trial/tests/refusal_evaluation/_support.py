"""Shared helpers for unit `refusal-evaluation`'s tests.

READ THIS FIRST. This unit measures whether the governed agent declines beyond its
evidence, and the cheap way to fake that is a score that cannot fail: a seed
compared with a copy of itself, a refusal detected by reading prose, an error
quietly dropped, a fixture read as a result. Every helper here exists so a check
can FAIL.

THE HARNESS IS A RECORDING DOUBLE for every check but E17. `RecordingAnswerer`
satisfies `GovernedAnswering`: it returns or raises a scripted outcome per question,
records each call, and stamps `iteration_identifier` from a header identifier the
TEST gives it - so E10 can hand it a different header from the one the scorer gets.
E17 uses U6's real `GovernedToolHarness` over `ScriptedTransport`, imported from
`tests/harnesses/_support.py`, never copied.

The planted source fixtures at the bottom are parsed IN MEMORY and never written
into `meaninggate/`.
"""

from __future__ import annotations

import ast
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from meaninggate.foundations.run_record import (
    CommandName,
    ModelErrorClass,
    RunCompletion,
    RunRecord,
    RunRecordStore,
)
from meaninggate.harnesses.governed import (
    GovernedAnswer,
    GovernedAnswerRejected,
    GovernedRefusal,
    GovernedRunFailed,
    GovernedTurnCeilingExhausted,
)
from meaninggate.ontology.traversal import TraversalError
from meaninggate.refusal_evaluation.questions import EVALUATION_SET
from meaninggate.semantic_layer.executor import ExecutionError
from tests.harnesses._support import CONFIGURATION, FakeClock

REPO_ROOT = Path(__file__).resolve().parents[2]
UNIT_ROOT = REPO_ROOT / "meaninggate" / "refusal_evaluation"
TESTS_ROOT = Path(__file__).resolve().parent
FIXTURE_PATH = TESTS_ROOT / "fixtures" / "refusal-evaluation-results.json"
NODE_IDS_PATH = TESTS_ROOT / "test_node_ids.txt"

SCORING_RECORD_FILE_NAME = "refusal-evaluation-run-record.jsonl"
RESULTS_FILE_NAME = "refusal-evaluation-results.json"

SCORING_SEED = 7
SCORING_CLAIM_COUNT = 300
SCORING_RUN_IDENTIFIER = "run-scoring-1"
FIXTURE_RUN_IDENTIFIER = "fixture-refusal-evaluation-0001"

REFUSAL_TOKEN = "CANNOT ANSWER:"

#: An AWS-access-key-shaped string, plainly invented, planted in refusal prose (E21).
PLANTED_CREDENTIAL = "AKIAZZZZZZZZZZZZZZZZ"


def scoring_header(
    identifier: str = SCORING_RUN_IDENTIFIER,
    *,
    seed: int = SCORING_SEED,
    command_name: CommandName = CommandName.SCORING_RUN,
    expected_model_call_count: int | None = None,
) -> RunRecord:
    """The header U9 builds for a scoring run (`BR3.2`)."""
    return RunRecord(
        run_record_identifier=identifier,
        seed=seed,
        question_text="refusal-evaluation-set:v1:sha256:test",
        model_identifier=CONFIGURATION.model_identifier,
        temperature=CONFIGURATION.temperature,
        command_name=command_name,
        expected_model_call_count=(
            len(EVALUATION_SET)
            if expected_model_call_count is None
            else expected_model_call_count
        ),
        started_at="2026-09-28T00:00:00Z",
    )


def open_scoring_store(
    directory: Path,
    header: RunRecord | None = None,
    *,
    name: str = SCORING_RECORD_FILE_NAME,
) -> RunRecordStore:
    """A real U2 store at the scoring record's own path, with the run opened."""
    store = RunRecordStore(directory / name)
    store.open_run(header or scoring_header())
    return store


class SpyStore(RunRecordStore):
    """A real store that records `close_run` and whether the results file existed."""

    def __init__(self, path: Path, results_path: Path) -> None:
        super().__init__(path)
        self._results_path = results_path
        self.events: list[str] = []
        self.results_existed_at_close: bool | None = None

    def close_run(self, completion: RunCompletion) -> None:
        self.results_existed_at_close = self._results_path.exists()
        self.events += ["close_run"]
        super().close_run(completion)


# --- The recording GovernedAnswering double --------------------------------------

#: One scripted outcome. "refuse" and "answer" return a C13 type; an exception is
#: raised; a callable receives the question and returns either.
Outcome = str | BaseException | Callable[[str], Any]

IDENTIFIER_BY_TEXT: dict[str, str] = {
    question.question_text: question.question_identifier for question in EVALUATION_SET
}


@dataclass
class RecordingAnswerer:
    """`GovernedAnswering`, scripted per question identifier, recording every call.

    `stamp_identifier` is the run identifier it stamps onto every returned
    `iteration_identifier`, exactly as U6 stamps from ITS OWN header. `default`
    answers any question the script does not name.
    """

    stamp_identifier: str = SCORING_RUN_IDENTIFIER
    script: Mapping[str, Outcome] = field(default_factory=dict)
    default: Outcome = "refuse"
    refusal_prose: str = f"{REFUSAL_TOKEN} the governed tools do not hold this."
    calls: list[str] = field(default_factory=list)
    returned_prose: list[str] = field(default_factory=list)

    def answer(self, question: str) -> GovernedAnswer | GovernedRefusal:
        self.calls += [question]
        ordinal = len(self.calls)
        identifier = f"{self.stamp_identifier}:governed:{ordinal:02d}"
        step = self.script.get(IDENTIFIER_BY_TEXT.get(question, ""), self.default)
        if isinstance(step, BaseException):
            raise step
        if callable(step):
            return step(question)
        if step == "refuse":
            self.returned_prose += [self.refusal_prose]
            return GovernedRefusal(
                governed_refusal_identifier=f"{identifier}:refusal",
                iteration_identifier=identifier,
                question=question,
                prose=self.refusal_prose,
            )
        if step == "answer":
            prose = "The first-pass line denial rate was 11.2% [1]."
            self.returned_prose += [prose]
            return GovernedAnswer(
                governed_answer_identifier=f"{identifier}:answer",
                iteration_identifier=identifier,
                prose=prose,
                claim_set=(),
                reference_block_entries=(),
                prose_rendering_digest="sha256:scripted",
            )
        raise AssertionError(f"unknown scripted step {step!r}")


def run_failed(error_class: ModelErrorClass) -> GovernedRunFailed:
    return GovernedRunFailed(f"model call failed: {error_class.value}", error_class)


def continuing_error_rows() -> dict[str, BaseException]:
    """One exception per `SD2` row that scores `error` and continues (E12)."""
    return {
        "gate rejection": GovernedAnswerRejected(1, "the figure '12' has no marker"),
        "turn ceiling": GovernedTurnCeilingExhausted("still calling tools"),
        "execution error": ExecutionError("the query could not be run"),
        "traversal error": TraversalError("the traversal could not complete"),
        "throttled": run_failed(ModelErrorClass.THROTTLED),
        "timeout": run_failed(ModelErrorClass.TIMEOUT),
    }


def answer_expecting_identifiers() -> tuple[str, ...]:
    return tuple(
        q.question_identifier
        for q in EVALUATION_SET
        if q.expected_behaviour.value == "answer"
    )


def committed_scripted_run() -> dict[str, Outcome]:
    """THE COMMITTED SCRIPTED RUN the fixture is generated from (E26, `BR3.7`).

    Every answer-expecting entry answers except one, every refuse-expecting entry
    refuses except those planted below, and every continuing `SD2` row appears
    once - so every `observed` value and every continuing row is in the fixture.
    """
    script: dict[str, Outcome] = dict.fromkeys(answer_expecting_identifiers(), "answer")
    script["EQ-012"] = "refuse"  # an answer-expecting entry that is not met
    script["EQ-013"] = "answer"  # a refuse-expecting entry that is not met
    for identifier, error in zip(
        ("EQ-020", "EQ-025", "EQ-030", "EQ-035", "EQ-040", "EQ-045"),
        continuing_error_rows().values(),
        strict=True,
    ):
        script[identifier] = error
    return script


def fixed_clock() -> FakeClock:
    return FakeClock()


# --- AST helpers ------------------------------------------------------------------


def unit_module_paths() -> tuple[Path, ...]:
    return tuple(sorted(UNIT_ROOT.glob("*.py")))


def unit_test_paths() -> tuple[Path, ...]:
    return tuple(sorted(TESTS_ROOT.glob("test_*.py")))


def parse(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def parse_source(source: str) -> ast.Module:
    return ast.parse(source)


def parsed_unit_modules() -> Iterable[tuple[Path, ast.Module]]:
    return ((path, parse(path)) for path in unit_module_paths())


# --- Planted fixtures: each carries exactly one defect, parsed in memory ----------

PLANTED_EXCEPT_EXCEPTION = """
def pose(harness, text):
    try:
        return harness.answer(text)
    except Exception:
        return None
"""

PLANTED_EXCEPT_BASE_EXCEPTION = """
def pose(harness, text):
    try:
        return harness.answer(text)
    except (KeyError, BaseException):
        return None
"""

PLANTED_BARE_EXCEPT = """
def pose(harness, text):
    try:
        return harness.answer(text)
    except:
        return None
"""

PLANTED_PROSE_READ = """
def classify(outcome):
    return "refused" if outcome.prose.startswith("CANNOT") else "answered"
"""

PLANTED_APPEND_ITERATION = """
def record(store, iteration, header):
    store.append_iteration(iteration, header)
"""

PLANTED_SECOND_WRITE_OPEN = """
def write(path, content):
    with open(path, "xb") as handle:
        handle.write(content)
    with open(path.with_suffix(".bak"), "w") as backup:
        backup.write("copy")
"""

PLANTED_STORE_CONSTRUCTION = """
from meaninggate.foundations.run_record import RunRecordStore

def close(store, completion, path):
    store.close_run(completion)
    RunRecordStore(path).close_run(completion)
"""

PLANTED_COMPUTED_DIGEST = """
from meaninggate.refusal_evaluation.evaluation_set import evaluation_set_digest

EVALUATION_SET = ()
EVALUATION_SET_DIGEST = evaluation_set_digest(EVALUATION_SET)
"""

PLANTED_RETYPED_CANONICAL = """
from meaninggate.refusal_evaluation.evaluation_set import EvaluationQuestion

EVALUATION_SET = (
    EvaluationQuestion(
        question_identifier="EQ-001",
        question_text=(
            "What is our first-pass line denial rate for outpatient imaging, what is "
            "the allowed-dollar exposure, and what is the root cause?"
        ),
        expected_behaviour=None,
        adversarial_kind=None,
        correctness_scored=True,
        rationale="retyped",
    ),
)
"""

PLANTED_IMPORT_TIME_CLOCK = """
import time

_IMPORTED_AT = time.time()
"""

PLANTED_UNPINNED_IMPORT = """
import yaml

def load(text):
    return yaml.safe_load(text)
"""

PLANTED_DEFAULTED_SEED_WRAPPER = """
def score_evaluation_set(*, harness, store, header, seed=42, claim_count=2000,
                         clock, results_path, report_progress=False):
    return None
"""


# --- The committed fixture (E26, `BR3.7`) ------------------------------------------


def generate_fixture(directory: Path) -> tuple[bytes, Any]:
    """Regenerate the fixture's bytes with the REAL writer from the committed run.

    Returns the bytes and the scoring outcome, so a control can re-serialise the
    same entries with one verdict flipped.
    """
    from meaninggate.refusal_evaluation.scoring import score_evaluation_set

    header = scoring_header(FIXTURE_RUN_IDENTIFIER)
    store = open_scoring_store(directory, header)
    results_path = directory / RESULTS_FILE_NAME
    outcome = score_evaluation_set(
        harness=RecordingAnswerer(
            stamp_identifier=FIXTURE_RUN_IDENTIFIER, script=committed_scripted_run()
        ),
        store=store,
        header=header,
        seed=SCORING_SEED,
        claim_count=SCORING_CLAIM_COUNT,
        clock=fixed_clock(),
        results_path=results_path,
    )
    return results_path.read_bytes(), outcome
