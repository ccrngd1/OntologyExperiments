# Security and Quality Design — unit `verification`

This unit is kind `library`. Its one non-functional risk is **verification integrity**: a check that
stays green while proving nothing. That happens when one path is compared with itself, when a gate
cannot fail, when a scan walks only part of the tree, or when a pin is not shown by history to precede
the change. Each design item below answers one or more of the 61 `NFR` sub-requirements in
`security-requirements.md`. Each item names the check that proves it, and the way that proof could
itself be wrong. The four service-shaped design documents are not produced (`produces_kinds`).

Nothing in `meaninggate/verification/` opens a network connection, holds a credential, builds a SQL
string, or writes a file. The one writer this unit adds is to the repository's history, through two
commits made by the human (`SD1`).

Two points needed a human decision, in `nfr-design-questions.md`. Both were answered on 2026-09-28 with
the recommended option, and each dependent item cites its decision.

| Item | Pattern | Answers |
|---|---|---|
| `SD1` | The reference pin as two ordered commits, with ancestry read by read-only git plumbing | `NFR5.5`, `NFR9.2`, `NFR9.3`, `NFR9.5`, `NFR10.2`, `NFR11.2`, `NFR12.1`, `NFR13.4` |
| `SD2` | The U3 change: two identity fields and `manifest_identifier`, from one call site, guarded against U4 | `NFR3.1`, `NFR3.5` |
| `SD3` | One shared AST scanner, walking the whole runtime tree, with a planted control for every scan | `NFR1.1`, `NFR1.2`, `NFR3.4`, `NFR6.3`, `NFR7.1`, `NFR9.1`, `NFR12.3` |
| `SD4` | The package-wide import graph and import purity: a static half and a fresh-interpreter half | `NFR8.3`, `NFR11.1`, `NFR13.5` |
| `SD5` | The SQL-role scan: an allowlist by role, set equality, non-vacuity, and the fixed-text rule | `NFR3.7` |
| `SD6` | The negative-control register: an enumerated universe, a refusing loader, one JUnit child | `NFR13.6`, `NFR9.4` |
| `SD7` | `C15` construction: one settle site, allowed states per row, a FAIL-only count, rows by mode | `NFR4.6`, `NFR4.7`, `NFR8.4`, `NFR12.2`, `NFR14.1`, `NFR14.2` |
| `SD8` | The distribution as exact decimals, undefined rather than zero, and literal expectations | `NFR6.2`, `NFR6.3`, `NFR7.1`, `NFR7.2`, `NFR7.3`, `NFR7.4`, `NFR7.5`, `NFR7.6` |
| `SD9` | Correctness against the oracle: exact, by identity, every field accounted for, proved able to fail | `NFR3.1`, `NFR3.2`, `NFR3.3`, `NFR3.6`, `NFR4.2` |
| `SD10` | Identity as a provenance multiset, re-executed, and across fresh interpreters | `NFR2.1`, `NFR2.2`, `NFR2.3`, `NFR2.4`, `NFR2.5`, `NFR4.1` |
| `SD11` | The shape row in exact rational arithmetic, bound to the calibrated world size | `NFR5.1`, `NFR5.2`, `NFR5.3`, `NFR5.4` |
| `SD12` | `C6` and `C14`: one integrity function for both records, and the identifier match | `NFR4.3`, `NFR4.4`, `NFR4.5`, `NFR6.1` |
| `SD13` | Test-run independence: the shuffle hook, the order command, inherited child environments | `NFR8.1`, `NFR8.2`, `NFR9.4`, `NFR10.1`, `NFR13.1`, `NFR13.2`, `NFR13.3`, `NFR13.7` |
| `SD14` | Progress on stderr, off by default, passed through to the gate | `NFR15.1` |

## `SD1` — The reference pin as two ordered commits

Functional-design `Q1` chose two ordered trunk commits. `AC9.5.1` is a property of history, so code
generation cannot satisfy it alone. Code generation stops once commit 1's content passes, and the human
makes the commit. Only then does the rename begin.

**Commit 1, the pin.** It contains exactly these U8 files:

| File | Holds |
|---|---|
| `meaninggate/verification/__init__.py` | The lazy surface. At this commit it exports only `PinnedReferenceOutput` and `PINNED_REFERENCE_OUTPUT` |
| `meaninggate/verification/reference_output.py` | `PinnedReferenceOutput` and its one literal value. It holds the digest, the six rates as decimal strings, the six denominators, the descending order, `"3.38"`, the band `("2.87", "4.05")`, the two interpreters, pristine blob `38a09ac9…`, and both paths |
| `tests/verification/__init__.py` | Empty |
| `tests/verification/_static_scan.py` | The complete shared scanner (`SD3`). `BR8.2` is its first consumer |
| `tests/verification/_git.py` | The one read-only git helper (`D3`), with the scratch-repository builder and its throwaway identity |
| `tests/verification/test_reference_pin.py` | `BR8.1` (the digest, and exactly one of the two paths, `NFR9.5`); `BR8.3` (constants parsed from stdout, and the drift guards against U3's `REFERENCE_RATES` and `SPREAD_RATIO_BAND` by name); `BR8.8` (the perturbed copy); `BR8.2` (never imported); `BR8.5` (ancestry, with its scratch-repository controls) |

Commit 1 also carries these unchanged:

- `six-denial-rates.py` at the repository root, byte-identical to blob `38a09ac9…`;
- `pyproject.toml`'s four exclusion entries;
- U1's two guard tests.

Everything U1 to U7 built must be in commit 1 or an earlier commit, because the pin's tests import
`meaninggate` and run under `pyproject.toml`'s pytest configuration. Today that means all of
`meaninggate/`, all of `tests/`, `pyproject.toml`, `requirements.txt`, `LICENSE`, `README.md` and
`.gitignore`, all of which are untracked. What else the human stages with it is the human's call.

**The stop point.** Code generation stops when all of these hold, with the spike still staged and
pristine:

1. `tests/verification/` passes, and the ancestry test reports `SKIPPED` with the reason "the pin
   commit is not yet in history, and the file is pristine".
2. The full default selection passes, including check 61.
3. `ruff check`, `ruff format --check` and `mypy` are green.
4. The working tree's cache listing is unchanged.

After the human commits, code generation re-runs `test_reference_pin.py`. The ancestry test must now
report `PASS`, with the pin commit equal to `HEAD`, before any commit-2 edit is made. A `SKIPPED` there
means the commit did not contain the pin.

**Commit 2, the rename and the rest of the unit.** It is made after commit 1, and it contains:

- the rename to `meaninggate/verification/reference_six_denial_rates.py`, as a byte-identical move
  first. The name is importable and matches U1's glob.
- the `BR8.6` comment on the `n_lines = random.choices(...)` statement, with its check and a control
  copy that lacks the comment.
- the 17 lint findings (12 `E741`, 3 `E501`, 2 `E702`, re-measured at this stage) and the format
  difference, fixed in the renamed file, with the digest green after each.
- the four exclusion entries removed from `pyproject.toml`. `force-exclude` and `aidlc/**` stay.
- U1's two expiring guard tests deleted (`BR8.7`).
- `test_gitignore_does_not_hide_the_evidence` re-keyed to the post-rename path. Left as it is, it would
  assert that a path which no longer exists is not ignored, and it would pass however `.gitignore`
  changed. This addition goes beyond `BR8.7`'s text.
- everything else in this design, including the U3 change (`SD2`).

Splitting commit 2 further is the human's choice. Every later commit keeps the digest green, and every
later commit descends from commit 1.

**How the ancestry check reads history.** All reading goes through `_git.py`, which calls
`git --no-optional-locks -C <root>` and uses only these plumbing commands:

1. **Preconditions.** Each failure is a `pytest.skip` naming what is missing (`NFR9.2`, `NFR11.2`):
   - `shutil.which("git")` finds git;
   - `rev-parse --is-inside-work-tree` is true;
   - `--show-toplevel`, resolved, equals the root;
   - `--is-shallow-repository` is `false`.
2. **Find the pin commit P.** `rev-list --reverse HEAD -- tests/verification/test_reference_pin.py`
   gives the first commit whose tree has the check. `ls-tree P -- six-denial-rates.py` must then give
   the pristine blob.
3. **Check every commit that touches the file.** `rev-list HEAD -- <pre-path> <post-path>` lists them.
   A commit whose pre-path blob is not pristine, or which has the post-path, must differ from P, and
   `merge-base --is-ancestor P C` must hold for it.
4. **Check the index and the working tree.** `ls-files -s` gives the index state, and `hash-object`
   without `-w` gives the working-tree state. If either holds a modified or moved copy while P is
   absent, that is `FAIL`: "modified before the pin was committed". If P is absent and both are
   pristine, the check skips.

The helper removes `GIT_DIR`, `GIT_WORK_TREE` and `GIT_INDEX_FILE` from the child environment. It also
sets `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_CONFIG_NOSYSTEM=1`, so a developer's hooks and signing
configuration never run.

**Check.**

- **Digest.** `sys.executable -I -B <path>` runs from `tmp_path`, with the return code, empty stderr
  and a sha256 over the raw stdout bytes asserted. It was re-measured at this stage: `096eb20d…1783ee7`,
  stderr 0 bytes, `hash-object` equal to `38a09ac9…`.
- **Digest control.** The perturbed copy must give a different digest (`BR8.8`).
- **Ancestry controls.** Each runs in a scratch repository under `tmp_path` with the throwaway
  identity, and a scratch commit's author is asserted to be that identity (`NFR12.1`):
  - pin then rename: `PASS`;
  - modified in a commit before the pin: `FAIL`;
  - pin and change in one commit: `FAIL`;
  - modified in the working tree with no pin: `FAIL`;
  - depth-1 clone: skip;
  - archive: skip;
  - archive inside another repository: skip;
  - no `git` on `PATH`: skip naming `git`.
- **Read-only.** The bytes and mtime of `.git/index` are unchanged after the check (`NFR9.3`).
- **One call site.** The scanner finds exactly one `subprocess` call site for git, in `_git.py`.

**How the proof could fail.** A P chosen by commit message rather than by the tree would accept a pin
commit that lacks the check, which is why P is found by path. A test that skips on every machine would
look green, which is why the after-commit re-run must show `PASS`, not `SKIPPED`. And an ancestry test
that ran only against the real repository would never exercise its `FAIL` branch. The scratch-repository
controls exist for that.

## `SD2` — The U3 change

This is owed to U3, by functional-design `Q2` and NFR-requirements `Q2`. It is made in U8's commit 2,
under `C4`'s additive rule, and needs no `schema_version` bump. The manifest goes from 11 top-level
fields to 14. `field_count` stays derived from `MANIFEST_TOP_LEVEL_FIELDS`, so there is still one
declaration.

- **The single site of the values** is the one `accumulator.record_root_cause(...)` call in
  `SyntheticWorldGenerator.generate()`, currently `generator.py:179`. That is where the absent health
  system is chosen and where the root-cause sentence already lives. The call gains two arguments:
  - `root_cause_relation=ROOT_CAUSE_RELATION`, a new module literal in `generator.py` equal to
    `"authorization_request_for_cohort_member"`;
  - `accountable_party_identifier=absent_health_system.health_system_identifier`, for example
    `HS0007`.
- **`manifest_identifier`** is built in `ManifestAccumulator.close()` from inputs the accumulator
  already holds: `f"ground-truth-manifest:seed-{seed}:claims-{claims}"`, where `claims` is the recorded
  `claims` count. It is deterministic, so `TC-7`'s byte-identical reruns still hold. `BR1.6` treats it
  as envelope, so its form only needs to be deterministic and distinct per request.
- **The shape change is confined to `manifest.py`.** Four places change:
  1. `MANIFEST_TOP_LEVEL_FIELDS` gains the three names.
  2. `GroundTruthManifest` gains the three fields.
  3. `_build_payload` writes them.
  4. `read()` adds them to its `required` tuple. A stale 11-field manifest in a working tree then fails
     as `ManifestMalformed`, naming the missing field, so a stale oracle is loud rather than a failed
     attribute lookup.

  ```python
  def record_root_cause(
      self,
      root_cause: str,
      accountable_party: str,
      *,
      root_cause_relation: str,
      accountable_party_identifier: str,
  ) -> None: ...
  ```

- **Decided `Q2`, option A.** The same change passes the resolved claim count into the recorded
  parameters, as `replace(parameters, claim_count=claim_count).as_recorded()` at `generator.py:189`. It
  was measured at this stage: a 400-claim request records `generator_parameters.claim_count` as
  `20000` beside `counts.claims` of `400`. So `BR1.6`'s claim-count comparison would fail every
  small-world verification.
- **The drift guard** lives in `tests/verification/test_manifest_identity.py`, beside the comparison
  that needs the equality. `tests/synthetic_data/` imports nothing from `meaninggate.ontology` today,
  and it stays that way. The guard makes two assertions:
  - `generator.ROOT_CAUSE_RELATION == ExpectedRelation.AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER.value`;
  - through `SD3`, that neither `generator.py` nor `manifest.py` imports `meaninggate.ontology`.

  Without the second assertion, a U3 literal imported from U4 would make the equality a tautology.
  That is U5's precedent in check 46.
- **Existing U3 tests that change: one.**
  `test_manifest.py::test_a_zero_denominator_yields_null_with_a_reason` calls
  `record_root_cause("none", "none")` positionally, and gains the two keyword arguments.
  - `test_field_count_matches_the_actual_field_count` is unchanged and now asserts 14.
  - `test_a_complete_manifest_reads_cleanly` is unchanged and now round-trips the new fields.
  - Every other U3 test is untouched, since no other test constructs an accumulator or a manifest.
- **New U3 tests**, in `tests/synthetic_data/test_manifest.py`:
  - `accountable_party_identifier` names a health system the world holds, and that health system is
    the one the world's notification cohort omits. This is read from the world's records, which is a
    route independent of the accumulator.
  - `manifest_identifier` is equal across two generations at one seed, and differs across seeds.
  - `read()` refuses a payload missing each of the three fields, with one control per field.

**Check.** U3's suite passes with the one edited test. The drift guard fails when the literal is edited,
and the control is a scratch copy of the literal. `SD9`'s identity comparison passes at seeds 3, 7 and
42, where functional design measured the sentence and the name disagreeing.

**How the proof could fail.** If U3 imported the relation from U4, the guard would pass by construction,
which is why the absence of that import is asserted too. And if `read()` did not require the new fields,
an old manifest would reach `SD9` and fail on a missing attribute, far from the cause.

## `SD3` — One shared AST scanner

`D6` puts every static scan in `tests/verification/_static_scan.py`. That module is not collected,
because its name does not match `test_*.py`. Every scan takes source text, so a planted control goes
through the same function as the real tree, with no file written.

- **What it walks.** `iter_modules(root, exclude)` enumerates `meaninggate/**/*.py` from disk. The two
  reference paths are excluded by their recorded paths, from `PinnedReferenceOutput`, never by a
  filename pattern. A third name would therefore be scanned and flagged, loudly. `tests/**` is walked
  only by `BR8.2`'s scan.
- **What counts as runtime.** The whole syntax tree, function-local code included. Only the body of an
  `if TYPE_CHECKING:` block is excluded, and its `else` is kept. Docstrings are excluded by node
  identity: the first `Expr` of a `Module`, `ClassDef` or `FunctionDef`.
- **The scans it serves:**

| Scan | Rule | Flags |
|---|---|---|
| `runtime_imports` and `import_closure` | `BR9.1`, `BR1.2`, `NFR11.1` | `Import` and `ImportFrom`, with relative imports resolved, plus the parent packages each import executes |
| `sql_sites` | `BR9.2` (`SD5`) | construction, execution and driver-import sites |
| `broad_handlers` | `NFR3.4` | bare `except`, and `except` naming `Exception` or `BaseException`, alone or in a tuple |
| `nondeterminism_calls` | `NFR1.1`, `BR9.3` | calls into global `random`, `uuid`, `time`, and `datetime.now` or `today` |
| `file_writes` | `NFR9.1` | `open` in a write, append or exclusive mode; `write_text`, `write_bytes`, `os.replace`, `tempfile` |
| `answer_value_reads` | `NFR6.3`, `NFR12.3` | any `.answer_value` not the direct argument of an `extract_rate` call, any `.prose` read, any regular-expression call applied to `answer_value` |
| `literal_assignment` | `NFR7.1` (`BR6.7`) | the two expectation names assigned from anything but a `Constant` |
| `state_assignments` | `NFR4.7` (`SD7`) | any `derive_check_state` call or `CheckResult(` construction outside `settle`; any `IfExp` or `BoolOp` choosing between `CheckState` members |
| `reference_mentions` | `BR8.2`, `NFR13.4` | an import of either reference name; an `importlib` or `runpy` call with either as a literal |

- **Scope of `BR9.3`.** `BR9.3` says this unit's modules "reach" no model client and no clock. Its
  static half is scoped to this unit's **own** syntax trees: their direct imports and calls. It is not
  scoped to their closure. Measured at this stage: `meaninggate/foundations/__init__.py` imports
  `model_client` eagerly, and `model_client` imports `time` and holds a function-local
  `import boto3`. So every module that imports `run_record` or `output_vocabulary` has `model_client`
  in its static closure. A closure-scoped scan would fail every verification module. The "reach" half
  is `SD4`'s fresh-interpreter check, which asserts that nothing is constructed and no clock is read.

**Check.** Each scan has a planted control, fed as source text:

- `random.random()`, `uuid.uuid4()` and `time.time()`, each inside a function body. A scan of
  module-level statements only would miss all three.
- `import x` and `from x import y` forms of U3's accumulator.
- `except Exception:` and `except (ValueError, BaseException):`.
- `open(p, "w")`, `Path.write_text`, `os.replace` and `tempfile.mkstemp`.
- `re.search` over `answer_value`, and a `.prose` read.
- an expectation assigned from a function result.
- `importlib.import_module("six-denial-rates")`.

Each control is also placed inside an `if TYPE_CHECKING: ... else:` branch, where it must still be
flagged.

**How the proof could fail.** A walker that skipped function bodies, that treated `else` as
type-checking, or that matched strings with a regular expression would stay green on a violating tree.
The function-local and `else`-branch controls are the tests for the first two failures, and `D6`
rejects regular expressions outright. A docstring exclusion keyed by position rather than by node
identity would exclude a real string, which is why the docstring rule is keyed by node identity.

## `SD4` — Package-wide import graph and import purity

- **`BR9.1`, static half.** The graph covers the 44 modules of `meaninggate/` today, counted
  mechanically. For every module outside `meaninggate/runner/` and outside the ungoverned module itself,
  `import_closure` must not contain `meaninggate.harnesses.ungoverned`. **Measured at this stage:** no
  module reaches it, and no module imports it directly. The reverse half ("every importer lies in the
  runner package") is therefore vacuous until U9 exists. Its planted importer outside `runner/` is what
  proves it can fail today.
- **`BR9.1`, runtime half.** A fresh `sys.executable -B` interpreter imports each root. In one child,
  it prints the root and whether the ungoverned harness is in `sys.modules`. The dynamic
  `import_module(f"{__name__}.{module_name}")` in each lazy `__init__` is invisible to the static half
  and visible to this one, which is why both halves exist.
- **`BR9.4` and `NFR13.5`.** A fresh interpreter does four things:
  1. records `random.getstate()`;
  2. patches `boto3.client` and `boto3.session.Session.client` to raise;
  3. imports every enumerated module except the reference path;
  4. asserts the state is equal and that nothing raised.
- **`NFR8.3`.** A fresh interpreter patches `time.time`, `datetime.datetime.now` and `boto3.client` to
  raise, and imports `meaninggate.verification`. It then asserts that no `meaninggate.harnesses*` key
  and no reference module is in `sys.modules`.
- **`NFR11.1`.** Every import of a verification module or of `tests/verification/` must resolve to one
  of four origins:
  - the standard library (`sys.stdlib_module_names`);
  - `meaninggate`;
  - `pytest`;
  - a distribution named in `requirements.txt`.

**Check.**

- A planted scratch module importing the ungoverned harness is flagged by both halves.
- A planted import-time reseed makes `BR9.4` fail.
- A scratch copy with an import-time clock read makes `NFR8.3` fail. This is `NFR8.3`'s own control.
- A planted `import requests` makes `NFR11.1` fail.

**How the proof could fail.** A static-only graph would miss the lazy `__init__`, and a runtime-only
check would miss an import on a code path that no import executes. A purity check that imported only
the package roots would never execute a submodule's import-time code, which is why every enumerated
module is imported.

## `SD5` — The SQL-role scan

- **The allowlist is by role, and each role is asserted by set equality:**
  - **Construction**, decided `Q1` option A: `semantic_layer/compiler.py`, `semantic_layer/predicates.py`,
    `synthetic_data/warehouse.py`.
  - **Execution:** `semantic_layer/executor.py`, `harnesses/ungoverned.py`,
    `synthetic_data/warehouse.py`.
  - **Runtime driver import:** `synthetic_data/warehouse.py`.
- **Non-vacuity.** Every allowlisted module must hold at least one site of its role, so a module whose
  site is deleted fails the allowlist rather than shrinking it silently. The scan excludes
  `meaninggate/ontology/**` by directory glob, which removes SPARQL, and it excludes docstrings.
- **What a site is.**
  - A **construction site** is a `JoinedStr`, or a `BinOp` with `+` or `%`, whose literal fragments
    contain one word of a closed keyword tuple: `SELECT`, `INSERT`, `UPDATE`, `DELETE`, `CREATE`,
    `DROP`, `ALTER`, `SET`, `WITH`, `FROM`, `WHERE`, `PRAGMA`, `ATTACH`, `COPY`. The words are
    upper-case, matched on word boundaries.
  - An **execution site** is a call to an attribute named `execute`, `executemany`, `sql` or `query`.
  - A **driver import** is a runtime `import duckdb`.
- **Measured at this stage**, with a prototype of these definitions over today's tree:
  - Construction sites were in `compiler.py` (4), `predicates.py` (2) and `warehouse.py` (5).
  - Execution sites were in `ungoverned.py` (2), `executor.py` (2) and `warehouse.py` (4).
  - Driver imports were in `warehouse.py` (3), all function-local. `ungoverned.py`'s import of the
    driver sits under `TYPE_CHECKING`.
  - `BR9.2`'s recorded construction list therefore disagrees with the tree twice. `predicates.py`
    constructs SQL and is not listed. `ungoverned.py` is listed and constructs none, because the model
    authors its SQL. That disagreement is `Q1`.
- **The fixed-text rule (`BR9.2`, as fixed after review R-1).** In the warehouse's role, the first
  argument of every execution-family call must be fixed text. The permitted forms are a `Constant`, an
  f-string or `+` of permitted parts, an attribute of a permitted base, and a call whose callee and
  every argument are permitted. A generator expression is permitted when its element and iterables are.
  A name is resolved like this:

  ```python
  def name_is_fixed_text(
      name: str, scope: FunctionScope, seen: frozenset[str] = frozenset()
  ) -> bool:
      """One Name inside an execute-family call's first argument (BR9.2)."""
      if name in scope.parameters or name in seen:
          return False  # a parameter, or a binding that refers to itself
      if name in scope.local_bindings:  # assignments, for and comprehension targets
          return all(
              is_fixed_text(bound, scope, seen | {name})
              for bound in scope.local_bindings[name]  # a value, or a loop's iterable
          )
      return name in scope.module_names  # module-level assignment, def, class, import
  ```

  - `self`, `*args`, `**kwargs` and every other parameter are never permitted.
  - Nor is a `with ... as`, `except ... as` or walrus binding. They are absent from `local_bindings`,
    and they are not module names.
  - Builtins are not permitted either.
- **This is broader than `BR9.2`'s enumerated forms, and it has to be.** `BR9.2` allows "literals,
  module-level names, and names bound by a `for` target". Measured: that rule taken literally flags two
  real warehouse sites. `connection.execute(ddl())` at line 252 is a call. `placeholders`, at line 254,
  is a local assigned from `", ".join("?" for _ in _DDL_COLUMNS)`. Both are built only from module
  literals, so the transitive rule above is the faithful reading of `Q5`'s answer: "built only from
  module-level literals, never from a function parameter". The prototype flags neither real site.

**Check.** Four planted controls are flagged:

- a call built from a function parameter;
- a call built from a loop variable over a function parameter;
- a local assigned from a parameter and then executed;
- `c.execute(self.sql)`.

A loop over a module-level tuple of pairs is not flagged, and neither is the real warehouse module.
The prototype showed exactly this at this stage. A planted `execute` in a scratch module outside the
allowlist is flagged. Removing the only site from a copy of an allowlisted module fails non-vacuity.

**How the proof could fail.** An allowlist checked as a subset would pass when a role's module stopped
constructing, which is why the lists are compared by set equality. A keyword match on lower-case words
would flag error messages. The keyword tuple is upper-case only, and the measured tree carries no
false hit.

## `SD6` — The negative-control register

- **Where it lives.** The literal table is `tests/verification/negative_control_register.py`, with
  entries of `NegativeControlRegisterEntry`. It is read only by `test_negative_control_register.py`.
- **The universe is enumerated mechanically, and never typed in (`BR10.2`).** It has four parts:
  1. **Rows.** The `CheckIdentifier` members whose allowed states include `FAIL`. That is 12 of 14:
     the two `REPORTED` rows can never fail.
  2. **Exception classes.** Every class under `meaninggate/**`, the reference excepted, that derives
     transitively from `Exception` in the syntax tree. The scan resolves names through the module's
     imports and through the builtin exception names. **Measured at this stage: 45**, before U8 adds
     its own. The same enumeration is also taken at runtime, by `issubclass` over every module imported
     in a fresh interpreter, and the two sets must be equal. The two routes are independent. Both gave
     45 here.
  3. **U8's suite assertions.** Every top-level `test_*` function in `tests/verification/test_*.py`,
     enumerated by AST, that no entry names as its negative control. So every U8 test is either a
     classified subject or somebody's control, and never neither.
  4. **Check 61**, by exact node ID, as the suite assertion behind `BR9.6`. It is implemented in U6's
     tree, and its control is inline.
- **Other units' tests enter only as controls.** U5's check 3, U4's gate tests and U5's shape tests
  are not members of this universe. An entry naming one of them as its subject would be stale under
  `BR10.2`. So `BR1.9`, `BR3.4` and `BR4.5`'s "registered rather than duplicated" is met this way: such
  a test appears only as the negative-control identifier of a universe member.
- **The loader refuses before any child starts.** It refuses an entry in five cases:
  - it is a gate with a null control, or not a gate without a reason;
  - its subject is duplicated;
  - its control carries `live_model`;
  - its runnable control is in `SUITE_SPAWNING_NODE_IDS`.

  `SUITE_SPAWNING_NODE_IDS` is a committed literal of exact node IDs (`NFR13.6`). Today it has one
  member, check 61. U8's code generation adds its own two spawning tests: the register runner itself,
  and U8's reverse-order run (`NFR13.1`). Both spawn a child that contains the register runner, so
  naming either as a control would recurse. That follows `NFR13.6`'s rule that a new spawning check is
  added to the list. Each member is asserted to resolve, by AST, to a real top-level test function, so
  a renamed check 61 makes the list stale loudly.
- **One child reads `--junitxml` (`D7`, `D8`, `NFR13.7`).**

  ```python
  def register_child_argv(node_ids: tuple[str, ...], tmp: Path) -> list[str]:
      return [
          sys.executable, "-B", "-m", "pytest", "-p", "no:cacheprovider",
          "--basetemp", str(tmp / "basetemp"),
          "--junitxml", str(tmp / "register.xml"), "-q", *node_ids,
      ]
  ```

  It runs with `cwd` set to the root and the parent's environment inherited, with the root prepended to
  `PYTHONPATH`. `xml.etree.ElementTree` then parses the output. Each runnable node ID maps to one
  `(classname, name)` pair: the path's `/` becomes `.`, without `.py`, and the name follows `::`. The
  row passes only if all four hold:
  1. each entry matches **exactly one** `testcase`;
  2. that `testcase` has no `failure`, `error` or `skipped` child;
  3. the number of `testcase` elements equals the number of runnable entries;
  4. the return code is 0.

  **Measured at this stage** in a scratch tree under pytest 9.1.1:
  - a run with one skipped test returned 0, so the return code alone would accept a skip;
  - a parametrized ID expanded to two `testcase` elements, which is why the count is compared;
  - an unknown node ID returned 4 with a written, empty XML.
- **Cost (`NFR9.4`).** The child re-runs every registered control. A control behind the default-size
  20,000-claim module fixture costs about 94 s of setup on its own. `test_correctness.py`'s
  `production` fixture is the known case. So **a register control is always the cheapest test that
  proves its member can fail, and never one that builds the default world**. U8's own small-world
  `BR1.9` control is the control for the two correctness rows. The child's wall time, from the XML's
  `time` attribute, is stated in the code summary.

**Check.**

- A planted register that names check 61 as runnable is refused, and no child starts.
- A planted register with one stale entry and one unclassified exception class fails, naming both.
- A planted control that skips fails.
- A planted unknown node ID fails, naming it.

**How the proof could fail.** A universe typed as a literal list would let a new exception class ship
unclassified, which is why it is enumerated, and enumerated by two routes. A child judged by its return
code would pass on skips. A count taken over entries rather than over `testcase` elements would pass a
parametrized control with one bad case.

## `SD7` — `C15` construction

- **Tokens are never computed from a boolean.** `report.py` holds the only call to
  `derive_check_state` in this unit, and the only construction of `CheckResult`:

  ```python
  def settle(identifier: CheckIdentifier, finding: Finding) -> CheckResult:
      """The one call site of derive_check_state in meaninggate/verification/."""
      state = derive_check_state(
          could_not_run=finding.could_not_run_reason is not None,
          carries_a_verdict=CARRIES_A_VERDICT[identifier],
          passed=not finding.differences,
      )
      return CheckResult(
          check_identifier=identifier,
          name=finding.name,
          state=state,
          expected=finding.expected,
          observed=finding.observed,
          details=finding.details,
      )
  ```

  - A check module returns a `Finding`, which holds its differences, its details and an optional
    reason it could not run. It never returns a state.
  - `CARRIES_A_VERDICT` is a literal table in `catalogue.py`, keyed by identifier. The distribution
    row and the prose row map to `False`. So `REPORTED` is reachable only on those two rows, and
    `PASS` and `FAIL` never are.
  - `SD3`'s `state_assignments` scan enforces the single site.
- **Every row is validated at construction.** `CheckResult.__post_init__` calls this
  (`BR11.2`, `NFR4.6`, `NFR14.1`):

  ```python
  _TOKEN_WORD = re.compile(r"\s*(PASS|FAIL|REPORTED|SKIPPED)\b")
  _PRINTABLE_ASCII = re.compile(r"[\x20-\x7e]*")


  def refuse_malformed_row(row: CheckResult) -> None:
      """Called from CheckResult.__post_init__ (BR11.2, NFR4.6, NFR14.1)."""
      if not row.details:
          raise CheckResultRefused(f"{row.check_identifier.value}: no detail line")
      for text in (row.name, row.expected, row.observed, *row.details):
          if not _PRINTABLE_ASCII.fullmatch(text):
              raise CheckResultRefused(f"not printable ASCII: {text!r}")
      if any(_TOKEN_WORD.match(detail) for detail in row.details):
          raise CheckResultRefused("a detail line begins with a token word")
      if row.state not in ALLOWED_STATES[row.check_identifier]:
          raise CheckResultRefused(f"{row.state.value} is not allowed on this row")
  ```

  Beyond the snippet, `expected` and `observed` may be empty only on a `SKIPPED` row. Figures reach a
  detail line already formatted: the spread to two places, and rates from their `Decimal`
  (`NFR14.2`).
- **`failed_count` counts `FAIL` only.** It is a property:
  `sum(1 for row in self.checks if row.state is CheckState.FAIL)`. `REPORTED` and `SKIPPED` never
  count (`BR11.3`).
- **The row set by mode.** It is two literal tuples in `catalogue.py`, in `CheckIdentifier`
  declaration order, which is the catalogue order:

| Row | `full_run` | `model_free` |
|---|---|---|
| `governed_answer_matches_ground_truth_manifest` | evaluated | — |
| `governed_claim_path_matches_ground_truth_manifest` | — | evaluated |
| `governed_claim_set_reproducible_across_runs` | evaluated | — |
| `governed_claim_path_reproducible_across_evaluations` | — | evaluated |
| `governed_claims_carry_four_part_provenance` | evaluated | `SKIPPED` |
| `validation_gate_could_not_run` | only on a `VALIDATION_ERROR` | only on a `VALIDATION_ERROR` |
| `validation_gate_rejects_each_seeded_violation` | evaluated | evaluated |
| `validation_gate_accepts_clean_data` | evaluated | evaluated |
| `six_definitions_match_ground_truth_manifest_exactly` | evaluated | evaluated |
| `six_definitions_keep_reference_shape` | evaluated or `SKIPPED` (`BR4.4`) | evaluated or `SKIPPED` |
| `ungoverned_run_record_well_formed_and_complete` | evaluated | `SKIPPED` |
| `refusal_evaluation_results_well_formed` | evaluated or `SKIPPED` (`BR7.1`) | evaluated or `SKIPPED` |
| `ungoverned_distribution_against_thesis_expectation` | `REPORTED` | `SKIPPED` |
| `governed_prose_identity_across_runs` | `REPORTED` | `SKIPPED` |

  Each mode emits 11 rows, or 12 when a gate run returns `VALIDATION_ERROR`. The assembler asserts
  that the emitted identifiers equal the mode's tuple, with `validation_gate_could_not_run` inserted
  exactly when a gate run returned that outcome, and that no identifier appears twice.
  `ThesisOutcome.NOT_EVALUATED` holds if and only if the mode is `model_free`, and `distribution` is
  `None` if and only if the mode is `model_free`. `VerificationReport.__post_init__` asserts both.
- **The model-free path constructs no client (`NFR8.4`).** `W2` takes only
  `GovernedClaimPathHandles`, whose parts are U5 and U4 objects, and declares no parameter through
  which a model client could arrive.
- **No prose leaves in a row (`NFR12.2`).** Error iterations are counted by `error_class`. No detail
  line interpolates `answer_value`, `.prose` or a provider message.

**Check.**

- A report of only `PASS`, `SKIPPED` and `REPORTED` rows has `failed_count` 0. Adding two `FAIL` rows
  gives 2.
- A row with no details, with a detail beginning `PASS`, with `é`, or with `\n` is refused.
- A `PASS` on the distribution row is refused, and so is a `REPORTED` on a verdict row.
- A model-free `W2` run, with sockets refused and client construction patched to raise, yields exactly
  the model-free tuple and `not_evaluated`.
- A planted credential-shaped string in an ungoverned `answer_value` appears in no row string.
- A planted `state = CheckState.PASS if ok else CheckState.FAIL` is flagged by `SD3`.

**How the proof could fail.** A row type that accepted any state would let a verdict reach the
distribution line. The allowed-states table stops that at construction, not at rendering. A
`failed_count` computed by U9 would be a second implementation. `C15` keeps it on the report.

## `SD8` — The distribution

- **Selection.** Only `HarnessKind.UNGOVERNED` iterations are selected (`BR6.1`). Each one lands in
  exactly one of three classes: error, rated through `extract_rate`, or answered with no rate
  (`NFR6.2`). `DistributionObservation.__post_init__` asserts `C15`'s three count invariants, so an
  observation whose counts do not sum cannot be built.
- **Exact statistics.** Each rate becomes `Decimal(repr(rate))`. Distinct values, range, median and
  spread are computed over `Decimal` values. Each float field is set once, as `float(decimal)`, at
  construction.
  - Detail strings are formatted from the `Decimal`, never from the float.
  - Measured: `Decimal("41.4") - Decimal("23.1")` is `18.3`, while float subtraction gives
    `18.299999999999997`.
- **Undefined, never zero.** When `rated_run_count == 0`, the four statistics are `None`, and
  `statistics_undefined_reason` states the counts: "no ungoverned iteration stated a single rate:
  `E` error outcomes, `N` answers with no rate". `observed_distinct_value_count` is then 0.
  `__post_init__` asserts that the reason is set exactly when the rated count is 0, and exactly when
  all four statistics are `None`.
- **Expectations are literal.** `EXPECTED_DISTINCT_VALUE_COUNT = 5` and
  `EXPECTED_SPREAD_POINTS = Decimal("5.0")` are module literals, enforced by `SD3`.
- **The thesis outcome** compares `Decimal`s: at least 5 distinct values and a spread of at least 5
  points is `demonstrated`, and anything else, no rated runs included, is `not_demonstrated`. It is
  decided apart from every row.
- **Histogram and attribution.** Histogram buckets follow `BR6.5`, with even edges and one degenerate
  bucket. Query attribution follows `BR6.6`.
- **No single run is the result.** No public callable returns one `RunIteration`, or one answer, as the
  result (`NFR7.6`). An `inspect` test over `meaninggate.verification`'s public surface checks every
  return annotation.

**Check.** `NFR7.2`'s four cases:

- every rate 28.7 gives `not_demonstrated`, and `failed_count` is 0;
- exactly 5 values across 5.0 points gives `demonstrated`, which proves the boundary is inclusive;
- 4 values give `not_demonstrated`;
- a model-free run gives `not_evaluated`.

Further controls:

- 0 rated runs gives `None` and a reason.
- 23.1 and 41.4 give a spread of exactly `18.3`.
- The mockup's two histograms: 23.1 to 41.4 gives `22-26%` to `38-42%`, and 28.7 alone gives
  `28-30%`.
- Adding governed error iterations changes no count.
- Two rated iterations with one query text and two rates both count in
  `same_query_different_answer_count`.

**How the proof could fail.** A float implementation passes every case except the 18.3 control, which
is why that control exists. A zero spread over no rated runs would read as a degenerate distribution:
the 0-rated control is what separates "no data" from "no variance".

## `SD9` — Correctness against the oracle

- **The oracle is read, never produced.**
  - The manifest is read through U3's `read()`, with `expected_definitions` spelled by this unit, as
    the six names plus `dollars_at_risk` (`BR1.1`).
  - U3's five typed errors propagate. No `except` names them.
  - No verification module imports the accumulator, `write`, `serialize` or the generator's `generate`
    to obtain a manifest (`BR1.2`, `SD3`).
- **The four answer fields are compared exactly, by value and identity (`BR1.4`).**
  - The integers are compared first. The `repr` string is compared second.
  - The dollar figure is compared as an integer.
  - The finding's `expected_relation.value` is compared with `root_cause_relation`, and its
    `accountable_party` with `accountable_party_identifier` (`SD2`).
  - A null finding, or an undefined record, is a difference. An undefined governed rate fails, naming
    the metric and the word "undefined" (`NFR3.6`).
- **Six definitions, matched by this unit's spelling of the names, never by position (`BR1.8`).** An
  undefined value needs both sides undefined, with equal reasons (`NFR3.2`).
- **Every field is accounted for (`BR1.6`).** `ENVELOPE_FIELDS` is a literal mapping from field name
  to reason:
  - `schema_version`
  - `field_count`
  - `counts`
  - `generated_at_logical_time`
  - `root_cause`
  - `accountable_party`
  - `manifest_identifier`

  The compared fields are the four answer fields, `definitions`, `seed`, and
  `generator_parameters.claim_count` (decided `Q2`). `unaccounted` is the present fields minus the
  compared fields minus the envelope fields, and it must be empty. The accounted count must equal
  `field_count`. Today that is 11, and 14 after `SD2`.
  - **Measured caveat.** Until `SD2` lands, a manifest carries 11 fields. `BR1.6`'s list names three
    fields that are not yet written, so the accounting is taken over the fields actually present.
    That is `NFR3.5`'s wording.
- **Binding (`BR1.5`, `NFR4.2`).** A field counts as compared for an answer only if a claim of that
  answer is bound, by its full four-part provenance, to the record or finding that carries the field.
- **Proved able to fail (`BR1.9`, `NFR3.3`).** The control runs in two steps:
  1. A registry holding one mutated exclusion is handed to a real `MetricQueryExecutor` over a small
     world. The control first asserts that the mutation changes a numerator or denominator relative to
     the unmutated executor.
  2. Only then does it assert that the governed-rate row or the six-definition row is `FAIL`, with a
     non-zero difference.

**Check.** The controls:

- The string agrees but an integer differs: `FAIL`. The integers agree but the string differs: `FAIL`
  on that field.
- The manifest's definitions reordered: `PASS`.
- One side undefined: `FAIL`. Both sides undefined with different reasons: `FAIL`.
- A planted extra field fails, naming it.
- `field_count` off by one fails.
- An answer stating three of the four fields fails.
- A planted unbound claim is named by its marker.
- An empty governed cohort gives `FAIL`, with "undefined".
- One fixture per U3 typed error asserts that the error propagates and that no report exists.

**How the proof could fail.** A mutation that changes nothing would make the control pass vacuously,
which is why the first assertion comes first. A comparison scoped to the fields U8 knows about would
pass when U3 added one. Counting present fields against `field_count` makes a new field fail until it
is classified.

## `SD10` — Identity

- **Signatures (`BR2.1`, `NFR2.3`).** A `ClaimSetSignature` is the sorted tuple of four-part
  `ClaimProvenance` values, so it is a multiset. `canonical_text` is one line per provenance, with the
  four fields joined by a tab in a fixed order.
- **Re-execution (`BR2.5`, `NFR2.1`).** Each of the three model-free evaluations calls the executor's
  `compute` afresh. The rows are compared field by field, and the first differing field is named.
- **Fresh interpreters (`BR2.6`, `NFR2.2`).** Three `sys.executable -B` children, started with the
  `SD13` environment, each generate a small world from their seed. Each binds the governed cohort from
  its own world, evaluates the claim path, and prints `canonical_text`. The two same-seed outputs must
  be byte-identical, and the different-seed output must differ. The cohort identifier must appear in
  every child's output, and it must differ between the two seeds.
- **Four-part provenance (`BR2.8`, `NFR4.1`).** On a full run, every claim needs four non-empty parts,
  every marker must resolve to exactly one reference entry, and no entry may be unreferenced.
- **Prose identity (`BR2.4`, `NFR2.4`)** is `REPORTED` from `prose_rendering_digest`. The builder
  reads no `answer_value`, and `SD3` enforces that.
- **The live check (`BR2.7`, `NFR2.5`)** carries `live_model`, and the existing `addopts` deselects it.

**Check.**

- A counting wrapper around `compute` records three executions per metric.
- A stub executor that returns a different row order on each call makes the reproducibility row `FAIL`,
  naming the first differing field.
- Equal provenance with a different `claim_text` gives equal signatures.
- One changed `lineage_identifier` gives different signatures.
- One duplicated claim gives a different signature, which proves it is a multiset.
- Three four-part controls, each `FAIL` and naming its subject: an empty `lineage_identifier`, a marker
  resolving to two entries, and an unreferenced entry.
- A report holding the prose row with differing digests keeps `failed_count` unchanged.
- A collection test asserts that the live check is absent by default and present under `-m live_model`.

**How the proof could fail.** Comparing one evaluation with itself three times would pass under
row-order instability. The counting wrapper and the reordering stub are both needed to rule that out.
A different-seed control that shared a fixed cohort identifier could never differ, which is why the
cohort identifier is asserted to differ.

## `SD11` — The shape row, exactly

- **Exact arithmetic.** A rate is `Fraction(100 * numerator, denominator)`. A figure is
  `Fraction(Decimal(figure))`, read from `PINNED_REFERENCE_OUTPUT`'s decimal strings only (`BR8.3`).
  - A sub-result passes when `abs(rate - figure) <= 1`, with the boundary inclusive (`NFR5.1`).
  - The ordering is strictly descending in the pinned order, and an undefined rate fails it rather
    than sorting as zero (`NFR5.2`).
  - The spread ratio is a `Fraction`, compared with the band edges as `Fraction`s, and printed from the
    `Fraction` rounded half-even to two places (`NFR5.3`).
- **Bound to the calibrated size (`BR4.4`, `NFR5.4`).**
  - The world size is the resolved request claim count: `generation_request.claim_count`, or, when
    that is `None`, the literal `CALIBRATED_CLAIM_COUNT = 20_000`.
  - A drift guard compares that literal with `GeneratorParameters().claim_count`.
  - Off that size, the row is `SKIPPED`, naming 20,000, while `SD9`'s exact diff runs.

**Check.**

- Planted records exactly 1 point away pass, and records just beyond 1 point fail.
- A 2-point shift fails only its own sub-result.
- A swapped adjacent pair fails only the ordering.
- A spread outside the band fails only the spread.
- A 4,000-claim verification gives the shape row `SKIPPED` and the six-definition row evaluated.
- The drift guard fails against a scratch default of 4,000.

**How the proof could fail.** A float comparison misjudges one of the two boundary cases, which is why
the pair exists. A drift guard compared with U8's own constant would be a tautology, which is why it
compares with U3's default.

## `SD12` — `C6` and `C14`

- **One integrity function for both records.** `record_integrity_findings(read)` returns one detail
  line per violation, and it is used by the run-record row and the results row alike (`BR5.2`,
  `BR5.3`). It checks five things:
  - every iteration's `run_record_identifier` matches the header, with the foreign iterations counted;
  - the completion's identifier matches;
  - model and temperature match on every line;
  - the completion is present, or the line reads "the run did not end normally";
  - `completion.iteration_count == len(iterations)`, and when it does not, both numbers are stated.

  For a complete record, `completed_run_invariant_errors` is then appended, with each string quoted as
  a detail line (`BR5.4`, `NFR6.1`).
- **The results row, in order (`W4`):**
  1. If the results file is absent, the row is `SKIPPED`, naming the opt-in scoring command.
  2. This unit's reader reads the file against its own literal copy of `C14`'s eight and eight field
     names. A structural defect raises `EvaluationResultsMalformed`, which is fatal.
  3. `C14`'s invariants are checked.
  4. An identifier beginning `fixture-` is `FAIL`, naming the committed fixture and the remedy. This is
     checked independently of any matching record.
  5. **The scoring record's absence is tested with `Path.exists()` before U2's store is called.** U2's
     reader raises `RunRecordNotFound` on an absent file, and `C6`'s policy makes that fatal, while
     `BR7.4` makes it `FAIL`. A present but malformed scoring record still propagates U2's error.
  6. **The identifier match.** `results.run_record_identifier == read.header.run_record_identifier`.
     A mismatch is `FAIL`, naming both identifiers and the remedy: move the stale file aside, or re-run
     scoring.
  7. `record_integrity_findings` and U2's scoring invariants are applied. The number of entries must
     equal the iterations present. The seed, model and temperature must equal the header's (`BR7.5`).

**Check.**

- The E41 record is rebuilt, and the check reports 5 foreign iterations and "45 declared, 50 present".
- A single well-formed complete record passes.
- A record with no completion reports "the run did not end normally".
- Records with 19 ungoverned iterations, and with 22 iterations against 23 expected, each fail with
  U2's message quoted.
- The three `NFR4.5` controls each name both identifiers, or the missing file: a mismatch, an absent
  scoring record, and a `fixture-` identifier.
- U7's committed fixture, read at its own path, passes this unit's reader.
- `BR7.6`'s set-equality drift guard against U7's `TOP_LEVEL_KEYS` and `ENTRY_KEYS` passes.

**How the proof could fail.** A check routed through U2's reader alone would pass E41, which is the gap
E41 pins. This unit's function is the subject, so the control holds even after U2's reader is fixed.
Calling the store on an absent scoring record would turn a designed `FAIL` into a crash.

## `SD13` — Test-run independence

- **The child environment (`D8`, `NFR8.1`, `NFR13.7`).** One helper,
  `tests/verification/_children.py`, starts every Python child with `-B`. Pytest children also get
  `-p no:cacheprovider` and a `--basetemp` under `tmp_path`, and a ruff child gets `--no-cache`. The
  child's environment is `os.environ` with the root prepended to `PYTHONPATH`. The reference pin's `-I`
  run is the one exception.
- **The shuffle (`D1`, `NFR13.2`).**
  - A new `tests/conftest.py` registers `--shuffle-seed`. Without the option it does nothing.
  - With it, it builds an owned `random.Random(seed)`, shuffles module order, then items within each
    module, and writes the seed into the report header.
  - It never calls the global `random` module.
- **The order command (`D2`, `NFR13.3`).** `tests/order_independence.py` is not collected. It runs the
  default selection under each of two recorded seed literals, prints each seed before its run, and
  exits non-zero naming the failing seed. It is invoked explicitly at code generation, and both runs
  are recorded.
- **Reverse order (`NFR13.1`).** U8's reverse-order run of its own test files runs in a fresh
  interpreter, as U6 and U7 do. It is a member of `SUITE_SPAWNING_NODE_IDS` (`SD6`).
- **Fixtures (`NFR12.1`).** A scan asserts that no string literal in `tests/verification/**` is shaped
  like an NPI (ten digits in a row), an SSN (`ddd-dd-dddd`), or a member identifier.
- **Live checks (`NFR8.2`)** are marked `live_model`, and so are absent from the default selection
  (`SD10`).
- **The interpreter floor (`NFR10.1`)** is covered by check 61's child assertion.

**Check.**

- **Grandchild guard.** A test runs `_children.py` under a planted `sitecustomize` guard, and asserts
  that the grandchild reports the guard class as `socket.socket`. A helper that built its environment
  from nothing would fail it.
- **Shuffle.** In a scratch tree, the same seed twice gives one order that differs from file order,
  another seed gives another order, and the multiset of node IDs is unchanged. A planted test asserting
  `random.getstate()` equals its import-time value passes, and fails under a planted reseeding variant
  of the hook.
- **Command selection.** A collection test asserts that the order command is not in the default
  selection.
- **Child arguments.** A scan of every `subprocess` argument list in `tests/verification/` finds `-B`,
  and for pytest children, `-p no:cacheprovider`.

**How the proof could fail.** A shuffle that reseeded the global generator would pass the reorder test
and mask the defect `AC9.3.2` exists to find. The planted reseeding variant is its control. A guard that
disarms in grandchildren would leave check 61 green while U8's children could reach the network. The
grandchild test is its control.

## `SD14` — Progress

- `report_progress: bool = False` on `verify_full_run` and `verify_model_free`. When it is set, one
  `[verify] <check_identifier>` line per row goes to `sys.stderr`, ASCII, truncated to 80 columns, and
  the same flag is passed to U4's gate.
- **Measured at this stage:** U4's gate (`gate.py:149`) and U5's executor print their progress to
  **stdout** through `print`. U8's lines go to stderr, as `NFR15.1` requires. The gate's own lines
  appear on stdout, before the report U9 prints there. That is owed to U9 to decide, below.

**Check.** With the flag on, stderr holds one line per emitted row, and each line is ASCII and at most
80 columns. The gate's lines are asserted on stdout. With the flag off, both streams are empty.

**How the proof could fail.** A test that captured only stderr would never notice the gate's lines, and
one that captured the two streams merged would credit the gate's lines to U8. The two streams are
asserted separately.

## Owed to other units, carried forward

| Owed by | Assertion | Origin |
|---|---|---|
| U9 | Append the full run's completion record before invoking verification | `BR5.3`, `NFR4.4` |
| U9 | A model-free command test verifies end to end on the default 20,000-claim world | `NFR9.4`, NFR-requirements `Q1` |
| U9 | The README documents the order command, its two seeds and its cost | `NFR13.3`, `D2` |
| U9 | Wrap detail lines to 76 columns at indent 14 | `NFR14.1`, `C15` |
| U9 | Map `failed_count` and `thesis_outcome` to the three exit statuses, and decide the model-free status | `BR6.9`, `AC3.4.5` |
| U9 | **New.** Decide how U4's and U5's stdout progress lines sit beside the report on stdout | `SD14`, measured |
| U9 | **New.** Live in `meaninggate/runner/`, the one package `SD4` permits to import the ungoverned harness | `BR9.1`, `SD4` |
| U3 | The two identity fields, `manifest_identifier`, and the one edited test, made in U8's commit 2 | `SD2`, functional-design `Q2`, NFR-requirements `Q2` |
| U3 | **New, decided `Q2`.** Record the resolved claim count in `generator_parameters` | `SD2`, measured |
| U5 | `tests/semantic_layer/_support.py`'s child lacks the bytecode flag | `NFR13.7` |
| User Stories | `AC9.2.2`'s wording (the executor and the loader; and, per decided `Q1`, `predicates.py`) and `AC3.2.5`'s wording | `BR9.2`, `BR2.7`, `SD5` |

## Sources

- `./../nfr-requirements/security-requirements.md`: `NFR1.1`–`NFR15.1` (61, counted mechanically), the
  "Owed to other units" table, and `NFR13.6`'s node-ID literal set.
- `./../nfr-requirements/tech-stack-decisions.md` (`D1`–`D9`); `nfr-requirements-questions.md`
  (`Q1`, `Q2`).
- `./../functional-design/rules.md` (68 rules); `functional-spec.md` (`W1`–`W6`, `S1`–`S3`);
  `entities.md`; `functional-design-questions.md` (`Q1`–`Q8`).
- `<record>/inception/contract-design/contract-summary.md`: `C4` and `C15` as amended, `C6`, `C8`,
  `C14`, `C16`, the file rules and the read-failure policy.
- `<record>/construction/refusal-evaluation/nfr-design/`: the shape this document follows.
- `aidlc/spaces/default/memory/team.md` and `project.md`: Testing Posture, Code Style, Forbidden,
  Mandated and Corrections.
- **Built source read:**
  - `meaninggate/synthetic_data/manifest.py`, `generator.py`, `parameters.py`, `records.py`,
    `warehouse.py`;
  - `meaninggate/ontology/terms.py`, `gate.py`, `traversal.py`;
  - `meaninggate/semantic_layer/executor.py`, `compiler.py`, `predicates.py`, `result.py`;
  - `meaninggate/foundations/__init__.py`, `run_record.py`, `output_vocabulary.py`,
    `model_client.py`;
  - `meaninggate/harnesses/__init__.py`, `ungoverned.py`;
  - `meaninggate/refusal_evaluation/__init__.py`, `results.py`;
  - `tests/test_packaging.py`, `tests/harnesses/test_determinism.py` (check 61),
    `tests/synthetic_data/test_manifest.py`, `tests/semantic_layer/test_correctness.py`,
    `tests/refusal_evaluation/test_results.py` (E41);
  - `pyproject.toml`, `six-denial-rates.py` (read only).
- **Executed under `/tmp/u8nd/`, with bytecode off:**
  - the spike under `-I -B` (digest, empty stderr, `hash-object`);
  - a 400-claim generation (the claim-count finding);
  - ruff over a copy of the spike (17 findings);
  - prototypes of `SD5`'s site scan and fixed-text rule, with their planted controls;
  - the static import closure over 44 modules;
  - exception-class enumeration by AST and at runtime (45 and 45);
  - a scratch JUnit child under pytest 9.1.1;
  - every Python snippet in this document, run with `exec`.

## Assumptions & Open Questions

- **`Q1` and `Q2` are open**, in `nfr-design-questions.md`. `SD5` and `SD2` and `SD9` are drafted
  with option A of each.
- **The exact post-rename file name** is `reference_six_denial_rates.py`. `entities.md` fixes only its
  constraints, and this name meets them.
- **`SUITE_SPAWNING_NODE_IDS` grows from one member to three** at U8's code generation, under
  `NFR13.6`'s own rule for new spawning checks. It is stated here so that the growth does not read as
  drift.
- **`BR9.2`'s fixed-text rule is implemented transitively** (`SD5`), because its enumerated forms flag
  two real warehouse sites. This follows `Q5`'s answer rather than `BR9.2`'s narrower wording, and the
  change is recorded rather than silent.
- **`BR9.3`'s static half is scoped to this unit's own trees** (`SD3`), because foundations' eager
  `__init__` puts `model_client` into every closure.
- **The register's cost is the largest unknown in `NFR9.4`'s 120 s.** The "cheapest control" rule
  (`SD6`) is a design rule, checked by review and by the measured wall time. It is not a suite
  assertion, because a timing assertion would fail on a slower machine that is working correctly.
