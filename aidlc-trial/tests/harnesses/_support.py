"""Shared helpers for unit `harnesses`' tests.

READ THIS FIRST. This unit's checks exist to catch changes that make the output look
BETTER while making the demonstration dishonest: a retry that hides a failure, a
rate chosen from several candidates, a figure the model invented, a connection that
is only read-only. Every helper here exists so a check can FAIL.

THE MODEL IS SCRIPTED, NEVER MOCKED AT A HIGH LEVEL. `ScriptedTransport` implements
U2's `ModelTransport` protocol and is handed to a real `ModelClient` through
`transport_factory`, so U2's real retry loop, classification and response mapping
all run. It is a test double injected from outside, not a production fallback: no
production branch returns a substitute.

THE WAREHOUSE IS NEVER STUBBED. `confined_connection` opens a real warehouse file
through `ClaimWarehouse.open_confined_connection`, because a proxy connection is
exactly what the ungoverned harness's construction probe exists to detect, and
there is no probe-bypass flag.

EVERY SCAN CARRIES A NON-VACUITY ASSERTION. A walk that resolves nothing, or a scan
that visits nothing, passes every exclusion trivially. The planted fixtures at the
bottom are parsed IN MEMORY and never written into `meaninggate/`.
"""

from __future__ import annotations

import ast
import datetime
import json
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from meaninggate.foundations.model_client import (
    ModelClient,
    ModelInvocationConfiguration,
)
from meaninggate.foundations.run_record import CommandName, RunRecord, RunRecordStore

REPO_ROOT = Path(__file__).resolve().parents[2]
UNIT_ROOT = REPO_ROOT / "meaninggate" / "harnesses"
TESTS_ROOT = Path(__file__).resolve().parent

#: The small world every governed test uses: ~2 ms per warehouse row, built once
#: per module (the semantic-layer unit's measured cost model).
SMALL_WORLD_CLAIMS = 300
SMALL_WORLD_SEED = 7

CONFIGURATION = ModelInvocationConfiguration(
    configuration_identifier="cfg-harnesses",
    model_identifier="anthropic.claude-test-model",
    temperature="0.7",
    region="us-east-1",
    max_tokens=2048,
)

RUN_RECORD_IDENTIFIER = "run-harnesses-1"


def header(
    expected_model_call_count: int = 23,
    command_name: CommandName = CommandName.FULL_RUN,
) -> RunRecord:
    from meaninggate.harnesses.question import CANONICAL_QUESTION

    return RunRecord(
        run_record_identifier=RUN_RECORD_IDENTIFIER,
        seed=SMALL_WORLD_SEED,
        question_text=CANONICAL_QUESTION,
        model_identifier=CONFIGURATION.model_identifier,
        temperature=CONFIGURATION.temperature,
        command_name=command_name,
        expected_model_call_count=expected_model_call_count,
        started_at="2026-09-27T00:00:00Z",
    )


def open_store(tmp_path: Path, run_header: RunRecord | None = None) -> RunRecordStore:
    store = RunRecordStore(tmp_path / "run-record.jsonl")
    store.open_run(run_header or header())
    return store


def record_lines(store: RunRecordStore) -> list[str]:
    if not store.path.exists():
        return []
    return [
        line for line in store.path.read_text(encoding="utf-8").splitlines() if line
    ]


# --- The scripted model --------------------------------------------------------


def text_response(
    identifier: str, text: str, tokens: int | None = 10
) -> dict[str, Any]:
    return {
        "provider_request_identifier": identifier,
        "text": text,
        "token_usage": tokens,
    }


def tool_response(
    identifier: str,
    tool_name: str,
    arguments: dict[str, str] | None = None,
    tokens: int | None = 10,
    text: str = "",
) -> dict[str, Any]:
    return {
        "provider_request_identifier": identifier,
        "text": text,
        "tool_calls": [{"tool_name": tool_name, "arguments": dict(arguments or {})}],
        "token_usage": tokens,
    }


Step = dict[str, Any] | Exception | Callable[[str], dict[str, Any]]


@dataclass
class ScriptedTransport:
    """U2's `ModelTransport`, returning or raising a fixed sequence of steps.

    A step may be a raw response mapping, an exception to raise, or a callable that
    receives the prompt and returns a mapping (used where the scripted answer must
    copy a figure the real governed components presented).
    """

    steps: list[Step]
    prompts: list[str] = field(default_factory=list)
    tool_sets: list[tuple[str, ...]] = field(default_factory=list)

    @property
    def calls(self) -> int:
        return len(self.prompts)

    def invoke(self, prompt: str, *, tools: tuple[str, ...]) -> dict[str, Any]:
        self.prompts += [prompt]
        self.tool_sets += [tools]
        if not self.steps:
            raise AssertionError("the scripted transport ran out of steps")
        step = self.steps.pop(0)
        if isinstance(step, Exception):
            raise step
        if callable(step):
            return step(prompt)
        return dict(step)


def scripted_client(transport: ScriptedTransport) -> ModelClient:
    """A REAL `ModelClient` over the scripted transport, with no real sleeping."""
    return ModelClient(
        CONFIGURATION, transport_factory=lambda: transport, sleep=lambda _: None
    )


class FakeClock:
    """A clock with a fixed start and step, and a call counter (checks 25, 26)."""

    def __init__(
        self,
        start: datetime.datetime = datetime.datetime(2026, 9, 27, 12, 0, 0),
        step: datetime.timedelta = datetime.timedelta(seconds=7),
    ) -> None:
        self._next = start
        self._step = step
        self.calls = 0
        self.issued: list[str] = []

    def __call__(self) -> str:
        value = self._next.strftime("%Y-%m-%dT%H:%M:%SZ")
        self._next += self._step
        self.calls += 1
        self.issued += [value]
        return value


# --- The confined warehouse ----------------------------------------------------


def empty_warehouse_file(directory: Path) -> Path:
    """A warehouse file holding the real DDL and no rows."""
    import duckdb

    from meaninggate.synthetic_data.warehouse import ddl

    path = directory / "empty-warehouse.duckdb"
    connection = duckdb.connect(str(path))
    try:
        connection.execute(ddl())
    finally:
        connection.close()
    return path


def confined_connection(path: Path) -> Any:
    from meaninggate.synthetic_data.warehouse import ClaimWarehouse

    return ClaimWarehouse(path).open_confined_connection()


# --- The small governed world --------------------------------------------------


@dataclass
class GovernedWorld:
    world: Any
    warehouse_connection: Any
    graph: Any
    registry: Any
    executor: Any
    traversal: Any
    bindings: Any


def build_governed_world() -> GovernedWorld:
    """Real U3/U4/U5 components over the small world. Expensive: share per module."""
    import duckdb

    from meaninggate.harnesses.governed_terms import bind_governed_terms
    from meaninggate.ontology.materialise import materialise
    from meaninggate.ontology.traversal import SemanticGraphTraversal
    from meaninggate.semantic_layer.executor import MetricQueryExecutor
    from meaninggate.semantic_layer.registry import MetricDefinitionRegistry
    from meaninggate.synthetic_data import warehouse
    from meaninggate.synthetic_data.violations import ViolationInjector

    world = ViolationInjector().clean_world(
        SMALL_WORLD_SEED, claim_count=SMALL_WORLD_CLAIMS
    )
    connection = duckdb.connect(":memory:")
    connection.execute(warehouse.ddl())
    placeholders = ", ".join("?" for _ in range(17))
    connection.executemany(
        f"INSERT INTO {warehouse.TABLE_NAME} VALUES ({placeholders})",
        warehouse.flatten(world),
    )
    graph = materialise(world)
    registry = MetricDefinitionRegistry()
    executor = MetricQueryExecutor(warehouse=connection, graph=graph, registry=registry)
    return GovernedWorld(
        world=world,
        warehouse_connection=connection,
        graph=graph,
        registry=registry,
        executor=executor,
        traversal=SemanticGraphTraversal(graph),
        bindings=bind_governed_terms(world),
    )


class CountingExecutor:
    """Forwards to a REAL executor and counts calls (checks 44, 45)."""

    def __init__(self, executor: Any) -> None:
        self._executor = executor
        self.compute_calls = 0

    def compute(self, *args: Any, **kwargs: Any) -> Any:
        self.compute_calls += 1
        return self._executor.compute(*args, **kwargs)


# --- AST and import-graph helpers ------------------------------------------------


def unit_module_paths() -> tuple[Path, ...]:
    return tuple(sorted(UNIT_ROOT.glob("*.py")))


def unit_test_paths() -> tuple[Path, ...]:
    return tuple(sorted(TESTS_ROOT.glob("test_*.py")))


def parse(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def parse_source(source: str) -> ast.Module:
    return ast.parse(source)


def module_name_for(path: Path) -> str:
    relative = path.relative_to(REPO_ROOT).with_suffix("")
    parts = list(relative.parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def path_for_module(name: str) -> Path | None:
    if name != "meaninggate" and not name.startswith("meaninggate."):
        return None
    candidate = REPO_ROOT / Path(*name.split("."))
    if candidate.with_suffix(".py").exists():
        return candidate.with_suffix(".py")
    if (candidate / "__init__.py").exists():
        return candidate / "__init__.py"
    return None


def _is_type_checking_guard(node: ast.AST) -> bool:
    if not isinstance(node, ast.If):
        return False
    test = node.test
    if isinstance(test, ast.Name) and test.id == "TYPE_CHECKING":
        return True
    return isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING"


def runtime_nodes(tree: ast.AST) -> list[ast.AST]:
    """Every node except those inside an `if TYPE_CHECKING:` body."""
    collected: list[ast.AST] = []
    stack: list[ast.AST] = [tree]
    while stack:
        node = stack.pop()
        collected += [node]
        for child in ast.iter_child_nodes(node):
            if _is_type_checking_guard(child):
                assert isinstance(child, ast.If)
                stack.extend(child.orelse)
                continue
            stack += [child]
    return collected


def _resolve_relative(module_path: Path, node: ast.ImportFrom) -> str:
    if not node.level:
        return node.module or ""
    base = module_name_for(module_path).split(".")
    if module_path.name != "__init__.py":
        base = base[:-1]
    if node.level > 1:
        base = base[: -(node.level - 1)]
    prefix = ".".join(base)
    return f"{prefix}.{node.module}" if node.module else prefix


def imported_module_names(path: Path) -> set[str]:
    """Every `meaninggate.*` name this file imports AT RUNTIME, locals included."""
    names: set[str] = set()
    for node in runtime_nodes(parse(path)):
        if isinstance(node, ast.Import):
            names |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            module = _resolve_relative(path, node)
            if module:
                names.add(module)
                names |= {f"{module}.{alias.name}" for alias in node.names}
    return {
        name
        for name in names
        if name == "meaninggate" or name.startswith("meaninggate.")
    }


def _parents(name: str) -> list[str]:
    parts = name.split(".")
    return [".".join(parts[:index]) for index in range(1, len(parts))]


def import_closure(*roots: Path) -> set[str]:
    """Every `meaninggate.*` module transitively executed by importing `roots`.

    Parent packages are included, because importing a submodule executes every
    parent `__init__` first - which is why the lazy package surfaces exist.
    """
    seen: set[str] = set()
    queue = [module_name_for(root) for root in roots]
    while queue:
        name = queue.pop()
        if name in seen:
            continue
        resolved = path_for_module(name)
        if resolved is None:
            continue
        seen.add(module_name_for(resolved))
        for parent in _parents(module_name_for(resolved)):
            if parent not in seen:
                queue += [parent]
        for imported in imported_module_names(resolved):
            target = path_for_module(imported)
            if target is not None and module_name_for(target) not in seen:
                queue += [module_name_for(target)]
    return seen


def import_from_statements(
    paths: Iterable[Path],
) -> list[tuple[Path, str, tuple[str, ...]]]:
    """Every runtime `from X import a, b` in `paths`, with X resolved."""
    found: list[tuple[Path, str, tuple[str, ...]]] = []
    for path in paths:
        for node in runtime_nodes(parse(path)):
            if isinstance(node, ast.ImportFrom):
                found += [
                    (
                        path,
                        _resolve_relative(path, node),
                        tuple(a.name for a in node.names),
                    )
                ]
    return found


def enclosing_function_map(tree: ast.AST) -> dict[ast.AST, str]:
    """Map every node to the name of its innermost enclosing function ('' = module)."""
    owner: dict[ast.AST, str] = {}

    def visit(node: ast.AST, current: str) -> None:
        for child in ast.iter_child_nodes(node):
            name = (
                child.name
                if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef)
                else current
            )
            owner[child] = name
            visit(child, name)

    owner[tree] = ""
    visit(tree, "")
    return owner


def called_attribute(node: ast.Call) -> str | None:
    return node.func.attr if isinstance(node.func, ast.Attribute) else None


def called_name(node: ast.Call) -> str | None:
    return node.func.id if isinstance(node.func, ast.Name) else None


def dotted(node: ast.AST) -> str:
    """`a.b.c` for a Name/Attribute chain, '' otherwise."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        head = dotted(node.value)
        return f"{head}.{node.attr}" if head else ""
    return ""


def tool_specifications(tools: tuple[str, ...]) -> list[dict[str, Any]]:
    return [json.loads(tool) for tool in tools]


# --- Planted fixtures: each carries exactly one defect, parsed in memory ---------

PLANTED_RUNTIME_DUCKDB_CONNECT = """
import duckdb

def run(path):
    return duckdb.connect(path)
"""

PLANTED_GOVERNED_SQL_CALL = """
class Governed:
    def lookup(self, connection):
        return connection.sql("SELECT 1")
"""

PLANTED_FSTRING_QUERY_TOOL = """
class Ungoverned:
    def run_query(self, sql):
        return self._connection.execute(f"{sql} LIMIT 10").fetchall()
"""

PLANTED_NON_LITERAL_PROBE = """
class Ungoverned:
    def _probe_connection(self, connection, extra):
        return connection.execute(extra).fetchall()
"""

PLANTED_PRINT_IN_ADAPTER = """
def invoke(prompt):
    print(prompt)
    return {}
"""

PLANTED_MODULE_LEVEL_CLIENT = """
import boto3

CLIENT = boto3.client("bedrock-runtime", region_name="us-east-1")
"""

PLANTED_UNPINNED_IMPORT = """
import pip

def version():
    return pip.__version__
"""

PLANTED_LOCAL_PERCENT_REGEX = r"""
import re

RATE = re.compile(r"(\d+(?:\.\d+)?)%")
"""

PLANTED_BRANCH_ON_RATE = """
from meaninggate.foundations.answer_extraction import extract_rate

def record(text):
    rate = extract_rate(text)
    if rate is not None and rate > 20:
        return "suspicious"
    return "ok"
"""

PLANTED_SPREAD_ASSERTION = """
from meaninggate.foundations.answer_extraction import extract_rate

def test_spread(answers):
    rates = [extract_rate(a) for a in answers]
    assert max(rates) - min(rates) > 5
"""

PLANTED_REPRESENTATIVE_ACCESSOR = """
from meaninggate.harnesses.ungoverned import UngovernedAnswer

class Planted:
    def representative_answer(self) -> UngovernedAnswer:
        raise NotImplementedError
"""

PLANTED_SECOND_COERCION_SITE = """
from meaninggate.semantic_layer.terms import MetricName

def sneaky(arguments):
    return MetricName(arguments["metric"])
"""

PLANTED_DIRECT_BACKING_CALL = """
class Governed:
    def shortcut(self, arguments):
        return self._executor.compute(arguments["metric"], "4.2")
"""

PLANTED_RE_ROUNDING = """
def render(record):
    return f"{round(record.unrounded_value * 100, 1)}%"
"""

PLANTED_LOSSLESS_REPR = """
def describe(record):
    return repr(record.unrounded_value)
"""

PLANTED_PROGRESS_ORDINAL = """
def progress(ordinal, total):
    return f"[ungoverned] iteration {ordinal:02d}/{total}"
"""

PLANTED_CLOCK_READ = """
import time

def stamp():
    return time.time()
"""

PLANTED_RECORDED_RESPONSE_READ = """
import json

def replay(path):
    with open(path) as handle:
        return json.load(handle)
"""

PLANTED_STR_TOOL_PARAMETER = """
def query_metric(self, metric: str) -> None:
    return None
"""


# --- A well-formed canonical governed conversation ------------------------------

RATE_CALL = {"metric": "first_pass_line_denial_rate", "time_anchor": "service_date"}
MONEY_CALL = {"metric": "dollars_at_risk", "time_anchor": "service_date"}
ABSENCE_CALL = {
    "expected_relation": "authorization_request_for_cohort_member",
    "cohort": "advanced_imaging_notification_cohort",
}
POLICY_CALL = {"topic": "advanced_imaging_prior_notification"}

TOOL_CALLS = {
    "rate": ("query_metric", RATE_CALL),
    "money": ("query_metric", MONEY_CALL),
    "absence": ("traverse_graph", ABSENCE_CALL),
    "policy": ("search_policy", POLICY_CALL),
}


def canonical_governed_steps(run: int, rate_figure: str) -> list[dict[str, Any]]:
    """Rate, graph finding, policy citation, then a cited answer with its root cause.

    The minimum a canonical governed answer needs to pass `V1` now that the
    root-cause claim is required unconditionally (review B3).
    """
    steps = [
        tool_response(f"g{run}-{name}", *TOOL_CALLS[name])
        for name in ("rate", "absence", "policy")
    ]
    prose = (
        f"The first-pass line denial rate was {rate_figure} [1]. Root cause: the "
        "prior-notification requirement was not met for the imaging cohort [2][3]."
    )
    return [*steps, text_response(f"g{run}-final", prose)]
