"""Checks V12-V28: the cross-cutting structural suite, written last (`SD3`-`SD5`).

Every scan goes through the one shared scanner, `_static_scan.py`, and every scan
has a planted control fed as source text through the same function as the real
tree. Nothing planted is ever written into `meaninggate/`; a scratch copy of the
tree, when one is needed, lives under `tmp_path`.
"""

from __future__ import annotations

import importlib.metadata
import json
import sys
from pathlib import Path

from meaninggate.verification.reference_output import PINNED_REFERENCE_OUTPUT
from tests.verification._children import python_argv, run_child
from tests.verification._static_scan import (
    answer_value_reads,
    broad_handlers,
    file_writes,
    fixed_text_violations,
    import_closure,
    iter_modules,
    literal_assignment,
    modules_by_name,
    nondeterminism_calls,
    reference_exclusions,
    runtime_imports,
    runtime_tree,
    scanned_module,
    sql_sites,
    state_assignments,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
ALL_MODULES = iter_modules(REPO_ROOT)
BY_NAME = modules_by_name(ALL_MODULES)
VERIFICATION = tuple(
    m for m in ALL_MODULES if m.module_name.startswith("meaninggate.verification")
)
UNGOVERNED = "meaninggate.harnesses.ungoverned"
RUNNER_PREFIX = "meaninggate.runner"
MODEL_CLIENT = "meaninggate.foundations.model_client"
ORIGIN_OF_THE_SUITE = "tests"

#: `V22`'s closure literal, MEASURED at code generation. The design predicted eight
#: (catalogue, report, record_integrity, evaluation_results, distribution, verifier,
#: claim_path, gate_checks); the measurement adds manifest_comparison, provenance,
#: reference_shape and request, which reach `foundations/__init__.py`'s eager import
#: of `model_client` through `report` or `catalogue`. Only `reference_output` stays
#: outside. This is `BR9.3`'s narrowed static scope, made visible (R-2).
MODEL_CLIENT_IN_STATIC_CLOSURE: frozenset[str] = frozenset(
    {
        "catalogue",
        "claim_path",
        "distribution",
        "evaluation_results",
        "gate_checks",
        "manifest_comparison",
        "provenance",
        "record_integrity",
        "reference_shape",
        "report",
        "request",
        "verifier",
    }
)

#: `SD5`'s allowlist by role, asserted by set equality (decided `Q1`).
CONSTRUCTION_ROLE = frozenset(
    {
        "meaninggate/semantic_layer/compiler.py",
        "meaninggate/semantic_layer/predicates.py",
        "meaninggate/synthetic_data/warehouse.py",
    }
)
EXECUTION_ROLE = frozenset(
    {
        "meaninggate/semantic_layer/executor.py",
        "meaninggate/harnesses/ungoverned.py",
        "meaninggate/synthetic_data/warehouse.py",
    }
)
DRIVER_ROLE = frozenset({"meaninggate/synthetic_data/warehouse.py"})


def in_function(body: str) -> str:
    indented = "".join(f"    {line}\n" for line in body.splitlines())
    return f"def planted(p, items, it, answer, c, q):\n{indented}"


def in_type_checking_else(body: str) -> str:
    indented = "".join(f"    {line}\n" for line in body.splitlines())
    return (
        "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    pass\nelse:\n"
        + indented
    )


# --- C. the shared scanner --------------------------------------------------------


def test_scanner_walks_the_whole_runtime_tree(tmp_path: Path) -> None:
    """V12 (`NFR1.1`, `BR9.3`): the walker's scope is the whole runtime tree.

    Controls: a call inside a function body is found; one in a TYPE_CHECKING `else`
    is found; a second string equal to a docstring's text, not in docstring position,
    is scanned; and in a scratch root a third copy of the reference under another
    name is walked, because the exclusion is by recorded path, not by pattern.
    """
    # 92 = 59 after `SD1` step 5 + 33 runner modules (2 entry, 19 runner, 12
    # composer), measured from disk. The 59 were the 58 scanned at 1b68411 (44
    # earlier-unit modules and 14 verification modules) + harnesses/progress.py.
    assert len(ALL_MODULES) == 92
    assert not {m.relative_path for m in ALL_MODULES} & reference_exclusions()
    assert reference_exclusions() == set(PINNED_REFERENCE_OUTPUT.reference_paths)

    call = "import random\nrandom.random()\n"
    assert nondeterminism_calls("import random\n" + in_function("random.random()"))
    assert nondeterminism_calls(in_type_checking_else(call))
    assert not nondeterminism_calls(
        "from typing import TYPE_CHECKING\n"
        "if TYPE_CHECKING:\n    import random\n"
        "    random.random()\n"
    )

    docstring = '"""SELECT a FROM b"""\nSECOND = "SELECT a FROM b"\n'
    tree = runtime_tree(docstring)
    constants = [
        node.value
        for node in tree.nodes
        if getattr(node, "value", None) == "SELECT a FROM b"
    ]
    assert constants == ["SELECT a FROM b"], "the docstring is dropped; its twin is not"

    scratch = tmp_path / "scratch-root"
    (scratch / "meaninggate" / "verification").mkdir(parents=True)
    for relative in PINNED_REFERENCE_OUTPUT.reference_paths:
        target = scratch / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("import random\nrandom.seed(42)\n", encoding="ascii")
    copy = scratch / "meaninggate" / "verification" / "six_denial_rates_copy.py"
    copy.write_text("import random\nrandom.seed(42)\n", encoding="ascii")
    walked = {m.relative_path for m in iter_modules(scratch)}
    assert walked == {"meaninggate/verification/six_denial_rates_copy.py"}


def test_no_global_randomness_uuid_or_clock() -> None:
    """V13 (`NFR1.1`, `BR9.3`): over this unit's modules and `tests/conftest.py`.

    Controls: planted global calls, each inside a function body, are each flagged; a
    planted `random.shuffle(items)` in a copy of `conftest.py` is flagged.
    """
    for module in VERIFICATION:
        assert nondeterminism_calls(module.source) == [], module.relative_path
    conftest = (REPO_ROOT / "tests" / "conftest.py").read_text(encoding="utf-8")
    assert nondeterminism_calls(conftest) == []

    for planted in (
        "import random\n" + in_function("random.random()"),
        "import uuid\n" + in_function("uuid.uuid4()"),
        "import time\n" + in_function("time.time()"),
        "import datetime\n" + in_function("datetime.datetime.now()"),
    ):
        assert nondeterminism_calls(planted), planted
    assert nondeterminism_calls(conftest + "\n" + in_function("random.shuffle(items)"))


ORACLE_PRODUCERS = frozenset({"ManifestAccumulator", "write", "serialize"})
MANIFEST_MODULE = "meaninggate.synthetic_data.manifest"


def oracle_production_sites(source: str, module_name: str) -> list[str]:
    """Imports or uses of U3's accumulator, writer or serializer, and `.generate(`."""
    import ast

    found: list[str] = []
    aliases: set[str] = set()
    for imported in runtime_imports(source, module_name):
        if imported.is_from and imported.module == MANIFEST_MODULE:
            found += [f"import {n}" for n in imported.names if n in ORACLE_PRODUCERS]
        if imported.is_from and imported.module == "meaninggate.synthetic_data":
            if "manifest" in imported.names:
                aliases.add("manifest")
        if not imported.is_from and imported.module == MANIFEST_MODULE:
            aliases.add(imported.aliases[0] or MANIFEST_MODULE)
    for node in runtime_tree(source).nodes:
        if isinstance(node, ast.Attribute) and node.attr in ORACLE_PRODUCERS:
            base = node.value
            if isinstance(base, ast.Name) and base.id in aliases:
                found.append(f"{base.id}.{node.attr}")
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "generate"
        ):
            found.append(".generate(")
    return found


def test_oracle_is_read_never_produced() -> None:
    """V14 (`NFR1.2`, `BR1.2`): no verification module can produce a manifest.

    Controls: `import ... manifest as m` then `m.ManifestAccumulator`, and
    `from ... manifest import write`, are each flagged.
    """
    for module in VERIFICATION:
        assert oracle_production_sites(module.source, module.module_name) == [], (
            module.relative_path
        )
    assert oracle_production_sites(
        "import meaninggate.synthetic_data.manifest as m\nm.ManifestAccumulator\n", "x"
    ) == ["m.ManifestAccumulator"]
    assert oracle_production_sites(
        "from meaninggate.synthetic_data.manifest import write\n", "x"
    ) == ["import write"]


def test_no_broad_exception_handler() -> None:
    """V15 (`NFR3.4`): no bare or broad `except` in this unit."""
    for module in VERIFICATION:
        assert broad_handlers(module.source) == [], module.relative_path
    for planted in (
        "try:\n    pass\nexcept:\n    pass",
        "try:\n    pass\nexcept Exception:\n    pass",
        "try:\n    pass\nexcept (ValueError, BaseException):\n    pass",
    ):
        assert broad_handlers(in_function(planted)), planted


def test_no_file_write() -> None:
    """V16 (`NFR9.1`, `BR11.5`): this unit's runtime writes no file."""
    for module in VERIFICATION:
        assert file_writes(module.source) == [], module.relative_path
    for planted in (
        'open(p, "w")',
        'open(p, "a")',
        'open(p, "x")',
        'p.write_text("x")',
        'p.write_bytes(b"x")',
    ):
        assert file_writes(in_function(planted)), planted
    assert file_writes("import os\n" + in_function("os.replace(p, q)"))
    assert file_writes("import tempfile\n" + in_function("tempfile.mkstemp()"))


def test_prose_is_read_only_through_extract_rate() -> None:
    """V17 (`NFR6.3`, `NFR12.3`, `BR6.3`): prose reaches only U2's extractors.

    `extract_dollar_figure` is the second, since `C15` amendment 5 (unit runner `SD1`
    step 3). Every other read of `answer_value` is still flagged, including one passed
    to a function that is not U2's.
    """
    for module in VERIFICATION:
        assert answer_value_reads(module.source) == [], module.relative_path
    assert answer_value_reads(
        "import re\n" + in_function("re.search(p, it.answer_value)")
    )
    assert answer_value_reads(in_function("x = it.answer_value"))
    assert answer_value_reads(in_function("answer.prose"))
    assert answer_value_reads(in_function("extract_money(it.answer_value)"))
    assert answer_value_reads(in_function("extract_rate(it.answer_value)")) == []
    assert (
        answer_value_reads(in_function("extract_dollar_figure(it.answer_value)")) == []
    )


def test_thesis_expectation_is_literal() -> None:
    """V18 (`NFR7.1`, `BR6.7`): the two expectation names are literals."""
    distribution = BY_NAME["meaninggate.verification.distribution"].source
    assert literal_assignment(distribution) == []
    assert "EXPECTED_DISTINCT_VALUE_COUNT = 5" in distribution
    assert 'EXPECTED_SPREAD_POINTS = Decimal("5.0")' in distribution
    for planted in (
        "EXPECTED_DISTINCT_VALUE_COUNT = observed_count()\n",
        "EXPECTED_SPREAD_POINTS = Decimal(observed)\n",
        "EXPECTED_DISTINCT_VALUE_COUNT = len(rates)\n",
    ):
        assert literal_assignment(planted), planted


def test_row_state_is_settled_at_one_site() -> None:
    """V19 (`NFR4.7`, `BR11.1`): `derive_check_state` and `CheckResult(` in `settle`."""
    for module in VERIFICATION:
        assert state_assignments(module.source, module.relative_path) == [], (
            module.relative_path
        )
    report = BY_NAME["meaninggate.verification.report"]
    assert "derive_check_state(" in report.source and "CheckResult(" in report.source
    assert state_assignments(
        "state = CheckState.PASS if ok else CheckState.FAIL\n",
        "meaninggate/verification/report.py",
    )
    gate_checks = BY_NAME["meaninggate.verification.gate_checks"]
    planted = (
        gate_checks.source
        + "\n"
        + in_function("derive_check_state(could_not_run=True)")
    )
    assert state_assignments(planted, gate_checks.relative_path)


# --- D. the import graph and import purity ----------------------------------------


def _reaches_ungoverned(modules) -> list[str]:
    return sorted(
        name
        for name in modules
        if name != UNGOVERNED
        and not name.startswith(RUNNER_PREFIX)
        and UNGOVERNED in import_closure([name], modules)
    )


def test_no_module_reaches_the_ungoverned_harness_statically() -> None:
    """V20 (`BR9.1`): 92 modules, counted from disk; none outside the runner reaches it.

    The reverse half - every direct importer lies in `meaninggate/runner/` - bites
    now that U9 exists; measured, the importers are `runner.harness_stages` and
    `runner.stops` (its lazy `typed_stage_errors()`). Control: a planted scratch
    module outside the runner that imports it is flagged.
    """
    assert len(BY_NAME) == 92  # the same 92 as V12
    assert _reaches_ungoverned(BY_NAME) == []
    importers = sorted(
        m.module_name
        for m in ALL_MODULES
        if m.module_name != UNGOVERNED
        and any(
            i.module == UNGOVERNED
            or (i.module == "meaninggate.harnesses" and "ungoverned" in i.names)
            for i in runtime_imports(m.source, m.module_name, m.is_package)
        )
    )
    assert importers, "non-vacuity: U9 imports the ungoverned harness"
    assert all(name.startswith(RUNNER_PREFIX) for name in importers)
    planted = scanned_module(
        "meaninggate/verification/planted_reacher.py",
        "from meaninggate.harnesses import ungoverned\n",
    )
    assert _reaches_ungoverned({**BY_NAME, planted.module_name: planted}) == [
        planted.module_name
    ]


PACKAGE_ROOT_PROBE = """
import importlib
import json
import sys

roots = sys.argv[1:]
reached = {}
for root in roots:
    importlib.import_module(root)
    reached[root] = "meaninggate.harnesses.ungoverned" in sys.modules
print(json.dumps(reached))
"""


def test_no_module_reaches_the_ungoverned_harness_at_runtime(tmp_path: Path) -> None:
    """V21 (`BR9.1`): a fresh interpreter imports each package root.

    That runs each lazy `import_module`, which the static half cannot see. Control:
    the same planted scratch package, on a temporary `PYTHONPATH` entry, is detected.
    """
    roots = sorted(m.module_name for m in ALL_MODULES if m.is_package)
    # 10 = the 8 package roots before U9 + meaninggate.runner and
    # meaninggate.runner.composer, measured from disk.
    assert "meaninggate.verification" in roots and len(roots) == 10
    completed = run_child(
        python_argv("-c", PACKAGE_ROOT_PROBE, *roots), cwd=tmp_path, timeout=120
    )
    assert completed.returncode == 0, completed.stderr
    assert json.loads(completed.stdout) == dict.fromkeys(roots, False)

    planted = tmp_path / "planted_path" / "planted_reacher"
    planted.mkdir(parents=True)
    (planted / "__init__.py").write_text(
        "import meaninggate.harnesses.ungoverned\n", encoding="ascii"
    )
    detected = run_child(
        python_argv("-c", PACKAGE_ROOT_PROBE, "planted_reacher"),
        cwd=tmp_path,
        extra_pythonpath=(tmp_path / "planted_path",),
    )
    assert detected.returncode == 0, detected.stderr
    assert json.loads(detected.stdout) == {"planted_reacher": True}


FORBIDDEN_DIRECT = ("meaninggate.harnesses", MODEL_CLIENT, "boto3", "duckdb")


def forbidden_direct_imports(source: str, module_name: str) -> list[str]:
    found = []
    for imported in runtime_imports(source, module_name):
        names = [imported.module] + [f"{imported.module}.{n}" for n in imported.names]
        for name in names:
            if any(name == f or name.startswith(f"{f}.") for f in FORBIDDEN_DIRECT):
                found.append(name)
                break
    return found


def test_verification_modules_reach_no_harness_client_driver_or_clock() -> None:
    """V22 (`BR9.3`, `NFR6.3`): over this unit's OWN trees, and a measured closure.

    Controls: each planted direct import is flagged; the closure walker reports
    `model_client` for a planted module importing only `output_vocabulary`, which
    proves the walker follows parent-package execution.
    """
    for module in VERIFICATION:
        assert forbidden_direct_imports(module.source, module.module_name) == []
        assert nondeterminism_calls(module.source) == []
    measured = frozenset(
        m.module_name.rsplit(".", 1)[1]
        for m in VERIFICATION
        if m.module_name != "meaninggate.verification"
        and MODEL_CLIENT in import_closure([m.module_name], BY_NAME)
    )
    assert measured == MODEL_CLIENT_IN_STATIC_CLOSURE

    for planted in (
        "import boto3\n",
        "from meaninggate.harnesses import governed\n",
        "import duckdb\n",
    ):
        assert forbidden_direct_imports(planted, "meaninggate.verification.x"), planted
    planted_module = scanned_module(
        "meaninggate/verification/planted_vocabulary_user.py",
        "from meaninggate.foundations.output_vocabulary import assert_ascii\n",
    )
    closure = import_closure(
        [planted_module.module_name],
        {**BY_NAME, planted_module.module_name: planted_module},
    )
    assert MODEL_CLIENT in closure


PURITY_PROBE = """
import importlib
import json
import random
import sys

import boto3
import boto3.session


def refuse(*args, **kwargs):
    raise RuntimeError("a model client was constructed at import")


boto3.client = refuse
boto3.session.Session.client = refuse
before = random.getstate()
failures = []
for name in sys.argv[1:]:
    try:
        importlib.import_module(name)
    except RuntimeError as error:
        failures.append(f"{name}: {error}")
unchanged = random.getstate() == before
print(json.dumps({"state_unchanged": unchanged, "failures": failures}))
"""


def test_importing_every_module_keeps_random_state_and_constructs_no_client(
    tmp_path: Path,
) -> None:
    """V23 (`BR9.4`, `NFR13.5`): every enumerated module, the reference excepted.

    Control: a planted module that reseeds at import, on a temporary path, is
    detected.
    """
    names = sorted(BY_NAME)
    completed = run_child(
        python_argv("-c", PURITY_PROBE, *names), cwd=tmp_path, timeout=180
    )
    assert completed.returncode == 0, completed.stderr
    assert json.loads(completed.stdout) == {"state_unchanged": True, "failures": []}

    planted_path = tmp_path / "planted_path"
    planted_path.mkdir()
    (planted_path / "planted_reseeder.py").write_text(
        "import random\nrandom.seed(0)\n", encoding="ascii"
    )
    detected = run_child(
        python_argv("-c", PURITY_PROBE, "planted_reseeder"),
        cwd=tmp_path,
        extra_pythonpath=(planted_path,),
    )
    assert json.loads(detected.stdout)["state_unchanged"] is False


CLOCK_PROBE = """
import datetime
import importlib
import json
import sys
import time

import boto3


def refuse(*args, **kwargs):
    raise RuntimeError("a clock was read or a client constructed at import")


class _RefusingDatetime(datetime.datetime):
    @classmethod
    def now(cls, tz=None):
        refuse()


time.time = refuse
datetime.datetime = _RefusingDatetime
boto3.client = refuse
failures = []
for name in sys.argv[1:]:
    try:
        importlib.import_module(name)
    except RuntimeError as error:
        failures.append(f"{name}: {error}")
print(json.dumps({"failures": failures, "modules": sorted(sys.modules)}))
"""


def test_importing_verification_constructs_nothing_and_reads_no_clock(
    tmp_path: Path,
) -> None:
    """V24 (`NFR8.3`, `BR8.2`): the package and EVERY submodule, the reference excepted.

    The lazy `__init__` alone would execute nothing, so every submodule is imported.
    Control: a scratch copy of one submodule with an import-time `time.time()` fails
    the same check.
    """
    names = sorted(m.module_name for m in VERIFICATION)
    completed = run_child(
        python_argv("-c", CLOCK_PROBE, *names), cwd=tmp_path, timeout=120
    )
    assert completed.returncode == 0, completed.stderr
    report = json.loads(completed.stdout)
    assert report["failures"] == []
    loaded = set(report["modules"])
    assert set(names) <= loaded
    assert not {m for m in loaded if m.startswith("meaninggate.harnesses")}
    assert not {m for m in loaded if "six_denial_rates" in m}

    planted_path = tmp_path / "planted_path"
    planted_path.mkdir()
    catalogue = BY_NAME["meaninggate.verification.catalogue"].source
    (planted_path / "planted_catalogue_copy.py").write_text(
        catalogue + "\nimport time\n\nLOADED_AT = time.time()\n", encoding="utf-8"
    )
    detected = run_child(
        python_argv("-c", CLOCK_PROBE, "planted_catalogue_copy"),
        cwd=tmp_path,
        extra_pythonpath=(planted_path,),
    )
    assert json.loads(detected.stdout)["failures"]


def _pinned_distributions() -> set[str]:
    lines = (REPO_ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
    return {
        line.split("==")[0].strip().lower().replace("_", "-")
        for line in lines
        if "==" in line and not line.strip().startswith("#")
    }


def unknown_origins(source: str, module_name: str) -> list[str]:
    """Imports resolving to none of the allowed origins (`NFR11.1`)."""
    pinned = _pinned_distributions()
    providers = importlib.metadata.packages_distributions()
    unknown = []
    for imported in runtime_imports(source, module_name):
        top = imported.module.split(".")[0]
        if top in sys.stdlib_module_names or top in {
            "meaninggate",
            "pytest",
            ORIGIN_OF_THE_SUITE,
        }:
            continue
        distributions = {
            name.lower().replace("_", "-") for name in providers.get(top, [])
        }
        if not distributions & pinned:
            unknown.append(imported.module)
    return unknown


def test_every_import_resolves_to_a_known_origin() -> None:
    """V25 (`NFR11.1`): the standard library, `meaninggate`, `pytest`, this suite's
    own `tests` package, or a distribution pinned in `requirements.txt`.

    Control: a planted `import requests` is flagged; it is not among the 27 pins.
    """
    suite = iter_modules(REPO_ROOT, top="tests/verification")
    assert len(suite) >= 17
    for module in (*VERIFICATION, *suite):
        assert unknown_origins(module.source, module.module_name) == [], (
            module.relative_path
        )
    assert unknown_origins("import requests\n", "x") == ["requests"]


# --- E. the SQL-role scan -------------------------------------------------------


def sql_roles(modules) -> tuple[set[str], set[str], set[str]]:
    construction, execution, drivers = set(), set(), set()
    for module in modules:
        sites = sql_sites(module.source, module.relative_path)
        if sites.construction:
            construction.add(module.relative_path)
        if sites.execution:
            execution.add(module.relative_path)
        if sites.driver_imports:
            drivers.add(module.relative_path)
    return construction, execution, drivers


def test_sql_sites_lie_only_in_their_roles() -> None:
    """V26 (`NFR3.7`, `BR9.2`): each role by set equality, and each non-vacuous.

    Controls: a planted `c.execute(q)` in a scratch module outside the allowlist is
    flagged; a copy of `executor.py` with its execute sites removed fails
    non-vacuity, naming the module.
    """
    construction, execution, drivers = sql_roles(ALL_MODULES)
    assert construction == CONSTRUCTION_ROLE
    assert execution == EXECUTION_ROLE
    assert drivers == DRIVER_ROLE
    counts = {
        m.relative_path: sql_sites(m.source, m.relative_path)
        for m in ALL_MODULES
        if m.relative_path in CONSTRUCTION_ROLE | EXECUTION_ROLE
    }
    assert [len(counts[p].construction) for p in sorted(CONSTRUCTION_ROLE)] == [4, 2, 5]
    # `ungoverned.py` is 3, not 2: build-and-test loop-back 1 step 53 added
    # `run_best_effort_absence_query`, `AC7.3.7`'s one recorded warehouse-only
    # attempt. It executes a MODULE CONSTANT, so the construction count stays 0 and
    # the confinement rule is not widened - only this measured count moves.
    assert [len(counts[p].execution) for p in sorted(EXECUTION_ROLE)] == [3, 2, 4]
    assert len(counts["meaninggate/synthetic_data/warehouse.py"].driver_imports) == 3

    planted = scanned_module(
        "meaninggate/verification/planted_sql.py", in_function("c.execute(q)")
    )
    _, planted_execution, _ = sql_roles((*ALL_MODULES, planted))
    assert planted_execution - EXECUTION_ROLE == {planted.relative_path}

    executor = BY_NAME["meaninggate.semantic_layer.executor"]
    stripped = scanned_module(
        executor.relative_path,
        executor.source.replace(".execute(", ".run_statement(").replace(
            ".query(", ".run_query("
        ),
    )
    others = tuple(m for m in ALL_MODULES if m.relative_path != executor.relative_path)
    _, stripped_execution, _ = sql_roles((*others, stripped))
    assert EXECUTION_ROLE - stripped_execution == {executor.relative_path}


def test_warehouse_executes_only_fixed_text() -> None:
    """V27 (`NFR3.7`, `BR9.2`): the transitive fixed-text rule, and its controls."""
    warehouse = BY_NAME["meaninggate.synthetic_data.warehouse"]
    assert fixed_text_violations(warehouse.source) == []
    for planted in (
        "def f(c, q):\n    c.execute(q)\n",
        "def f(c, qs):\n    for q in qs:\n        c.execute(q)\n",
        "def f(c, p):\n    q = p\n    c.execute(q)\n",
        "class A:\n    def f(self, c):\n        c.execute(self.sql)\n",
    ):
        assert fixed_text_violations(planted), planted
    pairs = (
        'PAIRS = (("a", "b"),)\n'
        'def f(c):\n    for n, v in PAIRS:\n        c.execute(f"SET {n} = {v}")\n'
    )
    assert fixed_text_violations(pairs) == []


def test_a_single_string_constant_is_not_a_construction_site() -> None:
    """V28 (R-3, `NFR3.7`): adjacent literals are one `Constant`, and fixed text.

    Controls: a scratch copy of `ungoverned.py` with `"SELECT " + column` counts one
    construction site; a planted SPARQL f-string under `meaninggate/ontology/` is
    excluded, while the same text elsewhere is flagged.
    """
    ungoverned = BY_NAME[UNGOVERNED]
    assert "CONFINEMENT_PROBE_QUERY = (" in ungoverned.source
    assert sql_sites(ungoverned.source, ungoverned.relative_path).construction == ()
    assert sql_sites('x = f"select {a} from {b} where"\n').construction == ()
    added = (
        ungoverned.source + '\n\ndef planted(column):\n    return "SELECT " + column\n'
    )
    assert len(sql_sites(added, ungoverned.relative_path).construction) == 1

    sparql = 'Q = f"SELECT ?end WHERE {{ <{start}> ?p ?end }}"\n'
    assert sql_sites(sparql, "meaninggate/ontology/planted.py").construction == ()
    assert (
        len(sql_sites(sparql, "meaninggate/verification/planted.py").construction) == 1
    )
