# Functional Specification — unit `runner`

This file is the source of truth for this unit's workflows and its run state machine. The data shape is
in `entities.md` and the decision logic is in `rules.md`. The ER diagram and the rules summary at the
end are derived views.

U9 sequences the other eight units and turns their values into the seven sections and an exit status.
It computes no statistic, holds no SQL, and writes no JSON file itself. There are four commands
(`BR1.1`, Decided Q2, 2026-09-28): the full run (W1), the model-free run (W2), the dedicated six-rate command (W3)
and the opt-in scoring run (W4). W5 is the start-up refusal they share, W6 is composition, and W7 is the
exit decision.

---

## Workflow W1 — The full run (`python -m meaninggate`)

1. **Resolve the output context once.** Parse the arguments; an error exits 1 (`BR1.9`). Resolve
   `--color` and `--progress` into U2's `TerminalCapabilityProfile` (`BR1.7`). Fix the `OutputLayout`,
   refusing a run directory that already exists (`BR12.1`).
2. **Print the RUN section** before any work (`BR3.1`–`BR3.4`). It gives the seed (default 7, Decided
   Q1, 2026-09-28), the canonical question verbatim, the plan of 23 calls itemised as 3 plus 20 (`BR2.7`), the
   measured duration range (`BR3.2`), and the model, temperature and region.
3. **Preflight model access** (`BR1.5`, `BR1.6`). If it fails, go to W5.
4. **Stage 1: generate.** `SyntheticWorldGenerator().generate(GenerationRequest(seed, None))`. U3 writes
   the manifest into the run directory. Bind the governed terms now (`BR1.4`); a world that binds none
   goes to W5. **Measured: 0.9 s.**
5. **Stage 2: build the warehouse.** `ClaimWarehouse(warehouse_path).load(world)`, fresh for this run.
   The load is U3's batched, parameter-bound load (Decided Q3, 2026-09-28; `BR16.2`). **Measured: 53.4 s
   batched, against 83.8 to 85.2 s for the row-by-row load it replaces.**
6. **Stage 3: materialise the graph and gate the world** (`BR2.4`, Decided Q4, 2026-09-28). If the outcome is not
   `Conformant`, the run stops (W7 gives exit 1). **Measured: 2.4 s, then 142.8 s.**
7. **Open the run.** Build one `ModelInvocationConfiguration`, then one client through U6's
   `build_model_client` (`BR2.3`). Open the `RunRecord` (`BR2.7`).
8. **Stage 4: the governed harness.** Open the writable connection and build the executor and the
   traversal. Construct `GovernedToolHarness` with the clock (`BR2.5`), `report_progress=False`
   (`BR4.5`) and the progress callback (`BR4.3`, Decided Q6, 2026-09-28). Call `run()` and keep the three answers.
   Close the connection (`BR2.2`).
9. **Stage 5: the ungoverned harness.** Open the confined connection and construct
   `UngovernedQueryHarness` in the same way. Call `run()` and keep the `UngovernedRunOutcome`. Close
   the connection.
10. **Close the run** with a `RunCompletion`. Its `iteration_count` is the number the two harnesses
    reported, not a count read from the file (`BR2.8`).
11. **Stage 6: verify.** Open a fresh writable connection, a fresh executor and the traversal. Build the
    `VerificationRequest` (`BR2.10`) and call `verify_full_run`. Check the report's shape (`BR8.4`) and
    its failed count (`BR8.3`).
12. **Compute the governed display records.** Through the same executor, get `first_pass_line_denial_rate`
    4.2, `dollars_at_risk` and the six denial-rate records. Through the traversal, get the absence
    finding. These are U5's and U4's own computations, and U9 adds none (`BR5.4`, `BR9.2`).
13. **Compose and print** CONTRAST, UNGOVERNED, GOVERNED, VERIFICATION and SIX DEFINITIONS (W6). RUN and
    PROGRESS have already streamed.
14. **Decide the exit** (W7), print the trailer (`BR10.3`), remove the warehouse file (`BR12.2`), and
    exit.

If any step from 4 to 11 raises a typed error, the run stops there (`BR2.9`). No completion record is
appended, and verification is not called. The ErrorBlock prints (`BR10.4`, plus `BR10.5` for a `V1`
rejection), then the trailer, and the run exits 1 (`could_not_complete`, Decided Q9, 2026-09-28).

## Workflow W2 — The model-free run (`python -m meaninggate --model-free`, Decided Q2, 2026-09-28)

W2 is W1 with the following differences:

- **Step 2's plan** states 0 model calls. No model line is printed.
- **Step 3 is skipped.** No model setting is read and no credential is resolved (`BR9.8`).
- **Steps 7, 9 and 10 do not happen.** No client is built, no record is opened, and no completion is
  appended. `C6` writes no record for `model_free`.
- **Stage 4 becomes "Governed claim path (no model)".** No harness runs. Stage 5 prints one line:
  "not run (no model access)" (`BR4.2`).
- **Stage 6 calls `verify_model_free`,** with `run_record_path` set to None and no governed answers.
- **Composition changes** (`BR5.3`, `BR6.8`, `BR7.6`, `BR8.10`). Every ungoverned cell reads "not run
  (no model access)". GOVERNED shows the records and their four provenance parts. VERIFICATION ends with
  the model-free closing line.
- **The exit** is 0 if no row is FAIL (Decided Q9, 2026-09-28).

**Measured at seed 7 on the default world:** 100.0 s without the gate with the row-by-row load, of
which 12.1 s is `verify_model_free`. The report had 5 `PASS`, 6 `SKIPPED` and `failed_count` 0. With the
batched load the same path is about 70 s. The gate (Decided Q4, 2026-09-28) brings it to about 212 s.

## Workflow W3 — The dedicated six-rate command (`python -m meaninggate.six_definitions`)

1. Parse `--seed` (default 7, Decided Q1, 2026-09-28), and resolve the output context.
2. Generate the world (stage 1), then load a fresh warehouse (stage 2). There is no gate, no binding,
   no RUN section and no PROGRESS section (`BR9.1`).
3. Materialise the graph, because U5's records need it for provenance, and compute the six records
   (`BR9.2`).
4. Print SIX DEFINITIONS (W6 step 7) and the trailer. Remove the warehouse.
5. Exit 0, or 1 if U8's band check says "outside" or a fatal error occurred (`BR9.9`).

**Measured parts:** the batched load 53.4 s, generation 0.9 s, the graph 2.4 s and the six records
0.7 s, about 58 s in all, so `AC1.2.4`'s 60 s is met as written (`BR9.7`, Decided Q3, 2026-09-28).
**Stated risk:** the margin is about 2 s on the measuring machine, and a slower machine may exceed it.
The total is re-measured end to end at code generation. The output fits within 24 lines, and has no timestamp or path, so reruns are
byte-identical (`BR9.6`).

## Workflow W4 — The scoring run (`python -m meaninggate --score-refusal-evaluation --seed N --claim-count N`)

1. Parse the arguments. `--seed` and `--claim-count` are required; if either is missing, exit 1
   (`BR1.9`, `BR11.1`).
2. Print RUN. The question is `evaluation_set_identifier()`, and the plan is `len(EVALUATION_SET)`
   calls (`BR3.5`).
3. Preflight model access (`BR1.6`).
4. **Create the scoring record with exclusive create.** If it exists, go to W5 with
   `scoring_record_exists`, naming the file and saying to move it aside (`BR11.3`).
5. Generate the named world and bind the terms (`BR1.4`), then load the warehouse and materialise the
   graph.
6. Open the `RunRecord` (`command_name` `SCORING_RUN`) through a store on the created file. Build the
   client and the governed harness with `report_progress=False` (`BR11.4`).
7. Call `score_evaluation_set(harness=..., store=..., header=..., seed=..., claim_count=..., clock=...,
   results_path=..., report_progress=False)`. U7 closes the run (`BR11.2`).
8. Print the REFUSAL EVALUATION section (`BR11.5`), then the trailer.
9. Exit 0 once the results are written, whatever the scores. A refusal or a fatal error exits 1
   (`BR11.6`).

## Workflow W5 — Refusing to start

1. The RUN section has already printed (`BR3.1`).
2. Print the ErrorBlock (`BR10.4`) for the `PreflightRefusal`'s kind:
   - `model_identifier_not_configured` names `MEANINGGATE_MODEL_IDENTIFIER` (Decided Q11, 2026-09-28);
   - `credentials_not_found` names the AWS variables to set;
   - both credential kinds name the model-free command as a runnable line (`FR9.8`, `AC4.3.1`).
3. Print the trailer ("the demo could not run ...") and exit 1 (`could_not_start`).
4. Nothing was generated, loaded or called, and no record was opened.

## Workflow W6 — Composing the sections

The composer receives values only. It imports U2's vocabulary and nothing from a harness or the verifier
(`BR2.11`).

1. **RUN** — see W1 step 2.
2. **PROGRESS** — streamed while the work runs (`BR4.1`–`BR4.5`). The composer adds nothing to it
   afterwards.
3. **CONTRAST** — six rows (`BR5.2`), rendered as the ruled grid (`BR5.6`, Decided Q5, 2026-09-28):
   - ungoverned cells from `C15` (`BR5.3`);
   - governed cells from U5's records through U6's `present()` (`BR5.4`, `BR5.7`);
   - the verdict rows from `C15` rows, found by `check_identifier` (`BR5.5`).

   The text fallback paragraph follows (`BR5.8`).
4. **UNGOVERNED** — U6's capability lines, then one run chosen blind to its content (`BR6.2`). Then the
   histogram with its errors and no-rate rows (`BR6.3`), the summary block (`BR6.4`), the error breakdown
   (`BR6.5`, Decided Q7, 2026-09-28) and the record pointer (`BR6.6`).
5. **GOVERNED** — U6's capability lines and run 1's prose (`BR7.2`). Then the lineage line and the
   reference block, with the policy note (`BR7.3`), the root-cause limit (`BR7.4`) and the three inline
   lines from `C15` (`BR7.5`).
6. **VERIFICATION** — every row in U8's order (`BR8.1`, `BR8.2`), with the evaluation subsection under
   the results row (`BR8.6`–`BR8.9`). Then the closing count (`BR8.3`), the exit-2 note when the status
   is 2 (`BR8.5`), or the model-free closing line (`BR8.10`).
7. **SIX DEFINITIONS** — six rows by identifier, version and grain (`BR9.2`, `BR9.3`), the
   shared-denominator line (`BR9.5`), the spread line from U8 (`BR9.4`), and the determinism line
   (`BR9.6`).

Every line passes `assert_ascii`. Untrusted text passes through `render_untrusted` (`BR13.1`). Lines
are at most 80 characters, with 76 as the content width (`BR13.2`). Colour appears on tokens and rules
only (`BR13.4`).

## Workflow W7 — Deciding the exit status

1. If the invocation was refused or stopped (W5, or a stop inside W1–W4), the status is **1**.
2. Otherwise, if `failed_count` is above 0, the status is **1** (`check_failed`).
3. Otherwise, if `thesis_outcome` is `not_demonstrated`, the status is **2**.
4. Otherwise the status is **0**. That covers `demonstrated`, and `not_evaluated` on a model-free run
   (Decided Q9, 2026-09-28).
5. The trailer's words come from the `ExitReason` (`BR10.3`). No other status is reachable
   (`BR10.2`).

---

## State machine S1 — one invocation of the full run

```mermaid
stateDiagram-v2
    [*] --> HEADER_PRINTED
    HEADER_PRINTED --> REFUSED : preflight fails
    HEADER_PRINTED --> WORLD_READY : generated, terms bound, warehouse loaded, gate conformant
    HEADER_PRINTED --> STOPPED : a typed error in stages 1 to 3
    WORLD_READY --> HARNESSES_DONE : governed then ungoverned returned
    WORLD_READY --> STOPPED : a harness raised
    HARNESSES_DONE --> RUN_CLOSED : completion appended
    RUN_CLOSED --> VERIFIED : report received and shape-checked
    RUN_CLOSED --> STOPPED : the verifier raised, or the report was refused
    VERIFIED --> COMPOSED : seven sections printed
    COMPOSED --> EXITED_0 : no FAIL and thesis demonstrated
    COMPOSED --> EXITED_1 : failed_count above 0
    COMPOSED --> EXITED_2 : no FAIL and thesis not demonstrated
    REFUSED --> EXITED_1 : error block and trailer
    STOPPED --> EXITED_1 : error block and trailer, no completion record
    EXITED_0 --> [*]
    EXITED_1 --> [*]
    EXITED_2 --> [*]
```

**Text fallback.** An invocation starts by printing the header. If the preflight fails, it is refused
and exits 1. Otherwise it builds the world: it generates, binds the governed terms, loads the warehouse
and gates the world. It then runs the governed harness and the ungoverned harness, appends the completion
record, and receives and shape-checks the verification report. A typed error in any of those steps
stops the run: no completion record is appended, the error block and trailer print, and it exits 1.
After verification, the seven sections are composed. The run exits 1 if any row failed. It exits 2 if
nothing failed but the thesis was not demonstrated. It exits 0 otherwise.

The model-free run follows the same machine without the preflight, the harnesses and the completion
record. Its VERIFIED state carries `not_evaluated`, which leads to `EXITED_0` or, on a FAIL, to
`EXITED_1`.

## State machine S2 — the scoring record file

```mermaid
stateDiagram-v2
    [*] --> ABSENT
    ABSENT --> CREATED_EMPTY : exclusive create succeeds
    ABSENT --> ABSENT : no scoring run started
    CREATED_EMPTY --> OPEN : RunRecord header appended by U9
    OPEN --> OPEN : one iteration per question, appended by the harness
    OPEN --> CLOSED : completion appended by U7
    OPEN --> ABANDONED : a fatal error, no completion
    CLOSED --> CLOSED : a new scoring run is refused and told to move the file aside
    ABANDONED --> ABANDONED : a new scoring run is refused and told to move the file aside
```

**Text fallback.** The scoring record starts absent. A scoring run creates it with exclusive create,
and U9 appends the header. The harness appends one iteration per question, and U7 appends the completion.
A fatal error leaves it abandoned, with no completion. Once the file exists, whether closed or
abandoned, every later scoring run is refused before any model call and told to move the file aside,
never to delete it. U9 never removes it.

---

## Derived view — entity relationships

Derived from `entities.md`. The YAML there is the source of truth.

```mermaid
erDiagram
    RunInvocation }o--|| RunnerCommand : runs
    RunInvocation ||--|| OutputLayout : writes_under
    RunInvocation ||--o| ModelAccessSettings : configured_by
    RunInvocation ||--|| OutputFlags : renders_with
    RunInvocation ||--o| PreflightRefusal : refused_by
    RunInvocation ||--o{ StageProgressEvent : emits
    RunInvocation ||--o{ IterationProgressEvent : receives
    RunInvocation ||--o{ ReportSection : composes
    ReportSection ||--o{ ComparisonTableRow : holds
    ReportSection ||--o| EvaluationSubsection : holds
    RunInvocation ||--o| ErrorBlockContent : stops_with
    RunInvocation ||--|| ExitReason : ends_with
    ExitReason }o--|| ExitStatus : maps_to
```

**Text fallback.**

- Each invocation runs one command, writes under one output layout, and renders with one set of flags.
- A full or scoring run has one set of model settings.
- An invocation has at most one preflight refusal, at most one error block, and exactly one exit
  reason. Each exit reason maps to one of the three statuses.
- An invocation emits many stage events and receives many iteration events.
- An invocation composes up to seven sections. CONTRAST holds six table rows, and VERIFICATION holds at
  most one evaluation subsection.

## Derived view — rules summary

Derived from `rules.md`.

| Group | Rules | Concern |
|---|---|---|
| `BR1` | 9 | The command surface (`C1`) |
| `BR2` | 14 | Run sequencing and boundaries |
| `BR3` | 5 | The run header and estimate |
| `BR4` | 5 | Progress |
| `BR5` | 8 | The comparison table |
| `BR6` | 8 | The ungoverned section |
| `BR7` | 6 | The governed section |
| `BR8` | 10 | The verification section |
| `BR9` | 9 | The six definitions and the dedicated command |
| `BR10` | 5 | Exit statuses, trailer and error block |
| `BR11` | 6 | The scoring command |
| `BR12` | 5 | Output files |
| `BR13` | 5 | Text, width and colour |
| `BR14` | 7 | The README and `--help` |
| `BR15` | 7 | U9's own suite obligations |
| `BR16` | 2 | Changes owed to other units and upstream text |

There are 111 rules. Twenty-eight of them rest on the human decisions `Q1`–`Q12` of 2026-09-28.

## Sources

- `./entities.md`, `./rules.md` and `./functional-design-questions.md`.
- `<record>/inception/units-generation/unit-of-work.md` § U9, and `unit-of-work-story-map.md`: build the
  composer's seven sections before the orchestration, and build both output paths together.
- `<record>/inception/refined-mockups/mockups.md` § 1–§ 13, and `interaction-spec.md` § Composition.
- `<record>/inception/contract-design/contract-summary.md` — `C1`, `C6`, `C14`, `C15` (amended), `C16`
  and `C17`.
- `<record>/construction/verification/code-generation/code-summary.md`, for the entry points
  `verify_full_run` and `verify_model_free` and the fourth claim-path handle.
- `<record>/construction/refusal-evaluation/code-generation/code-summary.md`, for
  `score_evaluation_set`, `render_scoring_summary` and `evaluation_set_identifier`.
- `<record>/construction/harnesses/code-generation/code-summary.md`, for `build_model_client`,
  `CANONICAL_QUESTION`, the harness constructors and `bind_governed_terms`.
- **Built source read:** as listed in `rules.md`.
- **Executed under `/tmp/u9fd/`:** the default-world model-free path three times (the seed 7 figures
  above), the gate on the default world, a batched load, the binding survey, and the dual-connection
  probe.

## Assumptions & Open Questions

- **The workflows follow the decisions of 2026-09-28.** `Q1`, `Q2` and `Q4`–`Q12` took option A, and
  `Q3` took option B. Each step that depends on one cites it.
- **The cross-unit changes of `BR16.2` come first** at code generation, one at a time, each with its
  own failing test, and the other units' suites green after each (Decided Q12, 2026-09-28). W1 to W4
  assume they are in place.
- **The durations are one machine's.** They come from Linux with CPython 3.12.13 and no model calls.
  The full run's model-call time has never been measured.
- **U6's live check `L1` would fail as written.** It opens `open_governed_connection()` and then
  `open_confined_connection()` on one file in one process, and DuckDB refuses that, as measured here.
  `L1` has never run, because it needs credentials. W1's steps 8 and 9 sequence the two connections
  (`BR2.2`). Fixing `L1` is U6's to do and is recorded, not applied.
- **The scoring command's heading is an eighth literal.** No criterion enumerates the scoring output.
  `AC4.1.7` binds a completed full run, and that run prints exactly seven headings.
- **The dedicated six-rate command prints nothing for about 58 s.** `AC1.2.4`'s 24-line bound leaves no
  room for progress lines, and `AC1.2.1` forbids a PROGRESS section. `NFR15` names stage boundaries and
  ungoverned iterations, and this command has neither of those. The silence is recorded, not claimed
  away.
