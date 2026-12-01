# CI/CD Pipeline — unit `verification`

**This project has no deployment** (`team.md` § Deployment, `Q9`). There is no service, no
environment, no infrastructure-as-code and no continuous integration. So this unit's pipeline is
**the set of checks that must pass before it counts as delivered**, run locally by the default test
command. That is the same shape as every earlier unit. This stage's directive lists only
`cicd-pipeline` and `traceability` for a `library` unit, so `infrastructure-specification.md` and
`monitoring-design.md` aren't produced.

**This unit adds ninety-one checks, `V1`–`V91`, plus one opt-in live check, `VL1`.**

- The prefix `V` keeps them apart from every earlier unit's numbers. Group Q changes checks in U1's
  and U3's files, and those checks keep their own units' numbers.
- Every default-path check runs in the default `pytest` selection (`testpaths = ["tests"]`, new
  directory `tests/verification/`), and again inside U6's check 61 child, with no credentials and no
  network.
- Exactly one check group runs a real end-to-end verification: `V67`'s model-free `W2` over one small
  world, built once in a module fixture. Every other row-level check uses planted records, stub gates
  or stub executors, so the budget below holds.
- **Rule for every gate in this unit.** Its negative control fails when the property is broken. A
  control that costs more than about one second is its own top-level test function, so the register
  child (`V74`) can run it alone. A cheap control may be inline, and then the register names the
  subject as its own control.

`N/C` means negative control. "→ n" means check *n* is this check's negative control.

## The two commits (`SD1`, functional-design `Q1`)

`AC9.5.1` is a property of history, so it needs a commit in the middle of code generation.

### Commit 1, the pin

Commit 1 holds exactly six U8 files:

- `meaninggate/verification/__init__.py`, exporting only `PinnedReferenceOutput` and
  `PINNED_REFERENCE_OUTPUT`;
- `reference_output.py`;
- `tests/verification/__init__.py`;
- `_static_scan.py`;
- `_git.py`;
- `test_reference_pin.py`.

It also holds, unchanged:

- `six-denial-rates.py` at blob `38a09ac95e3aeb7b0ca38eb51774977a5e6a5feb`;
- the four exclusion entries in `pyproject.toml`;
- U1's two guard tests;
- everything U1–U7 built, because the pin's tests import `meaninggate`.

**Stop point.** Code generation stops, and hands over to the human, when all six of these hold on
commit-1 content. The spike is still staged and pristine.

1. `.venv/bin/python -B -m pytest -p no:cacheprovider -rA tests/verification/` passes: `V1`–`V6`,
   `V8` and `V9` pass. `V7` reports `SKIPPED` with the reason "the pin commit is not yet in history,
   and the file is pristine". No other test in the directory skips.
2. `RUFF_NO_CACHE=true .venv/bin/python -B -m pytest -p no:cacheprovider` passes: the whole default
   selection, including check 61.
3. `.venv/bin/ruff check --no-cache .`, `.venv/bin/ruff format --no-cache --check .` and
   `.venv/bin/mypy` are clean. The reference script is still excluded, by the unchanged entries.
4. `git --no-optional-locks ls-files -s six-denial-rates.py` shows blob `38a09ac9…`, and
   `git hash-object six-denial-rates.py` (without `-w`) gives the same blob.
5. The working tree's cache listing is compared before and after step 2. It differs only by the
   `__pycache__` directories that U5's child writes:
   - under `meaninggate/`, `meaninggate/foundations/`, `meaninggate/semantic_layer/`,
     `meaninggate/ontology/` and `meaninggate/synthetic_data/`;
   - under `tests/semantic_layer/`.

   These were measured at this stage. Code generation removes them, and any other entry is a
   finding. `RUFF_NO_CACHE=true` is what keeps U1's ruff guard from adding `.ruff_cache`.
6. `tests/verification/` adds nothing to that residue (`V77`).

**After the human commits, and before any commit-2 edit:**

- `.venv/bin/python -B -m pytest -p no:cacheprovider -rA tests/verification/test_reference_pin.py`
  must show `V7` as `PASSED` and nothing in the file skipped.
- `git --no-optional-locks rev-list --reverse HEAD -- tests/verification/test_reference_pin.py`
  must print exactly one commit, and that commit must equal `git rev-parse HEAD`.
- `git ls-tree HEAD -- six-denial-rates.py` must give the pristine blob.

A `SKIPPED` here means the commit did not contain the pin. Stop and ask the human.

**The squash-merge rule and the pin.** The team squash-merges each Bolt into `main`. If commit 1 and
commit 2 reached `main` inside one squash, `main` would hold the pin and the rename in one commit. That
is the reflexive-ancestor case `Q1` rejected, and `V7` would `FAIL` on `main`. So the pin must reach
`main` as its own commit before any commit-2 content does. Either:

- the human commits it directly on `main`, as functional-design `W5` states ("to `main`"); or
- the pin is its own Bolt, squash-merged first.

`V7` is re-run on `main` after each merge. It is the check that catches a wrong merge.

### Commit 2, the rename and the rest of the unit

Commit 2 holds:

- the byte-identical move to `meaninggate/verification/reference_six_denial_rates.py`;
- the comment required by `BR8.6`;
- the 17 lint findings and the format difference, fixed with the digest green;
- the four exclusion entries lifted;
- U1's two expiring guards deleted, and U1's evidence test re-keyed (`V90`);
- the U3 change (`SD2`, `V84`–`V89`);
- everything else below.

It passes when the whole default selection passes and ruff and mypy are clean **over the renamed
file**. Splitting commit 2 further is the human's choice. Every later commit keeps `V1` green and
descends from commit 1.

## The checks this unit contributes

### A. The reference pin, in commit 1 (`SD1`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| V1 | The spike's stdout digest equals the pin | `subprocess.run([sys.executable, "-I", "-B", path], cwd=tmp_path, capture_output=True, timeout=60)`. Assert return code 0, `stderr == b""`, and `sha256(stdout) == 096eb20d63602fb9afe416947cd953906ab2313a237b26192231164d71783ee7`. The path comes from `V3`'s one existing path. Re-measured at this stage: 0.04 s, same digest, 0 bytes of stderr | → V2 | `BR8.1`, `NFR5.5`, `NFR10.2` |
| V2 | A perturbed copy gives a different digest | Copy the file to `tmp_path` and move the `n_lines = random.choices(...)` statement below the front-end rejection branch, locating it by syntax. Run the copy the same way. Assert the digest differs and the file itself is byte-unchanged | **control for V1** | `BR8.8` |
| V3 | Exactly one of the two reference paths exists | The resolver takes the root as a parameter. It returns the one existing path of `PinnedReferenceOutput`'s two | Scratch trees under `tmp_path`: both paths present fails; neither present fails | `NFR9.5`, `BR8.1` |
| V4 | The pinned constants are proved from stdout | Parse `V1`'s stdout for the six rates and denominators. Assert they equal the decimal strings and integers in `PINNED_REFERENCE_OUTPUT`. Assert the spread `Fraction(Decimal("25.7"), Decimal("7.6"))`, rounded half-even to two places, is `"3.38"` | The same comparison function refuses a copy of the constants with one denominator changed (4745 to 4746) | `BR8.3`, `NFR5.5` |
| V5 | The pinned constants agree with U3's by name | Compare with `parameters.REFERENCE_RATES` and `SPREAD_RATIO_BAND`, keyed by definition name, as `Decimal(repr(float)) == Decimal(string)` | A scratch mapping with two names swapped fails, naming both | `BR8.3`, `NFR5.5` |
| V6 | Nothing imports the reference script | `SD3`'s `reference_mentions` scan over `meaninggate/**` and `tests/**`: no `Import`, no `ImportFrom`, and no `importlib` or `runpy` call naming either path's module. A fresh `-B` interpreter imports `meaninggate.verification` and has no key for it | Planted source text: `import six_denial_rates`, `from meaninggate.verification import reference_six_denial_rates`, `importlib.import_module("six-denial-rates")` and `runpy.run_path("six-denial-rates.py")`. Each is flagged, and so is each again inside an `if TYPE_CHECKING: ... else:` branch | `BR8.2`, `NFR13.4` |
| V7 | Ancestry on the real repository | Find P as the first commit, by path, whose tree holds `test_reference_pin.py`. At P, `ls-tree` must give the pristine blob. Every commit touching either path whose copy is not pristine, or which has the post-rename path, must differ from P and satisfy `merge-base --is-ancestor P C`. The index (`ls-files -s`) and the working tree (`hash-object`, no `-w`) are checked too. **On commit-1 content before the commit: `SKIPPED`, "the pin commit is not yet in history, and the file is pristine". After it: `PASSED`** | → V8 | `BR8.5`, `NFR9.2` |
| V8 | The ancestry check's branches, in scratch repositories | Each case runs `V7`'s function against a scratch repository under `tmp_path`, built by `_git.py` with a throwaway identity (`GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`). Eight cases: pin then rename, `PASS`; file modified in a commit before the pin, `FAIL`; pin and change in one commit, `FAIL`; working-tree change with no pin, `FAIL`; a depth-1 clone (`--depth 1 file://…`), skip; a `git archive` extract, skip; the same extract inside another scratch repository, skip, because the toplevel is the outer one; `PATH` without `git`, skip naming `git`. Each scratch commit's author is asserted to be the throwaway identity | **control for V7**. The three `FAIL` cases are the load-bearing ones | `NFR9.2`, `NFR11.2`, `NFR12.1` |
| V9 | The check never writes to the repository | In a scratch repository, after `V7`'s function runs, `.git/index` has unchanged bytes and mtime. AST over `_git.py`: exactly one `subprocess` call site. The verbs reaching it from the ancestry path are all in the plumbing allowlist: `rev-parse`, `rev-list`, `ls-tree`, `merge-base`, `ls-files`, and `hash-object` without `-w`. The builder's write verbs (`init`, `add`, `commit`, `mv`, `clone`, `archive`) are refused for any root outside `tmp_path` before a process starts | Liveness: in the same scratch repository, touch a tracked file's mtime, then run plain `git status`. It rewrites the index, and the same measurement sees the change. A planted second `subprocess.run` in a copy of `_git.py` is flagged. A builder call aimed at the real root raises | `NFR9.3` |

### B. The rename, in commit 2 (`BR8.6`, `BR8.7`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| V10 | The load-bearing draw carries its comment | Locate by syntax the assignment whose value calls `random.choices` on the global module. The same line, or the line above, carries a comment saying that the draw advances the shared seeded stream for every claim and that moving it changes every published figure | A copy without the comment fails, and so does a copy with the comment left on line 36 after the draw moved | `BR8.6` |
| V11 | The reference is linted and typed again | `pyproject.toml`: ruff's `extend-exclude` is exactly `["aidlc/**"]`, `force-exclude` is `true`, and mypy's `exclude` matches neither reference path | A planted copy of today's `pyproject.toml` text is flagged, naming the four entries | `BR8.7` |

### C. The shared scanner (`SD3`)

Every scan takes source text, so a planted control goes through the same function as the real tree.
The scanner is complete at commit 1. Its tests below land in commit 2.

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| V12 | The walker's scope is the whole runtime tree | `iter_modules` enumerates `meaninggate/**/*.py` from disk. The two reference paths are excluded by their recorded paths from `PINNED_REFERENCE_OUTPUT`. Function-local code is walked. Only an `if TYPE_CHECKING:` body is dropped, and its `else` is kept. Docstrings are dropped by node identity, as the first `Expr` of a `Module`, `ClassDef` or `FunctionDef` | A planted call inside a function body is found. One in a `TYPE_CHECKING` `else` is found. A second string equal to a docstring's text, but not in docstring position, is scanned. In a scratch root, a third file named `meaninggate/verification/six_denial_rates_copy.py` is walked, because the exclusion is by recorded path, not by pattern | `NFR1.1`, `BR9.3` |
| V13 | No global randomness, `uuid` or clock | `nondeterminism_calls` over `meaninggate/verification/**` and over `tests/conftest.py` | Planted `random.random()`, `uuid.uuid4()`, `time.time()` and `datetime.datetime.now()`, each inside a function body, are each flagged. A planted `random.shuffle(items)` in a copy of `conftest.py` is flagged | `NFR1.1`, `BR9.3` |
| V14 | The oracle is read, never produced | `runtime_imports` over verification modules: no import of `ManifestAccumulator`, `write`, `serialize`, and no `.generate(` call on `SyntheticWorldGenerator`. U3's injector is permitted: it builds the gate's fixture worlds, which are never compared with the manifest | Planted `import meaninggate.synthetic_data.manifest as m` followed by `m.ManifestAccumulator`, and planted `from meaninggate.synthetic_data.manifest import write`, are each flagged | `NFR1.2`, `BR1.2` |
| V15 | No broad handler | `broad_handlers` over verification modules | Planted bare `except:`, `except Exception:` and `except (ValueError, BaseException):` are each flagged | `NFR3.4` |
| V16 | No file write | `file_writes` over verification modules | Planted `open(p, "w")`, `open(p, "a")`, `open(p, "x")`, `Path.write_text`, `Path.write_bytes`, `os.replace` and `tempfile.mkstemp` are each flagged | `NFR9.1`, `BR11.5` |
| V17 | Prose is read only through the one extractor | `answer_value_reads`: every `.answer_value` is the direct argument of an `extract_rate` call. There is no `.prose` read, and no regular-expression call over `answer_value` | Planted `re.search(p, it.answer_value)`, `x = it.answer_value`, and `answer.prose` are each flagged | `NFR6.3`, `NFR12.3`, `BR6.3` |
| V18 | The expectation is literal | `literal_assignment`: `EXPECTED_DISTINCT_VALUE_COUNT` is assigned a `Constant`. `EXPECTED_SPREAD_POINTS` is assigned a `Constant`, or `Decimal(<str Constant>)`, which is the one call form `SD8` uses | Planted `= observed_count()`, `= Decimal(observed)` and `= len(rates)` are each flagged | `NFR7.1`, `BR6.7` |
| V19 | One settle site | `state_assignments`: `derive_check_state` and `CheckResult(` appear only inside `report.settle`. No `IfExp` or `BoolOp` chooses between `CheckState` members | A planted `state = CheckState.PASS if ok else CheckState.FAIL`, and a planted `derive_check_state(...)` in a scratch copy of `gate_checks.py`, are each flagged | `NFR4.7`, `BR11.1` |

### D. The import graph and import purity (`SD4`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| V20 | No module reaches the ungoverned harness (static) | `import_closure` over every enumerated module. That is 44 today, plus U8's, counted from disk rather than typed in. Outside `meaninggate/runner/` and the ungoverned module itself, no closure contains `meaninggate.harnesses.ungoverned`. Every direct importer lies in `meaninggate/runner/`. That reverse half is vacuous until U9 exists | A planted scratch module outside `runner/` that imports it is flagged by both halves | `BR9.1` |
| V21 | No module reaches the ungoverned harness (runtime) | A fresh `-B` interpreter imports each package root, which runs each lazy `import_module`. It reports whether `meaninggate.harnesses.ungoverned` is in `sys.modules` | The same planted scratch package, on a temporary `PYTHONPATH` entry, is detected | `BR9.1` |
| V22 | This unit's own modules reach no harness, client, driver or clock (static, own trees) | Over the **direct** imports and calls of `meaninggate/verification/**`, excluding the reference by path: no `meaninggate.harnesses`, no `meaninggate.foundations.model_client`, no `boto3`, no `duckdb`, and no call caught by `V13`. **R-2, made concrete.** A second assertion records, by set equality with a committed literal, which verification modules have `model_client` in their **static closure**. Predicted: `catalogue`, `report`, `record_integrity`, `evaluation_results`, `distribution` and `verifier`, through `foundations/__init__.py`'s eager import; and `claim_path` and `gate_checks`, through the function-local `from meaninggate.foundations.output_vocabulary import assert_ascii` at `ontology/gate.py:163` and `semantic_layer/executor.py:111`. The literal is measured at code generation, so the scope limit is visible rather than silent | Each planted direct import (`import boto3`, `from meaninggate.harnesses import governed`, `import duckdb`) is flagged. The closure walker reports `model_client` for a planted module importing only `meaninggate.foundations.output_vocabulary`, which proves the walker follows parent-package execution | `BR9.3`, `NFR6.3` |
| V23 | Importing every module mutates no global random state and constructs no client | A fresh `-B` interpreter records `random.getstate()`, patches `boto3.client` and `boto3.session.Session.client` to raise, imports every enumerated module except the reference path, and asserts that the state is equal and nothing raised | A planted module that reseeds at import, on a temporary path, is detected | `BR9.4`, `NFR13.5` |
| V24 | Importing this unit constructs nothing, reads no clock, and pulls in no harness or reference | A fresh `-B` interpreter patches `time.time`, `datetime.datetime.now` and `boto3.client` to raise. It imports `meaninggate.verification` **and every verification submodule** except the reference, because the lazy `__init__` alone would execute nothing. Then no `meaninggate.harnesses*` key and no reference module is in `sys.modules`, and every submodule is | A scratch copy of one submodule with an import-time `time.time()` fails the same check | `NFR8.3`, `BR8.2` |
| V25 | Every import resolves to a known origin | Every import of a verification module and of `tests/verification/**` resolves to `sys.stdlib_module_names`, `meaninggate`, `pytest`, or a distribution named in `requirements.txt`, mapped through `importlib.metadata.packages_distributions()` | A planted `import requests` is flagged, since `requests` is not among the 27 pins | `NFR11.1` |

### E. The SQL-role scan (`SD5`, decided `Q1`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| V26 | SQL sites lie only in their roles | `sql_sites` over `meaninggate/**`, with `meaninggate/ontology/**` excluded by directory glob and docstrings excluded. Each role is asserted by set equality. Construction: `semantic_layer/compiler.py`, `semantic_layer/predicates.py`, `synthetic_data/warehouse.py`. Execution: `semantic_layer/executor.py`, `harnesses/ungoverned.py`, `synthetic_data/warehouse.py`. Runtime driver import: `synthetic_data/warehouse.py`. Every allowlisted module holds at least one site of its role. Measured counts at NFR design: 4, 2, 5; 2, 2, 4; 3 | A planted `c.execute(q)` in a scratch module outside the allowlist is flagged. A copy of `executor.py` with its execute sites removed fails non-vacuity, naming the module | `NFR3.7`, `BR9.2` |
| V27 | The warehouse's fixed-text rule | `name_is_fixed_text`, transitively. The real `warehouse.py` is not flagged: the `CONFINEMENT_SETTINGS` loop, `ddl()`, and `placeholders` | Four planted controls are flagged: a call built from a parameter; a call built from a loop variable over a parameter; a local assigned from a parameter and then executed; `c.execute(self.sql)`. A loop over a module-level tuple of pairs is not flagged | `NFR3.7`, `BR9.2` |
| V28 | **R-3.** A single string `Constant` is fixed text, not a construction site | `ungoverned.py`'s `CONFINEMENT_PROBE_QUERY` is adjacent literals, which the compiler joins into one `Constant` that contains `SELECT`. It counts as zero construction sites, and `ungoverned.py` has zero overall. Lower-case keywords in error messages are not matched | A scratch copy of `ungoverned.py` with `"SELECT " + column` added counts one construction site. A planted SPARQL f-string under a scratch `meaninggate/ontology/` path is excluded, while the same text elsewhere is flagged | `NFR3.7`, `BR9.2` |

### F. The U3 change, U8's side (`SD2`, `tests/verification/test_manifest_identity.py`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| V29 | U3's relation literal equals U4's member | `generator.ROOT_CAUSE_RELATION == ExpectedRelation.AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER.value`, which is `"authorization_request_for_cohort_member"` | The same comparison function fails on the literal parsed from a scratch copy of `generator.py` with one character changed | `BR1.4`, `NFR3.1` |
| V30 | The equality is not a tautology | `runtime_imports`: neither `synthetic_data/generator.py` nor `synthetic_data/manifest.py` imports `meaninggate.ontology`. This is U5's check-46 precedent | A planted `from meaninggate.ontology.terms import ExpectedRelation` in a scratch copy of `generator.py` is flagged | `BR1.4` |
| V31 | Identity fields agree with the traversal at seeds 3, 7 and 42 | Small worlds at each seed. The manifest's `root_cause_relation` equals the absence finding's `expected_relation.value`, and `accountable_party_identifier` equals its `accountable_party`. The display text `root_cause` and `accountable_party` are asserted **not** string-equal to the finding's sentence and identifier, so the identity comparison is shown to be necessary (measured at functional design) | Another world's health-system identifier fails the same comparison | `BR1.4`, `NFR3.1` |
| V32 | The manifest carries 14 fields, and the claim count actually generated | A 300-claim small world's written payload has exactly 14 top-level keys, asserted as the literal 14. `MANIFEST_TOP_LEVEL_FIELDS` contains the three new names. `generator_parameters.claim_count == counts.claims == 300` (decided `Q2`) | → V37's planted claim-count mismatch | `NFR3.5`, `BR1.6` |

### G. Correctness against the oracle (`SD9`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| V33 | The four answer fields are compared exactly, both ways | Planted `C11` records and a planted `C4` payload. The string agrees but an integer differs: `FAIL`. The integers agree but the string differs: `FAIL` on that field. `dollars_at_risk` is compared as an integer. The relation and the party are compared by identity. A null finding or an undefined record is a difference | Both one-sided cases are the controls. Either passing would show the comparison is one-sided | `NFR3.1`, `BR1.4` |
| V34 | Six definitions matched by name | Planted records against a planted manifest | The manifest's definitions reordered still `PASS`. One side undefined: `FAIL`. Both undefined with different reasons: `FAIL` | `NFR3.2`, `BR1.8` |
| V35 | The correctness rows can fail through a real executor | A small world. The registry holds one mutated exclusion in `first_pass_line_denial_rate`. **First** assert that the mutated executor's numerator or denominator differs from the unmutated one; a mutation that changes nothing fails here, loudly. **Then** assert that `governed_claim_path_matches_ground_truth_manifest` and `six_definitions_match_ground_truth_manifest_exactly` are each `FAIL`, with a non-zero difference. It does not run the gate. About 2 s (measured parts: world 0.10 s, warehouse 1.19 s, graph 0.16 s, seven metrics 0.12 s) | Its own first assertion | `NFR3.3`, `BR1.9` |
| V36 | A manifest read failure is fatal and never a row | Parametrized, one case per U3 typed error: `ManifestNotFound`, `ManifestMalformed`, `ManifestVersionMismatch`, `ManifestIncomplete` and `ManifestInconsistent`. Each propagates unchanged from the verifier's entry point, and no report exists | Four bracketed cases are the register controls for their classes. `ManifestIncomplete` keeps U3's check 14, which is cheaper | `NFR3.4`, `BR1.1` |
| V37 | Every manifest field is accounted for | On a real 14-field small-world manifest: 14 of 14 accounted, and "4 of 4 answer fields compared" | A planted extra field fails, naming it. `field_count` off by one fails. An answer stating three of four fields fails. A planted `generator_parameters.claim_count` of 20000, against a request for 400, fails | `NFR3.5`, `BR1.6` |
| V38 | An empty population is `FAIL`, never zero | A stub executor returns an undefined `C11` record for the governed metric. The row is `FAIL` and names the metric and "undefined". U3's degeneracy guard refuses an empty governed world, so a planted record is the only route | The same stub with a defined record passes | `NFR3.6`, `BR1.3` |
| V39 | Every claim is bound to a verified provenance | Planted `C16` answers read through `request.py`'s protocols | A claim whose provenance is not verified is named by its marker. An answer omitting the dollar figure compares 3 of 4 and fails | `NFR4.2`, `BR1.5` |

### H. Identity (`SD10`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| V40 | Three evaluations are three executions | A counting wrapper around `compute` records three calls per metric on a small world | A stub that returns rows in a different order on each call makes `governed_claim_path_reproducible_across_evaluations` `FAIL`, naming the first differing field | `NFR2.1`, `BR2.5` |
| V41 | Two fresh interpreters at one seed print identical signatures | Two `-B` children, started concurrently through `_children.py`. Each generates its own small world, binds the cohort from it, evaluates the claim path, and prints `canonical_text`. The outputs are byte-identical, and each contains the cohort identifier | → V42 | `NFR2.2`, `BR2.6` |
| V42 | A different seed prints a different signature | One child at another seed. Its text differs, and its cohort identifier differs from `V41`'s | **control for V41**. It is its own function, one child of about 2.5 s | `NFR2.2`, `BR2.6` |
| V43 | Signatures are a provenance multiset, and the claim-set row compares three | Equal provenance with a different `claim_text` gives equal signatures | One changed `lineage_identifier` gives different signatures. One duplicated claim gives a different signature. Three planted answers, one with a different provenance, make `governed_claim_set_reproducible_across_runs` `FAIL`, naming it. Two answers make it `FAIL`, stating the counts (`BR2.2`) | `NFR2.3`, `BR2.1`–`BR2.3` |
| V44 | Prose identity is `REPORTED` from the digest only | AST: the row builder reads no `answer_value` | A report holding the row with differing digests has an unchanged `failed_count` | `NFR2.4`, `BR2.4` |
| V45 | Four-part provenance on every claim | Planted full-run answers | Three controls, each `FAIL` naming its subject: an empty `lineage_identifier`; a marker resolving to two entries; an unreferenced entry | `NFR4.1`, `BR2.8` |

### I. The gate rows (`BR3`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| V46 | The real gate rejects each shape alone and accepts clean data | Read from `V67`'s real small-world report: `validation_gate_rejects_each_seeded_violation` is `PASS`, and names all three shapes, each rejected naming only itself. `validation_gate_accepts_clean_data` is `PASS`. Measured: four gate runs on 300-claim worlds take 8.50 s, and 9.54 s with injection and materialisation | → V47 | `BR3.1`, `BR3.2` |
| V47 | Each gate row can fail | `gate_checks` takes the gate and the four worlds as parameters, so stub gates need no real worlds. Parametrized stubs: always `CONFORMANT` makes the rejection row `FAIL`; the wrong shape named makes it `FAIL`; `NON_CONFORMANT` on the clean world makes the acceptance row `FAIL`; `VALIDATION_ERROR` makes `validation_gate_could_not_run` `FAIL` with its cause and the fixed sentence, and the other two rows `SKIPPED`, never `PASS`. A stub that raises propagates. AST over `gate_checks.py`: it branches on `outcome_kind` only, with no `isinstance` and no `try` around `validate` | **control for V46**. Each bracketed case is the register control for one row | `BR3.3`, `BR3.4` |

### J. The shape row (`SD11`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| V48 | Each rate is within ±1 point, exactly | Planted records exactly 1 point away pass. Records 1 point plus 1/1000 away fail, compared as `Fraction` | A 2-point shift fails only its own sub-result | `NFR5.1`, `BR4.1`, `BR4.5` |
| V49 | Strict descending order, separately | Planted records | A swapped adjacent pair fails only the ordering, with every value inside its band. An undefined rate fails the ordering and never sorts as zero | `NFR5.2`, `BR4.2` |
| V50 | Spread in [2.87, 4.05] | Planted records. The detail prints the ratio at two places, half-even | A spread outside the band fails only the spread sub-result | `NFR5.3`, `BR4.3` |
| V51 | The band applies only at the calibrated size | `V67`'s 300-claim report has the shape row `SKIPPED`, naming 20,000, while the six-definition row is evaluated. Drift guard: `CALIBRATED_CLAIM_COUNT == GeneratorParameters().claim_count`. This uses the small-world fixture instead of `NFR5.4`'s 4,000-claim world. Any size other than 20,000 proves the rule, and a 4,000-claim warehouse costs about 16 s to load, against 1.19 s measured at 300 | The drift comparison fails against a parameters object with `claim_count=4000` | `NFR5.4`, `BR4.4` |

### K. The run record and the results file (`SD12`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| V52 | Line ownership and completion, on U7's E41 shape | Rebuild E41's record with the real U2 store in `tmp_path`: five abandoned iterations, then a 45-iteration re-run. `record_integrity_findings` reports 5 foreign iterations and "45 declared, 50 present". A record with no completion reports "the run did not end normally" | A single well-formed complete record passes. The subject is this unit's function, so the control holds once U2's reader is fixed | `NFR4.3`, `NFR4.4`, `BR5.2`, `BR5.3`, `BR5.5` |
| V53 | U2's invariants are quoted as details | Two planted complete full-run records: one with 19 ungoverned iterations; one with 22 iterations against 23 expected | Each is `FAIL`, with U2's message quoted verbatim. A 23-iteration, 20-ungoverned record passes | `NFR6.1`, `BR5.4` |
| V54 | The results file is traced to its scoring run | Three controls, each `FAIL`, each naming both identifiers or the missing file, and the remedy: an identifier mismatch; an absent scoring record, tested with `Path.exists()` before any store call, so no `RunRecordNotFound` is raised; a `fixture-` identifier at the runner's path | U7's committed fixture, read at `tests/refusal_evaluation/fixtures/`, passes this unit's reader | `NFR4.5`, `BR7.4` |
| V55 | This unit's `C14` reader | Absent file: `SKIPPED`, naming the opt-in scoring command. Each structural defect raises `EvaluationResultsMalformed`, naming the file: unparseable; `schema_version` not 1; top-level keys not exactly eight; entry keys not exactly eight; a JSON float; a wrong type; an enum value outside its set | Each invariant of `C14` fails on its own detail line: 44 entries; two `correctness_scored` entries; no `nonexistent_metric` entry; a duplicate identifier | `BR7.1`–`BR7.3` |
| V56 | The reader's field lists agree with U7's | Set equality with `results.TOP_LEVEL_KEYS` and `ENTRY_KEYS`. AST: `evaluation_results.py` does not import `meaninggate.refusal_evaluation` | A planted `from meaninggate.refusal_evaluation.results import TOP_LEVEL_KEYS` in a scratch copy is flagged | `BR7.6` |
| V57 | The scoring record agrees with the file | Planted pairs | Entry count unequal to iterations: `FAIL`. Seed, model or temperature mismatched: `FAIL`, each naming both values | `BR7.5` |

### L. The distribution (`SD8`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| V58 | Every ungoverned iteration is counted once | A scripted record: 2 errors, 3 answers with no rate, 15 rated. The counts are exactly those, and retries are summed | Building a `DistributionObservation` whose counts do not sum raises | `NFR6.2`, `BR6.2` |
| V59 | Exact statistics, undefined rather than zero | Rates 23.1 and 41.4 give a spread of exactly `Decimal("18.3")`. Measured: float subtraction gives `18.299999999999997` | 0 rated runs give four `None` statistics and a reason naming both counts, with `observed_distinct_value_count` 0 | `NFR7.3`, `BR6.4` |
| V60 | Histogram buckets | 23.1 to 41.4 gives `22-26%` to `38-42%`. Bucket counts sum to `rated_run_count` | A degenerate 28.7 gives one bucket, `28-30%`. Error and no-rate outcomes are never buckets | `NFR7.4`, `BR6.5` |
| V61 | The thesis outcome | Exactly 5 distinct values over 5.0 points: `demonstrated`, which proves the boundary is inclusive | Every rate 28.7: `not_demonstrated`, with `failed_count` 0. Four values: `not_demonstrated`. A model-free run: `not_evaluated` | `NFR7.2`, `BR6.8`, `BR6.9` |
| V62 | Governed iterations are excluded, and engine noise is attributed | Adding governed error iterations changes no count | Two rated iterations with one query text and two rates both count in `same_query_different_answer_count` | `NFR7.5`, `BR6.1`, `BR6.6` |
| V63 | No single run is offered as the result | `inspect` over `meaninggate.verification.__all__`: no return annotation is a single `RunIteration` or a single answer value | A planted callable annotated `-> RunIteration` is flagged | `NFR7.6`, `BR6.8` |

### M. The report (`SD7`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| V64 | `failed_count` counts `FAIL` only | A report of only `PASS`, `SKIPPED` and `REPORTED` rows has `failed_count` 0 | Adding two `FAIL` rows gives 2 | `NFR4.7`, `BR11.3` |
| V65 | Malformed rows are refused at construction | A well-formed row constructs | `CheckResultRefused` for: no details; a detail beginning `PASS`, or `  FAIL` after spaces; `é`; an embedded `\n`; an empty `expected` on a non-`SKIPPED` row | `NFR4.6`, `NFR14.1`, `BR11.2` |
| V66 | Allowed states per row | `settle` on the distribution row gives `REPORTED` | A `PASS` on the distribution row is refused, and so is a `REPORTED` on a verdict row | `NFR4.7`, `BR11.1` |
| V67 | **The one real verification: model-free `W2` on a small world** | A module fixture. It builds one 300-claim world, runs `verify_model_free` once with `report_progress=True` under redirected streams, with sockets refused and client construction patched to raise. The emitted identifiers equal the model-free tuple, 11 rows in catalogue order. `thesis_outcome` is `not_evaluated` and `distribution` is `None`. Each comparing row's first detail names both sides. About 11.5 s, measured in parts | Stub-driven: `V68` | `NFR8.4`, `NFR4.6`, `NFR9.4`, `BR11.4` |
| V68 | Full-run assembly and the report's invariants | Stub gate, stub claim path, planted records. The emitted identifiers equal the full-run tuple, and no identifier appears twice | A `VALIDATION_ERROR` stub inserts `validation_gate_could_not_run`, giving 12 rows. A `VerificationReport` built with `not_evaluated` on a full run, or with a distribution on a model-free run, is refused | `BR11.4` |
| V69 | No prose or credential reaches a row | A planted `AKIA`-shaped string in an ungoverned `answer_value` is absent from every row's name, expected, observed and detail | The string is present in the planted record, so the search is not vacuous | `NFR12.2` |
| V70 | Figures are formatted here | Detail strings of a planted shape row carry the spread at two places and rates from their `Decimal` | A detail built from the float form differs | `NFR14.2`, `NFR5.3` |

### N. The negative-control register (`SD6`, `BR10`)

The universe has four parts, and every part is enumerated mechanically:

| Part | Members | Measured at this stage |
|---|---|---|
| Rows | The `CheckIdentifier` members whose `ALLOWED_STATES` include `FAIL` | 12 of 14. The distribution row and the prose row cannot fail |
| Exception classes | Every class under `meaninggate/**`, the reference excepted, deriving transitively from `Exception`, found by AST and again by `issubclass` in a fresh interpreter | 45 today, by the AST route (reproduced here). U8 adds `CheckResultRefused` and `EvaluationResultsMalformed`, making 47 |
| U8's suite assertions | Every top-level `test_*` in `tests/verification/test_*.py` that no entry names as its control | Fixed at code generation |
| Check 61 | `tests/harnesses/test_determinism.py::test_default_selection_needs_no_credentials_or_network`, by exact node ID (R-1) | — |

**The registered control for each row.** Each is the cheapest test that proves the row can fail.

| Row | Registered control | Cost |
|---|---|---|
| `governed_answer_matches_ground_truth_manifest` | `V33`, integer-differs case | ms, planted |
| `governed_claim_path_matches_ground_truth_manifest` | `V35` | about 2 s, shared |
| `governed_claim_set_reproducible_across_runs` | `V43`, differing-provenance case | ms |
| `governed_claim_path_reproducible_across_evaluations` | `V40`, reordering stub | ms |
| `governed_claims_carry_four_part_provenance` | `V45`, empty-lineage case | ms |
| `validation_gate_could_not_run` | `V47[validation_error]` | ms |
| `validation_gate_rejects_each_seeded_violation` | `V47[always_conformant]` | ms |
| `validation_gate_accepts_clean_data` | `V47[rejects_clean]` | ms |
| `six_definitions_match_ground_truth_manifest_exactly` | `V35` | shared with the claim-path row |
| `six_definitions_keep_reference_shape` | `V48`, 2-point shift | ms |
| `ungoverned_run_record_well_formed_and_complete` | `V52` | ms, real U2 store |
| `refusal_evaluation_results_well_formed` | `V54`, `fixture-` identifier case | ms |

**Exception classes.** The classes split as follows. A mechanical search over `tests/` was run at this
stage for a `pytest.raises` naming each class, and it gives the first group.

- **29 have an existing cheap control** in U2–U7's tests. A prototype child over those controls ran in
  2.48 s: 27 node IDs, expanding to 34 test cases (`/tmp/u8id`). None uses the 20,000-claim fixture.
- **4 take `V36`'s bracketed cases:** `ManifestNotFound`, `ManifestMalformed`,
  `ManifestVersionMismatch` and `ManifestInconsistent`.
- **3 are abstract bases, never raised directly, and are `not_a_gate`:** `GovernedHarnessError`,
  `UngovernedHarnessError` and `RegistryError`.
- **`ManifestError`** is raised directly only for accumulator misuse, so it is `not_a_gate`, as a
  programmer-error guard.
- **8 have no test that names them:** `GovernedHarnessMisconfigured`, `GovernedTermUnavailable`,
  `PresentationError`, `ToolSpecificationError`, `MaterialisationError`, `CompilationError`,
  `PredicateError` and `WarehouseSchemaDrift`. Code generation classifies each:
  - a misconfiguration or programmer-error guard is `not_a_gate`, with that reason;
  - a refusal on a data condition is a gate. Its control is a new planted-input test in
    `tests/verification/`, never a default-world test.
- **U8's own two classes:** `CheckResultRefused` takes `V65`, and `EvaluationResultsMalformed` takes
  `V55`.

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| V71 | The register is complete | Enumerate the four parts. Assert that the AST and runtime exception sets are equal. Every member has exactly one entry, and every entry names a member. A `not_a_gate` entry has a reason. Each exception-class entry's control module names that class, so a rename makes the entry stale loudly | A planted register with one stale entry and one unclassified class fails, naming both | `BR10.2` |
| V72 | The loader refuses before any child starts | `subprocess.run` is patched to raise, so any spawn fails the test | Planted registers are each refused: a gate with a null control; a `not_a_gate` with no reason; a duplicated subject; a control carrying `live_model`; a runnable control in `SUITE_SPAWNING_NODE_IDS`, naming check 61 | `NFR13.6`, `BR10.1` |
| V73 | The spawning list is exact | `SUITE_SPAWNING_NODE_IDS` has three members: check 61's literal above, `V74`'s node ID and `V79`'s node ID. Each resolves by AST to a real top-level test function | A planted member with a renamed function is reported stale | `NFR13.6` |
| V74 | Every registered control is collected and passes, in one child | `register_child_argv` (`SD6`): `sys.executable -B -m pytest -p no:cacheprovider --basetemp <tmp>/basetemp --junitxml <tmp>/register.xml -q <ids>`. It runs with `cwd` at the root, the parent environment, the root prepended to `PYTHONPATH`, and a 600 s timeout. Check 61's entry is non-runnable: its ID is passed **and** `--deselect`ed, so an uncollectable ID exits 4 while a collected one reports "1 deselected" and no test case (measured). The row passes only if all of these hold: each runnable ID matches exactly one `testcase`; none has a `failure`, `error` or `skipped` child; the `testcase` count equals the number of **distinct** runnable control IDs; the deselected count equals the non-runnable entries; the return code is 0. A parametrized control is named by its bracketed ID. The XML's `time` attribute is printed for the code summary | → V75 | `BR10.1`, `NFR13.6` |
| V75 | The register child's judgement can fail | Scratch trees under `tmp_path` with tiny planted tests, each run through `V74`'s function. Each case fails, naming its cause: a control that skips; an unknown ID (return code 4); an unbracketed parametrized ID, which gives two test cases; a failing control | **control for V74**. It spawns only scratch trees, so it is a runnable control | `BR10.1` |

### O. Test-run independence (`SD13`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| V76 | Check 61's guard stays armed in this unit's grandchildren | Run `_children.py`'s helper under a planted `sitecustomize` guard on `PYTHONPATH`. Its grandchild reports `socket.socket` as the guard class | A helper variant that builds its environment from nothing reports the real class | `NFR8.1` |
| V77 | Every child is cache-free | AST over `tests/verification/**`: every `subprocess` argument list has `-B`. The reference pin's is `-I -B`. Every pytest child has `-p no:cacheprovider` and `--basetemp` under `tmp_path`. There is no ruff child | A planted argument list without `-B` is flagged, and so is a pytest child without `-p no:cacheprovider` | `NFR13.7`, `NFR10.2` |
| V78 | The shuffle hook reorders, reproducibly, and never reseeds | A scratch tree holds a **byte copy** of the real `tests/conftest.py` and three planted modules of three tests each. `--collect-only` under seed S twice gives identical orders that differ from file order. S′ gives another order. The multiset of node IDs is unchanged. Items stay contiguous per module. Without `--shuffle-seed`, the order equals file order | A planted test asserting `random.getstate()` equals its import-time value passes under the real hook, and fails under a copy of the hook with `random.seed(0)` injected per item | `NFR13.2`, `BR9.5` |
| V79 | This unit's tests pass in reverse order | A fresh `-B` interpreter runs `tests/verification/test_*.py` in reverse file order, deselecting `V74` and `V79`, both spawning | Order-free by construction: every check builds its own fixtures, and no stream is shared | `NFR13.1` |
| V80 | The order command is outside the default selection, and fails naming its seed | `tests/order_independence.py` is absent from a default `--collect-only`. It is run as a subprocess with `--root <scratch>` against a scratch tree holding one test that fails under one known ordering. It exits non-zero and prints that seed, having printed each seed before its run | The same scratch tree without the failing test exits 0 | `NFR13.3`, `BR9.5` |
| V81 | No fixture string is PHI-shaped | Scan every string literal in `tests/verification/**` for an NPI shape (ten digits in a row), an SSN shape (`ddd-dd-dddd`), and U7's member-identifier shape | Each planted shape is flagged | `NFR12.1` |
| V82 | The default selection holds exactly this unit's checks, and `VL1` only when asked | Collect with no `-m`, so `addopts` apply. The node IDs under `tests/verification/` equal a committed list mapping `V1`–`V83` to node IDs, by exact name. Collect with `-m live_model`: `VL1` is present | The two collections differ, which proves the marker expression applied | `NFR8.2`, `NFR2.5`, `NFR10.1` |

### P. Progress (`SD14`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| V83 | Progress on stderr, off by default | From `V67`'s redirected streams: stderr holds one `[verify] <check_identifier>` line per emitted row, each ASCII and at most 80 columns. The gate's stage-boundary lines are on **stdout**, asserted separately. Off: a stub-driven run leaves both streams empty, and a spy gate receives `report_progress=False` | The off case, and the separate stream assertion. A merged-stream assertion would credit the gate's lines to U8 | `NFR15.1` |

### Q. Changes to other units' checks

These are made in commit 2. U3's and U1's checks keep their numbers. "Updated" means an existing test
changes, and "new" means a test is added to that unit's file.

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| V84 | U3 check 13 updated, the only existing U3 test that changes | `test_a_zero_denominator_yields_null_with_a_reason` passes `root_cause_relation=` and `accountable_party_identifier=` to `record_root_cause`. It is the only call site in `tests/`, which was verified by search. `inspect.signature` shows both new parameters are keyword-only with no default | The old two-argument call raises `TypeError`, so an un-updated caller fails loudly | `SD2`, `NFR3.5` |
| V85 | U3 new: the accountable party is the omitted health system | `accountable_party_identifier` names a health system the world holds, and that system is the one the notification cohort omits. This is read from the world's records, a route independent of the accumulator | Any other health system in the same world fails the same predicate | `BR1.4`, `C4` |
| V86 | U3 new: `manifest_identifier` is deterministic and distinct | Equal across two generations at one seed and claim count | It differs across seeds, and across claim counts | `NFR3.5`, `TC-7` |
| V87 | U3 new: `read()` requires the three fields | Parametrized, one per field: a payload missing it raises `ManifestMalformed`, naming the field | U3 check 15, `test_a_complete_manifest_reads_cleanly`, unchanged, round-trips all 14 | `NFR3.5`, `SD2` |
| V88 | U3 new: the resolved claim count is recorded | A 400-claim request at seed 7 records `generator_parameters.claim_count` 400 (decided `Q2`) | A request with `claim_count=None` records 20000, so the default world's manifest is unchanged apart from the three new fields | `NFR3.5`, `BR1.6` |
| V89 | U3 stays green | All of `tests/synthetic_data/` passes. Check 16 is unchanged. Check 17, `test_field_count_matches_the_actual_field_count`, is unchanged and now observes 14. The commit-2 diff of `tests/synthetic_data/` touches one existing function body, which is recorded in the code summary | — | `NFR3.5` |
| V90 | U1 updated | `test_reference_implementation_is_excluded_from_tooling` and `test_force_exclude_actually_refuses_an_explicit_path` are deleted (`BR8.7`). With them goes the ruff subprocess that writes `.ruff_cache`. `test_gitignore_does_not_hide_the_evidence` is re-keyed from `six-denial-rates.py` to `meaninggate/verification/reference_six_denial_rates.py`, and gains an assertion that the path exists | Without that existence assertion, the re-keyed line would pass on a path that doesn't exist | `BR8.7`, `SD1` |
| V91 | Every earlier unit stays green | The whole default selection passes after commit 2. That includes check 61 (unchanged, now running U8's tests in its child), `test_requirements_is_fully_pinned` at 27 pins, and U7's `E41`, unchanged and still accurate, because U2's reader is untouched (`BR5.5`) | Each new control in groups A–P was run once against a deliberately broken input and failed. That is one-time evidence, recorded in the code summary | `NFR11.1`, `BR5.5` |

### R. Opt-in, never part of "delivered"

| # | Check | How | Discharges |
|---|---|---|---|
| VL1 | A live run's three governed answers | Marked `live_model`. Three live governed answers and their `C6` record are read in one process. `BR5.2` and `BR5.3` pass, and the three `ClaimSetSignature`s are equal. **It asserts nothing about the ungoverned distribution or the thesis outcome**: those are measurements, reported, not triaged | `BR2.7`, `NFR2.5`, `NFR8.2` |

**The order-independence command** (`D1`, `D2`) is invoked explicitly at code generation, never
collected:

- It is run as `.venv/bin/python -B tests/order_independence.py`.
- It runs `sys.executable -B -m pytest -p no:cacheprovider --shuffle-seed S` from the root, with the
  inherited environment, once for each of the two seed literals recorded in `SHUFFLE_SEEDS`. Code
  generation chooses the two distinct integers.
- It prints `shuffle seed: S` before each run, exits non-zero naming any failing seed, and states the
  seed in the report header.
- Both runs are recorded in the code summary.
- Check 61's child inside a shuffled run is itself unshuffled, since it passes no option.

**Cost.** Today one default pass takes about 392 s: 193 s were measured here without check 61, plus
about 200 s for check 61's child. U8 adds at most 240 s. So the command now takes about 2 × 630 s,
which is roughly 20 minutes rather than the 13 recorded at NFR requirements. U9's README states it.

## The budget (`NFR9.4`, decided `Q1`)

U8's share of one default pass is at most 120 s, and at most 240 s once check 61's re-run is included.
The estimate is built from parts measured at this stage on the measuring machine, under `/tmp/u8id`:

| Part | Basis | Estimate |
|---|---|---|
| `V67`, the one real `W2` | world 0.10 s, warehouse 1.19 s, graph 0.16 s, four gate runs with injection and materialisation 9.54 s, three evaluations 0.24 s | 11.5 s |
| `V35` | as `V67`, without the gate | 2 s |
| `V31` | three small worlds, graph and traversal only | 1–2 s |
| `V41`, `V42` | three children, started concurrently | 3 s |
| `V21`–`V24` | four or five fresh interpreters, at 0.4–0.5 s each (U6's and U7's measured) | 3 s |
| `V7`–`V9` | about a dozen scratch repositories | 3 s |
| `V1`, `V2`, `V4` | the spike at 0.04 s a run | < 1 s |
| `V75`, `V78`, `V80`, `V82` | about ten small pytest children at 0.5–1 s | 7 s |
| Everything else | AST and planted records | 2 s |
| **In-process subtotal** | | **about 35 s** |
| `V79`, reverse-order child | the subtotal less the two spawning tests, plus start-up | about 34 s |
| `V74`, register child | other units' controls 2.5 s (prototype), `V35` 2 s, `V42` 2.5 s, `V75` 2 s, git and import controls 4 s, collection 2 s | about 15 s |
| **U8's share** | | **about 85 s, against 120 s** |

**How it is measured at code generation.** No timing assertion enters the suite. Both runs are
cache-free (`PYTHONDONTWRITEBYTECODE=1 RUFF_NO_CACHE=true`, `-B`, `-p no:cacheprovider`) on the same
machine:

1. `.venv/bin/python -B -m pytest -p no:cacheprovider --durations=0`
2. the same command with `--ignore=tests/verification`

U8's share is the difference in wall time. Both runs include check 61, so the difference is compared
with 240 s. The table above is compared with `--durations=0`, `V74`'s XML `time` attribute, and
`V79`'s summary line. Exceeding either bound is a finding at the code-generation gate, raised with the
measured parts. It is not silently traded against the reverse-order or register scope.

## Coverage summary

- **61 of 61 sub-requirements map to at least one check.** `traceability.json` lists the check
  numbers per `NFR`, pulled mechanically from `security-requirements.md`.
- Twelve are discharged here **only in part**. The rest is owed elsewhere:

| Sub-requirement | Owed to | The owed part |
|---|---|---|
| `NFR4.4` | U9 | Appending the completion record before verification |
| `NFR5.4`, `NFR9.4` | U9 | Evaluating the shape row on the default 20,000-claim world |
| `NFR13.3` | U9 | The README entry for the order command, its seeds and its cost |
| `NFR14.1` | U9 | Wrapping details to 76 columns |
| `NFR7.2` | U9 | Mapping `thesis_outcome` to exit status |
| `NFR15.1` | U9 | Where the gate's stdout progress sits beside the report |
| `NFR13.7` | U5 | The `__pycache__` its child writes |
| `NFR10.1` | U6 | Check 61, which already carries the assertion |
| `NFR10.2` | Code summary | The interpreter independence of the digest, which is evidence, not a check |
| `NFR3.7`, `NFR2.5` | User Stories | The wording of `AC9.2.2` and `AC3.2.5` |

- **Check count by group:**

| Group | Checks | Count |
|---|---|---|
| A, the pin | `V1`–`V9` | 9 |
| B, the rename | `V10`–`V11` | 2 |
| C, the scanner | `V12`–`V19` | 8 |
| D, imports | `V20`–`V25` | 6 |
| E, SQL | `V26`–`V28` | 3 |
| F, U3 change, U8's side | `V29`–`V32` | 4 |
| G, correctness | `V33`–`V39` | 7 |
| H, identity | `V40`–`V45` | 6 |
| I, gate rows | `V46`–`V47` | 2 |
| J, shape | `V48`–`V51` | 4 |
| K, records and results | `V52`–`V57` | 6 |
| L, distribution | `V58`–`V63` | 6 |
| M, report | `V64`–`V70` | 7 |
| N, register | `V71`–`V75` | 5 |
| O, independence | `V76`–`V82` | 7 |
| P, progress | `V83` | 1 |
| Q, other units | `V84`–`V91` | 8 |
| **Total** | | **91**, plus `VL1` |

## The checks that matter most

- **`V7` and `V8`.** `AC9.5.1` is the one criterion no code change can satisfy. `V8`'s three `FAIL`
  cases are the only proof that `V7` can fail. `V7`'s `PASSED`, rather than `SKIPPED`, after commit 1
  is the only proof that the pin landed.
- **`V35`.** Without it, the zero diff is unproven. Its first assertion stops a mutation that changes
  nothing from passing vacuously.
- **`V71` and `V74`.** They keep a new gate from shipping unclassified, and a registered control from
  passing by skipping. The count is taken over distinct runnable IDs, parametrized IDs are bracketed,
  and check 61 is deselected rather than run, so the child cannot recurse.
- **`V22`'s closure literal.** It makes `BR9.3`'s narrowed static scope visible, which answers R-2.
- **`V41` and `V42`.** They are the only cross-interpreter identity check that runs without a model.

## Checks deliberately NOT in this unit

- **U5's check 3 and U5's shape tests in `test_correctness.py`** are neither duplicated nor
  registered. Every test in that module depends on the `production` fixture, which took 94.53 s of
  setup here. That violates `SD6`'s cost rule. `V35` and `V48`–`V50` are this unit's own controls.
  `BR1.9`'s and `BR4.5`'s "registered rather than duplicated" reduces to "not duplicated" for these
  tests. They still run once per default pass, in U5's tree.
- **U4's two-direction gate tests** are U4's. No universe member takes them, because `V47`'s stubs are
  cheaper.
- **Any change to U2's reader.** `E41` stays accurate (`BR5.5`).
- **The 20,000-claim end-to-end model-free verification**, the README, wrapping, exit mapping, and the
  placement of stdout progress. All are U9's.
- **The digest's independence from the interpreter** is evidence in the code summary, not a check
  (`NFR10.2`). Python 3.9 is below the floor.
- **Clone-and-run end to end** belongs to the packaging unit and U9.

## What must never be in this unit's checks

- A register control that builds the default 20,000-claim world, or any control whose cost is
  avoidable with a stub.
- A live model call in the default selection, or an assertion about the thesis outcome in `VL1`.
- A timing assertion.
- A git command that writes to the real repository. That includes plain `git status`. Write verbs are
  used only in scratch repositories under `tmp_path`.
- An import of the reference script, or an exclusion keyed to a filename pattern.
- A comparison of one path with itself: a verifier-produced manifest, or one evaluation compared with
  itself.
- A shuffle that calls the global `random` module, and a child environment built from nothing, the
  `-I` pin excepted.
- A cache left in the working tree by a U8 child.
- A register entry naming a `SUITE_SPAWNING_NODE_IDS` member as runnable.

## What other units must change

| Unit | Change | Where decided |
|---|---|---|
| U3 `synthetic_data` | Two identity fields, `manifest_identifier`, the resolved claim count, and one edited test (`V84`–`V89`), in commit 2 | `SD2`, functional-design `Q2`, NFR `Q2` |
| U1 `packaging` | Four exclusion entries lifted, two guard tests deleted, one evidence test re-keyed (`V11`, `V90`), in commit 2 | `BR8.7`, `SD1` |
| U9 `runner` | The nine items owed in `security-design.md`, plus the README's corrected cost of about 20 minutes for the order command | `security-design.md` |
| U5 `semantic_layer` | Add `-B` to `tests/semantic_layer/_support.py`'s child. This is hygiene, not a gate | `NFR13.7` |
| User Stories | The wording of `AC9.2.2` (the executor, the loader, `predicates.py`) and of `AC3.2.5` | `BR9.2`, `BR2.7` |

`pyproject.toml` needs no new marker. `testpaths` already covers `tests/`, and `python_files` keeps
`_static_scan.py`, `_git.py`, `_children.py`, `negative_control_register.py` and
`order_independence.py` uncollected. `requirements.txt` stays at 27 pins.

## Sources

- `./../nfr-design/security-design.md` (`SD1`–`SD14`), `logical-components.md` and
  `nfr-design-questions.md` (`Q1`, `Q2`), together with `reviews/review-01.md`. From that review:
  - R-1 is applied in group N;
  - R-2 is applied in `V22`;
  - R-3 is applied in `V28`.
- `./../nfr-requirements/security-requirements.md` (61 sub-requirements, and the Owed table),
  `tech-stack-decisions.md` (`D1`–`D9`), and `nfr-requirements-questions.md`.
- `./../functional-design/rules.md` (68 rules), `functional-spec.md` (`W1`–`W6`), `entities.md`
  (`CheckIdentifier`, `NegativeControlRegisterEntry`), and `functional-design-questions.md`
  (`Q1`–`Q8`).
- `<record>/inception/contract-design/contract-summary.md`: `C4` and `C15` as amended, `C6` and `C14`.
- `<record>/construction/refusal-evaluation/infrastructure-design/cicd-pipeline.md`: the template.
- `aidlc/spaces/default/memory/team.md` (Way of Working, Testing Posture, Deployment, Code Style) and
  `project.md`.
- **Built source read:**
  - `pyproject.toml` and `requirements.txt`;
  - `tests/test_packaging.py`;
  - `tests/harnesses/test_determinism.py` (checks 61 and 62);
  - `tests/synthetic_data/test_manifest.py` (checks 13–17);
  - `tests/semantic_layer/test_correctness.py` and `_support.py`;
  - `tests/ontology/test_gate.py`;
  - `tests/refusal_evaluation/test_results.py` and `test_boundaries.py`;
  - `meaninggate/synthetic_data/generator.py`, `manifest.py` and `parameters.py`;
  - `meaninggate/ontology/terms.py` and `gate.py`;
  - `meaninggate/semantic_layer/executor.py`;
  - `meaninggate/foundations/__init__.py` and `model_client.py`;
  - `meaninggate/harnesses/ungoverned.py`;
  - `meaninggate/refusal_evaluation/results.py`.
- **Executed under `/tmp/u8id/`, bytecode off, in a scratch copy of the tree:**
  - the default selection without check 61: 421 passed, 193 s;
  - `--durations=0`;
  - the AST enumeration of exception classes (45);
  - a prototype register child over 27 existing controls: 34 test cases, 2.48 s;
  - pytest's handling of a positional ID that is also `--deselect`ed, and of an unknown ID;
  - four gate runs on 300-claim worlds;
  - a 300-claim claim-path evaluation;
  - the spike's digest.

  The one failure in the timing run was `test_gitignore_excludes_the_environment_and_the_warehouse`,
  an artifact of the scratch repository. The scratch copy also reproduced U5's `__pycache__` residue
  under a parent that set `PYTHONDONTWRITEBYTECODE=1`.

## Assumptions & Open Questions

- **No question is raised.** Every judgement this stage needed was settled by functional-design
  `Q1`–`Q8`, NFR-requirements `Q1`–`Q2` or NFR-design `Q1`–`Q2`. The points below are consequences of
  those decisions, stated so that the reviewer can check them.
- **`SD1`'s stop point, condition 4, cannot hold literally for a full default run at commit 1.** The
  reason is U5's child, which builds its environment without the bytecode flag. It was measured again
  here, and the residue appeared even under a parent that set `PYTHONDONTWRITEBYTECODE=1`. The stop
  point above therefore compares against that known residue, and removes it. The fix stays owed to
  U5.
- **The squash-merge practice and `Q1`'s two trunk commits interact.** One squash holding both commits
  would fail `V7` on `main`. The pin reaches `main` first, as `W5` says.
- **`SD6`'s count rule is refined in two ways.**
  - Several entries may share one control, as `V35` serves two rows. So the `testcase` count is
    compared with **distinct** runnable IDs.
  - A parametrized control is named by its bracketed ID. Otherwise one entry matches several test
    cases: 27 IDs gave 34 cases, as measured.
- **Check 61 is collected but not run in the register child** by passing its ID and `--deselect`ing
  it. That keeps `SD6`'s "one child", and pytest's return code 4 on an uncollectable ID keeps the
  collection proof.
- **Three wordings are applied by their evident intent.**
  - `NFR8.3`: the check imports every verification submodule, per `SD4`'s own warning.
  - `NFR7.1`: `Decimal(<str Constant>)` is treated as a literal.
  - `NFR5.4`: `V51` uses a 300-claim world rather than a 4,000-claim one.
- **`NFR5.4` names `GenerationParameters`.** The built class is `GeneratorParameters`, which `SD11`
  already uses.
- **`security-design.md`'s closing note still says `Q1` and `Q2` are open.** Its own header, and
  `nfr-design-questions.md`, record both as decided on 2026-09-28.
- **The budget is an estimate from measured parts.** The register child and the reverse-order child
  are its largest terms. It is confirmed or refuted only by the measurement at code generation.
- **Eight exception classes have no test that names them today.** Their classification is code
  generation's work under the rule in group N, and `V71` makes an omission fail.
