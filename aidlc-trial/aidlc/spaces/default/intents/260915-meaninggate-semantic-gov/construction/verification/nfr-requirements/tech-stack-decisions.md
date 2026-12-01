# Technology Stack Decisions — unit `verification`

**This unit selects nothing new.** Everything it needs is the standard library, the pinned pytest,
the built U2–U7 packages, and one system tool, `git`, which only one check uses and whose absence
that check tolerates. The decisions below are recorded because each one had a real third-party
candidate, and this unit is where a candidate would be adopted casually. A verifier that pulls in a
dependency adds a way to be wrong that it cannot check.

| Decision | Choice | Alternative rejected |
|---|---|---|
| `D1` | The shuffle for `BR9.5`: a standard-library collection hook with an owned `random.Random`, shuffling module order and then items within each module | `pytest-randomly` 5.0.0; `pytest-random-order` 1.2.0 |
| `D2` | The order-independence command: an uncollected standard-library script under `tests/`, with two seed literals | A U9 subcommand; a README shell one-liner; a fresh seed per invocation |
| `D3` | The ancestry check: a subprocess `git`, through one helper, with `--no-optional-locks` and read-only plumbing | GitPython or dulwich; reading `.git` directly |
| `D4` | The reference pin: `sys.executable -I -B <path>` from a temporary directory, with stdout captured as bytes | Importing it or `runpy`; capture in text mode; the ambient `python3` |
| `D5` | Exact arithmetic with `fractions.Fraction` and `decimal.Decimal` | Float comparison with a tolerance, or `math.isclose` |
| `D6` | Static scans with `ast`, in one shared scanner under `tests/verification/` | `import-linter` or `grimp`; regular expressions or grep |
| `D7` | The register's child run reads outcomes from pytest's built-in `--junitxml`, parsed with `xml.etree` | Parsing terminal output; `pytest.main` in-process |
| `D8` | Child interpreters inherit the environment and add `-B`. Pytest children add `-p no:cacheprovider` and a `--basetemp` | Building the child's environment from nothing |
| `D9` | Progress to stderr through `report_progress`, silent by default | `logging`, `rich`, `tqdm` |

---

## `D1` — The shuffle is a standard-library hook

**Chosen:** A `pytest_collection_modifyitems` hook in `tests/conftest.py`. It is inactive unless
`--shuffle-seed <int>` is given. It builds `random.Random(seed)`, shuffles the order of test modules,
then shuffles the items within each module, and states the seed in the report header. It never calls
the global `random` module, so no test is reseeded (`BR9.5`, `NFR13.2`).

**Proved at this stage** in a scratch tree under the pinned pytest 9.1.1. A seed gave an order that
differed from file order. The same seed twice gave identical orders. A different seed gave a different
order. The set of node IDs was unchanged, and a test asserting `random.getstate()` equal to its
import-time value passed under the shuffle.

**Why modules are kept contiguous.** The suite holds 38 module-scoped fixtures, among them U5's
20,000-claim world at 94 s of setup. An item-level shuffle across modules would tear down and rebuild
those fixtures repeatedly. Permuting module order still exposes the leak that `AC9.3.2` exists to
catch: a test in one module that mutates global state which a test in another module depends on.
**The cost, stated:** interleavings across modules are never exercised.

**Rejected: `pytest-randomly` 5.0.0.** It is real, published on PyPI on 2026-09-01, and requires
`pytest>=8`. Its published description states that "before each test setup, run, and teardown, it
resets Python's global random seed to a fixed value", and that all of its features "are on by
default". Two consequences follow. Per-test reseeding is exactly what `BR9.5` forbids, because it
masks the global-state problem the command exists to find. And the plugin activates on every pytest
run once it is installed, so the default selection and check 61's child would become shuffled,
reseeded runs unless every invocation added `-p no:randomly`. A guard that has to be remembered on
every command line is a convention, not a guard.

**Rejected: `pytest-random-order` 1.2.0.** It is real, published on PyPI on 2025-06-22, and MIT
licensed. It is opt-in since 1.0.0, so it does not change the default run. It would still be a new
exact pin, and a lock regeneration in a clean environment (`TC-2`, `TC-3`), for about fifteen lines of
standard-library code. Its default bucket shuffles only within a module, so it would need
`--random-order-bucket=global` to reorder modules, and that brings back the fixture rebuilds described
above.

## `D2` — The order-independence command

**Chosen:** A script under `tests/` whose name does not match `test_*.py`, so pytest never collects
it. It runs `sys.executable -m pytest -p no:cacheprovider --shuffle-seed <S>` twice, once for each of
two seed literals recorded in the script. It prints each seed before its run and exits non-zero,
naming the seed, if either run fails. The README (U9) documents the command and its cost. At the
measured 392 s per default pass, the command takes about 13 minutes, because it runs the whole default
selection twice, as `BR9.5` says. An operator may pass other seeds to explore further orderings.

**Rejected: a fresh seed on every invocation.** A documented command that goes red unpredictably on a
prospective customer's clone breaks the promise `LC-2` makes. Its green runs would also be
reproducible only by reading them back from a log. Fixed seeds make the command a regression check,
and exploration stays available through the same option.

**Rejected: a subcommand of U9's CLI.** `C1` is frozen, and this is a developer tool, not part of the
demonstration.

**Rejected: a shell one-liner.** It could not state each seed with its own result, or return a
combined exit status that names which seed failed.

## `D3` — `git` by subprocess, read-only

**Chosen:** One helper runs `git --no-optional-locks -C <root> <plumbing>`, using `rev-parse`,
`rev-list`, `ls-tree`, `merge-base --is-ancestor`, `ls-files -s`, and `hash-object` without `-w`. It
removes `GIT_DIR`, `GIT_WORK_TREE` and `GIT_INDEX_FILE` from the child's environment, so an inherited
redirect cannot point the check at another repository. Before reading any history, it establishes
that:

1. `git` resolves on `PATH`, using `shutil.which`;
2. the root is a work tree;
3. `rev-parse --show-toplevel`, resolved, equals the repository root;
4. `rev-parse --is-shallow-repository` is `false`.

Each failed precondition is a skip whose reason names what is missing (`NFR9.2`).

**Measured** on scratch repositories:

- A depth-1 clone reports `true` for shallow.
- An archive extracted on its own is "not a git repository".
- An archive extracted inside another repository resolves its toplevel to **the outer repository**.
  Precondition 3 exists for that case. Without it, the check would read a stranger's history and
  report on it.
- A plain `git status` rewrote `.git/index`, and with `--no-optional-locks` it did not. That is why
  the helper uses the flag and plumbing commands only (`NFR9.3`).
- Construction worktrees resolve normally.

The system `git` is 2.50.1, at `/usr/bin/git`, which is on the `/usr/bin:/bin` `PATH` that check 61
gives its child.

**Rejected: GitPython or dulwich.** Each is a new pin for what four plumbing commands already
answer, and GitPython itself shells out to `git`.

**Rejected: reading `.git` directly.** Packfiles, a worktree's `.git` file and alternates would all
have to be reimplemented, and a reimplementation is a second implementation of the thing being
checked.

## `D4` — The reference pin

**Chosen:** `subprocess.run([sys.executable, "-I", "-B", str(path)], cwd=tmp_path,
capture_output=True, timeout=60)`. It asserts return code 0 and `stderr == b""`, and takes the sha256
over the raw stdout bytes (`BR8.1`).

- `-I` ignores `PYTHON*` variables and the user site directory, so an ambient `PYTHONWARNINGS` cannot
  put text on stderr, and nothing outside the standard library can load.
- `-B` writes no bytecode.
- Measured: the digest is `096eb20d…1783ee7` under `-I -B`, under five `PYTHONHASHSEED` values, under
  Python 3.12.13 and 3.9.25, and under a different file name. The script prints no path, so the rename
  cannot move the digest.

**Rejected: importing it, or `runpy`.** The script seeds the global generator at import
(`random.seed(42)`, line 12), and that is exactly the order dependence `AC9.3.2` forbids.

**Rejected: `text=True`.** Hashing decoded text would hash something other than what the script
wrote.

**Rejected: the ambient `python3`.** It is 3.9.25, below `TC-1`'s floor. The digest matches there too,
and that is recorded as evidence, not as the runtime (`NFR10.2`).

**For the rename change (`BR8.7`), measured:** lifting the exclusions exposes 17 ruff findings in the
file (12 `E741`, 3 `E501`, 2 `E702`) and a 97-line format difference. mypy reports none. None of the
findings touches the load-bearing draw, and each fix is an ordinary edit made with the digest green in
the same change. So the rename change leaves ruff, `ruff format --check` and mypy green over the
package, with the file included. Any suppression it needs is narrow and commented, per `team.md`.

## `D5` — Exact arithmetic

**Chosen:** The six pinned reference figures are decimal-string literals. A rate is
`Fraction(100 * numerator, denominator)`. The band test is
`abs(rate - Fraction(Decimal(figure))) <= 1`. The spread ratio is a `Fraction` compared with the band
edges' `Fraction`s. Distribution statistics are `Decimal`s built from `repr` of each rate that
`extract_rate` returns.

- Measured: `41.4 - 23.1`, the mockup's own range, is `18.299999999999997` in float arithmetic and
  `18.3` in `Decimal` arithmetic.
- `C15` carries floats in-process, which the persisted-float rule permits. Each float is converted
  once, from the exact value, only at the point where the report is built.

**Rejected: tolerances.** A tolerance at an inclusive boundary is a second, undocumented band inside
the band.

## `D6` — Static scans with `ast`

**Chosen:** One scanner module, under `tests/verification/`, serves the import closure (`BR9.1`), the
SQL roles (`BR9.2`), this unit's purity (`BR9.3`), the never-imported check (`BR8.2`), the literal
expectation (`BR6.7`) and the broad-`except` scan (`NFR3.4`). It walks the whole syntax tree, so
function-local imports and calls are included. `TYPE_CHECKING` blocks are excluded, docstrings are
excluded by node type, and `meaninggate/ontology/**` is excluded by directory glob, which removes
SPARQL from the SQL scan. Each scan has its planted control.

**Rejected: `import-linter` or `grimp`.** Each is a new pin, and neither expresses `BR9.2`'s role
constraints or its `for`-target rule.

**Rejected: regular expressions or grep.** They miss aliased and function-local imports, and they
match docstrings. That was the defect `BR9.2`'s docstring exclusion was written to avoid.

## `D7` — The register child reads JUnit XML

**Chosen:** One child, `sys.executable -B -m pytest -p no:cacheprovider --junitxml <tmp> <node ids>`.
It is parsed with `xml.etree.ElementTree`. Every registered runnable ID must appear as a test case
with no failure, error or skip, and the number passed must equal the number of runnable entries
(`BR10.1`).

- Check 61 is collected but not run (`NFR13.6`). The loader refuses any runnable entry that spawns the
  default selection.
- JUnit XML output is built into pytest 9.1.1, so this adds no plugin.

**Rejected: parsing terminal output.** Its format is not a contract.

**Rejected: `pytest.main` in-process.** The controls would share the parent's `sys.modules`,
module-scoped fixtures and global state. That is the shared-process tautology `project.md` warns
against.

## `D8` — Child environments

**Chosen:** This unit's child interpreters receive `os.environ` with `REPO_ROOT` prepended to
`PYTHONPATH`, plus `-B`. So when check 61 runs this unit's tests with its socket guard installed
through `PYTHONPATH`, the guard stays armed in the grandchildren (`NFR8.1`). The reference pin is the
one exception, under `-I` (`D4`), and it needs no network.

**Rejected: building the environment from nothing,** as check 61 does for its own child. For a
grandchild, that silently disarms the guard its parent installed.

**The cost, stated:** a developer's ambient `AWS_*` variables reach these children. `NFR8.3` and
`NFR13.5` assert that no client is ever constructed, so those variables are never read.

## `D9` — Progress

**Chosen:** `report_progress: bool = False` on the verification entry point. When it is set, one
`[verify]` line per row goes to stderr, ASCII and truncated to 80 columns, and the same flag is passed
to U4's gate. This is the pattern of `ontology/gate.py`, `semantic_layer/executor.py` and both
harnesses (`NFR15.1`). Writing to stderr is not opening a file, so `BR9.3` still holds.

**Rejected: `logging`.** It is configuration a library should not impose on its host.

**Rejected: `rich` and `tqdm`.** They are new pins, and they emit control sequences that `NFR14`
forbids.

---

## Versions

| Component | Version | Status |
|---|---|---|
| Python | 3.11 floor; 3.12.13 in the project venv | `TC-1`, unchanged |
| pytest | 9.1.1, exactly pinned | unchanged; `--junitxml` is built in |
| ruff, mypy | 0.16.8 and 2.3.1, exactly pinned | unchanged |
| Standard library | `ast`, `decimal`, `fractions`, `hashlib`, `random` (owned instances only), `shutil`, `subprocess`, `xml.etree` | — |
| `git` | 2.50.1, measured at `/usr/bin/git` | a system tool, not a Python dependency. One check uses it, and its absence skips that check (`NFR11.2`) |

`requirements.txt` stays at 27 exact pins, and this unit adds none.

## Sources

- `aidlc/spaces/default/codekb/aidlc-trial/technology-stack.md` — the reverse-engineered baseline at
  `ace5e59`: one interpreter (3.9.25), zero third-party libraries, no test framework. It is stale,
  because the project now has 27 pins, pytest 9.1.1 and 423 tests. Its record that the spike imports
  only `random` and `dataclasses` still holds, and that is what makes `D4`'s `-I` run safe.
- `./security-requirements.md` — `NFR3.4`, `NFR8.1`, `NFR9.2`, `NFR9.3`, `NFR10.2`, `NFR11`,
  `NFR13.2`, `NFR13.3`, `NFR13.6`, `NFR15.1`.
- `../functional-design/rules.md` — `BR6.4`, `BR8.1`, `BR8.2`, `BR8.5`, `BR8.7`, `BR9.1`–`BR9.5`,
  `BR10.1`; `../functional-design/functional-design-questions.md`, whose closing note assigns the
  shuffle mechanism to this stage.
- `<record>/inception/contract-design/contract-summary.md` — `C1` (frozen), `C15`.
- `<record>/construction/harnesses/nfr-requirements/tech-stack-decisions.md` — `D7`, the progress
  pattern, and the stale-baseline table.
- `pyproject.toml`, `requirements.txt`, `tests/harnesses/test_determinism.py` (check 61's environment
  and its 1,500 s timeout).
- **PyPI JSON API, fetched 2026-09-28:** `pytest-randomly` (5.0.0, `requires_python >=3.10`,
  `pytest>=8`, uploaded 2026-09-01) and `pytest-random-order` (1.2.0, MIT, uploaded 2025-06-22). Both
  descriptions were read for their default behaviour.
- **Executed under `/tmp/u8nfr/`:** the timing run, the spike probes, the ruff and mypy runs on the
  spike copy, the git probes, and the `D1` prototype.

## Assumptions & Open Questions

- **The two seed literals of `D2` are chosen at code generation.** Any two distinct integers serve.
  They are recorded in the script and in the README.
- **The 13-minute cost of `D2` is an extrapolation** from one measured default pass of 392 s. This
  unit's own tests add to it, within `NFR9.4`'s budget, decided at `Q1`.
- **`D1`'s reproducibility holds on the pinned interpreter.** `random.Random.shuffle` is stable across
  the 3.11 and 3.12 releases this project supports. A different interpreter may give different
  orderings for the same seed, and an order-free suite is green under every ordering anyway.
