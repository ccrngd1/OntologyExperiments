# Code Generation Plan — unit `verification`

This plan creates the package `meaninggate/verification/` and the suite side under
`tests/verification/`, plus `tests/conftest.py` and `tests/order_independence.py`. Together they
implement checks `V1`–`V91` and the opt-in `VL1` of `../infrastructure-design/cicd-pipeline.md`. The
plan also makes the changes to U1 and U3 that group Q assigns to this unit.

**This unit lands as two commits, and the human makes both** (functional-design `Q1`, `SD1`).
`AC9.5.1` is a property of history: the pin has to be committed before anything modifies the
reference script. So the plan has two phases, and each ends at a hard stop.

- **Phase 1** builds the pin and nothing else. The spike stays untouched at its root path. The
  developer then stops and reports. **COMMIT 1 is made by the human.**
- **Phase 2** begins only after the orchestrator confirms that commit 1 exists and that `V7` reports
  `PASS`. It renames the spike and builds the rest of the unit. It ends at a second stop. **COMMIT 2
  is made by the human.**

The developer never commits, never runs `git add`, `git mv`, `git rm` or `git commit` on the real
repository, and never runs plain `git status`. Git write verbs are used only inside scratch
repositories under `tmp_path`.

## Files this plan creates or changes

Commit column: **1** means the file is created in Phase 1 and belongs to commit 1. **2** means
Phase 2. **1, then 2** means created in Phase 1 and grown in Phase 2.

### Inside this unit: `meaninggate/verification/`

Fifteen runtime modules, as `logical-components.md` lists them.

| File | Role | Commit |
|---|---|---|
| `__init__.py` | Lazy public surface (PEP 562), a literal `__all__` and a drift guard against the export mapping. It never imports a submodule eagerly and never names the reference. At commit 1 it exports only `PinnedReferenceOutput` and `PINNED_REFERENCE_OUTPUT` | 1, then 2 |
| `reference_output.py` | `PinnedReferenceOutput` and `PINNED_REFERENCE_OUTPUT`: digest `096eb20d…1783ee7`, six rates as decimal strings, six denominators, descending order, `"3.38"`, band `("2.87", "4.05")`, both interpreters, pristine blob `38a09ac9…`, both paths | 1 |
| `catalogue.py` | `CheckIdentifier` (declaration order is catalogue order), `ThesisOutcome`, `CARRIES_A_VERDICT`, `ALLOWED_STATES`, and the two row tuples by mode | 2 |
| `report.py` | `CheckResult`, `VerificationReport`, `CheckResultRefused`, `Finding`, `refuse_malformed_row`, and `settle`, the unit's one `derive_check_state` site | 2 |
| `request.py` | `VerificationRequest`, `GovernedClaimPathHandles`, and the `GovernedAnswerView` and `GovernedClaimView` protocols | 2 |
| `provenance.py` | `ClaimProvenance`, `ClaimSetSignature`, `canonical_text`, and the claim-set, four-part-provenance and prose-identity findings | 2 |
| `claim_path.py` | `GovernedClaimPathEvaluation`, one model-free evaluation through U5 and U4, its verified provenances, and the evaluations-reproducibility finding | 2 |
| `manifest_comparison.py` | `ENVELOPE_FIELDS`, `ManifestFieldAccounting`, and the answer-field and six-definition comparisons | 2 |
| `gate_checks.py` | The three gate rows. Four small worlds through U3's injector, and a branch on `outcome_kind` only | 2 |
| `reference_shape.py` | The shape row in `Fraction` arithmetic, and `CALIBRATED_CLAIM_COUNT` | 2 |
| `record_integrity.py` | `record_integrity_findings`, for both the full-run record and the scoring record | 2 |
| `evaluation_results.py` | This unit's own `C14` reader with its literal field lists, `EvaluationResultsMalformed`, and the results row | 2 |
| `distribution.py` | `DistributionObservation`, the `W3` computation, the two expectation literals and the thesis outcome | 2 |
| `verifier.py` | `verify_full_run` and `verify_model_free`: the `W1` and `W2` sequences, assembly in catalogue order, and progress | 2 |
| `reference_six_denial_rates.py` | The spike, moved byte-identically from `six-denial-rates.py`, then commented and lint-fixed. It is excluded from every scan by its recorded path, and it is never imported | 2 |

`logical-components.md` allows two modules to merge if their concept turns out to be one. It forbids
moving `settle` out of `report.py`.

### Tests

Twenty-three files: twenty-one under `tests/verification/`, and two at `tests/`.

| File | Role or checks | Commit |
|---|---|---|
| `tests/verification/__init__.py` | Empty package marker | 1 |
| `tests/verification/_static_scan.py` | The one shared AST scanner (`SD3`, `D6`), complete at commit 1. Not collected | 1 |
| `tests/verification/_git.py` | The one read-only git helper (`D3`) and the scratch-repository builder with its throwaway identity. Not collected | 1 |
| `tests/verification/test_reference_pin.py` | `V1`–`V9` at commit 1. `V10` and `V11` are added in Phase 2 | 1, then 2 |
| `tests/verification/_children.py` | The one child-interpreter helper (`D8`): inherited environment, `-B`, and the pytest flags. Not collected | 2 |
| `tests/verification/negative_control_register.py` | The register table, `SUITE_SPAWNING_NODE_IDS`, `register_child_argv` and the loader. Not collected | 2 |
| `tests/verification/_support.py` | Planted `C11` records, planted `C16` answers, stub gates and stub executors, the small-world builder, and planted source texts. Not collected | 2 |
| `tests/verification/test_node_ids.txt` | The committed check-to-node-ID list that `V82` compares against by exact name | 2 |
| `tests/verification/test_structure.py` | `V12`–`V28` | 2 |
| `tests/verification/test_manifest_identity.py` | `V29`–`V32` | 2 |
| `tests/verification/test_correctness.py` | `V33`–`V39` | 2 |
| `tests/verification/test_identity.py` | `V40`–`V45` | 2 |
| `tests/verification/test_gate.py` | `V47` | 2 |
| `tests/verification/test_shape.py` | `V48`–`V50` | 2 |
| `tests/verification/test_records.py` | `V52`, `V53` | 2 |
| `tests/verification/test_results.py` | `V54`–`V57` | 2 |
| `tests/verification/test_distribution.py` | `V58`–`V63` | 2 |
| `tests/verification/test_report.py` | `V46`, `V51`, `V64`–`V70`, `V83`, and the one module fixture: the real 300-claim model-free `W2` | 2 |
| `tests/verification/test_negative_control_register.py` | `V71`–`V75` | 2 |
| `tests/verification/test_independence.py` | `V76`–`V82` | 2 |
| `tests/verification/test_live.py` | `VL1`, marked `live_model` | 2 |
| `tests/conftest.py` | The `--shuffle-seed` hook (`D1`). It does nothing without the option | 2 |
| `tests/order_independence.py` | The order command (`D2`), with two seed literals. Not collected | 2 |

`V46`, `V51` and `V83` read the report that `V67`'s module fixture builds, so they sit in
`test_report.py` beside it. That keeps the one real verification to one build, which is what the
budget counts. `pyproject.toml`'s `python_files = ["test_*.py"]` already keeps `_static_scan.py`,
`_git.py`, `_children.py`, `_support.py`, `negative_control_register.py` and
`order_independence.py` uncollected.

### Outside this unit, all in Phase 2

Five sites, as `logical-components.md` lists them, plus the root path the move vacates.

| File | Change | Decided |
|---|---|---|
| `six-denial-rates.py` | Removed from the root by the byte-identical move into `meaninggate/verification/` | `BR8.4`, `SD1` |
| `meaninggate/synthetic_data/generator.py` | `ROOT_CAUSE_RELATION = "authorization_request_for_cohort_member"`. The one `record_root_cause` call (line 179) gains `root_cause_relation=` and `accountable_party_identifier=absent_health_system.health_system_identifier`. Line 189 records `replace(parameters, claim_count=claim_count).as_recorded()` | `SD2`, NFR-design `Q2` |
| `meaninggate/synthetic_data/manifest.py` | The three names in `MANIFEST_TOP_LEVEL_FIELDS`, the dataclass, `_build_payload` and `read()`'s `required` tuple. `record_root_cause` gains the two keyword-only parameters. `close()` builds `manifest_identifier` as `f"ground-truth-manifest:seed-{seed}:claims-{claims}"` | `SD2`, NFR-requirements `Q2` |
| `tests/synthetic_data/test_manifest.py` | Check 13 updated (`V84`), the only existing U3 test that changes. Four new tests (`V85`–`V88`) | `SD2` |
| `pyproject.toml` | The four reference exclusions removed: two in ruff's `extend-exclude` and two in mypy's `exclude`. `force-exclude = true` and `"aidlc/**"` stay. The comment prose that says to remove the entries at the pin is rewritten to say why the remaining entries stay | `BR8.7`, `V11` |
| `tests/test_packaging.py` | `test_reference_implementation_is_excluded_from_tooling` and `test_force_exclude_actually_refuses_an_explicit_path` deleted. `test_gitignore_does_not_hide_the_evidence` re-keyed to the post-rename path, and it gains an existence assertion (`V90`) | `BR8.7`, `SD1` |

`requirements.txt` stays at 27 pins. `pyproject.toml` needs no new marker. No U2, U4, U5, U6 or U7
file changes. U5's hygiene item, adding `-B` to `tests/semantic_layer/_support.py`'s child, stays
owed to U5 (see Assumptions).

## Ordered steps

### Phase 1 — the pin (commit 1)

1. **Pre-flight, read-only.**
   - `git branch --show-current` must print `main`. It did when this plan was written, and the only
     commit is `ace5e59`, with no remote. So `team.md`'s note that the branch "is currently `master`"
     is stale, and no rename is needed. If it prints anything else, stop and report.
   - `git --no-optional-locks ls-files -s six-denial-rates.py` and `git hash-object
     six-denial-rates.py` (no `-w`) must both give `38a09ac95e3aeb7b0ca38eb51774977a5e6a5feb`.
   - Confirm that `pyproject.toml` holds the four exclusion entries and that U1's two guard tests
     exist. Leave all of them untouched.
   - Record the working tree's cache listing (`__pycache__`, `.ruff_cache`, `.mypy_cache`,
     `.pytest_cache`, outside `.venv/`) as the baseline for stop-point check 5.
2. **Project structure.** Create `meaninggate/verification/` and `tests/verification/`. Phase 1 puts
   exactly six files in them. Nothing else is created in this phase.
3. **Verify the runner and record the unit-scoped command.** Run
   `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider -rA tests/verification/`.
   On the empty package it must collect zero and exit 5. Record the command in
   `unit-test-instructions.md`. Then run the whole default selection once, cache-free, and record the
   baseline pass count. The last measured figure was 423 passed and 3 deselected.
4. **Test-first, because the expected values already exist: the pin's figures.** Write
   `test_reference_pin.py`'s `V1`–`V5` against the measured digest, the six rates and denominators,
   `"3.38"`, and U3's `REFERENCE_RATES` and `SPREAD_RATIO_BAND`. See them fail, because the module
   they import does not exist. Then write `reference_output.py`, and run `V1`–`V5` green.
   - `V1` and `V2` run the spike as `[sys.executable, "-I", "-B", path]` from `tmp_path`, calling
     `subprocess` directly. `-I` is `D4`'s one exception to the inherited environment, and
     `_children.py` does not exist at commit 1.
   - `V2` perturbs a **copy** in `tmp_path`, never the file itself.
   - Run `V4`'s control once with the 4745 denominator changed to 4746, and record that it failed.
5. **`_static_scan.py`, complete** (`SD3`). It holds every scan `SD3` lists, including `sql_sites`,
   `name_is_fixed_text`, `import_closure` and `state_assignments`, because its consumers in Phase 2
   must not change the walker they test. At commit 1 it imports only the standard library and
   `meaninggate.verification.reference_output`. Then write `V6`: `reference_mentions` over
   `meaninggate/**` and `tests/**`, the four planted forms and their `TYPE_CHECKING`-`else`
   variants, and a fresh `-B` interpreter with the inherited environment. Run it green.
6. **`_git.py`, then `V8`, `V9` and `V7`** (`SD1`, `D3`).
   - The helper has one `subprocess` call site. It calls `git --no-optional-locks -C <root>` with the
     plumbing allowlist, removes `GIT_DIR`, `GIT_WORK_TREE` and `GIT_INDEX_FILE`, and sets
     `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_CONFIG_NOSYSTEM=1`. The scratch builder refuses any root
     outside `tmp_path` before a process starts.
   - The ancestry logic is a function that returns a verdict: pass, fail with a reason, or skip with
     a reason. `V7` turns a skip verdict into `pytest.skip`. `V8` asserts on verdicts directly, so its
     three skip cases pass rather than skipping `V8` itself.
   - Write `V8`'s eight scratch cases and `V9`, then run them green. The three `FAIL` cases are the
     load-bearing ones.
   - Then run `V7` on the real repository. It must report `SKIPPED` with the reason "the pin commit is
     not yet in history, and the file is pristine".
7. **`meaninggate/verification/__init__.py`**, the lazy surface exporting only the two names. Re-run
   `test_reference_pin.py`.
8. **Stop-point checks, exactly as `cicd-pipeline.md` lists them.** All six must hold on commit-1
   content, with the spike still staged and pristine:
   1. `.venv/bin/python -B -m pytest -p no:cacheprovider -rA tests/verification/` passes. `V1`–`V6`,
      `V8` and `V9` pass. `V7` reports `SKIPPED` with the reason "the pin commit is not yet in
      history, and the file is pristine". No other test in the directory skips.
   2. `RUFF_NO_CACHE=true .venv/bin/python -B -m pytest -p no:cacheprovider` passes: the whole default
      selection, including check 61.
   3. `.venv/bin/ruff check --no-cache .`, `.venv/bin/ruff format --no-cache --check .` and
      `.venv/bin/mypy` are clean. The reference script is still excluded by the unchanged entries.
   4. `git --no-optional-locks ls-files -s six-denial-rates.py` shows blob `38a09ac9…`, and
      `git hash-object six-denial-rates.py` (without `-w`) gives the same blob.
   5. The working tree's cache listing is compared before and after check 2. It may differ only by
      the `__pycache__` directories U5's child writes: under `meaninggate/`,
      `meaninggate/foundations/`, `meaninggate/semantic_layer/`, `meaninggate/ontology/`,
      `meaninggate/synthetic_data/` and `tests/semantic_layer/`. Remove exactly those. Any other
      entry is a finding.
   6. `tests/verification/` adds nothing to that residue (`V77`'s property, checked here by listing).

   Run `mypy` as `.venv/bin/mypy --cache-dir /tmp/u8cg-mypy-cache`. `cicd-pipeline.md`'s command
   omits a cache flag, and a default `.mypy_cache` would land in the working tree, where
   `.gitignore` does not cover it. The check itself is unchanged.
9. **Record the commit-1 evidence** in the Commit 1 section of `code-summary.md`. Record each
   stop-point result verbatim, including `V7`'s skip reason. Also record the baseline and after cache
   listings, the residue removed, and `V2`'s and `V4`'s one-time failing runs. The file is completed
   at step 38.
10. **HARD STOP — "COMMIT 1 — human".** The developer stops and reports: the six stop-point results,
    and the paths below. The developer makes no commit and stages nothing.

    **Everything U1–U7 built is untracked today, and it must be in commit 1 or an earlier commit.**
    The pin's tests import `meaninggate` and run under `pyproject.toml`'s configuration, so a commit
    holding only the six U8 files would not pass its own tests. What the human commits:

    | Path | Status today | Why |
    |---|---|---|
    | `meaninggate/` (all of U1–U7, plus `verification/__init__.py` and `reference_output.py`) | untracked | The pin's tests import it |
    | `tests/` (all of U1–U7's tests, plus the four `tests/verification/` files) | untracked | The pin itself, and the default selection |
    | `pyproject.toml`, `requirements.txt` | untracked | Tool and pytest configuration, and the pins |
    | `LICENSE`, `README.md` | untracked | `tests/test_packaging.py` reads both. `team.md` requires the licence before sharing |
    | `.gitignore` | tracked, **modified** | `SD1` calls it untracked. It is tracked, and its changes carry C2's exclusions |
    | `six-denial-rates.py` | staged at blob `38a09ac9…` | Must stay byte-identical |

    - **The human's call:** the `aidlc/` record tree, memory, `codekb/` and `knowledge/` (the
      workspace convention is to commit them), and the modified `.claude/hooks/aidlc-continue-workflow.ts`.
    - **Never staged:** `.venv/`, `__pycache__/` and `*.duckdb`, which are ignored; and `.ruff_cache/`,
      `.mypy_cache/` and `.pytest_cache/`, which are **not** ignored. The developer confirms before
      stopping that none of the last three exists.
    - The commit goes **directly on `main`** (`W5`), as its own commit, never squashed with commit 2.
      `V7` fails on `main` if one commit holds both the pin and the rename. The human may split U1–U7
      into earlier commits, provided the spike is pristine in each and the pin commit is the first
      to contain `test_reference_pin.py`. A message naming the Bolt slug, `reference-pin`, follows
      `team.md`'s convention.
    - A suggested sequence, for the human to run or adapt:
      `git add meaninggate tests pyproject.toml requirements.txt LICENSE README.md .gitignore`, then
      `git diff --cached --stat`, then `git ls-files -s six-denial-rates.py` (still `38a09ac9…`), then
      `git commit`.

### Phase 2 — the rename and the rest of the unit (commit 2)

Phase 2 begins **only after the orchestrator confirms that commit 1 exists and that `V7` reports
`PASS`.**

11. **Confirm the pin landed, before any commit-2 edit.** Run the three after-commit checks from
    `cicd-pipeline.md` and record them:
    - `.venv/bin/python -B -m pytest -p no:cacheprovider -rA tests/verification/test_reference_pin.py`
      shows `V7` as `PASSED`, and nothing in the file is skipped.
    - `git --no-optional-locks rev-list --reverse HEAD -- tests/verification/test_reference_pin.py`
      prints exactly one commit, and it equals `git rev-parse HEAD`.
    - `git ls-tree HEAD -- six-denial-rates.py` gives the pristine blob.

    A `SKIPPED` here means the commit did not contain the pin. **Stop and ask the human.**
12. **The rename, as a byte-identical move.** Move the file to
    `meaninggate/verification/reference_six_denial_rates.py` with a filesystem `mv`, not `git mv`, so
    the index stays the human's. `git hash-object` (no `-w`) of the new path must equal `38a09ac9…`.
    Then run `test_reference_pin.py`. `V1` is green on the new path, `V3` finds exactly one path, and
    `V7` is `PASSED`.
13. **Control first: `V10`.** Write `V10` and its two control copies, and see it fail on the
    uncommented file. Then add `BR8.6`'s comment on the `n_lines = random.choices(...)` statement, on
    the same line or the line above. The comment says that the draw advances the shared seeded stream
    for every claim, and that moving it changes every published figure. Then `V1` and `V10` must both
    be green.
14. **Control first: `V11`, then U1's side (`V90`).** Write `V11` and see it fail against today's
    `pyproject.toml`, naming the four entries. Then, in one step:
    - remove the four entries, keeping `force-exclude = true` and `"aidlc/**"`;
    - delete U1's two expiring guard tests, which removes the ruff subprocess that writes
      `.ruff_cache`;
    - re-key `test_gitignore_does_not_hide_the_evidence` to the post-rename path, and add the
      existence assertion.

    Then `V11` and `tests/test_packaging.py` must be green.
15. **The 17 lint findings and the format difference**, in the renamed file only: 12 `E741`, 3
    `E501` and 2 `E702`, as measured.
    - Run `V1` after each edit. The digest must stay green throughout.
    - `E741` renames use domain-faithful names (`team.md`).
    - No fix moves or removes the load-bearing draw, and `V10`'s comment stays adjacent after
      `ruff format`.
    - A suppression is allowed only if it is narrow, names one rule, and carries its reason.
    - Then `ruff check`, `ruff format --check` and `mypy` must be clean over the package, with the
      file included.
16. **`_children.py`, then `V76`** (`D8`, `SD13`). The helper builds its environment from
    `os.environ`, with the root prepended to `PYTHONPATH`, adds `-B`, and for pytest children adds
    `-p no:cacheprovider` and a `--basetemp` under `tmp_path`. Route `V6`'s fresh-interpreter child
    through it. `V1` and `V2` keep their direct `-I -B` call. Run `V76` green.
17. **The U3 change (`SD2`), test-first, because `C4`'s amended 14-field shape already exists.**
    - Update check 13 (`V84`), and write `V85`–`V88` in `tests/synthetic_data/test_manifest.py`.
    - Write `V29`–`V32` in `test_manifest_identity.py`.
    - See each fail for its own reason:
      - check 13 and `V85` raise `TypeError`, because the keyword-only parameters do not exist yet;
      - `V86`, `V87` and `V29` fail because the fields and the literal do not exist yet;
      - `V32` and `V88` fail on the claim count: a 300-claim world records 20000 today.
    - Implement the change in `generator.py` and `manifest.py`, as the table above lists it.
    - Run `tests/synthetic_data/` green (`V89`) and `test_manifest_identity.py` green. Record in the
      code summary that the diff of `tests/synthetic_data/` touches one existing function body.
    - **Hard stop within the phase:** run the whole default selection, and it must be green before
      U8's runtime modules begin. U5's correctness tests read the manifest, and any regression must be
      attributable to this one change.
18. **`catalogue.py` and `report.py`, test-first, because `C15`'s amended shape already exists.** Write
    `V64`–`V66` against `C15` as amended. See them fail, implement, and run them green.
19. **`request.py` and `provenance.py`**, then `V43`–`V45`, run green.
20. **`reference_shape.py`, test-first, because the six measured reference rates already exist.** Write
    `V48`–`V50` against `PINNED_REFERENCE_OUTPUT`'s figures, see them fail, implement, and run them
    green.
21. **`manifest_comparison.py`, test-first, because the ground-truth manifest is the oracle.** Write
    `V33`, `V34`, `V37` and `V39` against `C4`'s 14-field shape and `BR1.4`–`BR1.8`. See them fail,
    implement, and run them green.
22. **`claim_path.py`**, then `V35`, `V38` and `V40`–`V42`, run green.
    - `V35` makes its first assertion before anything else: the mutated executor's numerator or
      denominator must differ from the unmutated one.
    - `V41` and `V42` start their children through `_children.py`.
23. **`gate_checks.py`**, then `V47`, run green.
24. **`record_integrity.py`**, then `V52` and `V53`, run green. `V52` rebuilds `E41`'s record with the
    real U2 store in `tmp_path`.
25. **`evaluation_results.py`**, then `V54`–`V57`, run green.
26. **`distribution.py`**, then `V58`–`V62`, run green.
27. **`verifier.py`**, then the checks that need it:
    - `V36`, `V68`, `V69` and `V70`, which are stub-driven;
    - then `V67`'s module fixture, the one real model-free `W2` on a 300-claim world, with `V46`, `V51`
      and `V83` reading its report and redirected streams.

    Run all of them green.
28. **`__init__.py`, grown to its full lazy surface last**, then `V63`, run green.
29. **`tests/conftest.py`, then `V78`. Then `tests/order_independence.py`, then `V80`.**
    - The hook uses an owned `random.Random(seed)`. It shuffles module order, then items within each
      module, and states the seed in the report header.
    - Code generation chooses the two distinct seed integers for `SHUFFLE_SEEDS` and records them in
      the code summary.
    - `V78` works on a byte copy of the real `conftest.py`.
30. **The cross-cutting structural suite, written last, as `team.md`'s ordering requires:**
    `test_structure.py`, `V12`–`V28`, run green.
    - `V20`, `V22` and `V26` depend on `components.md`'s component boundaries (R-1). `V20` enumerates
      44 modules plus this unit's 14, excluding the reference: 58, counted from disk and never typed
      in. `V26` checks the role allowlist by set equality.
    - `V22`'s closure literal is **measured now** and committed. Record the measured set against the
      design's prediction in the code summary: `catalogue`, `report`, `record_integrity`,
      `evaluation_results`, `distribution`, `verifier`, `claim_path` and `gate_checks`. A difference
      is a finding, and it is stated, not silently absorbed.
31. **The register and the remaining independence checks.**
    - Classify the eight exception classes that no test names, under group N's rule:
      `GovernedHarnessMisconfigured`, `GovernedTermUnavailable`, `PresentationError`,
      `ToolSpecificationError`, `MaterialisationError`, `CompilationError`, `PredicateError` and
      `WarehouseSchemaDrift`.
      - A misconfiguration or programmer-error guard is `not_a_gate`, with its reason.
      - A refusal on a data condition is a gate. It gets a new planted-input control in
        `tests/verification/`, never a default-world test.
    - Write `negative_control_register.py`. Its universe comes from the four enumerated parts. It has
      12 row entries and 47 exception-class entries (45 plus U8's two), plus U8's suite assertions and
      check 61. `SUITE_SPAWNING_NODE_IDS` has three members: check 61's literal, and `V74`'s and
      `V79`'s node IDs.
    - Write `V71`–`V75` and `V77`, `V79` and `V81`, and run them green. `V73` needs `V79`'s function to
      exist, which is why they are written in one step.
    - `V74` passes check 61's ID **and** `--deselect`s it.
32. **`test_live.py`: `VL1`**, marked `live_model`. It asserts nothing about the ungoverned
    distribution or the thesis outcome. It is not run by default.
33. **`test_node_ids.txt`, then `V82`.** The list maps `V1`–`V83` to node IDs, plus any control added
    at step 31, plus `VL1`'s node ID on a line of its own. Then all of `tests/verification/` must be
    green, and `V79`'s reverse-order child must pass.
34. **The whole repository, cache-free** (`V91`).
    - `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider`: every earlier
      unit, check 61 (now running U8's tests in its child), `test_requirements_is_fully_pinned` at 27
      pins, and U7's `E41` unchanged.
    - Then `ruff check --no-cache .`, `ruff format --no-cache --check .` and
      `mypy --cache-dir /tmp/u8cg-mypy-cache`, all clean over the renamed file.
    - Compare the cache listing before and after. Only U5's known residue may appear, and it is
      removed.
35. **Budget measurement** (`NFR9.4`). No timing assertion enters the suite. On the same machine,
    cache-free (`PYTHONDONTWRITEBYTECODE=1`, `-B`, `-p no:cacheprovider`), measure:
    - `T1`: `.venv/bin/python -B -m pytest -p no:cacheprovider --durations=0`;
    - `T2`: the same command with `--ignore=tests/verification`.

    **U8's share is `T1 − T2`, and it is compared with 120 s, not 240 s** (infrastructure-design
    review R-2). The reason is that check 61's child is its own `pytest` invocation, and it does not
    inherit `--ignore`. So it runs U8's tests in both `T1` and `T2`, and the difference is U8's
    parent-side share alone. Also compare the parts table against `--durations=0`, `V74`'s XML `time`
    attribute and `V79`'s summary line. `2 × (T1 − T2)` against 240 s may be reported for
    information. It is not the bound. Exceeding 120 s is a finding at the code-generation gate,
    raised with the measured parts, and never traded against the register's or the reverse-order
    run's scope.
36. **The order-independence command.** Run `.venv/bin/python -B tests/order_independence.py` once. It
    runs the default selection under each of the two seeds, about 20 minutes in all. Record both
    seeds and both results.
37. **One-time evidence.**
    - For each new control in groups A–P, record the run in which it failed against its deliberately
      broken input (`V91`).
    - Run the spike under `/usr/bin/python3` (3.9.25), `-I -B`, from `/tmp`, and record its digest as
      `NFR10.2`'s evidence. That is evidence, not a check.
    - Report line coverage for `meaninggate/verification/` as a figure, from a standard-library
      `sys.monitoring` script under `/tmp/u8cg/`, outside the workspace.
38. **Write `code-summary.md`, `source-manifest.json` and `traceability.json`.** Every tally is computed
    from the files, never typed in.
    - `source-manifest.json` has `"unit": "verification"`, the bare string. It lists every path this
      unit writes that exists after commit 2. The root path's removal is stated in the code summary.
    - `traceability.json` has `"unit": "u8-verification"`.
39. **HARD STOP — "COMMIT 2 — human".** The developer stops and reports.
    - **Paths for commit 2:**
      - `meaninggate/verification/`;
      - the removal of `six-denial-rates.py`;
      - `tests/verification/`, `tests/conftest.py` and `tests/order_independence.py`;
      - `meaninggate/synthetic_data/generator.py` and `manifest.py`;
      - `tests/synthetic_data/test_manifest.py`;
      - `pyproject.toml` and `tests/test_packaging.py`.

      The record tree is the human's call, and caches are never staged, as at commit 1.
    - **After the human commits,** re-run `V7` on `main`. It must `PASS`, and
      `git merge-base --is-ancestor <commit 1> HEAD` must hold.
    - Splitting commit 2 further is the human's choice. Every later commit keeps `V1` green and
      descends from commit 1.

## Methodology

The Testing Contract below records **`custom`**. Applied here:

- **Test-first where the expected value already exists:**
  - The pinned spike's digest and its figures, at step 4.
  - `C4`'s amended 14-field shape (U3's change), at step 17.
  - `C15`'s amended shape, at step 18.
  - The six measured reference rates, at step 20.
  - The ground-truth manifest as the oracle, at step 21.

  Each is written and seen failing before the code it checks.
- **Control first for the three commit-2 changes to existing files** (`V10`, `V11`, and U3's
  updated check 13). The target state is specified before the edit, and seeing each check red first
  is its negative control.
- **Test-after, layer by layer, for everything else.** That covers `_git.py`, `_children.py`, and the
  runtime modules at steps 19 and 22–28. Each layer's checks run green before the next layer begins.
- **The cross-cutting self-verification suite is written last**, at steps 30–33, as scope item 6 of
  `team.md`'s ordering.
- **Two hard stops inside the order:** the whole default selection after the U3 change (step 17),
  and the two human commits (steps 10 and 39).

**No numeric coverage floor, per `team.md`.** The scope's 80% floor appears in the contract's
obligations, and `team.md`'s affirmed posture sets it aside explicitly: "Line coverage may be reported
as a number; it is not a gate". The approved refusal-evaluation plan applied the same reading. The
figure is reported at step 37.

**Standard volume** is met by the checks: thirteen default-path test modules at one to seventeen
checks each, with the pyramid deliberately flat, as `team.md` records. Most checks here are
cross-layer verifications.

## Testing Contract

```json
{
  "version": 1,
  "methodology": "custom",
  "source": "team",
  "ordering": "For each layer in the confirmed build order we implement the layer and then write and run its own assertions before the next layer begins, except where the expected answer already exists — the reference spike's pinned output, the ground-truth manifest that is the oracle for the governed answer, and the six already-measured reference rates — in which case we write that check first, and the cross-cutting self-verification suite is written last as scope item 6.",
  "scope": "mvp",
  "test_strategy": "standard",
  "project_type": "brownfield",
  "applicable_notes": [
    {
      "layer": "org",
      "text": "We treat tests as a first-class deliverable in every Bolt. The specific\nmethodology (TDD, BDD, ATDD, or classic test-after) is affirmed at\npractices-discovery and recorded in `team.md` under this heading with explicit\n`Methodology` and `Ordering` fields; Code Generation resolves those fields\nindependently from coverage, tooling, and scope notes.\n\nWhen no posture has been affirmed, our default per scope is:\n- **Methodology**: test-after\n- **Ordering**: implement each applicable testable layer, then write and run\n  that layer's tests.\n- `mvp`, `enterprise`, `feature`, `infra`, `classic` add an 80% line-coverage\n  floor and CI execution before merge.\n- `bugfix`, `security-patch` add a targeted regression for the specific\n  bug/vulnerability and require the existing suite to remain green.\n- `express` uses the Minimal strategy: requirement-driven unit tests (one per\n  requirement, with a happy-path floor per component); existing tests remain\n  green.\n- `poc`, `refactor`, `workshop` add no extra new-test floor and require the\n  existing suite to remain green.\n\nThe active `Test Strategy` still applies in every scope and determines test\nvolume/types. Scope floors are additive; they never reduce or replace the\nselected strategy.\n\nBuild and Test verifies defined coverage floors and affirmed quality targets;\nthey may not be weakened to make a step pass.\n\nAffirm a stricter posture in `team.md` if the team commits to one."
    },
    {
      "layer": "team",
      "text": "- **Methodology**: custom\n- **Ordering**: For each layer in the confirmed build order we implement the layer and then write and run its own assertions before the next layer begins, except where the expected answer already exists — the reference spike's pinned output, the ground-truth manifest that is the oracle for the governed answer, and the six already-measured reference rates — in which case we write that check first, and the cross-cutting self-verification suite is written last as scope item 6.\n\n`custom` is the honest value, and it is what the human affirmed (`Q3`): the\ncadence genuinely differs by layer. Most layers are test-after. Some are\ntest-first at no extra cost because their expected values exist before the code\nthat produces them — `VC-1`'s ground-truth manifest is delivered in layer 1, long\nbefore the governed path in layers 3 and 5, and `VC-3`'s tolerance is set against\nfigures the reference implementation produces today. `VC-4` specifies the\nvalidation gate's behaviour in both directions before the gate exists, which is\nspecification-first in shape. Recording `test-after` would misdescribe all three.\n\n- **No numeric coverage floor** (`Q7`). The confirmed verification criteria\n  (`VC-1` through `VC-7`) are our bar instead: they are stronger and far more\n  specific than a percentage. This project's verification risk is not concentrated\n  in unexecuted lines but in four properties — byte-identical reruns, a gate that\n  bites in both directions, a zero diff that is not a tautology, and run-to-run\n  identity of the governed answer. A suite could reach 90% line coverage while\n  getting every one of those wrong. Line coverage may be reported as a number; it\n  is not a gate.\n- **Per-layer assertions are the definition of done.** No layer counts as\n  delivered until its own assertions pass. The validation gate's two-direction\n  behaviour belongs to layer 4's definition of done specifically.\n- **Every gate gets a negative control.** Any check whose value lies in failing\n  when something is wrong is paired with a test proving that it does fail: the\n  validation gate is asserted to reject each seeded violation shape and to accept\n  clean data; the self-verifier is asserted to produce a non-zero diff when fed a\n  deliberately wrong metric definition. A gate with no negative control is\n  unproven however green the suite looks.\n- **A test that asserts a failure is itself a passing test.** We satisfy\n  `VC-4` with a green test whose subject under test is the gate: the gate exits\n  non-zero on a violation fixture and the report names the expected violated\n  shape; it exits zero on a clean fixture. We never satisfy a fail-on-violation\n  requirement by leaving the suite red.\n- **Three violation shapes, asserted independently, plus one clean control.** The\n  register names a denied line with no reason code, patient responsibility typed\n  as a denial, and a service date outside the coverage span. One combined dirty\n  fixture would pass even if two of the three were never detected.\n- **Correctness is verified, never asserted** (`VC-1`), and the diff compares two\n  independent paths. The ground-truth manifest is emitted by the generator from\n  the generative process — it knows what it created as it created it — and never\n  by querying the warehouse through the semantic layer. A manifest produced by the\n  path under test would make the zero diff prove that code equals itself.\n- **Determinism is checked, not described.** Reruns are byte-identical (`TC-7`);\n  the governed answer is identical across repeated runs, asserted in tests\n  (`VC-2`). The reference spike's stdout is pinned by digest, which is what makes\n  it safe to touch that file at all.\n- **Tests are independent and order-free.** No test may depend on being the first\n  to draw from a shared random stream. Until the generator takes its seed\n  per-call, a check over the reference spike runs it as a subprocess rather than\n  importing it, because a fresh interpreter gets a fresh stream.\n- **Tolerance for the six-rate reproduction** (`VC-3`): each rate within plus or\n  minus 2 percentage points of the reference implementation's committed figures,\n  with the descending ordering of the six definitions holding and the spread ratio\n  inside its confirmed band, each asserted separately rather than as one combined\n  check.\n- **Every one of the at least 20 ungoverned iterations is a distinct model call**\n  (`Q4`, `OC-1`). A cache may replay a recorded set of distinct runs for someone\n  who cannot make live calls; it may never manufacture variance that was not\n  observed. Replaying one cached response twenty times is a distribution produced\n  by the cache, not a finding about the agent.\n- **The ungoverned result is a measurement, not an assertion** (`VC-5`, `OC-1`).\n  Each run's answer, run identifier, model, and temperature are recorded to an\n  artifact, and the suite asserts that artifact is well-formed and covers at least\n  the required number of runs. Whether the distribution is non-degenerate is a\n  separately labelled thesis expectation, reported as a finding rather than\n  triaged as a defect — so a well-behaved ungoverned agent yields an honest\n  negative result instead of a red build, and instead of pressure to rig the\n  schema (`VC-7`).\n- **A failed model call is recorded as an error outcome in the distribution, never\n  silently retried away and never dropped.** Discarding failed iterations biases\n  the distribution in the demo's favour, which is exactly the dishonesty `VC-5`\n  and `VC-7` exist to prevent. Retries, where used, are visible in the record.\n- **The everyday test run needs no model access, no credentials, and no\n  spend.** That follows from `LC-2` together with `Q4`: clone-and-run is a\n  confirmed success criterion, and if the default test command made live calls a\n  prospective customer would need their own model access and their own budget to\n  see a green result. The live runs that produce the ungoverned distribution are a\n  separate opt-in, marker-gated command.\n- **Every governed claim resolves to a metric version, a graph path, a policy\n  citation, and a lineage identifier** (`VC-6`) — auditability is a test target,\n  not a narrative.\n- **The ungoverned failure must emerge from a realistically ambiguous schema\n  modelled on real payor naming, never from a rigged trap** (`VC-7`). This is the\n  constraint most easily satisfied dishonestly, and it is deliberately the harder\n  road.\n- **Tooling: `pytest`, pinned exactly** (`Q7`, `TC-2`), configured in\n  `pyproject.toml`. Nothing exists yet: `pytest` is importable only under the\n  ambient Python 3.9.25 and is absent under the Python 3.12.13 interpreter this\n  project targets, and no virtual environment exists. Runner and environment are\n  both created from zero before any test runs.\n- **The active `Test Strategy` is `Standard`** and governs volume and types\n  independently of the methodology above. The pyramid is deliberately flatter here\n  than usual: most of the confirmed success criteria are cross-layer\n  verifications, so the load-bearing tests are integration-shaped by nature.\n  Nobody should later \"correct\" that shape, and Standard volume is not licence to\n  pad with shallow unit tests while the hard assertions go unwritten.\n- **There is no test baseline to protect.** Nothing imports, tests, or references\n  the existing spike, so the brownfield Test Baseline safeguard has no suite to run\n  before changes — which is precisely why the digest pin over that file comes\n  early.\n\n- The six-rate reproduction band is plus or minus 1 percentage point per rate, narrowing the plus-or-minus-2 figure recorded earlier under this heading and in constraint VC-3. The band is a shape sanity check subordinate to the exact diff against the ground-truth manifest, not the correctness oracle: it compares the generated world's rates against the reference world's committed figures, and those two worlds are deliberately different, so the band's centre is not the generated world's true value. (learned 2026-09-22)"
    },
    {
      "layer": "project",
      "text": "- Before trusting an assertion, ask what would make it fail. Comparing one expression against itself in a single process is a tautology however important the property it names. Derive the two sides by independent routes, and where the property is about stability across runs, compare across a fresh interpreter rather than within one. (learned 2026-09-22)"
    }
  ],
  "obligations": {
    "strategy": "standard",
    "strategy_volume": [
      "Five to eight tests per component.",
      "Unit tests plus integration tests for key boundaries.",
      "Add E2E, performance, or security tests when requirements demand them."
    ],
    "scope_floor": [
      "Meet an 80% line-coverage floor.",
      "Run the selected tests in CI before merge."
    ],
    "combination_rule": "Apply every selected-strategy obligation and every scope-floor obligation; neither replaces the other, and a targeted scope regression may add the narrowest necessary test type beyond the strategy default."
  },
  "plan_profile": {
    "methodology": "custom",
    "runner_step": "Verify the existing test runner/configuration and record the exact unit-scoped command.",
    "runner_ready_before_first_test": true,
    "testable_layers": [
      "Data model / database behavior",
      "Repository / data access",
      "Business logic",
      "API / endpoint",
      "Frontend behavior"
    ],
    "steps": [
      "Project structure and production configuration skeleton.",
      "Verify the existing test runner/configuration and record the exact unit-scoped command.",
      "Custom ordering - For each layer in the confirmed build order we implement the layer and then write and run its own assertions before the next layer begins, except where the expected answer already exists — the reference spike's pinned output, the ground-truth manifest that is the oracle for the governed answer, and the six already-measured reference rates — in which case we write that check first, and the cross-cutting self-verification suite is written last as scope item 6.",
      "Implementation and tests - preserve that exact ordering; do not convert it to layer-local TDD.",
      "Environment/build configuration.",
      "Documentation and traceability."
    ]
  },
  "input_sha256": "sha256:3a0af0b1dfe371cb282db81ba92504628a9ab7bd1b03c2d26a227e4642aaa597",
  "contract_sha256": "sha256:f644255a8d1bf18a3e3865d17ca60ffbe6f0cd73dbdddf1ec8265e123e5bb9d9"
}
```

**On the 80% line-coverage floor in `obligations.scope_floor`.** The contract carries it from the
`mvp` scope. `team.md`'s affirmed posture sets it aside explicitly ("No numeric coverage floor … Line
coverage may be reported as a number; it is not a gate"), as the semantic-layer, harnesses and
refusal-evaluation plans also read it. Step 37 reports the figure without gating on it. "CI execution
before merge" has no target here, because the project has no CI (`team.md` § Deployment), so the
checks run locally.

## Story-to-step traceability

| Story or criterion | Steps |
|---|---|
| `US9.5` The reference implementation is frozen until pinned: `AC9.5.2` digest, `AC9.5.5` figures and never imported | 4, 5, 7 |
| `AC9.5.1` the pin precedes every modification, in history | 6, 8, 10, 11, 39 |
| `AC9.5.3` the load-bearing comment; `AC9.5.4` the freeze and its exemptions | 12–15 |
| `US3.1` Correct against a known truth: `AC3.1.1`–`AC3.1.4` | 17, 21, 22, 27 |
| `US9.1` The oracle cannot be the system under test | 17, 30 |
| `US3.2` The same answer every time: `AC3.2.1`–`AC3.2.4`, `AC3.2.6`, `AC3.2.7` | 19, 22 |
| `AC3.2.5` a live run's three governed answers | 32 |
| `AC3.3.1`–`AC3.3.5` the gate as a check | 23, 27 |
| `US1.1` Six definitions: `AC1.1.3` the band, `AC1.1.5` no model and no credential | 20, 27, 30 |
| `US3.4` Failing loudly: `AC3.4.1`, `AC3.4.4`, `AC3.4.5` (the report's side) | 18, 24, 25, 27 |
| `US3.6` An honest negative result: `AC3.6.1`–`AC3.6.6` | 26, 27 |
| `US9.2` Free-form queries structurally confined: `AC9.2.1`, `AC9.2.2` | 30 |
| `US9.3` Randomness owned and tests order-free: `AC9.3.2`–`AC9.3.4` | 29, 30, 31, 36 |
| `US9.4` Every gate has a negative control: `AC9.4.1`, `AC9.4.2` | 31, 37 |
| `FR8.1`–`FR8.8`, `FR12.1`–`FR12.4` | 4–39 |

## Sources

- `../infrastructure-design/cicd-pipeline.md`: `V1`–`V91`, `VL1`, groups A–Q, the two commits and the
  commit-1 stop point, the budget and the register's cost table. It is frozen. The count by group was
  re-derived from its tables: 9, 2, 8, 6, 3, 4, 7, 6, 2, 4, 6, 6, 7, 5, 7, 1, 8, which is 91, plus
  `VL1`.
- `../infrastructure-design/reviews/review-01.md`, carried into this plan:
  - **R-1 (Major):** `<record>/inception/domain-design/components.md` is cited below. `V20`, `V22` and
    `V26` depend on its component boundaries (step 30).
  - **R-2 (Minor):** the budget compares `T1 − T2` with 120 s (step 35).
- `<record>/inception/domain-design/components.md`: the 20-component catalogue.
  `SelfVerificationSuite` and `ReferenceDenialRateSpike` are this unit's. The boundaries of
  `UngovernedQueryHarness`, `DemonstrationRunner` (U9's `meaninggate/runner/`), `ModelClient`,
  `MetricQueryCompiler`, `MetricQueryExecutor` and `ClaimWarehouse` are the ones that `V20`, `V22`
  and `V26` assert.
- `../nfr-design/security-design.md` (`SD1`–`SD14`), `logical-components.md` (15 runtime modules, 9
  suite-side entries and 5 external sites, re-counted from its tables), `nfr-design-questions.md`
  (`Q1`, `Q2`), and `reviews/review-01.md`. That review's R-3 advisory on `SD5` is covered by `V28`: a
  single string `Constant` is fixed text, not a construction site.
- `../nfr-requirements/security-requirements.md` (61 sub-requirements, the Owed table, and
  `NFR13.6`'s literal check-61 node ID), `tech-stack-decisions.md` (`D1`–`D9`), and
  `nfr-requirements-questions.md` (`Q1`, `Q2`).
- `../functional-design/rules.md` (68 rules, counted by distinct ID), `functional-spec.md` (`W1`–`W6`,
  `S1`–`S3`), `entities.md`, and `functional-design-questions.md` (`Q1`–`Q8`).
- `<record>/inception/contract-design/contract-summary.md`: `C4` (amended to 14 fields, with the
  identity fields and the claim count actually generated), `C15` (four amendments), `C6` and `C14`.
- `<record>/inception/units-generation/unit-of-work-story-map.md`: U8's stories.
- `<record>/construction/refusal-evaluation/code-generation/code-generation-plan.md` and
  `unit-test-instructions.md`: the template.
- `aidlc/spaces/default/memory/team.md`: the custom Testing Posture, the freeze on
  `six-denial-rates.py` until it is pinned, trunk `main`, squash-merge, and Code Style.
  `project.md`: Forbidden, Mandated and Corrections.
- **Read from the workspace, read-only:**
  - `git branch --show-current` gives `main`. `git log --all` gives one commit, `ace5e59`.
    `git ls-files -s six-denial-rates.py` gives `38a09ac9…`, staged.
  - Untracked: `LICENSE`, `README.md`, `meaninggate/`, `pyproject.toml`, `requirements.txt`,
    `tests/`, and `aidlc/spaces/default/{codekb,intents,knowledge}/`. Tracked and modified:
    `.gitignore`, `.claude/hooks/aidlc-continue-workflow.ts`, and the two memory files.
  - `pyproject.toml` (the four exclusions), `.gitignore` (no cache entries), and `requirements.txt`
    (27 pins, no coverage tool).
  - `tests/test_packaging.py`; `tests/harnesses/test_determinism.py` (check 61 at line 394, and its
    child's `--deselect` of checks 61 and 62).
  - `meaninggate/synthetic_data/generator.py:179,189`, `manifest.py:190`, and
    `tests/synthetic_data/test_manifest.py:166`, the only `record_root_cause` call in `tests/`.
  - The module tree: 44 modules under `meaninggate/` today. There is no `tests/conftest.py` yet.

## Assumptions & Open Questions

- **Commit 1 is the human's.** Phase 2 does not begin until the orchestrator confirms it and step 11's
  three checks pass. A `SKIPPED` `V7` at step 11 stops the unit and goes back to the human.
- **The branch is already `main`**, so the rename `team.md` describes is not needed. Its "currently
  `master`" note is stale.
- **`.gitignore` is tracked and modified, not untracked** as `SD1` says. It is listed for commit 1
  either way.
- **Three cache directories are not ignored:** `.ruff_cache`, `.mypy_cache` and `.pytest_cache`. So
  every run in this plan is cache-free, `mypy` runs with `--cache-dir` outside the workspace (a flag
  the `cicd-pipeline.md` command omits), and the developer confirms that none of the three exists
  before each hard stop.
- **Two suite-side files are additions to `logical-components.md`'s inventory:**
  `tests/verification/_support.py`, for the planted records and stubs several modules share, and
  `tests/verification/test_node_ids.txt`, the committed list `V82` compares against, as U7 did.
- **`V46`, `V51` and `V83` live in `test_report.py`,** not in gate, shape and progress modules of
  their own. All three read `V67`'s module fixture, and the budget counts one build. So there is no
  separate progress module.
- **`V77`'s "every `subprocess` argument list has `-B`" is read as every Python-interpreter argument
  list.** Taken literally, it would flag `_git.py`'s one git call site, which `V9` governs.
- **`V82`'s exact node list and step 31's new controls interact.** If any of the eight untested
  exception classes is classified as a gate, its new control is a collected test under
  `tests/verification/` that is not one of `V1`–`V83`. The committed list then names it under its
  class, and `V82` compares against the whole list. There are zero to eight such controls, and the
  count is fixed at step 31.
- **`V36` sits in `test_correctness.py` but needs `verifier.py`,** so it is written at step 27.
- **U5's `-B` hygiene item stays owed to U5.** `cicd-pipeline.md` lists it under "What other units must
  change", but not in commit 2's contents. So every full run in this plan removes U5's known
  `__pycache__` residue by name.
- **The budget is an estimate from measured parts, about 85 s against 120 s.** It is confirmed or
  refuted only at step 35.
