# Logical Components — unit `runner`

This unit has two domain components (`components.md`, `entities.md`):

- `DemonstrationRunner` sequences a run, states its cost, and owns the exit status;
- `ReportComposer` assembles the sections from values it is handed.

Both land under `meaninggate/runner/`, the package name that `BR2.11` fixes, and that U8's `V20` and
`SD4` already expect. `ReportComposer` is a subpackage, `meaninggate/runner/composer/`. That makes its
import boundary a property of a path, which a scan can check (`BR2.11`, `SD9`), rather than a property
of a module list. Two modules sit at the package root, because `C1`'s invocations name them:

- `meaninggate/__main__.py`, for `python -m meaninggate`;
- `meaninggate/six_definitions.py`, for `python -m meaninggate.six_definitions`.

`tests/runner/` mirrors the package, per the team's code style.

Nothing here is a service. It is one process per invocation, which ends with status 0, 1 or 2 and leaves
nothing running.

## Component inventory

### Entry modules — `meaninggate/`

| Module | One concept | Design item |
|---|---|---|
| `__main__.py` | `python -m meaninggate`. Beyond its imports, its only statement is `if __name__ == "__main__": raise SystemExit(main())` | `SD9` (`NFR13.3`) |
| `six_definitions.py` | `python -m meaninggate.six_definitions`, in the same shape | `SD2`, `SD9` |

### `meaninggate/runner/` — `DemonstrationRunner`

| Module | One concept | Design item |
|---|---|---|
| `__init__.py` | The lazy public surface (PEP 562): a literal `__all__`, and a drift guard against the export mapping. It imports no submodule eagerly | `SD9` |
| `entry.py` | `main()` and `run_command(argv, *, dependencies, claim_count_for_tests=None)`: dispatch by command, **the one broad handler**, `KeyboardInterrupt` and `BrokenPipeError`, and the trailer on every path | `SD3`, `SD6` |
| `dependencies.py` | `RunnerDependencies`: the seams that tests replace. The default is built lazily, so the model-free and six-rate paths never import the transport | `SD4`, `SD11` |
| `command_line.py` | `RunnerCommand`, `OutputFlags`, `StdoutArgumentParser`, `ArgumentsRefused`, `parse_invocation`, and the `--help` text with the exit register | `SD3` |
| `model_settings.py` | `ModelAccessSettings`, the three anchored patterns, `read_raw` and `validate`. The temperature stays a `str` | `SD4`, `SD10` |
| `refusals.py` | **The refusal catalogue**: `RefusalKind` (nine kinds, including `model_setting_invalid` and `scoring_results_exist`, review R-3), `PreflightRefusal`, `StartRefused`, and the message builders | `SD4` |
| `stops.py` | `typed_stage_errors()`, the one tuple of `BR2.9`'s classes, built when first needed, and `error_block_for(error, stage)` | `SD6` |
| `output_layout.py` | `OutputLayout`, the paths, the invocation identifier, the three claims, the results pre-check and post-check, and `claimed_warehouse` | `SD5` |
| `clock.py` | The one UTC wall clock (`BR2.5`). It gives ISO 8601 to the second with a `Z` suffix, and the basic form for the identifier | `SD2` |
| `output_stream.py` | `OutputStream`: the only writer to `sys.stdout`. It asserts ASCII, flushes, and turns a closed pipe into a stop | `SD3` |
| `progress.py` | `ProgressReporter`, `StageProgressEvent`, the stage labels, and the four callbacks | `SD7` |
| `world_stages.py` | Stages 1–3, shared by all four commands: generate, bind, claim the run directory, write the manifest through U3, load, materialise, and gate | `SD2` |
| `harness_stages.py` | Stages 4–5 of a full run: one configuration, one client, the record opened, each harness on its own connection, and the completion counted from return values | `SD2`, `SD6` |
| `verification_stage.py` | Stage 6: the `VerificationRequest`, the verifier call, the report-shape, tally and class-sum refusals (`VerificationReportRefused`), U5's display records, U8's spread reading, and U8's `C14` read | `SD2` |
| `display_values.py` | The conversion to composer values: U6's `present()`, the row found by `check_identifier`, the name lookup, and the run shown by position | `SD2` |
| `exit_decision.py` | `ExitStatus`, `ExitReason`, `decide`, and the trailer words | `SD2` |
| `demonstration_run.py` | The full run and the model-free run (S1), and `EXPECTED_DURATION_MINUTES` | `SD2`, `SD12` |
| `six_definitions_run.py` | The six-rate command (W3). It imports nothing from the transport, the gate or the verifier | `SD2`, `SD12` |
| `scoring_run.py` | The scoring command (W4, S2) | `SD2`, `SD5`, `SD7` |

### `meaninggate/runner/composer/` — `ReportComposer`

Every module here imports only `meaninggate.foundations.output_vocabulary` and
`meaninggate.runner.composer.*` (`BR2.11`).

| Module | One concept | Design item |
|---|---|---|
| `__init__.py` | The lazy public surface | `SD9` |
| `views.py` | What the composer is handed. There are read-only Protocols over `C15` rows and the distribution, declared here so that nothing imports the verifier. There are also plain value types for every section and for `ErrorBlockContent` | `SD2` |
| `text.py` | Line discipline: the heading at 76, wrapping at 76 and at indent 14, the split-at-80 rule, `colour_span` (the only emitter of `\x1b[`), and the ASCII assertion | `SD8` |
| `run_section.py` | RUN | `SD2` |
| `contrast_section.py` | CONTRAST: the six rows through U2's grid, and the restatement paragraph | `SD2` |
| `ungoverned_section.py` | UNGOVERNED: the capability lines, the run shown, the histogram, the summary block, the error breakdown, and the record pointer | `SD2` |
| `governed_section.py` | GOVERNED: the capability lines, the prose, the reference block and its note, the root-cause limit, the inline lines, and the model-free form | `SD2` |
| `verification_section.py` | VERIFICATION: the rows, the evaluation subsection, the closing count, the exit-2 note, and the model-free closing line | `SD2` |
| `six_definitions_section.py` | SIX DEFINITIONS. One function renders it for all three commands that print it (`BR9.1`) | `SD2` |
| `scoring_section.py` | REFUSAL EVALUATION, for the scoring command only | `SD2` |
| `error_block.py` | `ERROR:` blocks | `SD4`, `SD6` |
| `trailer.py` | The `RESULT:` sentence, wrapped to 76 | `SD2` |

### `tests/runner/` — suite side

| Module | One concept | Design item |
|---|---|---|
| `__init__.py` | An empty package marker | — |
| `_support.py` | The stubs: counting, throttling and fatal transports; stub harnesses; a stub verifier; planted reports, files and answers. Not collected | all |
| `_guard.py` | The guarded child environment, built from nothing with metadata disabled, the recording `sitecustomize`, and its report reader. Not collected | `SD6`, `SD11` |
| `_scan.py` | U9's scans, built on U8's `_static_scan.py`. Not collected | `SD9` |
| `test_default_world.py` | The shared default-world fixture (`BR15.1`), `NFR1.1`, `NFR1.2` and the fixture's `NFR1.3` and `NFR4.2` scans. **Deselected by check 61's child** | `SD11` |
| `test_command_line.py` | `D1`, `--help`, and every argument error, with both streams captured | `SD3` |
| `test_preflight.py` | Settings, the credential check, refusals, and the empty-directory listings | `SD4`, `SD6` |
| `test_output_files.py` | Claims, never-overwrite, the warehouse's lifetime, and git visibility | `SD5` |
| `test_progress.py` | Flush before work, callbacks, retries, the scoring line count, and the long-silence constants | `SD7` |
| `test_sequencing.py` | Answers unmodified and in order, request fields, completion before verification, and the count from return values | `SD2` |
| `test_failure_paths.py` | Typed stops, fatal model errors, throttling, and `KeyboardInterrupt` | `SD6` |
| `test_exit_register.py` | Planted reports for every exit reason, each with its control | `SD2` |
| `test_composition.py` | The rendering rules of every section, the `str()` rule, the fixture guard, and matching worlds | `SD2`, `SD8` |
| `test_terminal_path.py` | The pseudo-terminal at 300 claims, against the piped path | `SD8`, `SD11` |
| `test_scoring.py` | The scoring pipeline, its refusals, and its progress | `SD2`, `SD5`, `SD7` |
| `test_structure.py` | The `SD9` scans with their controls, import purity, and the collection tests for `live_model` and check 61 | `SD9`, `SD11` |
| `test_persisted_files.py` | The float scan, the sentinel scan, and every file named | `SD10` |
| `test_readme.py` | The install line, the measured figures, the long-silence constants, and the stated limits | `SD7`, `SD12` |
| `release_measurements.py` | `D8`'s timing and `D9`'s clean-clone run, invoked at code generation. Not collected | `SD12` |

### Outside this unit, changed first (`BR16.2`, `SD1`)

| Step | Site | Change |
|---|---|---|
| 1–3 | `meaninggate/verification/reference_shape.py`, `evaluation_results.py`, `distribution.py`, `__init__.py` | `read_spread` and `SpreadReading`; the reader exports; per-expectation counts on a clean row; `C15` amendment 5 |
| 4 | `meaninggate/harnesses/transport.py`, `__init__.py` | `resolve_credential_source` and `CredentialSource` |
| 5 | new `meaninggate/harnesses/progress.py`; `governed.py`; `ungoverned.py`; `tests/verification/test_structure.py` | `IterationProgress` and both callbacks. U8's `V12` and `V20` literals go from 58 to 59 |
| 6 | `tests/harnesses/test_determinism.py` | `CHECK_61_DESELECTED` gains `tests/runner/test_default_world.py` |
| 7 | `meaninggate/refusal_evaluation/scoring.py` | `progress_callback` |
| 8–10 | `meaninggate/foundations/output_vocabulary.py`, `tests/foundations/test_output_vocabulary.py` | the neutraliser; `progress_mode` and `TERM=dumb`; the three renderers |
| 11 | `meaninggate/synthetic_data/warehouse.py`, `tests/synthetic_data/test_warehouse.py` | the batched load, and check 32 |
| 12 | `requirements.txt`, `tests/test_packaging.py` | two pins, the header, and the installed-set check |
| with the runner | `tests/verification/test_structure.py`, `negative_control_register.py` | `V12`, `V20` and `V22`, and a register entry for each new exception class (`BR15.6`) |
| with the runner | `README.md` | `BR14.1`–`BR14.7`, with figures from `SD12` |

**Counts.** This is the inventory:

- 2 entry modules;
- 19 `DemonstrationRunner` modules;
- 12 `ReportComposer` modules;
- 19 suite-side modules, of which 5 are not collected;
- 1 new module elsewhere, `harnesses/progress.py`.

U8's scanned-module count today is 58. It goes to 59 at step 5, then to 92 with the runner's 33. The
runner's 33 are the 2 entry modules, the 19 and the 12. The count is re-taken from disk at code
generation, because the literal records a measurement, not this plan.

## Boundaries

```mermaid
flowchart LR
    P["person at a terminal"] -->|"argv, environment"| E["entry.py"]
    E --> CL["command_line.py"]
    E --> MS["model_settings.py"]
    E --> RF["refusals.py"]
    E --> DR["demonstration_run.py / scoring_run.py / six_definitions_run.py"]
    DR --> WS["world_stages.py"]
    WS -->|"generate, write, load"| U3["U3 generator, manifest writer, warehouse"]
    WS -->|"materialise, validate"| U4["U4 graph and gate"]
    DR --> HS["harness_stages.py"]
    HS -->|"build_model_client, both harnesses, callbacks"| U6["U6 harnesses and transport"]
    HS -->|"open_run, close_run"| U2S[("U2 store: run record")]
    DR --> VS["verification_stage.py"]
    VS -->|"VerificationRequest"| U8["U8 verifier, read_spread, C14 reader"]
    VS -->|"compute"| U5["U5 executor"]
    DR -->|"score_evaluation_set, callback"| U7["U7 scoring"]
    DR --> DV["display_values.py"]
    DV -->|"present"| U6
    DV -->|"values only"| CO["composer/"]
    CO -->|"tokens, wrap, render_untrusted, renderers"| U2V["U2 output vocabulary"]
    CO --> OS["output_stream.py"]
    OS -->|"stdout only"| P
    E --> XD["exit_decision.py"]
    XD -->|"0, 1 or 2"| P
```

**Text fallback.**

- A person runs one command. `entry.py` parses it, validates the settings, and either refuses through
  `refusals.py` or hands off to one of three command modules.
- `world_stages.py` asks U3 to generate the world, write the manifest and load the warehouse, and asks
  U4 to materialise the graph and gate it.
- `harness_stages.py` builds one model client through U6, opens and closes the run record through U2's
  store, and runs both harnesses with U9's progress callbacks.
- `verification_stage.py` hands U8 one request and computes the governed display records through U5.
  It also asks U8 for the spread reading and for the `C14` file.
- The scoring command calls U7's scoring with U9's callback.
- `display_values.py` presents every figure through U6, and gives the composer values only.
- The composer uses U2's vocabulary, and writes through `output_stream.py` to stdout, never to stderr.
- `exit_decision.py` turns the outcome into 0, 1 or 2.

| Boundary | What crosses it | What never crosses it |
|---|---|---|
| Person → U9 | `argv`; `MEANINGGATE_MODEL_IDENTIFIER`, `_REGION` and `_TEMPERATURE`; the standard AWS chain | A claim count on the three default commands (`BR1.3`); `claim_count_for_tests`, which no option reaches |
| U9 → person | Printable ASCII on stdout, SGR spans on tokens and rules, and `\r` on the terminal path. One status in `{0, 1, 2}` | Any stderr byte; provider text; a credential or environment value other than the three settings; a single ungoverned run offered as the result |
| U9 → U3 | `GenerationRequest(seed, None)` or `(seed, claim_count)`; the manifest path; the warehouse path this invocation claimed | A serialised manifest from U9; a claim-count literal |
| U9 → U4 | The world, for `materialise`, and the graph, for `validate` and the traversal | A broad `except` around `validate` |
| U9 → U5 | Typed `compute` calls on U5's own executor | Query text, or any `execute` |
| U9 → U6 | One `ModelInvocationConfiguration`; a clock; `report_progress=False`; a progress callback; one connection at a time | A `ModelClient` built any other way; `governed_terms` imported directly |
| U6 → U9 | `IterationProgress` events; three `GovernedAnswer`s; one `UngovernedRunOutcome`; typed errors | A cached or replayed answer |
| U9 → U7 | The harness, store, header, seed, claim count, clock, results path, `report_progress=False`, and the callback | A results file already on disk (`SD5`) |
| U9 → U8 | One `VerificationRequest`; the six records, for `read_spread`; the results path, for the reader | Any figure U9 computed |
| U8 → U9 | One `C15` report; a `SpreadReading`; `EvaluationResults` | A verdict for U9 to re-derive |
| U9 → disk | The claims (`SD5`), and the removal of the warehouse it claimed | Any JSON file written by U9; any overwrite or deletion under the output root |
| Suite → children | `-B`, `-p no:cacheprovider`, a `tmp_path` working directory, and a guarded environment built from nothing | The developer's `AWS_*`, instance metadata, or the repository root as a working directory |

## Failure domains

| Failure | Contained where | What survives |
|---|---|---|
| An argument error | `StdoutArgumentParser` raises `ArgumentsRefused`. It is printed on stdout, exits 1, and is never exit 2 | Nothing was started or written |
| A setting unset or malformed, or no credentials | `refusals.py` gives `could_not_start`, after the header and before stage 1 | The header is printed. Nothing is written |
| A run directory, scoring record, results file or warehouse file already present | The atomic claim refuses, or the read-only pre-check refuses first | The existing file, byte for byte. At most, this invocation's own empty scoring record survives, in the one pathological case of `SD5` |
| A seed that binds nothing | `seed_binds_no_governed_term`, raised before any write | Nothing is written |
| A typed error in stages 1–6 | `stops.py` gives the ErrorBlock and `could_not_complete`. There is no completion and no verifier call | The run record, without a completion, which is the record that the run stopped. The manifest. The warehouse is removed |
| Access denied, or the model not enabled | U2 fails fast, and U6 appends the error iteration and raises | As above. The last progress line names the class |
| A throttle exhausted on an ungoverned iteration | An error outcome of class `throttled`. The run continues | Every other iteration |
| A malformed report | `VerificationReportRefused` gives `could_not_complete` | Nothing is composed from it |
| A spread outside the band, on the six-rate command | `spread_outside_band` gives exit 1, with the full section printed | The figures |
| An unexpected exception | The one broad handler in `entry.py`: traceback, ErrorBlock and trailer, then exit 1 | The warehouse is removed through `claimed_warehouse`'s `finally` |
| `KeyboardInterrupt` | Caught by name in `entry.py`: exit 1 | The warehouse is removed through the `finally` |
| stdout closed by the reader | `OutputStream` points stdout at `os.devnull`: exit 1, with stderr empty | The warehouse is removed through the `finally` |
| SIGTERM or SIGKILL | Not intercepted | A warehouse file can remain under the ignored directory. Accommodated, not mitigated |

## Blast radius

- **`SD1`'s steps each reach beyond this unit, and each is gated by its importers' suites.**
  - Step 8, U2's neutraliser, reaches every unit, because every unit imports `foundations`. Today only
    U2's own tests call `render_untrusted`, which was measured by `grep`.
  - Step 10, U2's renderers, reaches only U2's tests, also measured.
  - Step 11, U3's load, reaches every unit that builds a warehouse. `V26` is unchanged by design, and
    measured.
  - Step 5 adds a U6 module, and so moves U8's module-count literals.
- **`refusals.py`** decides what a stranger reads on every refused start. Each kind has a planted test,
  and `NFR9.5`'s listing test covers all nine.
- **`exit_decision.py`** is what a script reads. `BR15.3`'s planted reports, one per reason, each with
  its control, pin it.
- **`output_stream.py`** is the only writer to stdout. A regression there breaks every section at once,
  and every subprocess test, on both paths, sees it.
- **`composer/text.py`** carries the width, wrapping and colour for every section. The 80-column and
  SGR scans run on every captured output.
- **`claimed_warehouse`** is the only deletion this unit makes. Its tests cover three things: every exit
  path, a pre-existing file, and a normal run.
- **`test_default_world.py`** is the costliest U9 module, at about 212 s derived plus about 59 s. It
  runs once per default pass, because check 61's child deselects it.

## Shared resources

| Resource | Shared with | Why |
|---|---|---|
| `meaninggate-output/` | Every full, model-free and scoring run, and every later reader, human or U8 | One visible root, never ignored, because `git status` is `DC-1`'s only detection mechanism (`BR12.2`) |
| `refusal-evaluation-results.json` and `-run-record.jsonl` | The scoring command, which writes them, and the full and model-free runs, which read them through U8 | Fixed names (`C14`). The record claim serialises scoring runs |
| `meaninggate-warehouse/<id>.duckdb` | This invocation only | The `x` claim and the `finally` give the file exactly one owner |
| The run's warehouse file, across stages 4–6 | The governed connection, the confined connection, then verification's fresh connection | At most one connection at a time (`BR2.2`). DuckDB refuses mixed configurations, which was measured at functional design |
| One `ModelClient` | Both harnesses, or the scoring harness | `TC-5`: one model and one temperature (`BR2.3`) |
| The clock | Both harnesses, U7, the header and the completion | One source of time (`BR2.5`) |
| `IterationProgress` (U6) | U6's harnesses, U7's scoring, and U9's reporter | One event type, field for field with `entities.md` |
| U2's `render_untrusted` and renderers | Every section | One neutraliser and one layout per element (`BR13.1`, decided `Q5`) |
| U8's `_static_scan.py` | U8's and U9's structural checks | One walker, so the scopes cannot drift |
| stdout | Every section and every progress line | One stream (`BR4.5`, `BR13.3`) |

## Isolation strategy

- **No path to the thing measured.** No runner module reads a file, holds SQL, builds a client other
  than through `build_model_client`, or computes a statistic. `SD9`'s scans assert each of these, and
  each scan has a planted control.
- **The composer is isolated by path.** `composer/**` imports only U2's vocabulary and itself, so a
  harness or verifier object cannot reach the rendering code.
- **Model-free paths are isolated by import.** The model-free command and the six-rate command never
  import `harnesses.transport` or `boto3`. `RunnerDependencies` builds its defaults lazily, and the
  guard's `atexit` hook asserts it.
- **The live path is marker-gated.** The default selection makes no model call. Every guarded child
  records any `connect`, with instance metadata disabled.
- **Nothing global is touched at import.** Every side effect happens inside a function called from the
  entry point.
- **Each test is isolated by directory.** Every subprocess test has its own `tmp_path` output root and
  warehouse directory. Neither directory is ever created in the repository root.

## Sources

- `./security-design.md`: `SD1`–`SD12`.
- `../nfr-requirements/security-requirements.md`, `../nfr-requirements/tech-stack-decisions.md`, and
  `../nfr-requirements/reviews/review-01.md`. `Q1`–`Q4` were decided on 2026-09-29.
- `../functional-design/functional-spec.md`, `rules.md` (111 rules), `entities.md`, and
  `reviews/review-01.md`.
- `<record>/inception/domain-design/components.md`: `DemonstrationRunner` and `ReportComposer`.
- `<record>/inception/contract-design/contract-summary.md`: `C1`, `C13`, `C14`, `C15` as amended, `C16`,
  and `C17`.
- `<record>/construction/verification/nfr-design/logical-components.md`: the shape this document
  follows.
- **Built source read at `1b68411`**, in a clean clone: `meaninggate/*/__init__.py` (the lazy-surface
  pattern), and the modules listed in `security-design.md`'s Sources.
- **Measured under `/tmp/u9nd/`:** today's module count of 58 (59 tracked `.py` files, less the
  reference excluded by path); the callers of U2's renderers and of `render_untrusted`; and `SD1` step
  11's prototype.

## Assumptions & Open Questions

- **Module boundaries are this stage's proposal.** Code generation may merge two modules whose concept
  turns out to be one. Three things may not be merged away:
  - the composer subpackage, because its import scan depends on the path;
  - the single broad handler in `entry.py`, because its scan counts exactly one;
  - `refusals.py`, because it owns the refusal catalogue.
- **The runner's module count, 33, is a plan.** U8's `V12` and `V20` literals take the number measured
  from disk.
- **`harnesses/progress.py` belongs to U6**, although its type mirrors U9's declared entity. Producers
  cannot import their consumer.
- **No question is open.** The recorded choices are listed in `security-design.md`'s Assumptions.
