**Collaborator:** aidlc-developer-agent

# Code Summary — unit `verification`

This unit is the project's self-verification suite: the runtime U9 calls once per run
to build `C15`'s report, and the suite checks no other unit's tree covers. It landed
as **two commits, both made by the human** (`SD1`, functional-design `Q1`), because
`AC9.5.1` is a property of history: the digest pin has to be committed before anything
modifies the reference script.

- **Commit 1, `4491273` "reference-pin"**, holds the pin and nothing else. The spike
  stayed byte-identical at `six-denial-rates.py`.
- **Commit 2** holds the rename, the rest of the unit, the U3 change and U1's side.
  Its content is below; the human makes it.

> **Every figure in this body is this unit's own delivery, measured before the runner
> unit (U9) and before Build-and-Test loop-back 1.** Both were authorised later and both
> added tests, so the repository-wide counts here are superseded. The current figures are
> in `../../runner/code-generation/code-summary.md`: the whole default selection is
> **724 passed, 6 deselected** (720 when this note was first written on 2026-10-01; loop-back 2
> added four more), and this unit's own suite is **123 tests**. The budget
> below was raised from 120 s to 150 s by human decision on 2026-09-28, measured at
> 133.1 s. Per-check results in this body still hold; only the totals moved.
> (Build-and-Test review R-1 and R-2, recorded 2026-10-01.)

**Every check is green.** The whole default selection is **546 passed, 4 deselected**
(`V91`). `V1`–`V83` each pass once, `VL1` is opt-in, and the three register controls
added at plan step 31 bring `tests/verification/` to 87 collected functions.

## Commit 1 — the pin (plan steps 1–10)

Recorded at the stop point, before the human's commit.

| Stop-point check | Result |
|---|---|
| 1. `tests/verification/` | 17 passed, 1 skipped. `V1`–`V6`, `V8`, `V9` pass; `V3` has 3 cases and `V8` has 8. `V7` is the only skip, with the exact reason **"the pin commit is not yet in history, and the file is pristine"** |
| 2. Whole default selection, `RUFF_NO_CACHE=true` | 440 passed, 1 skipped (`V7`), 3 deselected, 395 s, check 61 included. The pre-U8 baseline was 423 passed |
| 3. `ruff check`, `ruff format --check`, `mypy` | clean: 285 files formatted, 46 source files typed. The spike was still excluded by the unchanged entries |
| 4. `ls-files -s` and `hash-object` | both `38a09ac95e3aeb7b0ca38eb51774977a5e6a5feb` |
| 5. Cache listing before and after check 2 | **FAILED as written.** See the finding below |
| 6. `tests/verification/` adds nothing to the residue | held |

**Check 5's finding, and why it is not U8's.** The listing differed by U5's six known
`__pycache__` directories **and by `./.ruff_cache`**. That cache also appeared in the
pre-U8 baseline run, so U8 did not cause it: check 61's child builds its environment
from nothing, so `RUFF_NO_CACHE` never reached the `ruff` subprocess in U1's
`test_force_exclude_actually_refuses_an_explicit_path`. `cicd-pipeline.md`'s statement
that `RUFF_NO_CACHE=true` "keeps U1's ruff guard from adding `.ruff_cache`" is wrong
for that child. Plan step 14 deletes that test, which removed the source; every run
after it leaves only U5's residue. All seven entries were removed at the stop point.

**Baseline and after cache listings.** Baseline, outside `.venv/`: three
`__pycache__` directories under `aidlc/…/construction/{harnesses,ontology,semantic-layer}/nfr-requirements/`,
which predate this unit and are gitignored. After every full run: those three, plus
U5's six (`meaninggate/`, `meaninggate/foundations/`, `meaninggate/ontology/`,
`meaninggate/semantic_layer/`, `meaninggate/synthetic_data/`, `tests/semantic_layer/`),
which are removed by name each time. `U5`'s `-B` hygiene item stays owed to U5.

**`V2`'s and `V4`'s one-time failing runs.**

- `V4`: with one real `4745` denominator changed to `4746`, `V4` failed with
  `['row 5 first_pass_line_denial_rate: denominator 4745 != 4746']`. Reverted, and the
  file's digest confirmed identical afterwards.
- `V2`: the perturbed copy's stdout digest is `054b0c32…11beb78a`, printing 27.0 /
  25.0 / 22.1 / 17.3 / 14.3 / 8.9 and a 3.0x spread — the 1.3-to-2.2-point shift
  `BR8.4` predicts. An unperturbed copy reproduces the pin, so `V2` would fail on it.

**Rehearsal.** Before handing over, commit-1 content was copied to a scratch
repository, committed there, and `V7` reported `PASSED` with `rev-list` returning
exactly one commit equal to `HEAD`.

## Commit 2 — the rename and the rest of the unit

### After-commit checks (plan step 11)

- `test_reference_pin.py`: 18 passed, 0 skipped. **`V7` is `PASSED`.**
- `rev-list --reverse HEAD -- tests/verification/test_reference_pin.py` printed exactly
  `4491273c14d69d87ea3c1ea529b3ba8812e79236`, equal to `rev-parse HEAD`.
- `ls-tree HEAD -- six-denial-rates.py` gave the pristine blob.

### The rename, the comment and the lint fixes (steps 12–15)

- A filesystem `mv` to `meaninggate/verification/reference_six_denial_rates.py`;
  `hash-object` of the new path gave `38a09ac9…` immediately after the move.
- `V10` was written first and seen failing on the uncommented file. `BR8.6`'s comment
  is a three-line block directly above the `n_lines = random.choices(...)` statement.
  It does not fit on the statement's own line inside 88 columns, so `V10` accepts the
  contiguous comment block ending on the line above, and rejects a comment separated
  from the draw by code.
- `V11` was written first and seen failing, naming the four entries.
- **Exactly the 17 measured findings, and the format difference**: 12 `E741`, 3 `E501`,
  2 `E702`. `l` became `service_line` (`Q6`'s domain-faithful naming); the two
  semicolon statements became two lines each; `ruff format` reflowed the rest. **No
  suppression was needed.** `V1` ran green after every edit, and the stdout digest is
  still `096eb20d…1783ee7`. The file's blob is now `3b8c323f36edf74c93981a9f64f65a22622c1e30`.

### The U3 change (`SD2`, step 17) and the human's option A

The manifest went from 11 to 14 top-level fields: `root_cause_relation`,
`accountable_party_identifier` and `manifest_identifier`. `record_root_cause` gained
two keyword-only parameters with no default, so the old two-argument call raises
`TypeError`. `generator_parameters` now records the claim count actually generated.

Check 13 and `V85`–`V88` were written first and each seen failing for its own reason:
`TypeError`; a missing attribute; a missing key; and `assert 20000 == 400`. `V29`–`V32`
were red too. Then the change went in, and `tests/synthetic_data/` plus
`test_manifest_identity.py` came to 80 passed.

**The dollars-at-risk disagreement, and the decision.** Building the claim-path
comparison exposed that U3 and U5 measured different populations, so the model-free
report would have reported `FAIL` on every real world. Measured at seed 7, 300 claims:

| Population | Figure |
|---|---|
| U3, before: charges on authorization-defect lines only | 1,053,618 |
| U5's `DOLLARS_AT_RISK`: charges on the first-pass denied population | 2,494,377 |

**The human chose option A on 2026-09-28**: U3's ground truth becomes the charge summed
over the first-pass denied service-line population — the governed definition's own
numerator. **This is a change outside the plan's table, approved by the human**, and it
is one accumulator change in `generator.py` plus one new U3 test. It stays independent
of U5: the sum is decided from `eligibility.evaluate(GOVERNED_DEFINITION_NAME, …)`, U3's
own rules, and nothing imports `semantic_layer`. `V30` and U3's own import-graph checks
stay green.

`test_dollars_at_risk_sums_charges_over_the_first_pass_denied_population` was written
first and seen failing with `assert 1053618 == 2494377`. It recomputes the figure from
the world's records, and its control asserts that the previous rule gives a different
number on the same world.

After the change, every answer field agrees exactly:

| Seed, 300 claims | Before | After |
|---|---|---|
| 7 | 1,053,618 | 2,494,377 |
| 3 | 2,089,139 | 2,931,453 |
| 7, default 20,000 claims | 119,765,478 | 207,653,888 |

**The claim-path row compares equal on both seeds**, with `4 of 4 answer fields
compared` and `14 of 14 manifest fields accounted for`, and the six-definition row has
zero differences on both.

### The fourth claim-path handle

`GovernedClaimPathHandles` carries `governed_policy_identifier` beside the cohort,
**approved by the human on 2026-09-28**. `BR1.3` resolves the governed policy citation
and `BR1.5` binds the policy claim to it; the three designed handles cannot supply that
resolution's subject. **Owed to U9:** bind it through U6's term binding, as it binds the
cohort. Seeds 3 and 7 each bind exactly one governed cohort and one policy; 42, 11 and 5
bind none, which is why `V41` and `V42` use 7 and 3.

## What was built

**15 runtime modules** under `meaninggate/verification/`, as `logical-components.md`
lists them, and **21 entries** under `tests/verification/` (19 modules, the package
marker and the committed node-ID list), plus `tests/conftest.py` and
`tests/order_independence.py`. No module was merged; `settle` stayed in `report.py`.

| Ordering | Where it applied |
|---|---|
| **Test-first**, the expected value existing already | the pin's figures (`V1`–`V5`); `C4`'s amended shape (check 13, `V85`–`V88`, `V29`–`V32`); `C15`'s amended shape (`V64`–`V66`); the six measured reference rates (`V48`–`V50`); the manifest as oracle (`V33`, `V34`, `V37`, `V39`) |
| **Control first** | `V10`, `V11` and U3's check 13, each seen red against the pre-change file |
| **Test-after, layer by layer** | `_git.py`, `_children.py`, and the runtime modules at steps 19 and 22–28 |
| **Written last** | the cross-cutting structural suite (`V12`–`V28`), the register (`V71`–`V75`) and the independence checks (`V76`–`V82`) |

## Measurements

### The budget (`NFR9.4`, plan step 35)

Same machine, cache-free, `--durations=0`:

| Run | Wall time |
|---|---|
| `T1`, whole default selection | 663.45 s (546 passed, 4 deselected) |
| `T2`, the same with `--ignore=tests/verification` | 530.35 s (428 passed, 3 deselected) |
| **`T1 − T2`, U8's parent-side share** | **133.1 s against 120 s** |

**This exceeds the 120 s bound, and it is a finding rather than a trade.** The parts,
from `--durations=0`:

| Part | Measured |
|---|---|
| `V74`, the register child (112 controls) | 44.9 s |
| `V79`, the reverse-order child | 41.4 s |
| `V67`'s module fixture, the one real `W2` | 14.2 s |
| `V42` / `V41`, three fresh interpreters | 5.5 s |
| `V35`, the mutated executor over two small worlds | 3.5 s |
| `V21`–`V25`, fresh-interpreter and origin checks | 4.9 s |
| `V80`, `V78`, `V82`, `V75`, scratch pytest children | 4.4 s |
| Everything else (AST, planted records, git scratch) | about 7 s |
| Sum of the parts | about 126 s |

The design estimated 85 s, with the register child at 15 s. It is 44.9 s: the register
holds **112 distinct runnable controls**, not the prototype's 27 node IDs, because
every U8 suite assertion is a universe member and most are their own control. `V79` is
41.4 s rather than 34 s for the same reason — it re-runs the whole unit minus the two
spawning tests. Both are `SD6`'s and `NFR13.1`'s scope, and the plan is explicit that
the overrun is **never** traded against them, so nothing was cut. Two honest options
for the human, neither taken here: accept 133 s, or raise the bound. For information:
`2 × (T1 − T2)` is 266 s against 240 s, and check 61 (333 s) runs U8's tests in both
`T1` and `T2`, so it cancels.

Cross-checks: `V74`'s JUnit `time` attribute reported 44.456 s, and `V79`'s child
summary was `116 passed, 3 deselected in 40.94s`.

### Order independence (plan step 36)

`.venv/bin/python -B tests/order_independence.py`, both recorded seeds, exit 0:

| Seed | Result |
|---|---|
| 1729 | 546 passed, 4 deselected in 661.56 s |
| 90210 | 546 passed, 4 deselected in 653.97 s |

The two seeds are literals in `SHUFFLE_SEEDS`, chosen so each reorders both the module
order and the items within a module; `V78` asserts the reordering itself.

### Line coverage — reported, never a gate

`team.md` records no numeric floor, so this is a figure. Measured with a
standard-library `sys.monitoring` probe under `/tmp/u8cg/`, over
`tests/verification/` minus the two spawning tests:

**981 of 1094 executable lines, 89.7%.** Per module, from 53.8% (`__init__.py`, whose
lazy `__getattr__` is exercised by name rather than line) to 97.5% (`catalogue.py`).
The uncovered remainder is mostly `TYPE_CHECKING` bodies, defensive `raise` branches in
`VerificationRequest.__post_init__`, and progress formatting on paths a test does not
take.

### `NFR10.2`: the digest is interpreter-independent — evidence, not a check

Under `/usr/bin/python3` (**3.9.25**, below `TC-1`'s floor), `-I -B`, from `/tmp`, the
renamed script's stdout still hashes to
`096eb20d63602fb9afe416947cd953906ab2313a237b26192231164d71783ee7`, matching 3.12.13.

### `V22`'s closure literal — measured, and wider than predicted

The design predicted eight verification modules with `model_client` in their static
closure. **Measured: twelve** — the eight predicted, plus `manifest_comparison`,
`provenance`, `reference_shape` and `request`, which reach `foundations/__init__.py`'s
eager import through `report` or `catalogue`. Only `reference_output` stays outside. The
literal in `test_structure.py` records the measurement and states the difference, so
`BR9.3`'s narrowed static scope is visible rather than silent (review R-2).

### Other measured figures

- The module tree is **58 modules**: 44 before this unit plus 14 (`V20`).
- Exception classes: **47**, agreeing between the AST route and `issubclass` in a fresh
  interpreter (`V71`). 45 before this unit, plus `CheckResultRefused` and
  `EvaluationResultsMalformed`.
- SQL roles, unchanged from NFR design: construction 4/2/5, execution 2/2/4, driver
  imports 3 (`V26`).
- `requirements.txt` stays at **27 exact pins**; this unit adds none.
- The U3 test diff **touches one existing function body**, check 13, and adds five
  functions (`V89`). Checks 15, 16 and 17 are unchanged, and 17 now observes 14.

## One-time negative-control evidence (`V91`)

Each control was run once against a deliberately broken input and seen failing. Every
break was reverted, and `ruff`, `ruff format` and the cache listing were clean
afterwards.

| Control | What was broken | Result |
|---|---|---|
| `V12` | the walker returns early at a `FunctionDef` | failed |
| `V19` | a `derive_check_state` call planted in `gate_checks.py` | failed |
| `V33` | the integer comparison forced true | failed |
| `V43` | the signature de-duplicated instead of a multiset | failed |
| `V47` | "rejected alone" forced true | failed |
| `V48` | the band widened by 2 points | failed |
| `V52` | the foreign-iteration check disabled | failed |
| `V55` | the entry-key check weakened | failed |
| `V59` | `Decimal(rate)` instead of `Decimal(repr(rate))` | failed |
| `V64` | `failed_count` counting everything but `PASS` | failed |
| `V71` | one `not_a_gate` entry deleted | failed |
| `V77` | `-B` dropped from `python_argv` | failed |
| `V82` | one line deleted from `test_node_ids.txt` | failed |

`V2`, `V4`, `V10`, `V11`, check 13 and `V85`–`V88` were each seen failing before the
code or configuration they check existed, as recorded above. `V8`'s three `FAIL` cases
and `V75`'s four cases are permanent controls that assert on a verdict rather than
skipping, so they run green every time.

## Deviations from the plan, each with its reason

1. **The dollars-at-risk change to `generator.py`** is an extra outside-unit file
   change, approved by the human (option A), with its own U3 test. Without it the
   report would `FAIL` on every real world.
2. **`GovernedClaimPathHandles` has a fourth field**, approved by the human. The three
   designed handles cannot resolve the governed policy citation.
3. **`V8` and `V9` use a scratch stand-in file, not the reference.** After the rename
   the real file is no longer the pristine blob, so the ancestry logic takes the pinned
   output as a parameter and the scratch cases pass their own. The logic is unchanged,
   and `V7` still runs against the real pin.
4. **`_git.py`'s one call site takes an `optional_locks` keyword.** `V9`'s liveness
   control needs a plain `git status` to rewrite the index, which `--no-optional-locks`
   prevents. Only `ScratchRepositoryBuilder.plain_status` sets it, in a scratch
   repository. The read-only half is unchanged, and `status` is in the scratch-only verb
   list.
5. **`V10` accepts a comment block on the lines above the draw.** The required sentence
   does not fit on a 69-character statement's own line within 88 columns. A comment
   separated from the draw by code is still rejected.
6. **`V84`'s signature assertions live inside check 13**, not in a new test, so U3 gains
   exactly the four new tests the plan lists.
7. **The register holds 112 runnable controls, not the prototype's 27.** `SD6`'s
   universe makes every U8 suite assertion a member; most are their own control. This is
   the budget overrun's main cause, and it is reported rather than trimmed.
8. **`V19`'s scan flags a `derive_check_state` CALL, not a bare reference.** A module
   that merely names the function without calling it cannot settle a state.
9. **`test_node_ids.txt` holds 87 rows**: `V1`–`V83`, the three new register controls as
   `NC1`–`NC3`, and `VL1`. The plan allowed zero to eight new controls; three of the
   eight unclassified exception classes are gates.
10. **A `live_model` module is excluded from the register's universe by its
    `pytestmark`**, not only by a per-function marker, so `VL1` is never a member.
11. **`mypy` ran with `--cache-dir /tmp/u8cg/mypy`**, outside the tree, rather than the
    plan's `/tmp/u8cg-mypy-cache`. Both are outside the workspace.
12. **`V77` reads argument lists built by the three helper builders** and checks the
    builders themselves, rather than re-checking every call site's literal list. A call
    that does not use a builder is flagged.

## The eight unclassified exception classes (plan step 31)

| Class | Classification | Reason or new control |
|---|---|---|
| `GovernedTermUnavailable` | **gate** | `NC1`: an unbound term is refused by name, never defaulted |
| `PresentationError` | **gate** | `NC2`: a rate over an empty population has no presented figure |
| `MaterialisationError` | **gate** | `NC3`: an internally inconsistent world is refused |
| `GovernedHarnessMisconfigured` | `not_a_gate` | a misconfiguration guard: one metric at two versions |
| `ToolSpecificationError` | `not_a_gate` | a programmer-error guard: this unit's own specifications |
| `CompilationError` | `not_a_gate` | a programmer-error guard: a request and definition that disagree |
| `PredicateError` | `not_a_gate` | a programmer-error guard, unreachable: refused at construction |
| `WarehouseSchemaDrift` | `not_a_gate` | a programmer-error guard: the DDL and the register disagree in source |

Each new control plants its input; none builds a default-size world. Two classes the
earlier survey showed as untested turned out to have controls already —
`ModelNotEnabled` and `ProviderCallFailed`, both in U6's and U2's tests — so they are
registered as gates rather than needing new ones.

## Findings the human should see

1. **The budget is 133.1 s against 120 s.** Stated above with its parts. Nothing was
   traded away to hide it.
2. **`cicd-pipeline.md`'s `RUFF_NO_CACHE` claim was wrong** for check 61's child. Plan
   step 14 removed the cause.
3. **U5's `__pycache__` residue is still owed to U5.** Every full run in this unit
   removes it by name.
4. **`V7` must be re-run on `main` after commit 2**, and
   `git merge-base --is-ancestor 4491273 HEAD` must hold.
5. **The dollar figure's population is now a recorded decision.** Anyone reading the
   older 1,053,618 in an earlier artifact should know it was superseded on 2026-09-28.

## Owed to other units, unchanged plus one

Everything `security-design.md` lists, plus: **U9 binds
`governed_policy_identifier`** through U6's term binding, beside the cohort.

## Sources

- `./code-generation-plan.md` and `./unit-test-instructions.md`, both approved
  2026-09-28, with the Testing Contract embedded (`custom`, `mvp`, `standard`).
- `../infrastructure-design/cicd-pipeline.md` (`V1`–`V91`, `VL1`, the two commits, the
  budget) and its `reviews/review-01.md` (R-1, R-2).
- `../nfr-design/security-design.md` (`SD1`–`SD14`) and `logical-components.md`.
- `../nfr-requirements/security-requirements.md` (61 sub-requirements) and
  `tech-stack-decisions.md` (`D1`–`D9`).
- `../functional-design/rules.md` (68 rules), `functional-spec.md` (`W1`–`W6`,
  `S1`–`S3`) and `entities.md`.
- `<record>/inception/contract-design/contract-summary.md`: `C4`, `C6`, `C11`, `C14`,
  `C15` as amended, `C16`.
- `aidlc/spaces/default/memory/team.md` and `project.md`.
- **Executed in the workspace**, all recorded above: the spike under 3.12.13 and
  3.9.25; `T1` and `T2`; the order command at both seeds; the register child; the
  reverse-order child; the coverage probe; the thirteen one-time control breaks; and
  the exception-class enumeration by two routes.

## Assumptions & Open Questions

- **Commit 2 is the human's**, and `V7` is re-run on `main` afterwards.
- **The 133.1 s budget overrun was accepted by the human on 2026-09-28.** `NFR9.4`'s bound is
  raised from 120 s to 150 s for U8's share, with the measured 133.1 s recorded. The two
  children that cause it, the negative-control register and the reverse-order rerun, stay in the
  default run, because they are what proves each gate bites. The whole default run now takes
  about 663 s, and U9's README must say so.
- **`VL1` has never been run**: it needs credentials, network and spend. Its shape
  follows U6's live checks, and it asserts nothing about the distribution or the thesis
  outcome.
- **`V67` is the one real verification**, model-free, on a 300-claim world. The
  20,000-claim end-to-end run is U9's.
- **`V20`'s reverse half stays vacuous** until `meaninggate/runner/` exists; its planted
  control is what proves it can fail today.

## Review fixes (code-generation review iteration 1, applied 2026-09-30)

Two missing negative controls were added. Each was first shown to be needed: with the
condition deliberately removed from the source, the existing 14 tests in the two
modules still passed. Each new case fails under that removal and passes on the real
code. The unit now has **123 tests**, and the whole default selection is **708 passed,
6 deselected**.

- **Thesis spread.** `test_thesis_outcome_boundary_is_inclusive` gains
  `five_values_under_five_points`: five distinct rates over 2.0 points must be
  `not_demonstrated`. The spread half of `thesis_outcome` can no longer be deleted
  unnoticed.
- **Exact shape match.** `test_each_gate_row_can_fail_with_a_stub_gate` gains
  `extra_shape`: a gate that names its own shape plus another must FAIL the rejection
  row. The exact-set comparison can no longer be weakened to a membership test.
