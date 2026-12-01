**Collaborator:** aidlc-developer-agent

# Code Summary — unit `runner`

This unit is the demonstration's command-line runner: the four invocations `C1` names,
the seven output sections, the exit register, and the README. It is the last unit in
the confirmed build order, so it is also where every earlier unit's output is first
composed for a reader.

It landed as **one commit made by the human**, `62092ce` "runner", on `main`, with
parent `1b68411`. There was no Bolt branch, so there is no squash-merge: the commit is
`main`'s head, and **`A`'s tree is `main`'s tree** (plan step 46's equality holds
trivially).

**Every check is green.** The whole default selection is **698 passed, 6 deselected**,
on both interpreters from a clean clone. The six deselected are the four pre-existing
ones plus this unit's two opt-in `live_model` checks, `RL1` and `RL2`, which were never
run: no live model call was made at any point in this unit's code generation.

## What was built

| Part | Count | Where |
|---|---|---|
| Runner modules | 19 | `meaninggate/runner/` |
| Composer modules | 12 | `meaninggate/runner/composer/` |
| Entry modules | 2 | `meaninggate/__main__.py`, `meaninggate/six_definitions.py` |
| Suite files | 20 | `tests/runner/` |
| New files in all | 54 | `git diff --name-status 1b68411 62092ce`, added, excluding the record tree |
| Modified files | 32 | the same diff, modified, excluding the record tree |

The 33 paths this unit writes outside `meaninggate/runner/` and `tests/runner/` are
listed in `source-manifest.json`. The plan predicted 29 changed files; the difference is
`README.md`, `requirements.txt`, and the two files changed by the step-31 investigation
(`meaninggate/synthetic_data/warehouse.py` and `tests/synthetic_data/test_warehouse.py`),
each recorded below.

Module counts were measured from disk, not typed: 33 runtime modules (2 + 19 + 12),
exactly as `logical-components.md` planned.

## `CG1` — the twelve cross-unit `SD1` steps

Interpreter: the workspace venv, CPython 3.12.13. Every run used
`PYTHONDONTWRITEBYTECODE=1`, `python -B` and `pytest -p no:cacheprovider`. Each step's
test was run alone and seen failing for its stated reason before the change.

| Step | Check | Failing-first reason | Green after |
|---|---|---|---|
| 3 | `R82` | `ImportError`: `SpreadReading`/`FIXTURE_IDENTIFIER_PREFIX` not exported | `tests/verification/` 119 passed, 127.46 s |
| 4 | `R83` | the two per-expectation count lines absent | 120 passed, 126.88 s |
| 5 | `R84` | `TypeError`: unexpected kwarg `dollar_figure_stated_count` | 121 passed, 127.53 s |
| 6 | `R85` | `ImportError`: `CredentialSource` | harnesses + refusal-evaluation + verification 240 passed, 491.80 s |
| 7 | `R86` | `TypeError`: unexpected kwarg `progress_callback`, on each harness | 3 failed first (see deviations), then 242 passed, 491.69 s |
| 8 | `R87` | `NameError`: `CHECK_61_DESELECTED` | `tests/harnesses/` 71 passed, 357.86 s |
| 9 | `R88` | `TypeError`: `score_evaluation_set()` had no `progress_callback` | 173 passed, 134.76 s |
| 10 | `R89` | `ValueError`: non-ASCII em dash in output | whole selection 555 passed, 661.13 s |
| 11 | `R90` | `TypeError`: unexpected kwarg `progress_mode` | whole selection 560 passed, 660.71 s |
| 12a | `R91` table | the header line was not the ruled grid | `tests/foundations/` 75 passed |
| 12b | `R91` histogram | `TypeError`: unexpected kwarg `error_count` | 76 passed |
| 12c | `R91` summary | `TypeError`: unexpected kwarg `iteration_count` | 77 passed |
| 13 | `R92` | `AttributeError`: no `_INSERT_STATEMENTS` | selection without foundations 487 passed, 672.04 s |
| 14 | `R93` | 3.11: `['unpinned importlib-metadata==9.0.1', 'unpinned zipp==4.1.0']`; 3.12 after the pins: both "not installed" | `test_packaging.py` 8/8 on 3.12.13 and 3.11.15; whole selection 565 passed, 672.28 s |

`V12` and `V20` were seen failing at 58 before being moved to 59 (step 7), which is the
literal-first discipline `NFR13.4` asks for. Check 32 was seen failing with
"line 280: SQL built by Name" before its helpers were amended (step 13).

The step-2 baseline, before any change, was **546 passed, 4 deselected, 664.96 s**.

## The runner, layer by layer (plan steps 17–30)

| Step | What | Result |
|---|---|---|
| 17 | the three directories and `tests/runner/__init__.py` | collected 0, exit 5, as required |
| 18 | `_guard.py`, `_scan.py`, `_support.py` | `R73`, `R10`, `R11` green |
| 19 | the composer, 12 modules | `R50` green |
| 20 | the primitives, 10 modules; `R25` written first | `R25` failed with `ModuleNotFoundError: meaninggate.runner.exit_decision`; `R4`, `R7`, `R19`, `R20` green |
| 21 | the stages and display values | `R32` green |
| 22 | the commands; `R70`–`R72` written first | failed with "No module named meaninggate.__main__" |
| 23 | the stubbed-run modules | command_line 11, preflight 21, output_files 9, sequencing 6, scoring 1, failure_paths 17, progress 4, composition 16, exit_register 11, persisted_files 3, terminal_path 5 |
| 24 | the default world | 5 passed, 285.29 s; fixture 217.65 s model-free and 65.62 s six-rate |
| 25 | the structural suite, written last | 17 passed; `R14` re-run green |
| 26 | `test_live.py` | 2 collected under `-m live_model`, absent by default, never run |
| 27 | `release_measurements.py` | uncollected; `R62`'s suite floor of 19 met |
| 28 | `R94`, `R95` | below |
| 29 | the whole repository | below |
| 30 | `CG4` | below |

### `R94` and `R95`, measured from disk before any literal was edited

| Literal | Was | Measured | Note |
|---|---|---|---|
| `V12`, `V20` module count | 59 | **92** | 59 after `SD1` step 5 + 33 runner modules (2 entry, 19 runner, 12 composer) |
| `V21` package roots | 8 | **10** | plus `meaninggate.runner` and `meaninggate.runner.composer` |
| `V71` exception classes | 47 | **51** | plus `ArgumentsRefused`, `StartRefused`, `GateStopped`, `VerificationReportRefused` |
| `V22` closure literal | — | unchanged | re-measured, it did not move |

**`V20`'s forward half flagged neither entry module**, so the plan's stop condition at
step 28 did not fire and the `meaninggate.runner` exemption was not widened. Its reverse
half now bites, and the measured direct importers of the ungoverned harness are
`meaninggate.runner.harness_stages` **and `meaninggate.runner.stops`**. The design
predicted `harness_stages` alone; `stops` reaches it through the lazy
`typed_stage_errors()`. Both lie inside `meaninggate/runner/`, so the check passes. A
non-vacuity assertion was added, because that list being empty would have passed too.

## Measurements

All figures are from a 16-vCPU AMD EPYC 9R14 Linux host. Clean-clone figures are the
binding ones (`cicd-pipeline.md`); the workspace figures are recorded beside them.

### `CG6` — the clean clone, both interpreters (`D9`, plan steps 38 and 42)

| Step | 3.12.13 (`/tmp/u9cg/c312`) | 3.11.15 (`/tmp/u9cg/c311`) |
|---|---|---|
| 1. `git ls-files` equals `ls-tree -r <A>` | equal, 846 files | equal, 846 files |
| 2. pip cache new and empty | `/tmp/u9cg/pip-312`, 0 entries before | `/tmp/u9cg/pip-311`, 0 entries before |
| 3. guarded `--model-free` | exit 0, 163.48 s, seven headings, empty guard report | exit 0, 171.96 s, seven headings, empty guard report |
| 3. guarded six-rate | exit 0, 10.19 s, one heading, empty guard report | exit 0, 10.78 s, one heading, empty guard report |
| 4. `test_installed_distributions_equal_the_pins` | 1 passed | 1 passed — `R93`'s 3.11 half, green on a clean clone |
| 5. whole default selection | **698 passed, 6 deselected, 933.90 s** | **698 passed, 6 deselected, 945.86 s** (`NFR10.2`) |

The 3.11.15 interpreter is the one fetched at plan step 14 with
`uv python install --no-bin` under `/tmp/u9cg/uv-python`. Nothing was installed outside
`/tmp`.

### `CG3` — the budget (plan step 39)

| Figure | Measured | Predicted |
|---|---|---|
| `T1`, the whole selection with the runner | 933.90 s | — |
| `T0`, the same command on a clean clone of `1b68411` | 653.30 s (546 passed, 4 deselected) | — |
| **U9's whole share, `T1 − T0`** | **280.60 s** | about 1,053 s |
| of which check 61's child | 51.38 s (383.02 s against 331.64 s) | about 59 s |
| of which the parent | 229.22 s | about 331 s |

The share came in **about 773 s under the estimate**. The estimate was made before the
step-31 warehouse-load fix, which removed about 48 s from every default-world load; this
unit's suite loads that world in several places. `tests/runner/`'s own phases sum to
219.02 s of the parent. There is no bound on this figure, and nothing was traded against
`R51`'s world size or `R70`'s scope.

### `CG7` — `AC1.2.4`, three consecutive runs, external clock (plan step 40)

| Interpreter | Run 1 | Run 2 | Run 3 | Maximum | Within 60.0 s |
|---|---|---|---|---|---|
| 3.12.13, clean clone | 10.08 s | 10.12 s | 10.07 s | **10.12 s** | yes |
| 3.11.15, clean clone (step 6, non-binding) | 10.72 s | 10.65 s | 10.55 s | 10.72 s | yes |

Each figure is `time.monotonic()` read immediately before `subprocess.run` and
immediately after it returned. Every run exited 0 with an empty stderr and an empty
guard report.

**This bound was over budget until the warehouse-load fix.** The first workspace
preview measured 65.75, 66.27 and 66.46 s, which stopped the plan at step 31 as it
requires. The investigation and its outcome are recorded under Deviations below. The
world was not shrunk (`AC1.2.3`) and `AC1.2.4` was not amended.

### `CG8` — the README's figures against the clean clone (plan steps 41 and 43)

Clean-clone 3.12.13 measurements, rounded by `CG8`'s rule (nearest 5 s under two
minutes, whole minutes above):

| Figure | Raw seconds | Rounded | README | Match |
|---|---|---|---|---|
| model-free run, end to end | 162.62 | 3 minutes | about 3 minutes | yes |
| warehouse load | 5.58 | 5 s | about 5 s | yes |
| ontology gate | 142.88 | 2 minutes | about 2 minutes | yes |
| six-rate command | 10.12 | 10 s | about 10 s | yes |
| default test command | 933.90 | 16 minutes | about 16 minutes | yes |
| order-independence command, both passes | 1,874.89 | 31 minutes | about 31 minutes | yes |

The model-free run's other parts: generation 0.95 s, governed path 0.62 s, verification
12.51 s, ungoverned 0.00 s (not run).

Order independence on the clean clone passed under both recorded seeds: 1729 gave 698
passed in 937.36 s, and 90210 gave 698 passed in 936.23 s.

**Every rounded README figure equals the clean clone's, so `A` is the head and no
commit `B` is needed.** The duration range did not change either, so `A` is not
superseded by a new candidate:

| Literal | Committed | From the clean clone's 162.62 s |
|---|---|---|
| `MODEL_FREE_DURATION_MINUTES` | `(2, 3)` | `(2, 3)` |
| `EXPECTED_DURATION_MINUTES` | `(6, 19)` | `(6, 19)` — 162.62 s plus 10 to 40 s for each of 23 calls |

The per-call allowance is **unmeasured**, because no live run has ever been timed. The
README says so, and `R79` asserts that it does.

### `CG4` — order independence and reverse order (plan step 30)

| Run | Result |
|---|---|
| `tests/runner/test_*.py` in reverse order, fresh `-B` interpreter | 126 passed, 2 deselected, 344.09 s |
| `tests/order_independence.py`, workspace, seed 1729 | 693 passed, 937.41 s |
| the same, seed 90210 | 693 passed, 939.66 s |
| total | 1,878.37 s |

### `CG5` — the root listing (plan step 29)

The repository root's listing was identical before and after a full default pass.
`meaninggate-output/` and `meaninggate-warehouse/` never appeared. U5's six known
`__pycache__` directories matched U8's recorded list and were removed by name; the cache
listing then equalled the step-1 baseline. No `.ruff_cache/`, `.mypy_cache/` or
`.pytest_cache/` was ever created in the workspace.

### `CG2` — lint, format and types (plan steps 29 and 35)

| Command | Result |
|---|---|
| `ruff check --no-cache .` | clean |
| `ruff format --no-cache --check .` | 370 files already formatted |
| `mypy --cache-dir /tmp/u9cg/mypy-cache` | clean, 93 source files |
| `mypy --python-version 3.11 ... meaninggate/` | clean, 93 source files |
| the `CG2` control: a scratch file calling `itertools.batched` under the same flag | fails with `Module has no attribute "batched"`, as it must |

### Line coverage — reported, never a gate

`meaninggate/runner/` is at **94.0%** line coverage: 1,717 of 1,827 executable lines,
measured in the 3.12.13 clean clone by a standard-library `sys.monitoring` script under
`/tmp/u9cg/`, outside the workspace. `team.md` records that line coverage is a number
here and not a gate, and the confirmed verification criteria are the bar instead.

The figure is a **floor**, not a measurement of the suite: this suite does most of its
work in child processes, and a child's lines are invisible to an in-process monitor. The
four modules below 80% are the two lazy `__init__.py` surfaces (whose `__getattr__`
branches resolve in children), `dependencies.py` (its real factories are stubbed in
process and exercised in children), and `output_stream.py` (whose `os.devnull` switch
fires only in the closed-pipe children).

## One-time negative-control evidence (plan step 44)

Each new control was run against its deliberately broken input and seen to fail:

| Control | Fails on |
|---|---|
| `R50`'s portability predicate | a planted 81-column line, a planted `é`, and a stderr byte |
| `R49`'s colour scan | a planted coloured detail line, named back |
| `R47`'s escape scan | a planted `\x1b[2J` that bypassed `render_untrusted` |
| `R53`–`R64`, `R66`'s scans | each violation planted three ways: at module level, in a function body, and in an `if TYPE_CHECKING: ... else:` branch |
| `R74` | the same collection without the deselect arguments lists the default-world module |
| `R14` | a planted tenth `RefusalKind` with no raising test, reported by name |
| `R72` | a planted `run-20260928T000000Z-s7` line, and a planted row whose rate touches its identifier |
| `R77` | the pre-U9 README's `python3.12 -m venv .venv` |
| `R78` | a planted copy holding "about 11 minutes" |
| `R79` | a planted copy stating a different range |
| `R80` | a planted copy with "at most 4 attempts" |
| `R81` | a planted copy with the run order swapped, one variable dropped, and "Bolt 1 of 10" restored |
| `R92`'s content check | the independent one-row route, loaded with DuckDB's import behaviour untouched |
| `R93` | a planted extra distribution, and a dropped `pytest` pin |
| the fail-fast scope's control | an importable module is never blocked; an absent one is removed on exit even when the body raises |

### The step-33 failing runs, recorded rather than hidden

`R77`–`R81` were written before the README and run against the old one. `R77`, `R79`,
`R80` and `R81` failed; `R81` named 15 clauses, including `BR14.2` run order, the three
`BR14.3` variables, `BR14.4` provisional, `BR14.5`'s live and order commands,
`BR14.6`'s exit status 1, the 80-column assumption and the output root, all four
`BR14.7` limits, and `BR14.1`'s stale Bolt statements. The full list is in the plan's
step-33 log.

**`R78` passed against the old README**, which held none of the stale figures. Its
planted copy is therefore its only failing evidence. The plan predicted this and asked
that it be stated rather than hidden.

## Deviations from the plan, each with its reason

### Human-approved

1. **The scoped fail-fast workaround for DuckDB's per-value `import pandas`**
   (`meaninggate/synthetic_data/warehouse.py`, `_absent_modules_fail_fast`), **approved
   by the human on 2026-09-29.** DuckDB 1.5.5 attempts `import pandas` twice for every
   bound value; pandas is not a dependency and a failed import is not cached, so each
   attempt stats every `sys.path` entry. Measured: about 48 s of a 53.6 s default-world
   load, 1.14 million import attempts, 5.84 million `posix.stat` calls. The load now
   makes that absent module fail fast for its own duration and restores `sys.modules`
   exactly as it found it; the load fell to 5.65 s with an identical `ORDER BY ALL`
   digest. It changes process-wide state, which `team.md` forbids only at import time,
   and the human weighed that explicitly. Two tests were added: a fresh-interpreter
   check that one load looks the module up at most once (it failed first with "46244
   lookups of pandas during one load"), and an in-process control for the scope's two
   edges. This is what brought `AC1.2.4` inside its bound.
2. **The step-31 stop itself.** The plan's own hard stop fired on the first six-rate
   preview (65.75, 66.27, 66.46 s) and the human directed the investigation rather than
   an amendment. Three quarters of that gap was the measurement harness's recording
   `sitecustomize`, not the runner; the rest was the load above.

### Checks amended, each with its controls kept

3. **`V17`'s allowed extractor set** became U2's two extractors, as `C15` amendment 5
   requires. A planted `extract_money(...)` is still flagged.
4. **`test_ungoverned_surface`'s shared-module check** now expects `{question,
   progress}` and asserts that `progress`'s closure is a leaf. The new shared module is
   `SD1` step 5's own design; the check was written before it existed.
5. **`E31`'s expected label set** gained `R88`, the same kind of pinned literal as
   `V21`.
6. **Row 4 of `test_terminal_capability_resolves_four_contexts`** (a terminal with
   `TERM=dumb`) now expects in-place off, per `C1` amendment 3. The old row contradicted
   the amendment.
7. **Check 32** was amended in the same change as `R92`, as the plan directs, and its
   amended helpers were probed against planted bad sources first.
8. **`R93`'s second control** drops the `pytest` pin instead of `zipp`, because `zipp`
   was unpinned on 3.12 before the change and the control has to fail for its own
   reason.

### Checks that moved to a later layer

9. **`R25`–`R35` and `R47`–`R49` ran at layer 4**, not at layers 1–3. Each goes through
   `run_command`, which did not exist until step 22. The plan's own rule covers this:
   "A check whose dependency turns out to land in a later layer is written in that later
   layer... no check is dropped." `R10`, `R11` and `R73` ran at step 18 from a scratch
   copy under `/tmp`, because their modules import runner code, and again in place
   afterwards.

### Suite infrastructure

10. **The guard gained an opt-in `allow_model_client`** for `R44`'s child, whose client
    runs over a stub transport. The construction is recorded under its own label;
    connects and `boto3.client` stay refused, so no call can leave. Without it that test
    deadlocked on a FIFO whose reader never arrived.
11. **`R53`'s scan was corrected twice**: `os.open`'s integer flags are not a mode
    string, and a method call on a call result has no dotted name. The second fault meant
    its own `Path(...).iterdir()` control had never been reached — the scan was weaker
    than it looked.
12. **`R44` now fails fast** if the child never reaches its first iteration, instead of
    blocking forever opening a FIFO for writing.
13. **`R5`'s control** is output still buffered at interpreter shutdown. Measured, a
    child that catches `BrokenPipeError` from an explicit flush and exits prints nothing,
    because the failed flush discards the buffer, so that shape cannot be the control.
14. **`R12` reads the expected six-rate status from the command's own band word**
    (`BR9.9`), because its 300-claim world is not the size the band was calibrated at.
15. **`R30` probes an adversarial fixture entry**, not the first one, which is the
    canonical question that every run prints anyway.
16. **`R16`, `R17` and `R27`** compare against whitespace-normalised output, because the
    error block wraps its prose and U2 hard-breaks a word that fills a cell.
17. **`R32`'s planted record** carries `numerator=0`, because U5 refuses a ratio record
    with a null numerator.
18. **`EvaluationSetInvalid`** is constructed with its two-argument signature in
    `R39`'s parametrisation.

### Output and design details settled here

19. **Stage 6's progress line prints `N checks`**, as mockups § 4.1 shows. The
    passed/failed/skipped form overflowed 80 columns at 88. A new
    `display_values.judged_check_count` supplies it; the full tally stays in
    VERIFICATION.
20. **A six-rate row whose identifier fills its column moves its rate to the grain
    line.** It had printed `v1.022.1%`, an identifier touching its rate. `R72` gained a
    per-token check with a planted control.
21. **`--help` wraps the precedence sentence**, which was 93 columns.
22. **Stage 2 starts before the warehouse claim**, so a claim refusal is reported inside
    the stage it belongs to.
23. **Opening and closing the run record are named steps** (`reporter.enter`). They
    carry no stage number, and a failure in either was being attributed to stage 3,
    which had already printed `done`.
24. **`GateStopped` is a fourth new exception class**, beyond the three the plan
    predicted; it is in the register with its own control.
25. **`FINDING_NOT_DEFECT` was exported** from the verification section so the README's
    fourth limit is the output's own sentence, compared by name. The rendered text did
    not change.
26. **Paths are displayed relative to the invocation directory**, because absolute
    `tmp_path` paths exceed 80 columns.
27. **The scoring results re-check happens at stage 3**, after the record claim, in
    `D3`'s order.
28. **The summary block is four lines** where the mockup showed three, and the histogram
    carries a "no rate" row; the table keeps parenthesised groups together when
    wrapping. Each is what `C1` amendment 3 and mockups § 5.2 require of the content.
29. **The composer may import the standard library** (`textwrap` in `exit_decision`), so
    `R60`'s scan permits it.

### Bookkeeping

30. **`unit-test-instructions.md` was not edited.** It is approved, and its green-after
    commands already covered every step.
31. **The 3.11 pre-pin measurement at step 14** ran on a clone of `1b68411`, because the
    workspace already had the pins by then.
32. **`source-manifest.json` lists 33 paths outside the unit**, where the plan predicted
    29. The four extra are `README.md`, `requirements.txt` and the two files the
    human-approved fix above touched.

## Findings the human should see

1. **The budget came in far under its estimate** (280.60 s against about 1,053 s). The
   estimate predates the load fix. Nothing was traded away to achieve it.
2. **`V20`'s reverse half found two importers, not one.** `meaninggate.runner.stops`
   reaches the ungoverned harness through its lazy `typed_stage_errors()`. Both are
   inside the runner, so the rule holds, but the design's prediction was narrower than
   the tree.
3. **`BR9.7`'s design text is now stale.** It records a 53.4 s load and "about 2 s" of
   margin against `AC1.2.4`. The measured margin is now about 50 s. `rules.md` is a
   frozen record artifact and was not edited.
4. **`R78` has no failing evidence from the real README**, only from its planted copy.
   Stated here rather than presented as a passing check that proved something.
5. **Two entries appeared under `~/.local` and `~/.cache` during Phase 4**
   (`~/.cache/ms-playwright` at 17:05 and `~/.local/bin/git-filter-repo` at 16:57, UTC).
   Neither is this unit's: nothing outside `/tmp` was installed, neither appears in any
   of this unit's three pip logs, both postdate the 16:43 baseline listing, and 19 other
   agent sessions were running on this host. The rest of both listings is unchanged.
6. **Line coverage of 94.0% is a floor**, for the child-process reason given above. It
   is not a gate here, by `team.md`.

## Owed to other units

| Unit | What this unit changed in its tree |
|---|---|
| U1 `packaging` | two transitive pins (`importlib_metadata`, `zipp`), the manifest header, and `test_packaging.py`'s installed-set check |
| U2 `foundations` | the `\uXXXX` neutraliser, `progress_mode`, and the three renderers |
| U3 `synthetic-data` | the batched load, check 32, and the human-approved fail-fast scope |
| U6 `harnesses` | `resolve_credential_source`, the new `progress.py`, both harness callbacks, and `CHECK_61_DESELECTED` |
| U7 `refusal-evaluation` | `progress_callback` on `score_evaluation_set`, and `E31`'s label set |
| U8 `verification` | `read_spread`, the per-expectation counts, `C15` amendment 5's four fields, and the `V12`, `V20`, `V21`, `V71` literals with four register entries |

## Sources

- `../infrastructure-design/cicd-pipeline.md`: `R1`–`R96`, `RL1`–`RL2`, `CG1`–`CG8`, the
  commit point and the budget. Frozen; read only.
- `../nfr-design/security-design.md` (`SD1`–`SD12`) and `logical-components.md` (the
  2 + 19 + 12 module list).
- `../nfr-requirements/security-requirements.md`, `tech-stack-decisions.md` (`D1`–`D11`).
- `../functional-design/rules.md` (`BR1`–`BR16`), `functional-spec.md`, `entities.md`.
- `<record>/inception/contract-design/contract-summary.md`: `C1` and `C15`, as amended.
- `<record>/inception/refined-mockups/mockups.md` § 4.1, § 5, § 9.1, and
  `interaction-spec.md`.
- `code-generation-plan.md` and `unit-test-instructions.md`, both approved.
- `aidlc/spaces/default/memory/team.md` and `project.md`.
- Measured in this stage, on the host named above: every figure in "Measurements".

## Assumptions & Open Questions

None.

## Loop-back 1 (plan steps 47–59, 2026-10-01)

Build and Test run 1 failed on the live full run and sent the workflow back here. The
human chose all three repairs on 2026-10-01: an explicit "no temperature" setting, a
rejected-request error class, and `AC7.3.7`, which had been dropped between units.

Interpreter: the workspace venv, CPython 3.12.13, on the host named under
"Measurements". Every run used `PYTHONDONTWRITEBYTECODE=1`, `python -B`, `pytest -p
no:cacheprovider`, `RUFF_NO_CACHE=true` and a mypy cache under `/tmp`. No model call was
made and nothing was spent; the live re-run belongs to Build and Test, after the commit.

### Step 47 — pre-flight, read-only

`git branch --show-current` printed `main`; `git --no-optional-locks log --oneline -1`
printed `3f24607`. The working tree differed from `3f24607` only in the record directory
and in `.claude/hooks/aidlc-continue-workflow.ts`, which is never staged.

### Steps 48–56, each change alone

| Step | Failing-first run, and the reason observed | Passing run | Green after |
|---|---|---|---|
| 48 | `tests/foundations/test_model_client.py::test_the_configuration_accepts_a_decimal_or_unset_and_refuses_the_rest` — `Failed: DID NOT RAISE ValueError`. Nothing was refused: an unusable temperature travelled as far as the wire | 1 passed, 0.03 s | `tests/foundations/` **78 passed**, 0.72 s |
| 49 | `tests/harnesses/test_transport.py::test_an_unset_temperature_sends_no_temperature_and_keeps_the_ceiling` — `decimal.InvalidOperation` at `transport.py:242`, raised by `float(Decimal("unset"))` **outside** the transport's `try`. That is the live failure's own mechanism | 1 passed, 0.06 s | `tests/harnesses/` + `tests/foundations/` **150 passed, 2 deselected**, 413.58 s |
| 50 | two tests, one change. `test_a_rejected_request_is_its_own_fatal_class_with_its_own_advice` — `AssertionError: 'Configure model access' not in …`, the one wrong advice this loop-back was triggered by. `tests/harnesses/test_transport.py::test_every_provider_failure_is_translated` — `ImportError: cannot import name 'ModelRequestRejected'` | both passed, 0.24 s | `tests/foundations/` + `tests/harnesses/` + `tests/refusal_evaluation/` + `tests/verification/` **327 passed, 4 deselected**, 558.34 s |
| 51 | `tests/runner/test_preflight.py::test_the_temperature_accepts_unset_and_both_commands_read_an_empty_one_alike` — `StartRefused: MEANINGGATE_MODEL_TEMPERATURE is set to unset, which is not a valid value` | 1 passed, 0.98 s | `tests/runner/` **132 passed, 2 deselected**, 221.47 s |
| 52 | **no failing run, and none was expected.** The plan reads "Change. None is expected beyond step 51", and step 51's change already carries `unset` into the header and every record line. The two tests passed first time | `test_an_unset_temperature_is_what_every_record_line_carries` 1 passed, 1.16 s; `test_the_run_header_shows_the_temperature_that_was_configured` 1 passed, 1.26 s | `tests/runner/` + `tests/verification/` **257 passed, 3 deselected**, 356.63 s |
| 53 | `tests/harnesses/test_ungoverned_surface.py::test_the_warehouse_only_absence_attempt_returns_providers_and_counts_only` — `ImportError: cannot import name 'BEST_EFFORT_ABSENCE_QUERY'`. The attempt did not exist | 1 passed, 2.23 s; the composition test 1 passed, 1.32 s | `tests/harnesses/` + `tests/ontology/` + `tests/synthetic_data/` + `tests/runner/` + `tests/verification/` **481 passed, 5 deselected**, 840.99 s |
| 54 | **no failing run.** The plan's own condition decided it: the composer already renders the six definitions last, and the criterion had no named assertion. The test is the evidence | `test_the_six_definitions_are_the_full_runs_final_section` 1 passed, 1.39 s | covered by step 57's whole selection |
| 55 | **no failing run** for `BR2.1`: `ManifestAccumulator` was already push-only and the trace cited no test | `test_the_accumulator_is_push_only_with_no_reader_and_no_world` 1 passed, 0.04 s | covered by step 57 |
| 56 | n/a — README prose | `tests/runner/test_readme.py` **5 passed**, 0.20 s | as left |

**Step 53 was split into two changes**, never batched: the U6 query and its test first,
then the runner's wiring and the report's two lines. One correction to record honestly:
within that second half the renderer was wired **before** its composition test was
written. The step's failing-first observation is the `ImportError` above, which is the
reason the plan states for both of step 53's tests; the composition test was authored
after the wiring and passed first time. Nothing was reverted to manufacture a failure.

**One background run was discarded, not reported as a result.** A green-after suite was
left running while files were still being edited, and it reported
`tests/runner/test_terminal_path.py::test_the_terminal_and_piped_paths_agree_at_three_hundred_claims`
failing against that half-written tree. Re-run on the settled tree it passed in 13.35 s,
and the step-53 green-after above is the run that counts.

### What changed, by unit

- **U2 `foundations`.** `TEMPERATURE_UNSET = "unset"` and an anchored decimal pattern;
  `ModelInvocationConfiguration.__post_init__` now raises `ValueError` for a temperature
  that is neither, so an unusable value fails where it is MADE rather than on the wire.
  `ModelErrorClass.REQUEST_REJECTED`, a member of `FATAL_ERROR_CLASSES`; the exception
  `ModelRequestRejected` and its `_EXCEPTION_TO_ERROR_CLASS` row; `fatal_message`'s
  advice is now per class, complete over the enum, with a `KeyError` rather than a
  fallback for a class nobody added. The two new names are on the package surface.
- **U6 `harnesses`.** `build_request` omits `inferenceConfig.temperature` when the
  configuration says `unset`, and keeps `maxTokens`. `REQUEST_REJECTED_ERROR_CODES =
  {"ValidationException"}` with the fixed text `_REQUEST_REJECTED_TEXT`; no provider
  text reaches output (`NFR12`). `BEST_EFFORT_ABSENCE_QUERY`,
  `run_best_effort_absence_query`, `BestEffortAbsenceResult` and
  `ProviderDeniedLineCount` for `AC7.3.7`.
- **U9 `runner`.** `validate` accepts the one literal `unset` through
  `ACCEPTED_LITERAL_BY_VARIABLE`; the anchored pattern is NOT widened and
  `setting_is_valid` stays its only caller, with `fullmatch` its only method.
  `scoring_run`'s `raw.temperature or DEFAULT_TEMPERATURE` became `is None`, as
  `demonstration_run` already did. Both refusal texts name `unset`.
  `harness_stages.best_effort_absence_attempt`, `BestEffortAbsenceValues`,
  `display_values.best_effort_absence_values` and
  `governed_section.render_best_effort_absence`, which adds `AC7.3.7`'s two lines under
  the root cause in the full run and in the model-free run alike.

### Decisions taken here

- **`TC-5` still holds structurally under `unset`.** Both harnesses draw from the one
  configuration, so both send no temperature, and the record says `unset` rather than a
  guessed provider default — the provider's default is not observable, so recording a
  number would be inventing one. U8's `record_integrity_findings` is what reads it, and
  the negative control is a planted record whose ungoverned iterations say `0.7`: it
  reports `20 iterations differ from the header's model or temperature`.
- **`fatal_message` is complete over all six classes, not only the four the plan names.**
  The plan requires each class's own advice and no other's, and `governed.py` calls
  `fatal_message` with a retryable class once its retries are exhausted. Mapping those
  two to another class's text would have broken the "never another's" assertion, so
  `throttled` and `timeout` have their own sentences.
- **`AC7.3.7`'s query carries CARC 197 as an inline literal, and that is correct here.**
  `ungoverned.py` may not import the semantic layer (`BR1.2`); having no value set to
  cite is exactly the ungoverned side's condition, and the demonstration depends on it.
  The query is a module constant of adjacent literals — one `ast.Constant` — so U8's
  `V28` still measures zero construction sites in that module.
- **No engine error is caught in `run_best_effort_absence_query`.** Unlike `run_query`
  there is no model to hand the error to and nothing to measure: a fixed query failing
  against a table this repository owns is a programming error, so it propagates to
  `entry.py`'s one broad handler. Catching it would turn a broken query into a quiet
  "no rows", which is the finding this attempt exists to make honestly. No new exception
  class was added, so no second move of `V71`'s literal.
- **The warehouse-only attempt is held to U3's own withheld-fact list, not a copy.** The
  twelve fragments moved from inside `test_no_column_represents_the_three_withheld_facts`
  to `tests/synthetic_data/_u4_support.WITHHELD_FACT_FRAGMENTS`, and both checks now read
  that one definition. A second copy could have drifted from the list that protects the
  schema.
- **No new `C15` verification row for `AC7.3.7`.** `C15`'s rows are counted and
  enumerated, and `project.md` warns against adding to an enumerated set. The criterion
  is proved by step 53's two tests and shown in the governed section.
- **The README's four stated limits stay four.** `BR14.7` enumerates them, so
  `WAREHOUSE_ONLY_LIMIT` was not added to `FOUR_LIMITS`.

### Literals and pins that moved, each with a comment naming the step

| Where | From | To |
|---|---|---|
| `tests/harnesses/test_transport.py` `SD1_CLIENT_ERROR_ROWS` | 11 rows, `ValidationException` → `ProviderCallFailed` | 12 rows: `ValidationException` → `ModelRequestRejected`, plus a catch-all row under a code the table deliberately does not name |
| `tests/harnesses/test_governed_surface.py` scripted failures | five classes | six; `set(failures) == set(ModelErrorClass)` still holds |
| `tests/refusal_evaluation/test_scoring.py` `FATAL_CLASSES` | 3 | 4 |
| `tests/verification/test_distribution.py` declaration-order case | 4 error iterations, 3 counted classes | 5 and 4; `request_rejected` sorts before `throttled`, which is the enum order and not the list's |
| `tests/verification/test_negative_control_register.py` `len(by_ast)` | 51 | 52, with one register entry for `ModelRequestRejected` |
| `tests/verification/test_structure.py` execution sites | `[2, 2, 4]` | `[3, 2, 4]`; `ungoverned.py` 3. Construction stays 0 |
| `tests/harnesses/test_confinement_probe.py` `ALLOWED_QUERY_SITES` | 2 sites | 3, and `sorted(calls)` with it |

**One pin the plan did not name.** `test_model_sql_runs_at_exactly_one_site_verbatim`
(U6's check 9) enumerates the permitted `.execute()` sites in `ungoverned.py`; the third
site made it fire with `ungoverned.py:386 .execute() outside both sites`. It is the same
measured count as `test_structure.py:643`, from the same cause, so it was updated in the
same step with a comment, as the plan's own Assumptions do for `V21` and `V71`. The new
site is held to the probe's rule — every argument a literal or a constant — and NOT to
`run_query`'s verbatim rule, which stays the one site for model-authored SQL.

**One pin the plan named that does not exist.** The plan lists
`tests/harnesses/test_measurement.py` among the places the closed set is pinned. No
literal there enumerates the classes: it asserts individual classes only. It was left
untouched and stayed green. Fatality of the new class is pinned instead in
`test_model_client.py`, which asserts one attempt and no retry for it.

**The prompt digests did not move**, as the plan expected: neither prompt changed.
`tests/harnesses/test_governed_surface.py`'s digest checks passed throughout, so there
was nothing to stop and report.

### Step 57 — the whole selection, lint and types

| Command | Result |
|---|---|
| `pytest --durations=0`, the default selection | **719 passed, 6 deselected**, 0 failed, **973.39 s** |
| `ruff check --no-cache .` | **All checks passed** |
| `ruff format --no-cache --check .` | **370 files already formatted** |
| `mypy --cache-dir /tmp/u9cg/mypy-cache` | **no issues in 93 source files** |
| `mypy --python-version 3.11 … meaninggate/` | **no issues in 93 source files** |

719 is 708 plus the eleven tests this loop-back added, which is the whole difference from
run 1's count. Five files were reformatted by `ruff format` before the clean check, all
of them new code written in this phase: `tests/runner/test_persisted_files.py`,
`test_preflight.py`, `test_composition.py`, `meaninggate/runner/harness_stages.py` and
`meaninggate/foundations/model_client.py`. Nothing touched the reference implementation.

`__pycache__` was then removed under `meaninggate/` and `tests/` only — six directories.
The three under `aidlc/` were left in place, because the stage's source baseline may list
them.

### Findings the human should see

1. **`tests/synthetic_data/code-generation/traceability.json` fails the traceability
   sensor, and did so before this loop-back.** 104 findings, identical before and after
   the `BR2.1` edit: 47 prose targets the sensor reads as missing files, 53 IDs absent
   from `upstream_ids`, three `PARTIAL` statuses outside the closed set, and one
   `NFR12.1` gap. That file uses a `{id, status, target}` schema with the test named
   inside the prose target, which is why its targets do not resolve. The schema was kept
   as it is, per the brief. The sensor is advisory. The other three files edited at step
   55 — U9, U8 and U4 — all pass with zero findings.
2. **Step 56's conditional did not fire.** `test_readme.py`'s clause scan requires only
   that the three variable NAMES appear, so the new `unset` text and the
   `request_rejected` table needed no change to it, and none was made.
3. **The `--durations=0` list was lost to a `tail`.** The run is green and its total is
   above, but the slowest-test list was truncated out of the captured output. Re-running
   a 16-minute suite for it was judged not worth the time; Build and Test collects
   `CG3`'s budget from its own run.
4. **`AC7.3.7` returns 3 rows on the 300-claim stubbed world**, each a provider tax
   identifier and a denied-line count of 1. On the default 20,000-claim world the counts
   will differ; the test asserts at least one row, the projection's two columns, integer
   counts, the ordering, and that nothing in the result matches a withheld-fact token.

### Owed to other units, added by this loop-back

| Unit | What this loop-back changed in its tree |
|---|---|
| U2 `foundations` | `TEMPERATURE_UNSET`, the configuration's own validation, `ModelErrorClass.REQUEST_REJECTED`, `ModelRequestRejected`, per-class `fatal_message`, and the package surface |
| U3 `synthetic-data` | `WITHHELD_FACT_FRAGMENTS` lifted into `_u4_support`, the push-only assertion for `BR2.1`, and that row's target |
| U4 `ontology` | `AC7.3.7`'s deferred target, now naming where it was discharged |
| U6 `harnesses` | the `unset` wire branch, the `ValidationException` row, `AC7.3.7`'s query and its two value types, and three moved test pins |
| U7 `refusal-evaluation` | `FATAL_CLASSES`, now four |
| U8 `verification` | the declaration-order case, the register entry, `len(by_ast)` 52, the execution-site count, and `AC7.1.12`'s trace |

### U3 traceability

A record-only pass on 2026-10-01, after step 55. Nothing under `meaninggate/`, `tests/`
or `README.md` was touched; exactly one file was written,
`../../synthetic-data/code-generation/traceability.json`. This supersedes finding 1 above,
which recorded that U3's targets did not resolve and left the schema as it was.

**Sensor, before and after** (`aidlc engine sensor-traceability --output-path …`):

| Finding class | Before | After |
|---|---|---|
| `invalid_targets` | 47 | **0** |
| `invalid_entries` | 3 | **0** |
| `missing_from_upstream_ids` | 53 | **0** |
| `missing_from_table` | 0 | 0 |
| `orphans` | 0 | 0 |
| `gaps` | 1 | **3** |
| `findings_count` | **104** | **3** |
| `pass` | `false` | `false` |

**51 rows converted.** Every existing `BR`/`NFR` row moved to the schema the six passing
units use — `target` the implementing file path, `evidence` the test file — with every
word of the previous prose preserved verbatim in `notes`. Targets and evidence were
derived from that prose: each named symbol resolved to its defining module, each named
test function to the file that defines it, and every path checked to exist. Where an
addendum was needed it follows a `||` marker so the original text still reads as written.
`BR2.1`'s step-55 target, naming the push-only test, is carried through unchanged.

**53 AC rows added** — the set the sensor derives from the ten stories
`unit-of-work-story-map.md` maps to U3: the six it owns (`US5.1`, `US6.1`, `US9.1`,
`US9.3`, `US9.6`, `US9.7`) and the four it also spans (`US3.1`, `US3.3`, `US7.1`,
`US8.1`). **23 `OK`, 30 `Deferred`, 0 `GAP`.** Every deferral names the unit and the test
file that discharges it, and each was verified by reading that unit's own
`traceability.json` rather than assumed: `US3.1`'s verifier criteria to U8, `US3.3`'s gate
criteria to U4, `AC7.1.1`–`AC7.1.15` to U5 except `AC7.1.12` to U8, `US8.1` to U6, and
`AC9.3.3`/`AC9.3.4` to U8.

**Every row that is not `OK`, with its reason:**

| Row | Status | Reason |
|---|---|---|
| `BR4.3` | `GAP` | Was the invalid `PARTIAL`. A conjunction, now half closed: the import half **is** asserted, by `tests/harnesses/test_ungoverned_surface.py::test_only_column_names_is_imported_from_the_register`, which walks from the harness as root with a planted-import control. The other half — no register content in the ungoverned prompt — is asserted by nothing. |
| `NFR4.2` | `GAP` | Was `PARTIAL`. Same boundary. The schema-dump half is fully asserted; the prompt half is not. `meaninggate/harnesses/ungoverned.py::_render_prompt` exists now, and no test scans its rendered output for `naming_convention_source` or `ambiguity_class` values. `GAP` and not `Deferred` because no unit has taken that scan on. |
| `NFR12.1` | `GAP` | Kept, deliberately. Its pass/fail criterion — the source scan plus the injection-mode provenance — **is** discharged, so a narrow reading would have let it flip to `OK` in exactly the pass that wanted the sensor green. Its requirement sentence is the repository-wide claim, and assumption A1 of U3's `security-requirements.md` says plainly that nothing detects real data introduced by hand. Nobody is owed it, so `GAP` rather than `Deferred`. |
| 30 AC rows | `Deferred` | Each belongs to another unit and is recorded `OK` there. Listed above by story. |

**`NFR4.1` went the other way, from `PARTIAL` to `OK`.** Its pass/fail criterion is one
thing — an import-graph assertion walking from the ungoverned harness as root — and that
assertion now exists, because the harness that did not exist when the row was written does.
One narrowing is recorded on the row: the allowlist admits `COLUMN_NAMES`, the bare
seventeen-name list the schema dump discloses to the agent anyway, so no register *meaning*
is reachable.

**The sensor still reports `pass:false`, and that is the honest outcome.** It counts every
`GAP` as a finding, so a unit with any honest gap cannot reach `pass:true`. The three that
remain are two half-covered conjunctions and one unenforced constraint; relabelling them
`OK` is the move `team.md` and `project.md` forbid in terms. **The prompt-content scan is
the one real hole this pass found**, and it was invisible before because `PARTIAL` hid it:
`PARTIAL` is not a status the sensor knows, so those rows were reported as malformed rather
than as uncovered.

## Loop-back 2 (plan steps 60–65, 2026-10-02)

Build and Test run 2 confirmed loop-back 1's repair against the real provider — the live
run reached the governed harness, made real calls to Opus 5.5 with no temperature, and
the agent produced a carefully cited answer — and then stopped for a new reason: **the
governed harness refused its own agent's correctly cited answer.** Output check 1
required a citation marker to follow a figure IMMEDIATELY, and a magnitude suffix sitting
between the two defeated it. This phase changes that one span and nothing else.

Interpreter, flags and spend as in loop-back 1: the workspace venv, CPython 3.12.13,
every run with `PYTHONDONTWRITEBYTECODE=1`, `python -B`, `pytest -p no:cacheprovider`,
`RUFF_NO_CACHE=true` and mypy caches under `/tmp`. **No model call was made and nothing
was spent.** The live re-run belongs to Build and Test, after the human's commit.

### Step 60 — pre-flight, read-only

`git --no-optional-locks log --oneline -1` printed `9f29370`; the branch is `main`. The
working tree differed from `9f29370` only in the record directory, in
`tests/runner/test_scoring.py` (Build and Test's carried scoring-header fix, 31 added
lines) and in `.claude/hooks/aidlc-continue-workflow.ts`, which is never staged.

### A finding before the fix: the quoted prose does NOT reproduce the failure

**The sentence the record quotes passes check 1 at `9f29370`.** Measured, not reasoned:
`_figures_with_markers("I found a 12.6% [1] first-pass line denial rate and $2.1M [2] at
risk")` returns `(('12.6%', ('[1]',)), ('$2.1M', ('[2]',)))` — no unmarked figure. With
the currency sign glued to the number the tokeniser already absorbs the `M`
(`governed.py:805–811`, `_MONEY_MAGNITUDES`), so the token is `$2.1M` and `[2]` follows
it immediately.

The live run's message named the figure `'2.1'`, and that token is produced **only when
the currency sign is not adjacent to the number**: the tokeniser then stops at `2.1` and
the `M` blocks the marker. Four forms give exactly `'2.1'`, each verified by running the
tokeniser over it: `2.1M [2]`, `USD 2.1M [2]`, `$ 2.1M [2]`, and markdown emphasis
inside the figure (`$**2.1M**`). The recorded sentence is therefore a faithful record of
the *figure* but not of the characters the model wrote, and the exact prose is not
recoverable: the live run ran in a clean clone under `/tmp` that no longer exists.

So the failing-first test pins **both**: the quoted sentence as the anchor that must
validate through all five checks, and the same sentence with the currency sign removed,
which reproduces the recorded message exactly.

**A consequence Build and Test must know before the live re-run.** Check 5 requires every
marked figure to BE the string its tool presented, and `present` renders money as `$2.1M`
exactly (`presentation.py:92–96`). So the three sign-separated variants are now accepted
by check 1 and refused by **check 5** instead — `the figure '2.1' marked [2] is not what
that tool result presented ('$2.1M')`. That is check 5 doing its designed job: the model
copies presented strings, it never reformats them. But it means this repair unblocks the
live run only if the model's divergence was the suffix's *placement* and not the
presented string's *characters*. If run 3 stops at check 5 on the same figure, that is a
different defect — a model paraphrasing a presented figure — and it needs its own
decision, not a second relaxation here. Two shapes are deliberately **not** covered,
because the approved change is confined to a magnitude suffix and ordinary punctuation:
markdown emphasis around a figure (`**$2.1M** [2]`) and more than one whitespace
character before a marker (`$2.1M  [2]`).

### Step 61 — the change, and its runs

| Run | Command | Result |
|---|---|---|
| Failing first, alone | `pytest …test_governed_surface.py::test_a_magnitude_suffix_or_trailing_punctuation_never_hides_a_marker` | **1 failed**, 0.15 s. `GovernedAnswerRejected`, **check 1**, detail `the figure '2.1' has no marker` — the live run's own message, on the recorded sentence with the currency sign removed |
| The controls, before the change | `…::test_the_relaxed_marker_span_still_refuses_an_uncited_figure` | **1 passed**, 0.11 s. Expected: `9f29370` is the stricter tree, so the controls must pass **before and after**. Their job is to prove the relaxation did not take them with it |
| Passing after the change | both node IDs | **2 passed**, 0.11 s |
| Green after | `tests/harnesses/` | **75 passed, 2 deselected**, 427.04 s |
| Green after | `tests/runner/` | **137 passed, 2 deselected**, 223.45 s |
| Green after | `tests/verification/` | **123 passed, 1 deselected**, 134.17 s |

**The change, at one site.** `_FOLLOWING_MARKERS` (`governed.py:307–328`) now admits,
between a figure and its first marker: one optional magnitude letter **derived from
`_MONEY_MAGNITUDES`** so the two readings of that set cannot drift, in either case and
not followed by an identifier character, then a run of ordinary trailing punctuation
(`.,;:!?)'"`). Nothing else about check 1 changes, and checks 2–5 are untouched. The
figure **token** is unchanged, so check 5 still compares the model's own characters with
the presented string. No `%` appears in the new pattern: `_FIGURE` stays this unit's one
permitted percent-bearing regex, which
`tests/harnesses/test_ungoverned_surface.py::test_this_unit_has_no_extractor_of_its_own`
enforces.

**What the accepting half asserts.** The quoted prose through the whole gate; every
suffix a model may plausibly write (`K`, `k`, `M`, `m`, `B`, `b`) with and without the
currency sign and with each of three trailing forms, 36 cases; a percentage followed by
`,`, `.` and `)` before its marker; and both punctuated forms the plan names
(`12.6%, [1]` and `$2.1M. [2]`) through the whole gate, where the tokens are intact so
checks 2–5 pass as well. The presented strings in the planted ledger are built by
`present` rather than typed, so check 5 is met by the real format the model was copying.

### The three negative controls, each its own assertion

Check 1's whole value lies in refusing, so each shape is asserted on its own: one
combined fixture would pass even if two of the three were missed.

| # | Control prose | Required | Result, after the change |
|---|---|---|---|
| 1 | `the rate is 12.6% and the exposure is $2.1M` — no marker anywhere | still rejected | **Rejected, check 1**, `the figure '12.6%' has no marker`; the rule reports BOTH figures unmarked, `('12.6%', '$2.1M')` |
| 2 | `12.6% and 9.4% [1] of the lines` — the marker belongs to the other figure | the figure with none is rejected | **Rejected, check 1**, `the figure '12.6%' has no marker`; `9.4%` keeps `('[1]',)`, so a later marker cannot be borrowed by an earlier figure |
| 3 | `$2.1 million at risk` — a spelled-out magnitude, not a suffix | still rejected | **Rejected, check 1**, `the figure '$2.1' has no marker` |
| 3b | `$2.1 million [2] at risk` — the same, with a marker further along | still rejected | **Rejected, check 1**, `the figure '$2.1' has no marker`. This is control 3's teeth: the span cannot widen into "any text may sit between a figure and its marker" |

Control 3b is additive to the plan's wording, not a substitute: the plan's own case (no
marker at all) is asserted too. A spelled-out magnitude is refused because the suffix
must be **one** letter glued to the figure and not followed by an identifier character,
so `million` cannot be read as `m`.

### Step 62 — the other checks still bite, and neither digest moved

| Run | Result |
|---|---|
| `tests/harnesses/test_validation.py` — checks 47–55, every `V1` control in both directions | **9 passed**. `test_v1_fails_an_unmarked_figure`'s fourteen per-shape fixtures and its identifiers-only control are unchanged and green |
| `…test_governed_surface.py::test_canonical_and_ungoverned_prompts_are_unchanged` | **passed**. **Neither prompt digest moved**, as expected: this phase touches no prompt |
| `…test_governed_surface.py::test_run_failed_carries_its_error_class` | **passed**: all six `ModelErrorClass` members, each through U2's real retry loop |
| the three together | **11 passed**, 4.07 s |

### Step 63 — the whole default selection, lint and types

| Step | Result |
|---|---|
| The whole default selection | **722 passed, 6 deselected**, 0 failed, **959.44 s**. 722 = run 2's 720 + this phase's two new tests |
| Build and Test's carried scoring-header test | green inside that run, and re-run alone: `tests/runner/test_scoring.py::test_the_scoring_header_shows_the_temperature_that_was_configured` **1 passed**, 1.13 s |
| `ruff check .` | **All checks passed!** |
| `ruff format --check .` | **370 files already formatted** |
| `mypy` | **no issues found in 93 source files** |
| `mypy --python-version 3.11` | **no issues found in 93 source files** |
| Caches | `__pycache__` removed under `meaninggate/` and `tests/` only. **Nothing under `aidlc/` was deleted.** No `.ruff_cache`, `.mypy_cache` or `.pytest_cache` exists in the tree |

### Step 64 — what this phase wrote

| File | Change |
|---|---|
| `meaninggate/harnesses/governed.py` | `_MAGNITUDE_LETTERS`, `_MAGNITUDE_SUFFIX`, `_TRAILING_PUNCTUATION`, and `_FOLLOWING_MARKERS` rebuilt from them, with the reason recorded at the site |
| `tests/harnesses/test_governed_surface.py` | `RECORDED_LIVE_PROSE`, the two presented strings built by `present`, `_planted_gate_input`, `_unmarked_figures`, `_rejection`, and the two tests above |

`source-manifest.json` is **unchanged**: both paths are already among its 93 writes, and
no new path was written. `traceability.json` is unchanged — no criterion's evidence
moved; the rows that cite `V1` cite the same tests, which still assert the same
properties.

### Step 65 — HARD STOP

The developer does not commit. After the human commits, Build and Test re-runs the live
demonstration on `global.anthropic.claude-opus-5-5` with
`MEANINGGATE_MODEL_TEMPERATURE=unset`, plus `pytest -m live_model` without the two
scoring nodes, and re-runs the clean clones on the new commit. **Read the finding above
before that run**: if it stops at check 5 on the same figure, the cause is the presented
string, not the marker span.

### Step 61b — the ACTUAL cause, added by the amended plan of 2026-10-02

This subsection is appended **after** the step 60–65 record above, because the human
amended and re-approved the plan after that hard stop. Nothing in steps 60–65 was
reverted or re-litigated: step 61's magnitude-suffix relaxation and its three controls
stand exactly as recorded.

**The step-61 diagnosis was wrong, and this is how it was corrected.** The orchestrator
named a magnitude suffix as the live run's cause after printing the context around the
**first occurrence of the substring** `2.1` in the saved output. The developer then
showed that the sentence so identified — `I found a 12.6% [1] … and $2.1M [2] at risk` —
already **passes** check 1, concluded the live prose was unrecoverable, and reconstructed
four candidate forms, all of which were also wrong. The saved live output was in fact
still on disk at `/tmp/bt2/live-full.txt`. Re-measuring it against the tokeniser's
**matched positions** — `_figures_with_markers`, not a re-search for a substring — names
the real figure, in this sentence:

> The utilization-management policy, citation:UMP0002:2.1, section 2.1 of MPD0002, says
> prior notification is required for advanced imaging.

- `citation:UMP0002:2.1` was **already** excluded: the tokeniser excludes a number joined
  to a word by `:`.
- The bare `2.1` in **"section 2.1 of MPD0002"** — a document-section number in prose —
  is the figure check 1 refused.

So the correction has two parts. The *method* was corrected (matched positions, not a
substring search, and the recorded output read from disk rather than declared lost), and
the *cause* was corrected (a document-section reference, not a magnitude suffix). Step 61
was verified, with the suffix change applied, **not** to unblock the live run; it closes a
real latent gap, which is why the human kept it.

#### The failing-first run

`tests/harnesses/test_governed_surface.py::test_a_document_section_reference_is_not_a_claim_quantity`,
written first, using the live sentence verbatim (reflowed from the composer's display
wrap, which is presentation and not part of the model's prose). Run alone, before the
tokeniser changed, it failed on its first assertion — the whole gate over the recorded
prose — with exactly:

```
meaninggate/harnesses/governed.py:866: in validate_governed_answer
    reject(1, f"the figure {token!r} has no marker")
check = 1, detail = "the figure '2.1' has no marker"
E   meaninggate.harnesses.governed.GovernedAnswerRejected: V1 check 1 failed: the figure '2.1' has no marker
1 failed in 0.18s
```

#### The passing run

After the change, the same two nodes — the anchor and the four controls — **2 passed in
0.14 s**. The anchor is the whole gate, checks 1 to 5, over
`RECORDED_LIVE_PROSE + ". " + RECORDED_LIVE_SECTION_SENTENCE`, so the sentence is proved
to validate inside a prose that is otherwise honestly cited rather than in isolation.

Measured separately, as diagnosis rather than as an assertion: the **entire** recorded
governed answer from the live run — every line of prose between `I found a 12.6%` and
`RESULT:` in `/tmp/bt2/live-full.txt`, read from disk — now yields `()` unmarked figures.
Step 61 and step 61b together therefore clear check 1 for the answer the model actually
wrote.

#### The change

In `meaninggate/harnesses/governed.py`, one new pattern and one new branch in
`_figure_tokens`, inside the existing `if not (percent or currency):` block:

```python
_SECTION_REFERENCE = re.compile(r"(?<![-\w])sections?\s*§?\s*$", re.IGNORECASE)
```

```python
            if (
                left == start  # unsigned: a section number is never signed
                and _SECTION_REFERENCE.search(prose, 0, start) is not None
            ):
                continue  # a document-section number, not a claim quantity
```

Scoped to exactly the stated rule, with three deliberate narrownesses recorded at the
site:

- **the words only.** `section` or `sections`, either case, optionally with `§` between
  the word and the number. Nothing but whitespace and that one sign may sit between them,
  because the pattern is anchored with `$` against the prose that **ends where the figure
  token begins** (`search(prose, 0, start)`).
- **the whole word.** The look-behind is `[-\w]`, not `\w`, so a word that merely ends in
  "section" is not the word: `subsection 2.1` and `cross-section 2.1` keep their figures.
- **inside the bare-number branch, and unsigned.** `left == start` means no sign was
  absorbed, and the branch is only reached when the token is neither a percentage nor a
  currency amount. No general "a word before a number" rule is derived anywhere.

#### The four negative controls, each its own assertion

`test_the_section_exclusion_still_refuses_every_claim_quantity`. Check 1 exists so that no
claim quantity escapes provenance, so each shape is asserted on its own; one combined
fixture would pass even if three of the four were missed.

| # | Control prose | Required | Result, after the change |
|---|---|---|---|
| 1 | `the first-pass rate is 2.1` — a bare claim figure with no marker | still rejected | **Rejected, check 1**, `the figure '2.1' has no marker`. Tokens `('2.1',)`, unmarked `('2.1',)` |
| 2 | `section 2.1 shows a 12.6 rate` — a claim figure FOLLOWING a section reference | `12.6` still needs its own marker | **Rejected, check 1**, `the figure '12.6' has no marker`. Tokens `('12.6',)` — the `2.1` is excluded, the `12.6` is not: the exclusion covers the section number, not the sentence |
| 3 | `the cohort 2.1 of members` — a non-section word before a number | still rejected | **Rejected, check 1**, `the figure '2.1' has no marker`. Tokens `('2.1',)`. This is the control that forbids reading the rule as "any preceding word excuses a number" |
| 4 | `section 12.6% of lines` — a percentage after `section` | still rejected | **Rejected, check 1**, `the figure '12.6%' has no marker`. Tokens `('12.6%',)`: a percentage is ALWAYS a figure whatever precedes it, as the tokeniser's own docstring states, and the branch is never reached |
| 4b | `section $2.1M of exposure` — likewise a currency amount | still rejected | **Rejected, check 1**, `the figure '$2.1M' has no marker`. Tokens `('$2.1M',)` |

Control 4b is additive to the plan's wording, not a substitute: the plan's own percentage
case is asserted too. Every one of the five is additionally asserted to be refused at
**check 1 itself**, not at a later check. The positive side is enumerated as well —
`section`, `Section`, `SECTION`, `sections`, `Sections`, `section §`, `Section § ` and a
line-wrapped `section\n2.1` — and the two glued near-misses above are asserted to keep
their figures.

#### Green after, lint, types, digests

| Run | Result |
|---|---|
| `tests/harnesses/` | **77 passed, 2 deselected**, 415.12 s |
| `tests/runner/` | **137 passed, 2 deselected**, 221.54 s |
| `tests/verification/` | **123 passed, 1 deselected**, 133.35 s |
| The whole default selection | **724 passed, 6 deselected**, 0 failed, **944.73 s**. 724 = loop-back 2's 722 + this step's two new tests |
| Build and Test's carried scoring-header test | green inside that run, and re-run alone with the digest test: **2 passed**, 2.83 s |
| `ruff check .` | **All checks passed!** |
| `ruff format --check .` | **370 files already formatted** |
| `mypy` | **no issues found in 93 source files** |
| `mypy --python-version 3.11` | **no issues found in 93 source files** |
| **Both prompt digests** | **Unchanged.** `test_canonical_and_ungoverned_prompts_are_unchanged` passed, and both pinned constants are byte-identical to `HEAD`. The prompt is not touched in this phase, and nothing was re-pinned |
| Caches | `__pycache__` removed under `meaninggate/` and `tests/` only. **Nothing under `aidlc/` was deleted.** No `.ruff_cache`, `.mypy_cache` or `.pytest_cache` exists in the tree |

#### What step 61b wrote

| File | Change |
|---|---|
| `meaninggate/harnesses/governed.py` | `_SECTION_REFERENCE`, the one branch in `_figure_tokens`, and the tokeniser's doc comment extended with the new bare-number exclusion and its bounds |
| `tests/harnesses/test_governed_surface.py` | `RECORDED_LIVE_SECTION_SENTENCE` and the two tests above, reusing step 61's `_planted_gate_input`, `_unmarked_figures` and `_rejection` helpers unchanged |

`source-manifest.json` is **unchanged**: both paths are already among its 93 writes, and
no new path was written. `traceability.json` is unchanged — no criterion's evidence moved;
the rows that cite `V1` cite the same tests, which still assert the same properties, with
one bounded exclusion added and four controls proving its bound.

**Carried forward for the live re-run.** The step-61 block above still carries its
original wording, including the comment on `RECORDED_LIVE_PROSE` that names a magnitude
suffix as the live run's cause. That wording is superseded by this subsection and was
deliberately left untouched rather than edited, so the frozen step 60–65 record stays as
the human approved it. A one-line comment correction in
`tests/harnesses/test_governed_surface.py` is available if the human wants it.

## Loop-back 3 (plan steps 66–73, 2026-10-06) — the last the bound allows

Build and Test run 3 confirmed loop-back 2's two fixes against the real provider: the
live run reached the governed harness, made real calls to Opus 5.5 with no temperature,
and the agent's answer **passed output check 1**, the check that stopped run 2. It then
failed at **output check 4**, which refused an answer that obeyed its instruction exactly.

**Three live runs, three different checks, one defect class.** Every time, the check
enforced something other than the English the prompt gives the model, and its fixture had
been built to satisfy the check rather than to resemble real model output. So this phase
does not repair one check. It reconciles **all five** against the prompt, with the
recorded real answers as the fixtures, and it fixes the two further divergences a
systematic audit found before run 4 could hit them.

Interpreter, flags and spend as in the two earlier loop-backs: the workspace venv, CPython
3.12.13, every run with `PYTHONDONTWRITEBYTECODE=1`, `python -B`,
`pytest -p no:cacheprovider`, `RUFF_NO_CACHE=true` and mypy caches under `/tmp`. **No
model call was made and nothing was spent.** The live re-run belongs to Build and Test,
after the human's commit.

### Step 66 — pre-flight, read-only

`git --no-optional-locks log --oneline -1` printed `0fbc483`; the branch is `main`. The
working tree differed from `0fbc483` only in the record directory, in
`meaninggate/harnesses/governed.py` (Build and Test's carried comment at the
section-reference branch, 8 added lines) and in
`.claude/hooks/aidlc-continue-workflow.ts`, which is never staged. Both carried items are
left in place and green: that comment, and
`tests/runner/test_scoring.py::test_the_scoring_header_shows_the_temperature_that_was_configured`,
which is byte-identical to `HEAD`.

### The five checks: what the prompt asks against what the check enforces

The whole audit in one table. The prompt is the contract; the check implements it. Where
they differed, the check was wrong — the prompt is **untouched** and both its digests are
unchanged.

| Check | What the prompt asks | What the check enforced at `0fbc483` | Divergence | Resolution |
|---|---|---|---|---|
| 1 | `NO_UNRETRIEVED_FIGURE_CLAUSE`: "every number, percentage, amount or date you write must be a presented figure copied exactly from a tool result and **followed immediately by that result's marker**, for example `11.2% [1]`" | A figure token, then an optional magnitude letter, then ordinary trailing punctuation, then one optional whitespace and the marker | **Yes, two.** (a) The permitted run excluded `*` and `` ` ``, so `**12.6%** [1]` read as an **uncited** figure although the model had cited it. (b) Exactly one whitespace character may precede a marker | (a) **Fixed, step 70b:** the two markdown emphasis characters join the permitted run, and nothing else does. (b) **Reported, not changed** — and the audit's statement of it corrected by measurement, below |
| 2 | `ANSWER_FORMAT_INSTRUCTION` plus the marker instruction: every figure and every causal claim carries a marker, and a marker means a tool result | At least one claim; every prose marker resolves to exactly one claim **and** to a ledger entry; every claim is referenced | **No.** The live answers satisfy it as written | Unchanged. One half of one condition is **unreachable** — recorded at the site, step 70d |
| 3 | Nothing: the prompt says nothing about provenance *parts*. `VC-6` binds the harness, not the model | Every claim carries all four `VC-6` parts non-blank | **No**, and the check cannot fire: a claim missing a part is never emitted | Unchanged. **Unreachable at runtime** — recorded at the site, step 70d |
| 4 | `CAUSAL_CLAIM_CITATION_CLAUSE`: "state the cause in **one sentence** beginning `Root cause:` and follow it with the marker of a graph finding and the marker of a policy citation" | For each claim whose evidence carries an absence finding, some **other claim with a byte-identical `claim_text`** must carry a policy citation. The prose sentence was never read | **Yes — this is run 3's failure.** `claim_text` is the sentence of a marker's **first** occurrence, so a model that introduces its two markers in two evidence bullets gives the two claims two different sentences, and the co-citation it wrote in the root-cause sentence was invisible. The rule could only pass where every claim shared one text, which is what the old test fixture did and what no model does | **Fixed, step 68:** read from the prose's sentences, never from `claim_text`. Two rules, both needed — see below. Four negative controls |
| 5 | The same clause's two-marker instruction, and "copied **exactly** from a tool result" | **Every** marker following a figure must present that figure | **Yes.** The prompt's own instruction attaches a graph-finding marker and a policy-citation marker to whatever the root-cause sentence ends in, and neither presents a figure, so a root-cause sentence **ending in a figure** was refused for obeying the prompt. Run 3 escaped only because its last sentence ended in the identifier `CARC-197` | **Fixed, step 70c:** a figure is held to the markers that **claim** it, and a figure claiming none must still be a string some tool presented. Three negative controls. Separately **measured** (step 69): both recorded answers quote their presented figures byte-exactly, so no relaxation was needed for them and they are pinned as a regression |

### Step 67 — the honest fixture, built the way runtime builds it

**This came first and everything else rests on it.** The old helper
(`_planted_gate_input`) hand-assembles claims with `claim_text=prose` for every claim,
which is exactly the shape check 4 demanded and a shape no model produces. That is the
structural cause of all three live failures: the check passed in tests and could never
pass live.

The new fixture calls the harness's **own** two functions, in the harness's own order —
`render_markers`, then `assemble_governed_answer` — and validates against the rendered
ledger, exactly as `GovernedToolHarness._run_governed` does. A fixture that cannot drift
from runtime is the whole point.

The ledger itself (`recorded_ledger`, a module fixture) is built from the **real** U3–U5
components of this suite's small world: the two metric records from the real executor, the
absence finding and the policy citation from the real traversal, and each presented figure
**derived** through the harness's own `_render_metric` rather than typed.

**The one substitution, stated plainly.** The recorded prose came from the full generated
world; this suite's world is the small one, whose governed rate is `10.6%`. The two metric
records keep every provenance part the real components computed — and the small world's
governed record happens to carry the same `path:line_to_policy:LN103802436264` and
`citation:UMP0000:2.1` the live answer quotes — while their **counts** are set to the live
run's, so the presented strings are the ones the model was copying (`12.6%`, `$2.1M`,
built by `present` and asserted equal to the two constants loop-back 2 already pinned).
Without that, check 5 would be measured against figures the model never saw.

**Both recorded answers are pinned as fixture prose.** Run 3's is complete, quoted verbatim
from `../../build-and-test/evidence/live-run-3-governed-prose.md` and reflowed out of the
composer's display wrap, which is presentation and not part of the model's prose. Run 2's
survives only as the two fragments that record quotes — the host restart that cleared
`/tmp` took the rest — so it is replayed on the evaluation path's terms, as loop-back 2's
own two tests replay it, and that limit is recorded in the fixture's comment.

| Run | Command | Result |
|---|---|---|
| The fixture's shape, before any code change | `…::test_a_runtime_shaped_ledger_gives_every_claim_its_own_sentence` | **1 passed**. It is a measurement of the fixture, so it holds on the unchanged tree. Four claims, **four distinct claim texts**, none of them the whole prose; `[3]` carries `The accountable party is HS0007 [3].` — its evidence **bullet**, not the root-cause sentence. The control in the same test: the old helper gives every claim the whole prose |

That one assertion is the finding of this whole loop-back, made executable.

### Step 68 — check 4: enforce what the prompt asks

| Run | Command | Result |
|---|---|---|
| Failing first | `…::test_the_recorded_live_answers_pass_the_whole_gate` | **1 failed.** `GovernedAnswerRejected: V1 check 4 failed: the root-cause claim [3] cites no policy citation in its sentence` — **byte-identical to the live run's message**, reproduced from the real answer rather than from a reconstruction |
| The controls, before the change | `…::test_check_4_still_refuses_every_uncoupled_root_cause` | **1 failed**, and this is informative: controls 1, 2 and 3 already held on the old tree — they must hold before and after — while control 3's evaluation-path variant and **control 4** did not raise at all. The old check could not refuse them |
| Passing after the change | both modules | **27 passed**, 4.17 s |

**The change, at one site.** Check 4 no longer reads `claim_text`. `claim_text` itself is
untouched: it is a record field with its own meaning, and moving it would move every claim
identity. Two new module-level helpers support it — `_sentences`, which splits on the same
boundary `_sentence_at` already uses, and `_root_cause_sentence`.

**Two rules, and both are load-bearing.**

1. **Structural** (review `B3`'s property, preserved): every cited graph finding must be
   co-cited with a policy citation in **some sentence that cites it**. A marker introduced
   in a bullet and cited again in the root-cause sentence is satisfied by either sentence,
   which is precisely what the live answer needed. No literal label is read, so a model
   cannot opt out of causal provenance by wording.
2. **Labelled** (the prompt's own instruction): when the model writes the sentence
   beginning `Root cause:`, **that** sentence must itself carry both markers. Co-citing
   them somewhere else is not enough, because the prompt asks for them there.

**A deviation from the plan's letter, with its reason.** Step 68 specifies the labelled
rule alone. Implemented alone it would have broken a green assertion in
`tests/harnesses/test_validation.py::test_v1_fails_a_root_cause_without_path_or_citation`
— that an **unlabelled** but correctly cited root cause passes, which is review `B3`'s
structural property — and it would have made a bolded or reworded label a **new** live
failure, which is the very defect class this phase exists to end. The labelled rule is
nevertheless exactly what the plan's control 4 demands. Both together satisfy all four
controls, keep every existing test green, and leave no shape the old check caught
uncaught. For the same reason `_root_cause_sentence` ignores markdown emphasis around the
label — `**Root cause:**` is the same sentence — stripping only the emphasis characters
and never prose.

#### The four negative controls, each its own assertion

Check 4 is the demonstration's causal-provenance guarantee. One combined fixture would
pass even if three of the four shapes were missed.

| # | Control | Required | Result, after the change |
|---|---|---|---|
| 1 | No root-cause sentence at all, root cause required: the recorded answer with its whole final sentence replaced by a non-causal one | still refused | **Refused, check 4**, `the root-cause claim [3] cites no policy citation in its sentence` — the graph finding is left cited in its bullet alone. The purer form of the same control is in the test above: run 2's fragment cites no graph finding at all and is refused with `there is no root-cause claim: the answer cites no graph finding` |
| 2 | A root-cause sentence citing a graph finding but **no** policy citation | still refused | **Refused, check 4**, `the root-cause claim [3] cites no policy citation in its sentence` |
| 3 | A root-cause sentence citing a policy citation but **no** graph finding | still refused | **Refused, check 4**, `there is no root-cause claim: the answer cites no graph finding`. And on the **evaluation path**, where only the EXISTENCE of the root cause is relaxed, the same prose is refused with `the sentence beginning 'Root cause:' cites no graph finding` — a causal claim that is present is still held to both halves |
| 4 | A graph finding and a policy citation cited in the answer but **not in the root-cause sentence** — here co-cited in an evidence bullet, which rule 1 alone would accept | still refused, because the prompt asks for them in that sentence | **Refused, check 4**, `the sentence beginning 'Root cause:' cites no graph finding`. This control is why the labelled rule exists |

`require_root_cause=False` keeps its present meaning: it relaxes only the existence of the
root-cause claim. Control 3's second half is the proof.

### Step 69 — check 5: measured before it was judged

**Measured, for both recorded answers:** every marked figure is **byte-identical** to the
string its tool presented. `12.6%` is what `present(RateFigure(numerator=126,
denominator=1000))` renders and `$2.1M` is what `present(MoneyFigure(210_000_000))`
renders — the one presentation site, not a typed literal.

**So nothing was relaxed.** The two answers are pinned instead, in
`test_the_recorded_answers_quote_their_presented_figures_exactly`, so the next model that
reformats a presented figure fails a test here rather than a live run. The test also
asserts non-vacuity: only `[1]` and `[2]` present a figure at all. Nothing was brought to
the human, because the measurement answered the question the plan asked.

### Step 70 — checks 1, 2 and 3: replayed, not assumed

| Answer | Checks 1–3 | Check 4 | Check 5 |
|---|---|---|---|
| Run 3, complete, `require_root_cause=True` | **Pass.** Proved by the failing-first run: the gate reached check 4, which it can only do after 1, 2 and 3 pass. Check 1 independently: `_figures_with_markers` returns `(('12.6%', ('[1]',)), ('$2.1M', ('[2]',)))`, no unmarked figure | Failed before step 68, **passes after** | **Pass** |
| Run 2, the surviving fragments, `require_root_cause=False` | **Pass** | **Pass** (no causal claim in a fragment) | **Pass** |
| Run 2, the same, `require_root_cause=True` | **Pass** | Refused: `there is no root-cause claim: the answer cites no graph finding`. **Correct** — a fragment carries no graph finding; it is not a divergence | not reached |

No divergence was found in checks 1, 2 or 3 by replay. Check 1's divergence was found by
**audit** instead, and is step 70b.

### Step 70b — check 1: a bolded figure is still a cited figure

The audit's highest-probability next failure. **No run has hit it.** Run 3's model bolded
five spans — `**Rate:**`, `**Cost:**`, `**charged**`, `**Scope:**`,
`**Supporting evidence:**` — and never a figure, by luck alone. The same model bolds
freely.

| Run | Command | Result |
|---|---|---|
| Failing first | `…::test_markdown_emphasis_around_a_figure_never_hides_its_marker` | **1 failed.** The recorded answer with its two figures bolded yields unmarked figures `('12.6%', '$2.1M')`, and through the whole gate: **check 1**, `the figure '12.6%' has no marker` |
| The controls, before the change | `…::test_the_emphasis_relaxation_still_refuses_an_uncited_figure` | Held on the old tree, as a stricter tree must |
| Passing after the change | both modules | **30 passed**, the two 70c nodes still red at that point |

**The change.** A new `_EMPHASIS_CHARACTERS` holding the asterisk and the backtick, and
nothing else — read **twice**, by check 1's permitted run
and by `_root_cause_sentence`, so the two readings of "emphasis does not hide meaning"
cannot drift — and those two characters join `_TRAILING_PUNCTUATION`'s class rather than
forming a second span, so emphasis and punctuation may interleave in either order
(`**12.6%**,` and `**12.6%,**`). Nothing else joins them: no letter, no digit and no
whitespace. The figure **token** is untouched, so check 5 still compares the model's own
characters with the presented string.

**What the accepting half asserts.** The recorded answer with both figures bolded, and
with a code span, each through the whole gate; and eight emphasised forms including
`*12.6%*`, `` `12.6%` ``, emphasis with punctuation inside and outside it, `**$2.1M**`,
and `**2.1M**` where a magnitude suffix sits under the emphasis.

#### The three negative controls, each its own assertion

| # | Control prose | Required | Result, after the change |
|---|---|---|---|
| 1 | `**12.6%** of lines were denied` — an unmarked **bolded** figure | still refused | Unmarked `('12.6%',)`; through the whole gate **refused, check 1**, `the figure '12.6%' has no marker`. Emphasis is not a marker |
| 2 | `12.6% of lines were denied` — an unmarked plain figure | still refused | Unmarked `('12.6%',)`; **refused, check 1**, same message |
| 3 | `**12.6%** and more words [1]` — emphasis must not swallow arbitrary text | still refused | Unmarked `('12.6%',)`; **refused, check 1**, same message. Only the emphasis characters are permitted in the run, never prose, so a marker further along is not reached |

Each of the three is also asserted through the whole gate on the **recorded** answer, so
the control is proved inside real prose rather than in isolation.

#### The second audit finding here — reported, NOT changed, and the audit corrected

Only one whitespace character may precede a marker (`\s?`). The audit stated that a
wrapped `12.6%` followed by a newline and `[1]` is therefore refused. **Measured, and that
statement is wrong:** a single newline *is* one whitespace character, so a marker wrapped
onto the next line is read as **cited**. What a wrap refuses is an **indented**
continuation — two or more whitespace characters — and so does a double space.

| Probe | Measured |
|---|---|
| `12.6% [1]` | cited |
| `12.6%` + newline + `[1]` | **cited** — the audit expected refused |
| `12.6%` + newline + two spaces + `[1]` | refused, `the figure '12.6%' has no marker` |
| `12.6%` + two spaces + `[1]` | refused, same |

Per the plan and the human's decision of 2026-10-06 the rule is **left as it is**: the
composer controls wrapping and the model does not. Both measurements are asserted in the
control test and stated in a comment at the site, so the corrected finding is executable
rather than prose.

### Step 70c — check 5: the prompt's own two-marker instruction must not trip it

Audit finding 3. The prompt tells the model to follow the root-cause sentence with a
graph-finding marker and a policy-citation marker, and **neither presents a figure**, so a
root-cause sentence that **ends in a figure** was refused for obeying the prompt. Run 3
escaped only because its sentence ended in `CARC-197`.

| Run | Command | Result |
|---|---|---|
| Failing first | `…::test_check_5_holds_a_figure_only_to_the_markers_that_claim_it` | **1 failed.** The recorded answer with its root-cause sentence ending `…reached 12.6% [3] [4].`: `GovernedAnswerRejected: V1 check 5 failed: the figure '12.6%' marked [3] is not what that tool result presented (None)` |
| Failing first, control 2's shape | `…::test_the_claiming_marker_rule_still_refuses_every_misquoted_figure` | **1 failed** on the same old rule, for the wrong reason: `the figure '13.4%' marked [3] is not what that tool result presented (None)` — it was refused because `[3]` presents nothing, not because `13.4%` is invented. After the change it is refused for the right reason |
| Passing after the change | the whole `tests/harnesses/` suite | **85 passed, 2 deselected**, 422.20 s |

**The change.** A figure is compared with the markers that **claim** it — the markers whose
evidence presents a figure — and a graph finding or a policy citation is no longer asked
for a presented figure. **The second half is what keeps the check honest:** a figure whose
markers present nothing must still be a string some governed tool presented, or an
invented number could ride on two non-figure markers. The property check 5 exists for is
unchanged: a figure that cites a figure-bearing result must match that result's presented
string exactly.

#### The three negative controls, each its own assertion

| # | Control | Required | Result, after the change |
|---|---|---|---|
| 1 | A figure that misquotes its own metric's presented string: `13% [1]` where the tool presented `12.6%` | still refused | **Refused, check 5**, `the figure '13%' marked [1] is not what that tool result presented ('12.6%')` |
| 2 | A figure whose only markers are a graph finding and a policy citation and which matches **no** presented figure anywhere: `…reached 13.4% [3] [4].` | still refused | **Refused, check 5**, `the figure '13.4%' cites no figure-bearing result and is not a figure any governed tool presented` |
| 3 | A figure followed by **two** figure-bearing markers: `12.6% [1] [2]` | must match both, so one correct marker cannot launder a wrong one | **Refused, check 5**, `the figure '12.6%' marked [2] is not what that tool result presented ('$2.1M')` |

All three hold with the recorded answer validating, so nothing was loosened and the plan's
stop-and-report condition did not arise.

### Step 70d — recorded, not changed: the checks that cannot fail at runtime

Human decision 2026-10-06, from audit findings 8 and 9. **No behaviour changes here.** Each
is now stated in a comment at its own site, so nobody later mistakes it for a live
guarantee.

| Site | Why it cannot fire | Recorded at |
|---|---|---|
| **Check 3** entirely | A claim is only emitted when `_provenance` returned all four parts, and every part is read from a record whose own `__post_init__` refuses a blank one. When the governed record was not retrieved, `_provenance` returns `None` and the claim is **dropped**, so the marker dangles and **check 2 fires first**. Only a mutated fixture reaches check 3 — which is what tests it. What guarantees `VC-6` live is the pair of drops, not this check | the comment above check 3 |
| **Check 2's duplicate-claim half** (`claim_markers.count(marker) != 1`) | `assemble_governed_answer` builds the claim set by iterating `_markers_in_order`, which dedupes, so two claims can never share a marker. The `not in evidence` half of the same condition **is** live — that is the dangling-marker case | the comment inside check 2 |
| **Check 4's old self-match** | The old rule's `other` ranged over the whole claim set including the claim itself, and that self-match could never satisfy it: a graph-finding claim's own evidence carries no policy citation, by construction of `ToolEvidence`. It looked like a second way to pass and was not one. The rewritten rule has no self-match to mistake | the comment above check 4 |

### Step 71 — the whole default selection, lint and types

| Step | Result |
|---|---|
| The whole default selection | **732 passed, 6 deselected**, 0 failed, **957.47 s**. 732 = run 3's 724 + this phase's **eight** new tests |
| `tests/harnesses/` alone | **85 passed, 2 deselected**, 422.20 s (77 + 8) |
| Build and Test's carried scoring-header test, and the digest pin | green inside that run, and re-run together: **2 passed**, 2.84 s |
| `ruff check .` | **All checks passed!** |
| `ruff format --check .` | **370 files already formatted** |
| `mypy` | **no issues found in 93 source files** |
| `mypy --python-version 3.11` | **no issues found in 93 source files** |
| **Both prompt digests** | **Unchanged.** `test_canonical_and_ungoverned_prompts_are_unchanged` passed, and both pinned constants are byte-identical to `HEAD`. No prompt constant in `governed.py` differs from `HEAD` — the only diff lines that name one are comments. **Nothing was re-pinned** |
| The canonical question, the warehouse, the metric set | **Untouched.** The diff is two files |
| Caches | `__pycache__` removed under `meaninggate/` and `tests/` only. **Nothing under `aidlc/` was deleted.** No `.ruff_cache`, `.mypy_cache` or `.pytest_cache` exists in the tree |

### Step 72 — what this phase wrote

| File | Change |
|---|---|
| `meaninggate/harnesses/governed.py` | `_EMPHASIS_CHARACTERS` and `_TRAILING_PUNCTUATION` rebuilt from it (step 70b); `_sentences` and `_root_cause_sentence` (step 68); check 4 rewritten to read the prose's sentences (step 68); check 5 narrowed to the claiming markers with its second half (step 70c); the three unreachable-site comments (step 70d). **No prompt text, and no other check** |
| `tests/harnesses/test_governed_surface.py` | `RECORDED_RUN_3_PROSE`, `RECORDED_RUN_2_PROSE`, the `recorded_ledger` fixture, `_runtime_gate_input`, `_runtime_rejection`, `_runtime_pass`, `ROOT_CAUSE_ENDING_IN_A_FIGURE`, and the eight tests above. The old `_planted_gate_input` and the four tests that use it are **unchanged** — this phase is not a test rewrite |

`source-manifest.json` is **unchanged**: both paths are already among its 93 writes, and
no new path was written. `traceability.json` is unchanged — no criterion's evidence moved;
the rows that cite `V1` cite the same tests, which still assert the same properties, now
against real model output instead of a fixture shaped to pass.

### Step 73 — HARD STOP

The developer does not commit. After the human commits, Build and Test re-runs the live
demonstration and the clean clones.

**What Build and Test should know before that run.**

- The recorded answer from run 3 now passes all five checks, and so does the same answer
  with its figures **bolded** and with its root-cause sentence **ending in a figure** —
  the two shapes the audit found and no run has yet produced.
- One known gap is deliberately open: a marker separated from its figure by **two or more**
  whitespace characters is refused. The composer controls wrapping, the model does not, and
  the human decided to report rather than widen it.
- **If the live run fails a fourth time, the ladder is exhausted.** Record it and return
  the decision to the human; do not attempt a fourth automatic repair.

## Gate revision (Request Changes, 2026-10-06)

**Not a loop-back.** The Build-and-Test ladder stays at 3 of 3. The human reviewed the
code-generation gate for attempt `edd4a3a6a4ecc475` — all nine units READY — and chose
**Request Changes**, which opened a new attempt inside this same stage. Plan steps 74–80
ran. The developer did not commit.

**The defect, and it is the fourth instance of the one class.** The U6 `harnesses`
reviewer logged a Major finding (R-5) while correctly returning READY. It is the same
class as all three live failures: **the check enforced something the prompt never asks
for.** `_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")` split on any period followed by
whitespace, so an abbreviation inside the root-cause sentence truncated it, both required
markers landed in the following fragment, and check 4's labelled rule refused a fully
prompt-compliant answer. `CAUSAL_CLAIM_CITATION_CLAUSE` says nothing about abbreviations,
and a model writes `e.g.` readily; run 3 escaped by using none.

### Step 74 — failing first, through the runtime fixture

Built with `_runtime_gate_input` (`render_markers` + `assemble_governed_answer`), never
`_planted_gate_input` — the helper that gives every claim the whole prose as its
`claim_text` and is the structural cause of all three live failures. Each case is run 3's
recorded answer with **only** its root-cause sentence rewritten, so the rest of the prose
is real model output.

| Test | Rewritten root-cause sentence | Sentence check 4 read | Pre-fix result |
|---|---|---|---|
| `test_check_4_reads_a_root_cause_sentence_containing_for_example` | `Root cause: HS0007, e.g. the advanced imaging notification cohort, failed to notify [3] [4].` | `Root cause: HS0007, e.g.` | **1 failed.** `GovernedAnswerRejected: V1 check 4 failed: the sentence beginning 'Root cause:' cites no graph finding` |
| `test_check_4_reads_a_root_cause_sentence_containing_that_is` | `Root cause: the notification cohort, i.e. advanced imaging, was denied [3] [4].` | `Root cause: the notification cohort, i.e.` | **1 failed.** Same message, verbatim: `V1 check 4 failed: the sentence beginning 'Root cause:' cites no graph finding` |
| `test_check_4_reads_a_root_cause_sentence_containing_versus` | `Root cause: HS0007 vs. the payor contract's prior-notification duty [3] [4].` | `Root cause: HS0007 vs.` | **1 failed.** Same message, verbatim: `V1 check 4 failed: the sentence beginning 'Root cause:' cites no graph finding` |

`3 failed, 23 deselected in 2.02s`, every one of them at `governed.py:1058` → `reject(4, …)`
— the labelled rule, for the reason the live run would have failed.

### Steps 75–76 — one boundary set, abbreviation-aware

**One routine, and sharing it is structural rather than conventional.**
`_sentence_boundaries(prose)` filters the candidates `_SENTENCE_END` finds through
`_closes_a_non_terminal_abbreviation`, and **both** readers call it: `_sentence_at` (used
for `claim_text`) and `_sentences` (used by check 4 and by `_root_cause_sentence`).
`_sentences` no longer calls `_SENTENCE_END.split` at all, so there is no second splitting
path to drift. The comment above `_EMPHASIS_CHARACTERS` warns against exactly that drift;
this step did not create it.

Python's `re` requires a **fixed-width** lookbehind, so the rule cannot be one
multi-alternative lookbehind inside the pattern. It is a predicate over candidate
boundaries, which is also what makes it readable at the site.

**The set, `_NON_TERMINAL_ABBREVIATIONS`:** `e.g.`, `i.e.`, `vs.`, `cf.`, `approx.` —
forms that essentially never end an English sentence. Matched **case-insensitively** and
only as a **whole token**: the character before the abbreviation must not be alphanumeric
or another period, so `We counted revs. Root cause: none.` still splits into two sentences
even though `revs.` ends in the letters of `vs.`. Asserted in
`test_both_sentence_readers_share_one_boundary_set`.

**`etc.` and `no.` are excluded on purpose, and the exclusion is stated in a comment at
the site** so a later reader does not "complete" the list. Both legitimately **end** an
English sentence. Suppressing their boundaries would let the root-cause sentence swallow
the next sentence's markers and so **weaken check 4 in the course of fixing it**: an
answer whose labelled sentence cites nothing would pass by borrowing the citations after
it. Control 4 below proves this rather than asserting it.

### Step 77 — four negative controls, each asserted separately

| # | Control | Test | Result |
|---|---|---|---|
| 1 | A **genuine** boundary still splits: `First sentence. Root cause: HS0007 failed to notify [3] [4].` | `test_a_genuine_sentence_boundary_still_splits` | **Passed.** `_sentences` yields both as separate members; `_root_cause_sentence` returns **only** `Root cause: HS0007 failed to notify [3] [4].`, not the pair joined; the gate accepts |
| 2 | The **four existing step-68 check 4 controls** still refuse: no root-cause sentence; graph finding but no policy citation; policy citation but no graph finding; both cited elsewhere but not in that sentence | `test_the_abbreviation_rule_leaves_every_step_68_control_refusing`, which asserts no permitted abbreviation occurs in `RECORDED_RUN_3_PROSE` (so each control's subject is unchanged) and then runs `test_check_4_still_refuses_every_uncoupled_root_cause` | **Passed.** All four still refused, each for its own reason |
| 3 | A root-cause sentence containing a permitted abbreviation whose markers sit in a **later** sentence: `Root cause: HS0007, e.g. the advanced imaging notification cohort, failed to notify. The evidence is absence finding [3] with policy citation [4].` | `test_an_abbreviation_cannot_borrow_a_later_sentences_citations` | **Refused, check 4**, `the sentence beginning 'Root cause:' cites no graph finding`. The abbreviation is absorbed; the genuine boundary after it is not. The fix is not a way to borrow a neighbour's citations |
| 4 | A sentence ending in an **excluded** form still splits: `…absence finding [3] and policy citation [4], excluding reversals, duplicates, etc. Root cause: HS0007 failed to notify.` | `test_a_sentence_ending_in_an_excluded_abbreviation_still_splits` | **Refused, check 4**, `the sentence beginning 'Root cause:' cites no graph finding` — a refusal **only the split produces** |

**Control 4 is proven, not asserted.** Measured in a scratch process with `etc.` wrongly
added to the set: `_root_cause_sentence` on the identical prose returns `None` (the two
sentences merge, and the merged sentence does not *begin* with the label), the labelled
rule never fires, the merged sentence's own co-citation of `[3]` and `[4]` satisfies the
structural rule, and the gate **ACCEPTS** the answer. So the test's refusal is produced by
the split and by nothing else — which is the weakening step 76 exists to prevent, observed
rather than argued.

### Step 78 — the U7 blind spot, recorded and not changed

**No behaviour change, and no new default-suite live call.**
`meaninggate/refusal_evaluation/scoring.py:59-65` imports five names from
`meaninggate.harnesses.governed`, and `governed.py` passes `require_root_cause=canonical`,
which is `False` for U7's authored evaluation questions — the **relaxed** branch that
loop-back 3 tightened and that `_root_cause_sentence` now reads with the
abbreviation-aware boundary set. A labelled root-cause sentence is still held to its two
markers on that branch, so a live evaluation answer that cites its root cause in a
**different** sentence raises `GovernedAnswerRejected`, which `_pose` scores as
`Observed.ERROR` with the gate-catch flag set (`scoring.py:321`): **the live outcome
distribution can shift toward gate catches.** U7's default suite cannot see it — it
injects a fake harness, and the real one is reached only by `live_model`-marked tests,
deselected by default under the affirmed no-spend rule. Correct, and a blind spot
nonetheless. Recorded here and in a comment at the `require_root_cause` site.

### Step 79 — the whole default selection, then lint and types

| Step | Result |
|---|---|
| The whole default selection, `.venv/bin/python -m pytest -q` | **740 passed, 6 deselected**, 0 failed, **935.11 s**. 740 = loop-back 3's 732 + this revision's **eight** new tests |
| `tests/harnesses/test_governed_surface.py` alone | **31 passed**, 2.17 s (23 + 8) |
| `.venv/bin/ruff check meaninggate tests` | **All checks passed!** |
| `.venv/bin/ruff format --check meaninggate tests` | **184 files already formatted** |
| `.venv/bin/mypy meaninggate` | **no issues found in 93 source files** |
| **Both prompt digests** | **Unchanged, byte-identical.** `CANONICAL_GOVERNED_PROMPT_SHA256` = `2c27f64511cd115ee3fa871a4fb97f3d4b375f14444feca02c65860e76930c18`, `UNGOVERNED_PROMPT_SHA256` = `f116574216fb232c6ab721420c7600f4e0d8c7d3a3c41370f04d2783eeb3dfb7`; `test_canonical_and_ungoverned_prompts_are_unchanged` passed. **Nothing was re-pinned** |
| The prompt constants themselves | **Untouched.** No prompt text changed; the only `governed.py` diff lines that name a prompt constant are comments |
| Caches | `__pycache__` removed under `meaninggate/` and `tests/` only. **Nothing under `aidlc/` was deleted** |

### Step 80 — what this revision wrote

| File | Change |
|---|---|
| `meaninggate/harnesses/governed.py` | `_NON_TERMINAL_ABBREVIATIONS` with the exclusion comment; `_closes_a_non_terminal_abbreviation` and `_sentence_boundaries`; `_sentence_at` and `_sentences` rewritten to read that one routine; the U7 observation as a comment at the `require_root_cause` site. **No prompt text, no check rewritten, and no other behaviour touched** |
| `tests/harnesses/test_governed_surface.py` | `RECORDED_ROOT_CAUSE_SENTENCE`, `_with_root_cause_sentence`, the three abbreviation shapes, the three shared-boundary control constants, and the **eight** tests above. The older `_planted_gate_input` tests are unchanged |

`source-manifest.json` is **unchanged**: both paths are already among its writes and no new
path was written. `traceability.json` is unchanged — no criterion's evidence moved; the
rows that cite `V1` cite the same tests, which now read the root-cause sentence the prompt
actually asks for.

**What the next live run should know.** The ladder is untouched at 3 of 3, so **the next
live run is still the last the bound allows.** The recorded run-3 answer passes all five
checks, as do the same answer with its figures bolded, with its root-cause sentence ending
in a figure, and now with `e.g.`, `i.e.` or `vs.` inside that sentence. The one known gap
stays deliberately open: a marker separated from its figure by **two or more** whitespace
characters is refused. If the live run fails a fourth time, record it and return the
decision to the human.

## Gate revision 2 (Request Changes, 2026-10-06)

**Not a loop-back.** The Build-and-Test ladder stays at 3 of 3. All nine units came back
READY for attempt `750faa8d64e83e6c`, and the human chose **Request Changes** again on the
strength of one new Major (U6 `harnesses` review 07, R-6). Plan steps 81–88 ran. The
developer did not commit.

**The defect: the mirror of the one Phase 8 fixed.** Step 76 reasoned carefully about an
abbreviation sitting **inside** the labelled root-cause sentence, and excluded `etc.` so
that a sentence **ending** in a terminal form could not merge with the labelled sentence
after it. The mirror case was missed — a **permitted** abbreviation in exactly that
position. The two merge, the merged sentence no longer *begins* with `Root cause:`,
`_root_cause_sentence` returns `None`, check 4's labelled rule never fires, and the
**preceding** sentence's own markers carry the answer. An answer whose root-cause claim
cites nothing of its own passed by borrowing its neighbour's citations — the exact
dishonest outcome check 4 exists to prevent, and the exact weakening the `etc.` exclusion
was written to avoid, reintroduced through the permitted forms.

**It could not have caused a fourth refused live run**, because it only loosens the gate.
That is precisely why it had to land before the next run's figures are read as evidence: a
green run would have proved less than it appeared to.

### Step 81 — failing first, through the runtime fixture

Built with `_runtime_gate_input` (`render_markers` + `assemble_governed_answer`), never
`_planted_gate_input`. Each case is run 3's recorded answer with **only** its root-cause
sentence replaced, by `_labelled_sentence_after(<form>)`, so the rest of the prose is real
model output. In every case the sentence **ahead** of the label carries both required
markers and the labelled sentence carries **neither**:

> `The denied advanced imaging lines rest on absence finding [3] and policy citation [4],
> excluding reversals, <FORM> Root cause: HS0007 failed to notify.`

**Pre-fix measurement, taken on this revision before any source change** (a transient
probe, run and removed; `sentences` counts the whole recorded answer, whose merged tail is
the last member):

```
e.g.      sentences=17  root_cause=None  gate_accepts=True
          last sentence tail ...'on [4], excluding reversals, e.g. Root cause: HS0007 failed to notify.'
vs.       sentences=17  root_cause=None  gate_accepts=True
          last sentence tail ...'ion [4], excluding reversals, vs. Root cause: HS0007 failed to notify.'
approx.   sentences=17  root_cause=None  gate_accepts=True
          last sentence tail ...'[4], excluding reversals, approx. Root cause: HS0007 failed to notify.'
```

The three tests assert a refusal, so each **failed before the fix**, and the structural
half of the assertion is what tripped first — the label was swallowed, so there was no
labelled sentence for check 4 to read:

```
FAILED tests/harnesses/test_governed_surface.py::test_a_permitted_abbreviation_before_the_label_cannot_borrow_for_example
FAILED tests/harnesses/test_governed_surface.py::test_a_permitted_abbreviation_before_the_label_cannot_borrow_versus
FAILED tests/harnesses/test_governed_surface.py::test_a_permitted_abbreviation_before_the_label_cannot_borrow_approximately
3 failed, 36 deselected in 1.97s

AssertionError: the label was swallowed by the sentence before it: (… 'The denied advanced
imaging lines rest on absence finding [3] and policy citation [4], excluding reversals,
e.g. Root cause: HS0007 failed to notify.')
```

### Step 82 — the label is never hidden by a merge

`_sentence_boundaries` no longer suppresses a candidate boundary when the text **following**
it begins with `ROOT_CAUSE_LABEL`. Leading `_EMPHASIS_CHARACTERS` are allowed, so
`**Root cause:**` is recognised exactly as `_root_cause_sentence` already recognised it.

**There is still only one reading of the label, and only one boundary routine.** The
recognition moved into `_begins_with_root_cause_label(text)`, and **both** readers call
it — `_root_cause_sentence`, which picks the sentence check 4 reads, and
`_sentence_boundaries`, which must never merge that label away. Phase 8's rule that
`_sentences` and `_sentence_at` share one boundary set is untouched, and no second place
reads the label: `_root_cause_sentence`'s own `lstrip(_EMPHASIS_CHARACTERS).startswith(...)`
was replaced by the shared call, character for character, so its behaviour is unchanged.

**The override strictly tightens.** It can only *add* boundaries, never remove one. The
only shapes it newly splits are ones where a period is immediately followed by the label,
which no honest answer writes mid-sentence (`excluding reversals, e.g. Root cause:` is not
English) — and every shape it splits is one check 4 must read as a labelled sentence
instead of silently skipping.

### Step 83 — `approx.` dropped

It violated the set's own stated inclusion criterion ("forms that essentially never end an
English sentence"): *the cohort is large, approx.* ends one readily. It was also the entry
likeliest to put a permitted abbreviation immediately before the label in live prose. Four
remain — `e.g.`, `i.e.`, `vs.`, `cf.` — and the comment at the site was rewritten so the
criterion and the membership agree, with a paragraph recording that `approx.` was removed
and why, so the next reader does not re-add it. `test_the_permitted_set_states_the_criterion_its_members_satisfy`
asserts the tuple as an **exact** set.

### Step 84 — the whole-token leak closed

The guard rejected only a preceding **alphanumeric or period**, so the hyphen-joined
`foo-vs.` ended in a permitted abbreviation's letters with a hyphen in front and was
suppressed: a token nobody declared became a way to join two sentences. What may precede an
abbreviation is now declared **positively** — the start of the prose, whitespace, or one of
`_ABBREVIATION_OPENERS` (`([{"'` plus the two emphasis characters) — and a hyphen is in
neither list. Asserted in `test_an_abbreviation_is_suppressed_only_as_a_whole_token`, which
also proves the repair is not merely masked by the step-82 override (the leak is asserted
with ordinary prose after the period as well as with the label), that the genuine forms are
still suppressed after an opening delimiter and at the start of the prose, and that the
pre-existing `revs.` case still splits.

### Step 85 — every control, re-asserted rather than assumed

| # | Control | Test | Result |
|---|---|---|---|
| 1 | A **genuine** boundary still splits, and check 4 reads only the labelled sentence | `test_a_genuine_sentence_boundary_still_splits` | **Passed** |
| 2 | The **four step-68 check 4 controls** still refuse, each for its own reason | `test_the_abbreviation_rule_leaves_every_step_68_control_refusing` | **Passed** |
| 3 | No borrowing from a **later** sentence: an abbreviation inside the labelled sentence with both markers after it | `test_an_abbreviation_cannot_borrow_a_later_sentences_citations` | **Passed.** Refused, check 4, `the sentence beginning 'Root cause:' cites no graph finding` |
| 4 | A sentence ending in the **excluded** `etc.` still splits | `test_a_sentence_ending_in_an_excluded_abbreviation_still_splits` | **Passed** |
| 5 | **NEW.** A **permitted** abbreviation ending the sentence immediately **before** the label still refuses when the labelled sentence cites nothing of its own | `test_no_permitted_abbreviation_can_hide_the_label` | **Passed** for every member of `_NON_TERMINAL_ABBREVIATIONS`, not only the three measured shapes, so an entry added later is covered on the day it is added |
| — | One boundary set, both readers | `test_both_sentence_readers_share_one_boundary_set` | **Passed** |
| — | One reading of the label, both readers, on the emphasised form | `test_the_label_override_reads_the_label_through_one_routine` | **Passed.** Also asserts the override is scoped to the label: an abbreviation followed by ordinary prose is still suppressed |
| — | The three step-74 acceptances (`e.g.`, `i.e.`, `vs.` **inside** the labelled sentence) still pass, so the override did not over-reach | `test_every_earlier_boundary_control_still_holds` | **Passed** |

**The always-suppress mutation is still killed, and its killer set was re-measured rather
than inherited.** Applied in memory only, through a session plugin that replaces
`_closes_a_non_terminal_abbreviation` with `lambda …: True` (the source on disk was never
mutated, because another process was running this workspace's suite at the time):
**7 failed, 32 passed.** The killers are `test_a_runtime_shaped_ledger_gives_every_claim_its_own_sentence`,
`test_check_4_still_refuses_every_uncoupled_root_cause`, `test_a_genuine_sentence_boundary_still_splits`,
`test_the_abbreviation_rule_leaves_every_step_68_control_refusing`,
`test_an_abbreviation_cannot_borrow_a_later_sentences_citations`, and this revision's
`test_an_abbreviation_is_suppressed_only_as_a_whole_token` and
`test_every_earlier_boundary_control_still_holds`.

**The membership shifted by two, and the reason is worth recording.** Mutating *both*
`_closes_a_non_terminal_abbreviation` and `_begins_with_root_cause_label` (that is, the
mutation as it behaved before step 82) kills **14**, among them
`test_both_sentence_readers_share_one_boundary_set` and
`test_a_sentence_ending_in_an_excluded_abbreviation_still_splits` — the two that now
survive the single mutation. They survive because **step 82 rescues their boundary
independently**: with the label override in place, the shape `…duplicates, etc. Root cause: …`
splits even when every abbreviation is suppressed. That is the override doing exactly what
it was written to do, and it means `etc.`'s exclusion is no longer the only thing standing
between that shape and a merge. The exclusion stays regardless: it is the defence for every
sentence that does *not* begin with the label.

### Step 86 — where Phase 8 understated, corrected

The comment at the `require_root_cause` site said "no behaviour change is made here". True
of the call site, **misleading about the distribution**, and both gate revisions are now
stated there:

- **Gate revision 1 (step 75) NARROWED the exposure.** An abbreviation inside the labelled
  sentence no longer truncates it, so the three measured shapes (`e.g.`, `i.e.`, `vs.`)
  that were scored as gate catches are now **accepted**: fewer false gate catches than the
  figures of runs 1–3 imply.
- **Gate revision 2 (steps 82 and 83) narrows it in the OTHER direction.** A permitted
  abbreviation ending the sentence before the label no longer merges the two, so an answer
  whose labelled sentence cites nothing of its own is **refused** again instead of passing
  on its neighbour's citations: more gate catches in that one shape, and every one of them
  a **true** catch.

Net: "fewer false catches, no lost true ones", not "unchanged". Anyone comparing the next
live run's gate-catch count with an earlier one is comparing two different gates and should
say which. Still **no new default-suite live call**, and U7's blind spot (its default suite
injects a fake harness) is unchanged and still recorded.

### Step 87 — four traceability repairs

| Repair | What changed | Why that status |
|---|---|---|
| `packaging` rows `NFR9`, `DC-1`, `LC-2`, `SR-1` | `Partial` → **`GAP`** | `Partial` is outside the closed set `OK\|GAP\|ORPHAN\|Deferred\|N/A`, so all four counted as neither met nor gapped. **`NFR9`/`LC-2`:** the install and the documented command are verified from a clean environment on **one** platform (Linux, CPython 3.11 and 3.12); the cross-platform clause of Bolt 1's definition of done is met by `README.md:22` **stating** the limitation, which is honest disclosure and not the verification the clause asks for. **`DC-1`/`SR-1`:** nothing detects real PHI or PII introduced by hand, and all three mechanical options were declined at practices discovery (`Q5 -> D`). None is `Deferred`, because no unit owes any of them |
| `foundations` rows `NFR8.4`, `NFR12.5` | `PARTIAL` → **`GAP`** | **`NFR8.4`** is a conjunction — the documented prerequisite must **name** `bedrock:InvokeModel` and the region **and** claim nothing broader. Measured at this revision: `grep -rn InvokeModel README.md tests meaninggate` returns nothing, and `README.md:20` documents "access to the model in Bedrock". Second conjunct holds, first does not. **`NFR12.5`** needs the **negative** — no write-mode open besides `RunRecordStore._append` — and the scan that would prove it (`test_no_file_write`, five planted controls) iterates the `VERIFICATION` module set only, so `meaninggate/foundations/` lies outside the tree it walks. Re-checked, not inherited. `GAP` not `N/A` for `NFR8.4` because the criterion binds a document this project owns |
| `harnesses`: the check-4 controls were cited by **no** row | Two rows **added** — `AC2.3.4` and `BR5.5`, both `OK`, evidence `tests/harnesses/test_governed_surface.py` | `AC2.3.4`'s only row cited `test_validation.py` (check 51, a planted-fixture check), so the rows understated its coverage: the controls that run through `_runtime_gate_input` — the shape three live failures proved necessary — were cited nowhere. `BR5.5` is the rule check 4 implements, and its row now cites **both** directions: prompt-compliant labelled sentences accepted, and borrowing refused in **both** directions (later sentence, step 77 control 3; preceding sentence, steps 81–85) |
| `ontology` row `BR1.4` | `Deferred` → **`OK`**, target `meaninggate/ontology/traversal.py`, evidence `tests/verification/test_structure.py` | The SQL-construction scan now exists, and the three things `BR1.4` needs were **measured** rather than taken from its description: the scan runs over the package tree by set equality with a planted execute site and a non-vacuity control (`test_sql_sites_lie_only_in_their_roles`); the exclusion is keyed to a **directory glob**, `SQL_SCAN_EXCLUDED_GLOBS = ("meaninggate/ontology/*",)` at `_static_scan.py:337`, as the project rule learned 2026-09-17 requires; and it is non-vacuous with a negative control — all 6 scanned `meaninggate/ontology/` modules are excluded, **4** SPARQL construction sites in `traversal.py` would be flagged without it, and `test_a_single_string_constant_is_not_a_construction_site` (`test_structure.py:686-706`) asserts the same SPARQL f-string is excluded under `meaninggate/ontology/` and **flagged** under `meaninggate/verification/`. The earlier note's "five SPARQL literals" is superseded by the measured four: adjacent literals are one `Constant` under `V28` |

`foundations`' file-level summary line was corrected in the same pass: it read "50 OK, 2
PARTIAL, 1 GAP, 1 N/A", which was wrong twice over — `PARTIAL` is not a valid value, and
the four figures summed to 54 against 52 rows. It now reads the measured 48 OK, 3 GAP, 1
N/A.

**The traceability sensor, run on all four files afterwards.** `invalid_entries` is **empty**
for every one of them, which is what this repair was for. `ontology` and `harnesses` now
**pass outright**. `packaging` and `foundations` still fail, on two counts that are both
stated rather than tidied away: the honest `GAP`s above (4 and 3), and a long
`invalid_targets` list — **every** `OK` row in those two files uses a prose target rather
than a bare workspace-relative file path, which the `code-generation` branch of the sensor
requires. That condition is **pre-existing and untouched here**: this revision changed only
the six repaired rows and one notes line, so those rows are byte-identical to `de95f0d`.
Rewriting 50-odd targets in two other units is not in plan step 87 and is **reported, not
done**.

### Step 88 — the whole default selection, then lint and types

| Step | Result |
|---|---|
| The whole default selection, `.venv/bin/python -m pytest -q` | **748 passed, 6 deselected**, 0 failed, **926.12 s**. 748 = the gate revision's 740 + this revision's **eight** new tests |
| `tests/harnesses/test_governed_surface.py` alone | **39 passed**, 2.23 s (31 + 8) |
| `.venv/bin/ruff check meaninggate tests` | **All checks passed!** |
| `.venv/bin/ruff format --check meaninggate tests` | **184 files already formatted** |
| `.venv/bin/mypy meaninggate` | **no issues found in 93 source files** |
| **Both prompt digests** | **Unchanged, byte-identical.** `CANONICAL_GOVERNED_PROMPT_SHA256` = `2c27f64511cd115ee3fa871a4fb97f3d4b375f14444feca02c65860e76930c18`, `UNGOVERNED_PROMPT_SHA256` = `f116574216fb232c6ab721420c7600f4e0d8c7d3a3c41370f04d2783eeb3dfb7`; `test_canonical_and_ungoverned_prompts_are_unchanged` passed and the two pinned literals appear in **no** diff line. **Nothing was re-pinned** |
| The prompt constants themselves | **Untouched.** No prompt text changed; the only `governed.py` diff lines that name a prompt constant are comments |
| Caches | `__pycache__` removed under `meaninggate/` and `tests/` only, and the `.pytest_cache`, `.ruff_cache` and `.mypy_cache` this pass created. **Nothing under `aidlc/` was deleted** |

**One failure appeared in an earlier run of the selection and was NOT a code defect, and it
is recorded rather than quietly dropped.** `test_default_selection_needs_no_credentials_or_network`
failed with `assert -15 == 0`: its child `pytest` subprocess was killed by **SIGTERM**, which
arrived from this session's own polling commands timing out and signalling the shared process
group — the child died at the same point in its run as the poll that timed out. The selection
was re-run with the suite detached via `setsid` and nothing else changed, and it came back
**748 passed, 0 failed**. The earlier run's other 747 tests had already passed.

### Step 88 — what this revision wrote

| File | Change |
|---|---|
| `meaninggate/harnesses/governed.py` | `_NON_TERMINAL_ABBREVIATIONS` reduced to four with the criterion-and-membership comment rewritten; `_ABBREVIATION_OPENERS` declared; `_closes_a_non_terminal_abbreviation`'s whole-token guard stated positively; `_begins_with_root_cause_label` added as **the** one reading of the label and called by both `_root_cause_sentence` and `_sentence_boundaries`; the two-direction exposure note at the `require_root_cause` site. **No prompt text, no check rewritten, no other behaviour touched** |
| `tests/harnesses/test_governed_surface.py` | `ROOT_CAUSE_LABEL` imported; `_labelled_sentence_after`, the three `LABEL_AFTER_*` shapes, `LABELLED_SENTENCE_CITES_NO_FINDING`, `_assert_the_label_was_not_swallowed`, and the **eight** new tests. Every earlier test is unchanged |
| `<record>/construction/packaging/code-generation/traceability.json` | four statuses, with the reason on each row |
| `<record>/construction/foundations/code-generation/traceability.json` | two statuses and the summary line, with the reason on each row |
| `<record>/construction/harnesses/code-generation/traceability.json` | two rows added |
| `<record>/construction/ontology/code-generation/traceability.json` | `BR1.4` discharged, with the three measurements |

`source-manifest.json` is **unchanged**: both source paths are already among its 93 writes
and no new path was written.

**HARD STOP — "COMMIT — human (gate revision 2)".** The developer did not commit, and ran no
`git add`, `git stash` or branch operation. The only `git` writes in this pass were two
`git checkout --` calls that discarded this session's own first attempt at the two
`traceability.json` files, after it reformatted them wholesale instead of editing the six
rows in place.

**What the next live run should know.** The ladder is untouched at 3 of 3, so **the next live
run is still the last the bound allows.** Every accepted shape from the gate revision still
passes — run 3's recorded answer, bolded figures, a root-cause sentence ending in a figure,
and `e.g.`, `i.e.` or `vs.` **inside** that sentence. What is newly refused is only the
borrowing shape, in both directions. The one known gap stays deliberately open: a marker
separated from its figure by **two or more** whitespace characters is refused. The
gate-catch figures of runs 1–3 were produced by a different gate than the next run will
use; step 86's comment says so at the site.

## Gate revision 3 (Request Changes, 2026-10-07)

**Not a loop-back.** The Build-and-Test ladder stays at 3 of 3. All nine units came back
READY for attempt `df7e63cba03b9966`, and the human chose **Request Changes** on three new
Majors, every one reproduced independently before this pass began. Plan steps 89–97 ran.
The developer did not commit.

**This check has now been repaired three times, and each repair was reasoned in one
direction and broke another.** Phase 8 fixed a truncation false rejection and opened
borrowing-from-the-sentence-before. Phase 9 closed that and, in the same commit, dropped
`approx.` from the permitted set — which reintroduced the false-rejection class for that
one form, for no benefit, and left borrowing-from-the-sentence-after untouched. So the
countermeasure in this revision is not more care: **every shape was measured at `4ebf68e`
and at this revision before the change was kept** (plan step 95), on `/tmp` copies of both
commits exported with `git archive`, through the runtime fixture
(`_runtime_gate_input` = `render_markers` + `assemble_governed_answer`, the two functions
`GovernedToolHarness._run_governed` itself calls). The workspace source was never mutated
for a measurement, because another process may be running this suite.

### Every shape, in both directions

`A` = accepted, `R` = refused by check 4. The refusal detail is always
`the sentence beginning 'Root cause:' cites no graph finding` unless noted. Each shape is
run 3's recorded answer with **only** the quoted sentence substituted, so the rest of the
prose is real model output.

| # | Shape (the substituted sentence) | `de95f0d` | `4ebf68e` | **this revision** | Verdict |
|---|---|---|---|---|---|
| R-9 | `Root cause: HS0007 under-notified, approx. Advanced imaging lines were denied [3] [4].` | A | **R** | **A** | **FIXED.** The only one of the three findings that could refuse a fourth live run |
| R-10a | `…[3] and policy citation [4], excluding reversals, e.g. "Root cause: HS0007 failed to notify."` | A | A | **R** | **FIXED.** Quoted label |
| R-10b | `…excluding reversals, e.g. (Root cause: HS0007 failed to notify.)` | A | A | **R** | **FIXED.** Bracketed label |
| R-10c | `…excluding reversals. root cause: HS0007 failed to notify.` | A | A | **R** | **FIXED.** Lowercase label, no abbreviation involved |
| R-10d | `…excluding reversals, e.g. root cause: HS0007 failed to notify.` | A | A | **R** | **FIXED.** Lowercase label behind an abbreviation: needs the case fold *and* the step-82 override |
| R-11 | `Root cause: HS0007 failed to notify, e.g. The lines rest on absence finding [3] and policy citation [4].` | A | A | **A** | **NOT CLOSED, recorded.** See "Step 92" below: the only available remedy refuses all three step-75 acceptances |
| R-11′ | the same shape with the **excluded** `etc.` in place of `e.g.` | R | R | **R** | Control 4's new subject. With `etc.` monkeypatched **into** the set it becomes **A** at every revision, which is what proves the exclusion |
| R-11″ | the same shape with `approx.` in place of `e.g.` | A | **R** | **A** | **THE COST OF STEP 89, STATED.** Restoring `approx.` re-opens this one instance of the already-open R-11 class. It is not a new class and it cannot refuse a run |
| step 75 ① | `Root cause: HS0007, e.g. the advanced imaging notification cohort, failed to notify [3] [4].` | A | A | **A** | Unchanged. The shapes whose refusal caused live failure 3 |
| step 75 ② | `Root cause: the notification cohort, i.e. advanced imaging, was denied [3] [4].` | A | A | **A** | Unchanged |
| step 75 ③ | `Root cause: HS0007 vs. the payor contract's prior-notification duty [3] [4].` | A | A | **A** | Unchanged |
| control 5 | `…excluding reversals, <FORM> Root cause: HS0007 failed to notify.` for every permitted `<FORM>` | A | R | **R** | Unchanged for `e.g.`, `i.e.`, `vs.`, `cf.`, and now asserted for `approx.` too |
| control 4 (former) | `…[3] and policy citation [4], excluding reversals, duplicates, etc. Root cause: HS0007 failed to notify.` | R (A with `etc.` patched in) | R (**R even with `etc.` patched in**) | **R (R with `etc.` patched in)** | The measurement behind step 93: the label override rescues this boundary, so the control stopped exercising its property at `4ebf68e` |
| baseline | run 3's own recorded answer, unmodified | A | A | **A** | Unchanged by all three revisions |

### Step 89 — `approx.` restored, failing-first

Written as a refusal-to-acceptance: the shape above was measured **refused at `4ebf68e`**
and **accepted at `de95f0d`** before the entry went back, and
`test_check_4_reads_a_root_cause_sentence_containing_approximately` failed on the
unmodified work tree for exactly that reason. The set returns to **five** —
`e.g.`, `i.e.`, `vs.`, `cf.`, `approx.`

**The control the plan asked for:** the test asserts `_root_cause_sentence` returns the
**whole** labelled sentence, `[3] [4]` included. Without it the acceptance could come from
the labelled rule never firing at all, which is precisely how R-10 and R-11 pass.

**The comment at the site now says why the entry is safe and what it costs.** Safe because
`_begins_with_root_cause_label`'s override closes borrowing-from-**before** for *every*
member — measured over all five, `cf.` included — so Phase 9's stated reason for the
removal was already satisfied and the removal bought nothing. The cost is R-11″ above, and
it is written at the site rather than left to be discovered: **every** permitted member can
end the labelled sentence and borrow the following sentence's markers, and `approx.` can
again. The inclusion criterion is restated honestly as a result: it is "forms whose closing
period must not truncate the sentence it sits inside", not "forms that never end a
sentence". The wider criterion bites only on the two excluded terminal forms, and on one
side only.

### Steps 90 and 91 — the two readings of the label now agree

| Step | Change | Why |
|---|---|---|
| 90 | `_begins_with_root_cause_label` strips **`_ABBREVIATION_OPENERS`**, not `_EMPHASIS_CHARACTERS` | The suppression accepts `([{"'` plus the two emphasis characters in front of an abbreviation; the label reader saw through only the emphasis characters. A quoted or bracketed label was therefore invisible to the one reader that has to see it. The emphasis characters are **inside** the openers set, so nothing the old reading recognised is lost, and reading the **one** set is the same no-drift rule steps 75 and 82 follow |
| 91 | the comparison folds case, as `ungoverned._root_cause_statement` has always folded it | A lowercase `root cause:` was read by the ungoverned harness (`ungoverned.py:415`) and invisible to this gate at every revision. Two harnesses disagreeing about one label is a defect in its own right. **The written form is untouched** — `ROOT_CAUSE_LABEL` and `CAUSAL_CLAIM_CITATION_CLAUSE` are byte-identical — so neither prompt digest moves |

Both changes **strictly tighten**: they can only add boundaries and make the labelled rule
fire where it previously did not. Measured: no accepted shape became refused.

`test_an_opening_delimiter_cannot_hide_the_label` carries a **no-drift assertion over the
set itself** rather than over the two measured shapes — for every character of
`_ABBREVIATION_OPENERS`, the label reader sees through it — so an opener added to one
reading is covered by the other on the day it is added.
`test_the_label_is_matched_as_the_ungoverned_harness_matches_it` pins the ungoverned
reading by **behaviour** (it calls `_root_cause_statement`) rather than by inspection, and
asserts the fold does not widen into "the label anywhere": a mention further into a
sentence is still not the labelled sentence.

### Step 92 — R-11 could NOT be done as written, and the measurement says why

The step allows one mechanism: "bound the labelled sentence at its first suppressed
boundary rather than extend it", conditional on **showing the three step-75 acceptances
still pass**. That condition cannot be met, and the proof is a measurement rather than an
argument. Implemented on a `/tmp` copy of `4ebf68e` and run against the runtime fixture:

```
S6-borrow-after-permitted (R-11):  REFUSE   <- the bound does close it
S9-accept-e.g.                     REFUSE   <- and takes this with it
S10-accept-i.e.                    REFUSE
S11-accept-vs.                     REFUSE
S1-approx-inside (step 89)         REFUSE   <- with `approx.` restored, step 89 is undone too
```

**Because the two shapes are structurally identical.** In R-11 *and* in all three
acceptances the required markers lie beyond a suppressed boundary; the only thing that
separates them is whether the word after the abbreviation opens a new sentence, which is a
lexical judgement. Taking that judgement — splitting on a capitalised following word — would
refuse ordinary continuations a model writes readily (`vs. HS0009`, `e.g. Northstar
Health`, `i.e. Advanced Imaging`), which is a **new false-rejection class**: the direction
that has already refused three live runs, and the one the plan calls the worst outcome
available here.

So the trade is taken deliberately in that direction and **made visible instead of closed**:

- `test_the_labelled_sentence_can_still_borrow_the_sentence_after_it` asserts the shape is
  accepted, and carries the measurement as executable assertions — it applies the rejected
  bound to each of the four acceptances and asserts each one loses every marker, while the
  whole sentence the gate actually reads carries `[3]` and `[4]`. A later reader cannot
  conclude the remedy was never considered.
- The comment above `_NON_TERMINAL_ABBREVIATIONS` **used to claim this was prevented** by
  excluding the terminal forms. It prevents it for those forms only. The claim is corrected
  at the site, and `_root_cause_sentence` carries the measurement.
- It cannot refuse a live run. It costs evidence quality: a non-citing causal claim can pass
  by absorbing the following sentence.

### Step 93 — control 4 gets its property back

**The defect in the control.** Its subject put `etc.` *ahead* of the labelled sentence, and
gate revision 2's label override forces that boundary whatever the permitted set holds. So
at `4ebf68e` the control passed with `etc.` monkeypatched **in** — where the same experiment
at `de95f0d` accepted the prose. It read as coverage of the exclusion while testing nothing
about it.

**The new subject is a shape the override does not rescue:** the excluded form ends the
**labelled** sentence and the markers sit in the sentence after it, so the exclusion is the
only thing keeping them apart.

| Reading | Result |
|---|---|
| As shipped (`etc.` excluded) | **Refused**, check 4, labelled sentence cites no graph finding |
| `etc.` monkeypatched into `_NON_TERMINAL_ABBREVIATIONS` | **Accepted** — the refusal goes away, which is what proves the property |

The patch is narrow (`_closes_a_non_terminal_abbreviation` reads the tuple at call time) and
it is undone inside its own `pytest.MonkeyPatch.context()` when the step-94 re-assertion
test calls this control, so no later assertion in that test describes a tuple this module
does not ship. The **former** subject is kept and demoted into
`test_the_former_control_4_subject_is_rescued_by_the_label_override`, which pins the reason
it stopped proving the exclusion, so the two are not confused again.

### Step 94 — every existing control, re-RUN rather than assumed

| # | Control | Test | Result |
|---|---|---|---|
| 1 | A genuine boundary still splits; check 4 reads only the labelled sentence | `test_a_genuine_sentence_boundary_still_splits` | **Passed** |
| 2 | The four step-68 check 4 controls still refuse, each for its own reason | `test_the_abbreviation_rule_leaves_every_step_68_control_refusing` | **Passed** |
| 3 | No borrowing from a **later** sentence (abbreviation inside the labelled sentence, markers after it) | `test_an_abbreviation_cannot_borrow_a_later_sentences_citations` | **Passed** |
| 4 | The **excluded** `etc.` still splits — new subject, proved by flipping the exclusion | `test_a_sentence_ending_in_an_excluded_abbreviation_still_splits` | **Passed** |
| 5 | A permitted form before the label cannot hide it, over **every** member of the restored five | `test_no_permitted_abbreviation_can_hide_the_label` | **Passed**, `approx.` included |
| — | One boundary set, both readers | `test_both_sentence_readers_share_one_boundary_set` | **Passed**, with step 89's shape added to its corpus |
| — | One reading of the label, both readers | `test_the_label_override_reads_the_label_through_one_routine` | **Passed** |
| — | The whole-token guard (`foo-vs.`, `revs.`) | `test_an_abbreviation_is_suppressed_only_as_a_whole_token` | **Passed** |
| — | The exact permitted set | `test_the_permitted_set_states_the_criterion_its_members_satisfy` | **Passed**, now asserting five |
| — | The three step-75 acceptances, step 89's fourth, and run 3's recorded answer | `test_every_earlier_boundary_control_still_holds` | **Passed** |

**Failing-first, all three repairs at once.** The revised test module run against
`4ebf68e`'s `governed.py` on a `/tmp` copy: **7 failed, 37 passed** —
`…containing_approximately`, `…cannot_borrow_approximately`,
`…permitted_set_states_the_criterion…`, `…opening_delimiter_cannot_hide_the_label`,
`…matched_as_the_ungoverned_harness_matches_it`,
`…can_still_borrow_the_sentence_after_it` and `…every_earlier_boundary_control_still_holds`.

**Each repair is killed by its own test, measured one mutation at a time** (in `/tmp`
copies of this revision, one line reverted each):

| Mutation | Killed by | Count |
|---|---|---|
| `approx.` removed from the set | `…containing_approximately`, `…cannot_borrow_approximately`, `…permitted_set_states…`, `…can_still_borrow_the_sentence_after_it`, `…every_earlier_boundary_control…` | 5 failed, 39 passed |
| the strip reverted to `_EMPHASIS_CHARACTERS` | `test_an_opening_delimiter_cannot_hide_the_label` | 1 failed, 43 passed |
| the case fold reverted | `test_the_label_is_matched_as_the_ungoverned_harness_matches_it` | 1 failed, 43 passed |

### Step 96 — the two carried items

| Item | What changed |
|---|---|
| The two duplicate traceability ids | `<record>/construction/harnesses/code-generation/traceability.json` had the **only** duplicate ids in its 118 rows: gate revision 2 added a *second* `AC2.3.4` row and a *second* `BR5.5` row instead of extending the existing ones. Each pair is now **one row** carrying both evidence modules (`tests/harnesses/test_validation.py, tests/harnesses/test_governed_surface.py` — the comma-separated form already used in four other units' files), with the merged notes and this revision's new controls named. **116 rows, 116 upstream ids, every upstream id covered, no duplicates** |
| The `require_root_cause` comment's conclusion | It claimed "fewer false catches, **no lost true ones**". The `approx.` removal falsified the second half: it ADDED a false catch. Replaced rather than extended: gate revision 3 moves the exposure in **both** directions — step 89 removes the false catch step 83 added, steps 90 and 91 add **true** catches in three more shapes, and one shape (R-11) is knowingly not caught. The honest net is now "fewer false catches than runs 1–3 imply, more true ones, and one borrowing shape left open on purpose" |

### Step 97 — the whole default selection, then lint and types, in the real work tree

| Step | Result |
|---|---|
| The whole default selection, `.venv/bin/python -m pytest -q`, run **in the work tree** (detached with `setsid`) | **753 passed, 6 deselected**, 0 failed, **954.27 s**. 753 = gate revision 2's 748 + this revision's **five** new tests |
| `tests/harnesses/test_governed_surface.py` alone | **44 passed**, 2.16 s (39 + 5) |
| `.venv/bin/ruff check meaninggate tests` | **All checks passed!** |
| `.venv/bin/ruff format --check meaninggate tests` | **184 files already formatted** |
| `.venv/bin/mypy meaninggate` | **no issues found in 93 source files** |
| **Both prompt digests** | **Unchanged, byte-identical.** `CANONICAL_GOVERNED_PROMPT_SHA256` = `2c27f64511cd115ee3fa871a4fb97f3d4b375f14444feca02c65860e76930c18`, `UNGOVERNED_PROMPT_SHA256` = `f116574216fb232c6ab721420c7600f4e0d8c7d3a3c41370f04d2783eeb3dfb7`. `test_canonical_and_ungoverned_prompts_are_unchanged` passed, and **no diff line in this revision names either literal**. Nothing was re-pinned |
| The prompt constants themselves | **Untouched.** Step 91 folds only the comparison; `ROOT_CAUSE_LABEL` and every prompt clause are byte-identical |
| No new default-suite live call | **Confirmed.** Every new test runs through the runtime fixture against the recorded ledger; no credentials, no model access, no spend |
| Caches | `__pycache__` removed under `meaninggate/` and `tests/` only, plus the `.pytest_cache`, `.ruff_cache` and `.mypy_cache` this pass created. **Nothing under `aidlc/` was deleted.** The `/tmp` measurement copies were removed |

### What this revision wrote

| File | Change |
|---|---|
| `meaninggate/harnesses/governed.py` | `approx.` restored to `_NON_TERMINAL_ABBREVIATIONS` (five), with the criterion-and-cost comment rewritten in both directions; `_FOLDED_ROOT_CAUSE_LABEL` declared; `_begins_with_root_cause_label` strips `_ABBREVIATION_OPENERS` and folds case; the R-11 measurement recorded on `_root_cause_sentence`; the `require_root_cause` net corrected. **No prompt text, no check rewritten, no control flow touched** |
| `tests/harnesses/test_governed_surface.py` | `ROOT_CAUSE_WITH_APPROXIMATELY`, `ROOT_CAUSE_BEFORE_AN_EXCLUDED_ABBREVIATION`, `LABELLED_SENTENCE_BORROWING_THE_NEXT`; `_labelled_sentence_after` gained `label` and `closing`; **five** new tests; control 4's subject replaced; the permitted-set, `approx.`-borrowing and step-94 tests updated. No earlier assertion was weakened |
| `<record>/construction/harnesses/code-generation/traceability.json` | the two duplicate id pairs merged into one row each |

`source-manifest.json` is **unchanged**: both source paths are already among its writes and
no new path was written.

**HARD STOP — "COMMIT — human (gate revision 3)".** The developer did not commit, and ran
no `git add`, `git stash` or branch operation.

**What the next live run should know.** The ladder is untouched at 3 of 3, so the next live
run is still the last the bound allows. Every acceptance from every earlier revision still
passes, and step 89 restores one that `4ebf68e` had started refusing — so the shape most
likely to refuse a fourth run is gone. What is newly refused is only a labelled sentence
that cites nothing of its own behind a quoted, bracketed or lowercase label. Two gaps stay
deliberately open and are now stated at their sites: a marker separated from its figure by
**two or more** whitespace characters is refused, and a labelled sentence can still absorb
the **following** sentence's markers through any permitted abbreviation (R-11).

## Gate revision 4 (Request Changes, 2026-10-07)

**Not a loop-back.** The Build-and-Test ladder stays at 3 of 3. All nine units came back
READY for attempt `efc0773997a20c7d`, and the human chose **Request Changes** on two new
Majors, both reproduced independently before this pass began. Plan steps 98–106 ran. The
developer did not commit.

### The rule, once and plainly

**A labelled sentence whose label is immediately followed by the closing counterpart of
the delimiter that opened it, and which carries no marker at all, is a *mention* of the
label rather than a causal claim. It leaves the labelled set. Every labelled sentence that
remains must carry both a graph-finding and a policy-citation marker, and an answer whose
labelled sentences are *all* mentions is refused for stating no cited cause.**

That is the whole of steps 99–101. Nothing lexical is read: only the delimiter pairing and
whether the sentence carries a marker.

**Why the SET and not the quantifier.** This is the fourth revision of one check and the
fourth time a repair was reasoned in one direction and broke another. Gate revision 3's
steps 90 and 91 widened *what counts as labelled* — the opener strip and the case fold —
which also widened *what the first-match reader can capture*. The two consequences pull
opposite ways:

- **R-14** wants a later compliant labelled sentence to be **reachable**, which argues for
  "**any** labelled sentence cites".
- **R-15** wants a later non-citing labelled sentence to be **caught**, which argues for
  "**every** labelled sentence cites".

Under a first-match reader no quantifier serves both. With mentions out of the set,
"every labelled sentence cites" serves both, which is why the fix is structural.

### Step 98 — failing-first, through the runtime fixture

Written before any source change, against the unmodified work tree at `04005ba`, through
`_runtime_gate_input` (= `render_markers` + `assemble_governed_answer`, the two functions
`GovernedToolHarness._run_governed` itself calls) and never `_planted_gate_input`:

```
FFF                                                                      [100%]
=================================== FAILURES ===================================
E   GovernedAnswerRejected: V1 check 4 failed: the sentence beginning 'Root cause:' cites no graph finding
E   GovernedAnswerRejected: V1 check 4 failed: the sentence beginning 'Root cause:' cites no graph finding
E   Failed: DID NOT RAISE GovernedAnswerRejected
=========================== short test summary info ============================
FAILED test_a_quoted_mention_does_not_shield_the_claim_behind_it
FAILED test_a_bracketed_mention_does_not_shield_the_claim_behind_it
FAILED test_a_later_labelled_sentence_citing_nothing_is_still_refused
3 failed, 44 deselected in 1.84s
```

The first two are R-14 asserting **acceptance** and refused; the third is R-15 asserting
**refusal** and accepted. The two R-14 tests were then generalised into the parameterised
families step 102 asks for, which is why the final module has sixteen new cases rather
than three.

### Every shape, in both directions

`A` = accepted, `R` = refused by check 4. Measured on `/tmp` copies — `git archive 04005ba`
for the baseline and a `tar` export of the revision — through the runtime fixture against
the real governed components. The workspace source was never mutated for a measurement,
because another process was in fact running this suite at the time. Each shape is run 3's
recorded answer with **only** the quoted sentence(s) substituted.

| # | Shape (the substituted sentence) | `04005ba` | **this revision** | Verdict |
|---|---|---|---|---|
| R-14 ×7 | `<O>Root cause:<C> is the required opener. Root cause: HS0007 failed to notify [3] [4].` for **every** opener `<O>` in `([{"'*` ` | **R** | **A** | **FIXED.** The finding named `"` and `(`; all seven delimiters were refused. A mention shielded the compliant claim behind it |
| R-15 | `root cause: HS0007 failed to notify [3] [4]. Root cause: the cohort was denied.` | **A** | **R** | **FIXED.** The second labelled sentence was never examined. The refusal now names it |
| R-16 ×7 | `<O>Root cause:<C> HS0007 failed to notify [3] [4].` — the label **delimited as a heading**, cause and markers in the same sentence | A | **A** | **UNCHANGED, and this is why the rule has two halves.** The delimiter half alone would class these as mentions and refuse them |
| R-16′ | `**Root cause:** HS0007 failed to notify [3] [4].` — the bolded heading the model actually writes | A | **A** | Unchanged. Run 3's own model bolded five headings (`**Rate:**`, `**Scope:**`, `**Supporting evidence:**`) |
| R-17 | `"Root cause:" is the required opener.` as the **only** labelled sentence | R | **R** | Unchanged outcome. Refused by check 4's **structural** rule, before the labelled rule is reached |
| R-17′ | the same with the sentence ahead co-citing `[3] [4]`, so the structural rule passes | R | **R** | **Step 101.** Detail changes to `every sentence beginning 'Root cause:' only mentions the label, so the answer states no cited cause`. Without step 101 this would pass vacuously on an empty set |
| R-20 | `"Root cause:" the cohort was denied.` as the only labelled sentence, structural rule satisfied | R | **R** | Unchanged outcome, same step-101 detail |
| **R-21** | `"Root cause:" the cohort was denied. Root cause: HS0007 failed to notify [3] [4].` | R | **A** | **THE COST OF STEP 99, STATED.** A real causal claim citing nothing is excused as a mention **while a compliant labelled claim is also present**. Structurally identical to R-14; only a lexical judgement separates them. Pinned by `test_a_delimited_labelled_sentence_citing_nothing_is_excused_as_a_mention`, which also asserts the bound: remove the compliant claim and it is refused again |
| R-18 | two genuine labelled claims, **both** citing `[3] [4]` | A | **A** | Control 6. A first-match reader passes it too, which is why control 3 is its pair |
| R-19 | one genuine labelled claim citing `[3] [4]` | A | **A** | Control 4, the ordinary compliant answer |
| R-11 | `Root cause: HS0007 failed to notify, e.g. The lines rest on absence finding [3] and policy citation [4].` | A | **A** | **NOT ATTEMPTED, by instruction, and unchanged in both directions** |
| R-11′ | the same with the **excluded** `etc.` | R | **R** | Control 4's subject. Detail now names the sentence |
| step 75 ① | `Root cause: HS0007, e.g. the advanced imaging notification cohort, failed to notify [3] [4].` | A | **A** | Unchanged. The shape whose refusal caused live failure 3 |
| step 75 ② | `Root cause: the notification cohort, i.e. advanced imaging, was denied [3] [4].` | A | **A** | Unchanged |
| step 75 ③ | `Root cause: HS0007 vs. the payor contract's prior-notification duty [3] [4].` | A | **A** | Unchanged |
| step 89 | `Root cause: HS0007 under-notified, approx. Advanced imaging lines were denied [3] [4].` | A | **A** | Unchanged |
| control 5 ×5 | `…excluding reversals, <FORM> Root cause: HS0007 failed to notify.` for every permitted `<FORM>` | R | **R** | Unchanged. Detail now names the sentence |
| step 90 ×2 | the quoted and bracketed label behind `e.g.` | R | **R** | Unchanged. Detail now names the sentence |
| step 91 ×2 | the lowercase label, after a boundary and behind `e.g.` | R | **R** | Unchanged. Detail now names the sentence |
| control 1 | `First sentence. Root cause: HS0007 failed to notify [3] [4].` | A | **A** | Unchanged |
| control 3 | a permitted form inside the labelled sentence, markers in a later sentence | R | **R** | Unchanged. Detail now names the sentence |
| control 4 (former) | the excluded `etc.` ahead of the label | R | **R** | Unchanged. Detail now names the sentence |
| baseline | run 3's own recorded answer, unmodified | A | **A** | Unchanged by all four revisions |

**Exactly eight outcome flips, and every one of them intended:** the seven R-14 delimiters
R→A, and R-15 A→R. **One unintended-direction change was found by this step and is
reported rather than left for review: R-21, R→A.** It is the second half of the mention
rule paying for itself — the half that keeps R-16's eight heading shapes accepted — and it
is bounded by step 101. Thirteen refusals changed their **detail** only (the message now
names the offending sentence, which step 100 requires); the prefix
`the sentence beginning 'Root cause:'` is unchanged, which is what keeps step 68's
control 4 (`"Root cause:" in detail`) exercising its property.

### Steps 99–101 — what changed in the source

| Step | Change | Why |
|---|---|---|
| 99 | `_ASYMMETRIC_DELIMITER_PAIRS` and `_ABBREVIATION_OPENER_CLOSERS`; `_mentions_the_root_cause_label_without_claiming` | The closer map is a **dict comprehension keyed over `_ABBREVIATION_OPENERS` itself**, symmetric by default, so the opener set stays the single source of *which* characters open and an opener added there gets a counterpart on the same day. Only the three bracket **pairs** are declared, because nothing in the standard library derives `)` from `(` — `unicodedata` exposes no mirroring property. `test_every_opener_has_a_closing_counterpart` asserts the key set *is* the opener set, that no declared pair names a non-opener, and that the two parameter families partition the set |
| 100 | `_root_cause_claim_sentences`; check 4 iterates it; both refusals name the sentence | A first match cannot serve both directions. `_root_cause_sentence` is **unchanged** and stays mention-agnostic, so every boundary-set and label-reader control keeps asserting about the boundary set alone; it now answers the one question that is still single-valued — is there a labelled sentence *at all* — which is what step 101's branch needs |
| 101 | the mentions-only refusal, placed before the per-claim loop | The exclusion must not empty the set into a vacuous pass. Measured: R-17′ and R-20 are refused with this detail, and `test_a_mention_with_no_claim_behind_it_is_still_refused` arranges the prose so the structural rule passes and the labelled rule is the only thing that can refuse it |
| — | the `require_root_cause` net comment | Extended, not replaced: revision 4's false-catch half was **created** by revision 3, mentions are no longer caught, the set reader adds true catches wherever they sit, and **two** shapes are now open on purpose (R-11 and the R-21 excusal) |

**Why `*` and the backtick are in the mention set rather than excluded.** The first design
considered restricting the rule to the quotation and bracket openers, to protect
`**Root cause:** <cause> [3] [4].` The second half of the rule protects it instead, for
every delimiter, and that is strictly better: it keeps all eight R-16 shapes accepted
*and* lets step 102 parameterise over the whole opener set as written. No delimiter needed
a special case.

### Step 102 — six controls, each its own test

The two parameter families together are exactly `_ABBREVIATION_OPENERS`, asserted rather
than assumed. **Symmetric**: `"`, `'`, `*`, `` ` ``. **Asymmetric**: `(`/`)`, `[`/`]`,
`{`/`}`.

| # | Control | Test | Result |
|---|---|---|---|
| 1 | R-14's first shape over **every symmetric** delimiter | `test_a_mention_behind_a_symmetric_delimiter_never_shields_the_claim` | **Passed**, 4 cases |
| 2 | R-14's second shape over **every asymmetric** pair | `test_a_mention_behind_an_asymmetric_delimiter_never_shields_the_claim` | **Passed**, 3 cases |
| 3 | R-15 refuses, and the message **names** the offending sentence | `test_a_later_labelled_sentence_citing_nothing_is_still_refused` | **Passed** |
| 4 | one genuine labelled claim that cites still accepts | `test_a_single_genuine_labelled_claim_that_cites_is_still_accepted` | **Passed** |
| 5 | a mention with no claim behind it refuses (step 101) | `test_a_mention_with_no_claim_behind_it_is_still_refused` | **Passed** |
| 6 | a **second** genuine labelled claim that also cites accepts | `test_a_second_genuine_labelled_claim_that_cites_is_also_accepted` | **Passed** |

Each of 1 and 2 asserts the structural half too — the mention **is** still read as a
labelled sentence by the mention-agnostic reader, which is why it shielded the claim at
`04005ba`, and is **not** in the set check 4 reads. Without that, an acceptance could come
from the delimiter never reaching the label reader at all. Control 6 carries the other
half on its own prose: strip the markers off the **second** claim and the answer is
refused, naming that claim — so the acceptance cannot be satisfied by a reader that stops
at the first. Three further tests round the set out:
`test_the_two_measured_r14_shapes_are_members_of_those_two_families` pins the human's two
quoted strings against the general families,
`test_a_delimited_label_followed_by_its_cause_is_a_claim` pins R-16's eight shapes, and
`test_every_gate_revision_4_control_still_holds` re-runs all of them plus the earlier
revisions' aggregator in one place.

### Step 103 — every existing control re-asserted, by name

| Control | Test | Result |
|---|---|---|
| The three step-75 acceptances | `…containing_for_example`, `…containing_that_is`, `…containing_versus` | **Passed** |
| Step 89's `approx.` acceptance | `…containing_approximately` | **Passed** |
| The four step-68 controls | `test_check_4_still_refuses_every_uncoupled_root_cause`, re-run by `…leaves_every_step_68_control_refusing` | **Passed** |
| Control 1 | `test_a_genuine_sentence_boundary_still_splits` | **Passed** |
| Control 3 | `test_an_abbreviation_cannot_borrow_a_later_sentences_citations` | **Passed** |
| Control 4 (and its flip) | `test_a_sentence_ending_in_an_excluded_abbreviation_still_splits` | **Passed** |
| Control 5, over all five members | `test_no_permitted_abbreviation_can_hide_the_label` | **Passed** |
| One boundary set, both readers | `test_both_sentence_readers_share_one_boundary_set` | **Passed** |
| The label-override routine | `test_the_label_override_reads_the_label_through_one_routine` | **Passed** — `**Root cause:** none.` is still read as the labelled sentence by `_root_cause_sentence`, because that function was left mention-agnostic |
| The whole-token guard | `test_an_abbreviation_is_suppressed_only_as_a_whole_token` | **Passed** |
| The opener test | `test_an_opening_delimiter_cannot_hide_the_label` | **Passed** |
| The case test | `test_the_label_is_matched_as_the_ungoverned_harness_matches_it` | **Passed** |
| The R-11 record | `test_the_labelled_sentence_can_still_borrow_the_sentence_after_it` | **Passed**, unchanged in both directions |
| Run 3's recorded answer | `test_the_recorded_live_answers_pass_the_whole_gate` | **Passed** |

Run and listed individually (18 node ids, 18 `PASSED`), not inferred from the module total.

### Step 105 — the two carried Minors

**The step-94 aggregator now re-runs gate revision 3's own tests.** It re-ran five controls
from revisions 1 and 2 and none of the five revision 3 added, so the revision that wrote it
was the one revision it did not cover. Added:
`…containing_approximately`, `test_an_opening_delimiter_cannot_hide_the_label`,
`test_the_label_is_matched_as_the_ungoverned_harness_matches_it`,
`test_the_labelled_sentence_can_still_borrow_the_sentence_after_it`, and
`test_the_former_control_4_subject_is_rescued_by_the_label_override` inside its own
`pytest.MonkeyPatch.context()`, with the permitted set re-asserted after it so no later
assertion describes a tuple this module does not ship.

**The opener-strip margin: 1 killer → 9.** Measured one mutation at a time on `/tmp`
copies, one line reverted each, counting **distinct killer tests**:

| Mutation | Distinct killers | Note |
|---|---|---|
| Step 90's strip reverted to `_EMPHASIS_CHARACTERS` | **9** (12 failing cases) | Was **1** at gate revision 3. Now also killed by both R-14 families, the mention-only control, the R-21 pin, the R-16 pin, the counterpart test and both aggregators |
| Gate revision 2's label override removed | 10 | The comparison figure the Minor cites |
| Gate revision 3's case fold reverted | 26 | |
| `approx.` removed from the permitted set | 6 | |
| **Step 99's mention rule removed** | 5 | |
| **Step 99's "carries no marker" half removed** | 3 | `…followed_by_its_cause_is_a_claim`, `…closing_counterpart`, the aggregator |
| **Step 99's asymmetric pairing emptied** | 3 | |
| **Step 100's set reader reduced to a first match** | 3 | R-15, control 6's second half, the aggregator |
| **Step 101's mentions-only branch removed** | 3 | |
| **Step 100's refusal no longer names the sentence** | 12 | |

Every one of the five source changes is killed by its own tests, and the thinnest margin in
the revision is three distinct tests.

### Step 106 — the whole default selection, then lint and types, in the real work tree

| Step | Result |
|---|---|
| `.venv/bin/python -m pytest -q` in the **work tree** (detached with `setsid`) | **769 passed, 6 deselected**, 0 failed. 769 = gate revision 3's 753 + this revision's **16** new cases |
| `tests/harnesses/test_governed_surface.py` alone | **60 passed** (44 + 16) |
| `.venv/bin/ruff check meaninggate tests` | **All checks passed!** |
| `.venv/bin/ruff format --check meaninggate tests` | **184 files already formatted** |
| `.venv/bin/mypy meaninggate` | **no issues found in 93 source files** |
| **Both prompt digests** | **Unchanged, byte-identical.** `CANONICAL_GOVERNED_PROMPT_SHA256` = `2c27f64511cd115ee3fa871a4fb97f3d4b375f14444feca02c65860e76930c18`, `UNGOVERNED_PROMPT_SHA256` = `f116574216fb232c6ab721420c7600f4e0d8c7d3a3c41370f04d2783eeb3dfb7`. `test_canonical_and_ungoverned_prompts_are_unchanged` passed, and **no diff line in this revision names either literal**. Nothing was re-pinned |
| `ROOT_CAUSE_LABEL`'s written form | **Unchanged.** `question.py:36` is `ROOT_CAUSE_LABEL = "Root cause:"` and `git diff` on `question.py` is **empty**. Steps 99–101 read the folded comparison constant and the closer map; no prompt text was touched |
| No new default-suite live call | **Confirmed.** Every new test runs through the runtime fixture against the recorded ledger; no credentials, no model access, no spend |
| Caches | `__pycache__` removed under `meaninggate/` and `tests/` only, plus the `.pytest_cache`, `.ruff_cache` and `.mypy_cache` this pass created. **Nothing under `aidlc/` was deleted.** The `/tmp` measurement and mutation copies were removed |

### What this revision wrote

| File | Change |
|---|---|
| `meaninggate/harnesses/governed.py` | `_ASYMMETRIC_DELIMITER_PAIRS` and `_ABBREVIATION_OPENER_CLOSERS` declared; `_mentions_the_root_cause_label_without_claiming` and `_root_cause_claim_sentences` added; check 4's labelled rule iterates the set, names the offending sentence, and carries step 101's mentions-only refusal; `_root_cause_sentence`'s docstring records that it is no longer the co-citation reader; the `require_root_cause` net extended to four revisions. **No prompt text, no other check touched, `_begins_with_root_cause_label` and the boundary set unchanged** |
| `tests/harnesses/test_governed_surface.py` | `MENTION_THEN_CLAIM_QUOTED`, `MENTION_THEN_CLAIM_BRACKETED`, `LATER_LABELLED_SENTENCE_CITING_NOTHING`, `MENTION_WITH_NO_CLAIM_BEHIND_IT`, `ONE_GENUINE_LABELLED_CLAIM`, `TWO_GENUINE_LABELLED_CLAIMS`, `DELIMITED_UNCITED_CLAIM_THEN_A_REAL_ONE`, `SYMMETRIC_OPENERS`, `ASYMMETRIC_OPENERS`; `LABELLED_SENTENCE_CITES_NO_FINDING` became the function `labelled_sentence_cites_no_finding(sentence)` and its six call sites now name their sentence; **ten** new tests (16 cases); the step-94 aggregator extended. No earlier assertion was weakened |

`source-manifest.json` is **unchanged**: both source paths are already among its writes and
no new path was written. `traceability.json` is unchanged — this revision adds controls to
modules its rows already name and introduces no upstream id.

**HARD STOP — "COMMIT — human (gate revision 4)".** The developer did not commit, and ran
no `git add`, `git stash` or branch operation.

**What the next live run should know.** The ladder is untouched at 3 of 3, so the next live
run is still the last the bound allows. R-14 is the shape most likely to have refused it and
it is gone, over all seven delimiters rather than the two reported. Newly refused: a
labelled sentence that cites nothing of its own **anywhere** in the answer, not only where
it comes first. Three gaps stay deliberately open and are stated at their sites and pinned
by tests: a marker separated from its figure by **two or more** whitespace characters is
refused; a labelled sentence can still absorb the **following** sentence's markers through
any permitted abbreviation (R-11, not attempted by instruction); and a delimiter-closed
labelled sentence that states a real cause and cites nothing is read as a mention while a
compliant labelled claim is also present (R-21).

## Gate revision 5 (Request Changes, 2026-10-07)

**Not a loop-back.** The Build-and-Test ladder stays at 3 of 3. All nine units came back
READY for attempt `a2353ef6307be2b9`, and the human chose **Request Changes** on one
Major. Plan steps 107–113 ran. The developer did not commit.

### The change, once and plainly

**The governed gate compares the root-cause label CASE-SENSITIVELY against the form
`CAUSAL_CLAIM_CITATION_CLAUSE` spells — `Root cause:`, exactly. Gate revision 3's step 91
case fold is reverted. Every other gate revision 4 change is kept.**

This is the first revision of this check that closes a shape by **taking a previous repair
away** rather than adding a rule.

**Why a revert and not a sixth rule.** R-14 was raised over **five** shapes. Gate
revision 4 closed three — the delimiter family, over all seven openers — and left the two
**case spellings with no delimiter** refused:

```
root cause: summary follows. Root cause: HS0007 failed to notify [3] [4].
ROOT CAUSE: below.           Root cause: HS0007 failed to notify [3] [4].
```

Neither revision-4 change can reach them: the mention rule requires a delimiter the label
closes immediately, and step 100's set reader only ever **tightens**. Separating that
lead-in from R-21's uncited claim (`"Root cause:" the cohort was denied.`) requires knowing
whether a sentence **states a cause** — the lexical judgement step 92 refused for R-11 and
step 99 refused for R-21. Step 91's fold is what makes a differently-cased sentence
labelled at all, so reverting it closes the remainder with **no judgement**.

**The divergence from `ungoverned.py` is now deliberate on both sides.**
`ungoverned.py:415` matches the label with `text.lower().find(...)`, and that is right
*there*: the ungoverned agent is handed no format instruction it can be held to, so the
loosest reading of what it writes is the honest one. The governed model was *told* to write
`Root cause:`. Both halves are stated in `_begins_with_root_cause_label`'s docstring so
nobody "fixes" the divergence back.

### Step 107 — failing-first, through the runtime fixture

Written before the source change, run against the **unmodified** `3b860bb` source on a
`/tmp` copy, through `_runtime_gate_input` (= `render_markers` +
`assemble_governed_answer`, the two functions `GovernedToolHarness._run_governed` itself
calls) and never `_planted_gate_input`:

```
___________ test_a_case_only_lead_in_is_accepted[lowercase-lead-in] ____________
E   GovernedAnswerRejected: V1 check 4 failed: the sentence beginning 'Root cause:' cites no graph finding: 'root cause: summary follows.'
___________ test_a_case_only_lead_in_is_accepted[uppercase-lead-in] ____________
E   GovernedAnswerRejected: V1 check 4 failed: the sentence beginning 'Root cause:' cites no graph finding: 'ROOT CAUSE: below.'
2 failed in 1.90s
```

Both assert **acceptance** of a fully prompt-compliant answer and both were refused. The
split into two parameterised cases was for the measurement only; the shipped control
asserts the acceptance first in its loop, so its own failure output is the gate's refusal
rather than a predicate result.

### Every shape, in both directions

`A` = accepted, `R` = refused by check 4. **61 measurements over 59 distinct shapes**,
taken on `/tmp` copies — one at `3b860bb` and one of the revision — through the runtime
fixture against the real governed components. The workspace source was never mutated for a
measurement. Each shape is run 3's recorded answer with **only** the quoted sentence(s)
substituted.

| # | Shape (the substituted sentence) | `3b860bb` | **this revision** | Verdict |
|---|---|---|---|---|
| R-14 ④ | `root cause: summary follows. Root cause: HS0007 failed to notify [3] [4].` | **R** | **A** | **FIXED.** R-14's remainder, shape 1. A false rejection of a prompt-compliant answer |
| R-14 ⑤ | `ROOT CAUSE: below. Root cause: HS0007 failed to notify [3] [4].` | **R** | **A** | **FIXED.** R-14's remainder, shape 2 |
| R-22 | `Root Cause: summary follows. Root cause: HS0007 failed to notify [3] [4].` | **R** | **A** | **FIXED, and nobody reported it.** Title case is the same class; closing only the two reported spellings would have been a fix to the report rather than to the defect |
| **R-23** | `…absence finding [3] and policy citation [4], excluding reversals. root cause: HS0007 failed to notify.` | **R** | **A** | **THE COST, STATED.** A differently-cased labelled sentence citing nothing of its own, riding a neighbour's co-citation. A **true catch step 91 bought and this revert gives back.** Same for the `ROOT CAUSE:` and `Root Cause:` spellings |
| **R-23′** | the same with the label behind the permitted `e.g.` | **R** | **A** | Same cost, second shape. At `3b860bb` the fold also forced the boundary here |
| R-23″ | `root cause: HS0007 failed to notify.` with **no** co-citing neighbour | R | **R** | **THE BOUND on R-23.** Refused by check 4's **structural** rule, detail `the root-cause claim [3] cites no policy citation in its sentence` — identical at both revisions, and identical to the proper-case sibling |
| R-15 | `root cause: HS0007 failed to notify [3] [4]. Root cause: the cohort was denied.` | R | **R** | **Unchanged.** The claim set drops from 2 members to 1, because the lowercase sentence is no longer labelled; the refusal and the named sentence are unchanged |
| R-15′ | the same **same-case**: `Root cause: … [3] [4]. Root cause: the cohort was denied.` | R | **R** | **Unchanged.** This is the shape that still proves step 100's "every labelled sentence" — a first-match reader accepts it. Added this revision |
| R-14 ①–③ ×7 | `<O>Root cause:<C> is the required opener. Root cause: HS0007 failed to notify [3] [4].` for every opener in `([{"'*` ` | A | **A** | Unchanged over all seven. Gate revision 4's fix is intact |
| R-16 ×7 + bolded | `<O>Root cause:<C> HS0007 failed to notify [3] [4].` and `**Root cause:** …` | A | **A** | Unchanged over all seven plus the bolded heading run 3's model actually writes |
| R-17′ ×7 | a mention as the **only** labelled sentence, structural rule satisfied | R | **R** | Unchanged over all seven. Step 101's distinct detail `every sentence beginning 'Root cause:' only mentions the label, so the answer states no cited cause` |
| **R-21 ×7** | `<O>Root cause:<C> the cohort was denied. Root cause: HS0007 failed to notify [3] [4].` | A | **A** | **AN ACCEPTED LIMIT, NOT ATTEMPTED, UNCHANGED IN BOTH DIRECTIONS over all seven openers.** Was pinned for one opener only; step 113 pins the whole family |
| **R-11** | `Root cause: HS0007 failed to notify, e.g. The lines rest on absence finding [3] and policy citation [4].` | A | **A** | **AN ACCEPTED LIMIT, NOT ATTEMPTED, UNCHANGED IN BOTH DIRECTIONS** |
| step 75 ①–③ | the `e.g.` / `i.e.` / `vs.` shapes inside the labelled sentence | A | **A** | Unchanged. ① is the shape whose refusal caused live failure 3 |
| step 89 | `Root cause: HS0007 under-notified, approx. Advanced imaging lines were denied [3] [4].` | A | **A** | Unchanged |
| control 5 ×3 | `…excluding reversals, <FORM> Root cause: HS0007 failed to notify.` for `e.g.`, `vs.`, `approx.` | R | **R** | Unchanged. The **proper-case** label still forces the boundary, so step 82's override is untouched |
| — | a lowercase mention behind each of the seven openers, with a compliant claim behind it | A | **A** | Unchanged. Measured because the fold interacted with the opener strip |
| — | `root cause: HS0007 failed to notify [3] [4].` as the **only** label, citing both | A | **A** | Unchanged — and it is **accepted at both revisions**, see the correction below |
| — | no `Root cause:` anywhere, markers co-cited | A | **A** | Unchanged. There is **no** missing-label refusal |
| baseline | run 3's own recorded answer, unmodified | A | **A** | Unchanged by all five revisions |

**Exactly eight measurements changed, six distinct shapes, and every one of them in the
same direction (R→A).** Three are the intended fix (R-14 ④, R-14 ⑤, R-22) and three are the
cost (R-23 in three spellings, plus R-23′). **Nothing moved A→R**, which is the structural
consequence of a revert that only narrows what counts as labelled. **R-11 and R-21 are
unchanged in both directions**, R-21 now measured over all seven openers rather than one.

### A correction to the plan, measured rather than assumed

Phase 12 recorded that an answer whose **only** label is differently-cased "has no labelled
sentence at all, so the canonical branch refuses it for a missing root-cause sentence".
**Measured, it does not.** Nothing in `validate_governed_answer` requires a labelled
sentence to **exist**: check 4's `require_root_cause` branch requires a cited graph
*finding*, and the structural rule requires every absence marker to be co-cited with a
policy citation in some sentence. Neither mentions the label. So such an answer is held to
the **structural rule alone** and is accepted whenever that rule is satisfied — including
the R-23 shapes, where the labelled sentence cites nothing of its own.

Step 110's control 3 could therefore **not** be written as specified. It is written as the
measurement instead, asserting all three outcomes in both directions
(`test_a_differently_cased_only_label_escapes_the_labelled_rule`), and the cost is recorded
at the two sites that matter: `_begins_with_root_cause_label`'s docstring and the
`require_root_cause` net comment. The cost is **larger** than the plan expected, not
smaller.

### Steps 108–109 — what changed in the source

| Step | Change | Why |
|---|---|---|
| 108 | `_FOLDED_ROOT_CAUSE_LABEL` **deleted**; `_begins_with_root_cause_label` returns `text.lstrip(_ABBREVIATION_OPENERS).startswith(ROOT_CAUSE_LABEL)`; `_mentions_the_root_cause_label_without_claiming` reads `len(ROOT_CAUSE_LABEL)` | The revert. The one comparison, case-sensitive against the written form |
| 108 | **Nothing else.** The mention rule, the opener strip, the set reader, step 101's branch and the refusal's sentence naming are untouched | Every gate revision 4 change is kept, as the plan requires |
| 109 | `_begins_with_root_cause_label`'s docstring records the deliberate divergence from `ungoverned.py:415`, the two fixed shapes, the measured cost, and its bound; a comment at the deleted constant's site forbids reintroducing a folded constant without reading it | So nobody "fixes" the divergence back, and so the cost is not rediscovered |
| 113 | The `require_root_cause` **net comment** corrected: revision 4's paragraph now says it closed R-14 for the delimiter family **only**, revision 5 has its own paragraph, and the net reads **three** open shapes (R-11, R-21, and the new case-invisibility) where it read two | It previously left a reader believing R-14 closed when the third open shape was a **false rejection** |

### Step 110 — the four controls

| Control | Test | Result |
|---|---|---|
| 1. Both case-only lead-ins accept | `test_a_case_only_lead_in_never_shields_the_claim` | **PASS.** Both measured shapes plus the title-case spelling; the lead-in is asserted to be a sentence of the prose, to be unlabelled, and to open with no delimiter — so the mention rule was structurally unable to reach it |
| 2. Both R-15 spellings refuse and **name** the sentence | `test_both_r15_spellings_stay_refused` | **PASS.** Same-case: 2 members, refusal names the second. Differently-cased: 1 member since the revert, refusal unchanged. Both details `…cites no graph finding: 'Root cause: the cohort was denied.'` |
| 3. The differently-cased-only answer | `test_a_differently_cased_only_label_escapes_the_labelled_rule` | **PASS, asserting the measurement and not the plan.** It is **accepted** where the structural rule is satisfied — no labelled sentence, so no labelled refusal. The message it gets where the structural rule is *not* satisfied is `the root-cause claim [3] cites no policy citation in its sentence`, asserted explicitly, with `assert "only mentions the label" not in detail` ruling out step 101's message |
| 4. `ROOT CAUSE:` behaves as `root cause:` does | `test_the_uppercase_label_behaves_exactly_as_the_lowercase_one` | **PASS.** Asserted by comparing **outcomes** across five shapes × three spellings with the spelling substituted out of the detail, plus two non-vacuity assertions: the family is not uniformly ACCEPT, and the proper spelling differs on at least one shape |

### Step 111 — every gate revision 4 control re-asserted, by name

`test_every_gate_revision_5_control_still_holds` calls this revision's four controls and
then `test_every_gate_revision_4_control_still_holds`, which reaches revisions 1–3 through
its own last line. One call therefore re-asserts all five revisions. Each of the following
was **run**, not assumed: the seven symmetric and three asymmetric delimiter mention
shapes (controls 1–2), the two measured R-14 strings, R-15, controls 4, 5 and 6 including
control 6's second citing claim and its uncited counterpart, the opener/closer counterpart
test, the seven delimited plus bolded heading claims, step 101's mentions-only refusal and
its distinct message, **the R-21 excusal record over all seven openers**, the three step-75
acceptances, step 89's `approx.` acceptance, the four step-68 controls, controls 1/3/4/5
over all five permitted abbreviations, both earlier aggregators, and run 3's own recorded
answer.

### Step 113's second carried item

`test_a_delimited_labelled_sentence_citing_nothing_is_excused_as_a_mention` was pinned for
the **quoted** opener only, while the rule it records is keyed over the whole opener set —
so six of the seven shapes the excusal admits were unpinned. It is now parameterised over
`SYMMETRIC_OPENERS + ASYMMETRIC_OPENERS`, asserting the excusal **and** step 101's bound
per opener, with `test_the_measured_r21_shape_is_a_member_of_that_family` pinning the string
the human measured.

### Negative control for the revision itself

| Mutation | Tests that fail | Note |
|---|---|---|
| **The case fold reintroduced** (`.lower()` on both sides of the comparison) | **8** | `…case_sensitively_unlike_the_ungoverned_harness`, `…case_only_lead_in_never_shields_the_claim`, `…both_r15_spellings_stay_refused`, `…differently_cased_only_label_escapes_the_labelled_rule`, `…uppercase_label_behaves_exactly_as_the_lowercase_one`, and all three aggregators |

### Step 113 — the whole default selection, then lint and types, in the real work tree

| Step | Result |
|---|---|
| `.venv/bin/python -m pytest -q` in the **work tree** | **781 passed, 6 deselected**, 0 failed, **929.36 s**. 781 = gate revision 4's 769 + this revision's **12** new cases. Run twice on the work tree — once at 942.64 s and once on the final bytes after a comment-only reflow in `governed.py`, both **781 passed, exit 0** — because several suite modules read source text and a comment edit after a green run would otherwise be unmeasured |
| `tests/harnesses/test_governed_surface.py` alone | **72 passed** (60 + 12) |
| `.venv/bin/ruff check meaninggate tests` | **All checks passed!** |
| `.venv/bin/ruff format --check meaninggate tests` | **184 files already formatted** |
| `.venv/bin/mypy meaninggate` | **no issues found in 93 source files** |
| **Both prompt digests** | **Unchanged, byte-identical.** `CANONICAL_GOVERNED_PROMPT_SHA256` = `2c27f64511cd115ee3fa871a4fb97f3d4b375f14444feca02c65860e76930c18`, `UNGOVERNED_PROMPT_SHA256` = `f116574216fb232c6ab721420c7600f4e0d8c7d3a3c41370f04d2783eeb3dfb7`. `test_canonical_and_ungoverned_prompts_are_unchanged` passed. **Nothing was re-pinned** |
| `meaninggate/harnesses/question.py` | **Untouched.** `git diff HEAD -- meaninggate/harnesses/question.py` is empty; `ROOT_CAUSE_LABEL = "Root cause:"` is unchanged and is now what the comparison reads directly |
| `meaninggate/verification/reference_six_denial_rates.py` | **Untouched.** `git diff` empty; the digest pin is undisturbed |
| No new default-suite live call | **Confirmed.** Every new test runs through the runtime fixture against the recorded ledger; no credentials, no model access, no spend |
| Caches | `__pycache__` removed under `meaninggate/` and `tests/` only, plus the `.pytest_cache`, `.ruff_cache` and `.mypy_cache` this pass created. **Nothing under `aidlc/` was deleted.** All `/tmp` copies removed |

### What this revision wrote

| File | Change |
|---|---|
| `meaninggate/harnesses/governed.py` | `_FOLDED_ROOT_CAUSE_LABEL` deleted and its site commented; `_begins_with_root_cause_label` compares case-sensitively and its docstring carries the divergence, the fix and the measured cost; `_mentions_the_root_cause_label_without_claiming` reads `len(ROOT_CAUSE_LABEL)`; the `require_root_cause` net corrected to five revisions and three open shapes. **No prompt text, no other check, and no other reader touched** |
| `tests/harnesses/test_governed_surface.py` | `CASE_ONLY_LEAD_IN_LOWERCASE`, `CASE_ONLY_LEAD_IN_UPPERCASE`, `LATER_LABELLED_SENTENCE_CITING_NOTHING_SAME_CASE`, `DIFFERENTLY_CASED_LABELS`, `_case_only_lead_in`, `_r21_excusal`; step 91's control replaced by its opposite; R-15's control corrected to one claim-set member; the R-21 excusal parameterised over every opener plus its membership pin; **six** new tests (12 cases); the revision-4 aggregator extended and a revision-5 aggregator added. No earlier assertion was weakened |

`source-manifest.json` is **unchanged**: both source paths are already among its writes and
no new path was written. `traceability.json` is unchanged — this revision adds controls to
modules its rows already name and introduces no upstream id.

**HARD STOP — "COMMIT — human (gate revision 5)".** The developer did not commit, and ran
no `git add`, `git stash` or branch operation.

**What the next live run should know.** The ladder is untouched at 3 of 3, so the next live
run is still the last the bound allows. **R-14 is now closed over all five shapes** — the
seven delimiters at revision 4, the two case spellings here, plus the title-case spelling
nobody reported. Newly **not** caught: a differently-cased labelled sentence that cites
nothing of its own while a neighbour co-cites. Four gaps stay deliberately open, each
stated at its site and pinned by a test: a marker separated from its figure by **two or
more** whitespace characters is refused; a labelled sentence can still absorb the
**following** sentence's markers through any permitted abbreviation (R-11, not attempted by
instruction); a delimiter-closed labelled sentence that states a real cause and cites
nothing is read as a mention while a compliant labelled claim is present (R-21, not
attempted by instruction); and a **differently-cased** label is invisible to the labelled
rule, so an answer whose only label is differently-cased is held to the structural rule
alone (gate revision 5).

## Gate revision 6 (Request Changes, 2026-10-07)

**Not a loop-back.** Entered by a human-directed jump from Build and Test after **live
run 4 failed**. The ladder stays at 3 of 3; a backward jump consumes none of it. Plan
steps 114–121 ran. The developer did not commit.

### What happened

The clean clones passed on both interpreters (781 tests each, `LC-2` confirmed). The live
run reached stage 4 and was refused on its **first** governed run:

```
output check 1: the figure '4.2' has no marker
```

on the model's own prose:

> **Rate:** The first-pass line denial rate is 12.6% [1]. This is the governed definition
> (first_pass_line_denial_rate version 4.2). It leaves out reversals and duplicates and
> doesn't count patient responsibility as a denial.

**The refused figure is the metric VERSION, and `VC-6` requires a governed claim to
resolve to a metric version.** `_render_metric` hands the model `metric
first_pass_line_denial_rate version 4.2` inside every `query_metric` result and
`_render_descriptor` hands it `(version 4.2)` inside every `list_metrics` result — so the
prompt showed the model the figure, in that exact spelling, and check 1 refused the answer
for copying it. This is the **fifth instance of one defect class**: the check enforced
something the prompt never asked for.

**Why five revisions missed it.** Gate revisions 1–5 all worked on check 4's
labelled-sentence reader and on check 1's marker **adjacency** — what may sit between a
figure and its marker. **Not one asked what check 1's tokeniser admits as a figure in the
first place.** The audit covered the checks and never their inputs, which is why the same
class kept reappearing somewhere new. Step 117 below is the audit of the **input**, and it
found two more instances of the same class that no live run has hit yet.

### The change, once and plainly

**`_VERSION_REFERENCE`, a narrow sibling of `_SECTION_REFERENCE`: an unsigned bare number
introduced by the whole word `version` is provenance, not a quantity the claim asserts.
Both rules are read at ONE exclusion site, through the derived
`_PROVENANCE_REFERENCES`.** Nothing else in `governed.py` changed.

The precedent is exact. Loop-back 2's step 61b added `_SECTION_REFERENCE` on the reasoning
that *"a section number points AT the policy a claim cites, so it is provenance rather than
a quantity the claim asserts, and check 1 has nothing to hold it to."* A metric version
points at the governed definition the claim rests on, by the identical argument. The
compact `v4.2` was already excluded — it is glued to a word character, and the tokeniser's
comment already listed it — while the spelled-out `version 4.2` no identifier-join rule
reaches.

**Only the word `version`, and that is a measurement.** Both tool-result sites that carry a
metric version write that whole word, space-separated. No tool output anywhere writes
`v.`, `rev`, `revision` or the plural `versions`, and no model run has written one, so
there is no measured reason to cover them; a wider rule would excuse bare numbers the
prompt never put in front of the model. Each omission is asserted, not merely stated:
`the metric v. 4.2`, `rev 4.2`, `revision 4.2` and `versions 4.2` all keep their figures.
Case is matched insensitively **only for parity with the sibling**, which costs nothing the
sibling does not already cost.

### Step 114 — failing-first, on the live prose, through the runtime fixture

Written before the source change and run against the **unmodified** `8050940` source on a
`/tmp` export (`git archive 8050940`), through `_runtime_gate_input` (= `render_markers` +
`assemble_governed_answer`, the two functions `GovernedToolHarness._run_governed` itself
calls) and **never** `_planted_gate_input`:

```
tests/harnesses/test_governed_surface.py:1131: in _runtime_pass
    validate_governed_answer(answer, cited, require_root_cause=require_root_cause)
meaninggate/harnesses/governed.py:1308: in validate_governed_answer
    reject(1, f"the figure {token!r} has no marker")
check = 1, detail = "the figure '4.2' has no marker"
E   meaninggate.harnesses.governed.GovernedAnswerRejected: V1 check 1 failed: the figure '4.2' has no marker
___________________ test_the_recorded_run_4_answer_is_pinned ___________________
E   AssertionError: the version figure is excused now; the repeated amount is what remains
E   assert ('4.2', '$2.1M') == ('$2.1M',)
2 failed, 77 deselected in 2.04s
```

The subject is **run 3's recorded answer with run 4's version sentence spliced into the
place run 4 wrote it** — run 3 wrote `This is the governed definition.` and run 4 wrote the
same sentence with the version in parentheses. Run 3's answer passes the whole gate, so the
splice changes exactly one thing and the refusal is attributable to the version figure
alone. Measured at the tokeniser's own matched positions, never by re-searching the text.

### Step 116 — the four narrowness controls, each asserted on its own

The narrowness is load-bearing, and the tokeniser's comment already states the boundary:
*"it is NOT 'a word before a number excuses the number', and a percentage or a currency
amount stays a figure whatever precedes it."*

| # | Control | Result |
|---|---|---|
| 1 | `version 12.6% of lines` | **Still a figure.** Refused at check 1, `the figure '12.6%' has no marker` |
| 2 | `version $2.1M of exposure`, and `version USD4.7M of exposure` | **Still figures.** Refused at check 1, naming each token |
| 3 | `version -4.2 of the metric`, and `version +4.2` | **Still figures.** Refused at check 1, naming `'-4.2'` / `'+4.2'`. A version is never signed, the same bound the sibling carries |
| 4 | an ordinary uncited `9.4` rate elsewhere in the **same** prose | **Still refused**, check 1, `the figure '9.4' has no marker` — so the exclusion covers the version number and not the answer carrying it |

Plus the `[-\w]` look-behind: `subversion 4.2`, `cross-version 4.2` and `conversion 4.2`
all keep their figures. Every control is refused at **check 1 itself**, not at a later
check.

### Step 117 — THE AUDIT NOBODY DID: check 1's figure class against the prompt

**The derivation, not a list of past failures.** `GOVERNED_CONSTRAINTS` is three clauses:

- **A** — `NO_UNRETRIEVED_FIGURE_CLAUSE`: *"every number, percentage, amount or date you
  write must be a presented figure copied exactly from a tool result and followed
  immediately by that result's marker, for example 11.2% [1]."*
- **B** — `CAUSAL_CLAIM_CITATION_CLAUSE`: the `Root cause:` rule. Names no figure.
- **C** — `_IDENTIFIER_GUIDANCE`: *"Codes and identifiers are not figures: write them
  exactly as the tools give them, joined to their prefix, for example CARC-197 or
  citation:UMP0002:1.0."*

So the tokeniser is **aligned** with the prompt exactly where every form it admits is
either a presented-figure shape (clause A asks for its marker) or a shape no tool output
hands the model at all (so it can only be the model's own invention, and holding it to a
marker is precisely clause A); and where every form it **excludes** is an identifier joined
to its prefix (clause C) or provenance pointing at something the claim cites. A **mismatch**
is any numeric thing a tool result hands the model that is neither a presented figure nor
prefix-joined — because then the prompt invites it and check 1 refuses it.

**Measured, by running `_figure_tokens` over the real tool results** built from the real
governed components (`_render_descriptor`, `_render_metric`, and the traversal's two
renderings), not over hand-typed strings:

| Tool result | Figure tokens it hands the model |
|---|---|
| `list_metrics` (all seven descriptors) | `1.0` ×6, `4.2` (the seven **versions**), and `1`, `5`, `5` (metric **ordinals**) |
| `query_metric` (rate) | `4.2` (the **version**) and `12.6%` (the presented figure) |
| `query_metric` (money) | `1.0` (the **version**) and `$2.1M` (the presented figure) |
| `traverse_graph` | **none** |
| `search_policy` | `197`, from `CARC 197` inside the quoted span |
| `GOVERNED_CONSTRAINTS` itself | `11.2%`, and it is written **with** its marker `[1]` — the prompt does not contradict itself where it writes a figure |

**The enumeration. Every form `_FIGURE` plus `_figure_tokens` admits, and every
exclusion, each with one line on whether the prompt asks the model to cite that thing.**

| # | Form | Example | Tokeniser | Does `GOVERNED_CONSTRAINTS` ask the model to cite it? | Verdict |
|---|---|---|---|---|---|
| 1 | percentage, plain | `12.6%` | figure | **Yes** — the exact shape `present` emits for a rate; clause A requires its marker | Aligned |
| 2 | percentage, signed minus | `-3.3%` | figure | **Yes** — `present` emits a leading `-` for a negative rate | Aligned |
| 3 | percentage, signed plus | `+2.1%` | figure | No tool emits `+`; the model reformatted, and clause A still binds what it wrote | Aligned |
| 4 | percentage, bracketed | `[9.0%]` | figure | **Yes** — the inner figure is presentable; the brackets are the model's punctuation | Aligned |
| 5 | percentage, colon-joined | `quarter:9.0%` | figure | **Yes** — a percentage is a presented figure whatever precedes it | Aligned |
| 6 | percentage, leading dot | `.5%` | figure | No tool emits it (`present` always writes a digit before the point) | Aligned |
| 7 | percentage, comma-grouped | `1,234.5%` | figure | No tool emits comma grouping | Aligned |
| 8 | currency, bare sign | `$2.1` | figure | **Yes** — a money figure stripped of its magnitude suffix; check 5 then refuses it | Aligned |
| 9 | currency with magnitude | `$2.1M` | figure | **Yes** — the exact shape `present` emits for money | Aligned |
| 10 | currency, letter-prefixed | `US$4.7M` | figure | No tool emits a letter prefix | Aligned |
| 11 | currency, doubled sign | `$$4.7M` | figure | No tool emits it | Aligned |
| 12 | currency, signed | `-$2.1M` | figure | **Yes** — `present` emits a leading `-` for negative money | Aligned |
| 13 | currency code glued | `USD4.7M` | figure | No tool emits a currency code; clause C's "prefix" does not reach it | Aligned |
| 14 | currency code glued, no suffix | `EUR12` | figure | As 13 | Aligned |
| 15 | ISO date | `2026-09-27` | figure | Clause A names "date" and `present` has a date rule — but **no tool output on this question hands the model any date** (measured: zero date tokens in all four results), so a date in the prose is invented | Aligned |
| 16 | bare decimal | `12.6` | figure | **Yes** — a rate stripped of its `%`; check 5 refuses it one check later | Aligned |
| 17 | bare integer | `4000` | figure | **Yes in principle** — `present`'s count rule emits a bare integer. No count is presented today (`figure_from_record` yields only rate or money) | Aligned |
| 18 | bare, comma-grouped | `39,903` | figure | No tool emits comma grouping | Aligned |
| 19 | bare, signed | `-3.3`, `+2.1` | figure | **Yes** for the minus — a rate's sign without its `%` | Aligned |
| 20 | bare, bracketed non-digit | `[9.0]` | figure | As 4 | Aligned |
| 21 | bare, colon-joined to a lowercase word | `denials:11.2` | figure | **Yes** — refusal-evaluation `BR3.10(2)`; a number joined to a lowercase word is a claim figure, not an identifier | Aligned |
| 22 | bare, `=`-joined | `rate=11.2` | figure | **Yes** — `=` never joins an identifier the tools give | Aligned |
| 23 | harness marker | `[3]` | **excluded** | It is the prompt's own citation syntax, not a figure | Aligned |
| 24 | identifier, glued | `v4.2`, `HS0007`, `NC0002`, `MPD0002` | **excluded** | Clause C exactly: "write them exactly as the tools give them, joined to their prefix" | Aligned |
| 25 | identifier, joiner-joined | `CARC-197`, `citation:UMP0002:1.0`, `path:line_to_policy:LN103802436264`, `lin-…-4.2-…` | **excluded** | Clause C's two worked examples, verbatim | Aligned |
| 26 | document-section number | `section 2.1 of MPD0002` | **excluded** | The tool writes it space-separated, so clause C does not cover it; it points AT the policy the claim cites. **Was mismatch 1 of this class — closed at loop-back 2, step 61b** | Aligned now |
| 27 | lowercase hyphen join | `rate-11.2` | **excluded** | **RESIDUAL, recorded at loop-back 2 and unchanged.** A lowercase hyphen join also forms ordinary identifiers, so a claim figure could hide here. No tool output takes this shape and no run has written one. A false-**acceptance**, the safe direction for a live run and a cost to evidence quality |
| **28** | **metric version, spelled out** | **`version 4.2`, `(version 4.2)`** | **excluded, THIS REVISION** | **MISMATCH — THE ONE PHASE 13 FIXES.** `VC-6` requires a governed claim to resolve to a metric version; both tool-result sites write the word space-separated, which clause C's "joined to their prefix" does not reach | **Fixed** |
| **29** | **metric ORDINAL in the `list_metrics` listing** | **`definition 1's`, `definition 5`** (3 tokens measured) | figure | **MISMATCH — RECORDED, NOT FIXED.** The listing describes metrics by ordinal ("smaller than definition 1's", "SHARES ITS DENOMINATOR with definition 5"), so a model paraphrasing the listing writes a bare number the prompt handed it and check 1 refuses it. Clause C does not cover it | **Open** |
| **30** | **space-separated reason code in `search_policy`'s quoted span** | **`CARC 197`** | figure (`197`) | **MISMATCH — RECORDED, NOT FIXED.** Clause C tells the model identifiers come "joined to their prefix"; the policy text does not. A model quoting the citation verbatim — which is what a citation is for — writes a bare `197`. Runs 3 and 4 both wrote `CARC-197` and escaped it **by luck** | **Open** |

**Why 29 and 30 are recorded rather than repaired, and where the honest repair is.** Phase
13 scopes the version form only, and a repair that widens past its measured subject is
exactly how the previous five revisions each closed one direction and opened another. For
both, the honest repair is **at source rather than in the tokeniser**: name the metric
instead of its ordinal in the definition text (unit `semantic-layer`'s data), and
hyphen-join the reason code in the policy text (unit `ontology`'s data). Either removes the
figure where it is created instead of teaching check 1 another excuse. Both are pinned by
`test_the_two_residual_prompt_mismatches_are_recorded_not_fixed`, which asserts the exact
tokens and the mismatch, so neither can change silently.

**One asymmetry in the other direction, and it is NOT a mismatch.** Run 4's answer writes
`$2.1M` twice — cited the first time, uncited the second ("so treat $2.1M as a ceiling").
Clause A plainly requires a marker after **every** amount the model writes, so check 1
refusing the repeat is correct enforcement and the model disobeyed. It is pinned as a
refusal in step 120 rather than repaired.

### Step 119 — both directions, every shape

Measured on **two `/tmp` copies** — one a `git archive` export of `8050940`, one of the
revision — never by mutating the workspace, through the runtime fixture against the real
governed components. **63 tokeniser shapes and 33 whole-gate shapes, 96 paired
measurements, plus a supplementary paired probe of 10 further shapes for the syntactic
bound below.**

**16 of the 96 moved. 14 moved toward acceptance, all inside the version family. 2 kept
their refusal and changed only the figure NAMED — run 4's answer and the uncited-rate
control, both because the version figure was the first unmarked token and the real one was
behind it. NOTHING moved toward refusal, and nothing outside the version family moved at
all.**

| Shape | `8050940` | **this revision** | Verdict |
|---|---|---|---|
| **run 3 + run 4's version sentence** (step 114's subject) | **REFUSE check 1, `the figure '4.2' has no marker`** | **ACCEPT** | **FIXED.** The live run's stopping point |
| **run 4's complete answer** | **REFUSE check 1, `'4.2'`** | **REFUSE check 1, `'$2.1M'`** | **CHANGED, and the honest pin.** The version figure is excused; the **repeated, uncited `$2.1M`** is what remains, and clause A plainly forbids it. Check 1 stopped at the first, which is why the live message named `4.2` and the second was invisible |
| **run 4 with only the repeated amount removed** | REFUSE check 1, `'4.2'` | **ACCEPT, all five checks** | **FIXED.** This is what proves the version figure was the gate's fault and the repeat is the model's |
| the splice **plus** an uncited `9.4` elsewhere | REFUSE check 1, `'4.2'` | REFUSE check 1, **`'9.4'`** | Direction unchanged; the named figure moves to the real uncited one, which is control 4 |
| `version 4.2`, `(version 4.2)`, `version  4.2` | figure `4.2` | **not a figure** | Intended |
| `Version 4.2`, `VERSION 4.2` | figure `4.2` | **not a figure** | Intended — the `re.IGNORECASE` parity with the sibling |
| `version\n4.2` (a composer line wrap between word and number) | figure `4.2` | **not a figure** | Intended; the composer controls wrapping and the model does not |
| `- first_pass_line_denial_rate (version 4.2): grain …` (the `list_metrics` line verbatim) | figure `4.2` | **not a figure** | Intended |
| `metric version 4.2 shows a 12.6 rate` | `4.2`, `12.6` | **`12.6` only** | Intended: the version goes, the claim figure stays |
| the `query_metric` result text | `4.2`, `12.6%` | **`12.6%` only** | Intended: the only token left is the presented figure itself |
| **`version 2026-09-27`, `version 4000`, `version 39,903`, `version .5`** | figures | **not figures** | **CHANGED, AND NOT INTENDED — stated rather than tuned.** The exclusion is **syntactic, not typed**: it excuses any unsigned bare form after the word. **`_SECTION_REFERENCE` already has every one of these properties for its own word** (measured at `8050940`: `section 2026-09-27`, `section 4000`, `section 39,903`, `section .5` are all already excused), so the version rule inherits `R-4`'s human-accepted bound rather than inventing one. What keeps the cost small is the same thing: **no tool output hands the model a date or a count at all**, so there is nothing in this shape to copy. Pinned in the acceptance test for both words |
| `version 12.6%` / `version $2.1M` / `version USD4.7M` | figure | figure | **Unchanged** — step 116 controls 1 and 2 |
| `version -4.2` / `version +4.2` | figure | figure | **Unchanged** — step 116 control 3 |
| `subversion 4.2`, `cross-version 4.2`, `conversion 4.2` | figure | figure | **Unchanged** — the `[-\w]` look-behind |
| `version denials:11.2`, `version rate=11.2`, `version [9.0]` | figure | figure | **Unchanged.** The bound stops at whitespace plus the number: a joined or bracketed figure after the word stays a figure |
| `versions 4.2 and 1.0`, `v. 4.2`, `rev 4.2`, `revision 4.2` | figures | figures | **Unchanged — the deliberate omissions, asserted** |
| **R-11** — `Root cause: HS0007 failed to notify, e.g. The lines rest on absence finding [3] and policy citation [4].` | **ACCEPT** | **ACCEPT** | **AN ACCEPTED LIMIT, NOT ATTEMPTED, UNCHANGED IN BOTH DIRECTIONS** |
| **R-21 ×7 openers** — a delimiter-closed labelled sentence citing nothing, with a compliant claim present | **ACCEPT** | **ACCEPT** | **AN ACCEPTED LIMIT, NOT ATTEMPTED, UNCHANGED IN BOTH DIRECTIONS** |
| R-14 (quoted and bracketed mention then claim) | ACCEPT | ACCEPT | Unchanged — gate revision 4's fix intact |
| R-15 (a later labelled sentence citing nothing) | REFUSE check 4 | REFUSE check 4 | Unchanged, same detail and same named sentence |
| a mention as the only labelled sentence (step 101) | REFUSE check 4, mentions-only detail | same | Unchanged |
| one / two genuine labelled claims | ACCEPT | ACCEPT | Unchanged |
| the step-75 `e.g.` / `i.e.` / `vs.` shapes, step 89's `approx.`, the genuine-boundary control | ACCEPT | ACCEPT | Unchanged |
| run 3's recorded answer, unmodified | ACCEPT | ACCEPT | **Unchanged by all six revisions** |
| run 2's surviving fragment, relaxed / strict | ACCEPT / REFUSE check 4 | same | Unchanged |
| loop-back 2's section family — `section 2.1`, `sections 2.1`, `section §2.1`, `subsection 2.1`, `cross-section 2.1` | unchanged | unchanged | Unchanged |
| check 1's own negative controls — uncited figure, borrowed marker, spelled-out magnitude, bare claim figure, a figure after a section reference, a non-section word before a number, a percentage and a currency amount after `section` | all REFUSE check 1 | all REFUSE check 1, same details | **Unchanged, every one** |
| the whole percentage / currency / date / bare families (21 shapes) and every identifier exclusion (5 shapes) | unchanged | unchanged | **Unchanged, every one** |

### Step 118 — every existing control re-asserted green, not assumed

`test_every_gate_revision_6_control_still_holds` calls, by name:
loop-back 2's `_SECTION_REFERENCE` acceptance **and** its four negative controls; the
magnitude-suffix and trailing-punctuation relaxation and its three negative controls; the
emphasis relaxation and its three; check 5 against both recorded answers; run 3's answer
through all five checks; control 5 over all five abbreviations
(`test_no_permitted_abbreviation_can_hide_the_label`); step 101's mentions-only refusal;
and `test_every_gate_revision_5_control_still_holds`, which reaches revisions 1–4 through
its own last line. Run 4's recorded answer is in this revision's own controls.

### Step 120 — run 4's answer pinned, as run 3's was

`RECORDED_RUN_4_PROSE` is the complete answer, verbatim from
`construction/build-and-test/evidence/live-run-4-raw.txt`, reflowed out of the composer's
display wrap. The pin is **honest rather than flattering**: it asserts the answer is still
**refused**, at check 1 on the repeated `$2.1M`, and that the *named* figure is no longer
`4.2`. `RECORDED_RUN_4_WITHOUT_THE_REPEATED_AMOUNT` — the same answer with that one
disobedience removed and nothing else — passes all five checks, and both of its marked
figures are byte-identical to what the tools presented, so check 5 needed no relaxation for
run 4 either.

### Negative control for the revision itself

Measured on three further `/tmp` copies of the revision, each with one mutation, running
`tests/harnesses/test_governed_surface.py` (79 tests) from inside the copy.

| Mutation | Tests that fail | Which |
|---|---|---|
| `_VERSION_REFERENCE` dropped from `_PROVENANCE_REFERENCES` | **6** | `…metric_version_is_not_a_claim_quantity` (with the live refusal `V1 check 1 failed: the figure '4.2' has no marker`), `…version_exclusion_still_refuses_every_claim_quantity`, `…both_provenance_rules_are_read_at_one_site`, `…two_residual_prompt_mismatches_are_recorded_not_fixed`, `…recorded_run_4_answer_is_pinned`, `…every_gate_revision_6_control_still_holds` |
| the `[-\w]` look-behind weakened to `\w` | **2** | `…version_exclusion_still_refuses_every_claim_quantity` (on `cross-version 4.2`) and the revision-6 aggregator |
| the caller's unsigned bound removed (`left == start` dropped and the look-behind matched against `left` rather than `start`) | **2** | `…version_exclusion_still_refuses_every_claim_quantity` (on `version -4.2`) and the revision-6 aggregator |

**One note on the third mutation, because it is weaker than it looks.** Dropping
`left == start` **alone** kills nothing: the look-behind is matched against the prose
ending at `start`, the first digit, so for `version -4.2` the prose is `"version -"` and
`version\s*$` already fails on the sign. The bound only bites once the look-behind is also
moved to `left`, which is what the mutation above does. So `left == start` is a *second*
statement of a property the regex anchor already enforces, kept for parity with the sibling
and because a later change to the anchor would otherwise silently open the signed case.

### Step 121 — the whole default selection, then lint and types, in the real work tree

| Step | Result |
|---|---|
| `.venv/bin/python -m pytest -q` in the **work tree** | **788 passed, 6 deselected**, 0 failed, **934.32 s**, exit 0, on source **byte-identical** to what shipped (`md5sum` of both changed files recorded before the run and re-checked after: `bcb4d611…` and `d624e041…`). 788 = gate revision 5's 781 + this revision's **7** new tests. Three earlier full runs agree on the count — **788 passed** at 969.15 s and 934.48 s — each before a later comment edit; a fourth was **deliberately stopped and its numbers discarded** because a comment edit landed after it began. This suite spawns nested `pytest` subprocesses that re-read the source tree and several modules read source text, so only a run whose bytes are verified identical before and after is reported |
| `tests/harnesses/test_governed_surface.py` alone | **79 passed** (72 + 7) |
| `.venv/bin/ruff check meaninggate tests` | **All checks passed!** |
| `.venv/bin/ruff format --check meaninggate tests` | **184 files already formatted** |
| `.venv/bin/mypy meaninggate` | **no issues found in 93 source files** |
| **Both prompt digests** | **Unchanged, byte-identical.** `CANONICAL_GOVERNED_PROMPT_SHA256` = `2c27f64511cd115ee3fa871a4fb97f3d4b375f14444feca02c65860e76930c18`, `UNGOVERNED_PROMPT_SHA256` = `f116574216fb232c6ab721420c7600f4e0d8c7d3a3c41370f04d2783eeb3dfb7`. **Nothing was re-pinned** |
| `meaninggate/harnesses/question.py` | **Untouched.** `git diff 8050940 -- meaninggate/harnesses/question.py` is empty |
| `meaninggate/verification/reference_six_denial_rates.py` | **Untouched.** `git diff` empty; the digest pin undisturbed |
| No new default-suite live call | **Confirmed.** Every new test runs through the runtime fixture against the recorded ledger; no credentials, no model access, no spend |
| Caches | `__pycache__` removed under `meaninggate/` and `tests/` only. `ruff` and `mypy` were run with `--cache-dir /tmp/...`, so no cache directory was created in the work tree at all. **Nothing under `aidlc/` was deleted.** All `/tmp` copies removed |

### What this revision wrote

| File | Change |
|---|---|
| `meaninggate/harnesses/governed.py` | the `_FIGURE` comment block restructured into **two** provenance exclusions read at one site; `_VERSION_REFERENCE` added with the measurement for its single word and the reasons for each omission; `_PROVENANCE_REFERENCES` added; `_figure_tokens`' exclusion condition rewritten as one `any` over the tuple. **No prompt text, no other check, no other reader, and no other module touched** |
| `tests/harnesses/test_governed_surface.py` | `RECORDED_RUN_4_VERSION_SENTENCE`, `RUN_3_WITH_RUN_4_VERSION_SENTENCE`, `RECORDED_RUN_4_PROSE`, `RECORDED_RUN_4_WITHOUT_THE_REPEATED_AMOUNT`, `_assignment_line_span`; **seven** new tests — the acceptance, the four narrowness controls, the one-exclusion-site structural test, the tool-form measurement, step 117's two residual mismatches, run 4's pin, and the revision-6 aggregator. No earlier assertion was weakened |

`source-manifest.json` is **unchanged**: both source paths are already among its writes and
no new path was written. `traceability.json` is unchanged — this revision adds controls to
modules its rows already name and introduces no upstream id.

**HARD STOP — "COMMIT — human (gate revision 6)".** The developer did not commit, and ran
no `git add`, `git stash` or branch operation.

**What the next live run should know.** The ladder is untouched at 3 of 3, so the next live
run is still the last the bound allows. The version figure that stopped run 4 is closed, and
run 4's own answer is pinned. **Two shapes of the same class remain open and neither has
been hit yet** — the `definition <n>` ordinals in the `list_metrics` listing and the
space-separated `CARC 197` in the policy's quoted span — and both are **more likely than
anything closed so far**, because the first is in the listing the model reads before its
first query and the second is in the text a citation exists to quote. Both repairs are at
source, in another unit's data, which is why they are recorded here rather than taken.
Run 4 also disobeyed clause A once, repeating an already-cited amount without its marker;
that refusal is correct and is pinned as such. The five limits from earlier revisions stay
open and unattempted: a marker separated from its figure by two or more whitespace
characters; R-11; R-21; a differently-cased label invisible to the labelled rule; and the
lowercase hyphen join, where a claim figure could still hide.

## Gate revision 7 (Request Changes, 2026-10-08)

**Same attempt, continuing in code-generation.** The ladder stays exhausted at 3 of 3.
Phases 1–13 are committed through `d1f29cc`. Plan steps 122–130 ran. The developer did
not commit, and ran no `git add`, `git stash` or branch operation.

**One of the phase's two repairs landed; the other is blocked by a pinned prompt digest
and is reported rather than taken.** Row 30 is closed at source. Row 29 cannot be closed
without moving `CANONICAL_GOVERNED_PROMPT_SHA256`, and step 130 forbids re-pinning, so the
repair is a decision for the human.

### Step 122 — the baseline, by execution, before any edit

Measured at `d1f29cc` on a `git archive` export to `/tmp`, two independent model-free runs
(`python -m meaninggate --model-free`, cwd inside the export, no model access):

| Baseline fact at `d1f29cc` | Value |
|---|---|
| ground-truth manifest SHA-256 | `6bdf41d983926c72b1410d6df090e39eb299f158e6b9713928605f6d0b7617a7` (2,246 bytes) |
| `TC-7`, two runs | **byte-identical** (`cmp` clean between run 1 and run 2) |
| `VC-1` zero diff | **PASS** — `governed_denial_rate` manifest `4557/36272 = 0.12563409792677546` vs governed `4557/36272 = 0.12563409792677546`; `dollars_at_risk` manifest `207653888` vs governed `207653888`; `root_cause_relation` and `accountable_party_identifier` agree; **4 of 4 answer fields compared, 14 of 14 manifest fields accounted for** |
| `VC-2` | **PASS** — 3 of 3 evaluations identical in every field |
| six definitions vs manifest | **PASS** — 6 of 6 numerators and denominators match exactly |
| six-rate band | 26.20 / 23.35 / 20.08 / 15.47 / 12.56 / 7.25 %, each within 1 point; ordering strictly descending; spread **3.62x** within `[2.87, 4.05]` |
| run status | exit 0; **6 checks passed, 0 failed, 5 skipped** |

### Step 123 — what is actually model-facing, measured rather than assumed

Measured by running `_render_descriptor`, `_render_metric` and the traversal's two
renderings over the **real** governed components and printing every string, then
`_figure_tokens` over each.

**Model-facing (the model reads these):**

| Surface | Strings it carries |
|---|---|
| `list_metrics` → `_render_descriptor` | `MetricDescriptor`'s nine fields, built in `registry.py:186` from `MetricDefinition`: metric name, version, grain, `returns`, **`numerator_description`**, **`exclusion_descriptions`**, time anchor, owner, confusable-neighbour names |
| `query_metric` → `_render_metric` | metric name, metric version, `present(figure)`, graph path, policy citation, lineage, `undefined_reason` |
| `search_policy` | citation identifier, document identifier, section identifier, **`quoted_span`** — lifted verbatim out of the generated `MedicalPolicyDocumentRecord.body_text` (`generator.py:391`) |
| `traverse_graph` | absence-finding identifier, conclusion, accountable party, graph path |
| `GOVERNED_CONSTRAINTS` | its own three clauses, whose one figure `11.2%` is written **with** its marker |

**Judged OUT of scope, and why.** Every one of these was checked for a reader, not
assumed:

| Site | Figures it carries | Why out of scope |
|---|---|---|
| `semantic_layer/value_sets.py` — all seven `NamedValueSet.intent` strings, including `:52`'s `46` and `:114`'s `191`/`403` | `46`, `191`, `403`, `5 and 6`, `18` | **Nothing reads `.intent`.** `grep -rn "\.intent\b"` over `meaninggate/` and `tests/` returns no readers; the only consumers of a resolved value set take `member_codes` (`registry.py:148`, `executor.py:239`) or `value_set_name`. The string never reaches a tool result, so it is not in row 29's shape and no figure needed removing |
| `semantic_layer/registry.py:138–146` | `191 to 403` | A `DefinitionSetInvalid` message raised during registry validation — developer-facing, never rendered into a tool result |
| `semantic_layer/terms.py:110`, `compiler.py:89`, `definitions.py:91` and `:269`, module docstrings | `485`, `500`, `191`, `403`, ordinals | Comments and internal docstrings. Step 123 excludes them explicitly |
| `synthetic_data/parameters.py:124–191`, `warehouse.py:188`, `eligibility.py:60`/`:132`/`:193` | `22.8%`, `25.7`, `3.756%`, ordinals | Comments and docstrings. `eligibility.py` is the independent oracle and is never rendered |
| the generated warehouse's column names | — | `VC-7`. Not touched, not renamed, not examined for naming |
| `MedicalPolicyDocumentRecord.title`, `MetricDefinition.population_source`, `numerator_any_of`, `shared_denominator_with`, `policy_reason_code_value_set` | — | Measured: `search_policy`'s rendering carries no title, and `_render_descriptor` renders none of those fields |

**Measured figure tokens per tool result at `d1f29cc`**: `list_metrics` → `('1', '5', '5')`
(the three ordinals, row 29); `query_metric` (rate) → `('10.6%',)` (the presented figure
only); `query_metric` (money) → `('$0.0M',)`; `search_policy` → `('197',)` (row 30);
`traverse_graph` → `()`; `GOVERNED_CONSTRAINTS` → `('11.2%',)`. A full scan of every digit
run in the listing — not only the figure tokens — found nothing but seven versions and the
three ordinals, so there is **no measured figure anywhere in a model-facing description**.

### Step 124 — row 30, closed at source

`meaninggate/synthetic_data/generator.py:394` now writes `CARC-197`, joined to its prefix
exactly as `_IDENTIFIER_GUIDANCE` tells the model codes come ("joined to their prefix, for
example CARC-197"). The literal carries a comment stating why the spelling is load-bearing
and that the f-string draws nothing from the RNG.

| Measured | `d1f29cc` | this revision |
|---|---|---|
| `search_policy`'s figure tokens | `('197',)` | **`()`** |
| the quoted span | `… under CARC 197 indicates the notification was` | `… under CARC-197 indicates the notification was` |
| a verbatim quotation of the span, `_unmarked_figures` | `('197',)` | **`()`** |
| the span's truncation point | unchanged — the substitution is one character for one, so the lifted span's length and cut are identical |

### Step 125 — row 29, NOT taken: the repair moves a pinned prompt digest

The repair itself is trivial and was written and measured on a `/tmp` copy: name the metric
in the three `numerator_description` strings (`definitions.py:185`, `:236`, `:294`) instead
of its ordinal. It works — `list_metrics`' figure tokens go from `('1', '5', '5')` to `()`.

**It also moves `CANONICAL_GOVERNED_PROMPT_SHA256`, and step 130 forbids re-pinning.**
Measured, not inferred: the canonical conversation the digest pins is
`list_metrics` → `query_metric` → text, and its **last** prompt therefore contains the
rendered listing. `definition 1's` and `definition 5` are both inside the pinned prompt.

| Prompt | digest |
|---|---|
| `d1f29cc`, and this revision as shipped | `2c27f64511cd115ee3fa871a4fb97f3d4b375f14444feca02c65860e76930c18` (4,982 bytes) |
| a `/tmp` copy carrying step 125 | `6ec887ef2816037d2db75cb5fa68dba7d04312805df912d618d7f3fb2db49bc5` (5,055 bytes) |

So the two repairs of one defect class are **asymmetric**, and the asymmetry is measured:
`search_policy` is never called in the canonical conversation, so row 30's text is not
inside the digest and step 124 landed freely; row 29's text is. `step 125 is left to the
human`, and the blocking fact is asserted in
`test_the_listing_ordinals_sit_inside_the_pinned_prompt` so it cannot be rediscovered from
a report alone. Row 29 stays **OPEN**, pinned with its exact three tokens.

### Step 126 — the third shape: every figure KEPT, and no site changed

`value_sets.py:52` (`46`) and `:114` (`191 to 403`) are both inside
`NamedValueSet.intent`, and **nothing reads that field** — see step 123's measurement. The
figures therefore never reach the model, so there is nothing in row 29's shape to repair,
and removing a measured figure from a developer-facing string would lose evidence the
project earned for no gain. **Decision per site: keep the figure, record the site as not
model-facing.** The same decision, for the same measured reason, covers
`DUPLICATE_REASON_CODES.intent`, `DENIED_ADJUSTMENT_TYPE_CODES.intent` and
`registry.py`'s validation message. No file under `semantic_layer/` was modified in this
phase.

### Step 127 — the two hard constraints, re-verified by execution

Two further model-free runs on **this revision's** source, same command, same seed:

| Re-verified fact | Value |
|---|---|
| ground-truth manifest SHA-256 | `6bdf41d983926c72b1410d6df090e39eb299f158e6b9713928605f6d0b7617a7` — **identical to the baseline digest**, so the policy-text change does not reach the manifest at all |
| `TC-7`, two runs on the revision | **byte-identical** (`cmp` clean) |
| `VC-1` zero diff | **PASS**, same figures: `4557/36272 = 0.12563409792677546` both sides; `dollars_at_risk` `207653888` both sides; **4 of 4** answer fields, **14 of 14** manifest fields |
| `VC-2` | **PASS** — 3 of 3 evaluations identical |
| six definitions vs manifest | **PASS** — 6 of 6 exact |
| six-rate figures | 26.20 / 23.35 / 20.08 / 15.47 / 12.56 / 7.25 %, **unchanged to two decimals**; ordering strictly descending; spread **3.62x** within `[2.87, 4.05]` |
| run status | exit 0; **6 passed, 0 failed, 5 skipped** |
| whole run output | `diff` of the two logs, with only the run identifier normalised, is **empty** |

### Step 128 — the controls

| # | Control | Result |
|---|---|---|
| 1 | a verbatim quotation of the policy span yields no bare figure | `_figure_tokens(span) == ()` and `_unmarked_figures('quoted: "…"') == ()` |
| 2 | the span is **lifted**, not composed | asserted as a substring of a generated `body_text`, with a non-vacuity assertion that the world carries documents at all |
| 3 | the listing still yields its three ordinals | `('1', '5', '5')` — row 29 recorded as open, with the blocking digest asserted separately |
| 4 | **the tokeniser gained no exclusion** | `_PROVENANCE_REFERENCES == (_SECTION_REFERENCE, _VERSION_REFERENCE)`, asserted **by identity**, and the space-separated `CARC 197` **still yields `('197',)`** — so the repair cannot have been achieved by forgiving it |
| 5 | every form step 117 marked Aligned stays Aligned | 97 paired measurements, step 129 |
| 6 | every earlier revision's controls re-run by name | `test_every_gate_revision_7_control_still_holds` calls revision 6's aggregator, which reaches 1–5 through its own last line |

### Step 129 — both directions, every shape

Measured on **two trees** — a `git archive` export of `d1f29cc` and the work tree — by one
probe script run once per tree and the outputs diffed, plus a second full enumeration of
the real tool results run and diffed the same way. **97 measured outcomes in the paired
probe: 73 tokeniser shapes, 6 real tool-result measurements and 18 whole-gate shapes**,
plus a separate full enumeration of all four tool results (both `query_metric`
renderings included) whose whole output differs between the trees in **exactly two
lines** — the quoted span and its figure tokens. The gate shapes are measured through
the tree's own runtime fixture (`render_markers` + `assemble_governed_answer` +
`validate_governed_answer`) and never a planted gate input.

**EXACTLY ONE of the 97 moved, in the intended direction. Nothing moved toward refusal.
Nothing outside the policy span moved at all.**

| Shape | `d1f29cc` | this revision | Verdict |
|---|---|---|---|
| **`search_policy`'s real result** | **`('197',)`** | **`()`** | **FIXED — the one intended move** |
| the real quoted span | `… CARC 197 …` | `… CARC-197 …` | the text, at source |
| hand-typed `adjudicated under CARC 197 …` | `('197',)` | `('197',)` | **Unchanged — proof there is no seventh exclusion** |
| hand-typed `adjudicated under CARC-197 …` | `()` | `()` | Unchanged — clause C already covered this spelling |
| `list_metrics`' real result | `('1', '5', '5')` | `('1', '5', '5')` | **Unchanged — row 29 still open** |
| `query_metric` rate / money (the enumeration diff) | `('10.6%',)` / `('$0.0M',)` | same | Unchanged — only the presented figure, both renderings |
| `traverse_graph` | `()` | `()` | Unchanged |
| `GOVERNED_CONSTRAINTS` | `('11.2%',)` | same | Unchanged |
| `_PROVENANCE_REFERENCES` | the two rules | the same two | **Unchanged** |
| the whole version family (26 shapes: `version 4.2`, `(version 4.2)`, `Version`, `VERSION`, the wrap, the four narrowness controls, `subversion`/`cross-version`/`conversion`, `versions`/`v.`/`rev`/`revision`, and the four syntactic-bound shapes) | unchanged | unchanged | **Unchanged, every one** |
| the whole section family (11 shapes) | unchanged | unchanged | **Unchanged, every one** |
| the percentage (7), currency (7), date and bare (10) families | unchanged | unchanged | **Unchanged, every one** |
| every identifier exclusion (5 shapes) | unchanged | unchanged | **Unchanged, every one** |
| `rate-11.2`, the lowercase hyphen join | `()` | `()` | **RESIDUAL, row 27, open and recorded. Unattempted** |
| run 3's recorded answer | ACCEPT | ACCEPT | **Unchanged by all seven revisions** |
| run 4's recorded answer | REFUSE check 1, `'$2.1M'` | same | Unchanged — the model's own disobedience, still pinned |
| run 4 minus the repeated amount | ACCEPT | ACCEPT | Unchanged |
| run 3 + run 4's version sentence | ACCEPT | ACCEPT | Unchanged — revision 6's fix intact |
| that splice + an uncited `9.4` | REFUSE check 1, `'9.4'` | same | Unchanged |
| run 2's fragment, relaxed / strict | ACCEPT / REFUSE check 4 | same | Unchanged, same detail |
| recorded live prose | ACCEPT | ACCEPT | Unchanged |
| **R-11** — `Root cause: HS0007 failed to notify, e.g. The lines rest on absence finding [3] and policy citation [4].` | **ACCEPT** | **ACCEPT** | **AN ACCEPTED LIMIT, NOT ATTEMPTED, UNCHANGED IN BOTH DIRECTIONS** |
| **R-21 ×8** — the quoted shape plus every one of the seven openers | **ACCEPT** | **ACCEPT** | **AN ACCEPTED LIMIT, NOT ATTEMPTED, UNCHANGED IN BOTH DIRECTIONS** |
| a later labelled sentence citing nothing (R-15) | REFUSE check 4, naming the sentence | same | Unchanged |

**Step 117's enumeration, re-run.** Rows 1–26 and 28 stay **Aligned** — measured above,
not assumed. Row **27** (the lowercase hyphen join) **stays open and recorded**, unchanged.
Row **29** (the `definition <n>` ordinals) **stays OPEN**, with the blocking prompt digest
now measured and asserted. Row **30** (the space-separated reason code) moves from **Open**
to **closed at source** — and closed without the tokeniser learning anything, which
control 4 and mutation 2 below both prove.

### Negative control for the revision itself

Measured on two `/tmp` copies of the revision, each with one mutation, running
`tests/harnesses/test_governed_surface.py` (82 tests) from inside the copy.

| Mutation | Tests that fail | Which |
|---|---|---|
| the hyphen reverted in `generator.py` (back to `CARC 197`) | **4** | `…generated_policy_joins_its_reason_code_to_its_prefix` (naming the live body text), `…prompt_mismatch_audit_after_the_policy_code_is_joined`, and both aggregators |
| a **seventh exclusion** added to the tokeniser (`_REASON_CODE_REFERENCE` over the word `carc`), which would forgive the separated spelling instead of repairing it | **5** | `…both_provenance_rules_are_read_at_one_site`, `…generated_policy_joins_its_reason_code_to_its_prefix` (on both the identity assertion and the still-a-figure assertion), `…prompt_mismatch_audit…`, and both aggregators |

The second mutation is the one that matters: it makes "the repair is at source, not another
excuse" a **tested** property rather than a claim in prose.

### Step 130 — the whole default selection, then lint and types, in the real work tree

| Step | Result |
|---|---|
| `.venv/bin/python -m pytest -q` in the **work tree** | **791 passed, 6 deselected**, 0 failed, **950.44 s**, exit 0. 791 = gate revision 6's 788 + this revision's **3** new tests. The source bytes were verified **identical before and after** the run (`md5sum` of both changed files: `96a29166…` and `f380dd71…`), so the numbers come from a run whose tree never moved under it |
| `tests/harnesses/test_governed_surface.py` alone | **82 passed** (79 + 3) |
| `.venv/bin/ruff check meaninggate tests` | **All checks passed!** |
| `.venv/bin/ruff format --check meaninggate tests` | **184 files already formatted** |
| `.venv/bin/mypy meaninggate` | **no issues found in 93 source files** |
| **Both prompt digests** | **Unchanged, byte-identical.** `CANONICAL_GOVERNED_PROMPT_SHA256` = `2c27f64511cd115ee3fa871a4fb97f3d4b375f14444feca02c65860e76930c18`, `UNGOVERNED_PROMPT_SHA256` = `f116574216fb232c6ab721420c7600f4e0d8c7d3a3c41370f04d2783eeb3dfb7`, asserted green by `test_canonical_and_ungoverned_prompts_are_unchanged`. **Nothing was re-pinned**, which is exactly why step 125 did not land |
| `meaninggate/harnesses/question.py` | **Untouched.** `git diff d1f29cc -- …/question.py` is empty |
| `meaninggate/harnesses/governed.py` | **Untouched.** `git diff d1f29cc` is empty — no check, no tokeniser rule and no prompt text changed in this revision |
| `meaninggate/verification/reference_six_denial_rates.py` | **Untouched.** The digest pin undisturbed |
| No new default-suite live call | **Confirmed.** Every new test runs against the generated world and the recorded ledger; no credentials, no model access, no spend |
| Caches | `__pycache__` removed under `meaninggate/` and `tests/` only; `ruff` and `mypy` run with `--cache-dir /tmp/…`. **Nothing under `aidlc/` was deleted.** All `/tmp` copies removed |

### Fixtures updated, with their old and new values

| File | Fixture | Old | New |
|---|---|---|---|
| `meaninggate/synthetic_data/generator.py:394` | the generated policy body | `"under CARC 197 indicates the notification was absent."` | `"under CARC-197 indicates the notification was absent."` (plus a comment stating why the spelling is load-bearing) |
| `tests/harnesses/test_governed_surface.py` | `test_the_two_residual_prompt_mismatches_are_recorded_not_fixed` | asserted `"CARC 197" in policy_result` and `tokens(policy_result) == ("197",)` | renamed to `test_the_prompt_mismatch_audit_after_the_policy_code_is_joined`; asserts `"CARC-197" in policy_result`, `"CARC 197" not in policy_result`, `tokens(policy_result) == ()`, **and** that the separated spelling still yields `("197",)` |
| `tests/harnesses/test_governed_surface.py` | `test_every_gate_revision_6_control_still_holds` | called the old test name | calls the new one |
| `…/runner/code-generation/source-manifest.json` | `writes` | 93 paths, no `generator.py` | 94 paths; `meaninggate/synthetic_data/generator.py` added in sorted position, beside the `synthetic_data/warehouse.py` entry already there |

**No assertion was weakened.** The one assertion whose property genuinely no longer holds —
`tokens(policy_result) == ("197",)` — was replaced by the property that replaced it
(`== ()`) **plus** a new assertion that the old property still holds for the old spelling,
which is strictly more than was there before. `traceability.json` is unchanged: this
revision adds controls to modules its rows already name and introduces no upstream id.

### What this revision wrote

| File | Change |
|---|---|
| `meaninggate/synthetic_data/generator.py` | the policy body's reason code hyphen-joined to its prefix, with a comment carrying the reason, the `TC-7` argument and the one-character-for-one note. **Nothing else in the file** |
| `tests/harnesses/test_governed_surface.py` | the step-117 audit test restated and renamed; **three** new tests — the step-124 source control with its four no-seventh-exclusion assertions, the step-125 blocker (`…listing_ordinals_sit_inside_the_pinned_prompt`), and the revision-7 aggregator |

**HARD STOP — "COMMIT — human (gate revision 7)".** The developer did not commit.

**What the next live run should know.** The ladder is untouched at 3 of 3. Row 30 — the
space-separated `CARC 197` a model quoting its own citation would copy — is closed at
source, and the tokeniser is byte-identical to `d1f29cc`. **Row 29 is still open**: the
`list_metrics` listing still describes three metrics by ordinal, a model paraphrasing it
can still write a bare `1` or `5`, and check 1 will still refuse it. That is the single
most likely remaining cause of a fourth refusal, and closing it needs one human decision —
re-pin `CANONICAL_GOVERNED_PROMPT_SHA256` from `2c27f645…` to `6ec887ef…`, with the one
changed region documented the way the previous re-pin was. The six earlier limits stay open
and unattempted: a marker separated from its figure by two or more whitespace characters;
R-11; R-21; a differently-cased label invisible to the labelled rule; the lowercase hyphen
join; and the syntactic (not typed) bound both provenance exclusions share.

## Gate revision 8 (Request Changes, 2026-10-08)

**Same attempt, continuing in code-generation.** The ladder stays exhausted at 3 of 3.
Phases 1–14 are committed through `63e39a3`. Plan steps 131–138 ran. The developer did
not commit, and ran no `git add`, `git stash` or branch operation.

**Row 29 is closed at source, and the prompt digest the human authorised was re-pinned
with all three parts of the precedent recorded.** One thing is reported rather than
hidden: the digest that landed is **not** the `6ec887ef…` gate revision 7 predicted. See
"The one discrepancy" below — it is a wording difference, and the byte arithmetic is
shown so the difference is auditable rather than asserted.

### Step 131 — the old digest reproduced FIRST, before any edit

Computed on the `63e39a3` tree (work tree clean: `git status --porcelain -- meaninggate
tests` empty), by a probe that imports the test module's own
`_canonical_governed_prompt` and hashes its return value **without reading the pinned
constant**:

| Measured at `63e39a3` | Value |
|---|---|
| `CANONICAL_GOVERNED_PROMPT_SHA256`, recomputed | `2c27f64511cd115ee3fa871a4fb97f3d4b375f14444feca02c65860e76930c18` |
| its byte length | **4,982** |
| the pin in the file | the identical string — **REPRODUCED** |
| `UNGOVERNED_PROMPT_SHA256`, recomputed | `f116574216fb232c6ab721420c7600f4e0d8c7d3a3c41370f04d2783eeb3dfb7`, 1,503 bytes |

The pin was correct, so the rest of the phase was safe to run.

### Step 132 — row 29, closed at source

`meaninggate/semantic_layer/definitions.py` now NAMES the neighbouring metric in the
three model-facing `numerator_description` strings that step 123 identified, instead of
numbering it. Each carries a comment stating why the spelling is load-bearing. Comments
and internal docstrings were **not** touched — `eligibility.py:132`, `eligibility.py:193`
and `terms.py:110` still say "definition 1's" and "definition 5", which is correct:
nothing renders them, measured in step 123.

| Site | Old | New |
|---|---|---|
| `DEFINITION_TWO.numerator_description` | `… smaller than definition 1's.` | `… smaller than that of naive_header_with_front_end_rejections.` |
| `DEFINITION_FOUR.numerator_description` | `… the whole gap between this and definition 5.` | `… the whole gap between this and first_pass_line_denial_rate.` |
| `DEFINITION_SIX.numerator_description` | `SHARES ITS DENOMINATOR with definition 5: …` | `SHARES ITS DENOMINATOR with first_pass_line_denial_rate: …` |

`exclusion_descriptions` carried no ordinal and needed no change; the measured figure
tokens of the real `list_metrics` result go from `('1', '5', '5')` to `()`.

### Step 133 — the prompt diff, enumerated line by line

Old and new canonical prompts written to files and diffed. **30 lines before and 30
after; exactly three lines differ; each has exactly one changed region; every one is a
line step 132 intended to change.** All three are inside tool result 1, the
`list_metrics` listing.

| Prompt line | The metric row it is | One changed region |
|---|---|---|
| 15 | `header_grain_with_duplicates_and_reversals` | `smaller than `**`definition 1'`**`s.` → `smaller than `**`that of naive_header_with_front_end_rejection`**`s.` (470 → 502 bytes, **+32**) |
| 17 | `line_grain_excluding_reversals_and_duplicates` | `gap between this and `**`definition 5`**`.` → `… and `**`first_pass_line_denial_rate`**`.` (485 → 500 bytes, **+15**) |
| 19 | `authorization_defect_slice` | `SHARES ITS DENOMINATOR with `**`definition 5`**`:` → `… with `**`first_pass_line_denial_rate`**`:` (476 → 491 bytes, **+15**) |

Unchanged: lines 1–14, 16, 18, 20–30 — every system-prompt line, both constraint
clauses, `_IDENTIFIER_GUIDANCE`, the other four listing rows, tool call 2 and its
result, and the question. **4,982 + 62 = 5,044 bytes**, which is the new prompt's
measured length.

### Step 134 — the re-pin, with the three-part justification in the comment

`CANONICAL_GOVERNED_PROMPT_SHA256` =
**`999c41e31dfb7a4ba439ea7c126c649ef0d5a047a5324483da100e0925b1b1d5`** (5,044 bytes).

The note at `tests/harnesses/test_governed_surface.py:405` was **extended, not
replaced**: the R-2 re-pin's three lines stand unchanged above a second block recording
(1) the reproduced old digest and its byte count, (2) the three differing lines with
their substitutions and per-line byte deltas plus the `+62` arithmetic, and (3) that
`governed.py` is unchanged and `UNGOVERNED_PROMPT_SHA256` did not move. The file now
carries both re-pins and both reasons.

**The one discrepancy, stated rather than buried.** Gate revision 7 predicted
`6ec887ef2816037d2db75cb5fa68dba7d04312805df912d618d7f3fb2db49bc5` at 5,055 bytes, from
a `/tmp` trial whose exact replacement wording was never recorded. The shipped wording
adds **+62** bytes (32 + 15 + 15, each shown above); the prediction implies **+73**. The
11-byte gap is wording, not scope: the diff is three lines and no more, and no attempt
was made to reverse-engineer the wording that would reproduce the predicted hash —
authoring text to hit a digest is the behaviour this pin exists to prevent. The digest
recorded is the measured one.

### Step 135 — `UNGOVERNED_PROMPT_SHA256` did NOT move

| Measured | `63e39a3` | this revision |
|---|---|---|
| `UNGOVERNED_PROMPT_SHA256` | `f116574216fb232c6ab721420c7600f4e0d8c7d3a3c41370f04d2783eeb3dfb7` | **identical** |
| its byte length | 1,503 | **1,503** |

Byte-identical, as it must be: the ungoverned harness never calls `list_metrics`, so no
definition text reaches its prompt. The change did not reach past row 29.

### Step 136 — the hard constraints, re-verified by execution

Two model-free runs of this revision's source (`python -m meaninggate --model-free`), in
a `/tmp` copy of the work tree so the workspace is never written to, same seed 7:

| Re-verified fact | Value |
|---|---|
| ground-truth manifest SHA-256 | `6bdf41d983926c72b1410d6df090e39eb299f158e6b9713928605f6d0b7617a7`, 2,246 bytes — **identical to the baseline digest**, so the definition-text change does not reach the manifest at all |
| `TC-7`, two runs | **byte-identical** — `cmp` clean between the two runs' manifests, and the two whole-run outputs `diff` empty once the run identifier is normalised |
| `VC-1` zero diff | **PASS** — `governed_denial_rate` manifest `4557/36272 = 0.12563409792677546` vs governed `4557/36272 = 0.12563409792677546`; `dollars_at_risk` manifest `207653888` vs governed `207653888`; `root_cause_relation` and `accountable_party_identifier` agree; **4 of 4 answer fields compared, 14 of 14 manifest fields accounted for** |
| `VC-2` | **PASS** — 3 of 3 evaluations identical in every field |
| six definitions vs manifest | **PASS** — 6 of 6 numerators and denominators match exactly (`5240/20000`, `4497/19257`, `8012/39903`, `5611/36272`, `4557/36272`, `2628/36272`) |
| six-rate band | 26.20 / 23.35 / 20.08 / 15.47 / 12.56 / 7.25 %, each within 1 point of the reference figures; ordering strictly descending; spread **3.62x** within `[2.87, 4.05]` — **unchanged to two decimals** from gate revisions 7 and 6 |
| `VC-4` both directions | **PASS** — each of the three seeded violation shapes rejected alone, and the clean world accepted |
| run status | exit 0; **6 checks passed, 0 failed, 5 skipped** |

### Step 137 — controls, and both directions over 122 shapes

Measured on **two trees** — a `git archive` export of `63e39a3` and the work tree — by
one probe script run once per tree with that tree's own cwd and `PYTHONPATH`, and the two
outputs diffed. The probe hard-codes its prose shapes and imports only module-level
constants and private functions that exist in both trees, so the renamed tests cannot
make it disagree with itself. **122 measured outcomes: 72 tokeniser shapes across seven
families, 2 rule-set identity measurements, 11 real tool-result measurements, 30
whole-gate outcomes through the tree's own runtime fixture, 6 prompt measurements, and
`governed.py`'s own digest.**

**EXACTLY 8 of the 122 lines moved, and they are three facts, all in the intended
direction. Nothing moved toward refusal. Nothing outside the `list_metrics` listing
moved at all.**

| Shape | `63e39a3` | this revision | Verdict |
|---|---|---|---|
| **`list_metrics`' real result, figure tokens** | **`('1', '5', '5')`** | **`()`** | **FIXED — the intended move** |
| `list_metrics`' real result, unmarked figures | `('1', '5', '5')` | `()` | same fact at check 1's granularity |
| the listing carries `definition 1's` | `True` | `False` | the text, at source |
| **the pinned prompt's digest / bytes** | `2c27f645…` / 4,982 | **`999c41e3…` / 5,044** | **the authorised re-pin** |
| the pinned prompt carries `definition 1's` | `True` | `False` | the payoff, in the real bytes |
| the listing lifted OUT of the pinned prompt, unmarked figures | `('1', '5', '5')` | `()` | **nothing left for check 1 to refuse** |
| hand-typed `it is smaller than definition 1's denominator` | `('1',)` | `('1',)` | **Unchanged — proof there is no eighth exclusion** |
| hand-typed `SHARES ITS DENOMINATOR with definition 5` | `('5',)` | `('5',)` | **Unchanged — same proof** |
| hand-typed `the whole gap between this and definition 5` | `('5',)` | `('5',)` | **Unchanged — same proof** |
| the two new phrasings, hand-typed | `()` | `()` | Unchanged — they were never figures |
| `_PROVENANCE_REFERENCES` | the two rules, by identity | the same two | **Unchanged**; count 2 both sides |
| `governed.py` SHA-256 | `e95fb1df841f5c0c5110925f67d3a6ae6484519721170bca9686c9e575385ac1` | **identical** | **UNTOUCHED** |
| `UNGOVERNED_PROMPT_SHA256` / bytes | `f1165742…` / 1,503 | identical | **Unchanged** |
| `search_policy`'s real result | `()` | `()` | Unchanged — revision 7's repair intact |
| `query_metric` rate / money, real results | `('10.6%',)` / `('$0.0M',)` | same | Unchanged — only the presented figure |
| `traverse_graph` real result | `()` | `()` | Unchanged |
| `GOVERNED_CONSTRAINTS` | `('11.2%',)` | same | Unchanged |
| the version family (26 shapes: `version 4.2`, `(version 4.2)`, `Version`, `VERSION`, the double-space wrap, `subversion`/`cross-version`/`conversion`/`versioned`/`reversion`, `versions`/`v.`/`rev`/`revision`, `version-4.2`/`version_4.2`/`xversion`, and the real listing and rate spellings) | unchanged | unchanged | **Unchanged, every one** |
| the section family (11 shapes) | unchanged | unchanged | **Unchanged, every one** |
| the percentage (7), currency (7), date-and-bare (10) families | unchanged | unchanged | **Unchanged, every one** |
| the identifier exclusions (5 shapes), incl. `CARC 197` → `('197',)` | unchanged | unchanged | **Unchanged — no seventh exclusion either** |
| `rate-11.2`, the lowercase hyphen join | `()` | `()` | **RESIDUAL, row 27, open and recorded. Unattempted** |
| run 3's recorded answer | ACCEPT | ACCEPT | **Unchanged by all eight revisions** |
| run 4's recorded answer | REFUSE check 1, `'$2.1M'` | same | Unchanged — the model's own disobedience, still pinned |
| run 4 minus the repeated amount | ACCEPT | ACCEPT | Unchanged |
| run 3 + run 4's version sentence | ACCEPT | ACCEPT | Unchanged — revision 6's fix intact |
| that splice + an uncited `9.4` | REFUSE check 1, `'9.4'` | same | Unchanged |
| run 2's fragment, relaxed / strict | ACCEPT / REFUSE check 4 | same | Unchanged, same detail |
| recorded live prose | ACCEPT | ACCEPT | Unchanged |
| R-15, R-14 ×2, the mention with no claim behind it, the one and two genuine labelled claims, both case-only lead-ins, the four abbreviation forms, the root cause ending in a figure | unchanged | unchanged | **Unchanged, every one** |
| **R-11** — `Root cause: HS0007 failed to notify, e.g. The lines rest on absence finding [3] and policy citation [4].` | **ACCEPT** | **ACCEPT** | **AN ACCEPTED LIMIT, NOT ATTEMPTED, UNCHANGED IN BOTH DIRECTIONS** |
| **R-21 ×8** — the quoted shape plus every one of the seven openers | **ACCEPT** | **ACCEPT** | **AN ACCEPTED LIMIT, NOT ATTEMPTED, UNCHANGED IN BOTH DIRECTIONS** |
| **row 27** — the lowercase hyphen join | **`()`** | **`()`** | **AN ACCEPTED LIMIT, NOT ATTEMPTED, UNCHANGED IN BOTH DIRECTIONS** |

**The controls, by number.**

| # | Control | Result |
|---|---|---|
| 1 | the listing yields no bare ordinal | `_figure_tokens(listing) == ()` and `_unmarked_figures(listing) == ()`, on the REAL registry rendering |
| 2 | the same, in the bytes the model is actually sent | the listing lifted out of the pinned prompt by line prefix — all seven metrics — yields `()`, with `(version 4.2)` still present in it |
| 3 | **the tokeniser gained no exclusion** | `_PROVENANCE_REFERENCES == (_SECTION_REFERENCE, _VERSION_REFERENCE)`, asserted **by identity**, and all three ordinal spellings **still yield their figure** |
| 4 | `governed.py` untouched | `git diff 63e39a3 -- …/governed.py` empty; digest identical in the paired probe |
| 5 | row 30 still closed | `search_policy`'s real result still `()`, and `CARC 197` still `('197',)` |
| 6 | every form step 117 marked Aligned stays Aligned | 122 paired measurements above |
| 7 | every earlier revision's controls re-run by name | `test_every_gate_revision_8_control_still_holds` calls revision 7's aggregator, which reaches 1–6 through its own last line |

**Step 117's enumeration, re-run.** Rows 1–26 and 28 stay **Aligned** — measured above,
not assumed. Row **27** (the lowercase hyphen join) **stays open and recorded**,
unchanged and unattempted. Row **29** (the `definition <n>` ordinals) moves from **Open**
to **closed at source**. Row **30** stays **closed at source**. **Row 27 is now the only
open row in the enumeration.**

### Negative control for the revision itself

Measured on two `/tmp` copies of the revision, each with one mutation, running
`tests/harnesses/test_governed_surface.py` (83 tests) from inside the copy.

| Mutation | Tests that fail | Which |
|---|---|---|
| **one** of the three ordinals reverted in `definitions.py` (back to `definition 5`) | **6** | `…prompts_are_unchanged` (the re-pinned digest), `…prompt_mismatch_audit_after_the_listing_names_its_metrics`, `…listing_names_its_metrics_inside_the_repinned_prompt`, and all three aggregators |
| an **eighth exclusion** added to the tokeniser (`_DEFINITION_REFERENCE` over the word `definition`) with the ordinals left in place — the alternative repair, which would forgive the bare number instead of removing it | **8** | `…both_provenance_rules_are_read_at_one_site` (the identity assertion), `…generated_policy_joins_its_reason_code_to_its_prefix`, `…prompt_mismatch_audit…`, `…repinned_prompt`, `…prompts_are_unchanged`, and all three aggregators |

The second mutation is the one that matters: a tokeniser taught to forgive `definition 5`
would also make `list_metrics` yield `()` and would look like success. It fails, so "the
repair is at source, not an eighth excuse" is a **tested** property and not prose.

### Step 138 — the whole default selection, then lint and types, in the real work tree

| Step | Result |
|---|---|
| `.venv/bin/python -m pytest -q` in the **work tree** | **792 passed, 6 deselected**, 0 failed, **949.26 s**, exit 0. 792 = gate revision 7's 791 + this revision's **1** new test (the revision-8 aggregator; the two row-29 tests were restated in place, not added). The source bytes were verified **identical before and after** the run (`md5sum` of both changed files: `33f17195…` and `be4d19b3…`), so the numbers come from a run whose tree never moved under it |
| `tests/harnesses/test_governed_surface.py` alone | **83 passed** (82 + 1) |
| `.venv/bin/ruff check meaninggate tests` | **All checks passed!** |
| `.venv/bin/ruff format --check meaninggate tests` | **184 files already formatted** |
| `.venv/bin/mypy meaninggate` | **Success: no issues found in 93 source files** |
| `CANONICAL_GOVERNED_PROMPT_SHA256` | **RE-PINNED, with the three-part justification**: `999c41e31dfb7a4ba439ea7c126c649ef0d5a047a5324483da100e0925b1b1d5`, asserted green by `test_canonical_and_ungoverned_prompts_are_unchanged` |
| `UNGOVERNED_PROMPT_SHA256` | **Unchanged, byte-identical**: `f116574216fb232c6ab721420c7600f4e0d8c7d3a3c41370f04d2783eeb3dfb7` |
| `meaninggate/harnesses/governed.py` | **Untouched.** `git diff 63e39a3` is empty — no check, no tokeniser rule and no prompt text changed in this revision |
| `meaninggate/harnesses/question.py` | **Untouched.** `git diff 63e39a3` empty |
| `meaninggate/verification/reference_six_denial_rates.py` | **Untouched.** The digest pin undisturbed |
| the warehouse's cryptic column names | **Untouched, unexamined, unrenamed** (`VC-7`) |
| No new default-suite live call | **Confirmed.** Every changed and new test runs against the generated world and the recorded ledger; no credentials, no model access, no spend |
| Caches | `__pycache__` removed under `meaninggate/` and `tests/` only; `ruff` and `mypy` run with `--cache-dir /tmp/…`; `pytest` run with `-p no:cacheprovider`. **Nothing under `aidlc/` was deleted.** All `/tmp` copies removed |

### Fixtures updated, with their old and new values

| File | Fixture | Old | New |
|---|---|---|---|
| `tests/harnesses/test_governed_surface.py:410` | `CANONICAL_GOVERNED_PROMPT_SHA256` | `2c27f64511cd115ee3fa871a4fb97f3d4b375f14444feca02c65860e76930c18` (4,982 bytes) | `999c41e31dfb7a4ba439ea7c126c649ef0d5a047a5324483da100e0925b1b1d5` (5,044 bytes), with the extended three-part note above it |
| `tests/harnesses/test_governed_surface.py` | `test_the_prompt_mismatch_audit_after_the_policy_code_is_joined` | asserted `"definition 1's" in listing`, `"definition 5" in listing` and `tokens(listing) == ("1", "5", "5")` | renamed `…after_the_listing_names_its_metrics`; asserts the ordinals are **absent**, the three new phrasings **present**, `tokens(listing) == ()`, **and** that all three ordinal spellings still yield their figure |
| `tests/harnesses/test_governed_surface.py` | `test_the_listing_ordinals_sit_inside_the_pinned_prompt` | asserted `"definition 1's" in prompt` and `"definition 5" in prompt` — the blocker | renamed `test_the_listing_names_its_metrics_inside_the_repinned_prompt`; asserts the ordinals are out of the real prompt, the new phrasings are in it, **the listing lifted out of the pinned prompt yields no unmarked figure**, and `_PROVENANCE_REFERENCES` is unchanged by identity |
| `tests/harnesses/test_governed_surface.py` | `test_every_gate_revision_6_control_still_holds`, `…_7_…` | called the old audit-test name | call the new one |
| `…/runner/code-generation/source-manifest.json` | `writes` | 94 paths, no `semantic_layer/definitions.py` | 95 paths; `meaninggate/semantic_layer/definitions.py` added in sorted position between `runner/world_stages.py` and `six_definitions.py` |

**No assertion was weakened.** The two assertions whose property genuinely no longer
holds — `"definition 1's" in listing` and `tokens(listing) == ("1","5","5")` — were
replaced by the properties that replaced them (`not in`, `== ()`) **plus** three new
assertions that the old property still holds for the old spelling, plus the
lifted-from-the-prompt check that is strictly stronger than the one it replaced: the
previous test measured only that the ordinals were present in the prompt, this one
measures that the listing as the model receives it hands check 1 nothing at all.
`traceability.json` is unchanged: `meaninggate/semantic_layer/definitions.py` is already
a target row (`NFR4.1`), and this revision introduces no upstream id.

### What this revision wrote

| File | Change |
|---|---|
| `meaninggate/semantic_layer/definitions.py` | the three model-facing `numerator_description` strings name their neighbouring metric instead of numbering it, each with a comment carrying the reason. **Nothing else in the file**; no comment, docstring or predicate touched |
| `tests/harnesses/test_governed_surface.py` | the governed prompt digest re-pinned with the extended three-part note; the step-117 audit test and the step-125 blocker test restated and renamed; **one** new test, the revision-8 aggregator |
| `…/runner/code-generation/source-manifest.json` | one path added |

**HARD STOP — "COMMIT — human (gate revision 8)".** The developer did not commit.

**What the next live run should know.** The ladder is untouched at 3 of 3. Both prompt
mismatches of step 117's audit are now closed **at source**, and the tokeniser is
byte-identical to `63e39a3` — `governed.py` has not changed since gate revision 6. The
`list_metrics` listing a model reads before its first query now names its metrics, so
there is no bare ordinal in the prompt for a paraphrase to copy, and the one remaining
open row of the enumeration is **row 27**, the lowercase hyphen join, which is a false-
**acceptance** and therefore cannot cause a refusal. The accepted limits are unchanged
and unattempted: a marker separated from its figure by two or more whitespace
characters; R-11; R-21; a differently-cased label invisible to the labelled rule; row
27's lowercase hyphen join; and the syntactic (not typed) bound both provenance
exclusions share. The one judgement the human may want to revisit is the digest value:
`999c41e3…` is what the shipped wording measures, where gate revision 7 predicted
`6ec887ef…` from an unrecorded trial wording.

## Gate revision 9 (Request Changes, 2026-10-16)

**Entered by a human-directed jump from Build and Test.** The ladder stays exhausted at
3 of 3; a jump consumes none of it. Phases 1–15 are committed through `6bb9d5d`. Plan
steps 139–147 ran. The developer did not commit, and ran no `git add`, `git stash` or
branch operation.

**Live run 5 failed on R-22, and live run 4 failed identically — a reproducible pattern,
not a one-off.** Both clean clones passed (792 tests each, Python 3.12.13 and 3.11.15,
`LC-2` confirmed). Check 1's marker rule now excuses a figure that is byte-identical to
one the same answer has already cited earlier, and runs 4's and 5's refusals at check 1
are closed.

**One thing is reported rather than hidden, and it contradicts what step 142
expected.** Step 142 says runs 4 and 5 "both become ACCEPT". Run 4 does. **Run 5 does
not**: its check-1 refusal is closed and **check 4 then refuses it**, because run 5
stated its cause in two sentences and left the policy-citation marker in the second. See
step 146 below. That refusal was never observable before this revision, because the run
died at check 1 first.

### The defect, and why it took two live runs to be admitted as one

The recurring class is *the check enforces something the prompt's intent does not
require*. Here clause A's **literal** text does require it:

> Never state a figure you did not retrieve: every number, percentage, amount or date
> you write must be a presented figure copied exactly from a tool result and followed
> immediately by that result's marker, for example 11.2% [1].

which is why step 120 pinned run 4's repeated `$2.1M` as the model disobeying and why
the developer, the reviewer and the orchestrator all agreed. Two consecutive live runs
of the same model writing the same shape is what changed the reading: a human reader
calls "That $2.1M is billed (charged) dollars" a reference to an already-cited figure,
not a new quantity claim.

**The repair is principled rather than permissive.** A figure byte-identical to one
already cited earlier in the same answer introduces no unverified quantity: the earlier
occurrence was matched against the tool's presented string by check 5, so the repeat
asserts nothing check 5 has not already verified, and check 5's `presented_anywhere`
half still holds the repeat itself to a string some governed tool produced. The rule is
"a figure already cited in this answer need not be re-cited", not "a figure may go
uncited" — and unlike the lexical judgements that defeated R-11 and step 92 it is exact
and mechanical.

### Step 139 — failing-first, on the live prose

`RECORDED_RUN_5_BACK_REFERENCE_SENTENCE` is run 5's second sentence verbatim from
`construction/build-and-test/evidence/live-run-5-raw.txt`, reflowed out of the
composer's display wrap. `RUN_3_WITH_RUN_5_BACK_REFERENCE` splices it into run 3's
accepted answer in the place run 5 wrote it — directly after a cited `$2.1M [2]` — so
exactly one thing changes and the refusal is attributable to the uncited repeat alone.
The fixture is a **runtime** one (`_runtime_gate_input` → `render_markers` +
`assemble_governed_answer`), never `_planted_gate_input`.

Refused at `6bb9d5d` with the live run's own message:

```
E       meaninggate.harnesses.governed.GovernedAnswerRejected: V1 check 1 failed: the figure '$2.1M' has no marker
meaninggate/harnesses/governed.py:1344: GovernedAnswerRejected
=========================== short test summary info ============================
FAILED tests/harnesses/test_governed_surface.py::test_a_back_reference_to_an_already_cited_figure_is_not_a_new_claim
1 failed, 87 deselected in 2.06s
```

### Step 140 — the rule, at check 1's loop

`meaninggate/harnesses/governed.py`, `_uncited_figures`, read **once** by check 1:

```python
def _uncited_figures(
    figures: tuple[tuple[str, tuple[str, ...]], ...],
) -> tuple[str, ...]:
    uncited: tuple[str, ...] = ()
    cited_earlier: set[str] = set()
    for token, markers in figures:
        if markers:
            cited_earlier.add(token)
        elif token not in cited_earlier:
            uncited += (token,)
    return uncited
```

Order comes from `_figures_with_markers`, which already returns its entries in prose
order, so "already cited earlier" is read off the entries already seen. **One traversal;
no second pass was introduced** — and that is why the rule takes the **entries** rather
than the prose: `validate_governed_answer` already builds them once for check 5 and
hands check 1 the same tuple, so `_figures_with_markers` is called **exactly once** in
the whole validator and **not at all** inside the rule. Both counts are asserted over
the AST in `test_check_1s_rule_has_exactly_one_implementation`.

**One deviation in form, stated plainly.** The plan says "the rule, at check 1's loop".
The loop *is* check 1's — `for token in _uncited_figures(figures): reject(1, …)` — but the
body of it lives in the named function above rather than inline. The reason is single
implementation: roughly forty assertions in the test module read `_unmarked_figures` as
a proxy for what check 1 refuses, and inlining the rule would have forced that helper to
re-express it, giving the rule two implementations that could silently disagree and
leaving every one of those controls misleading. `_unmarked_figures` now delegates, and
`test_check_1s_rule_has_exactly_one_implementation` asserts the structure over the AST:
one `_uncited_figures` call inside `validate_governed_answer`, passed the `figures` name
built above; exactly one `_figures_with_markers` call in the validator and **zero**
inside the rule; and a test helper whose body is a single `return` of the rule applied
to that one traversal.

### Step 141 — four controls, each its own test

| # | Control | Test | Result |
|---|---|---|---|
| **1** | **A figure whose FIRST occurrence is unmarked is still refused, even when a later occurrence is cited** | `test_a_figures_first_occurrence_must_still_carry_its_marker` | **REFUSE check 1, `'$2.1M'`** — the excusal runs forward only; a back-reference cannot precede the thing it refers to, and without this the rule would let an uncited claim be laundered by citing it afterwards. The ordered entries are asserted: `(('12.6%', ('[1]',)), ('$2.1M', ()), ('$2.1M', ('[2]',)))` — the uncited occurrence comes **first**, which is the whole difference from the accepted shape |
| 2 | A figure cited nowhere in the answer is still refused | `test_a_figure_cited_nowhere_in_the_answer_is_still_refused` | REFUSE check 1, `'$2.1M'`; `_unmarked_figures` is `('$2.1M', '$2.1M')` — both occurrences refusable, neither excusing the other |
| 3 | A figure that is not byte-identical is not excused | `test_a_figure_that_is_not_byte_identical_is_not_excused` | REFUSE check 1 on each of `$2.2M`, `$3.1M`, `$2.1B`, `$21M` — one character apart, in a different position each time, and none a substring of `$2.1M` |
| 4 | Check 5 still holds the cited occurrence to the tool's presented string | `test_check_5_still_holds_the_cited_occurrence_to_its_presented_string` | three parts: a misquoted **uncited** repeat (`$2,100,000`) is refused at **check 1** (not byte-identical); the same misquotation **cited** is refused at **check 5** — `the figure '$2,100,000' marked [2] is not what that tool result presented ('$2.1M')`; and an **excused** repeat is still a member of `presented_anywhere`, so the excusal cannot admit a string no governed tool produced |

### Step 142 — run 4's pin, flipped explicitly

`test_the_recorded_run_4_answer_is_pinned`. **Old assertion** (step 120, a refusal):

```python
assert _unmarked_figures(RECORDED_RUN_4_PROSE) == ("$2.1M",)
rejected = _runtime_rejection(RECORDED_RUN_4_PROSE, recorded_ledger)
assert (rejected.check, rejected.detail) == (1, "the figure '$2.1M' has no marker")
```

**New assertion** (acceptance of the whole answer):

```python
assert _unmarked_figures(RECORDED_RUN_4_PROSE) == ()
accepted = _runtime_pass(RECORDED_RUN_4_PROSE, recorded_ledger)
assert accepted.prose == RECORDED_RUN_4_PROSE
assert len(accepted.reference_block_entries) == 4
assert governed_module._figures_with_markers(RECORDED_RUN_4_PROSE)[-2:] == (
    ("$2.1M", ("[2]",)), ("$2.1M", ()),
)
```

**Why.** That pin was honest when written and the measurement has not changed; the
**judgement of its subject** has. Step 120's docstring argued from clause A's literal
text that the repeat was the model's fault, and refused to repair it. Live run 5 wrote
the same shape, and two consecutive runs of the same model repeating a figure it had
just cited is evidence about what the clause's intent asks for. The docstring now quotes
both assertions, records that the pin was honest, and names what changed — the test is
not quietly flipped. `RECORDED_RUN_4_WITHOUT_THE_REPEATED_AMOUNT` stays, because it is
still what isolates revision 6's version figure inside the real answer; it now proves
the answer passes **with** the repeat as well as without it.

### Step 143 — the step-117 enumeration, extended to check 1's MARKER rule

Step 117 audited check 1's **input** — what the tokeniser admits as a figure — against
what the tools hand the model. **It never audited what counts as *cited*.** That
omission is why the sixth instance of the class appeared in the marker rule: nobody had
derived its rules from clause A either. The enumeration below is held as a measured test
(`test_the_marker_rule_audit_against_clause_a`), not as prose.

`_FOLLOWING_MARKERS` is `_MAGNITUDE_SUFFIX + _TRAILING_PUNCTUATION + r"(?:\s?\[\d+\])+"`,
and `_uncited_figures` wraps it. **Six rules. Four mismatches with clause A, of which
one is fixed. Nothing else is touched.**

| Rule | What it permits | Against clause A | Verdict |
|---|---|---|---|
| **M1** — the magnitude suffix | one letter of `_MONEY_MAGNITUDES` (`K k M m B b`), glued to the figure, not followed by an identifier character | the clause asks the figure be "copied exactly". `2.1M [2]` tokenises as `2.1` with the `M` inside the permitted run, so **check 1 accepts a figure that is not copied exactly** | **PERMISSIVE MISMATCH, CLOSED AT CHECK 5.** Measured: the same shape inside run 3's answer is `REFUSE check 5: the figure '2.1' marked [2] is not what that tool result presented ('$2.1M')`. The clause is enforced, one check later. Nothing to fix |
| **M2** — the trailing-punctuation run | `[.,;:!?)'"*` + backtick`]*`, **unbounded** | "followed immediately" is looser here than the clause's words: the run admits the sentence terminators `.`, `!`, `?`, so a marker **beyond a sentence boundary** still cites the figure, and the run has no length bound | **PERMISSIVE MISMATCH, NOT FIXED.** Measured accepted: `12.6%. [1] The exposure is separate.`, `12.6%....... [1]`, `12.6%)))) [1]`. The direction is permissive, it is what makes ordinary English punctuation work, and check 5 still holds the figure to a presented string |
| **M3** — the single-whitespace bound | `\s?` — **at most one** whitespace character before each marker | clause A's own example writes one space and says nothing about how much is allowed | **FALSE-REJECTION MISMATCH, RECORDED AND NOT FIXED** (step 70b, human decision 2026-10-06; restated here). Measured: one space `()`, one newline `()`, **two spaces `('12.6%',)`**, **newline + indent `('12.6%',)`**, **bullet wrap + indent `('12.6%',)`**. This is the defect class's own direction and it stays open by explicit decision |
| **M4** — emphasis | `_EMPHASIS_CHARACTERS` is `*` and a backtick, joined into the punctuation run | clause A says nothing about markup, and its one example carries none. `_` is absent from the set, as are curly quotes, the em dash, and `(` | **FALSE-REJECTION MISMATCH, NEW FROM THIS ENUMERATION, NOT FIXED.** Measured accepted: `*12.6%* [1]`, `**12.6%** [1]`, `` `12.6%` [1] ``, `**12.6%,** [1]` → `()`. Measured **refused**: `_12.6%_ [1]` (markdown's other italic form), `“12.6%” [1]` (curly quotes), `12.6%— [1]` (em dash), `12.6% - [1]`, `12.6% ([1])` (a marker the model parenthesises) → `('12.6%',)` each. Phase 16 fixes one rule; these are reported |
| **M5** — the marker form | `(?:\s?\[\d+\])+`, one or more | it is the clause's own `[1]`, and a figure resting on several results may carry several markers | **NO MISMATCH.** Measured `()` for one marker, two spaced, two glued, and a marker glued to the figure |
| **M6** — the back-reference | an unmarked token byte-identical to one cited **earlier** in the same answer | clause A's **literal** text asks for a marker after every amount, so the mismatch is with the letter; the repair is to the **intent** | **FIXED — THE ONE THING THIS REVISION CHANGES.** Its own permissive cost, stated rather than discovered later: the rule keys on the **token**, so a model that reuses a cited string for a **different** quantity is excused too. Measured: `the rate is 12.6% [1]; imaging is 12.6% of volume` → `()`, and the same inside run 3 moves `REFUSE check 1` → `ACCEPT`. Check 5's `presented_anywhere` keeps the number one a governed tool produced, but **not its meaning**. Narrowing it would require deciding what a sentence means, which is the lexical judgement that defeated R-11 and step 92 |

**The backstop, measured.** A repeat of a string **no** tool presented is still refused
even when an identical earlier occurrence carried a marker: `9.9% [1] and 9.9%` inside
run 3 moves from `REFUSE check 1: the figure '9.9%' has no marker` to `REFUSE check 5:
the figure '9.9%' marked [1] is not what that tool result presented ('12.6%')`. The
refusal **moved checks**; it did not disappear.

### Step 144 — every existing control re-asserted green, by name

`test_every_gate_revision_9_control_still_holds` calls, in order: this revision's seven
tests; check 1's own negative controls — `test_the_relaxed_marker_span_still_refuses_an_
uncited_figure` (the uncited figure, the borrowed marker and the spelled-out magnitude,
three shapes inside it), `test_the_emphasis_relaxation_still_refuses_an_uncited_figure`,
`test_a_magnitude_suffix_or_trailing_punctuation_never_hides_a_marker`,
`test_markdown_emphasis_around_a_figure_never_hides_its_marker`,
`test_check_5_holds_a_figure_only_to_the_markers_that_claim_it`,
`test_the_claiming_marker_rule_still_refuses_every_misquoted_figure`; the
`_SECTION_REFERENCE` and `_VERSION_REFERENCE` families —
`test_a_document_section_reference_is_not_a_claim_quantity`, `test_the_section_
exclusion_still_refuses_every_claim_quantity`, `test_a_metric_version_is_not_a_claim_
quantity`, `test_the_version_exclusion_still_refuses_every_claim_quantity`,
`test_both_provenance_rules_are_read_at_one_site`; step 101's mentions-only refusal
(`test_a_mention_with_no_claim_behind_it_is_still_refused`); run 3's recorded answer
(`test_the_recorded_live_answers_pass_the_whole_gate`, `test_the_recorded_answers_
quote_their_presented_figures_exactly`); run 4's **updated** pin; and
`test_every_gate_revision_8_control_still_holds`, which reaches the check-4 families of
revisions 4, 5 and 8 and through them revisions 1–7. **All green.**

### Step 145 — both directions, every shape

Measured on **two trees** — a `git archive` export of `6bb9d5d` and a `/tmp` copy of the
work tree — by one probe run once per tree and the two outputs diffed. The probe
hard-codes its prose shapes and computes unmarked figures through `_figures_with_markers`
(which exists in both trees) rather than through the renamed helper, so it cannot
disagree with itself. **83 measured outcomes.**

**EXACTLY 6 of the 83 moved. Nothing moved toward refusal: no shape accepted at
`6bb9d5d` is refused here.**

| Shape | `6bb9d5d` | this revision | Verdict |
|---|---|---|---|
| **run 5's refused sentence pair, spliced into run 3** | **REFUSE check 1, `'$2.1M'`** | **ACCEPT** | **FIXED — the intended move** |
| **run 4's whole recorded answer** | **REFUSE check 1, `'$2.1M'`** | **ACCEPT** | **FIXED — step 142's intended consequence** |
| **run 5's answer, cause stated in ONE sentence** | REFUSE check 1, `'$2.1M'` | **ACCEPT** | FIXED — the whole gate, once the second disobedience is removed |
| **run 5's whole recorded answer** | REFUSE check 1, `'$2.1M'` | **REFUSE check 4**: `the root-cause claim [3] cites no policy citation in its sentence` | **MOVED, AND NOT WHAT STEP 142 EXPECTED.** Check 1 is closed on it; check 4 refuses what remains. A finding, not a repair — see step 146 |
| **M6's permissive cost: a cited string reused for a different quantity, inside run 3** | REFUSE check 1, `'12.6%'` | **ACCEPT** | **MOVED, UNINTENDED BUT NECESSARY.** The rule keys on the token and cannot tell a back-reference from a repurposed string. Reported, measured, not tuned for |
| **M6's backstop: a repeat of a string no tool presented** | REFUSE check 1, `'9.9%'` | **REFUSE check 5**, `'9.9%' marked [1] is not what that tool result presented ('12.6%')` | **MOVED CHECK, STILL REFUSED.** Check 5's second half is what catches it |
| run 4 minus the repeated amount | ACCEPT | ACCEPT | Unchanged |
| **FORWARD ONLY: first occurrence uncited, later one cited** | **REFUSE check 1, `'$2.1M'`** | **REFUSE check 1, `'$2.1M'`** | **Unchanged — control 1, the load-bearing one** |
| never cited anywhere (two uncited occurrences) | REFUSE check 1, `'$2.1M'` | same | Unchanged — control 2 |
| not byte-identical ×4 (`$2.2M`, `$3.1M`, `$2.1B`, `$21M`) | REFUSE check 1, each naming its own token | same | Unchanged — control 3 |
| misquoted repeat, uncited / cited | REFUSE check 1 / REFUSE check 5 | same / same | Unchanged — control 4 |
| M1 ×7 (`2.1M [2]` and all six suffixes), and M1 inside run 3 | `()` ×7 / REFUSE check 5 | same | Unchanged |
| M2 ×3 (sentence period, unbounded periods, unbounded parens) | `()` | `()` | Unchanged |
| M3 ×5 (one space, one newline, two spaces, newline + indent, bullet wrap) | `()`, `()`, `('12.6%',)`, `('12.6%',)`, `('12.6%',)` | identical | **Unchanged — an accepted limit, not attempted** |
| M4 ×9 (four accepted emphasis forms, five refused markup forms) | `()` ×4, `('12.6%',)` ×5 | identical | Unchanged — reported, not fixed |
| M5 ×4 | `()` | `()` | Unchanged |
| M6's token-level reading, standalone | `('12.6%',)` at token level in both; the **gate** is what moves | `('12.6%',)` | the helper reports the repeat; the gate excuses it |
| check 1's own negative controls ×7 (uncited, borrowed marker, spelled magnitude ×2, bare claim after `section`, after `version`, claim quantity after `version`) | unchanged | unchanged | **Unchanged, every one** |
| the version family (8 shapes incl. `Version`, `VERSION`, `subversion`, `cross-version`, `conversion`, signed `-4.2`) | unchanged | unchanged | **Unchanged, every one** |
| the section family, `CARC-197` / `CARC 197`, both `definition` ordinals | unchanged | unchanged | **Unchanged, every one** |
| run 3's recorded answer | ACCEPT | ACCEPT | **Unchanged by all nine revisions** |
| run 3 + run 4's version sentence; that splice + an uncited `9.4` | ACCEPT / REFUSE check 1 `'9.4'` | same | Unchanged — revision 6's fix intact |
| run 2's fragment, relaxed / strict | ACCEPT / REFUSE check 4, same detail | same | Unchanged |
| recorded live prose | ACCEPT | ACCEPT | Unchanged |
| the real `list_metrics` listing; `GOVERNED_CONSTRAINTS` | `()` / `()` | `()` / `()` | Unchanged — revision 8's repair intact |
| **R-11** — `Root cause: HS0007 failed to notify, e.g. The lines rest on absence finding [3] and policy citation [4].` | **ACCEPT** | **ACCEPT** | **AN ACCEPTED LIMIT, NOT ATTEMPTED, UNCHANGED IN BOTH DIRECTIONS** |
| **R-21** — a delimiter-closed labelled sentence citing nothing, with a real labelled claim behind it | **ACCEPT** | **ACCEPT** | **AN ACCEPTED LIMIT, NOT ATTEMPTED, UNCHANGED IN BOTH DIRECTIONS** |
| **row 27** — the lowercase hyphen join, `rate-11.2` | **`()`** | **`()`** | **AN ACCEPTED LIMIT, NOT ATTEMPTED, UNCHANGED IN BOTH DIRECTIONS** |
| **CANONICAL governed prompt digest** | `999c41e31dfb7a4ba439ea7c126c649ef0d5a047a5324483da100e0925b1b1d5` | **byte-identical** | **Unchanged — no re-pin** |
| **`UNGOVERNED_PROMPT_SHA256`** | `f116574216fb232c6ab721420c7600f4e0d8c7d3a3c41370f04d2783eeb3dfb7` | **byte-identical** | **Unchanged** |

### Step 146 — run 5's answer pinned, and the finding inside the pin

`RECORDED_RUN_5_PROSE` is run 5's complete prose, verbatim from the recorded output and
reflowed the same way runs 3 and 4 were. `test_the_recorded_run_5_answer_is_pinned` pins
**both** halves of what it now measures:

1. **Check 1 is closed on it.** Its only unmarked figure is the repeated `$2.1M`
   (`_unmarked_figures(...) == ()`; the raw entry list carries exactly one `('$2.1M',
   ())`). Everything else it writes is cited or an identifier joined to its prefix —
   `citation:UMP0000:2.1`, `absence:NC0002`, `CARC-197`.
2. **Check 4 refuses what remains**, with the detail pinned: `the root-cause claim [3]
   cites no policy citation in its sentence`. Run 5 wrote

   > Root cause: … accountable party `HS0007`) **[3]**. Under the advanced imaging
   > prior-notification policy, `citation:UMP0002:2.1`, these claims are denied under
   > CARC-197 **[4]**.

   and `CAUSAL_CLAIM_CITATION_CLAUSE` asks the model to "state the cause in **one**
   sentence beginning 'Root cause:' and follow it with the marker of a graph finding and
   the marker of a policy citation". `_root_cause_sentence` reads the sentence
   **correctly** — it is pinned in the test — and the sentence genuinely ends at a real
   boundary, so the policy-citation marker is in the next one.

**It is pinned, not repaired, and the reason is structural rather than a preference.**
The only mechanism that would accept it is letting the labelled sentence absorb the
sentence after it — which is exactly **R-11**, an accepted limit whose closure is
already measured (`test_the_labelled_sentence_can_still_borrow_the_sentence_after_it`)
to buy a borrowed citation at the price of a new false-rejection class. Widening check 4
here would make R-11 strictly worse, and Phase 16 authorises no check-4 change. A third
assertion pins the isolation: with the two sentences joined by a comma and **nothing
else changed**, the whole answer passes all five checks.

### Step 147 — the whole default selection, lint and types, in the real work tree

| Check | Command | Result |
|---|---|---|
| tests | `.venv/bin/python -m pytest -q` | **801 passed, 6 deselected** (the 6 are the `live` marker-gated runs) — up from 792 by the nine tests this revision adds |
| lint | `.venv/bin/ruff check meaninggate tests` | **All checks passed!** |
| format | `.venv/bin/ruff format --check meaninggate tests` | **184 files already formatted** |
| types | `.venv/bin/mypy meaninggate` | **Success: no issues found in 93 source files** |
| governed prompt digest | `test_canonical_and_ungoverned_prompts_are_unchanged` | `999c41e31dfb7a4ba439ea7c126c649ef0d5a047a5324483da100e0925b1b1d5` — **byte-identical, no re-pin** |
| ungoverned prompt digest | same test | `f116574216fb232c6ab721420c7600f4e0d8c7d3a3c41370f04d2783eeb3dfb7` — **byte-identical** |
| `meaninggate/harnesses/question.py` | `git diff 6bb9d5d -- …/question.py` | **empty — untouched** |

**No model access, no credentials and no spend** in the default run; no new
default-suite live call. Every `meaninggate` execution and every measurement ran in a
`/tmp` copy, so no `meaninggate-output/` or `meaninggate-warehouse/` was written into
the workspace.

**Files changed.**

| File | Change |
|---|---|
| `meaninggate/harnesses/governed.py` | `_uncited_figures` added with the rule, its forward-only safeguard and why it is not permissive; check 1 rewired to read it (+51 / −14 lines). No tokeniser rule, no other check, no prompt text |
| `tests/harnesses/test_governed_surface.py` | run 5's sentence and whole answer pinned; the joined-sentence variant; **nine** new tests (the live subject, four controls, the one-site structure, the marker-rule enumeration, run 5's pin, the revision-9 aggregator); run 4's pin flipped with both assertions quoted in its docstring; `_unmarked_figures` delegated |

**HARD STOP — "COMMIT — human (gate revision 9)".** The developer did not commit.

**What the next live run should know.** The ladder is untouched at 3 of 3. Check 1's
marker rule now has its own audit against clause A, which step 117's never covered. Of
its six rules, **M3 and M4 are open false-rejection mismatches** — a marker separated
from its figure by two or more whitespace characters, markdown's `_` italics, curly
quotes, an em dash, and a parenthesised marker — and M4's shapes are new as of this
revision and are the most likely cause of a seventh refusal, because a model writes `_`
italics and curly quotes readily. They were reported and not fixed because step 143 says
to fix only the back-reference. **Run 5's answer still does not pass**: its remaining
refusal is at check 4 and belongs to the model's two-sentence root cause, and accepting
it would require widening R-11. The accepted limits are unchanged and unattempted: the
single-whitespace bound; R-11; R-21; a differently-cased label invisible to the labelled
rule; row 27's lowercase hyphen join; and the syntactic (not typed) bound both
provenance exclusions share. One new limit is recorded with this revision: the
back-reference excusal keys on the token, so a cited string reused for a different
quantity is excused — check 5 keeps the number real, not its meaning.

## Gate revision 10 (Request Changes, 2026-10-17)

**Same attempt, continuing in code-generation.** The ladder stays exhausted at 3 of 3.
Phases 1–16 are committed through `6edf87b`. Plan steps 148–156 ran. The developer did
not commit, and ran no `git add`, `git stash` or branch operation.

**This run resumed an interrupted dispatch.** The machine went down partway through an
earlier dispatch of this phase. That dispatch had written step 148's test and measured
one finding at step 149; it had edited no `meaninggate/` file. This run re-ran step 148
at `6edf87b` itself, rebuilt the `/tmp` baseline from `git archive 6edf87b`, and
re-measured the step-149 finding before acting on it. Every number below comes from
this run.

**M4 is closed for the emphasis and quote classes. The two judgement calls are
recorded as taken.** Seven characters join check 1's trailing run: `_`, the four curly
quotes, and the em and en dash. Still refused, as recorded open limits: every spaced
dash, the glued straight hyphen, the parenthesised marker, and one residual of the
underscore parity (`_$2.1M_ [2]`), which the tokeniser refuses rather than this run.
Nothing moved toward refusal. Both prompt digests are byte-identical.

### Step 148 — failing-first, all M4 forms, at `6edf87b`

`test_the_markup_a_model_writes_never_hides_a_marker` splices each form into run 3's
accepted answer in place of its cited `12.6% [1]`, so exactly one thing changes per
form. It is a **runtime** fixture (`_runtime_pass` → `_runtime_gate_input` →
`render_markers` + `assemble_governed_answer`), never `_planted_gate_input`. Run by this
run on a `git archive` export of `6edf87b` with the current test file laid over it:

```
E       AssertionError:
E           _12.6%_ [1]          -> check 1: the figure '12.6%' has no marker
E           __12.6%__ [1]        -> check 1: the figure '12.6%' has no marker
E           “12.6%” [1]          -> check 1: the figure '12.6%' has no marker
E           12.6%— [1]           -> check 1: the figure '12.6%' has no marker
E           12.6% - [1]          -> check 1: the figure '12.6%' has no marker
E           12.6% ([1])          -> check 1: the figure '12.6%' has no marker
...
FAILED tests/harnesses/test_governed_surface.py::test_the_markup_a_model_writes_never_hides_a_marker
1 failed, 92 deselected in 2.38s
```

That is six forms in the plan's five classes (`_` italic and `__` bold are two forms of
one class). The output matches, line for line, the output recovered from the interrupted
dispatch.

At step 151 the test was rewritten to assert the truth form by form. The four forms
this revision closes are asserted **accepted** through the whole gate. The two it
records as open limits are asserted **still refused** at check 1 naming `'12.6%'`, and
named as limits in its docstring, so neither sits in a red loop.
`M4_CLOSED_FORMS ∪ M4_OPEN_LIMITS == M4_REFUSED_FORMS` is asserted, and so is their
disjointness.

### Step 149 — the underscore, and why it has its own constant

**Re-measured before acting, as the brief asked.** On a `/tmp` copy of `6edf87b`, adding
`_` straight to `_EMPHASIS_CHARACTERS` did close B1–B3. It also widened
`_ABBREVIATION_OPENERS`, which is built from that set. Probe shape **Y3** then moved:

```
< Y3 underscore-joined vs.                 'Root cause: foo_vs.'
> Y3 underscore-joined vs.                 'Root cause: foo_vs. The lines rest [3] [4].'
```

That reopens gate revision 2's step-84 defect: an identifier-joined `vs.` became a
non-terminal abbreviation and joined two sentences. So `_EMPHASIS_CHARACTERS` is
**unchanged** (`*` and a backtick), and so is `_ABBREVIATION_OPENERS` (`(`, `[`, `{`, `"`,
`'`, `*` and a backtick). The
trailing run reads a new set beside it, `_TRAILING_ONLY_CHARACTERS`, and nothing else
reads that set. The name states the constraint: these characters may trail a figure,
and no other reader sees them.

**Only the trailing run moves, asserted.** `_figure_tokens` decides whether a number is
a figure from what **precedes** it, before the trailing run is consulted. So:

- a leading `_` join is still an identifier: `rate_11.2`, `rate_11.2 [1]` and
  `HS_0007 [1]` give no figure;
- row 27's lowercase hyphen join is untouched: `rate-11.2` and `rate-11.2 [1]` give no
  figure;
- `foo_vs.` still ends a sentence;
- the label reader does not see through `_` or `__`.

Parity with `*` is asserted shape by shape, at check 1's granularity and through the
whole gate: italic, bold, trailing-only, a comma inside, a comma outside, and a glued
marker.

**One residual of the parity, measured and recorded, not closed:** `_$2.1M_ [2]` is
still refused, as `'$2.1'`. The trailing run does not refuse it; the **tokeniser**
does. The tokeniser reads a magnitude letter as a suffix only when no identifier
character follows it, and `_` is one. So the token stops before the `M`, and check 5
could never match it to the presented `$2.1M` even if it were cited. `*$2.1M* [2]` is
accepted. Closing this means changing what `_figure_tokens` and `_MAGNITUDE_SUFFIX`
treat as an identifier character after a suffix. That is check 1's **input**, which
step 117 audited, not its marker rule, so this phase does not touch it. **Step 149
therefore achieves "exactly as `*` does" for every figure shape except a money amount
with a magnitude suffix. That is stated plainly here rather than worked around.** It
is the likeliest remaining underscore shape, because `$2.1M` is the form the tool
presents.

### Step 150 — the curly quotes, parity

Each curly quote is asserted to read exactly as its straight counterpart reads (`“`
and `”` as `"`; `‘` and `’` as `'`). Four shapes are checked: glued marker, spaced
marker, before a period, and after a period. The paired forms around a rate and around
a money amount are accepted through the whole gate. The apostrophe reading of `’`
carries no text in behind a figure: `12.6%’s share [1]` is still uncited. The curly
quotes are **not** added to the opener set, because that set is check 4's reader and
this revision changes check 1 only. See "Found while measuring" below.

### Step 151 — the two judgement calls

**The dashes: the em dash and en dash are ADMITTED, glued to the figure. The straight
hyphen is NOT.** Measured first on two scratch variants of the work copy. Variant B
admitted `—` and `–`. Variant C admitted those and `-`.

| Variant | Closes | Moves anything else? |
|---|---|---|
| B: `—` `–` | `12.6%— [1]`, `12.6%– [1]`, `12.6%—[1]` | **No.** Unchanged: the range `11.2–12.6% [1]` (still refuses `11.2`), the hyphen range, the signed `12.6%-3.3% [1]`, `rate-11.2- [1]`, every identifier join, every sentence and label reading |
| C: `—` `–` `-` | B's forms and the glued `12.6%- [1]` | No |
| either | **not** `12.6% - [1]`, `12.6% — [1]`, `12.6% – [1]` | — |

The reasons:

- `—` and `–` have no other role in `governed.py`. No joiner, sign, date or boundary
  rule reads either, and the measurement shows that admitting them moves the glued dash
  forms and nothing else.
- `-` has three other roles in this tokeniser: it is the identifier joiner, the sign and
  the ISO-date separator. The only form admitting it would close is `12.6%- [1]`, which
  reads like a hyphenated compound. A widening at three roles' risk for that one shape
  is not worth taking.
- **Every spaced dash, including `12.6% - [1]`, the form the M4 audit measured, cannot
  be closed by any character.** These forms put whitespace on **both** sides of the
  dash. The run admits one whitespace character, before the marker, so closing them
  means widening M3, the human-accepted single-whitespace limit. They stay refused
  whatever dashes the run admits. Variants B and C both measure this.

**The parenthesised marker: RECORDED AS AN OPEN LIMIT (the plan's default).** In
`12.6% ([1])` the whitespace sits before `(`, where the trailing run cannot reach. Adding
`(` to the run would close only the glued `12.6%([1])`, and would also admit an
unbalanced `12.6%( [1]`. It is the wrong mechanism. Closing this properly takes three
things:

- a balanced alternative inside `(?:\s?\[\d+\])+`: an optional `(` before one or more
  markers and its `)` after them;
- that alternative's own negative controls: an unbalanced `([1]`, and text inside the
  parentheses such as `(see [1])`;
- a check that the marker readers outside check 1 (`render_markers`,
  `_markers_in_order`, check 4's sentence markers) are unaffected.

That reshapes the marker pattern, which this phase was told not to do.

### The final character set

`_TRAILING_PUNCTUATION` is now `` [.,;:!?)'"*`_“”‘’—–]* ``. The run is the original
`.,;:!?)'"` punctuation and `_EMPHASIS_CHARACTERS` (`*` and a backtick), unchanged, plus
`_TRAILING_ONLY_CHARACTERS`. The whole set is `_UNDERSCORE_EMPHASIS +
_TYPOGRAPHIC_QUOTES + _TYPOGRAPHIC_DASHES`. Each constant holds its characters as
literal codepoints, with a comment naming each one:

| Character | Unicode name | Constant | Why |
|---|---|---|---|
| `_` | LOW LINE | `_UNDERSCORE_EMPHASIS` | parity with `*` (step 149) |
| `“` | LEFT DOUBLE QUOTATION MARK | `_TYPOGRAPHIC_QUOTES` | parity with `"` (step 150) |
| `”` | RIGHT DOUBLE QUOTATION MARK | `_TYPOGRAPHIC_QUOTES` | parity with `"` |
| `‘` | LEFT SINGLE QUOTATION MARK | `_TYPOGRAPHIC_QUOTES` | parity with `'` |
| `’` | RIGHT SINGLE QUOTATION MARK | `_TYPOGRAPHIC_QUOTES` | parity with `'` (also the apostrophe, as `'` is) |
| `—` | EM DASH | `_TYPOGRAPHIC_DASHES` | judgement (step 151), glued only |
| `–` | EN DASH | `_TYPOGRAPHIC_DASHES` | judgement (step 151), glued only |

Asserted **out**: the straight hyphen `-` and the opening parenthesis `(`.

### Step 152 — five controls, each its own test, the boundary first

| # | Control | Test | Result |
|---|---|---|---|
| **1** | **The boundary: text between a figure and its marker is still text** | `test_text_between_a_figure_and_its_marker_is_still_text` | **REFUSE check 1 `'12.6%'`** for `**12.6%** and more words [1]` and for the same shape behind `_`, `__`, both curly quote pairs, `—` and `–`, through the whole gate. Each of the seven characters followed by one letter or one digit before the marker also leaves `12.6%` uncited |
| 2 | Two whitespace characters still refuse (M3) | `test_two_whitespace_characters_still_refuse_with_the_new_characters` | For no character and for each of the seven: one space `()`, one newline `()`, two spaces `('12.6%',)`, newline plus indent `('12.6%',)` — M3 unchanged |
| 3 | A figure with no marker anywhere still refuses, with every newly permitted character present | `test_a_figure_with_no_marker_anywhere_still_refuses` | `('12.6%',)` for all seven stacked, and for mixed and paired forms. Run 3 with its `12.6% [1]` replaced by `_“12.6%”—_` gives **REFUSE check 1 `'12.6%'`** |
| 4 | Check 5 still holds a marked figure to the tool's presented string | `test_check_5_still_holds_a_figure_in_the_new_markup_to_its_presented_string` | `_12.7%_`, `__12.7%__`, `“12.7%”`, `‘12.7%’`, `12.7%—`, `12.7%–` before `[1]` give **REFUSE check 5**: `the figure '12.7%' marked [1] is not what that tool result presented ('12.6%')`. `“$2.2M” [2]` gives **REFUSE check 5** against `('$2.1M')`. Each was refused at check 1 at `6edf87b`; the refusal **moved checks** and did not disappear |
| 5 | Every newly permitted character is asserted individually | `test_every_newly_permitted_character_is_asserted_individually` | Per character: its Unicode name; membership of `_TRAILING_ONLY_CHARACTERS` and of the compiled run; not alphanumeric and not whitespace; not an opener; not in `_EMPHASIS_CHARACTERS`; and alone between figure and marker it leaves the figure cited. `TRAILING_ONLY_CHARACTERS_NAMED` is spelled independently and asserted equal to the constant, and the whole run is asserted as a literal. `-` and `(` are asserted out |

**The tests bite: each one was turned red by a mutation.** Run on scratch copies; each
row lists the tests the mutation turned red.

| Mutation | Tests turned red |
|---|---|
| `-` added to the run | the dash-decision test and control 5 |
| `_` added to `_EMPHASIS_CHARACTERS` | the underscore test (step 84), the check-4 pin, control 5, and the enumeration |
| `a-z` added to the run | control 1, control 5, and the underscore test |
| `\s?` changed to `\s*` | control 2 and the enumeration |
| `”` dropped | six tests, including the quote test and control 4 |
| `(` added to the run | the dash-decision test and control 5 |

### Step 153 — the step-143 marker-rule enumeration, re-run

`test_the_marker_rule_audit_against_clause_a` is updated in place, and **its M4 pin
flipped**. This is stated rather than done quietly.

- **Old assertion:** each of `_12.6%_ [1]`, `“12.6%” [1]`, `12.6%— [1]`,
  `12.6% - [1]` and `12.6% ([1])` gave `("12.6%",)`.
- **New assertion:** the first three give `()`. `12.6% - [1]` and `12.6% ([1])` still
  give `("12.6%",)`.
- **Added:** `_TRAILING_ONLY_CHARACTERS == "_“”‘’—–"`.

`_EMPHASIS_CHARACTERS == "*`"` is still asserted and still true. So is
`_FOLLOWING_MARKERS.pattern == _MAGNITUDE_SUFFIX + _TRAILING_PUNCTUATION + …`.

| Rule | State at revision 10 | Change from revision 9 |
|---|---|---|
| **M1** — the magnitude suffix | permissive mismatch, closed at check 5 | **unchanged** (J1–J7 identical) |
| **M2** — the trailing run, now `` [.,;:!?)'"*`_“”‘’—–]* `` | permissive mismatch, not fixed; still unbounded and still admits sentence terminators | the run gained seven characters; K1–K3 identical |
| **M3** — the single-whitespace bound | false-rejection mismatch, **an accepted limit, not attempted** | **unchanged** (G1–G5 identical, and asserted with each new character) |
| **M4** — emphasis and markup | **CLOSED** for `_` and `__` emphasis and for the curly quotes. **CLOSED BY DECISION** for the glued em and en dash. **OPEN LIMITS, recorded:** the glued hyphen, every spaced dash (that is M3), the parenthesised marker (that is the marker pattern), and `_$2.1M_` (that is the tokeniser) | closed and recorded as above |
| **M5** — the marker form | no mismatch | **unchanged** (L1–L4 identical) |
| **M6** — the back-reference | fixed at revision 9. **Its permissive cost is unchanged and stays recorded**: a cited string reused for a different quantity is excused (`ACCEPT` in both trees). The backstop is unchanged (`REFUSE check 5`, `'9.9%'`, in both trees). The forward-only control is unchanged, including when it is written in the new markup (`“12.6%”` uncited, then `12.6% [1]`, gives `REFUSE check 1`) | **unchanged** |

### Step 154 — every existing control re-asserted green, by name

`test_every_gate_revision_10_control_still_holds` calls, in this order:

1. This revision's ten tests.
2. The updated enumeration.
3. Revision 9's back-reference family, with **its forward-only control first**
   (`test_a_figures_first_occurrence_must_still_carry_its_marker`), then the live
   subject, the cited-nowhere, not-byte-identical and check-5 controls.
4. Runs 3, 4 and 5's pins (`test_the_recorded_live_answers_pass_the_whole_gate`,
   `test_the_recorded_run_4_answer_is_pinned`,
   `test_the_recorded_run_5_answer_is_pinned`). **Run 5 stays refused at check 4**
   (`the root-cause claim [3] cites no policy citation in its sentence`), which this
   revision does not touch.
5. `test_every_gate_revision_9_control_still_holds`. That reaches check 1's own
   negative controls (uncited figure, borrowed marker, spelled-out magnitude, bare claim
   figure), the `_SECTION_REFERENCE` and `_VERSION_REFERENCE` families, and, through
   revision 8's aggregator, the check-4 families of revisions 1–8.

**All green.**

### Step 155 — both directions, every shape

Measured on **two trees**: a `git archive` export of `6edf87b`, and a `/tmp` copy of the
work tree. Each tree ran the same two probes, and the outputs were diffed.

- The **token probe** is the recovered `/tmp/p17-probe.py`. It had 80 outcomes, and
  this run extended it with 44 more: 27 shapes, 5 sentence readings, and 12 label,
  boundary and constant readouts. It reads unmarked figures through `_figures_with_markers`, the three run
  constants, and the sentence, label and boundary readers that share
  `_ABBREVIATION_OPENERS`. It gives **124 outcomes**.
- The **gate probe** splices shapes into run 3 and runs the whole gate through the
  runtime fixture. It gives **52 outcomes**.

**176 measured outcomes. 35 moved: 19 token shapes, 2 constant readouts, and 14 gate
outcomes. NOTHING MOVED TOWARD REFUSAL: no shape accepted at `6edf87b` is refused
here.** Every move is in a class this phase set out to close.

| Shape | `6edf87b` | revision 10 | Verdict |
|---|---|---|---|
| `_12.6%_ [1]`, `__12.6%__ [1]`, `12.6%_ [1]` (token; gate) | `('12.6%',)`; REFUSE check 1 | `()`; **ACCEPT** | **FIXED** (step 149) |
| `“12.6%” [1]`, `‘12.6%’ [1]`, `12.6%” [1]`, `12.6%’ [1]` (token; gate for the pairs) | `('12.6%',)`; REFUSE check 1 | `()`; **ACCEPT** | **FIXED** (step 150) |
| `12.6%“ [1]`, `12.6%‘ [1]`, an opening curly quote after a figure | `('12.6%',)` | `()` | **MOVED, parity**: the straight `12.6%" [1]` was `()` at `6edf87b` |
| `12.6%— [1]`, `12.6%– [1]`, `12.6%—[1]` (token; gate) | `('12.6%',)`; REFUSE check 1 | `()`; **ACCEPT** | **FIXED BY DECISION** (step 151) |
| `11.2_ [1]`, a trailing `_` after a bare number | `('11.2',)` | `()` | **MOVED, parity**: `11.2* [1]` was `()` at `6edf87b` |
| `_12.6%_, [1]`, `_12.6%,_ [1]`, `“12.6%”. [1]`, `_“12.6%”_ [1]`, `*_12.6%_* [1]` (token; gate for the stacked form) | `('12.6%',)`; REFUSE check 1 | `()`; **ACCEPT** | **FIXED**, combinations |
| `“$2.1M” [2]`, `‘$2.1M’ [2]` (token; gate) | `('$2.1M',)`; REFUSE check 1 | `()`; **ACCEPT** | **FIXED** |
| misquoted `_12.7%_`, `“12.7%”`, `‘12.7%’` before `[1]`; `“$2.2M” [2]` | REFUSE check 1 | **REFUSE check 5**, naming the presented string | **MOVED CHECK, STILL REFUSED** (control 4) |
| `_TRAILING_PUNCTUATION`; `_FOLLOWING_MARKERS.pattern` | `` [.,;:!?)'"*`]* `` | `` [.,;:!?)'"*`_“”‘’—–]* `` | the intended constant change |
| `_EMPHASIS_CHARACTERS`; `_ABBREVIATION_OPENERS`; `_IDENTIFIER_JOINERS` | `*` and a backtick; the seven openers; `-./:_` | identical | **Unchanged** |
| **Y3** — `Root cause: foo_vs. The lines rest [3] [4].` | `'Root cause: foo_vs.'` | **`'Root cause: foo_vs.'`** | **Unchanged — step 84 stays closed** |
| Y1, Y2, Y4–Y10 (`e.g.`, `foo-vs.`, bare `vs.`, quoted and curly-quoted labels, `foo“vs.`, labels after `e.g.`) | — | identical | Unchanged |
| the label reader behind `_`, `__`, `“`, `‘`, `"`, `*`, `**`; boundaries after `_e.g.`, `“e.g.`, `"e.g.` | — | identical | Unchanged — check 4's readers untouched |
| `_$2.1M_ [2]`, `__$2.1M__ [2]` | REFUSE check 1, `'$2.1'` | REFUSE check 1, `'$2.1'` | **Unchanged — the recorded residual** |
| `12.6% - [1]`, `12.6% — [1]`, `12.6% – [1]`, `12.6%- [1]`, `12.6% ([1])`, `12.6%([1])` | REFUSE check 1 | same | **Unchanged — recorded open limits** |
| the boundary, ×3 in the gate and ×5 at token level (`**12.6%** and more words [1]`, the same behind `_` and curly quotes, one letter, one digit between) | uncited / REFUSE check 1 | same | **Unchanged — control 1** |
| no marker anywhere, ×4 at token level (plain, every new character, underscore pair, curly pair) and ×1 in the gate | `('12.6%',)` | same | Unchanged — control 3 |
| ranges `11.2–12.6% [1]`, `11.2-12.6% [1]`; signed `12.6%-3.3% [1]`; `rate-11.2- [1]` | `('11.2',)`, `('11.2',)`, `('12.6%',)`, `()` | identical | **Unchanged** — the dashes disturb no other role |
| identifier joins (I1–I16: `rate_11.2`, `rate.11.2`, `citation:UMP0000:2.1`, `absence:NC0002`, `CARC-197`, the version and section families) | — | identical | Unchanged |
| `12.6%_rate [1]`, `11_2 [1]`, `HS_0007 [1]`, `rate_11.2_ [1]`, `12.6%’s share [1]`, `_12.6%_x [1]`, `“12.6%”9 [1]` | — | identical | Unchanged — no text rides in behind a new character |
| M1 ×7, M2 ×3, M5 ×4 | — | identical | Unchanged |
| **M3** ×5, plus `__12.6%__  [1]`, `“12.6%”  [1]`, `“12.6%”\n    [1]`, a no-break space before the marker | — | identical | **AN ACCEPTED LIMIT, NOT ATTEMPTED, UNCHANGED IN BOTH DIRECTIONS** |
| **M6's cost** — a cited string reused for a different quantity, inside run 3 | ACCEPT | ACCEPT | **AN ACCEPTED LIMIT, NOT ATTEMPTED, UNCHANGED IN BOTH DIRECTIONS** |
| M6's backstop; FORWARD ONLY (the laundered amount, and in the new markup); back-reference in the new markup | REFUSE check 5; REFUSE check 1 ×2; ACCEPT | identical | Unchanged |
| **R-11** — `Root cause: HS0007 failed to notify, e.g. The lines rest on absence finding [3] and policy citation [4].` | **ACCEPT** | **ACCEPT** | **AN ACCEPTED LIMIT, NOT ATTEMPTED, UNCHANGED IN BOTH DIRECTIONS** |
| **R-21** — a delimiter-closed labelled sentence citing nothing, with a real labelled claim behind it | **ACCEPT** | **ACCEPT** | **AN ACCEPTED LIMIT, NOT ATTEMPTED, UNCHANGED IN BOTH DIRECTIONS** |
| **row 27** — `rate-11.2` | **`()`** | **`()`** | **AN ACCEPTED LIMIT, NOT ATTEMPTED, UNCHANGED IN BOTH DIRECTIONS** |
| run 3; run 4; run 5 | ACCEPT; ACCEPT; REFUSE check 4 (`the root-cause claim [3] cites no policy citation in its sentence`) | identical | **Unchanged — run 5 stays refused at check 4** |
| run 3's label as `__Root cause:__`, `**Root cause:**`, `“Root cause:`, `"Root cause:` | ACCEPT ×4 | identical | Unchanged |
| **CANONICAL governed prompt digest** | `999c41e31dfb7a4ba439ea7c126c649ef0d5a047a5324483da100e0925b1b1d5` | **byte-identical** | **Unchanged — no re-pin** |
| **`UNGOVERNED_PROMPT_SHA256`** | `f116574216fb232c6ab721420c7600f4e0d8c7d3a3c41370f04d2783eeb3dfb7` | **byte-identical** | **Unchanged** |

### Found while measuring — two pre-existing gaps, recorded and not fixed

Neither gap was caused by this revision, and neither changes with it. Both measured
identical at `6edf87b` and here.

1. **Check 4's opener set lacks the curly quotes and the dashes.** This is the M4 class
   in check 4's reader rather than check 1's. An abbreviation behind a curly quote or
   an em dash **inside** the labelled sentence is not a whole token, so its period ends
   the sentence. Check 4 then refuses a prompt-compliant answer:
   `the sentence beginning 'Root cause:' cites no graph finding`. Measured inside run 3:
   `…for imaging (“e.g. the advanced imaging cohort”), so…` and
   `…for imaging—e.g. the advanced imaging cohort—so…` are **refused**. The
   straight-quote twin, `("e.g. …")`, is **accepted**. This is a **false rejection** that
   a live run could hit. It is pinned in `test_check_4s_opener_set_is_untouched_by_gate_
   revision_10`, which also pins the opener set and the label reader byte-identical.
   Closing it is a check-4 change, which this phase does not authorise. It takes three
   things:
   - the curly quotes in the opener set;
   - a closer for each in `_ABBREVIATION_OPENER_CLOSERS`;
   - the label, mention and boundary families re-measured over the wider set.
2. **An uncited bare number or date in leading-underscore emphasis is not a figure at
   all.** `_11.2_ and nothing` and `_2026-10-17_ and nothing` give `()`, while
   `*11.2* and nothing` gives `('11.2',)`. A leading `_` is an identifier join in the
   tokeniser, and this phase does not touch the leading side. The gap is **permissive**
   and bounded: a percentage or a currency amount is a figure whatever precedes it, so
   `_12.6%_ and nothing` and `_$2.1M_ and nothing` are still refused.

### Step 156 — the whole default selection, lint and types, in the real work tree

| Check | Command | Result |
|---|---|---|
| tests | `.venv/bin/python -m pytest -q` | **812 passed, 6 deselected** in 931.42 s (the 6 are the `live` marker-gated runs). That is up from 801 by the eleven tests that are new since `6edf87b`. Exit 0: the run completed and was not killed |
| lint | `.venv/bin/ruff check meaninggate tests` | **All checks passed!** |
| format | `.venv/bin/ruff format --check meaninggate tests` | **184 files already formatted** |
| types | `.venv/bin/mypy meaninggate` | **Success: no issues found in 93 source files** |
| governed prompt digest | `test_canonical_and_ungoverned_prompts_are_unchanged`, and computed directly through the suite's own prompt builder | `999c41e31dfb7a4ba439ea7c126c649ef0d5a047a5324483da100e0925b1b1d5` — **byte-identical, no re-pin** |
| ungoverned prompt digest | same | `f116574216fb232c6ab721420c7600f4e0d8c7d3a3c41370f04d2783eeb3dfb7` — **byte-identical** |
| `meaninggate/harnesses/question.py` | `git diff 6edf87b -- …/question.py` | **empty — untouched** |
| `meaninggate/verification/reference_six_denial_rates.py` | `git diff 6edf87b -- …` | **empty — untouched** (digest-pinned) |
| files changed under `meaninggate/` | `git diff --name-only 6edf87b -- meaninggate` | `meaninggate/harnesses/governed.py` only |

**No model access, no credentials and no spend** in the default run, and no new
default-suite live call. Every `meaninggate` execution, mutation and measurement ran in
a `/tmp` copy. No `meaninggate-output/` or `meaninggate-warehouse/` was written into the
workspace. The two that exist predate this phase, and their contents and mtimes were
fingerprinted before and after and are identical.

**The plan's Phase 17 steps carry no checkboxes** (they are a numbered list, as Phase
16's were), so there was nothing to tick. The plan file was not edited.

**Files changed.**

| File | Change |
|---|---|
| `meaninggate/harnesses/governed.py` | `_UNDERSCORE_EMPHASIS`, `_TYPOGRAPHIC_QUOTES`, `_TYPOGRAPHIC_DASHES` and `_TRAILING_ONLY_CHARACTERS` added, as literal codepoints with each one named. `_TRAILING_PUNCTUATION` reads `_TRAILING_ONLY_CHARACTERS` beside `_EMPHASIS_CHARACTERS`. A comment block records the measurement, the step-84 reason, the decisions and every open limit. `_EMPHASIS_CHARACTERS`, `_ABBREVIATION_OPENERS`, the tokeniser, the marker form and every other check are untouched. No prompt text changed |
| `tests/harnesses/test_governed_surface.py` | Eleven tests are new since `6edf87b`. Step 148's test was written by the interrupted dispatch and is rewritten here to assert the truth form by form. Ten more are new in this run: steps 149, 150 and 151, the five step-152 controls, the check-4 pin, and the revision-10 aggregator. The step-143 enumeration updated, with its flipped M4 pin quoted. `import re` and `import unicodedata` added |

**HARD STOP — "COMMIT — human (gate revision 10)".** The developer did not commit.

**What the next live run should know.** The ladder is untouched at 3 of 3. M4's
likeliest shapes are closed: `_` and `__` emphasis, curly quotes, and a glued em or en
dash. Still open, each recorded and each asserted refused:

- **`_$2.1M_`**: underscore emphasis around the presented money form, refused by the
  tokeniser. This is now the most plausible underscore refusal.
- **Every spaced dash and the glued hyphen**: these are M3, the single-whitespace limit.
- **The parenthesised marker.**
- **Check 4's curly-quote and em-dash opener gap**: a false rejection inside the
  root-cause sentence, found by this revision's measurement.

The accepted limits are unchanged and unattempted: M3; R-11; R-21; row 27; M6's cost;
a differently-cased label invisible to the labelled rule; and the syntactic bound the
two provenance exclusions share. Run 5's answer still does not pass, and its refusal
is still at check 4.

## Gate revision 11 (Request Changes, 2026-10-18)

**Same attempt, continuing in code-generation.** The ladder stays exhausted at 3 of 3.
Phases 1–17 are committed through `5ce0758`, and plan steps 157–165 ran. The developer
did not commit and ran no `git add`, `git stash` or branch operation.

**Both false rejections that gate revision 10 surfaced are closed.**

- **Gap 1, check 4's sentence reader.** The opening curly quotes and the em and en dash
  are now openers. An abbreviation behind one of them no longer ends the labelled
  sentence.
- **Gap 2, check 1's tokeniser.** A magnitude letter followed by underscore emphasis is
  now a suffix, so `_$2.1M_ [2]` reads as `$2.1M`, cited.

Both are measured through the whole gate. The cost is stated now rather than left to be
found later:

- **R-11 widens behind the four new openers.** 60 shapes move from REFUSE to ACCEPT.
  R-11 is an accepted limit and was not tuned.
- **The label reader widens with them.** 20 shapes move from ACCEPT to REFUSE. Each is a
  refusal the straight-quote twin already got at `5ce0758`, and none is
  prompt-compliant.

Run 5 has not moved: it is still refused at check 4. Both prompt digests are
byte-identical.

### Step 157 — failing first, both gaps, through the whole gate

Both new tests run through the runtime fixture (`_runtime_verdict` →
`_runtime_gate_input` → `render_markers` + `assemble_governed_answer`), never through
`_planted_gate_input`.

- **Gap 1** splices each form into run 3's root-cause sentence, in place of `for the
  advanced imaging cohort, so`.
- **Gap 2** splices each form in place of run 3's cited `$2.1M [2]`.

This dispatch ran both tests on a `git archive 5ce0758` export, with the new test file
laid over it:

```
tests/harnesses/test_governed_surface.py::test_an_abbreviation_behind_a_curly_quote_or_dash_keeps_its_sentence FAILED [ 50%]
tests/harnesses/test_governed_surface.py::test_underscore_emphasis_around_the_presented_amount_is_cited FAILED [100%]
E       AssertionError:
E         for imaging (“e.g. the advanced imaging cohort”), so       -> REFUSE check 4: the sentence beginning 'Root cause:' cites no graph finding: "Root cause: Health system HS0007 didn't submit the prior-notification requests its contract requires for imaging (“e.g."
E         for imaging (‘e.g. the advanced imaging cohort’), so       -> REFUSE check 4: the sentence beginning 'Root cause:' cites no graph finding: "Root cause: Health system HS0007 didn't submit the prior-notification requests its contract requires for imaging (‘e.g."
E         for imaging—e.g. the advanced imaging cohort—so            -> REFUSE check 4: the sentence beginning 'Root cause:' cites no graph finding: "Root cause: Health system HS0007 didn't submit the prior-notification requests its contract requires for imaging—e.g."
E         for imaging–e.g. the advanced imaging cohort–so            -> REFUSE check 4: the sentence beginning 'Root cause:' cites no graph finding: "Root cause: Health system HS0007 didn't submit the prior-notification requests its contract requires for imaging–e.g."
E         for imaging “i.e. the cohort”, so                          -> REFUSE check 4: the sentence beginning 'Root cause:' cites no graph finding: "Root cause: Health system HS0007 didn't submit the prior-notification requests its contract requires for imaging “i.e."
E         for imaging—vs. the control cohort—so                      -> REFUSE check 4: the sentence beginning 'Root cause:' cites no graph finding: "Root cause: Health system HS0007 didn't submit the prior-notification requests its contract requires for imaging—vs."
E         for imaging—vs. the control, so                            -> REFUSE check 4: the sentence beginning 'Root cause:' cites no graph finding: "Root cause: Health system HS0007 didn't submit the prior-notification requests its contract requires for imaging—vs."
E       AssertionError:
E         _$2.1M_ [2]                                                -> REFUSE check 1: the figure '$2.1' has no marker
E         __$2.1M__ [2]                                              -> REFUSE check 1: the figure '$2.1' has no marker
E         $2.1M_ [2]                                                 -> REFUSE check 1: the figure '$2.1' has no marker
FAILED tests/harnesses/test_governed_surface.py::test_an_abbreviation_behind_a_curly_quote_or_dash_keeps_its_sentence
FAILED tests/harnesses/test_governed_surface.py::test_underscore_emphasis_around_the_presented_amount_is_cited
====================== 2 failed, 103 deselected in 2.14s =======================
```

At `5ce0758`, check 4 refused every gap-1 form. **No straight twin appears in that
list**, because each one was accepted:

- `("e.g. …")` and `('e.g. …')`;
- `(e.g. …)`;
- the spaced dashes `— e.g. … —` and `– e.g. … –`;
- `"i.e. …"`;
- `— vs. … —`.

Before any edit, the brief's own measurements reproduced line for line.

**The pins Phase 17 left are flipped, so no test asserts the old behaviour while another
asserts the new.** There were three pins, not the two the plan named: the third turned
up while flipping.

| Pin | Old assertion | New assertion |
|---|---|---|
| `test_check_4s_opener_set_is_untouched_by_gate_revision_10`, **renamed** `test_the_opener_gap_gate_revision_10_recorded_is_closed`. Its call in revision 10's aggregator is updated, with a comment | the opener set is `([{"'*` plus a backtick; no trailing-only character begins a label; `(“e.g. …”)` and `—e.g. …—` are refused at check 4 | the opener set gains `“‘—–`; `“‘—–` begin a label and `_`, `”` and `’` do not; both shapes are accepted. Revision 10's own decisions are still asserted: `_EMPHASIS_CHARACTERS == "*`"`, and `_` is not an opener |
| the `_$2.1M_` residual in `test_underscore_emphasis_reaches_only_the_trailing_run` | `_figures_with_markers("_$2.1M_ [2]") == (("$2.1", ()),)`, refused at check 1 naming `'$2.1'` | `(("$2.1M", ("[2]",)),)`, accepted exactly as `*$2.1M* [2]` is. Docstring updated |
| **found while flipping:** `test_every_newly_permitted_character_is_asserted_individually` (revision 10's control 5) | none of the seven trailing-only characters is an opener | membership is asserted per character: `“‘—–` are openers, and `_`, `”` and `’` are not |

Also updated:

- **`test_every_opener_has_a_closing_counterpart`.** Its count literal moves from 3
  asymmetric openers to 5: the three brackets plus the two curly pairs. Its key-set
  property is untouched and still holds.
- **Docstrings that described the old state.** These are in
  `test_typographic_quotes_behave_as_the_straight_quotes_do` and in the step-143
  enumeration (M1 and M4).
- **The step-143 enumeration** gains one M1 assertion, for `2.1M_ [2]` (below).

### Step 158 — the curly quotes, at parity with the straight ones

`“` and `‘` join `_ABBREVIATION_OPENERS`. `”` and `’` are declared as their closers:
`_ASYMMETRIC_DELIMITER_PAIRS` now holds the three brackets and
`*_TYPOGRAPHIC_QUOTE_PAIRS`. `_ABBREVIATION_OPENER_CLOSERS` stays keyed over the opener
set, and `test_every_opener_has_a_closing_counterpart` still holds.

The pairs come from one new source, `_TYPOGRAPHIC_QUOTE_PAIRS`. Both curly readings
derive from it:

- `_TYPOGRAPHIC_QUOTES`, revision 10's trailing-run string, which is still exactly
  `“”‘’`;
- `_TYPOGRAPHIC_OPENING_QUOTES`, which is `“‘` and is read by the opener set.

**The declared pair is load-bearing, and that was measured.** On a mutant with no pair,
`“Root cause:” is the required opener. Root cause: HS0007 failed to notify [3] [4].` is
refused with `the sentence beginning 'Root cause:' cites no graph finding: '“Root cause:”
is the required opener.'`. That is R-14 back, for the curly forms. With the pair, the
same answer is accepted.

**Decision: the closing forms `”` and `’` are NOT openers.** This was measured on a
`/tmp` variant of `5ce0758` that admits all four curly quotes as openers (variant B),
against the chosen set (variant A). Variant B is 112 outcome moves larger than A:

- **What B buys:** only the wrong-direction forms `(”e.g. …”)` and `(’e.g. …’)`.
- **What B costs:**
  - `’` is the typographic apostrophe, a character that appears inside words. As an
    opener it joined `foo’vs.`, `foo’e.g.` and every other in-word abbreviation into one
    sentence, which is step 84's defect for the apostrophe.
  - B also added 30 more R-11 borrowing shapes, and made `”Root cause:` and
    `’Root cause:` into labels.

The straight `"` and `'` are both openers and closers because they have no direction.
The curly forms do have a direction, and a closing quote never correctly comes before
the abbreviation it quotes. The wrong-direction forms are therefore **recorded as an
open limit**. `test_the_opening_curly_quotes_are_openers_paired_with_their_closers`
asserts that they are still refused.

**One residual cost of `‘`, measured and negligible.** Text that substitutes `‘` for the
ʻokina writes it inside a word (`Hawai‘i`). So the contrived `We visited Hawai‘i.e. the
islands.` now reads as one sentence. No English word continues from an in-word `‘` into
one of the five abbreviations.

### Step 159 — the dashes, a judgement call

**Decision: the em dash `—` and the en dash `–` are ADMITTED as openers, and each is its
own closer. The straight hyphen stays out.**

- **`foo—vs. bar` is correct English.** A closed-up em dash, the Chicago convention,
  opens an aside: `the advanced imaging cohort—vs. the control cohort—was denied`. The
  `vs.` inside it is mid-sentence, so its period is not a sentence boundary. This shape
  split at `5ce0758` and is one sentence now. Its cost is R-11's cost (step 160): the
  same abbreviation can also END the labelled sentence and borrow from the next one.
- **Why the en dash too.** A model writes an en dash where an em dash belongs. No English
  compound (`New York–based`) or range (`2019–2020`) continues into one of the five
  abbreviations. Variant C admits the em dash only. Compared with A, the en dash moves
  exactly its own parity families and nothing else.
- **No token outcome moved in any variant.** Check 1 never reads the opener set. So the
  dashes' range role is untouched (`11.2–12.6% [1]` still refuses `11.2`), and so are
  revision 10's glued-dash marker forms.
- **The hyphen.** Variant E admits the hyphen too, and there `foo-vs. The cohort is
  large.` became one sentence, which reopens step 84. The glued hyphen form inside the
  labelled sentence, `imaging-e.g. …-so`, is therefore **recorded as an open limit**,
  and a test asserts it is still refused at check 4. The spaced hyphen
  `imaging - e.g. … - so` was accepted at `5ce0758` and still is.

### Step 160 — the cost, measured over the wider opener set

Each opener is read three times:

- by `_closes_a_non_terminal_abbreviation`;
- by `_begins_with_root_cause_label`;
- through `_ABBREVIATION_OPENER_CLOSERS`, by the mention rule.

Each new opener widens all three. The probe has 1,470 outcomes. Each one goes through
the module's own readers, or through the whole gate via the runtime fixture.

| Reading | Move | Count | Verdict |
|---|---|---|---|
| **R-11's borrowing shape** behind each new opener (4 openers × 5 abbreviations × 3 spacings) | REFUSE check 4 → **ACCEPT** | **60** | **R-11 WIDENS. It is an accepted limit; not attempted, not tuned.** Every straight-quote twin was already ACCEPT at `5ce0758`. Pinned as a measured cost in `test_r11_widens_behind_every_new_opener_as_measured` (the 20 glued shapes, plus the `"` twins) |
| **the label reader:** `“Root cause:`, `‘Root cause:`, `—Root cause:`, `–Root cause:`, and each doubled | `False` → `True` | 8 | These are labelled sentences now, as `"Root cause:` already was. A space after the opener still hides the label |
| **the mention reader:** `“Root cause:”`, `‘Root cause:’`, `—Root cause:—`, `–Root cause:–` | `False` → `True` | 4 | Each reads as a mention through its closer |
| the label families behind each new opener: a labelled sentence citing nothing beside a co-citing neighbour; a label after `e.g.` (step 90's shape); a mention and nothing else; R-21's bound; R-15's second labelled sentence | ACCEPT → **REFUSE check 4** | **20** | **THE ONLY MOVES TOWARD REFUSAL.** Each equals the `"` twin's refusal at `5ce0758`, checked mechanically. In each, the labelled sentence cites nothing of its own, or the only labelled sentence is a mention. **None is prompt-compliant.** `test_the_label_reader_widens_with_the_opener_set_as_measured` asserts the exact expected refusal behind every new opener and behind `"` |
| **gate revision 4's mention family** (R-14, symmetric and asymmetric, parameterised over the opener set) | new parameters | +4 | `—` and `–` join the symmetric family, and `“` and `‘` the asymmetric one. All are accepted: the mention is excluded, and the claim behind it is read |
| **R-21's family** (parameterised over the opener set) | new parameters | +4 | R-21 itself is ACCEPT at both revisions behind each new opener: invisible at `5ce0758`, excused as a mention now. Its bound moves from ACCEPT to REFUSE and is counted in the 20 above |
| **gate revision 5's case-sensitive family** behind each new opener (`root cause:`, `ROOT CAUSE:`, `Root Cause:`) | none | 0 | Unchanged. These are still not labels, whatever opens them, and the lead-in shapes are still accepted |
| a labelled sentence citing nothing, with the abbreviation behind a new opener and a neighbour before or after it | REFUSE → REFUSE | 40 | Still refused. The refusal now names the **whole** labelled sentence rather than the fragment that ended at the abbreviation |

**A mechanical parity check over every move.** 279 outcomes moved:

- **212** equal, exactly, the `5ce0758` outcome of their straight-quote twin once the
  characters are swapped back (repr quoting normalised). **None differs.**
- **67** have no straight twin by construction:
  - 5 constant readouts;
  - the 18 intended gap-1 fixes (9 gate outcomes and 9 sentence readings);
  - the `Hawai‘i.e.` reading;
  - 43 gap-2 rows (13 gate outcomes and 30 token readings). These come from the
    tokeniser, not the opener set.

### Step 161 — a magnitude letter before a closing `_` run, one implementation

**The rule:** a magnitude letter is a suffix when it is followed by an optional run of
`_` that no identifier character follows. It is declared once:

```python
_MAGNITUDE_SUFFIX_END = r"(?=_*(?!\w))"
_ENDS_A_MAGNITUDE_SUFFIX = re.compile(_MAGNITUDE_SUFFIX_END)
# _MAGNITUDE_SUFFIX == r"(?:[BKMbkm](?=_*(?!\w)))?"
```

Both sites read it. In place of its inline `end + 1 == len(prose) or not
_is_identifier_character(prose[end + 1])`, `_figure_tokens` now tests
`_ENDS_A_MAGNITUDE_SUFFIX.match(prose, end + 1) is not None`. The inline form is gone,
and an AST check asserts that it is gone.

**`\w` is exactly `_is_identifier_character`**, asserted over all 1,114,112 codepoints:
that predicate is `str.isalnum()` plus `_`, which is what `\w` matches on a `str`
pattern. The former lookahead used the ASCII class `[0-9A-Za-z_]`, which disagreed with
the tokeniser's predicate on **137,873 codepoints**. The two readings had therefore
already drifted apart before this revision.

**An exhaustive both-directions measurement** covered every codepoint `c` after a
magnitude letter, on both trees. It used five readings:

- `$2.1M{c} [2]` and `$2.1M{c}[2]`;
- `_FOLLOWING_MARKERS` on `M{c} [1]` and on `M{c}[1]`;
- `12.6%M{c} [1]`.

**Exactly one codepoint moved, `_`.** The class change moved nothing else at either
site.

**The `$2.1M_ [2]` decision: ADMITTED.** A trailing `_` with no leading one is the same
tokeniser case. Gate revision 10 already reads `12.6%_ [1]` as cited, and `$2.1M* [2]`
was already cited, because the trailing run asks for no balance. So the suffix rule asks
for none either.

**Unchanged, as required:**

- `$2.1M_foo [2]`, `$2.1M_x_ [2]` and `$2.1Mx [2]` still read `(("$2.1", ()),)`.
- So do `$2.1M_1`, `$2.1M__x`, `$2.1M_é`, `$2.1Mé`, `$2.1M_M`, `$2.1MM_`, `$2.1M_b_`
  and `_$2.1M_x`.
- Check 5 still holds `$2.1M` to the presented string.

**M1 widens by the `_` run, and check 5 still closes it.** These forms now admit a `_`
run before the marker:

- the lowercase letter, `$2.1m_ [2]`;
- the bare magnitude, `2.1M_ [2]` and `11.2M_ [1]`;
- a letter after a percentage, `12.6%M_ [1]`.

Their no-underscore twins (`$2.1m [2]`, `2.1M [2]`, `11.2M [1]`, `12.6%M [1]`) were
already admitted at `5ce0758`. This is M1's recorded permissiveness extended to the `_`
run, at parity. Check 5 refuses `2.1M_ [2]` and `$2.1m_ [2]`. `12.6%M_ [1]` is
accepted, as `12.6%M [1]` already was. The step-143 enumeration now asserts `2.1M_ [2]`
under M1.

### Step 162 — out of scope, not attempted, still open

- **The permissive leading-`_` gap.** `_11.2_ and nothing`, `_2026-10-17_ and nothing`,
  `_2.1M_ [2]` and `_USD2.1M_ [2]` still read as no figure at all, identically at both
  revisions. A `$` amount and a percentage are figures whatever precedes them, so
  `_$2.1M_ and nothing` and `_12.6%_ and nothing` are still refused.
  `test_the_leading_underscore_gap_and_revision_10s_limits_stay_open` pins the gap as
  still open.
- **Gate revision 10's open limits.** The glued hyphen, every spaced dash and the
  parenthesised marker are still refused at check 1, identically at both revisions.

### The final sets

| | Value |
|---|---|
| `_ABBREVIATION_OPENERS` | `(` `[` `{` `"` `'` `*`, a backtick, then `“` `‘` `—` `–`. Built as `"([{\"'" + _EMPHASIS_CHARACTERS + _TYPOGRAPHIC_OPENING_QUOTES + _TYPOGRAPHIC_DASHES` |
| `_ASYMMETRIC_DELIMITER_PAIRS` | `(`→`)`, `[`→`]`, `{`→`}`, `“`→`”`, `‘`→`’` |
| `_ABBREVIATION_OPENER_CLOSERS` | the five pairs above; `"`, `'`, `*`, the backtick, `—` and `–` each close themselves |
| not openers, each by a measured decision | `”` and `’` (direction; the apostrophe reopens step 84), `-` (step 84), `_` (gate revision 10) |
| `_MAGNITUDE_SUFFIX_END` | `(?=_*(?!\w))`, read by the tokeniser (through `_ENDS_A_MAGNITUDE_SUFFIX`) and by `_MAGNITUDE_SUFFIX` |
| `_MAGNITUDE_SUFFIX` | `(?:[BKMbkm](?=_*(?!\w)))?` |
| unchanged | `_EMPHASIS_CHARACTERS` (`*` and a backtick), `_TRAILING_ONLY_CHARACTERS` (`_“”‘’—–`), `_TRAILING_PUNCTUATION`, `_NON_TERMINAL_ABBREVIATIONS`, `_IDENTIFIER_JOINERS`, the marker form, and every prompt string |

`_TRAILING_ONLY_CHARACTERS` keeps its name. Four of its characters are now also openers,
but the opener set still never reads that constant: those four reach it through their
own constants. Its comment says so.

### Step 163 — the controls, each its own test, the boundary first

| # | Control | Test | Result |
|---|---|---|---|
| **1** | **The boundary** | `test_text_between_an_amount_and_its_marker_is_still_text`, and revision 10's `test_text_between_a_figure_and_its_marker_is_still_text` | `**12.6%** and more words [1]` is **REFUSED at check 1, naming `'12.6%'`**. `_$2.1M_ and more words [2]`, `__$2.1M__ and more words [2]` and `$2.1M_ and more words [2]` are **REFUSED at check 1, naming `'$2.1M'`**. At `5ce0758` these named `'$2.1'`. They are still refused; the figure named moved because the token now absorbs the letter |
| 2 | Step 84 | `test_step_84_holds_behind_the_wider_opener_set` | `foo-vs.`, `foo_vs.`, `foo’vs.` and `revs.` each still end a sentence, both before ordinary prose and before the label |
| 3 | Gate revision 3's control 4 | `test_etc_and_no_still_end_a_sentence_behind_every_new_opener` | `etc.` and `no.` behind each of the four new openers: 8 shapes, each **REFUSED at check 4**, naming the labelled sentence that ends at the terminal form |
| 4 | A labelled sentence citing nothing, with no co-citing sentence after it | `test_a_labelled_sentence_citing_nothing_is_refused_behind_every_new_opener` | 4 openers × 5 abbreviations. Alone, all 20 are **REFUSED at check 4** with `the root-cause claim [3] cites no policy citation in its sentence`. With a co-citing neighbour before them, all 20 are **REFUSED at check 4**, naming the whole labelled sentence |
| 5 | R-11's wider surface, pinned as a measured cost | `test_r11_widens_behind_every_new_opener_as_measured` | The 20 glued shapes behind `“‘—–`, and their 5 `"` twins, are **ACCEPTED**. The same 20 shapes behind `”`, `’`, `-` and `_` are **REFUSED at check 4**: characters that were not admitted do not widen it |
| 6 | Check 5 against the presented `$2.1M` | `test_check_5_refuses_the_new_amount_forms_against_the_presented_string` | `_$2.2M_ [2]`, `__$2.2M__ [2]`, `$2.2M_ [2]` and `“$2.2M” [2]` are each **REFUSED at check 5** with `the figure '$2.2M' marked [2] is not what that tool result presented ('$2.1M')`. The first three were refused at check 1 at `5ce0758`: the refusal moved checks and did not disappear |
| 7 | Every new opener individually, with its closer | `test_every_newly_admitted_opener_is_asserted_individually_with_its_closer` | For each opener: its Unicode name and its closer; not alphanumeric or whitespace; whole-token suppression for all five abbreviations; gap 1's shape accepted through the whole gate; the label reader; the mention through its closer. `NEW_OPENERS_NAMED` is spelled independently and asserted equal to what revision 11 added |

Each decision has its own test as well:

- `test_the_opening_curly_quotes_are_openers_paired_with_their_closers` (step 158);
- `test_the_dashes_are_openers_and_the_hyphen_is_not` (step 159);
- `test_the_label_reader_widens_with_the_opener_set_as_measured` (step 160);
- `test_one_reading_decides_where_a_magnitude_suffix_ends` (step 161). It asserts three
  things:
  - structurally, that both sites read the one pattern;
  - the `\w` equivalence, over every codepoint;
  - behavioural agreement between the two sites, over 296 following strings.
- `test_the_leading_underscore_gap_and_revision_10s_limits_stay_open` (step 162).

**The tests catch real breakage.** Each mutation below was applied on its own `/tmp` copy
and then run against `test_governed_surface.py`:

| Mutation | Tests failed |
|---|---|
| the curly pairs removed from `_ASYMMETRIC_DELIMITER_PAIRS` | 12, including the step-158 and step-160 tests, control 7, `test_every_opener_has_a_closing_counterpart`, and every aggregator from revision 4 up |
| `’` added to the openers | 8, including step 158, control 2 (step 84) and control 5 (R-11) |
| `-` added to the openers | 15, including step 84's original `test_an_abbreviation_is_suppressed_only_as_a_whole_token`, step 159, and controls 2, 5 and 7 |
| the en dash removed | 10, including gap 1's failing-first test, step 159, and controls 4, 5 and 7 |
| the tokeniser's inline predicate restored | 8, including gap 2's failing-first test, step 161, controls 1 and 6, and the flipped residual |
| `_MAGNITUDE_SUFFIX` put back on the ASCII lookahead | 5, including step 161 and the step-143 enumeration |
| a lookahead with `_` dropped from the negated class, `(?=_*(?![0-9A-Za-z]))`, so the `_*` run backtracks and the suffix rule admits `$2.1M_foo`, `$2.1M_x_` and `$2.1M_1` | 2: step 161 (its unchanged shapes and its agreement check) and the revision-11 aggregator |
| the `_` run removed, `(?=(?!\w))` | 10, including gap 2's failing-first test, step 161, and controls 1 and 6 |
| no mutation: the new test file run over `5ce0758`'s code | 25 |

### Step 164 — every existing control re-asserted, both directions measured

`test_every_gate_revision_11_control_still_holds` runs, in this order:

1. this revision's fifteen tests, the failing-first pair first;
2. the flipped pin, and `test_every_opener_has_a_closing_counterpart`;
3. the R-14 and R-21 families, over the whole opener set;
4. R-11's original pin;
5. run 5's pin;
6. `test_every_gate_revision_10_control_still_holds`, which reaches revisions 1–9 and
   runs 3, 4 and 5.

**All of them pass.**

**Two trees, one probe.** One tree is a `git archive 5ce0758` export and the other is a
`/tmp` copy of the work tree. The probe's 1,470 outcomes cover:

- constants;
- sentence readings for 15 characters × 7 abbreviations × 2 spacings;
- label and mention readings;
- gap-1 and R-11 shapes behind every candidate character;
- the label families;
- gap 2's tokeniser shapes, and revision 10's trailing-run shapes;
- the pinned runs, the accepted limits, and both prompt digests.

**279 outcomes moved. Every move falls in a class this phase set out to change, or is
its stated cost.**

| Shape | `5ce0758` | revision 11 | Verdict |
|---|---|---|---|
| gap 1: the seven plan forms, plus `‘i.e.` and `–vs.`, plus 40 opener × abbreviation × spacing splices | REFUSE check 4 | **ACCEPT** (49) | **FIXED** (steps 158–159) |
| gap 1's straight twins, and the spaced dashes | ACCEPT | ACCEPT | Unchanged |
| wrong-direction `(”e.g. …”)` and `(’e.g. …’)`; the glued hyphen `imaging-e.g. …-so`; `imaging_e.g. …_so` | REFUSE check 4 | REFUSE check 4 | **Unchanged: recorded open limits** |
| sentence readings (50): `foo—vs. bar`, `foo–vs. bar`, `imaging—vs. the control cohort.`, 40 splits behind a new opener, the brief's six shapes, and `Hawai‘i.e.` | split | one sentence | Intended, plus the one measured `‘` cost |
| `foo-vs.`, `foo_vs.`, `foo’vs.` and `revs.`; `etc.` and `no.` behind every character | split | split | **Unchanged** |
| gap 2: `_$2.1M_ [2]`, `__$2.1M__ [2]`, `$2.1M_ [2]`, `$2.1M__ [2]` and `_$2.1M_—_ [2]` | REFUSE check 1, `'$2.1'` | **ACCEPT** | **FIXED** (step 161) |
| the back-reference `_$2.1M_`, after the cited `$2.1M [2]` | REFUSE check 1, `'$2.1'` | ACCEPT | Moved, and correctly: the token is now byte-identical to a cited figure, so revision 9's back-reference rule excuses it |
| forward-only: `_$2.1M_` uncited first, then `$2.1M [2]` | REFUSE check 1, `'$2.1'` | REFUSE check 1, `'$2.1M'` | **Still refused**: forward-only holds |
| `_$2.2M_`, `__$2.2M__`, `$2.2M_` and `$2.1m_`, each before `[2]` | REFUSE check 1 | REFUSE check 5 | Moved check; still refused |
| `12.6%M_ [1]` | REFUSE check 1 | ACCEPT | **M1 widened by the `_` run**, at parity with `12.6%M [1]` (ACCEPT at both) |
| token readings (30): the gap-2 forms above, plus `USD2.1M_`, `$2.1K_`, `$2.1B_`, `-$2.1M_`, `x$2.1M_` and `rate_$2.1M_`, the M1 forms `2.1M_`, `11.2M_`, `$2.1m_` and `$2.1k_`, and `_USD 2.1M_` | `$2.1`, or uncited | `$2.1M`, or cited | Intended (step 161), plus M1's parity |
| `$2.1M_foo`, `$2.1M_x_`, `$2.1Mx`, `$2.1M_1`, `$2.1M__x`, `$2.1M_é`, `$2.1Mé`, `$2.1M_M`, `$2.1MM_`, `$2.1M_b_` and `_$2.1M_x` | `$2.1`, uncited | identical | **Unchanged** |
| the label families behind `“‘—–` (20) | ACCEPT | REFUSE check 4 | **Toward refusal.** These are true catches at straight-twin parity, and none is prompt-compliant (step 160) |
| the label and mention readers behind `“‘—–` (12) | `False` | `True` | Intended (step 160) |
| R-11's shape behind `“‘—–` (60) | REFUSE check 4 | ACCEPT | **R-11 widened. It is an accepted limit and was not tuned** (step 160) |
| R-11's shape behind `”`, `’`, `-` and `_` | REFUSE check 4 | REFUSE check 4 | Unchanged: characters that were not admitted do not widen it |
| a labelled sentence citing nothing, behind a new opener (40) | REFUSE check 4, naming the fragment | REFUSE check 4, naming the whole sentence | Still refused |
| revision 10's trailing-run shapes (38), including the M4 forms, the spaced dashes, `12.6% ([1])`, ranges, signs and identifier joins | — | identical | Unchanged |
| the constants (5): `_ABBREVIATION_OPENERS`, `_ABBREVIATION_OPENER_CLOSERS`, `_ASYMMETRIC_DELIMITER_PAIRS`, `_MAGNITUDE_SUFFIX`, `_FOLLOWING_MARKERS.pattern` | — | as in the final sets | the intended constant changes |
| **R-11**: `Root cause: HS0007 failed to notify, e.g. The lines rest on absence finding [3] and policy citation [4].` | **ACCEPT** | **ACCEPT** | **AN ACCEPTED LIMIT, NOT ATTEMPTED.** The measured shape is unchanged; its surface widened behind the new openers, as above |
| **R-21**: `DELIMITED_UNCITED_CLAIM_THEN_A_REAL_ONE` | **ACCEPT** | **ACCEPT** | **AN ACCEPTED LIMIT, NOT ATTEMPTED.** Unchanged. Its family gained four openers, ACCEPT at both revisions; behind them its bound moved to REFUSE, counted with the 20 |
| **row 27**: `rate-11.2` | **`()`** | **`()`** | **AN ACCEPTED LIMIT, NOT ATTEMPTED, UNCHANGED** |
| **M3**: two spaces, and an indented continuation | `('12.6%',)` ×2 | `('12.6%',)` ×2 | **AN ACCEPTED LIMIT, NOT ATTEMPTED, UNCHANGED** |
| **M6's cost**: a cited string reused for a different quantity | ACCEPT | ACCEPT | **AN ACCEPTED LIMIT, NOT ATTEMPTED, UNCHANGED.** Its backstop (REFUSE check 5, `'9.9%'`) and its forward-only control (REFUSE check 1, `'$2.1M'`) are unchanged |
| **run 5** | **REFUSE check 4**, `the root-cause claim [3] cites no policy citation in its sentence` | **identical** | **MEASURED, NOT ASSUMED: unchanged.** Its root-cause sentence ends at a genuine `[3]. Under` boundary and contains no curly quote or dash. Its joined variant is ACCEPT at both revisions |
| run 3; run 4; run 4 without the repeat; run 2's fragment (evaluation; required) | ACCEPT; ACCEPT; ACCEPT; ACCEPT; REFUSE check 4 | identical | Unchanged |
| the 23 named check-4 families (`ROOT_CAUSE_WITH_*`, `LABEL_AFTER_*`, `MENTION_*`, R-15, the case-only lead-ins, the run-4 and run-5 splices) | — | identical | Unchanged |
| **CANONICAL governed prompt digest** | `999c41e31dfb7a4ba439ea7c126c649ef0d5a047a5324483da100e0925b1b1d5` | **byte-identical** | **Unchanged; no re-pin** |
| **`UNGOVERNED_PROMPT_SHA256`** | `f116574216fb232c6ab721420c7600f4e0d8c7d3a3c41370f04d2783eeb3dfb7` | **byte-identical** | **Unchanged** |

### Step 165 — the whole default selection, lint and types, in the real work tree

| Check | Command | Result |
|---|---|---|
| tests | `.venv/bin/python -m pytest -q` | **835 passed, 6 deselected** in 937.66 s. The 6 deselected are the `live_model` marker-gated runs. That is up from 812 by 23: fifteen new tests, plus eight new parameters in the R-14 and R-21 families, which are parameterised over the opener set. Exit 0: the run completed and was not killed |
| lint | `.venv/bin/ruff check meaninggate tests` | **All checks passed!** |
| format | `.venv/bin/ruff format --check meaninggate tests` | **184 files already formatted** |
| types | `.venv/bin/mypy meaninggate` | **Success: no issues found in 93 source files** |
| governed prompt digest | `test_canonical_and_ungoverned_prompts_are_unchanged`, and computed directly through the suite's own prompt builder | `999c41e31dfb7a4ba439ea7c126c649ef0d5a047a5324483da100e0925b1b1d5`: **byte-identical, no re-pin**. Neither pin line appears in the diff against `5ce0758` |
| ungoverned prompt digest | same | `f116574216fb232c6ab721420c7600f4e0d8c7d3a3c41370f04d2783eeb3dfb7`: **byte-identical** |
| `meaninggate/harnesses/question.py` | `git diff 5ce0758 -- …/question.py` | **empty: untouched** |
| `meaninggate/verification/reference_six_denial_rates.py` | `git diff 5ce0758 -- …` | **empty: untouched** (it is digest-pinned) |
| files changed under `meaninggate/` | `git diff --name-only 5ce0758 -- meaninggate` | only `meaninggate/harnesses/governed.py` |

A full-suite run on the `/tmp` copy, which is not a git work tree, gave 4 failures and 1
skip. All five come from tests that call `git` against the work tree. They do not occur
in the real-tree run above, which is the run these numbers come from.

**No model access, no credentials and no spend** in the default run, and no new live
call in the default suite. Every `meaninggate` execution, mutation and measurement ran in
a `/tmp` copy. No `meaninggate-output/` or `meaninggate-warehouse/` was written into the
workspace. The two that exist predate this phase. Their contents, sizes and mtimes were
fingerprinted before and after, and are identical.

**The plan's Phase 18 steps carry no checkboxes**, so there was nothing to tick. The plan
file was not edited.

**Files changed.**

| File | Change |
|---|---|
| `meaninggate/harnesses/governed.py` | **Added:** `_TYPOGRAPHIC_QUOTE_PAIRS`, `_TYPOGRAPHIC_OPENING_QUOTES`, `_MAGNITUDE_SUFFIX_END` and `_ENDS_A_MAGNITUDE_SUFFIX`, as literal codepoints with each one named. **Rebuilt:** `_ABBREVIATION_OPENERS` and `_ASYMMETRIC_DELIMITER_PAIRS`; `_TYPOGRAPHIC_QUOTES`, now derived from the pairs and byte-identical to before; `_MAGNITUDE_SUFFIX`, now reading the shared end. **Replaced:** `_figure_tokens`'s inline magnitude predicate. **Updated:** the comment blocks and the docstrings of `_closes_a_non_terminal_abbreviation`, `_begins_with_root_cause_label` and `_root_cause_sentence`, which record the decisions, the measurements and R-11's widening. **Untouched:** the marker form, checks 2, 3 and 5, and every prompt string |
| `tests/harnesses/test_governed_surface.py` | Fifteen new tests, including the revision-11 aggregator, plus new constants and helpers for them. Three pins flipped, one of them renamed. The counterpart count is updated, and docstrings that described the old state are brought up to date. The step-143 enumeration gains an M1 assertion. The module goes from 103 items to 126 |

**HARD STOP: "COMMIT — human (gate revision 11)".** The developer did not commit.

**What the next live run should know.** The ladder is untouched at 3 of 3. The two false
rejections that gate revision 10 found are closed: a curly-quoted or closed-up-dash
abbreviation inside the root-cause sentence, and underscore emphasis around the
presented `$2.1M`. Still open, each one recorded and each one asserted:

- **wrong-direction curly quotes, and the glued hyphen, inside the labelled sentence.**
  Both are refused at check 4;
- **the leading-`_` gap**, which is permissive: a bare number, date, bare magnitude or
  currency-code amount in leading-underscore emphasis is not a figure at all;
- **every spaced dash and the glued hyphen before a marker** (M3), **and the
  parenthesised marker.** These are refused at check 1.

The accepted limits are unattempted:

- M3; R-21; row 27; M6's cost;
- **R-11, whose surface is wider by 60 measured shapes**;
- a differently-cased label invisible to the labelled rule;
- the syntactic bound that the two provenance exclusions share.

Run 5's answer still does not pass, and its refusal is still at check 4.

## Loop-back 4 (plan steps 166–176, 2026-10-20)

**A new stage attempt, entered by the Build-and-Test loop-back.** The human chose "Retry
with fix" on 2026-10-20, overriding the bound of 3. Phases 1–18 are committed through
`fdc3606`, and plan steps 166–176 ran. The developer did not commit and ran no
`git add`, `git stash` or branch operation.

**The ungoverned answer is now readable, and the extractor still never selects.**

- **The agent declares its own answer.** The ungoverned prompt asks for two labelled
  lines, and the one shared extractor reads them.
- **With no declared line, today's rule applies byte for byte.** Of 7,935 harvested
  inputs, not one unlabelled input moved.
- **A loop that reached the turn ceiling with empty prose is its own outcome.** It
  appears in neither "Successful runs" nor the error outcomes, and is reported on its own
  line.
- **The governed path did not move.** `governed.py` is byte-identical and the governed
  prompt digest is `999c41e3…` at both revisions. Run 6's three governed answers are
  pinned as accepted.

### Step 166 — pre-flight, read-only

| Item | At `fdc3606` |
|---|---|
| canonical governed prompt | `999c41e31dfb7a4ba439ea7c126c649ef0d5a047a5324483da100e0925b1b1d5`, 5,044 bytes |
| ungoverned prompt | `f116574216fb232c6ab721420c7600f4e0d8c7d3a3c41370f04d2783eeb3dfb7`, 1,503 bytes |
| `meaninggate/harnesses/question.py` | `fbe0892d85aded3a0e867684549632ce6f5640d43859bdbce3c9dc1939324f3a` |
| `meaninggate/verification/reference_six_denial_rates.py` | `7332a9958974b928022ace1730100b30c2d0fdf872d908613e98525631e554f9` |
| `meaninggate/harnesses/governed.py` | `c2c2e25cfc78b6cb3dcf9aa54dc98a6d2c894f77d56c8926b0818873d8cfddcf` |
| call sites | `ungoverned.py:644` `extract_rate(final.text)` and `:661` `extract_dollar_figure(final.text)`; `verification/distribution.py:188` and `:198`. These are now at `:691`/`:708` and `:204`/`:214`, with the same callers and one implementation |
| tests on either function | `tests/foundations/test_answer_extraction.py`, `tests/harnesses/test_ungoverned_surface.py`, `tests/harnesses/_support.py`, `tests/verification/test_distribution.py`, `test_structure.py`, `_static_scan.py`, `negative_control_register.py` and `test_node_ids.txt` |
| closed sets over `OutcomeKind` | none asserted equality at `fdc3606`. `tests/harnesses/test_live.py:150` asserts membership only, and is marker-gated. `tests/ontology/test_gate.py:395`'s `set(OutcomeKind)` is the ontology gate's own enum, a different type |
| closed sets over `ModelErrorClass` | `test_model_client.py:464`, where every class has its advice, and `test_governed_surface.py:585`, where every class is exercised. Neither moves, because no class is added |

### Step 167 — failing first, on the 20 real answers

`tests/foundations/_recorded_run_6_ungoverned_answers.py` holds the 20 answers verbatim
from `live-run-6-run-record.jsonl`. Runs 03 and 20 are `""`.
`test_the_fixture_is_the_recorded_text_byte_for_byte` checks every answer against the
record's own `answer_sha256`. The new module is
`tests/foundations/test_recorded_run_6_answer_extraction.py`, with one assertion per test.

**The negative controls are green at both revisions.** All 20 answers, unlabelled, yield
no rate. Each unlabelled dollar reading is kept:

- runs 11 and 18 give `0`;
- run 14 gives `36,060,000` minor units;
- the other 17 give none.

**The refusals at `fdc3606`.** The final module was run against `fdc3606`'s source, and
42 of the step-167 assertions fail:

| Test | Failures at `fdc3606` |
|---|---|
| `test_a_recorded_answer_labelled_with_a_rate_yields_that_rate` | 18 × `assert None == 17.3`. Runs 03 and 20 pass even at `fdc3606`, because an empty answer plus the label holds one figure |
| `test_a_recorded_answer_labelled_with_dollars_yields_that_figure` | 18 × `assert None == 25200000` |
| `test_a_none_label_wins_over_a_single_rate_in_the_prose` | `assert 17.3 is None` |
| `test_a_none_dollar_label_wins_over_the_figure_in_the_prose` (run 14) | `assert 36060000 is None` |
| `test_two_equal_rate_labels_yield_that_rate` | `assert None == 17.3` |
| `test_two_equal_dollar_labels_yield_that_figure` | `assert None == 25200000` |
| `test_both_labels_together_are_each_read` | `assert None == 17.3` |
| `test_a_rate_label_alone_leaves_the_dollar_rule_unchanged` | `assert None == 17.3` |

**Run 05 plus `Rate: none` passes at `fdc3606`.** Run 05 states several distinct rates,
so its prose already yields none. The plan's "label wins over the prose" case is
therefore also asserted on a planted single-rate prose, which genuinely fails first. For
dollars, run 14 is a real single-figure answer and genuinely fails first.

The two-different-labels and none-beside-a-figure cases pass at `fdc3606` too, because
the prose rule refuses two distinct values. They are asserted at both revisions.

### Step 168 — the extractor reads the declared line (`foundations`)

**The grammar** (`meaninggate/foundations/answer_extraction.py`) has four rules.

- **What a declaration is.** A whole line is a declaration when, with `*`, `_` and
  backticks deleted and the line stripped, it full-matches one of two forms:
  - `rate:\s*(none|<figure>)\.?`, where the figure is `\d{1,3}(\.\d+)?\s?(%|percent)`;
  - `dollar\s+exposure:\s*(none|<figure>)\.?`, where the figure is
    `$\s?\d[\d,]*(\.\d+)?\s?(thousand|million|billion|K|M|B)?`.

  Both are case-insensitive. The figure fragments are the prose rule's own
  (`_RATE_FIGURE` and `_DOLLAR_FIGURE`), so one figure grammar is shared.
- **Any declaration means the prose is ignored.** Any `none` among them yields none.
  Several declared values are held to the existing one-distinct-value rule, so labels are
  never selected among.
- **No declaration means the prose rule, unchanged.**
- **A line that merely begins with the label is prose.** Seven of the 20 real answers
  (02, 07, 09, 13, 14, 15 and 19) have a `**Rate:` heading or line that is not a
  declaration.

  A hedged or parenthetical value is not a declaration either, for example
  `Rate: about 17.3%`. It falls back to the prose rule, so it can only cost a figure,
  never invent one.

The `BR2.6` docstring gains two paragraphs, "A DECLARED LABEL IS NOT A SELECTION" and
"WHAT COUNTS AS A DECLARED LINE". The measured agent designates its own answer, and the
extractor applies the same one-distinct-value rule to what it designated.

There is still one implementation, shared by the harness and the verifier. Nothing
rounds, and the sub-cent rule is unchanged. Twenty-two further grammar assertions cover:

- headings;
- markdown emphasis;
- a trailing full stop;
- letter case;
- `percent`;
- hedges;
- position;
- the dollar grammar;
- a sub-cent declaration.

Twenty of them fail at `fdc3606`. The hedge and sub-cent cases hold at both revisions.

### Step 169 — the prompt asks for the two lines (`harnesses`)

`DECLARED_ANSWER_INSTRUCTION`, in `meaninggate/harnesses/ungoverned.py`, is placed after
`ANSWER_FORMAT_INSTRUCTION` in `_render_prompt`:

> After that sentence, end your final answer with exactly these two lines: 'Rate: <figure>%', giving the rate as your answer, and 'Dollar exposure: $<figure>', giving the dollar figure, with K, M or B after it for thousands, millions or billions. If you cannot give a single rate, write 'Rate: none'; if you cannot give a single dollar figure, write 'Dollar exposure: none'. Writing none is an equally acceptable answer.

- **The constant is 418 bytes**, all ASCII, with no digit.
- **`question.py` is untouched.**
- **The ungoverned digest is re-pinned once.** It moves from `f1165742…` (1,503 bytes) to
  `963807eede57f205ce0bcd0fa865f23580e095d150f858af5fb39f4be10d4a39` (1,923 bytes). The
  difference is one inserted section, 418 bytes plus its `\n\n` separator, and a comment
  naming Phase 19 records the reason.
- **The governed digest is `999c41e3…` at both revisions**, recomputed through the
  suite's own prompt builder. A control shows the coupling the other way: a planted
  change to the new constant moves the ungoverned digest and leaves the governed digest
  on its pin.
- **`VC-7`.** Check 58 (`test_determinism.py`) now scans the constant, and
  `schema_vocabulary_named(DECLARED_ANSWER_INSTRUCTION) == []`. The scan covers:
  - every warehouse column;
  - the table name;
  - every group and status code;
  - any single capital other than K, M and B;
  - any digit.

  Planted controls prove each arm fires.

### Step 170 — the empty-prose ceiling loop is its own outcome

**The decision: a new `OutcomeKind` value, `turn_ceiling_without_answer`, not a
`ModelErrorClass`.**

- Every round trip in such a loop succeeded. The iteration carries a real provider
  request identifier and real token usage.
- `ModelErrorClass` classifies a raised exception. `model_client.py` retries any class
  that is not fatal, so an error class here would invite a retry of a call that did not
  fail.
- `set(ModelErrorClass)` is pinned by the advice test and by the governed
  every-class-exercised test, and `governed.py` is frozen.
- `team.md` reserves "error outcome" for a failed model call.

**`BR2.7` stays.** A ceiling loop that did write prose is still answered.

**Every closed set touched:**

- **U2.** The `OutcomeKind` enum, plus `ReadRunRecord.turn_ceiling_without_answer_count`.
  `test_run_record.py` enumerates the set and round-trips the kind.
- **U6.** The ungoverned harness records the kind through
  `_record_ceiling_without_answer`. It keeps:
  - the real request identifier and tokens;
  - the verbatim empty text;
  - the authored query;
  - `error_class=None`.

  The run is not in `answers`, and progress shows "turn ceiling, no answer".
- **U8.** `C15`'s `DistributionObservation` gains `turn_ceiling_without_answer_count`,
  with the invariant successful + error + ceiling == ungoverned. The other changes:
  - the undefined reason names the count;
  - a detail line reads "N of 20 reached the turn ceiling without an answer";
  - V58 and V59 are extended in place, so no verification test id is new.
- **U9.** The other changes:
  - `DistributionView` gains the field;
  - the ungoverned section always prints "N of M reached the turn ceiling without an
    answer.";
  - the no-run sentence names both causes;
  - the progress word is added;
  - `_scan.RECORD_FIELDS`, `_support.planted_distribution` and the composition
    `FIELD_TEXT` are updated.

  U9's exit register holds no outcome-kind set, and is unchanged and green.

**The negative control.** In V58, the same two empty-prose loops recorded as `answered`,
as run 6 recorded them, give 18 successful runs and 5 with no rate instead of 16 and 3.

### Step 171 — two small items, each with its own test

- **README.** The prerequisites name `bedrock:InvokeModel` on the configured model, in
  the region `MEANINGGATE_MODEL_REGION` names. The error table splits `access_denied`
  from `model_not_enabled`. Two tests cover it, each with a control:
  `test_the_readme_names_the_one_model_permission_and_its_region` and
  `test_the_readme_states_the_access_denied_advice_the_message_gives`.
- **Advice.** `_FATAL_ADVICE[ACCESS_DENIED]` is now "Check that your AWS credentials are
  current, then that model access is enabled for that model in that region."
  `ExpiredTokenException` keeps class `access_denied`.
  `test_an_expired_credential_is_advised_to_check_the_credentials_first` asserts four
  things through the real adapter:
  - the exact message;
  - the class;
  - one attempt;
  - no provider text.
- **`AccessDeniedException`.**
  `test_access_denied_keeps_its_class_its_fast_failure_and_its_message_shape` asserts
  that it keeps:
  - `ModelAccessDenied`;
  - class `access_denied`;
  - its fatality;
  - one attempt;
  - no provider text.

  Its control is that `model_not_enabled` still says "Configure model access for that
  model in that region."

**A reading to note.** Advice is keyed by class, not by provider code, so
`AccessDeniedException`'s message carries the new sentence as well. A different text for
it alone would need a new class or a `governed.py` edit, and both are excluded.

### Step 172 — the governed path, proved unchanged

- **`governed.py`** is `c2c2e25c…`, and `git diff fdc3606` over it is empty.
- **Runs 3, 4 and 5's pins are unmodified.** The only lines in the diff of
  `test_governed_surface.py` are:
  - the re-pin comment;
  - the ungoverned digest line;
  - the digest test's new control;
  - the appended run-6 section.
- **The gate revision 11 aggregator is green**, along with
  `test_the_recorded_live_answers_pass_the_whole_gate` (run 3) and the run 4 and run 5
  pins.
- **Run 6's three governed answers are pinned verbatim.** They are
  `RECORDED_RUN_6_GOVERNED_PROSE`, with the record's own digests.

  Each is accepted through `_runtime_gate_input`, via `_runtime_pass`, and never through
  `_planted_gate_input`. For each:
  - no renumbering is needed;
  - four reference-block entries are built;
  - nothing is uncited;
  - every cited figure equals its tool's presented string.

  The negative control alters one digit in either cited figure. It is refused at check 5,
  with the exact detail. The pin passes at `fdc3606` as well.

### Step 173 — both directions, measured

**Extraction.** Both extractors were run at `fdc3606` and at the new revision over 7,935
distinct inputs:

- every string literal in both trees' `meaninggate/` and `tests/`, which includes every
  existing extractor fixture;
- every recorded answer in the three run records present;
- the 20 run-6 answers alone and with each labelled form appended.

**57 outcomes moved, every one of them a run-6 answer with a declared line appended. No
unlabelled input moved**, so every unlabelled single-figure fixture keeps its value.
Nothing raised at either revision.

| Run | unlabelled rate | unlabelled $ | + both lines: rate | + both lines: $ | + `Rate: none` | + `Dollar exposure: none` |
|---|---|---|---|---|---|---|
| 01, 02, 04–10, 12, 13, 15–17, 19 | – / – | – / – | – / 17.3 | – / 25,200,000 | – / – | – / – |
| 03, 20 (empty) | – / – | – / – | 17.3 / 17.3 | 25,200,000 / 25,200,000 | – / – | – / – |
| 11, 18 | – / – | 0 / 0 | – / 17.3 | – / 25,200,000 | – / – | **0 / –** |
| 14 | – / – | 36,060,000 / 36,060,000 | – / 17.3 | – / 25,200,000 | – / – | **36,060,000 / –** |

Each cell reads `fdc3606` / new revision, and "–" is none. Each line appended alone moves
exactly as in the both-lines columns: 18 rates and 18 dollar figures. `Rate: none` moves
nothing, because no unlabelled answer had a rate.

**The suites both ways.** All four runs below are full default-selection runs in `/tmp`
copies, none of them killed.

| Run | Result |
|---|---|
| `fdc3606` tests on `fdc3606` source | 829 passed, 5 failed, 1 skipped |
| new tests on new source | 958 passed, 5 failed, 1 skipped |
| `fdc3606` tests on new source | 753 passed, 81 failed, 1 skipped |
| new tests on `fdc3606` source, Phase 19's eleven test files | 257 passed, 91 failed, 1 collection error |

**The same 5 failures appear in both same-revision runs.** They are environment-only:
the copy has no `.gitignore` and is not a git work tree. The real-tree run in step 175
has no failure.

**The 81 old-test failures on the new source, classified:**

- **69: the `fdc3606` `planted_distribution` cannot build the amended `C15`**, which now
  has a required field. With that one line added, all 69 pass.
- **4 are the intended moves:**
  - the ungoverned digest pin;
  - the `access_denied` advice;
  - V59's undefined-reason string. The 18.3 spread, the median and the four
    undefined statistics all still hold;
  - `test_every_verification_report_field_has_its_line`, the field-coverage guard
    catching the new field, as it should.
- **3 are the environment failures above.**
- **5 are suite-spawning tests** whose children contain the tests above. Four
  children were inspected, and each fails only on them:
  - harness reverse order fails on the digest pin;
  - verification reverse order fails on V59;
  - refusal-evaluation reverse order fails on an environment test;
  - the negative-control register fails on the advice test, V59 and two
    `planted_distribution` tests.

  The fifth, the default-selection child, re-runs the whole selection and was not
  inspected separately.

**Outputs that moved with no `fdc3606` test pinning them:**

- the always-printed turn-ceiling line;
- the no-run sentence;
- the progress word.

**Distribution fixtures unchanged at both revisions:**

- `NFR7.3`'s 23.1/41.4 spread of exactly 18.3;
- `NFR7.4`'s buckets;
- the 28.7-only not-demonstrated case;
- V60–V62;
- R84.

### Step 174 — not in this phase, recorded and not changed

Each item is unchanged and unattempted:

- **No last-turn warning to the ungoverned agent.**
- **`TURN_CEILING = 8`** in both harnesses.
- **The `NFR7` expectation**, `EXPECTED_DISTINCT_VALUE_COUNT = 5` and
  `EXPECTED_SPREAD_POINTS = 5.0`, with no line of either in the diff.
- **The `UMP0000` / `UMP0002` citation observation.** It is not touched, because
  `governed.py`, the ontology and the policy data are not in the diff.
- **The gate revisions' accepted limits, R-11, R-21, row 27, M3 and M6.** Their tests are
  unmodified and green.

### Step 175 — the whole default selection, lint and types, in the real work tree

| Check | Command | Result |
|---|---|---|
| tests | `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider` | **964 passed, 6 deselected** in 960.50 s, exit 0, run alone and not killed. The 6 deselected are the `live_model` runs. That is up from 835 by 129: 117 in the new extraction module, 4 in the run-6 governed pin, 2 each in measurement, transport and the README, and 1 each in the run record and progress |
| lint | `.venv/bin/ruff check --no-cache .` | **All checks passed!** |
| format | `.venv/bin/ruff format --no-cache --check .` | **372 files already formatted** |
| types | `.venv/bin/mypy --cache-dir /tmp/p19-mypy` | **Success: no issues found in 93 source files** |
| types, 3.11 | `.venv/bin/mypy --python-version 3.11 --cache-dir /tmp/p19-mypy` | **Success: no issues found in 93 source files** |
| governed prompt digest | the suite's pin, plus a direct recomputation | `999c41e3…`: **byte-identical, no re-pin** |
| ungoverned prompt digest | same | `963807ee…`: **re-pinned once** |
| `question.py`, `reference_six_denial_rates.py`, `governed.py` | `git diff fdc3606` | **empty**, with digests as in step 166 |

**No model access, no credentials and no spend**, and no new live call in the default
suite. Every measurement ran in a `/tmp` copy. The workspace's `meaninggate-output/` and
`meaninggate-warehouse/` predate this phase, and were fingerprinted before and after the
real-tree run: they are identical.

**`source-manifest.json` was updated for the units whose writes it lacked.**

- **Runner:** gains `meaninggate/foundations/answer_extraction.py`,
  `tests/foundations/test_run_record.py` and the two new `tests/foundations/` files,
  keeping its sorted order. It now has 99 writes.
- **Harnesses:** owns `answer_extraction.py` and its test module, and gains the two new
  test files. It now has 24 writes.
- **Foundations and verification:** unchanged, because every moved path is already
  listed.

`traceability.json` is unchanged: every upstream id this phase serves is already listed.

**Files changed.**

| File | Change |
|---|---|
| `meaninggate/foundations/answer_extraction.py` | the declaration grammar, the shared figure fragments, `_declarations`, `_stated`, and the extended `BR2.6` docstring |
| `meaninggate/foundations/run_record.py` | `OutcomeKind.TURN_CEILING_WITHOUT_ANSWER`, and `ReadRunRecord.turn_ceiling_without_answer_count` |
| `meaninggate/foundations/model_client.py` | the `access_denied` advice sentence and its comment |
| `meaninggate/harnesses/ungoverned.py` | `DECLARED_ANSWER_INSTRUCTION` in `_render_prompt`, ceiling tracking, `_record_ceiling_without_answer`, and docstrings |
| `meaninggate/verification/distribution.py` | the new count, the invariant, the reason, the detail line, and the docstring |
| `meaninggate/runner/composer/views.py`, `ungoverned_section.py`, `progress.py` | the field, the always-printed line, the no-run sentence, and the progress word |
| `README.md` | the permission sentence, and the split error rows |
| `tests/foundations/_recorded_run_6_ungoverned_answers.py`, `test_recorded_run_6_answer_extraction.py` | **new** |
| `tests/foundations/test_run_record.py`, `test_model_client.py`; `tests/harnesses/test_determinism.py`, `test_governed_surface.py`, `test_measurement.py`, `test_transport.py`; `tests/runner/_scan.py`, `_support.py`, `test_composition.py`, `test_progress.py`, `test_readme.py`; `tests/verification/test_distribution.py` | new tests and controls, the re-pin, and the closed-set updates. No earlier assertion was weakened |

### Found while working — recorded, not acted on

- **Truncation is a risk to the end-of-answer lines in run 7.** Nine of run 6's 18
  non-empty ungoverned answers end mid-sentence: 01, 02, 04, 05, 08, 10, 12, 14 and 16.
  `MAX_TOKENS` is 2048, and the stop reason is not recorded.

  An answer cut off before its two lines falls back to the prose rule. That is honest,
  but it may leave run 7 short of `NFR7` for a reason that is not the thesis. The
  extractor already reads a declaration wherever it sits. The human's options include:
  - asking for the lines first;
  - raising the token ceiling;
  - recording the stop reason.
- **`BR4.3` enumerates four progress outcomes, and there are now five.** The functional
  design was not edited.
- **A non-ceiling iteration with empty prose is still `answered`** and still counts as a
  successful run. Step 170 is scoped to the ceiling loop. Run 6's persisted record is
  retained evidence, and still reads runs 03 and 20 as `answered`.
- **The governed harness's ceiling stays `error` with no class**, because `governed.py`
  is frozen. The two harnesses therefore record an exhausted loop differently.

### Step 177 — amendment: the two declared lines open the final answer (2026-10-21)

**By human decision on 2026-10-21, after the truncation finding below.** Only step 177
ran. Steps 166–176's work is as it was left, and this subsection supersedes three things
recorded above:
- step 169's constant text and its ungoverned digest;
- step 175's counts;
- the first item under "Found while working", whose first option is now taken.

The developer did not commit.

**The constant.** `DECLARED_ANSWER_INSTRUCTION` in `meaninggate/harnesses/ungoverned.py`
now reads:

> Begin your final answer with exactly these two lines, before anything else: 'Rate: <figure>%', giving the rate as your answer, and 'Dollar exposure: $<figure>', giving the dollar figure, with K, M or B after it for thousands, millions or billions. If you cannot give a single rate, write 'Rate: none'; if you cannot give a single dollar figure, write 'Dollar exposure: none'. Writing none is an equally acceptable answer. Then give your explanation, still ending with the one sentence beginning 'Root cause:'.

- **No wording ties the lines to the end any more.** "After that sentence, end your
  final answer with" is gone.
- **The `Root cause:` sentence is named, not restated by hand.** It is built from
  `ROOT_CAUSE_LABEL`, which `ungoverned.py` already imports, so the constant and the
  shared format line cannot disagree.
- **The rest is unchanged.** It is 509 bytes (418 before), all ASCII, with no digit,
  with `none` equally acceptable and K, M or B as before.
- **Its comment gains a paragraph** saying why the lines come first. It also says that
  raising `MAX_TOKENS` (`TC-5`) and recording the stop reason are the human's options,
  and that neither is taken.

**No grammar change.** With docstrings stripped, the AST of `answer_extraction.py` is
identical before and after. Only its `BR2.6` docstring changed: it says the prompt asks
for the lines first, and that they are read wherever they sit.

In `ungoverned.py`, the only code change is the constant's value.

**Digests.**

| | ungoverned prompt | governed prompt |
|---|---|---|
| at `fdc3606` | `f116574216fb232c6ab721420c7600f4e0d8c7d3a3c41370f04d2783eeb3dfb7`, 1,503 bytes | `999c41e31dfb7a4ba439ea7c126c649ef0d5a047a5324483da100e0925b1b1d5`, 5,044 bytes |
| after steps 166–176 | `963807eede57f205ce0bcd0fa865f23580e095d150f858af5fb39f4be10d4a39`, 1,923 bytes | the same, byte-identical |
| after step 177 | `19e35bff99d96f5fb09be38b9dda473d86ad8be2be47b850bc61e06822fb45c2`, 2,014 bytes | the same, byte-identical |

All three were recomputed through the suite's own prompt builder. Before and after the
amendment, the two ungoverned prompts differ in one line only, the constant's (+91
bytes). The governed prompt files compare byte-identical.

`UNGOVERNED_PROMPT_SHA256` was re-pinned within the same uncommitted re-pin, and its
comment records the three values. `question.py` and `governed.py` are untouched.

Check 58 (`test_both_harnesses_ask_one_question_naming_no_column`) scans the new text,
and `schema_vocabulary_named(DECLARED_ANSWER_INSTRUCTION) == []`.

**New tests, each its own.** All are in
`tests/foundations/test_recorded_run_6_answer_extraction.py` unless noted. The module
gains `RUNS_CUT_OFF_MID_SENTENCE`, `declared_first` and `cut_at_recorded_length`.

| Test | What it asserts | Pre-amendment tree | Now |
|---|---|---|---|
| `test_nine_recorded_answers_end_mid_sentence` | the nine non-empty answers that do not end in `.`, `!` or `?` are exactly 01, 02, 04, 05, 08, 10, 12, 14 and 16; run 04 ends at "Root cause: The" | passed | passed |
| (a) `test_a_cut_off_answer_declared_first_yields_the_declared_rate` | for each of the nine, with both lines prepended, the rate is 17.3. Two forms per run: the whole text, and the text cut at the recorded answer's length, so the same output budget is spent. The lines survive the cut | 18 passed | 18 passed |
| (a) `test_a_cut_off_answer_declared_first_yields_the_declared_dollars` | the same two forms; the dollar figure is 25,200,000 minor units | 18 passed | 18 passed |
| (b) `test_a_cut_off_answer_declared_last_loses_the_declared_rate` | with the lines appended and then cut at the recorded length, what is left is exactly the recorded text, and the rate is none | 9 passed | 9 passed |
| (b) `test_a_cut_off_answer_declared_last_loses_the_declared_dollars` | the same cut. The dollar figure is never the declared one, only the prose reading: none for eight runs, and 36,060,000 for run 14, whose prose states one figure | 9 passed | 9 passed |
| (c) `test_the_declared_lines_instruction_precedes_the_transcript_and_the_closing`, in `tests/harnesses/test_governed_surface.py` | in the pinned ungoverned prompt, the order is the shared format line, then the instruction (exactly once), then `Tool call 1:`, then `_CLOSING` as the last section. **NEGATIVE CONTROL:** the same prompt with the instruction moved behind the transcript is refused by the same predicate | passed | passed |

Every new test passes at the pre-amendment tree. That is expected: the grammar and the
instruction's position in the prompt are unchanged, and the amendment changes only what
the prompt asks for. For (a) that is the point, because cutting after the lines costs
nothing.

(b) holds at both trees, because it models the cut, not the prompt. At the
pre-amendment tree, the only new failure is the digest pin itself:
`'963807eede57…39f4be10d4a39' == '19e35bff99d9…1e06822fb45c2'`.

Two docstrings that described the lines as asked for at the end now say they are
asked for first: `labelled()` and `test_a_declaration_is_read_wherever_it_sits`.

**Not in scope, recorded and not attempted:**
- raising `MAX_TOKENS` (shared configuration, `TC-5`);
- recording the stop reason (a run-record field change).

**The whole default selection, lint and types, in the real work tree.**

| Check | Command | Result |
|---|---|---|
| tests | `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider` | **1,020 passed, 6 deselected** in 961.95 s, exit 0, run alone and not killed. The 6 deselected are the `live_model` runs. Up from 964 by 56: 1 fixture fact, 36 for (a), 18 for (b) and 1 for (c) |
| lint | `.venv/bin/ruff check --no-cache .` | **All checks passed!** |
| format | `.venv/bin/ruff format --no-cache --check .` | **372 files already formatted** |
| types | `.venv/bin/mypy --cache-dir /tmp/p177-mypy` | **Success: no issues found in 93 source files** |
| types, 3.11 | `.venv/bin/mypy --python-version 3.11 --cache-dir /tmp/p177-mypy` | **Success: no issues found in 93 source files** |

No model access, no credentials and no spend. `meaninggate-output/` and
`meaninggate-warehouse/` were fingerprinted before and after, and are identical.

`source-manifest.json` is unchanged. Every path this step wrote is already among the
runner's and the harnesses' writes:
- `meaninggate/harnesses/ungoverned.py`;
- `meaninggate/foundations/answer_extraction.py`;
- `tests/harnesses/test_governed_surface.py`;
- `tests/foundations/test_recorded_run_6_answer_extraction.py`.

**What run 7 should know.** The lines now come first, so a cut at the token ceiling
removes explanation, not the declaration. The prose rule still governs any answer that
declares nothing. A cut that falls inside the two lines would lose the dollar line, the
rate line or both, but at 34 characters the lines come far before any of run 6's cut
points, the earliest of which was 1,492 characters.

**HARD STOP: "COMMIT — human (loop-back 4)".** The developer did not commit. After the
commit, all nine units are re-reviewed, and Build and Test runs live run 7.
