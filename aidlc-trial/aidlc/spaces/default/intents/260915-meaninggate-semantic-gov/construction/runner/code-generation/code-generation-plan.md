# Code Generation Plan — unit `runner`

This plan creates the package `meaninggate/runner/` with its subpackage `meaninggate/runner/composer/`,
the two entry modules `meaninggate/__main__.py` and `meaninggate/six_definitions.py`, and the suite side
under `tests/runner/`. Together they implement checks `R1`–`R96`, the opt-in `RL1` and `RL2`, and the
procedures `CG1`–`CG8` of `../infrastructure-design/cicd-pipeline.md`. Before any of that, it makes the
twelve cross-unit changes of `SD1`, which `BR16.2` assigns to this unit and the human approved
(functional-design `Q12`).

**This is the last unit, and it has four phases, plus a fifth added by Build-and-Test loop-back 1.**
Phases 1–4 are done and committed. Phase 5, steps 47–59, is the only work in the current attempt. Two of
the original phases end at a hard stop, and Phase 5 ends at one too.

- **Phase 1** makes `SD1`'s twelve changes, one at a time, each with its failing-first test and the
  other units' suites green after it. It ends at a conditional hard stop: **the whole default selection
  must be green before any runner module is written.**
- **Phase 2** builds U9's modules and tests layer by layer, as `logical-components.md` lists them, and
  then updates U8's literals and register.
- **Phase 3** rewrites the README from measurement (`CG8`) and ends at **HARD STOP — "COMMIT — human"**,
  the candidate commit `A` that `CG6`'s clean clone (`D9`) needs.
- **Phase 4** begins only after the human commits. It runs the clean clone on 3.12.13 and on 3.11.15,
  `CG7`'s timing protocol (a hard stop if the maximum is over 60.0 s), `CG8`'s comparison, a possible
  README-only commit that is again the human's, and the deliverables.

The developer never commits, never runs `git add`, `git mv`, `git rm` or `git commit` on the real
repository, and never runs plain `git status`. Git write verbs are used only inside scratch repositories
under `tmp_path`, and inside clones under `/tmp/u9cg/`. Nothing is installed outside `/tmp`, except the
two new pins into the project's own `.venv/` at step 14, which `SD1` step 12 requires.

## Files this plan creates or changes

Phase column: **1** means `SD1`, before any runner module. **2** means the runner build. **3** means the
README. Every file here lands in candidate commit `A`.

### Inside this unit: runtime modules

Thirty-three runtime modules, exactly as `logical-components.md` lists them.

**Entry modules, `meaninggate/` (2):**

| File | Role | Phase |
|---|---|---|
| `__main__.py` | `python -m meaninggate`. It imports `main` through the runner's lazy public surface. Beyond that import its only statement is `if __name__ == "__main__": raise SystemExit(main())` (`R64`) | 2 |
| `six_definitions.py` | `python -m meaninggate.six_definitions`, in the same shape, importing the six-rate entry point through the same lazy surface | 2 |

**`meaninggate/runner/` — `DemonstrationRunner` (19):**

| File | Role | Phase |
|---|---|---|
| `__init__.py` | Lazy public surface (PEP 562), a literal `__all__`, and a drift guard against the export mapping. It imports no submodule eagerly | 2 |
| `entry.py` | `main()` and `run_command(argv, *, dependencies, claim_count_for_tests=None)`, with the keyword keyword-only. Dispatch by command, **the one broad handler**, `KeyboardInterrupt` and `BrokenPipeError` by name, and the trailer on every path | 2 |
| `dependencies.py` | `RunnerDependencies`, the seams tests replace. The default is built lazily, so the model-free and six-rate paths never import the transport | 2 |
| `command_line.py` | `RunnerCommand`, `OutputFlags`, `StdoutArgumentParser`, `ArgumentsRefused`, `parse_invocation`, and the `--help` text with the exit register | 2 |
| `model_settings.py` | `ModelAccessSettings`, the three anchored patterns, `setting_is_valid` (the only caller, with `fullmatch`), `read_raw` and `validate`. The temperature stays a `str` | 2 |
| `refusals.py` | **The refusal catalogue**: `RefusalKind` with its nine kinds, `PreflightRefusal`, `StartRefused`, and the message builders | 2 |
| `stops.py` | `typed_stage_errors()`, built when first needed, and `error_block_for(error, stage)` | 2 |
| `output_layout.py` | `OutputLayout`, the paths, the invocation identifier, the three claims, the results pre-check and post-check, and `claimed_warehouse`, the only deletion site | 2 |
| `clock.py` | The one UTC wall clock: ISO 8601 to the second with `Z`, and the basic form for the identifier | 2 |
| `output_stream.py` | `OutputStream`, the only writer to `sys.stdout`. ASCII asserted, flush on request, and a closed pipe turned into a stop through `os.devnull` | 2 |
| `progress.py` | `ProgressReporter`, `StageProgressEvent`, the stage labels, and the four callbacks | 2 |
| `world_stages.py` | Stages 1–3 for all four commands | 2 |
| `harness_stages.py` | Stages 4–5 of a full run. It is the one module that imports the ungoverned harness directly, which is what makes `V20`'s reverse half bite | 2 |
| `verification_stage.py` | Stage 6, `VerificationReportRefused`, U5's display records, U8's spread reading and U8's `C14` read | 2 |
| `display_values.py` | The conversion to composer values: `present()`, rows by `check_identifier`, the name lookup, the run shown by position | 2 |
| `exit_decision.py` | `ExitStatus`, `ExitReason`, `decide` and the trailer words | 2 |
| `demonstration_run.py` | The full run, the model-free run, and `EXPECTED_DURATION_MINUTES` | 2, then 3 |
| `six_definitions_run.py` | The six-rate command. It imports nothing from the transport, the gate or the verifier | 2 |
| `scoring_run.py` | The scoring command | 2 |

**`meaninggate/runner/composer/` — `ReportComposer` (12).** Every module imports only
`meaninggate.foundations.output_vocabulary` and `meaninggate.runner.composer.*`.

| File | Role | Phase |
|---|---|---|
| `__init__.py` | Lazy public surface | 2 |
| `views.py` | Read-only Protocols over `C15` rows and the distribution, and plain value types for every section and for `ErrorBlockContent` | 2 |
| `text.py` | 76-column wrapping, indent 14, the split-at-80 rule, `colour_span` (the only emitter of `\x1b[`), and the ASCII assertion | 2 |
| `run_section.py`, `contrast_section.py`, `ungoverned_section.py`, `governed_section.py`, `verification_section.py`, `six_definitions_section.py`, `scoring_section.py` | One section each | 2 |
| `error_block.py` | `ERROR:` blocks | 2 |
| `trailer.py` | The `RESULT:` sentence | 2 |

`logical-components.md` allows two modules to merge when their concept turns out to be one. It forbids
merging away the composer subpackage, the single broad handler in `entry.py`, and `refusals.py`. Any
merge is recorded in the code summary, and `V12`'s literal then records the measured count.

### Tests: `tests/runner/`

Twenty files. Nineteen are `logical-components.md`'s suite-side list. The twentieth, `test_live.py`, is
named by `cicd-pipeline.md` for `RL1` and `RL2` and is missing from that list (see Assumptions).

| File | Checks | Phase |
|---|---|---|
| `__init__.py` | Empty package marker | 2 |
| `_support.py` | Stubs: counting, throttling and fatal transports; stub harnesses; a stub verifier; planted reports, files and answers; the module-scoped 300-claim world builder; and `assert_portable_capture`, `R50`'s predicate, applied to every capture. Not collected | 2 |
| `_guard.py` | The guarded environment built from nothing, the recording `sitecustomize` (`connect`, `connect_ex`, `create_connection`, `ModelClient.__init__`, `boto3.client`), the `atexit` module report, and its reader. Not collected | 2 |
| `_scan.py` | U9's scans, built on U8's `tests/verification/_static_scan.py`. No second walker. Not collected | 2 |
| `test_command_line.py` | `R1`–`R6` | 2 |
| `test_preflight.py` | `R7`–`R14` | 2 |
| `test_output_files.py` | `R15`–`R20` | 2 |
| `test_sequencing.py` | `R21`–`R24`, `R38` | 2 |
| `test_exit_register.py` | `R25`, `R26`, `R28` | 2 |
| `test_composition.py` | `R27`, `R29`–`R36`, `R47`–`R50` | 2 |
| `test_scoring.py` | `R37` | 2 |
| `test_failure_paths.py` | `R39`–`R42` | 2 |
| `test_progress.py` | `R43`–`R46` | 2 |
| `test_terminal_path.py` | `R51`, `R52` | 2 |
| `test_structure.py` | `R53`–`R64`, `R66`, `R73`–`R76` | 2 |
| `test_default_world.py` | `R65`, `R70`–`R72`, and the default-world half of `R67` and `R68`. **Deselected by check 61's child** | 2 |
| `test_persisted_files.py` | `R67`–`R69` on stubbed runs | 2 |
| `test_readme.py` | `R77`–`R81` | 3 |
| `test_live.py` | `RL1`, `RL2`, marked `live_model` | 2 |
| `release_measurements.py` | `CG7` and `CG8`, and `D9`'s clean-clone run steps. Not collected | 2 |

`pyproject.toml` needs no change. `testpaths = ["tests"]` collects `tests/runner/`, `python_files =
["test_*.py"]` keeps `_support.py`, `_guard.py`, `_scan.py` and `release_measurements.py` uncollected,
and `live_model` already exists.

### Outside this unit

**`SD1`'s twelve steps (Phase 1)**, as `security-design.md` and `logical-components.md` list them, plus the
bookkeeping `cicd-pipeline.md` group L requires:

| Step | Check | Files | Decided |
|---|---|---|---|
| 1 | `R82` | `meaninggate/verification/reference_shape.py`, `meaninggate/verification/__init__.py`; `tests/verification/test_shape.py`, `test_node_ids.txt`, `negative_control_register.py` | `Q8`, `Q12` |
| 2 | `R83` | `meaninggate/verification/evaluation_results.py`; `tests/verification/test_results.py`, `test_node_ids.txt`, `negative_control_register.py` | `Q8` |
| 3 | `R84` | `meaninggate/verification/distribution.py`; `tests/verification/test_distribution.py`, `test_node_ids.txt`, `negative_control_register.py` | `Q7` |
| 4 | `R85` | `meaninggate/harnesses/transport.py`, `meaninggate/harnesses/__init__.py`; `tests/harnesses/test_transport.py` | `Q6` |
| 5 | `R86` | **new** `meaninggate/harnesses/progress.py`; `governed.py`, `ungoverned.py`, `meaninggate/harnesses/__init__.py`; `tests/harnesses/test_measurement.py`, `test_governed_surface.py`; `tests/verification/test_structure.py` (`V12`, `V20`) | `Q6` |
| 6 | `R87` | `tests/harnesses/test_determinism.py` | `Q10` |
| 7 | `R88` | `meaninggate/refusal_evaluation/scoring.py`; `tests/refusal_evaluation/test_scoring.py`, `test_node_ids.txt` | `Q6` |
| 8–10 | `R89`–`R91` | `meaninggate/foundations/output_vocabulary.py`; `tests/foundations/test_output_vocabulary.py` | NFR `Q2`, FD `Q5` |
| 11 | `R92` | `meaninggate/synthetic_data/warehouse.py`; `tests/synthetic_data/test_warehouse.py` | FD `Q3` |
| 12 | `R93` | `requirements.txt`; `tests/test_packaging.py` | NFR `Q1` |

**With the runner (Phase 2):** `tests/verification/test_structure.py` (`V12`, `V20`, `V21`, `V22`) and
`tests/verification/negative_control_register.py`, plus `test_negative_control_register.py`'s `V71` count
literal (`R94`, `R95`).

**Phase 3:** `README.md` (`BR14.1`–`BR14.7`, `CG8`).

**Phase 7 (loop-back 3, steps 66–73).** Two existing files, changed in place.

| Step | Unit | Runtime files | Test files |
|---|---|---|---|
| 67 | U6 | — | `tests/harnesses/test_governed_surface.py` (a runtime-shaped ledger helper, and both recorded answers as fixtures) |
| 68 | U6 | `meaninggate/harnesses/governed.py` (check 4 only) | `tests/harnesses/test_governed_surface.py` |
| 69, 70 | U6 | only if a divergence is found and the human approves the change | `tests/harnesses/test_governed_surface.py` |
| 70b | U6 | `meaninggate/harnesses/governed.py` (check 1's permitted run: markdown emphasis) | `tests/harnesses/test_governed_surface.py` |
| 70c | U6 | `meaninggate/harnesses/governed.py` (check 5: figure-bearing markers only) | `tests/harnesses/test_governed_surface.py` |
| 70d | U6 | comments only, at the three unreachable sites | — |
| 72 | — | — | the record: `code-summary.md`, and `source-manifest.json` only if a new path appears |

**Phase 6 (loop-back 2, steps 60–65).** Two existing files, changed in place.

| Step | Unit | Runtime files | Test files |
|---|---|---|---|
| 61 | U6 | `meaninggate/harnesses/governed.py` (check 1's marker span only) | `tests/harnesses/test_governed_surface.py` |
| 61b | U6 | `meaninggate/harnesses/governed.py` (the figure tokeniser's section-reference exclusion) | `tests/harnesses/test_governed_surface.py` |
| 62–64 | — | — | the record: `code-summary.md`, and `source-manifest.json` only if a new path appears |

**Phase 5 (loop-back 1, steps 47–59).** Every file below is an existing file changed in place. No new
module is created.

| Step | Unit | Runtime files | Test files |
|---|---|---|---|
| 48, 50 | U2 | `meaninggate/foundations/model_client.py`, `run_record.py` | `tests/foundations/test_model_client.py` |
| 49, 50 | U6 | `meaninggate/harnesses/transport.py` | `tests/harnesses/test_transport.py`, `test_governed_surface.py`, `test_measurement.py` |
| 50 | U7, U8 | — | `tests/refusal_evaluation/test_scoring.py`; `tests/verification/test_distribution.py`, `negative_control_register.py`, `test_negative_control_register.py` |
| 51, 52 | U9 | `meaninggate/runner/model_settings.py`, `scoring_run.py`, `refusals.py` | `tests/runner/test_preflight.py`, `test_persisted_files.py`, `test_composition.py` |
| 53 | U6, U9 | `meaninggate/harnesses/ungoverned.py`; `meaninggate/runner/harness_stages.py`, `world_stages.py` or `demonstration_run.py` (where the model-free path reaches it), `display_values.py`, `composer/governed_section.py`, `composer/views.py` | `tests/harnesses/test_ungoverned_surface.py`; `tests/runner/test_composition.py`, `_support.py`; `tests/verification/test_structure.py` |
| 54 | U9 | — | `tests/runner/test_composition.py`, only if no assertion exists |
| 55 | U3, U4, U8, U9 | — | `tests/synthetic_data/test_manifest.py`, only if no push-only test exists; the four units' `code-generation/traceability.json` |
| 56 | U9 | `README.md` | `tests/runner/test_readme.py`, only where its clause scan pins the variables' text |

No `.gitignore` change: U9 adds no ignore rule (`SD5`). `pyproject.toml` is unchanged. U5's owed `-B`
in `tests/semantic_layer/_support.py` stays owed to U5, and `CG5` removes its known residue by name.

### Counts, verified by script

Each figure below was taken by `grep` from the two frozen documents, not typed from their prose:

- `cicd-pipeline.md`: `grep -oE '^\| R[0-9]+ '` gives **96** distinct checks. `RL` gives **2**, and `CG`
  gives **8**. The group table's sum, 6 + 8 + 6 + 18 + 4 + 4 + 6 + 14 + 3 + 7 + 5 + 15, is 96.
- `logical-components.md`: the module rows under each heading are **2** entry modules (lines 27–28),
  **19** `DemonstrationRunner` modules (lines 34–52), **12** `ReportComposer` modules (lines 61–72) and
  **19** suite-side modules (lines 78–96), 52 rows in all. Of the suite side, **5** are not collected:
  `__init__.py`, `_support.py`, `_guard.py`, `_scan.py` and `release_measurements.py`.
- `cicd-pipeline.md` names **18** distinct `tests/runner/` files. Their union with `logical-components.md`'s
  19 is **20**. The only file not in both is `test_live.py`.

The plan's totals, then:

| What | Count |
|---|---|
| New runtime modules in this unit (2 + 19 + 12) | **33** |
| New runtime module elsewhere (`harnesses/progress.py`) | **1** |
| New suite files under `tests/runner/` (19 + `test_live.py`) | **20**: 14 default-path test modules, 1 live module, 5 uncollected |
| Existing runtime or configuration files changed (verification 4, harnesses 4, `scoring.py`, `output_vocabulary.py`, `warehouse.py`, `requirements.txt`, `README.md`) | **13** |
| Existing test files changed (`tests/verification/` 7, `tests/harnesses/` 4, `tests/refusal_evaluation/` 2, and one each in `tests/foundations/`, `tests/synthetic_data/` and `tests/`) | **16** |
| **Files written in all** | **83**: 54 new and 29 changed |
| Checks in `tests/runner/` (`R1`–`R81`) plus checks in other units' files (`R82`–`R96`) | 81 + 15 = **96** |
| Test functions in `tests/runner/`: 81 checks, one each, plus the default-world half of `R67`/`R68` as one function, plus `RL1` and `RL2` | **84**: 82 default-path and 2 live |
| Node-ID lines added: `tests/verification/test_node_ids.txt` (`R82`–`R84`), `tests/refusal_evaluation/test_node_ids.txt` (`R88`) | **3** and **1** |
| U8 register: suite entries at steps 1–3; exception-class entries with the runner | **3**, then **at least 3** (47 → at least 50) |

## Ordered steps

### Phase 1 — `SD1`'s twelve cross-unit changes

**The protocol for every step in this phase** (`SD1`, `cicd-pipeline.md` group L, decided `Q12`):

1. Write the step's failing-first test, and run it **alone**. It must fail, **for the reason stated**.
   A failure for another reason is not the failing-first run; fix the test and run it again.
2. Make the change at its one site.
3. Run the failing-first test again, and see it pass.
4. Run the "green after" suites. **Only then does the next step start.**
5. Record the failing run, the passing run and every green-after run in the code summary (`CG1`).

Every run uses `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider`. Changes are
never batched: two changes in one run could not tell which one broke a suite.

**The bookkeeping rules**, which are part of each step, because the green-after run fails without them:

- A new top-level test in `tests/verification/test_*.py` gets a line in `tests/verification/test_node_ids.txt`,
  labelled with this unit's check number (`R82`, `R83`, `R84`), for U8's `V82`. It also gets a suite entry
  in `negative_control_register.py`, naming a cheap control that `V74`'s child can run, for U8's `V71`.
- A new test in `tests/refusal_evaluation/` gets a line in its `test_node_ids.txt`, for U7's `E31`. If it
  is parametrized, each collected node gets its line.
- A new exception class anywhere under `meaninggate/**` gets a register entry in the same step, and
  `test_negative_control_register.py`'s `len(by_ast) == 47` literal moves to the measured count, with a
  comment naming the class that moved it. `SD1` introduces no class by design. If an implementation adds
  one (for example to refuse `C15` amendment 5's invariants), this rule applies in that step.

1. **Pre-flight, read-only.**
   - `git branch --show-current` prints `main`, and `git --no-optional-locks log --oneline -1` prints
     `1b68411`. If not, stop and report. `team.md`'s "currently `master`" note is stale.
   - `git --no-optional-locks ls-files --others --exclude-standard` outside `aidlc/` prints nothing, so no
     untracked application source exists.
   - `meaninggate/runner/`, `tests/runner/`, `meaninggate/__main__.py` and `meaninggate/six_definitions.py`
     do not exist. `/tmp/u9cg/` does not exist; create it.
   - Record the cache listing of the working tree (`__pycache__`, `.ruff_cache`, `.mypy_cache`,
     `.pytest_cache`, outside `.venv/`) as the baseline for `CG5`. Record that `meaninggate-output/` and
     `meaninggate-warehouse/` are absent at the root.
   - `.venv/bin/python --version` prints `Python 3.12.13`.
   - Record the listings of `~/.local/bin`, `~/.local/share/uv`, `~/.cache/uv` and `~/.config/uv`, for the
     comparison after the 3.11 fetch at step 14.
2. **Verify the runner and record the commands.** Run the whole default selection once, cache-free, and
   record the baseline: the last measured figures are 546 passed and 4 deselected, 663.45 s. Record each
   step's green-after command in `unit-test-instructions.md`. `tests/runner/` does not exist yet; its
   unit-scoped command is recorded at step 17.
3. **`SD1` step 1, U8: `read_spread`, `SpreadReading` and the reader exports (`R82`).**
   - Failing first: `tests/verification/test_shape.py::test_the_spread_reading_is_exported_and_agrees_with_the_shape_row`.
     Planted records inside and outside the band give a `position` equal to the shape row's own detail
     word, and the same ratio text. It fails with `ImportError`.
   - Change: `reference_shape.py` adds `SpreadReading` and `read_spread(records)`, built only from the
     existing `_spread`, `_two_places`, `spread_differences` and the pinned band. It carries the ratio
     text, the two band edges, `position` and the lowest and highest `MetricName`. `verification/__init__.py`
     exports it, and `read_evaluation_results`, `EvaluationResults` and `FIXTURE_IDENTIFIER_PREFIX`, through
     the lazy mapping and the literal `__all__`.
   - Bookkeeping: the `R82` node-ID line and its suite entry.
   - Green after: `tests/verification/`.
4. **`SD1` step 2, U8: per-expectation counts on a clean row only (`R83`).**
   - Failing first: a new `tests/verification/test_results.py::test_per_expectation_counts_appear_on_a_clean_row_only`.
     A planted valid file with known splits shows "answer-expecting: m met, n not met, of k" and the
     refuse-expecting line. Flipping one verdict moves them. A `fixture-` file, which is `FAIL`, shows
     neither. It fails because the lines are absent.
   - Change: `evaluation_results.results_finding` appends the two lines **only when `problems` is empty**.
   - Bookkeeping: the `R83` node-ID line and its suite entry. Green after: `tests/verification/`.
5. **`SD1` step 3, U8: `C15` amendment 5 (`R84`).**
   - Failing first: a new `tests/verification/test_distribution.py::test_dollar_range_and_error_classes_hold_their_invariants`.
     Each invariant breach is refused at construction. Answered iterations stating `$2.1M`, `$3.4M` and
     nothing give a count of 2 and the minor-unit bounds. The class counts sum to `error_outcome_count`.
     It fails with `TypeError`, an unexpected keyword.
   - Change: `DistributionObservation` gains the four fields and their three invariants in
     `__post_init__`. The dollar figures come through U2's `extract_dollar_figure` only. Classes are
     counted in `ModelErrorClass` declaration order, `"unclassified"` when there is none, and only above
     zero.
   - Bookkeeping: the `R84` node-ID line and its suite entry. Green after: `tests/verification/`.
6. **`SD1` step 4, U6: `resolve_credential_source` (`R85`).**
   - Failing first: a new `tests/harnesses/test_transport.py::test_credential_source_resolves_without_a_client_or_a_connect`,
     run in a child whose environment is built as `SD6` specifies, with metadata disabled and a recording
     `connect`. It uses U6's own guarded-environment pattern (`test_determinism.py`'s
     `_guarded_environment`), because U6 cannot import `tests/runner/`. Cases: "unresolvable" with no
     `connect` recorded; `env` with sentinel keys; `ProfileNotFound` for `AWS_PROFILE=nosuch`. An AST
     assertion checks that the `except` names `BotoCoreError` and nothing broader. It fails with
     `ImportError`.
   - Change: `transport.py` adds `CredentialSource` and `resolve_credential_source(region)`, importing
     boto3 inside the function and calling `boto3.session.Session(region_name=...).get_credentials()`. No
     client is constructed. `harnesses/__init__.py` exports both.
   - Green after: `tests/harnesses/` (check 61 included), `tests/refusal_evaluation/`, `tests/verification/`.
7. **`SD1` step 5, U6: `harnesses/progress.py` and both callbacks (`R86`), and U8's two module-count
   literals.**
   - Failing first: `tests/harnesses/test_measurement.py::test_ungoverned_progress_events_precede_their_calls`
     and `tests/harnesses/test_governed_surface.py::test_governed_progress_events_precede_their_calls`,
     each run alone, with a stub transport that records the events it has seen at call time. Each started
     event precedes its iteration's first `invoke`. A throttled-once iteration finishes with
     `retry_attempts` 1. A fatal error on iteration 3 is reported before `UngovernedRunAbandoned`
     propagates. A `V1` rejection is reported before `GovernedAnswerRejected`. With no callback there are
     no events. Each fails with `TypeError`.
   - Change: the new module holds `IterationProgress`, field for field with `entities.md`'s
     `IterationProgressEvent`, and `IterationProgressCallback`, and imports only `foundations.run_record`.
     `presented_rate` is formatted by U6. Both constructors gain `progress_callback=None`. "Started" is
     emitted after the iteration's one clock call and before its first `invoke`. "Finished" is emitted
     after each `append_iteration` and before any raise: three sites in `governed.py`, two in
     `ungoverned.py`. `harnesses/__init__.py` exports the two names.
   - **U8's literals, in the same change.** The new module makes the scanned count 59:
     - `V12`, `tests/verification/test_structure.py:112`: `44 + 14` becomes `59`. **Review-01 R-1:** the
       line carries a comment recording its components, because `44 + 14` no longer decomposes: "59 = the
       58 scanned at `1b68411` (44 earlier-unit modules and 14 verification modules) + `harnesses/progress.py`
       (`SD1` step 5)".
     - `V20`, line 312: `58` becomes `59`, and its docstring's "58 modules" follows.
     - Both literals are seen failing on the new tree before they are edited. That is their own control.
   - Green after: `tests/harnesses/`, `tests/refusal_evaluation/`, `tests/verification/`.
8. **`SD1` step 6, U6: `CHECK_61_DESELECTED` (`R87`).**
   - Failing first: a new static test, `tests/harnesses/test_determinism.py::test_check_61_deselects_the_runner_default_world_module`,
     that the literal holds `CHECK_61`, `CHECK_62` and `tests/runner/test_default_world.py`. It fails
     with `NameError` or `ImportError` on the absent literal.
   - Change: a module literal holding the three, each turned into a `--deselect` in check 61's child
     arguments (today lines 404–407). Check 62's child arguments (lines 496–499) are not changed. This
     lands before the module exists, because pytest 9.1.1 returns 0 for a `--deselect` of an absent path
     (measured at NFR design).
   - Green after: `tests/harnesses/`.
9. **`SD1` step 7, U7: `progress_callback` on `score_evaluation_set` (`R88`).**
   - Failing first: a new `tests/refusal_evaluation/test_scoring.py::test_scoring_reports_each_question_before_it_is_posed`,
     with a stub `GovernedAnswering`: exactly 49 started and 49 finished events, in order, each started
     before that question's `answer` call. Without the callback there are none. It fails with `TypeError`.
   - Change: `progress_callback=None`, started before each `_pose` and finished after it, `ordinal` the
     question number and `total` `len(EVALUATION_SET)`.
   - Bookkeeping: the `E31` node-ID line, labelled `R88`. Green after: `tests/refusal_evaluation/`,
     `tests/verification/`.
10. **`SD1` step 8, U2: the `\uXXXX` neutraliser (`R89`).**
    - Failing first: a new `tests/foundations/test_output_vocabulary.py::test_render_untrusted_writes_non_ascii_as_escapes`:
      `render_untrusted("23.1% — ok ≈ 3×")` gives ASCII text in which the em dash, the approximately-equal sign and the multiplication sign
      each appear as a backslash-u escape of four hex digits (`2014`, `2248` and `00d7`, the expected
      string in `SD1` step 8), and U+009B gives
      `\u009b`. It fails with `ValueError`. The unchanged `test_assert_ascii_rejects_a_non_ascii_character`
      still raises on `é`, and is its control.
    - Change: `neutralise`, as the snippet in `SD8`.
    - Green after: **the whole default selection**, because every unit imports `foundations`.
11. **`SD1` step 9, U2: `progress_mode` and `TERM=dumb` (`R90`).**
    - Failing first: `test_terminal_capability_resolves_four_contexts` extended with four cases: a terminal
      with `TERM=dumb` appends; a pipe with `inline` rewrites; `NO_COLOR` on a terminal turns colour off
      and still rewrites; a pipe with auto appends. It fails with `TypeError`. The existing four contexts
      are unchanged.
    - Green after: the whole default selection.
12. **`SD1` step 10, U2: the three renderers, in three sub-steps (`R91`).** `render_comparison_table`,
    then `render_histogram`, then `render_summary_statistics`. Each sub-step is one full pass of the
    protocol:
    - its own failing-first test, with exact expected lines from the `mockups.md` § 5 and § 6 fixtures,
      every line at most 80, and a long cell whose every word survives (the built `[:value_width]`
      truncation fails this last case);
    - U2's existing test for that renderer updated in the same sub-step
      (`test_every_comparison_table_line_fits_eighty_columns`, the two histogram tests, the summary-line
      test);
    - green after: `tests/foundations/`. Only U2's own tests call the three (measured).
13. **`SD1` step 11, U3: the batched load, and check 32 in the same change (`R92`).**
    - Failing first: `tests/synthetic_data/test_warehouse.py::test_the_load_uses_two_fixed_statements_and_loads_what_one_row_statements_load`.
      It asserts `_INSERT_STATEMENTS == (_BATCH_INSERT, _ROW_INSERT)` and a placeholder count of
      `LOAD_BATCH_ROWS * 17`. A world of more than 1,000 rows, not a multiple of 1,000, gives an
      `ORDER BY ALL` digest equal to the same rows loaded by `executemany(_ROW_INSERT, rows)` into a
      scratch file: the independent route. It fails with `AttributeError`.
    - Change: the snippet in `SD1`, with slicing and never `itertools.batched`. Check 32,
      `test_the_load_path_binds_every_value`, permits a `Name` as SQL only as the `for` target over
      `_INSERT_STATEMENTS`, and gains the AST assertion that both statements are module-level and built
      only from `TABLE_NAME`, `_ROW_VALUES`, string constants and `LOAD_BATCH_ROWS`. The tail assertion
      becomes `"VALUES {_ROW_VALUES}"`.
    - Record check 32 as built failing the new load with `SQL built by Name`, before its amendment.
    - `V26`'s count literal is **not** edited. It must stay green at 5 and 4 as it is.
    - Green after: every suite except `tests/foundations/`.
14. **`SD1` step 12, U1: the two pins, the header and the installed-set check (`R93`).**
    - Fetch 3.11.15 under `/tmp` only, exactly as `cicd-pipeline.md` gives it:
      `UV_PYTHON_INSTALL_DIR=/tmp/u9cg/uv-python UV_CACHE_DIR=/tmp/u9cg/uv-cache UV_NO_CONFIG=1 uv python install --no-bin 3.11.15`.
      Compare the four home listings from step 1. They must be identical. Any difference is a finding,
      and nothing is removed from `~/.local` without the human.
    - Build the "clean-clone 3.11.15 venv before the pins": `git clone -q` of the workspace into
      `/tmp/u9cg/pre311`, at `1b68411`; `python3.11 -m venv /tmp/u9cg/pre311/.venv`;
      `PIP_CACHE_DIR=/tmp/u9cg/pip-pre311 .../pip install -r requirements.txt` from the clone (27 pins).
    - Failing first: write `installed_set_differences` and
      `tests/test_packaging.py::test_installed_distributions_equal_the_pins`, with its planted control.
      Run that one node with `/tmp/u9cg/pre311/.venv/bin/python -B -m pytest -p no:cacheprovider`, from
      the workspace. It must fail naming `importlib-metadata==9.0.1` and `zipp==4.1.0`. On the workspace
      3.12 venv it passes at this point, which is why the failing run is on 3.11.
    - Change: add `importlib_metadata==9.0.1` and `zipp==4.1.0`. The header says "twenty-two transitive",
      and that the lock is regenerated on 3.11 and on 3.12, because a 3.12-only freeze drops these two.
    - The workspace 3.12 venv now fails the test, naming both as "not installed". Run
      `PIP_CACHE_DIR=/tmp/u9cg/pip-ws .venv/bin/pip install -r requirements.txt`, then see it pass.
    - Green after: `tests/test_packaging.py` on both interpreters (3.11 through `/tmp/u9cg/pre311/.venv`),
      then the whole default selection on 3.12.13. `test_requirements_is_fully_pinned` passes at 29.
15. **Record `CG1`** in the code summary: the twelve failing-first runs, each with its failure reason, the
    passing runs and every green-after run.
16. **HARD STOP if red — the whole default selection before any runner module.** Run, cache-free:
    - `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider` (the first half of
      `R96`);
    - `.venv/bin/ruff check --no-cache .`, `.venv/bin/ruff format --no-cache --check .`, and
      `.venv/bin/mypy --cache-dir /tmp/u9cg/mypy-cache`;
    - the cache listing against step 1's baseline. Only U5's known `__pycache__` residue may appear, and
      it is removed by name.

    **If any of these is red, stop and report to the orchestrator** with the failing nodes. No runner
    module is written, and no `SD1` step is reverted without the human. If all are green, Phase 2 begins.

### Phase 2 — the runner, layer by layer

`logical-components.md`'s layers, in the story map's intra-unit order: the composer's sections before the
runner's orchestration. Each layer's checks run green before the next layer begins.

**U8's module-count checks go red when the first runner module lands**, and stay red until step 28:
`V12`, `V20` and `V21` count modules, and `V71` counts exception classes. That is expected and is not a
defect. So every per-layer run below uses `tests/runner/` plus the suites the layer touches, and the whole
default selection is next run at step 29.

A check whose dependency turns out to land in a later layer is written in that later layer. The move is
recorded in the code summary, and no check is dropped.

17. **Project structure.** Create `meaninggate/runner/`, `meaninggate/runner/composer/` and
    `tests/runner/`, with `tests/runner/__init__.py` only. Run
    `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider -rA tests/runner/`. It must
    collect zero and exit 5. Record it as the unit-scoped command.
18. **Suite infrastructure first, because every later test uses it.**
    - `_guard.py` (`SD6`, `SD11`): the environment built from nothing (`PATH=/usr/bin:/bin`, `HOME=<tmp>`,
      empty `AWS_CONFIG_FILE` and `AWS_SHARED_CREDENTIALS_FILE`, `AWS_EC2_METADATA_DISABLED=true`, no
      `AWS_*` credential, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH=<guard>:<root>`), the recording
      `sitecustomize`, which records `connect`, never construction, and the `atexit` report of `boto3` and
      `meaninggate.harnesses.transport` in `sys.modules`.
    - `_scan.py`, on U8's `iter_modules`, `runtime_imports`, `sql_sites`, `broad_handlers`, `file_writes`
      and the `TYPE_CHECKING` rule. Scope: `meaninggate/runner/**`, `meaninggate/__main__.py` and
      `meaninggate/six_definitions.py`. Every scan takes source text.
    - `_support.py`, started here and grown per layer.
    - Then, green: `R73` (the guard records a swallowed `connect` and a `ModelClient` construction), and
      `R10` and `R11` (the real credential check under the guard, and the metadata-enabled control that
      records at least one `connect` to `169.254.169.254`).
19. **Layer 1 — `ReportComposer`.** `composer/views.py`, `text.py`, `error_block.py`, `trailer.py`, then
    the seven section modules, then `composer/__init__.py` (lazy).
    - In-process checks against composed values, run green: `R31`, `R47`, `R48`, `R49`, and `R50`'s
      predicate with its planted 81-column and `é` controls.
    - `assert_portable_capture` goes into `_support.py` now, and every capture from here on is passed
      through it (`R50`).
20. **Layer 2 — runner primitives.** `clock.py`, `output_stream.py`, `command_line.py`, `model_settings.py`,
    `refusals.py`, `stops.py`, `exit_decision.py`, `output_layout.py`, `progress.py`, `dependencies.py`.
    - **Test-first, because the expected answer already exists: the exit register.** `C1` as amended fixes
      every status and its precedence. Write `R25` first, with one planted report per reason and each
      neighbour as its control. See it fail with `ImportError`. Then write `exit_decision.py`, and run
      `R25` green.
    - Then, green: `R4` (the parser raises and prints nothing), `R7` (the anchored patterns, with `"0.7 "`
      as the `re.match` control), `R19` (git visibility in a scratch repository with a byte copy of
      `.gitignore`), `R20` (the only deletion is inside `claimed_warehouse`), and `R28` (the exit-2 note
      states `C15`'s expectation, with 7 and 9.5 planted).
21. **Layer 3 — stages and display values.** `world_stages.py`, `harness_stages.py`,
    `verification_stage.py`, `display_values.py`.
    - Then, green: `R26`, whose name and docstring label the `BR8.3` row a **drift guard, not independent
      evidence** (NFR-design review R-2); `R27`, `R29`, `R30`, `R32`, `R33`, `R34` and `R35`.
    - `R34` includes the `str()` rule: U8's exact `18.3` renders `18.3`.
22. **Layer 4 — the commands, test-first for the default world.**
    - **Write `test_default_world.py`'s `R71`, `R70` and `R72` first**, because their expected answers
      exist: `R71`'s oracle is U3's own `serialize()` of a fresh `generate`, in a separate interpreter;
      `R70` asserts U8's shape row evaluated at the size its six reference rates were calibrated for; `R72`
      compares the six-rate block with the fixture's. Run the module. It must fail because
      `python -m meaninggate` has no `__main__`. Record that failure.
    - Then write `demonstration_run.py`, `six_definitions_run.py`, `scoring_run.py`, `entry.py`,
      `runner/__init__.py` (lazy), `meaninggate/__main__.py` and `meaninggate/six_definitions.py`.
    - The two entry modules import through `meaninggate.runner`'s lazy surface, never through a submodule
      path. See Assumptions on `V20`.
    - `EXPECTED_DURATION_MINUTES` gets a provisional value here, from the design's measured parts (about
      212 s model-free) plus a per-call allowance for 23 calls. It is replaced from measurement at step 32.
    - `demonstration_run.py` and `entry.py` import `harness_stages.py` only inside the full-run path, so
      the model-free and six-rate commands never import the transport (`R65`).
23. **Stubbed-run checks, one test module at a time,** each green before the next:
    1. `test_command_line.py`: `R1`–`R3`, `R5`, `R6`. `R2` and `R3` capture stdout and stderr separately.
    2. `test_preflight.py`: `R8`, `R9`, `R12`, `R13`. Then `R14` last in the unit's order, because it
       searches every `tests/runner/` source for each kind's raising test, and the search is complete only
       once every other module exists. It is re-run at step 25.
    3. `test_output_files.py`: `R15`–`R18`. `R17` carries NFR-design review R-1: the zero-byte record is
       asserted, named on stdout, and refused by a later invocation. `R18`'s `SIGINT` case runs in a child.
    4. `test_sequencing.py`: `R21`–`R24`, `R38`.
    5. `test_scoring.py`: `R37`.
    6. `test_failure_paths.py`: `R39`–`R42`. `R39` is parametrized over `stops.typed_stage_errors()`
       itself.
    7. `test_progress.py`: `R43`–`R46`. Exact line counts run on the piped path only.
    8. `test_composition.py`: `R36`, the one composition check that needs a run header.
    9. `test_persisted_files.py`: `R67`–`R69` on stubbed runs.
    10. `test_terminal_path.py`: `R51`, whose two children start concurrently, one under `pty.openpty()`;
        and `R52`.
24. **The default world, now green.** Run `test_default_world.py`: `R70`, `R71`, `R72`, then `R65` (the
    guard's `atexit` report after the model-free and six-rate runs) and the default-world half of `R67` and
    `R68`. Record the fixture's wall time and the shape row's detail text. Nothing else in `tests/runner/`
    may use the default world, and no register control may sit behind this fixture.
25. **The cross-cutting structural suite, written last** (`team.md`'s ordering, scope item 6):
    `test_structure.py`'s `R53`–`R64`, `R66`, `R74`, `R75` and `R76`. Every control is planted three times:
    at module level, in a function body, and in an `if TYPE_CHECKING: ... else:` branch. Then re-run
    `R14`.
26. **`test_live.py`: `RL1` and `RL2`**, marked `live_model`. `RL1` asserts nothing about the ungoverned
    distribution or the thesis outcome. Neither is run. `R75` is re-run and must see both absent by
    default and present under `-m live_model`.
27. **`release_measurements.py`**, uncollected: `CG7`'s three consecutive external-clock runs with their
    maximum, `CG8`'s timestamped model-free parts and the two test-command timings, and `D9`'s steps 3–5.
    Every child it starts uses `-B` and a `tmp_path`-style scratch directory, never the repository root.
28. **U8's literals and register, with the runner (`R94`, `R95`).** Measure every figure from disk first.
    Each literal is seen failing on the new tree before it is edited, which is its control (`NFR13.4`).
    - `V12` and `V20`: 59 plus the runner's modules, **92 if the 33 land as planned**. `V12`'s comment
      becomes "92 = 59 after `SD1` step 5 + 33 runner modules (2 entry, 19 runner, 12 composer), measured
      from disk" (review-01 R-1). A merged module changes both numbers, and the comment says which.
    - `V21`'s `len(roots) == 8`: the runner adds two package roots, `meaninggate.runner` and
      `meaninggate.runner.composer`, so it becomes 10. `cicd-pipeline.md` does not name this literal. It
      is the same kind of count, and without it the green-after run fails (see Assumptions).
    - `V22`'s closure literal is re-measured. If it moves, the measured set is committed, and the
      difference is stated in the code summary.
    - `V20`'s reverse half now bites: the direct importers of the ungoverned harness must all lie in
      `meaninggate/runner/`. Record the measured list; the design predicts `meaninggate.runner.harness_stages`
      alone.
    - **Stop and ask if `V20`'s forward half flags `meaninggate.__main__` or `meaninggate.six_definitions`.**
      Its exemption is the prefix `meaninggate.runner`, and those two DemonstrationRunner modules sit
      outside it. The plan keeps them off that path through the lazy surface. If the measurement still
      flags either, the exemption is not widened without the human.
    - `R95`: a register entry for every new exception class under `meaninggate/**`, found by AST:
      `ArgumentsRefused`, `StartRefused`, `VerificationReportRefused`, and any other the tree holds. Each is
      a gate with a cheap control in `tests/runner/` whose module names the class, or `not_a_gate` with a
      reason. No control sits behind `R70`'s fixture, and none is in `SUITE_SPAWNING_NODE_IDS`.
      `V71`'s `len(by_ast) == 47` becomes the measured count, at least 50, with a comment naming the
      classes that moved it.
    - Green after: `tests/verification/`.
29. **The whole repository, cache-free (the second half of `R96`).**
    - `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider`. That includes check
      61 (its child now runs `tests/runner/` minus the default-world module), `V74`'s register child,
      `V82`'s and `E31`'s node-ID lists, and `test_requirements_is_fully_pinned` at 29. Record the pass
      count and the wall time.
    - `ruff check --no-cache .`, `ruff format --no-cache --check .`, and
      `mypy --cache-dir /tmp/u9cg/mypy-cache`, all clean.
    - **`CG2`:** `.venv/bin/mypy --python-version 3.11 --cache-dir /tmp/u9cg/mypy-cache meaninggate/` is
      clean. Its control, a scratch file under `/tmp/u9cg/` calling `itertools.batched`, fails under the
      same flag.
    - **`CG5`:** the root listing before and after that default pass. `meaninggate-output/` and
      `meaninggate-warehouse/` never appear. U5's known `__pycache__` residue is compared with U8's
      recorded list, then removed by name. Any other entry is a finding.
30. **`CG4`.** A reverse-order run of `tests/runner/test_*.py` in a fresh `-B` interpreter. Then
    `.venv/bin/python -B tests/order_independence.py`, with seeds 1729 and 90210, about 35 minutes. Record
    both seeds, both results and each pass's wall time.

### Phase 3 — the README, from measurement

31. **Workspace measurements, which feed candidate `A`'s README** (`CG8`: "figures from the workspace
    measurements"). They do not bind; the clean clone's do. Run through `release_measurements.py`, with no
    other load on the machine:
    - one timestamped `python -m meaninggate --model-free`, giving each stage's duration as the gap between
      two flushed start lines;
    - the default test command's wall time, from step 29;
    - the order-independence command's two passes, from step 30;
    - **three consecutive six-rate runs, as a preview of `CG7`.** If their maximum is over 60.0 s, **stop
      and report to the orchestrator** exactly as `CG7` step 5 does. Nothing is tuned, the world is not
      shrunk (`AC1.2.3`), and `AC1.2.4` is not amended.
32. **`EXPECTED_DURATION_MINUTES`, from measurement.** Set the literal in `runner/demonstration_run.py`
    from step 31's model-free parts plus a per-call allowance for 23 calls, which is labelled unmeasured,
    because the live `L1` and `RL1` have never run. Re-run `tests/runner/`.
33. **`test_readme.py`, test-first, because `BR14.1`–`BR14.7` specify the README before it is written.**
    Write `R77`–`R81` and run them against today's README. Record each failure and the clause it names:
    `R77` rejects `python3.12 -m venv .venv` (line 29), and `R81` names several clauses, including
    "Bolt 1 of 10" and "frozen until ... Bolt 2". `R78` passes against today's README, which holds none
    of the stale figures, so its planted copy is its only failing evidence. That is stated in the code
    summary, not hidden.
34. **Rewrite `README.md` from measurement (`CG8`, `BR14`).** Every figure is rounded by `CG8`'s rule, 5 s
    under two minutes and whole minutes above, and stated as "measured on <machine>, CPython 3.12.13". The
    raw seconds go into the code summary. The README states:
    - **the provisional name**: "MeaningGate" is a working name (`BR14.4`);
    - **the install path for Python 3.11 or newer**: `python3 -m venv .venv`, then
      `.venv/bin/pip install -r requirements.txt`, with no interpreter-specific line (`BR14.1`, `R77`). The
      platform line says the lock is regenerated and verified on CPython 3.11 and 3.12;
    - **the run order**: the model-free run first, the six-rate command second, then the full run (23 model
      calls) and the opt-in scoring run (`len(EVALUATION_SET)`, 49, replacing today's "45–55") (`BR14.2`);
    - **the prerequisites**: `MEANINGGATE_MODEL_IDENTIFIER` (required), `MEANINGGATE_MODEL_REGION` (default
      `us-east-1`) and `MEANINGGATE_MODEL_TEMPERATURE` (default `0.7`), and the AWS credential chain, none of
      which the model-free run or the six-rate command needs (`BR14.3`);
    - **the runtimes**: the model-free run's parts, the six-rate command, the header's range read from
      `EXPECTED_DURATION_MINUTES` with its allowance labelled unmeasured (`R79`), and the long silences
      compared by name with `MAX_ATTEMPTS` (3), `TURN_CEILING` (8) and botocore's 60 s connect and read
      timeouts (`R80`);
    - **the three test commands** (`BR14.5`): the default command with its measured duration; **the live
      command**, `.venv/bin/python -m pytest -m live_model`, with what it needs (the three settings, AWS
      credentials, model access and spend); and `python tests/order_independence.py` with seeds 1729 and
      90210 and its measured cost;
    - the exit statuses and "1 outranks 2", matching `R1`'s literal, extended with "or the run could not
      complete"; the 80-column assumption; the output root `meaninggate-output/`, its files, and that they
      are deliberately not ignored (`BR14.6`);
    - the four limits, as the same sentences the output uses (`BR14.7`);
    - that the reference output is pinned by digest at
      `meaninggate/verification/reference_six_denial_rates.py`, in place of the "frozen until Bolt 2"
      paragraph (`BR14.1`).

    None of `663 s`, "about 11 minutes", `1,315.5 s`, "Bolt 1 of 10" or "frozen until Bolt 2" survives.
    Then `R77`–`R81` must be green.
35. **The pre-commit gate.** In the workspace venv, cache-free:
    - the whole default selection, green. If its rounded wall time differs from the README's figure, the
      README is updated to it and `test_readme.py` is re-run; nothing else changes;
    - `ruff check`, `ruff format --check` and `mypy`, clean;
    - the cache listing, with U5's residue removed by name, and confirmation that `.ruff_cache/`,
      `.mypy_cache/` and `.pytest_cache/` do not exist, and that `meaninggate-output/` and
      `meaninggate-warehouse/` are absent at the root;
    - `CG1`, `CG2`, `CG4` and `CG5` recorded in the code summary's draft. That is the condition
      `cicd-pipeline.md` sets for taking `A`.
36. **HARD STOP — "COMMIT — human".** The developer stops and reports the gate's results and the paths
    below. The developer makes no commit and stages nothing.

    **Paths for candidate commit `A`:**

    | Path | Status | Why |
    |---|---|---|
    | `meaninggate/runner/` (19 modules) and `meaninggate/runner/composer/` (12) | new | The unit |
    | `meaninggate/__main__.py`, `meaninggate/six_definitions.py` | new | The two invocations `C1` names |
    | `meaninggate/harnesses/progress.py` | new | `SD1` step 5 |
    | `tests/runner/` (20 files) | new | The unit's suite |
    | The 13 changed runtime and configuration files, and the 16 changed test files, listed above | modified | `SD1` steps 1–12, `R94`, `R95` and the README |

    - **The human's call:** the `aidlc/` record tree, and the modified `.claude/hooks/aidlc-continue-workflow.ts`.
    - **Never staged:** `.venv/`, `__pycache__/`, `*.duckdb` and `meaninggate-warehouse/`, which are
      ignored; `.ruff_cache/`, `.mypy_cache/` and `.pytest_cache/`, which are not ignored and must not
      exist; and any `meaninggate-output/`, which must not exist at the root.
    - `cicd-pipeline.md` puts `A` on the Bolt branch, with a squash-merge to `main` afterwards (`team.md`).
      U7 and U8 committed directly on `main`. Where `A` goes is the human's call; step 46 covers both.
    - A suggested sequence for the human: `git add meaninggate tests README.md requirements.txt`, then
      `git diff --cached --stat`, then `git commit`.

### Phase 4 — after the human's commit

Phase 4 begins only after the orchestrator confirms that `A` exists. The procedures run one at a time.
`CG7` runs with no other load on the machine, and the 3.11 default selection, about 18 minutes, is never
run beside a timing.

37. **Confirm `A` holds what was tested.**
    - `git rev-parse <A>`, and `git --no-optional-locks ls-tree -r --name-only <A>` lists all 54 new files.
    - `git --no-optional-locks diff --quiet <A> -- meaninggate tests README.md requirements.txt pyproject.toml`
      exits 0, so the working tree equals `A` on every source path.

    Anything else means the commit is not the tested tree. **Stop and ask the human.**
38. **`CG6` on 3.12.13** (`D9`), in `/tmp/u9cg/c312`, exactly as `cicd-pipeline.md` gives it:
    `git clone -q ~/aidlc-trial /tmp/u9cg/c312`, `git -C /tmp/u9cg/c312 checkout -q <A>`,
    `~/.local/bin/python3.12 -m venv /tmp/u9cg/c312/.venv`, and
    `PIP_CACHE_DIR=/tmp/u9cg/pip-312 .venv/bin/pip install -r requirements.txt` from the clone, with a new
    empty cache. Then steps 1–5:
    1. the clone's `git ls-files` equals `git --no-optional-locks ls-tree -r --name-only <A>` in the
       workspace;
    2. the pip cache was new and empty;
    3. under `_guard.py`'s environment, `python -m meaninggate --model-free` and then
       `python -m meaninggate.six_definitions` each exit 0 and print their headings, with an empty guard
       report;
    4. `tests/test_packaging.py::test_installed_distributions_equal_the_pins` passes;
    5. the whole default selection with `--durations=0`, recorded. It is `CG8`'s default-command figure and
       `CG3`'s `T1`.
39. **`CG3`, the budget.** Immediately after step 38's step 5, on the same machine and in the same session,
    run `T0`: a clean clone of `1b68411` in `/tmp/u9cg/t0`, its own venv with a cold cache
    `/tmp/u9cg/pip-t0`, and the same command. **U9's whole share is `T1 − T0`.** Check 61's call time in
    `T1` minus its call time in `T0` is the child side. No `--ignore=tests/runner` subtraction is used.
    Compare with the estimate: about 331 s in the parent and about 59 s in check 61's child, about
    1,053 s in all. There is no bound. A difference is reported with its parts at the gate, and it is never
    traded against `R51`'s world size or `R70`'s scope.
40. **HARD STOP if over 60.0 s — `CG7`, `AC1.2.4`'s protocol**, run by `release_measurements.py` in the
    3.12.13 clean-clone venv, with `PYTHONDONTWRITEBYTECODE=1` and no other load:
    1. three **consecutive** invocations of `.venv/bin/python -m meaninggate.six_definitions`;
    2. each timed by `time.monotonic()`, read immediately before `subprocess.run` starts and immediately
       after it returns;
    3. all three figures and their maximum recorded in the code summary, before the Bolt is marked done;
    4. **if the maximum is over 60.0 s, stop and report to the orchestrator.** Do not close the Bolt, do not
       shrink the world (`AC1.2.3`), do not amend `AC1.2.4`, and do not tune past it.

    **Review-01 R-2's advisory, carried in:** the stop report names the levers already known, so the
    human's decision is shorter. `SD2`'s import discipline on the six-rate path is already applied and
    pinned by `R65`, and the report shows its `sys.modules` evidence. The world size is off-limits under
    `AC1.2.3`. `AC1.2.4` was kept unamended by functional-design `Q3` option B and NFR-requirements `Q4`
    option A. So the decision is the human's, and the report gives the three figures, the maximum, the
    host, and the 3.11 figure from step 42.
41. **`CG8` on the 3.12.13 clone.** `release_measurements.py` measures the order-independence command
    (each pass and the total) and the model-free run's parts. Compare each rounded figure with the README.
42. **`CG6` on 3.11.15.** Use the interpreter fetched at step 14 under `/tmp/u9cg/uv-python`, and compare the
    four home listings again. Clone into `/tmp/u9cg/c311`, create
    `/tmp/u9cg/uv-python/cpython-3.11.15-linux-x86_64-gnu/bin/python3.11 -m venv /tmp/u9cg/c311/.venv`, and
    install with `PIP_CACHE_DIR=/tmp/u9cg/pip-311`. Repeat steps 1–5. Step 4 is where `R93`'s 3.11 half
    turns green on a clean clone, and step 5 is `NFR10.2`'s default selection on 3.11.15. Then `CG7` step 6:
    three six-rate runs on 3.11.15, recorded. That figure does not bind.
43. **If a figure differs, the README-only follow-up.**
    - **If every rounded README figure equals the clean clone's, `A` is the head.**
    - Otherwise edit only `README.md`, run `tests/runner/test_readme.py`, and then **HARD STOP — "COMMIT B —
      human (README only)"**. The developer does not commit. After the human commits `B`,
      `git --no-optional-locks diff --name-only <A> <B>` must print exactly `README.md`. Then re-run
      `CG6`'s 3.12.13 steps 1–5 and `tests/runner/test_readme.py` on a clean clone of `B`. The 3.11.15 run
      is not repeated, because nothing it exercises changed.
    - **If the clean clone's parts change `EXPECTED_DURATION_MINUTES`' rounded range, that is a code
      change.** It makes a new candidate commit: back to step 35 and **HARD STOP — "COMMIT — human"**, then
      `CG6`–`CG8` again in full.
44. **One-time evidence.** For each new control, the run in which it failed against its deliberately
    broken input. Line coverage for `meaninggate/runner/` is reported as a figure, from a standard-library
    `sys.monitoring` script under `/tmp/u9cg/`, outside the workspace. It is not a gate.
45. **Write `code-summary.md`, `source-manifest.json` and `traceability.json`.** Every tally is computed
    from the files, never typed in.
    - `code-summary.md` records `CG1`–`CG8`: each command line, interpreter, exit status, wall time and
      machine; the raw seconds behind every README figure; the measured literals against their
      predictions; and the step-33 failing runs.
    - `source-manifest.json` has `"unit": "runner"`, exactly that string. It lists every path this unit
      writes, including the 29 changed files outside the unit.
    - `traceability.json` has `"unit": "u9-runner"`.
46. **After the human's squash-merge to `main`**, record whether `git rev-parse <merge>^{tree}` equals the
    head's tree. Equal trees carry the clean-clone result over. Otherwise `CG6` is re-run on `main`. If `A`
    (or `B`) was committed directly on `main`, the head is the merge, and the equality holds trivially.

### Phase 5 — Loop-back 1 (Build and Test → code-generation, 2026-10-01)

**Phases 1–4 are complete and committed**, in `4491273`, `1b68411`, `62092ce` and `3f24607`. **Phase 5 is
the only work in this attempt.** It repairs the root cause recorded in
`../../build-and-test/test-results.md` § Loop-Back Log, loop-back 1.

- **The live full run cannot start on Opus 5.5.** `BedrockConverseTransport.build_request` always sends
  `inferenceConfig.temperature`, and the newest Claude models reject that parameter
  (`ValidationException: temperature is deprecated for this model`).
- **The rejection is misreported.** It falls through the translation table to `other`, so the reader is
  told to "configure model access".
- **`AC7.3.7` was dropped between units.** U4 deferred it to U6, and no unit implemented it.

The human decided all three on 2026-10-01. The changes cross units, as `SD1`'s did, so Phase 1's
protocol applies unchanged:
1. Write the failing-first test and run it alone; it fails for the stated reason.
2. Make the change at its site.
3. Run the test again and see it pass.
4. Run the "green after" suites.
5. Record every run in the code summary.

The bookkeeping rules apply too: node-id lines, register entries, and the `len(by_ast)` literal for a new
exception class. Every run uses `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p
no:cacheprovider`. No change is batched.

47. **Pre-flight, read-only.**
    - `git branch --show-current` prints `main`.
    - `git --no-optional-locks log --oneline -1` prints `3f24607`.
    - The working tree differs from `3f24607` only in the record directory and in
      `.claude/hooks/aidlc-continue-workflow.ts`, which is never staged.
48. **U2: the configuration accepts the literal `unset`, and refuses anything else up front.**
    - **Change, `meaninggate/foundations/model_client.py`.**
      - Add `TEMPERATURE_UNSET = "unset"`.
      - `ModelInvocationConfiguration.__post_init__` refuses a temperature that is neither a decimal
        string (`[0-9]+(\.[0-9]+)?`, the runner's pattern) nor exactly `unset`, raising `ValueError` at
        construction.
      - Today an invalid value reaches `float(Decimal(...))` on the wire, outside the transport's `try`.
        There it is classified `other`, and the reader is told to configure model access.
    - **Failing-first:** `tests/foundations/test_model_client.py`.
      - Constructing with `unset` succeeds.
      - Constructing with `Unset`, `none`, `""` and `nan` raises, each named in the message.
      - Fails today because nothing is refused.
    - **Green after:** `tests/foundations`.
49. **U6: an `unset` temperature sends no temperature key.**
    - **Change:** `BedrockConverseTransport.build_request` (`meaninggate/harnesses/transport.py`) omits
      `temperature` from `inferenceConfig` when the configuration says `unset`. `maxTokens` stays.
    - **Failing-first:** `tests/harnesses/test_transport.py`.
      - With `unset`, the built request's `inferenceConfig` has no `temperature` key and does have
        `maxTokens`.
      - **Negative control:** with `0.7`, the key is present and equals `0.7`. Without it, a transport that
        never sends a temperature would pass.
    - **Green after:** `tests/harnesses`, `tests/foundations`.
50. **U2 and U6: a new fatal class, `request_rejected`.**
    - **Change, U2.**
      - Add `ModelErrorClass.REQUEST_REJECTED = "request_rejected"` (`meaninggate/foundations/run_record.py`),
        a member of `FATAL_ERROR_CLASSES`.
      - Add the exception `ModelRequestRejected` beside the other four in `model_client.py`.
      - Add the row in `_EXCEPTION_TO_ERROR_CLASS`.
    - **Change, U6.** Add `REQUEST_REJECTED_ERROR_CODES = frozenset({"ValidationException"})` to the
      translation table, with the fixed text `_REQUEST_REJECTED_TEXT = "the model provider rejected the
      request"`. No provider text, as `NFR12` requires.
    - **`fatal_message` becomes class-specific.**
      - `access_denied` and `model_not_enabled` keep "Configure model access for that model in that
        region".
      - `request_rejected` says the provider rejected the request for that model and region, says to check
        the model's parameters, and names `MEANINGGATE_MODEL_TEMPERATURE=unset` for a model that does not
        accept a temperature.
      - `other` no longer advises configuring access. It says the cause is one this demo does not
        classify.
      - All texts are fixed, name the model and region, and carry nothing from the provider.
    - **Failing-first:**
      - `tests/harnesses/test_transport.py`: a `ClientError` with code `ValidationException` translates to
        `ModelRequestRejected`. It is a new row in `SD1_CLIENT_ERROR_ROWS`, written as an independent
        literal, and the row-count assertion moves from 11 to 12 with a comment.
      - `tests/foundations/test_model_client.py`: `classify` maps the new exception, and `fatal_message`
        for each class contains its class's advice and never another's.
    - **The closed set moves everywhere it is pinned, each with a comment naming this step:**
      - `tests/harnesses/test_governed_surface.py:503-510`: one scripted failure per class, now six.
      - `tests/refusal_evaluation/test_scoring.py:229-233`: `FATAL_CLASSES`, now four.
      - `tests/verification/test_distribution.py`: the declaration-order case.
      - `tests/harnesses/test_measurement.py`.
      - U8's register: an entry for `ModelRequestRejected`, and `len(by_ast)` moves 51 → 52.
      - The `run_record.py` reader's `ModelErrorClass(...)` stays as it is. An out-of-set value still
        raises.
    - **Green after:** `tests/foundations`, `tests/harnesses`, `tests/refusal_evaluation`,
      `tests/verification`.
51. **U9: the setting accepts `unset`, and the two commands agree on an empty variable.**
    - **Change, `meaninggate/runner/model_settings.py`.** `validate` accepts a temperature that
      `MODEL_TEMPERATURE_PATTERN.fullmatch`es or equals `TEMPERATURE_UNSET`, imported from U2. It remains
      the only gate, and still uses `fullmatch` only.
    - **Change, `meaninggate/runner/scoring_run.py:103-105`.** `raw.temperature or DEFAULT_TEMPERATURE`
      becomes `is None`, as in `demonstration_run.py:133`. An empty variable is then refused by both
      commands, instead of silently becoming `0.7` in one of them.
    - **Change, `meaninggate/runner/refusals.py:85` and `:104`.** The texts name `unset` as the other
      accepted value.
    - **Failing-first, `tests/runner/test_preflight.py`.**
      - `unset` joins the accept list.
      - `Unset`, `UNSET`, `none` and `""` join the reject list.
      - A new case: the scoring command with `MEANINGGATE_MODEL_TEMPERATURE=""` is refused, the same as the
        full run.
    - **Green after:** `tests/runner`.
52. **U9: the run header and the records carry `unset`.**
    - **Change.** None is expected beyond step 51. `harness_stages.configuration_for` passes the string
      through, the header renders `Temperature: unset`, and `TC-5`'s equality checks compare strings.
    - **Test, `tests/runner/test_persisted_files.py` and `tests/runner/test_composition.py`.**
      - A stubbed full run with `MEANINGGATE_MODEL_TEMPERATURE=unset`.
      - The header line reads `Temperature: unset`.
      - Every iteration line and the run line in the persisted record carry `"temperature":"unset"`.
      - U8's `record_integrity` reports identical temperatures on both harnesses.
      - **Negative control:** a planted record whose governed iterations say `unset` and whose ungoverned
        iterations say `0.7` fails `TC-5`'s check.
    - **Green after:** `tests/runner`, `tests/verification`.
53. **U6 and U9: `AC7.3.7`, one recorded warehouse-only attempt beside the governed traversal.**
    - **Where the query lives.**
      - A module constant, `BEST_EFFORT_ABSENCE_QUERY`, in `meaninggate/harnesses/ungoverned.py`, the
        module `team.md` permits to hold free-form SQL. It is executed there by a new function,
        `run_best_effort_absence_query(connection)`.
      - It is fixed text. `test_structure.py:682-702` already treats a single constant as not
        construction. The model never authors it, and it never passes through `run_query`, which stays the
        one site for model-authored SQL.
    - **The query** is the most a warehouse-only analyst can do for the root-cause question. It counts CARC
      197 (authorization absent) denied lines by `PROV_TIN` over `CLM_LN_FACT`:
      - integer counts only;
      - `ORDER BY` a total ordering, count descending then `PROV_TIN`, as `project.md` requires;
      - bound through the confined connection U3 provides.
    - **What it can return.**
      - The warehouse has no column for a notification, a cohort, an authorization request, a contract
        term or a parent health system. `test_no_column_represents_the_three_withheld_facts` enforces that.
      - So the query can return providers and counts, but never "the notification was missing".
    - **The runner.**
      - `harness_stages` runs the query once per full run and once per model-free run, because it needs no
        model, and passes the result to the report.
      - The governed section gains two lines under the root cause, at 76 columns or fewer.
      - The first line gives the row count and says no row names a missing notification as the cause.
      - The second says: "One recorded attempt, not a proof that no warehouse query could find it."
      - The six-rate command is untouched, so `ONE_SCREEN` holds.
    - **Failing-first.**
      - `tests/harnesses/test_ungoverned_surface.py` (new test): on the small world, the query returns at
        least one row. Every result column is the projection's own, and no column name or value matches
        `test_warehouse.py`'s withheld-fact tokens. On the same world, `conclude_from_absence` returns a
        finding.
      - **Negative control:** a planted result carrying a `NOTIFICATION_MISSING` column fails the same
        predicate.
      - `tests/runner/test_composition.py`: the governed section renders both lines from a stubbed result.
        A model-free stubbed run prints them.
    - **Pins that move, each with a comment naming this step.**
      - `tests/verification/test_structure.py:643`: execution sites `[2,2,4]` → `ungoverned.py` 3.
      - The `test_composition.py` field maps and line-ownership checks.
      - `tests/runner/_support.py`'s exact capture lines.
      - The harness prompt digests do **not** move, because the prompt is unchanged. Step 57's whole run
        proves it.
    - **Green after:** `tests/harnesses`, `tests/runner`, `tests/verification`, `tests/ontology`.
54. **`AC1.2.2`: the six-rate output is the full run's final section.**
    - First, read `tests/runner/test_terminal_path.py`'s `HEADINGS` and `tests/runner/test_composition.py`
      for an assertion that the six-definitions section comes last in a full run, and that its rates
      equal the dedicated command's.
    - **If such an assertion exists, it is the evidence and nothing is written.**
    - Otherwise write the failing-first test in `test_composition.py`. In a stubbed full run, the final
      section heading is the six definitions, and its six rate lines equal those of
      `six_definitions_run` over the same world.
55. **Traceability, record-level, for the handed-off criteria.**
    - **This unit's `traceability.json`:**
      - add `AC1.2.1`, `AC1.2.2`, `AC1.2.4`, `AC3.2.3` and `AC7.3.7`, each `OK` with the test that proves
        it;
      - `AC1.2.1` and `AC1.2.4`:
        `tests/runner/test_default_world.py::test_the_six_rate_command_prints_nothing_run_specific_and_fits_one_screen`,
        plus `CG7` for the 60 s bound;
      - `AC3.2.3`: the header's planned-calls test;
      - `AC7.3.7`: step 53's tests.
    - **U8's:** `AC7.1.12`, `OK`, with
      `tests/verification/test_reference_pin.py::test_reference_stdout_digest_equals_the_pin`.
    - **U3's:** `BR2.1`'s target names the test that proves the manifest is push-only.
      - Read `tests/synthetic_data/test_manifest.py` for it.
      - If none exists, write it failing-first: `ManifestAccumulator` exposes no reader and no query method,
        and holds no reference to the world.
    - **U4's:** `AC7.3.7`'s `Deferred` target now names U9's step 53 instead of "owed to U6".
    - The `traceability` sensor runs on each write.
56. **README.**
    - **Prerequisites:** `MEANINGGATE_MODEL_TEMPERATURE` accepts a decimal or `unset`, and the default
      stays `0.7`. Name the models observed on 2026-10-01 to reject a temperature (Opus 5.5, Sonnet 5),
      and say that such a model needs `unset`.
    - **Exit statuses and messages:** add the `request_rejected` message.
    - Run `tests/runner/test_readme.py`. Where its clause scan pins the three variables' text, it is
      updated with a comment.
57. **The whole default selection, then lint and types.**
    - The whole default selection with `--durations=0`. It must be green.
    - `ruff check .` and `ruff format --check .`, with `RUFF_NO_CACHE=true`.
    - `mypy`, and `mypy --python-version 3.11`, each with `--cache-dir` under `/tmp`.
    - Then remove `__pycache__` under `meaninggate/` and `tests/` only. The record tree's pre-existing
      caches are not touched, because the stage's source baseline may list them.
58. **Write the deliverables.**
    - Append to `code-summary.md` a `## Loop-back 1` section: every failing and passing run, every moved
      literal, and the decisions.
    - Extend `source-manifest.json` with every path Phase 5 writes, including those outside the unit.
    - Update `traceability.json`, as step 55 says.
59. **HARD STOP — "COMMIT — human (loop-back 1)".**
    - The developer does not commit.
    - After the human commits, Build and Test re-runs:
      - the clean clones on 3.12.13 and 3.11.15;
      - the live full run on `global.anthropic.claude-opus-5-5` with `MEANINGGATE_MODEL_TEMPERATURE=unset`;
      - `pytest -m live_model` without the two scoring nodes, which the human kept out.

### Phase 6 — Loop-back 2 (Build and Test → code-generation, 2026-10-02)

**Phases 1–5 are complete and committed**, through `9f29370`. **Phase 6 is the only work in this
attempt.** It repairs the defect recorded in `../../build-and-test/test-results.md` § Loop-Back Log,
loop-back 2.

**Loop-back 1's repair is confirmed by the real provider.** The live run reached stage 4, made real calls
to Opus 5.5 with no temperature, and the governed agent produced a well-cited answer. Both clean clones
pass on 3.12.13 and 3.11.15. Phase 6 does not revisit any of that.

**The defect.** Output check 1 (`meaninggate/harnesses/governed.py:809-845`) requires a citation marker to
follow a figure IMMEDIATELY. The agent wrote `$2.1M [2]`, which is correctly cited, and the magnitude
suffix `M` sits between the figure and its marker, so the check reported "the figure '2.1' has no marker"
and rejected the whole answer. Reproduced against the recorded prose: that is the only unmarked figure it
reports.

**Why this matters more than its size.** Check 1 is the demonstration's provenance guarantee: no number
appears without a citation. Loosening it is exactly the kind of change that can quietly destroy the
property it exists to protect, so the negative control is part of the fix, not an afterthought.

60. **Pre-flight, read-only.**
    - `git --no-optional-locks log --oneline -1` prints `9f29370`.
    - The working tree differs from `9f29370` only in the record directory, in
      `tests/runner/test_scoring.py` (Build and Test's own carried fix), in the verification unit's code
      summary note, and in `.claude/hooks/aidlc-continue-workflow.ts`, which is never staged.
61. **U6: a magnitude suffix no longer hides a marker.**
    - **Failing-first test, `tests/harnesses/test_governed_surface.py`.** Use the REAL recorded prose from
      the live run, not a fixture written to pass:
      - `"I found a 12.6% [1] first-pass line denial rate and $2.1M [2] at risk"` must validate.
      - It fails today with `GovernedAnswerRejected`, check 1, naming the figure `'2.1'`.
      - Cover each suffix the model may plausibly write: `K`, `M`, `B`, upper and lower case.
      - Cover a figure followed by punctuation before its marker: `12.6%, [1]` and `$2.1M. [2]`.
    - **THREE negative controls, each a separate assertion.** Check 1's value lies entirely in rejecting,
      so each of these must still be rejected:
      1. a genuinely uncited figure, `"the rate is 12.6% and the exposure is $2.1M"`, with no marker
         anywhere;
      2. a figure whose marker belongs to a DIFFERENT figure, so a marker further along the sentence
         cannot be borrowed: `"12.6% and 9.4% [1]"` must reject the figure that has none;
      3. a suffix-like word that is not a magnitude suffix, `"$2.1 million at risk"` with no marker, so
         the relaxation cannot be widened into "any text may sit between a figure and its marker".
    - **Change:** `_FOLLOWING_MARKERS` (or the span `_figure_tokens` returns) admits an optional magnitude
      suffix and ordinary trailing punctuation between the figure and the first marker. Nothing else about
      check 1 changes, and the other four checks are untouched.
    - **Green after:** `tests/harnesses/`, then `tests/runner/` and `tests/verification/`, which consume
      governed answers.
61b. **U6: a document-section reference is provenance, not a claim quantity. THIS IS THE ACTUAL CAUSE.**
    - **Why this step exists.** Step 61 was planned against a diagnosis that was wrong. The orchestrator
      named a money suffix as the cause after printing the context around the first occurrence of the
      substring `2.1` instead of the tokeniser's matched position; the developer showed the quoted sentence
      passes check 1 and reconstructed four other candidate forms, which were also wrong. The saved live
      output was still on disk, and re-measuring it against matched positions gives the real cause. Step 61
      is kept because it closes a real latent gap, by human decision, but it does **not** unblock the live
      run.
    - **The prose, verbatim from the live run:** "The utilization-management policy, citation:UMP0002:2.1,
      section 2.1 of MPD0002, says prior notification is required for advanced imaging."
      - `citation:UMP0002:2.1` is already excluded, because the tokeniser excludes a number joined to a
        word by `:`.
      - The bare `2.1` in **"section 2.1 of MPD0002"** is what check 1 rejects.
    - **Failing-first test**, in `tests/harnesses/test_governed_surface.py`, using that sentence verbatim:
      it fails today with `GovernedAnswerRejected`, check 1, `the figure '2.1' has no marker`.
    - **Change:** a bare number is not a figure when it is the subject of a document-section reference —
      the word `section` or `sections` (either case) immediately before it, optionally with `§`. Scope it
      to that, and derive nothing from a general "a word before a number" rule.
    - **FOUR negative controls, each its own assertion. The whole point of check 1 is that no claim
      quantity escapes provenance, so each of these must still be rejected:**
      1. a bare claim figure with no marker, `"the first-pass rate is 2.1"`, is still rejected;
      2. a real claim figure that FOLLOWS a section reference still needs its own marker:
         `"section 2.1 shows a 12.6 rate"` must reject `12.6`;
      3. a reference-like word that is not a section reference, `"the cohort 2.1 of members"`, is still
         rejected, so the rule cannot be read as "any preceding word excuses a number";
      4. a percentage or currency amount after `section`, `"section 12.6% of lines"`, is still rejected —
         a percentage and a currency amount are ALWAYS figures whatever precedes them, which the
         tokeniser's own docstring states, and this step must not weaken that.
    - If all four cannot hold while the live sentence validates, **stop and report** rather than shipping a
      weaker check.
    - **Green after:** `tests/harnesses/`, then `tests/runner/` and `tests/verification/`.
62. **Confirm the other checks still bite.** Re-run the existing check-1 to check-5 controls, and confirm
    the five-class failure sweep and the prompt digests are unchanged. **The prompt is not touched in this
    phase, so neither digest may move.** If one does, stop and report the difference.
63. **The whole default selection, then lint and types.**
    - The whole default selection. It must be green, and it must include Build and Test's carried
      scoring-header test.
    - `ruff check .`, `ruff format --check .` with `RUFF_NO_CACHE=true`.
    - `mypy`, and `mypy --python-version 3.11`, each with `--cache-dir` under `/tmp`.
    - Remove `__pycache__` under `meaninggate/` and `tests/` only. **Nothing under `aidlc/` is deleted.**
64. **Write the deliverables.** Append a `## Loop-back 2` section to `code-summary.md` with every failing
    and passing run and each control's result; extend `source-manifest.json` if any new path is written;
    leave `traceability.json` unchanged unless a criterion's evidence moves.
65. **HARD STOP — "COMMIT — human (loop-back 2)".**
    - The developer does not commit.
    - After the human commits, Build and Test re-runs the live demonstration on
      `global.anthropic.claude-opus-5-5` with `MEANINGGATE_MODEL_TEMPERATURE=unset`, plus
      `pytest -m live_model` without the two scoring nodes. The clean clones are re-run on the new commit.

### Phase 7 — Loop-back 3, the last (Build and Test → code-generation, 2026-10-05)

**Phases 1–6 are complete and committed**, through `0fbc483`. **Phase 7 is the only work in this attempt,
and it is the last loop-back the bound allows.**

**Three live runs have each failed at a different output check, and all three are one defect class:** the
check enforces something other than the English the prompt gives the model, and its fixture was built to
satisfy the check rather than to resemble real model output. So this phase does not repair one check. It
reconciles **all five** against the prompt, with both recorded real answers as the fixtures.

**What run 3 proved.** Check 1 passed, so Phase 6's two fixes hold against the real provider. Check 4 then
refused an answer that obeyed its instruction exactly.

- **The prompt** (`CAUSAL_CLAIM_CITATION_CLAUSE`, `governed.py:221-225`): "Cite every causal claim: state
  the cause in one sentence beginning 'Root cause:' and follow it with the marker of a graph finding and
  the marker of a policy citation."
- **The model** wrote exactly that: `Root cause: Health system HS0007 didn't submit … under CARC-197 [3] [4].`
- **Check 4** (`governed.py:941-951`) never reads that sentence. It requires some OTHER claim with a
  byte-identical `claim_text` to carry a policy citation.
- **Why that can never hold at runtime.** `claim_text` is the sentence containing the marker's **first**
  occurrence (`governed.py:743`, `prose.index(marker)`). The model introduced `[3]` and `[4]` in two
  earlier evidence bullets, so the two claims carry two different bullet sentences, and the co-citation in
  the root-cause sentence is invisible to the check.
- **This is the same mistake twice over.** The orchestrator's own loop-back-2 misdiagnosis came from
  reading the first occurrence of a substring instead of the real match position. The product code makes
  the same move at `governed.py:743`, and check 4 depends on it. Worth stating plainly, because it is the
  reusable lesson of this whole stage.

66. **Pre-flight, read-only.** `git --no-optional-locks log --oneline -1` prints `0fbc483`. The working
    tree differs only in the record directory, in `meaninggate/harnesses/governed.py` (a comment added by
    Build and Test), and in `.claude/hooks/aidlc-continue-workflow.ts`, which is never staged.
67. **The honest fixture, built the way runtime builds it. DO THIS FIRST — every later step depends on it.**
    - The existing fixture (`tests/harnesses/test_governed_surface.py:705-726`) hand-builds claims with
      `claim_text=prose` for every claim, which is the shape check 4 wants and a shape no model produces.
    - Replace it, for the new tests, with a helper that builds the ledger **by calling the same function
      the harness calls** to turn prose plus evidence into a `GovernedAnswer` (`governed.py:718-759`). A
      fixture that cannot drift from runtime is the whole point; do not hand-assemble a claim set.
    - Pin **both** recorded real answers as fixture prose: run 2's and run 3's, quoted verbatim in
      `../../build-and-test/test-results.md` under § Run 2 and § Run 3.
    - Keep the old helper where existing tests use it; do not rewrite tests this phase is not about.
68. **Check 4: enforce what the prompt asks.**
    - **Failing-first:** run 3's recorded prose through the whole gate with `require_root_cause=True`. It
      fails today at check 4 with `the root-cause claim [3] cites no policy citation in its sentence`.
    - **Change:** check 4 locates the sentence beginning `ROOT_CAUSE_LABEL` and requires that sentence to
      carry both a marker whose evidence has an absence finding and a marker whose evidence has a policy
      citation. It no longer compares `claim_text` between claims.
    - **FOUR negative controls, each its own assertion:**
      1. no root-cause sentence at all, with `require_root_cause=True` → still refused;
      2. a root-cause sentence citing a graph finding but **no** policy citation → still refused;
      3. a root-cause sentence citing a policy citation but **no** graph finding → still refused;
      4. a graph finding and a policy citation cited in the answer but **not in the root-cause sentence**
         → still refused, because the prompt asks for them in that sentence.
    - `require_root_cause=False` keeps its present meaning: it relaxes only the EXISTENCE of the
      root-cause claim, and a causal claim that is present is still co-cited.
69. **Check 5: decide deliberately, do not discover it on a fourth run.**
    - Measure first: for both recorded answers, compare every marked figure against the string its tool
      presented (`presentation.py`). Record the result.
    - **If they match**, change nothing and pin both answers as a regression fixture, so the next model
      that reformats a figure fails a test here rather than a live run.
    - **If they differ**, bring the difference to the human with its options rather than relaxing check 5
      unasked. A model that paraphrases a presented figure is a different problem from a model that
      formats one differently, and they do not deserve the same answer.
70. **Checks 1, 2 and 3: replay, do not assume.**
    - Run both recorded answers through the whole gate with the runtime-shaped ledger and record, per
      check, pass or fail with the exact message.
    - Any failure is a divergence to reconcile in this phase, by the same rule: fix the check to match the
      prompt, or fix the prompt and record the moved digests deliberately.
    - **The prompt is preferred untouched.** Both digests are pinned; a prompt change must be stated, its
      old digests recorded, and the new ones justified. If a check is simply right and the prompt is
      silent, the prompt is the thing to fix.
70b. **Check 1: a bolded figure is still a cited figure. THE AUDIT'S HIGHEST-PROBABILITY NEXT FAILURE.**
    - **Why this is here.** The five-check audit of 2026-10-05 found it; no run has hit it. Check 1's
      permitted run between a figure and its marker is `[.,;:!?)'"]*` (`governed.py:348`), which excludes
      `*`, so `**12.6%** [1]` reads as an uncited figure. Run 3's model bolded five spans and never a
      figure, by luck alone. The same model bolds freely, so this is the likeliest way run 4 fails.
    - **Failing-first:** `**12.6%** [1]`, and a bolded money figure `**$2.1M** [2]`, each refused today at
      check 1 naming the figure.
    - **Change:** markdown emphasis around a figure does not hide its marker. Allow the emphasis characters
      the model actually writes (`*` and `` ` ``) in that run, and nothing more.
    - **THREE negative controls:** an unmarked bolded figure `**12.6%** of lines` is still refused; an
      unmarked plain figure is still refused; and emphasis must not swallow arbitrary text — `**12.6%** and
      more words [1]` is still refused, because only the emphasis characters are permitted, not prose.
    - Also assert the audit's other finding about this run: only ONE whitespace character is allowed before
      a marker (`\s?`), so a wrapped `12.6%\n[1]` is refused. **Report it; do not change it in this phase**,
      because the composer controls wrapping and the model does not.
70c. **Check 5: the prompt's own two-marker instruction must not trip it.**
    - **Why this is here.** Audit finding 3. Check 5 requires EVERY marker following a figure to present
      that figure (`governed.py:954-964`). The prompt tells the model to follow the root-cause sentence
      with two markers — a graph finding and a policy citation — and neither presents a figure. So a
      root-cause sentence that ENDS in a figure is refused for obeying the prompt. Run 3 escaped only
      because its sentence ended in the identifier `CARC-197`.
    - **Failing-first:** a root-cause sentence ending in a figure with both markers after it, for example
      `Root cause: the notification was missing, which drove the 12.6% rate [3] [4].` It is refused today
      at check 5 naming a marker that presents no figure.
    - **Change:** check 5 holds a figure to the markers that CLAIM it — a marker whose evidence presents a
      figure — and does not demand a presented figure from a marker carrying a graph finding or a policy
      citation. The property check 5 exists for is unchanged: **a figure that cites a figure-bearing result
      must match that result's presented string exactly.**
    - **THREE negative controls:** a figure that misquotes its metric's presented string is still refused
      (`13%` where the tool presented `12.6%`); a figure whose only marker is a graph finding and which
      matches no presented figure anywhere is still refused; and a figure followed by two figure-bearing
      markers must match both, so a figure cannot borrow one correct marker to launder a wrong one.
    - If these cannot all hold, **stop and report** rather than loosening check 5.
70d. **Record, do not change: the checks that cannot fail at runtime.** Human decision 2026-10-06, from
    audit findings 8 and 9. State plainly in `code-summary.md`, and in a comment at each site, that:
    - **check 3** is unreachable at runtime — a missing governed record drops the claim at
      `governed.py:654`/`735`, so check 2 fires first and check 3's only coverage is a mutated fixture;
    - **check 2's duplicate-claim branch** (`governed.py:913`) is unreachable, because `_markers_in_order`
      dedupes;
    - **check 4's self-match** can never satisfy the rule, since a graph-finding claim's own evidence
      carries no policy citation.
    These look like live protections and are not. No behaviour changes here; the point is that nobody later
    mistakes them for guarantees.
71. **The whole default selection, then lint and types**, exactly as Phase 6 step 63. Remove `__pycache__`
    under `meaninggate/` and `tests/` only; **delete nothing under `aidlc/`**.
72. **Write the deliverables.** Append a `## Loop-back 3` section to `code-summary.md`: every failing and
    passing run, each control, the five-check audit as a table of "what the prompt asks" against "what the
    check enforces", and every divergence with its resolution. Extend `source-manifest.json` only if a new
    path is written.
73. **HARD STOP — "COMMIT — human (loop-back 3)".**
    - The developer does not commit.
    - After the human commits, Build and Test re-runs the live demonstration and the clean clones.
    - **If the live run fails a fourth time, the ladder is exhausted.** Record it and return the decision
      to the human; do not attempt a fourth automatic repair.

### Phase 8 — Request Changes at the gate (code-generation revision, 2026-10-06)

**This is NOT a loop-back.** The Build-and-Test ladder stays at 3 of 3. The human reviewed the
code-generation gate for attempt `edd4a3a6a4ecc475` — all nine units READY — and chose **Request Changes**,
which opens a new attempt inside this same stage. Only Phase 8, steps 74–80, runs now. The developer never
commits.

**Why.** The U6 `harnesses` reviewer logged a Major finding (R-5) while correctly returning READY, since its
rubric reserves NOT-READY for Critical. The orchestrator then verified the finding end-to-end through the
runtime fixture, and it is a fourth instance of the one defect class that caused all three live failures:
**the check enforces something the prompt never asks the model for.**

**The defect.** `_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")` at `governed.py:377` splits on any period
followed by whitespace. An abbreviation inside the root-cause sentence therefore truncates it, the two
required markers land in the following fragment, and check 4's labelled rule refuses a fully
prompt-compliant answer. Measured, not inferred:

| root-cause sentence | sentence check 4 reads | outcome |
|---|---|---|
| `Root cause: HS0007, e.g. the imaging cohort, failed to notify [3] [4].` | `Root cause: HS0007, e.g.` | **refused** — "cites no graph finding" |
| `Root cause: the cohort, i.e. advanced imaging, was denied [3] [4].` | `Root cause: the cohort, i.e.` | **refused** |
| `Root cause: HS0007 vs. the payor contract [3] [4].` | `Root cause: HS0007 vs.` | **refused** |
| `Root cause: HS0007 failed to notify [3] [4].` | the whole sentence | accepted |

`CAUSAL_CLAIM_CITATION_CLAUSE` says nothing about avoiding abbreviations, and a model writes `e.g.` readily.
Run 3's answer escaped only because it happened to use none. This is a live run-4 failure mode, and the
ladder has no fourth repair.

**The steps.**

74. **Failing-first, through the runtime fixture.** Before touching `_SENTENCE_END`, add the three failing
    cases above to `tests/harnesses/test_governed_surface.py` using the **runtime** fixture path
    (`_runtime_gate_input`, built from `render_markers` + `assemble_governed_answer`), never
    `_planted_gate_input`. Each must fail at check 4 with the graph-finding message, for the same reason the
    live run would. Running them first is what makes the fix a fix rather than a claim.
75. **One boundary set, abbreviation-aware.** Suppress a candidate sentence boundary whose preceding token is
    an abbreviation, through the **same** boundary routine that `_sentences` and `_sentence_at` both read.
    The existing comment at `governed.py:349` already records that these two readings must not drift; this
    step must not create the drift it warns about. If the implementation cannot share one boundary set,
    **stop and report** rather than patching one reader.
76. **The abbreviation set is deliberately narrow, and `etc.` and `no.` are excluded.** Permitted:
    `e.g.`, `i.e.`, `vs.`, `cf.`, `approx.` — forms that essentially never end an English sentence.
    **Excluded on purpose:** `etc.` and `no.` both legitimately end one, so suppressing their boundaries
    would let the root-cause sentence swallow the next sentence's markers and **weaken check 4 in the course
    of fixing it**. Every entry is matched case-insensitively and only as a whole token, so a word merely
    ending in those letters is untouched. State the exclusion and its reason in a comment at the site: a
    later reader will otherwise "complete" the list and silently widen the check.
77. **FOUR negative controls, each asserted separately.**
    - A genuine boundary still splits: `First sentence. Root cause: HS0007 failed [3] [4].` yields two
      sentences and check 4 still reads only the labelled one.
    - The four existing check 4 controls from step 68 still refuse: no root-cause sentence; graph finding but
      no policy citation; policy citation but no graph finding; both cited elsewhere but not in that
      sentence.
    - A root-cause sentence containing a permitted abbreviation whose markers sit in a **later** sentence is
      still refused — the fix must not turn the abbreviation into a way to borrow a neighbour's citations.
    - A sentence ending in an excluded form (`…reversals, duplicates, etc. Root cause: …`) still splits, so
      the exclusion in step 76 is proven rather than asserted.
78. **The U7 blind spot, recorded.** `meaninggate/refusal_evaluation/scoring.py:59-65` imports five names
    from `meaninggate.harnesses.governed`, and at `governed.py:1443` the evaluation path passes
    `require_root_cause=False` — the branch this rewrite tightened. A live evaluation answer that cites its
    root cause in a different sentence now raises `GovernedAnswerRejected`, scored as `Observed.ERROR` at
    `scoring.py:321`, so **the live outcome distribution can shift toward gate catches**. U7's default suite
    cannot see this: it injects a fake harness, and the real one is exercised only by `live_model`-marked
    tests that are deselected by default — correct under the affirmed no-spend rule, and a blind spot
    nonetheless. Record it in `code-summary.md` and in a comment at the `require_root_cause` site. **No
    behaviour change here**, and specifically no new default-suite live call.
79. **The whole default selection, then lint and types**, exactly as step 71. Both prompt digests stay
    pinned and must be byte-identical afterwards; if either moves, stop and report with the old digest.
    Remove `__pycache__` under `meaninggate/` and `tests/` only; **delete nothing under `aidlc/`**.
80. **HARD STOP — "COMMIT — human (gate revision)".**
    - The developer does not commit.
    - Append a `## Gate revision (Request Changes, 2026-10-06)` section to `code-summary.md`: the three
      failing-first cases with their pre-fix messages, the shared boundary set, the excluded forms with the
      reason, each of the four controls, and the U7 observation.
    - After the human commits, all nine units are re-reviewed for the new attempt, then the gate is
      re-presented. The Build-and-Test ladder is untouched at 3 of 3, so **the next live run is still the
      last the bound allows.**

### Phase 9 — Second gate revision: the mirror-direction borrowing hole (2026-10-06)

**Also not a loop-back.** The Build-and-Test ladder stays at 3 of 3. All nine units came back READY for
attempt `750faa8d64e83e6c`, and the human chose **Request Changes** again on the strength of one new Major.
Only Phase 9, steps 81–88, runs now. The developer never commits.

**Why.** Phase 8 reasoned carefully about one direction of the borrowing hole and missed its mirror. The
`etc.` exclusion was argued for the case where an abbreviation sits *inside* the labelled sentence. The case
not considered: a **permitted** abbreviation ending the sentence immediately **before** the label. The two
merge, the merged sentence no longer *begins* with `Root cause:`, `_root_cause_sentence` returns `None`,
check 4's labelled rule never fires, and the preceding sentence's own markers carry the answer.

Reproduced independently on this revision, with only the sentence ahead of the label varied:

| form before `Root cause:` | sentences | `_root_cause_sentence` |
|---|---|---|
| `…excluding reversals, e.g. Root cause: HS0007 failed to notify.` | 1 | `None` — labelled rule never fires |
| the same with `vs.` | 1 | `None` |
| the same with `approx.` | 1 | `None` |
| the same with the excluded `etc.` | 2 | found correctly |

The reviewer confirmed all three shapes **REJECT** at `8b1697c` and **ACCEPT** at `de95f0d`: a regression
introduced by the fix, not a pre-existing gap. An answer whose root-cause claim cites nothing of its own now
passes by borrowing its neighbour's citations — exactly the dishonest outcome check 4 exists to prevent — and
no test surfaces it.

**It could not have caused a fourth refused live run**, because it only loosens the gate. That is precisely
why it has to be fixed before the next run's figures are read as evidence: a green run would prove less than
it appears to.

**The steps.**

81. **Failing-first, through the runtime fixture.** Add the three shapes above as runtime-fixture cases
    (`_runtime_gate_input`, never `_planted_gate_input`) in which the labelled sentence cites nothing of its
    own and the preceding sentence carries both markers. Each must **pass the gate today** — that is the
    defect — and the test asserts a refusal, so each fails before the fix. Paste the pre-fix output.
82. **The label is never hidden by a merge.** Do not suppress a boundary when the text following it begins
    with `ROOT_CAUSE_LABEL`, allowing leading emphasis characters so `**Root cause:**` is recognised the same
    way `_root_cause_sentence` already recognises it. This reads the label through the one shared boundary
    routine from step 75; it must not introduce a second reading. The override strictly tightens: no real
    answer writes `excluding reversals, e.g. Root cause:`, so the only shapes it newly splits are shapes that
    should be split.
83. **Drop `approx.` from the permitted set.** It violates the set's own stated inclusion criterion — forms
    that essentially never end a sentence — and it is the entry most likely to trigger this hole in live
    prose. The remaining four (`e.g.`, `i.e.`, `vs.`, `cf.`) all satisfy the criterion. Update the comment so
    the criterion and the membership agree.
84. **Close the whole-token leak.** The guard currently rejects only a preceding alphanumeric or period, so a
    hyphen-joined token such as `foo-vs.` is treated as the abbreviation. Require a word boundary that a
    hyphen does not satisfy, and assert the leak closed.
85. **Every existing control stays green**, re-asserted rather than assumed: control 3 (no borrowing from a
    *later* sentence), control 4 (`etc.` still splits), the four step-68 controls, and
    `test_both_sentence_readers_share_one_boundary_set`. Plus **control 5**, new: a permitted abbreviation
    ending the sentence immediately before the labelled sentence must still refuse when the labelled sentence
    cites nothing of its own.
86. **Record accurately where Phase 8 understated.** The comment at the `require_root_cause` site says no
    behaviour changed; Phase 8 in fact **narrowed** the refusal-evaluation exposure by reducing false gate
    catches, and Phase 9 narrows it again in the other direction. State both, so the next live run's
    gate-catch figures are read correctly.
87. **Four traceability repairs, all small, all raised by this round's reviews.**
    - Replace the invalid status value `PARTIAL` with a valid one from `OK|GAP|ORPHAN|Deferred|N/A` in
      `packaging` rows `NFR9`, `DC-1`, `LC-2`, `SR-1` and `foundations` rows `NFR8.4`, `NFR12.5`. This is the
      same repair `synthetic-data` already received in loop-back 1. Until it lands, `LC-2` — a confirmed
      success criterion, verified on one platform only — and two security NFRs count as neither met nor
      gapped and are invisible to the traceability sensor. **Pick the status the evidence actually supports**;
      do not relabel a shortfall as `OK` to make the sensor quiet.
    - Add rows citing the check-4 controls in `tests/harnesses/test_governed_surface.py`, which no row cites.
    - Update `ontology` row `BR1.4`, still `Deferred` awaiting a SQL-construction scan that now exists at
      `tests/verification/test_structure.py:686-706`, excludes `meaninggate/ontology/` by directory prefix as
      its cited rule requires, and has a negative control.
88. **The whole default selection, then lint and types**, as step 79. Both prompt digests must be
    byte-identical; if either moves, stop and report. Then **HARD STOP — "COMMIT — human (gate revision 2)".**
    Append a `## Gate revision 2 (Request Changes, 2026-10-06)` section to `code-summary.md` covering the
    three failing-first shapes with their pre-fix behaviour, the label override, the dropped entry, the
    closed leak, control 5, and the traceability repairs.

### Phase 10 — Third gate revision: undo step 83, and close two more borrowing shapes (2026-10-07)

**Still not a loop-back.** The ladder stays at 3 of 3. All nine units came back READY for attempt
`df7e63cba03b9966`, and the human chose **Request Changes** on three new Majors, every one reproduced
independently. Only Phase 10, steps 89–97, runs now. The developer never commits.

**Step 83 was a mistake in this plan, and it is the one that matters.** Phase 9 dropped `approx.` from the
permitted set, justified by the borrowing hole. But step 82's `_begins_with_root_cause_label` already closes
that hole for **every** member — the reviewer measured all four, including `cf.`, which Phase 9 never
measured. So the removal bought nothing against the hole it cited, and it reintroduced the **false-rejection
class** for that form: the direction that has already failed three live runs.

```
Root cause: HS0007 under-notified, approx. Advanced imaging lines were denied [3] [4].
  -> _root_cause_sentence = 'Root cause: HS0007 under-notified, approx.'   (markers lost, check 4 refuses)
```

Accepted at `de95f0d`, refused at `4ebf68e`, on both branches, undocumented, with no control. **This is the
only one of the three that can cause a fourth refused live run.** The other two loosen the gate, so they
cannot refuse a run — they let a non-citing causal claim pass, which is worse for the evidence than for the
run.

**The lesson, recorded because it has now repeated three times.** Every repair to this check has been
reasoned in one direction and broken another. Phase 8 fixed truncation and opened borrowing-from-before.
Phase 9 closed that and opened borrowing-from-after plus a false rejection. The remedy in Phase 10 is not
more care: it is that **each change is measured in both directions before it is kept** — every shape is run
through the runtime fixture against the parent commit as well as the new one, so a repair that trades one
failure for another is visible at the moment it is written rather than one review round later.

**The steps.**

89. **Restore `approx.`, failing-first.** Write the truncation case first — a labelled sentence containing
    `approx.` whose markers follow it — and show it refused at `4ebf68e`. Then restore the entry and show it
    accepted. Give it a control proving the labelled sentence is read whole, and state in the comment that
    the entry is safe **because** the label override closes the borrowing hole for every member, so nobody
    removes it again for the reason Phase 9 did. The set returns to five.
90. **R-10, the openers.** `_ABBREVIATION_OPENERS` recognises `([{"'` plus the emphasis characters, but
    `_begins_with_root_cause_label` strips only `_EMPHASIS_CHARACTERS`, so a quoted or bracketed label is
    invisible:
    `We saw reversals, e.g. "Root cause: HS0007 failed [3] [4]."` merges to one sentence, the label is not
    found, and the gate accepts. Strip the **same** set the suppression recognises, so the two readings
    cannot disagree — this is the same no-drift rule steps 75 and 82 already follow.
91. **The label is matched case-insensitively**, as `ungoverned.py:415` already matches it. A lowercase
    `root cause:` is invisible to the gate at every revision so far, and the two harnesses disagreeing about
    the same label is a defect in its own right. Keep the written form of the label exactly as the prompt
    spells it; only the comparison relaxes.
92. **R-11, borrowing from the sentence after.** A permitted form **ending** the labelled sentence swallows
    the following sentence's markers:
    `Root cause: HS0007 failed to notify, e.g. The lines rest on finding [3] and citation [4].` accepts at
    both `4ebf68e` and `de95f0d`. Pre-existing from gate revision 1, and exactly what the comment at
    `governed.py:396-412` claims is prevented. The labelled sentence must not satisfy check 4 with markers
    that lie beyond a suppressed boundary. If the only way to do that is to bound the labelled sentence at
    its first suppressed boundary rather than extend it, say so and show the three step-75 acceptances still
    pass.
93. **Control 4 gets its property back.** It no longer proves the `etc.` exclusion: monkeypatching `etc.` into
    the set at `4ebf68e` leaves control 4's own prose refusing, where the same experiment at `de95f0d` made
    it accept, because the label override rescues that boundary independently. Give control 4 a subject the
    override does **not** rescue, so the exclusion is tested rather than assumed. A control that passes
    without exercising its property is worse than no control, because it reads as coverage.
94. **Every existing control stays green, re-asserted:** the three step-75 acceptances, the four step-68
    controls, control 3, control 5 over every member of the restored set, both
    `test_both_sentence_readers_share_one_boundary_set` and the label-override routine test.
95. **Both directions, for every shape, before it is kept.** For each new or changed shape, record its
    behaviour at `4ebf68e` **and** at the new revision, measured on a `/tmp` copy of the parent. A repair that
    fixes one direction and breaks another must be visible in the report, not discovered at review.
96. **Two small carried items.** De-duplicate the two traceability ids Phase 9 added — they are the only
    duplicates in 118 rows. And correct the `require_root_cause` comment's conclusion: it now claims "no lost
    true ones", which the `approx.` false catch falsified; once step 89 lands, state the net honestly.
97. **The whole default selection, then lint and types**, as step 88, run **in the real work tree** and not
    only in a copy. Both prompt digests byte-identical; if either moves, stop and report. Then **HARD STOP —
    "COMMIT — human (gate revision 3)"**, with a `## Gate revision 3 (Request Changes, 2026-10-07)` section
    in `code-summary.md` carrying every shape's behaviour in both directions.

### Phase 11 — Fourth gate revision: the labelled-sentence reader, structurally (2026-10-07)

**Still not a loop-back.** The ladder stays at 3 of 3. All nine units were READY for attempt
`efc0773997a20c7d`; the human chose **Request Changes** on two new Majors, both reproduced independently.
Only Phase 11, steps 98–106, runs now. The developer never commits.

**This is the fourth revision of one check, and the fourth time a repair broke a direction it was not
reasoning about.** Phase 10's steps 90 and 91 widened *what counts as labelled*, which also widened *what the
first-match reader can capture*. Two consequences, pulling opposite ways:

- **R-14, a new false-rejection class — it can refuse the last live run the bound allows.** A mere
  **mention** of the label now shields the real compliant claim behind it:

  ```
  "Root cause:" is the required opener. Root cause: HS0007 failed to notify [3] [4].
    -> first labelled sentence = '"Root cause:" is the required opener.'   cites nothing -> REFUSE
  (Root cause:) is the opener. Root cause: HS0007 failed to notify [3] [4].
    -> first labelled sentence = '(Root cause:) is the opener.'            cites nothing -> REFUSE
  ```
  Both accepted at `4ebf68e`.

- **R-15, a true gate catch silently lost.**

  ```
  root cause: HS0007 failed to notify [3] [4]. Root cause: the cohort was denied.
    labelled: 'root cause: … [3] [4].'            cites -> satisfies the rule
              'Root cause: the cohort was denied.' cites nothing -> NEVER EXAMINED -> ACCEPT
  ```
  Refused at `4ebf68e`. This falsifies gate revision 3's claim that steps 90 and 91 only add true catches,
  exactly as the two previous revisions' claims were falsified.

**Why no tweak works, and why this step is structural.** R-14 wants a later compliant labelled sentence to be
reachable, which argues for **any** labelled sentence citing. R-15 wants a later non-citing labelled sentence
caught, which argues for **every** labelled sentence citing. Under a first-match reader the two are
irreconcilable. The resolution is to fix the **set**, not the quantifier: a label that is immediately closed
by the counterpart of the delimiter that opened it is a **mention of the label, not a causal claim**, and does
not belong in the set at all. With mentions excluded, "every labelled sentence cites" satisfies both.

**R-11 is NOT in scope and must not be attempted.** The reviewer independently reproduced that no sound fix
exists: the bound closes it only by also refusing the three step-75 acceptances, and the nearest alternative
re-refuses step 89's `approx.` acceptance plus ordinary proper-noun continuations (`vs. Northstar Health's …`,
`e.g. Northstar Health advanced imaging …`). It is an accepted limit by human decision.

**The steps.**

98. **Failing-first, both findings, through the runtime fixture.** Write the two R-14 shapes (asserting
    acceptance) and the R-15 shape (asserting refusal) before any source change, and show all three failing.
    Paste the output.
99. **A mention is not a claim.** A sentence whose label is immediately followed by the closing counterpart of
    the delimiter that opened it is excluded from the labelled set. Derive the pairing from
    `_ABBREVIATION_OPENERS` rather than a second hand-written table, so the opener set stays the single source
    — the same no-drift rule steps 75, 82 and 90 follow.
100. **The labelled rule reads every labelled sentence, not the first.** Each must carry both a graph-finding
     and a policy-citation marker. The refusal message must name **which** labelled sentence failed, or a
     multi-claim answer gives a message that fits neither.
101. **A mention with no real claim behind it still refuses**, rather than passing vacuously because the set
     came out empty. An answer that only ever mentions the label has stated no cited cause.
102. **Six controls, each its own test.** The two R-14 shapes accept, parameterised over **every** delimiter in
     the opener set rather than the two measured; the R-15 shape refuses and names the offending sentence; a
     single genuine labelled claim that cites still accepts; a mention with no following claim refuses; and a
     second genuine labelled claim that cites also accepts, so step 100 is not satisfied by accident.
103. **Every existing control re-asserted green:** the three step-75 acceptances, step 89's `approx.`
     acceptance, the four step-68 controls, controls 1, 3, 4 and 5 over all five members,
     `test_both_sentence_readers_share_one_boundary_set`, the label-override routine test, the whole-token
     test, the opener test, the case test, the R-11 record, and run 3's recorded answer.
104. **Both directions, for every shape, including ones you did not intend to affect.** Measure at
     `efc0773997a20c7d`'s commit `04005ba` and at the new revision, on a `/tmp` copy. **State every shape
     whose outcome changed in either direction.** This has now been missed four revisions running; it is the
     step that catches the fifth.
105. **Two carried Minors.** The step-94 aggregator re-runs five earlier controls but none of gate revision
     3's own three new tests — extend it. And the opener-strip mutation is killed by exactly one test where
     the revision-2 override mutation was killed by eleven; strengthen that margin.
106. **The whole default selection, then lint and types, in the real work tree.** Both prompt digests
     byte-identical and `ROOT_CAUSE_LABEL`'s written form unchanged; if either moves, stop and report. Then
     **HARD STOP — "COMMIT — human (gate revision 4)"**, with a
     `## Gate revision 4 (Request Changes, 2026-10-07)` section in `code-summary.md` carrying every shape's
     behaviour in both directions and the mention-versus-claim rule stated once, plainly, so the next reader
     does not re-derive it.

### Phase 12 — Fifth gate revision: revert the case fold to close R-14's remainder (2026-10-07)

**Still not a loop-back.** The ladder stays at 3 of 3. All nine units were READY for attempt
`a2353ef6307be2b9`; the human chose **Request Changes** on one Major. Only Phase 12, steps 107–113, runs now.
The developer never commits.

**R-14 was raised over five shapes and gate revision 4 closed three of them.** The delimiter family is closed
for all seven openers. The two **case spellings with no delimiter** are still open, and they are false
rejections — the one direction that has already cost three live runs. Measured at `3b860bb`, both branches:

```
root cause: summary follows. Root cause: HS0007 failed to notify [3] [4].
  claim sentences check 4 reads:  'root cause: summary follows.'                cites nothing -> REFUSE
                                 'Root cause: HS0007 failed to notify [3] [4].' cites
ROOT CAUSE: below. Root cause: …   identical
```

The mention rule requires a delimiter and the step-100 set reader only ever tightens, so **neither gate
revision 4 change can reach a case-only mention.** A compliant answer with a differently-cased lead-in is
still refused.

**The lexical trap, and the mechanical way round it.** Separating that lead-in from R-15's uncited claim
(`Root cause: the cohort was denied.`) requires knowing whether a sentence **states a cause** — the judgement
that defeated step 92 and R-11. Do not attempt it. Phase 10's step 91 case fold is what makes a
differently-cased sentence labelled at all, so reverting it closes the remainder with no judgement.

**Simulated before dispatch, with every other gate revision 4 change kept:**

| shape | case fold (now) | case-sensitive (reverted) |
|---|---|---|
| lowercase lead-in + compliant claim | **REFUSE** (the defect) | **ACCEPT** |
| uppercase lead-in + compliant claim | **REFUSE** | **ACCEPT** |
| R-15, differently-cased first | REFUSE | **REFUSE** |
| R-15, same-case | REFUSE | **REFUSE** |

Both R-15 shapes stay caught, because the uncited proper-case claim is still in the set.

**The cost, stated rather than buried.** An answer whose **only** label is differently-cased then has no
labelled sentence at all, so the canonical branch refuses it for a missing root-cause sentence. That is the
behaviour of the first three revisions and is defensible: the prompt spells the label exactly. And the
ungoverned-harness consistency step 91 bought is given up — `ungoverned.py:415` matches the label
case-insensitively on purpose, and the governed path now deliberately does not.

**The steps.**

107. **Failing-first.** Write the two case-only lead-in shapes asserting **acceptance** and show them refused
     at `3b860bb`. Paste the output.
108. **Revert the case fold.** The label comparison becomes case-sensitive against the written form the prompt
     spells. Keep every other gate revision 4 change — the mention rule, the opener strip, the set reader,
     step 101's branch, the naming in the refusal.
109. **State the cost and the deliberate divergence at the site.** The comment records that `ungoverned.py`
     matches case-insensitively by design while the governed path does not, and why: the governed gate is
     held to the label the prompt spells, and a case fold here buys a lowercase catch at the price of a
     false rejection.
110. **Four controls.** Both case-only lead-in shapes accept; both R-15 shapes refuse and name the offending
     sentence; a lowercase-only answer refuses for the **missing** labelled sentence rather than passing
     silently; and the `ROOT CAUSE:` uppercase sibling behaves as the lowercase one does.
111. **Every gate revision 4 control re-asserted green:** the seven delimiter mention shapes, the seven
     delimited and bolded heading claims, step 101's mentions-only refusal and its distinct message,
     control 6's second citing claim, the R-21 excusal record, the three step-75 acceptances, step 89's
     `approx.` acceptance, the four step-68 controls, controls 1/3/4/5 over all five members, both
     aggregators, and run 3's recorded answer.
112. **Both directions, every shape, including ones not intended to change.** Measure at `3b860bb` and at the
     new revision and **state every outcome that changes either way.** This step caught a trade in each of
     the last two revisions; it is not dropped now. **R-11 and R-21 are accepted limits and must not be
     attempted** — report any change to either rather than tuning for it.
113. **Two carried items, then the suite.** Correct the `require_root_cause` net comment, which still leaves a
     reader believing R-14 closed when the honest net has three shapes open; and pin the R-21 excusal family
     over **every** opener rather than the single one currently tested. Then the whole default selection, lint
     and types **in the real work tree**, both prompt digests byte-identical and `question.py` untouched; if
     either moves, stop and report. Then **HARD STOP — "COMMIT — human (gate revision 5)"**, with a
     `## Gate revision 5 (Request Changes, 2026-10-07)` section in `code-summary.md`.

### Phase 13 — Sixth gate revision: check 1's figure TOKENISER (2026-10-07)

**Entered by a human-directed jump from Build and Test, not a loop-back.** The ladder is exhausted at 3 of
3 and stays there; a backward jump consumes none of it. Only Phase 13, steps 114–121, runs now. The developer
never commits.

**Live run 4 failed, and it is the fifth instance of one defect class.** The clean clones passed on both
interpreters (781 tests each, `LC-2` confirmed). The live run reached stage 4 and was refused:

```
output check 1: the figure '4.2' has no marker
```

on the model's own prose:

> **Rate:** The first-pass line denial rate is 12.6% [1]. This is the governed definition
> (first_pass_line_denial_rate version 4.2).

Measured at the tokeniser's matched position, not by re-searching the text: `pos=115 figure='4.2'`.

**The refused figure is a metric version number**, and `VC-6` *requires* a governed claim to resolve to a
metric version. The prompt therefore invites the model to state it, and check 1 refuses the answer for
stating it. A version identifier is not a quantity the claim asserts.

**Why five review rounds missed it.** Gate revisions 1–5 all worked on check 4's labelled-sentence reader and
on check 1's marker **adjacency** — what may sit between a figure and its marker. **Not one asked what check
1's tokeniser admits as a figure in the first place.** The audit covered the checks' logic and never their
inputs, which is why the same class kept reappearing somewhere new.

**The design already anticipated the compact form and not the spelled-out one.** The tokeniser comment at
`governed.py:284` lists `v4.2` as an identifier — correct, because it is glued to a word character. The model
wrote `version 4.2`, space-separated, which no identifier-join rule reaches.

**There is an exact precedent for the fix, from loop-back 2.** Step 61b added `_SECTION_REFERENCE` to exclude
an unsigned bare number that is the subject of a document-section reference ("section 2.1 of MPD0002"), on the
reasoning that *"a section number points AT the policy a claim cites, so it is provenance rather than a
quantity the claim asserts, and check 1 has nothing to hold it to."* A metric version is provenance by the
identical argument. Phase 13 adds the sibling rule and nothing wider.

**The steps.**

114. **Failing-first, on the live prose.** Add the refused sentence as a runtime-fixture case
     (`_runtime_gate_input`, never `_planted_gate_input`) asserting acceptance, and show it refused at
     `8050940` with check 1's message naming `'4.2'`. Paste the output.
115. **`_VERSION_REFERENCE`, a narrow sibling of `_SECTION_REFERENCE`.** Exclude an unsigned bare number
     introduced by the word `version` (and `v.` / `rev` only if measurement shows the model writes them —
     otherwise leave them out and say so). Read it in the same place `_SECTION_REFERENCE` is read, so there is
     one exclusion site rather than two.
116. **The narrowness is load-bearing and must be asserted, not asserted-in-a-comment.** The existing comment
     already states the boundary: *"it is NOT 'a word before a number excuses the number', and a percentage or
     a currency amount stays a figure whatever precedes it."* Controls: `version 12.6%` is still a figure;
     `version $2.1M` is still a figure; a signed number after `version` is still a figure; and an ordinary
     uncited rate elsewhere in the same prose is still refused.
117. **The audit nobody did: enumerate check 1's figure class against the prompt.** For each form the
     tokeniser admits — percentage, currency, ISO date, bare number, each glued and joined form, each
     exclusion — state in one line whether `GOVERNED_CONSTRAINTS` asks the model to cite it. Report every
     mismatch found, fix only the one Phase 13 scopes, and record the rest. This is the step meant to stop a
     sixth instance; a list of past failures is not a derivation from what the prompt asks.
118. **Every existing control stays green, re-asserted**, in particular loop-back 2's `_SECTION_REFERENCE`
     controls, the magnitude-suffix and emphasis relaxations, control 5 over all five abbreviations, the
     check-4 families from gate revisions 4 and 5, and run 3's and run 4's recorded answers.
119. **Both directions, every shape**, measured at `8050940` and at the new revision, stating every outcome
     that moves either way including shapes not intended to change. **R-11 and R-21 are accepted limits and
     must not be attempted**; report any change to either rather than tuning for it.
120. **Pin run 4's answer as a regression fixture**, so the shape that cost the fourth live run is asserted
     from here on, exactly as run 3's answer was pinned.
121. **The whole default selection, then lint and types, in the real work tree.** Both prompt digests
     byte-identical and `question.py` untouched; if either moves, stop and report. Then **HARD STOP —
     "COMMIT — human (gate revision 6)"**, with a `## Gate revision 6 (Request Changes, 2026-10-07)` section
     in `code-summary.md` carrying the step-117 enumeration in full.

### Phase 14 — Seventh gate revision: close rows 29 and 30 AT SOURCE (2026-10-08)

**Same attempt, continuing in code-generation.** The ladder stays exhausted at 3 of 3. Phases 1–13 are
committed through `d1f29cc`. Only Phase 14, steps 122–130, runs now. The developer never commits.

**Why this phase exists.** Step 117's enumeration found two further instances of the recurring class, both
recorded and deliberately unfixed in gate revision 6 because the honest repair is not in check 1:

- **Row 30** — `synthetic_data/generator.py:394` writes the policy body as
  `"A claim adjudicated under CARC 197 indicates the notification was absent."` The reason code is
  **space-separated**, so clause C's "joined to their prefix" does not describe it, and a model **quoting the
  citation verbatim — which is what a citation is for** — writes a bare `197` that check 1 refuses. Runs 3
  and 4 escaped this only by writing `CARC-197` of their own accord.
- **Row 29** — the `list_metrics` listing describes metrics by **ordinal** (`definition 6`, `definition 1's`),
  so a model paraphrasing the listing writes a bare number the prompt handed it.

The developer judged both **more likely to be hit than anything closed so far**: row 29 sits in the listing
the model reads before its first query, row 30 in the text a citation exists to quote.

**The principle: remove the figure where it is created, not by teaching check 1 another excuse.** Six
revisions have added exclusions to the tokeniser. Each was justified, and the set is now large enough that the
next addition is a cost in itself. These two are different in kind — the project controls the text that
creates them.

**A third shape to settle in the same pass.** `semantic_layer/value_sets.py:114` carries measured figures in
prose (`inflates definition 3 from 191 to 403`), and `:52` carries another (`46`). If those strings reach the
model, they are bare numbers the prompt hands it, in exactly row 29's shape.

**Two hard constraints this phase must respect.**

1. **`generator.py` is the seeded generator.** The policy body is a literal f-string and changing its text
   draws nothing, so the RNG stream is untouched — but the change **does** alter the generated world's bytes.
   `TC-7` (byte-identical reruns) and the `VC-1` zero diff against the ground-truth manifest must both be
   **re-verified by execution**, not assumed. If either moves, stop and report before going further.
2. **`VC-7` is not negotiable.** The generated warehouse's deliberately cryptic column names are a confirmed
   requirement and are never renamed or tidied. This phase touches **policy prose and metric descriptions
   only** — never a column name, never a code system's values, never the realistic ambiguity the demonstration
   rests on.

**The steps.**

122. **Establish the baseline by execution first.** Record the ground-truth manifest digest and the `VC-1`
     diff result at `d1f29cc`, and confirm a rerun is byte-identical. This is the comparison the later steps
     are judged against; without it a change to the generator cannot be shown safe.
123. **Enumerate what is actually model-facing.** For every string in `semantic_layer/` and the generated
     policy text, state whether it reaches the model through `_render_descriptor`, `_render_metric`,
     `search_policy` or `traverse_graph`. **Comments and internal docstrings are not model-facing and are not
     touched.** Repair only what the model reads, and say which strings you judged out of scope and why.
124. **Row 30, at source.** Hyphen-join the reason code in the policy body so it reads `CARC-197`, matching
     the form clause C tells the model identifiers take, and matching what the rest of the system already
     writes. Verify the tokeniser then reports no bare `197` for a verbatim quotation of that span.
125. **Row 29, at source.** Replace each model-facing metric **ordinal** with the metric's name, so the
     listing describes `first_pass_line_denial_rate` rather than `definition 1`. Domain-faithful naming is
     this project's affirmed rule anyway; the ordinal was never the better description.
126. **The third shape.** For each measured figure in a model-facing description, either remove the figure
     from the prose or cite it the way the prompt requires. **State which you chose per site and why** — these
     numbers are evidence the project earned by measurement, and deleting one to quiet a check would be the
     wrong trade. If removal would lose a measurement, keep it and record the site as open instead.
127. **Re-verify the two hard constraints by execution.** The `VC-1` zero diff still zero, reruns still
     byte-identical, and the six-rate figures unchanged against their committed band. Report the actual
     numbers, not a claim that they held.
128. **Controls.** The verbatim policy quotation yields no bare figure; the listing yields no bare ordinal;
     every form step 117 marked Aligned stays Aligned; and **the tokeniser gains no new exclusion in this
     phase** — assert that `_PROVENANCE_REFERENCES` is unchanged, so the repair is demonstrably at source.
129. **Both directions, every shape**, measured at `d1f29cc` and at the new revision, stating every outcome
     that moves either way. **R-11 and R-21 remain accepted limits and must not be attempted.** Re-run the
     step-117 enumeration and report its new state: rows 29 and 30 should move from OPEN to closed-at-source,
     and row 27's residual lowercase hyphen join stays open and recorded.
130. **The whole default selection, then lint and types, in the real work tree.** Both prompt digests
     byte-identical and `question.py` untouched. Then **HARD STOP — "COMMIT — human (gate revision 7)"**, with
     a `## Gate revision 7 (Request Changes, 2026-10-08)` section in `code-summary.md` carrying the re-run
     enumeration and the re-verified `VC-1` and `TC-7` evidence.

### Phase 15 — Eighth gate revision: close row 29, with a documented re-pin (2026-10-08)

**Same attempt, continuing in code-generation.** The ladder stays exhausted at 3 of 3. Phases 1–14 are
committed through `63e39a3`. Only Phase 15, steps 131–138, runs now. The developer never commits.

**What is left, and why it needs an explicit authorisation.** Gate revision 7 closed row 30 at source and
**stopped** on row 29, because the fix moves a pinned prompt digest. Row 29 is the metric **ordinal** in the
`list_metrics` listing (`definition 1's` at `semantic_layer/definitions.py:185`, `definition 5` at `:236`),
which a model paraphrasing the listing writes as a bare number that check 1 refuses. It is the **likelier of
the two to be hit**, because the listing is what the model reads before its first query.

The repair is already written and measured: naming the metric instead of its ordinal takes the listing's
figure tokens from `('1','5','5')` to `()`. The obstacle is that `list_metrics` **is** called in the canonical
conversation, so that text sits inside what `CANONICAL_GOVERNED_PROMPT_SHA256` pins. Closing row 29 moves the
digest from `2c27f645…` to `6ec887ef…` (4,982 → 5,055 bytes).

**The human has authorised that re-pin.** It is authorised for this one change only, and only if it meets the
standard the file's own precedent set.

**The precedent, at `test_governed_surface.py:405-409`, and the standard it sets.** The governed digest has
been re-pinned exactly once before, for ontology finding R-2. The comment records three things, and Phase 15
must record all three or the re-pin does not land:

1. **the old digest reproduced against the previous source** — not merely quoted from the file;
2. **the two prompts differ in exactly the expected lines, enumerated** — R-2's note says "differ in exactly
   one line, `citation:UMP0000:1.0` -> `citation:UMP0000:2.1`";
3. **`governed.py` unchanged, so the pin still guards what it was created for.**

A re-pin that cannot show all three is indistinguishable from re-pinning to make a test pass, which is the one
thing the pin exists to prevent.

**The steps.**

131. **Reproduce the old digest against `63e39a3`'s source first.** Compute `CANONICAL_GOVERNED_PROMPT_SHA256`
     from the current tree and show it equals `2c27f645…`. If it does not, **stop and report** — the pin is
     already wrong and nothing else in this phase is safe.
132. **Row 29, at source.** Replace the model-facing metric ordinals with the metric's name, so the listing
     describes `first_pass_line_denial_rate` rather than `definition 1`. Only the strings gate revision 7's
     step-123 enumeration identified as model-facing (`numerator_description`, `exclusion_descriptions`);
     comments and internal docstrings are untouched.
133. **Enumerate the prompt diff, line by line.** Produce the old and new canonical prompts and diff them.
     **Every differing line must be a line this phase intended to change.** If a line differs that step 132
     did not touch, stop and report — that is a second change hiding inside the re-pin.
134. **Re-pin, with all three parts of the precedent recorded in the comment**: the reproduced old digest, the
     enumerated diff, and that `governed.py` is unchanged. Extend the existing note rather than replacing it,
     so the file carries both re-pins and their reasons.
135. **`UNGOVERNED_PROMPT_SHA256` must NOT move.** The ungoverned harness never calls `list_metrics`. Assert
     it byte-identical; if it moves, stop and report, because then the change reached further than row 29.
136. **Re-verify the hard constraints by execution**, as gate revision 7 did: the `VC-1` zero diff still zero,
     `TC-7` reruns byte-identical, the manifest digest unchanged, the six rates unchanged against their band.
     Report the actual numbers.
137. **Controls and both directions.** The listing yields no bare ordinal; `_PROVENANCE_REFERENCES` is
     unchanged and `governed.py` untouched, so this is again a repair at source and not an eighth exclusion;
     every step-117 Aligned form stays Aligned; every earlier revision's controls re-run by name. Measure
     every shape at `63e39a3` and at the revision and state anything that moves either way. **R-11, R-21 and
     row 27 remain accepted limits and must not be attempted.** Re-run the step-117 enumeration and report its
     new state: row 29 should move to closed-at-source, leaving row 27's lowercase hyphen join as the only
     open row.
138. **The whole default selection, then lint and types, in the real work tree.** Then **HARD STOP —
     "COMMIT — human (gate revision 8)"**, with a `## Gate revision 8 (Request Changes, 2026-10-08)` section
     in `code-summary.md` carrying the three-part re-pin justification and the re-verified evidence.

### Phase 16 — Ninth gate revision: a back-reference is not a new claim (2026-10-16)

**Entered by a human-directed jump from Build and Test.** The ladder stays exhausted at 3 of 3; a jump
consumes none of it. Phases 1–15 are committed through `6bb9d5d`. Only Phase 16, steps 139–147, runs now. The
developer never commits.

**Live run 5 failed on R-22, and run 4 failed identically — so this is a reproducible pattern, not a
one-off.** The clean clones both passed (792 tests each on Python 3.12.13 and 3.11.15, `LC-2` confirmed). The
live run reached stage 4 and was refused:

```
output check 1: the figure '$2.1M' has no marker
```

on the model's own prose:

> Denied first-pass lines … are **$2.1M [2]**. That **$2.1M** is billed (charged) dollars, not the allowed
> exposure you asked about.

The first mention carries `[2]`; the second — a **back-reference to the figure it has just cited** — does not.
Run 4's answer did the same thing.

**Why this is the same defect class as the other five, and why it was not classed as one sooner.** The
recurring class is *the check enforces something the prompt's intent does not require*. Here clause A's
**literal** text does require it — "every number, percentage, amount or date you write must be a presented
figure copied exactly from a tool result and followed immediately by that result's marker" — which is why
both the developer and the reviewer judged it the model disobeying rather than a gate defect, and why the
orchestrator agreed. Two consecutive live runs of the same model doing the same thing is what changes that
reading: a human reader calls "That $2.1M is billed dollars" a reference to an already-cited figure, not a new
quantity claim, and the model writes it that way because that is what it is.

**The repair is principled rather than permissive, and that distinction is the whole point.** A figure that is
**byte-identical to one already cited earlier in the same answer** introduces no unverified quantity: the
earlier occurrence was matched against the tool's presented string by check 5, so the repeat asserts nothing
check 5 has not already verified. This is not "a figure may go uncited"; it is "a figure already cited in this
answer need not be re-cited". Unlike the lexical judgements that defeated R-11 and step 92, it is exact and
mechanical.

**The structure already supports it.** `_figures_with_markers` returns an **ordered** tuple of
`(token, markers)` in prose order, so "already cited earlier" needs no new bookkeeping — only a pass over the
entries already seen.

**The steps.**

139. **Failing-first, on the live prose.** Add run 5's refused sentence pair as a runtime-fixture case
     (`_runtime_gate_input`, never `_planted_gate_input`) asserting acceptance, and show it refused at
     `6bb9d5d` with check 1 naming `'$2.1M'`. Paste the output.
140. **The rule, at check 1's loop.** An unmarked figure token is permitted only if an **earlier** entry with
     a **byte-identical token** carried at least one marker. Order comes from `_figures_with_markers`; do not
     introduce a second traversal.
141. **Four controls, each its own test, and the first is the one that matters.**
     - **A figure whose FIRST occurrence is unmarked is still refused**, even when a later occurrence is
       cited. The excusal must run forward only; a back-reference cannot precede the thing it refers to.
     - A figure never cited anywhere in the answer is still refused.
     - A figure that is **not** byte-identical is not excused: `$2.1M [2] … $2.2M` still refuses on `$2.2M`.
     - Check 5 still holds the **cited** occurrence to the tool's presented string, so the excusal cannot
       launder a misquoted figure through a correct first mention.
142. **Run 4's and run 5's answers both become ACCEPT, and that is the intended consequence.** Run 4's
     fixture is currently pinned as *refused* on this exact shape. Update it, and **state the change
     explicitly** with its old and new assertion — this is a pin that was honest when written and whose
     subject has now been judged a gate defect. Do not quietly flip it.
143. **Extend the step-117 enumeration to check 1's MARKER rule, not just its tokeniser.** The enumeration
     derived what counts as a figure; it never derived what counts as *cited*. Enumerate the marker-adjacency
     rules — the permitted punctuation run, the single-whitespace bound, the magnitude suffix, emphasis, and
     now the back-reference — each against what clause A asks. Report every mismatch; fix only this one.
144. **Every existing control re-asserted green**, in particular check 1's own negative controls (uncited
     figure, borrowed marker, spelled-out magnitude, bare claim figure), the `_SECTION_REFERENCE` and
     `_VERSION_REFERENCE` families, the check-4 families from revisions 4, 5 and 8, and run 3's answer.
145. **Both directions, every shape**, measured at `6bb9d5d` and at the new revision, stating every outcome
     that moves either way. **R-11, R-21 and row 27 remain accepted limits and must not be attempted.**
146. **Pin run 5's answer as a regression fixture**, as runs 3 and 4 were pinned.
147. **The whole default selection, then lint and types, in the real work tree.** Both prompt digests
     byte-identical — the canonical digest is now `999c41e3…` — and `question.py` untouched. Then **HARD
     STOP — "COMMIT — human (gate revision 9)"**, with a `## Gate revision 9 (Request Changes, 2026-10-16)`
     section in `code-summary.md` carrying the step-143 enumeration in full.

### Phase 17 — Tenth gate revision: close M4 before the next live run (2026-10-17)

**Same attempt, continuing in code-generation.** The ladder stays exhausted at 3 of 3. Phases 1–16 are
committed through `6edf87b`. Only Phase 17, steps 148–156, runs now. The developer never commits.

**Why, before spending a run rather than after.** Gate revision 9's step-143 audit found M4 — check 1's
emphasis class is `*` and a backtick and nothing else — and recorded it as the **likeliest cause of a seventh
live refusal**, because a model writes `_` italics and typographic quotes readily. Five live runs have each
failed on a different false rejection; fixing a known one costs less than discovering it live.

**M4 is not one defect. Measured at `6edf87b`:**

| form | now | class |
|---|---|---|
| `*12.6%* [1]`, `**12.6%** [1]`, `` `12.6%` [1] `` | accepted | already covered |
| `_12.6%_ [1]`, `__12.6%__ [1]` | **refused** | markdown's other emphasis — parity with `*` |
| `“12.6%” [1]` | **refused** | typographic quotes; straight `"` and `'` are already permitted |
| `12.6%— [1]`, `12.6% - [1]` | **refused** | dashes |
| `12.6% ([1])` | **refused** | a parenthesised **marker** — structural |

**The boundary this fix must not cross, and it is already measured.** `**12.6%** and more words [1]` is an
uncited figure today, and must stay one. The rule is that **punctuation and markup may sit between a figure
and its marker; text may not.** Every character added is a single punctuation or markup character — never a
letter, never a digit, never whitespace beyond the one `\s?` the pattern already allows.

**The steps.**

148. **Failing-first, all five refused forms.** Add them as runtime-fixture cases (`_runtime_gate_input`,
     never `_planted_gate_input`) asserting acceptance, and show each refused at `6edf87b` with check 1
     naming the figure. Paste the output.
149. **Close the emphasis parity gap.** Add `_` to the emphasis class so markdown's underscore italic and bold
     behave exactly as `*` does. `_` is an identifier joiner, so state and assert that this affects only the
     **trailing** run: a *leading* `_` join (`rate_11.2`) is unchanged, and row 27's lowercase hyphen join is
     untouched.
150. **Close the quote parity gap.** Add the typographic quotes — the curly single and double pair — so they
     behave as the straight `"` and `'` already do. Parity, not widening: the straight forms are permitted
     today and nothing distinguishes the curly ones except the codepoint.
151. **The dashes and the parenthesised marker are JUDGEMENT CALLS, and each gets its own decision with a
     reason.** Neither is parity with an already-permitted character.
     - For the dashes (`—`, `–`, and the straight `-`): `-` is an identifier joiner, so admitting it to the
       trailing run is a wider change than the two above. **Decide, state the reason, and if you admit it
       prove the leading-join behaviour is unchanged.** If you judge the risk not worth it, record the form as
       an open limit instead — a recorded limit is better than a widening you cannot bound.
     - For `12.6% ([1])`: this requires the **marker** pattern to admit a wrapper, not the trailing run to
       admit a character, so it is structurally larger than everything else in this phase. **Default to
       recording it as an open limit** and say what closing it would take. Do not reshape the marker pattern
       inside a phase scoped to the emphasis class.
152. **Five controls, and the first is the boundary.**
     - `**12.6%** and more words [1]` is **still an uncited figure** — text between a figure and its marker
       is still text, whatever markup is permitted.
     - Two whitespace characters still refuse (M3, the human-accepted limit from 2026-10-06).
     - A figure with no marker anywhere still refuses, with every newly permitted character present.
     - Check 5 still holds a marked figure to the tool's presented string, so the widened run cannot admit a
       misquoted figure.
     - Every newly permitted character is asserted **individually**, so a later reader can see which
       characters the rule covers without re-deriving it.
153. **Re-run the step-143 marker-rule enumeration** and report its new state: M4 should move to closed for
     the emphasis and quote classes, with the dash and parenthesised-marker decisions recorded as taken. M1,
     M2, M3 and M6's permissive cost are unchanged and stay recorded.
154. **Every existing control re-asserted green**, in particular check 1's own negative controls, the
     back-reference family from revision 9 with its forward-only control, the `_SECTION_REFERENCE` and
     `_VERSION_REFERENCE` families, the check-4 families, and runs 3, 4 and 5's pinned answers — **run 5 stays
     refused at check 4**, which this phase does not touch.
155. **Both directions, every shape**, measured at `6edf87b` and at the new revision, stating every outcome
     that moves either way. **R-11, R-21, row 27, M3 and M6's cost remain accepted limits and must not be
     attempted.**
156. **The whole default selection, then lint and types, in the real work tree.** Both prompt digests
     byte-identical — canonical `999c41e3…`, ungoverned `f1165742…` — and `question.py` untouched. Then
     **HARD STOP — "COMMIT — human (gate revision 10)"**, with a
     `## Gate revision 10 (Request Changes, 2026-10-17)` section in `code-summary.md`.

### Phase 18 — Eleventh gate revision: close the two false rejections gate revision 10 surfaced (2026-10-18)

**Same attempt, continuing in code-generation.** The ladder stays exhausted at 3 of 3. Phases 1–17 are
committed through `5ce0758`. Only Phase 18, steps 157–165, runs now. The developer never commits.

**Why, before spending a run rather than after.** Phase 17's measurement found two false rejections that predate
it, recorded rather than fixed because each lies outside check 1's trailing run. The human chose to close both
before live run 6, for the same reason Phase 17 ran at all: five live runs have each failed on a different false
rejection, and a known one costs less to fix than to discover live.

**Gap 1 is check 4's sentence reader, measured at `5ce0758`.** An abbreviation behind a curly quote or a dash
inside the labelled sentence is not a whole token, so its period ends the sentence, both required markers land
in the fragment after it, and check 4 refuses a prompt-compliant answer with "cites no graph finding":

| inside `Root cause: … imaging {X} so the lines were denied [3] [4].` | sentences | labelled sentence ends at |
|---|---|---|
| `("e.g. the advanced imaging cohort"),` | 1 | — (accepted) |
| `(e.g. the advanced imaging cohort),` | 1 | — (accepted) |
| `(“e.g. the advanced imaging cohort”),` | **2** | `(“e.g.` |
| `(‘e.g. the advanced imaging cohort’),` | **2** | `(‘e.g.` |
| `—e.g. the advanced imaging cohort—` | **2** | `—e.g.` |
| `–e.g. the advanced imaging cohort–` | **2** | `–e.g.` |
| `“i.e. the cohort”,` / `—vs. the control cohort—` | **2** | `“i.e.` / `—vs.` |
| `foo—vs. bar` | **2** | `foo—vs.` |

The cause is `_ABBREVIATION_OPENERS` (`([{"'` plus `*` and a backtick): it holds the straight quotes and neither
the curly ones nor a dash. **That set is read three times, and the fix must account for all three:** by
`_closes_a_non_terminal_abbreviation` (the whole-token rule this gap is about), by `_begins_with_root_cause_label`
(which strips it before looking for `Root cause:`, so `“Root cause:` and `—Root cause:` would become labelled
sentences), and by `_ABBREVIATION_OPENER_CLOSERS` (gate revision 4's mention rule, keyed over the opener set, where
a curly opener closes with a DIFFERENT codepoint and so needs a declared pair).

**Gap 2 is check 1's tokeniser, measured at `5ce0758`.** `_$2.1M_ [2]` and `__$2.1M__ [2]` read as `$2.1` with no
marker, while `*$2.1M* [2]`, `“$2.1M” [2]` and `$2.1M— [2]` are cited as `$2.1M`. The tokeniser takes a magnitude
letter as a suffix only when no identifier character follows it, and `_` is one; `_MAGNITUDE_SUFFIX`'s lookahead
`(?![0-9A-Za-z_])` is the same rule's second reading. `$2.1M_foo [2]` and `$2.1Mx [2]` must stay what they are
today. Because `$2.1M` is the form the tool presents, this is now the likeliest underscore refusal.

**The steps.**

157. **Failing-first, through the whole gate** (`_runtime_gate_input` via `_runtime_pass` and
     `_runtime_rejection`; **never `_planted_gate_input`**). Gap 1: each curly-quote and dash form above spliced
     into run 3's root-cause sentence, refused at `5ce0758` at check 4 with "cites no graph finding", and its
     straight-quote twin accepted. Gap 2: `_$2.1M_ [2]` and `__$2.1M__ [2]` spliced into run 3 in place of its
     cited money, refused at check 1 naming `'$2.1'`. Paste the output. Then **flip the two pins Phase 17 left**,
     `test_check_4s_opener_set_is_untouched_by_gate_revision_10` and the `_$2.1M_` open-limit assertion, so no
     test asserts the old behaviour while another asserts the new.
158. **Gap 1, the quotes — parity with the straight forms.** The opening curly quotes `“` and `‘` join
     `_ABBREVIATION_OPENERS`, with `”` and `’` declared as their closers in `_ASYMMETRIC_DELIMITER_PAIRS`, so
     `_ABBREVIATION_OPENER_CLOSERS` stays keyed over the opener set (`test_every_opener_has_a_closing_counterpart`
     must still hold). **Whether the closing forms are also openers is a decision with a stated reason:** the
     straight `"` and `'` are both, but `’` is also the typographic apostrophe, an in-word character
     (`payor’s`), which is the step-84 reason a hyphen is absent. Measure before deciding.
159. **Gap 1, the dashes — a JUDGEMENT CALL, not parity.** The em dash `—` and en dash `–` as openers (each its
     own closer), so `—e.g. the cohort—` is one sentence. Neither is an in-word character the way `-` is, and the
     straight hyphen **stays out** (step 84: `foo-vs.` is still a sentence boundary). **Decide, state the reason,
     and measure `foo—vs. bar`**, which splits today and would merge: say whether that is correct English
     (`imaging—vs. the control`) and what it costs. If you judge either dash not worth it, record it as an open
     limit instead — a recorded limit is better than a widening you cannot bound.
160. **Gap 1's cost, stated rather than discovered later.** Every opener added widens the label reader and the
     positions where a permitted abbreviation can END the labelled sentence and borrow the following sentence's
     markers — R-11, recorded and not closed. Measure `“Root cause:` and `—Root cause:` as labels, gate revision
     4's mention family and gate revision 5's case-sensitive label family over the wider set, and R-11's borrowing
     shape behind each new opener. **State every move; do not tune R-11.**
161. **Gap 2, the magnitude letter before underscore emphasis.** A magnitude letter followed by a run of `_` that
     is itself NOT followed by an identifier character is a suffix: `_$2.1M_ [2]` and `__$2.1M__ [2]` read as
     `$2.1M` and are cited. **One implementation, read by both sites** — the tokeniser and `_MAGNITUDE_SUFFIX` —
     for the no-drift reason the rest of this module follows. `$2.1M_foo [2]`, `$2.1M_x_ [2]` and `$2.1Mx [2]`
     must be unchanged. Check 5 still holds `$2.1M` to the presented string.
162. **Not in this phase, and recorded as such — do not attempt:** the permissive leading-`_` gap Phase 17 found
     (`_11.2_`, `_2026-10-17_`, `_2.1M_ [2]` and `_USD2.1M_ [2]` read as no figure at all, because a leading `_`
     is an identifier join; closing it is a stricter-direction change to the tokeniser's leading rule), and gate
     revision 10's open limits (the straight hyphen, every spaced dash, the parenthesised marker).
163. **Controls, each its own test.**
     - The boundary: `**12.6%** and more words [1]` and `_$2.1M_ and more words [2]` are still uncited figures.
     - Step 84: `foo-vs.` and `foo_vs.` are still sentence boundaries; `revs.` is still one.
     - Gate revision 3's control 4: `etc.` and `no.` still END a sentence, behind every new opener too.
     - A labelled sentence that cites nothing, with no co-citing sentence after it, is still refused when its
       abbreviation sits behind each new opener.
     - R-11's wider surface is pinned as a measured cost, not left implicit: the borrowing shape behind each
       new opener is asserted with the outcome step 160 measured, so a later reader sees the trade.
     - Check 5 refuses `_$2.2M_ [2]` and `“$2.2M” [2]` against the presented `$2.1M`.
     - Every newly admitted opener is asserted individually, with its closer.
164. **Every existing control re-asserted green and both directions measured.** Gate revision 10's aggregator
     (which reaches revisions 1–9), runs 3, 4 and 5's pins — **report run 5's outcome rather than assuming it**:
     its refusal is at check 4, which this phase changes, so measure it at both revisions and state any move —
     and every shape measured at `5ce0758` and at the new revision, stating each outcome that moves either way.
     **R-11, R-21, row 27, M3 and M6's cost remain accepted limits and must not be attempted.**
165. **The whole default selection, then lint and types, in the real work tree.** Both prompt digests
     byte-identical — canonical `999c41e3…`, ungoverned `f1165742…` — and `question.py` untouched. Then
     **HARD STOP — "COMMIT — human (gate revision 11)"**, with a
     `## Gate revision 11 (Request Changes, 2026-10-18)` section in `code-summary.md`.

### Phase 19 — Loop-back 4, past the bound by human override: the ungoverned answer must be readable (2026-10-20)

**A new stage attempt, entered by the Build-and-Test loop-back.** The human chose "Retry with fix" at the
halt-and-ask on 2026-10-20, which overrides the bound of 3. Phases 1–18 are committed through `fdc3606`.
**Only Phase 19, steps 166–176, runs now.** The developer never commits. The diagnosis is in
`construction/build-and-test/test-results.md` § Run 6 and § Loop-back 4.

**What run 6 proved, and what it did not.** Live run 6 completed for the first time. All three governed
answers passed the output gate, and every verification check passed: zero diff, 3 of 3 identical claim sets,
full provenance, and 20 distinct ungoverned calls. **The ungoverned distribution is wrong.** It reads
"undefined: no ungoverned iteration stated a single rate" over 0 of 20 runs, while ten answers state about
17.3% and two state 23.8%. The governed answer is 12.6%.

**The cause, measured against the 20 recorded answers at `fdc3606`.** `extract_rate`
(`meaninggate/foundations/answer_extraction.py`, `BR2.6`) returns a value only when the prose states
exactly one distinct percentage. Each of the 18 non-empty answers states between 2 and 10: its headline
rate and the percentages it reasoned from. `extract_dollar_figure` has the same shape. Runs 03 and 20
reached the 8-turn ceiling with **empty prose** and are counted as answered runs. The recorded answers are
in `construction/build-and-test/evidence/live-run-6-run-record.jsonl` (`answer_value`, ungoverned
iterations 1–20).

**The rule this phase keeps: the extractor still never selects.** A first- or bolded-percentage rule was
measured and rejected. Runs 01, 06, 14 and 17 open by DECLINING ("I can't give you a reliable first-pass
denial rate…") and mention 23.8% or 23.7% only to reject it, so such a rule would turn four refusals into
stated rates. That is the selection `BR2.6` forbids. Instead, **the agent declares its own answer** on a
labelled line, and the extractor reads that line.

**Where the instruction lives — the recommended choice, stated so it can be changed at approval.**
`ANSWER_FORMAT_INSTRUCTION` in `meaninggate/harnesses/question.py` is shared by both harnesses so that
neither is helped. **Recommended: a separate, ungoverned-only instruction in
`meaninggate/harnesses/ungoverned.py`.** `question.py`, the governed prompt and its digest (`999c41e3…`)
then stay byte-identical, and the governed gate, after eleven revisions, meets no new line shape.

This restores parity rather than breaking it. The governed agent already reports its figures through a
structured channel, the claims it registers with markers, while the ungoverned agent has only prose. The
alternative, adding the lines to the shared instruction, would move both digests and change `question.py`.
The governed answer would then carry a new figure line that checks 1 and 5 must accept, and every one of
six live runs has failed on a new line shape at that gate. **If the human prefers the shared form, choose
Request Changes, and the plan is revised to it.**

**The steps.**

166. **Pre-flight, read-only.** Confirm `fdc3606` is HEAD with a clean work tree. Record:
     - both prompt digests: canonical `999c41e3…` and ungoverned `f1165742…`
     - the digests of `question.py` and `reference_six_denial_rates.py`
     - every call site of `extract_rate` and `extract_dollar_figure`: `ungoverned.py` lines 644 and 661, and
       `verification/distribution.py` lines 188 and 198
     - every test that asserts on either function or on `OutcomeKind`'s closed set

     Paste the list.
167. **Failing-first, on the real answers.** The 20 recorded run-6 ungoverned answers become one fixture,
     copied verbatim from the run record. The new test module is named for what it pins. Each assertion is
     its own test, through the real `extract_rate` / `extract_dollar_figure`:
     - **Negative controls, which must stay green throughout:** all 20 answers, unlabelled, yield none for
       the rate. This is the guard against any heuristic creeping back in.
     - **Failing first:**
       - each answer with `Rate: 17.3%` appended yields 17.3;
       - run 01, a declining answer, with `Rate: none` appended yields none;
       - run 05, which states 17.3% in prose, with `Rate: none` appended yields none: the label wins over
         the prose;
       - an answer with two labelled lines of different values yields none: no selection among labels;
       - two labelled lines of the same value yield that value, the existing one-distinct-value rule
         applied to labels;
       - the same four shapes for the dollar label.

     Paste the refusals at `fdc3606`.
168. **The extractor reads the labelled line** (`foundations`).
     - A line matching `Rate: <figure>%` or `Rate: none`, and `Dollar exposure: $<figure>[K|M|B]` or
       `Dollar exposure: none`, is the agent's declared answer.
     - With **no labelled line at all**, today's rule applies unchanged: exactly one distinct figure in the
       prose, or none.
     - `none` always yields none.
     - The module docstring's `BR2.6` paragraph is extended to say why a declared label is not a selection.
     - One implementation is shared by the harness and the verifier, as now.
     - Nothing rounds, and nothing is persisted as a float.
169. **The ungoverned prompt asks for the two lines** (`harnesses`).
     - A new constant, worded in plain English, is placed after `ANSWER_FORMAT_INSTRUCTION` in
       `_render_prompt`. It asks the agent to end its final answer with exactly those two lines, giving
       `none` as an explicit, equally acceptable value.
     - `question.py` is **untouched**.
     - The ungoverned digest moves **deliberately**: re-pin it with a comment naming Phase 19 and this reason.
       **The governed digest must not move.** If it does, STOP and report the difference rather than
       re-pinning.
     - `VC-7` check: the new text names no column, table or code value. Check 58's scan must cover the new
       constant.
170. **A run that reaches the ceiling with no prose is its own outcome**, not an answered run (`foundations`,
     `harnesses`, `verification`, `runner`).
     - `BR2.7` stays: a ceiling run that DID write prose is still answered.
     - A ceiling run with empty prose gets a distinct, named outcome. Decide whether it is a new
       `OutcomeKind` value or an error class, and state the reason. Then enumerate and update every
       closed-set assertion it touches: U2's enum and run-record checks, U8's counts by kind or class, and
       U9's output and exit register.
     - The distribution reports it separately: "N of 20 reached the turn ceiling without an answer".
       "Successful runs" never counts it.
     - The negative control: an answered empty-prose run must no longer reach "Successful runs".
171. **Two small items, each with its own test.**
     - **README.** The README names the `bedrock:InvokeModel` permission and the region in its
       prerequisites (`foundations/NFR8.4`), wherever `test_readme.py` expects the README's clauses.
     - **Advice for an expired credential.** `ExpiredTokenException` keeps its class, `access_denied`, so no
       closed set changes. Its fixed advice must name both causes: "Check that your AWS credentials are
       current, then that model access is enabled for that model in that region".
       - The text stays fixed, and no provider text is carried (`NFR12`).
       - Assert the new text for `ExpiredTokenException`.
       - Assert the unchanged behaviour for `AccessDeniedException`.
172. **The governed path is untouched, and that is proved, not assumed.**
     - `governed.py` is byte-identical.
     - Runs 3, 4 and 5's pins are unchanged.
     - Gate revision 11's aggregator, which reaches revisions 1–10, is green.
     - Run 6's three governed answers are taken from the run record. Add them as a pinned fixture: all three
       ACCEPT through `_runtime_gate_input`. They are the first real answers the gate accepted, and none is
       pinned yet.
173. **Both directions, measured.** Measure at `fdc3606` and at the new revision, and state every outcome that
     moved either way:
     - the 20 recorded answers, unlabelled and labelled;
     - every existing `extract_rate` and `extract_dollar_figure` test fixture;
     - every `distribution.py` fixture (`NFR7.3`'s 23.1/41.4 spread, `NFR7.4`'s buckets, and the 28.7-only
       not-demonstrated case).

     An unlabelled single-figure fixture must keep its value, which is the no-label rule unchanged.
174. **Not in this phase — do not attempt.**
     - A warning to the ungoverned agent on its last turn.
     - Raising the turn ceiling.
     - Changing the `NFR7` expectation (at least 5 distinct values and a 5-point spread).
     - The `UMP0000` / `UMP0002` citation observation that four live runs have flagged.
     - Every accepted limit of gate revisions 1–11: R-11, R-21, row 27, M3, M6.

     Each is recorded, not changed.
175. **The whole default selection, then lint and types, in the real work tree**, cache-free. The governed
     digest is byte-identical, the ungoverned digest is re-pinned once, and `question.py` and
     `reference_six_denial_rates.py` are untouched. Update `source-manifest.json` for every unit whose source
     moved.
176. **HARD STOP — "COMMIT — human (loop-back 4)"**, with a `## Loop-back 4 (plan steps 166–176, 2026-10-20)`
     section in `code-summary.md`. After the commit, all nine units are re-reviewed, which the backward jump
     requires, and Build and Test runs live run 7: 23 calls and about 490,000 tokens on Opus 5.5. If run 7's
     labelled rates fall short of `NFR7`'s expectation, that is the honest negative result the design
     reports through exit 2. It is a finding, not a defect.
177. **Amendment, by human decision on 2026-10-21: the two declared lines OPEN the final answer.**
     Steps 166–176 ran, and stopped for the commit. Their report found that **nine of run 6's 18 non-empty
     ungoverned answers end mid-sentence**: 01, 02, 04, 05, 08, 10, 12, 14 and 16. Two of them stop partway
     through their `Root cause:` sentence. `MAX_TOKENS` is 2048, and the stop reason is not recorded. Lines
     placed at the END of the answer would therefore be lost in about half the runs, and those runs would fall
     back to the prose rule. That is honest, but it would leave the distribution short for a reason that has
     nothing to do with the thesis.
     - **The change.** `DECLARED_ANSWER_INSTRUCTION` asks the agent to **begin** its final answer with
       exactly the two lines, and then to give its explanation. The explanation still ends with the
       `Root cause:` sentence that `ANSWER_FORMAT_INSTRUCTION` asks for. Any wording in the constant that ties
       the lines to the end of the answer is removed.
     - **No grammar change.** The extractor already reads a declaration wherever it sits; step 173 measured
       that.
     - **Digests.** The ungoverned digest moves once more, within the same uncommitted re-pin; record the
       value at `fdc3606`, at steps 166–176, and now. **The governed digest must not move.** `question.py`
       stays untouched. Check 58 scans the new text.
     - **New tests, each its own:**
       - each truncated run-6 answer with the two lines PREPENDED yields the declared figure, so truncation
         after the lines costs nothing;
       - the same answer with the lines appended and then cut at its recorded length yields none, which is
         the failure this amendment prevents, asserted rather than described;
       - the prompt places the instruction before the transcript and the closing, as now.
     - **Not in scope:** raising `MAX_TOKENS` (shared configuration, `TC-5`) and recording the stop reason
       (a run-record field change). Both are recorded as options for the human, not attempted.
     - **Finish.** The whole default selection, lint and types in the real work tree, cache-free. Add a
       `### Step 177` subsection to the `## Loop-back 4` section of `code-summary.md`. **HARD STOP —
       "COMMIT — human (loop-back 4)".**

## Methodology

The Testing Contract below records the team's **`custom`** posture. Applied here:

- **Test-first where the expected answer already exists:**
  - each `SD1` step's failing-first test, because each change's target behaviour is specified in
    `SD1` and seen failing before the change (steps 3–14);
  - the exit register, `R25`, against `C1` as amended (step 20);
  - the default-world checks, `R70`–`R72`: `R71`'s oracle is U3's own manifest bytes, and `R70` rests on
    U8's band from the six measured reference rates (step 22);
  - the README checks, `R77`–`R81`, against `BR14` (step 33).
- **Literal-first for U8's counts**: each literal is seen failing on the new tree before it is edited
  (steps 7 and 28).
- **Test-after, layer by layer, for everything else**: the guard, the composer, the primitives, the
  stages and the stubbed runs (steps 18–24). Each layer's checks are green before the next begins.
- **The cross-cutting structural suite is written last** (step 25), as scope item 6 of `team.md`'s
  ordering.
- **Hard stops inside the order**: the whole default selection before any runner module (step 16), the
  `V20` finding if it arises (step 28), the workspace six-rate preview (step 31), the human's commits
  (steps 36 and 43), and `CG7` (step 40).

**Standard volume** is met by the checks: fourteen default-path test modules at one to seventeen checks
each, with the pyramid deliberately flat, as `team.md` records. Most checks here are subprocess- or
planted-report-shaped verifications.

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

**On the 80% line-coverage floor in `obligations.scope_floor`.** The contract carries it from the `mvp`
scope. `team.md`'s affirmed posture sets it aside explicitly ("No numeric coverage floor … Line coverage
may be reported as a number; it is not a gate"), as the earlier units' plans also read it. Step 44 reports
the figure without gating on it. "CI execution before merge" has no target here, because the project has
no CI (`team.md` § Deployment), so the checks run locally.

## Story-to-step traceability

| Story or criterion | Steps |
|---|---|
| `US2.1` The headline contrast in five seconds (CONTRAST, the seven sections) | 19, 21, 23, 24 |
| `US2.2` The ungoverned answer as a distribution, never one run (`BR6.2`) | 5, 7, 19, 21 |
| `US2.3` The governed answer with its provenance (`BR7.3`) | 19, 21 |
| `US3.4` Failing loudly: `AC3.4.3`–`AC3.4.5`, the exit register and its precedence | 20, 23, 34 |
| `US3.5` The evaluation subsection, and the scoring command's progress | 4, 9, 21, 23 |
| `US3.6` An honest negative result: the exit-2 note (`AC3.6.5`) | 20 |
| `US4.1` One command, and knowing what it will cost: the header's count and range | 22, 23, 32, 34 |
| `US4.2` Working from a clean clone: `AC4.2.1`–`AC4.2.7` | 14, 33, 34, 38, 42, 43 |
| `US4.3` Being told what is missing: `AC4.3.1` | 23 |
| `AC1.1.5` No model and no credential on the model-free path | 18, 24, 38 |
| `AC1.2.1`–`AC1.2.4` The dedicated six-rate command within 60 s | 13, 22, 24, 31, 40 |
| `FR9`, `FR10` The runner and the README | 17–35 |
| `AC7.3.7` One recorded warehouse-only attempt, not a proof of impossibility (loop-back 1) | 53, 55 |
| `TC-5` under a model that rejects a temperature (loop-back 1) | 48, 49, 51, 52, 56 |
| `AC1.2.1`, `AC1.2.2`, `AC1.2.4`, `AC3.2.3`, `AC7.1.12` handed-off traces (loop-back 1) | 54, 55 |
| `US2.2` / `VC-5` / `NFR7`: the distribution reads the rates the runs state, never selecting (loop-back 4) | 166–170, 173, 175, 177 |
| `foundations/NFR8.4` (the README names the permission) and the expired-credential advice (loop-back 4) | 171 |
| `US2.3`: the governed path proved unchanged, and run 6's accepted answers pinned (loop-back 4) | 172 |
| This unit's `NFR1.1`–`NFR15.4` | as `cicd-pipeline.md`'s Discharges column, through `R1`–`R96` and `CG1`–`CG8` |

## Sources

- `../infrastructure-design/cicd-pipeline.md`: `R1`–`R96`, `RL1`–`RL2`, `CG1`–`CG8`, the commit point, the
  budget and the group-L protocol. It is frozen. Its counts were re-derived by `grep` (see "Counts,
  verified by script").
- `../infrastructure-design/reviews/review-01.md`, READY, carried into this plan:
  - **R-1 (Minor):** the updated `V12` literal carries a comment recording its components (steps 7, 28).
  - **R-2 (Minor):** the six-rate margin is handled by `CG7`'s stop-and-ask, and the stop report names the
    known levers (step 40).
- `../nfr-design/security-design.md` (`SD1`–`SD12`, `SD1`'s twelve ordered steps and snippets) and
  `logical-components.md` (the module list, the 2 + 19 + 12 runtime modules and the 19 suite-side ones).
- `../nfr-requirements/security-requirements.md` (53 sub-requirements), `tech-stack-decisions.md`
  (`D1`–`D11`), and `nfr-requirements-questions.md` (`Q1`–`Q4`, all option A).
- `../functional-design/rules.md` (111 rules; `BR14`, `BR15` and `BR16` read here), `functional-spec.md`,
  `entities.md`, and `functional-design-questions.md` (`Q1`–`Q11` option A, `Q3` option B, and `Q12`).
- `<record>/inception/contract-design/contract-summary.md`: `C1` as amended (four commands, `--progress`,
  the closed exit register, seven sections) and `C15` as amended (amendments 1–5).
- `<record>/inception/refined-mockups/mockups.md` § 5, § 6, § 9.1 and § 12, and `interaction-spec.md`.
- `<record>/construction/verification/code-generation/code-generation-plan.md` and
  `unit-test-instructions.md`: the template.
- `aidlc/spaces/default/memory/team.md` (the custom Testing Posture, Code Style, Deployment, trunk `main`
  and squash-merge) and `project.md` (Forbidden, Mandated and Corrections).
- **Read from the workspace, read-only, on 2026-09-29:**
  - `git branch --show-current` gives `main`; the log is `1b68411`, `4491273`, `ace5e59`. No application
    file is untracked.
  - `tests/verification/test_structure.py`: `V12` at line 112 (`44 + 14`), `V20` at line 312 (`58`), `V21`
    at line 355 (`len(roots) == 8`), and `V22`'s 12-member closure literal at line 53.
  - `tests/verification/test_negative_control_register.py:180` (`len(by_ast) == 47`), and
    `negative_control_register.py` (its four-part universe, and the rule that a control module must name
    its exception class).
  - `tests/harnesses/test_determinism.py`: check 61's `--deselect` pair at lines 404–407 and its 1,500 s
    timeout; check 62's pair at lines 496–499.
  - `tests/verification/test_node_ids.txt` (91 lines) and `tests/refusal_evaluation/test_node_ids.txt`
    (38 lines).
  - `README.md` (`python3.12 -m venv .venv` at line 29, "Bolt 1 of 10" at line 15, "45–55" at line 46, the
    frozen paragraph at line 101), `requirements.txt` (27 pins, "twenty transitive"), `pyproject.toml`
    and `.gitignore` (`meaninggate-output/` deliberately not ignored).
  - `tests/order_independence.py` (`SHUFFLE_SEEDS = (1729, 90210)`), `meaninggate/foundations/model_client.py`
    (`MAX_ATTEMPTS = 3`) and `meaninggate/harnesses/ungoverned.py` (`TURN_CEILING = 8`).
  - `uv` at `~/.local/bin/uv`; the 3.12 interpreter at `~/.local/bin/python3.12`. `/tmp/u9cg/`
    does not exist.

## Assumptions & Open Questions

- **`V20`'s exemption and the two entry modules.** `V20`'s forward half exempts names starting
  `meaninggate.runner`. `logical-components.md` places `meaninggate/__main__.py` and
  `meaninggate/six_definitions.py` in `DemonstrationRunner`, outside that prefix. U8's `import_closure`
  follows function-level imports, so an entry module that imported a runner submodule directly would be
  flagged as reaching the ungoverned harness. The plan imports through the runner's lazy surface, which the
  static closure does not expand, and records it. If the measurement at step 28 still flags either module,
  the plan stops and asks. It does not widen the exemption.
- **Two U8 literals that `R94` and `R95` do not name:** `V21`'s `len(roots) == 8`, which becomes 10 with
  the runner's two packages, and `V71`'s `len(by_ast) == 47`, which moves with the new exception classes.
  Both are the same kind of measured count as `V12` and `V20`. The green-after run fails without them, so
  they are updated in the same step, with a comment.
- **`R93`'s failing-first run happens before commit `A`.** `SD1` says it runs "in the clean-clone 3.11.15
  venv, before the pins", but no clean clone of `A` exists yet. It is read as a clean clone of `1b68411`,
  which is committed and has the 27 pins, with its own 3.11.15 venv. That venv's interpreter runs the new
  test node from the workspace. The workspace `.venv/` then receives the two new pins through pip, as
  `SD1` step 12 requires, with the pip cache under `/tmp`.
- **`test_live.py` is not in `logical-components.md`'s 19 suite-side modules.** `cicd-pipeline.md` names it
  for `RL1` and `RL2`, so the suite side is 20 files.
- **Placements `cicd-pipeline.md` leaves open or that its rules override:**
  - `R37` goes in `test_scoring.py`, which `logical-components.md` lists and no group header fills.
  - `R65` and the default-world half of `R67` and `R68` go in `test_default_world.py`. The rule that every
    default-world check lives in that module outranks the group H and group I headers.
  - `R73` goes in `test_structure.py`, so the guard's control also runs in check 61's child.
- **`SD12` and `D9` say to remove the `python3.11` launcher afterwards.** `cicd-pipeline.md`, which is
  frozen and later, replaces that with `--no-bin` and `/tmp` directories. This plan follows
  `cicd-pipeline.md`, and compares the four home listings instead.
- **The workspace six-rate preview at step 31 is an addition.** `CG8` needs a six-rate figure for `A`'s
  README, and three workspace runs give one. A preview maximum over 60.0 s stops the plan just as `CG7`
  does, before a commit the clean clone would refute.
- **The README's scoring cost becomes 49**, measured as `len(EVALUATION_SET)` (`R37`), in place of
  today's "45–55".
- **The branch is already `main`**, so `team.md`'s "currently `master`" note is stale.
- **During Phase 2, U8's `V12`, `V20`, `V21` and `V71` are red in the whole selection**, until step 28
  updates them. Per-layer runs use `tests/runner/` and the named suites.
- **`EXPECTED_DURATION_MINUTES` is provisional from step 22 to step 32.** Its measured value is set before
  `A`, and `R79` asserts that the README states it.
- **The budget is an estimate from measured parts**, about 1,053 s for the default pass. `CG3` confirms or
  refutes it, and there is no bound.
- **U5's `-B` hygiene item stays owed to U5.** Every full run removes its known `__pycache__` residue by
  name.

**Phase 7 (loop-back 3).**

- *Decided 2026-10-05:* spend the last loop-back reconciling **all five** checks against the prompt, not
  only check 4. Fixing one check per loop-back has cost two already and surfaced the next defect each time.
- **A fixture must be built the way runtime builds it.** The existing helper hand-assembles claims with
  `claim_text=prose`, which is exactly the shape check 4 demands, so check 4 passed in tests and could
  never pass live. Step 67 builds the ledger through the harness's own function instead. This is the
  structural cause of all three live failures and the one change that prevents a fourth.
- **The prompt is the contract; the check implements it.** Where they differ, the check is wrong unless the
  prompt is silent. A prompt change moves both pinned digests and so must be stated, justified, and have
  its old digests recorded.
- **`claim_text` stays first-occurrence.** It is a record field with its own meaning, and changing it would
  move every claim identity. Check 4 is made independent of it instead.
- **Check 5 is measured before it is judged.** If both recorded answers satisfy it, nothing changes and
  they become a regression fixture. If they do not, the difference goes to the human rather than being
  relaxed away.
- **Steps 70b to 70d were added on 2026-10-06, before any code was written**, after the five-check audit
  found two failures the earlier draft would have missed: a bolded figure refused by check 1, and check 5
  refusing a root-cause sentence that ends in a figure. Neither appears in the recorded answers, so step
  70's replay would not have caught either, and leaving a known run-4 failure unfixed would waste the last
  loop-back.
- *Decided 2026-10-06:* the three conditions that cannot fail at runtime (check 3 entirely, check 2's
  duplicate-claim branch, check 4's self-match) are **recorded, not changed**. They give no live guarantee
  and must not be mistaken for one; fixing them is not needed to unblock the demonstration.
- **One finding is reported and deliberately NOT fixed:** check 1 allows a single whitespace character
  before a marker, so a line-wrapped `12.6%\n[1]` is refused. The composer controls wrapping, not the
  model, so step 70b reports it rather than widening the rule unasked.
- **If the fourth live run fails, the ladder is exhausted** and the decision returns to the human. No
  fourth automatic repair.

**Phase 6 (loop-back 2).**

- *Decided 2026-10-02, after the diagnosis was corrected:* step 61's suffix relaxation is KEPT, because it
  closes a real latent gap and its controls hold, and step 61b fixes the actual cause. The human was told
  plainly that step 61 alone does not unblock the live run.
- *Decided 2026-10-02:* a document-section reference is provenance rather than a claim quantity
  (step 61b), scoped to the words `section` and `sections` only. The alternative — telling the model in the
  prompt to write section numbers only inside the citation identifier — was rejected for the same reason as
  the suffix: it depends on the model obeying, and it would move both pinned prompt digests.
- *Decided 2026-10-02:* allow a magnitude suffix between a figure and its marker, rather than instructing
  the model never to write one. A prompt instruction depends on the model obeying, and a correct answer
  would still be rejected when it does not.
- *Decided 2026-10-02:* the canonical question asks for allowed dollars the warehouse does not carry, and
  the governed agent named that limit itself. The human kept it as designed behaviour, so **nothing in
  this phase changes the question, the warehouse, or the metric set.**
- **The relaxation is bounded by its controls, not by its wording.** Three separate negative controls are
  part of step 61: an uncited figure, a marker that belongs to a different figure, and a spelled-out
  "million" that is not a suffix. Without the second, a later figure's marker could be borrowed by an
  earlier one; without the third, the relaxation could be widened into "anything may sit between".
- **The failing-first test uses real model output.** The prose comes from the recorded live run, so the
  test is pinned to something a model actually wrote rather than to what we imagine it writes.
- **No prompt change, so no digest may move.** If step 62 finds one moved, the developer stops and
  reports.

**Phase 5 (loop-back 1).** Decisions the human made on 2026-10-01 are marked *decided*. The rest are this
plan's readings, with their reasons.

- *Decided:* `MEANINGGATE_MODEL_TEMPERATURE=unset` is explicit, and the default stays `0.7`. There is no
  automatic fallback, so a run's temperature never depends on a provider's reply.
- *Decided:* a rejected request is its own fatal class, and `AC7.3.7` is implemented in this pass.
- **`TC-5` still holds under `unset`.**
  - Both harnesses draw from the one configuration, so both send no temperature.
  - The record says `unset`, never a guessed provider default. The provider's default temperature is not
    observable, so recording a number would be inventing one.
- **The `request_rejected` message cannot say *which* parameter was rejected.**
  - The provider's text is never read into output (`NFR12`), and a `ValidationException` covers more than
    temperature.
  - So the fixed message names the check, "the model's parameters", and gives `unset` as the known remedy
    for a model that does not accept a temperature. It does not claim the temperature was the cause.
- **`other`'s message stops advising "configure model access."** That advice is right for
  `access_denied` and `model_not_enabled`, and it was wrong for the failure that triggered this loop-back.
- **The configuration validates its temperature at construction (step 48).** An invalid value then fails
  where it is made. Today it fails on the wire outside the transport's `try`, which turns a programming
  error into a model-access message.
- **The scoring command's `or` becomes `is None` (step 51).** It is a one-token change on a line Phase 5
  already touches. It makes an empty variable refused by every command, where today one command silently
  substitutes `0.7`.
- **`AC7.3.7`'s query lives in `ungoverned.py`.**
  - It is the one module besides the semantic compiler that `team.md` lets hold SQL. A third location
    would breach that rule.
  - It is fixed text, so it is not construction under `test_structure.py:682-702`, and it never touches
    `run_query`.
  - The cost is that `ungoverned.py`'s pinned execution-site count rises from 2 to 3. The pin is updated
    with a comment rather than the rule being widened.
- **"Recorded" in `AC7.3.7` is read as a fixed query committed in source and named in the report.** It is
  not a new run-record kind. A new kind would change U2's closed run-record schema and its readers for no
  evidence gain, because the query text is the same on every run.
- **`AC7.3.7` is shown in the model-free run as well.** The attempt needs no model, and showing it there
  lets a reader without model access see both halves.
- **No new verification row is added for `AC7.3.7`.** `C15`'s rows are counted and enumerated
  (`test_report.py:162-163`, `catalogue.py`), and `project.md` warns against adding to an enumerated set.
  The criterion is proved by step 53's tests and shown in the governed section.
- **The prompt digests are expected not to move.** Phase 5 changes neither prompt. If step 57 finds a
  digest moved, the developer stops and reports the one-line difference, as was done for the citation
  change in `3f24607`. It does not re-pin unasked.
