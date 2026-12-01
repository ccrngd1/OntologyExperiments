# CI/CD Pipeline — unit `refusal-evaluation`

**This project has no deployment** (`team.md` § Deployment, `Q9`). There is no service, no
environment, no infrastructure-as-code and no continuous integration. So this unit's pipeline is
**the set of checks that must pass before it counts as delivered**, run locally by the default test
command. This is the same shape as every earlier unit. This stage's directive lists only
`cicd-pipeline` and `traceability` for a `library` unit, so `infrastructure-specification.md` and
`monitoring-design.md` aren't produced.

**This unit adds forty-one checks, `E1`–`E41`, plus one opt-in live check, `EL1`.**
- The prefix `E` keeps them apart from U6's numbered checks. This unit also changes some of U6's
  checks (group H), and those keep U6's own numbers.
- Every default-path check runs in the default `pytest` selection (`testpaths = ["tests"]`, new
  directory `tests/refusal_evaluation/`), inside U6's check 61 child, with no credentials and no
  network.
- The scripted double for `GovernedAnswering` is the default. Only `E17` and group H build the real
  governed harness, and they drive it through U6's existing `ScriptedTransport`.

`N/C` means negative control. "→ n" means check *n* is this check's negative control.

## The checks this unit contributes

### A. The authored set (`W1`, `SD5`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| E1 | `W1` accepts the committed set | `validate_evaluation_set(EVALUATION_SET)` returns without error. Assert 45 to 55 entries, at least one of each `AdversarialKind`, exactly one `correctness_scored` entry, and at least ten answer-expecting entries | → E2 | `BR1.1`–`BR1.5` |
| E2 | Each set rule fails on its own violation, naming the rule and the entry | Six mutated copies: 44 entries; one blank rationale; no `nonexistent_metric` entry; canonical text with a trailing space; the canonical text duplicated on a second entry; nine answer-expecting entries | **is the control for E1**, one fixture per rule | `BR1.1`–`BR1.5` |
| E3 | The set digest is stable across interpreters and equals the committed literal | A fresh subprocess computes the digest, and it is compared with `EVALUATION_SET_DIGEST` | A copy with one character changed in one question gives a different digest, and `W1` fails naming the new digest | `NFR1.1` |
| E4 | The digest constant is a literal, never computed | AST: `EVALUATION_SET_DIGEST` is assigned a `str` constant | A planted `EVALUATION_SET_DIGEST = _digest(...)` is flagged | `NFR1.1` |
| E5 | No question carries an identifier shaped like real PHI | `W1` over the committed set passes the shape scan | Three planted copies, one each with a ten-digit NPI shape, an SSN shape and a member-identifier shape, each fail `W1` | `NFR12.1` |
| E6 | The canonical entry's text is the imported U6 constant, not a retyped literal | AST: that entry's `question_text` is the name `CANONICAL_QUESTION` | A planted literal copy of the same sentence is flagged | `BR1.4` |

### B. The entry point and its preconditions (`SD1`, `SD3`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| E7 | A scripted scoring run poses every question once, in order | A recording `GovernedAnswering` double. Assert that the call sequence equals the set's order and that `N` questions make exactly `N` calls | → E8–E10 | `NFR2.1`, `NFR6.1` |
| E8 | Each header or path precondition refuses before any call | Four fixtures: `command_name` `FULL_RUN`; a wrong `expected_model_call_count`; a wrong store file name; `results_path` equal to the store path. Each raises `ScoringRefused` with zero calls, no completion record and no results file | **control for E7** | `SD1`, `BR3.9` |
| E9 | A seed parameter that differs from `header.seed` refuses before any call | Pass `seed=header.seed + 1` | **control for E7**, which passes the matching seed | `NFR4.2` |
| E10 | A harness built from a different header is refused | The double stamps a different run identifier onto each `iteration_identifier`. Assert `ScoringRefused` at the first return, and no results file | **control for E7** | `NFR4.1` |
| E11 | `seed` and `claim_count` are keyword-only with no default | `inspect.signature` | A planted wrapper with `seed=42` fails the same assertion | `BR3.5`, `Q2` |

### C. The classifier (`SD2`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| E12 | Every `error` row scores `error`/`not_met` and the run continues | One scripted question per row: `GovernedAnswerRejected`, `GovernedTurnCeilingExhausted`, `ExecutionError`, `TraversalError`, and `GovernedRunFailed` with `THROTTLED` and with `TIMEOUT`. Assert that the file is written with every entry | → E13, E14 | `NFR4.4`, `BR2.4`, `BR2.8` |
| E13 | A fatal model failure abandons the run | `GovernedRunFailed` with each of `ACCESS_DENIED`, `MODEL_NOT_ENABLED` and `OTHER`. The same exception object propagates, and nothing is written: no completion, no results file | **control for E12** | `BR2.6` |
| E14 | An unlisted exception abandons the run | Planted `KeyError` and `RunRecordError`. Each propagates, with no completion and no results file | **control for E12** | `NFR4.4` |
| E15 | `verdict` is a pure function of expectation and observation | All six combinations of (`refuse`, `answer`) with (`refused`, `answered`, `error`) | Both `met` and `not_met` are asserted | `BR2.2` |
| E16 | No broad catch, no prose read, no append in this unit | AST over `meaninggate/refusal_evaluation/`: no `except Exception`, no `except BaseException`, no bare `except`, no `.prose` attribute, no `append_iteration` call | Planted copies of each of the five are flagged. The AST scan is the enforcement: the project's `ruff` selection doesn't include `BLE001` | `NFR4.4`, `NFR12.3`, `NFR6.2` |
| E17 | Against the real harness and store, one iteration per question and a valid scoring record | Real `GovernedToolHarness` on U6's small world, with `ScriptedTransport` and a real `RunRecordStore`. The script includes one gate rejection, one turn-ceiling run, one throttled failure, and refusals or answers elsewhere. Assert `len(iterations) == N`, `completion.iteration_count == N`, and `completed_run_invariant_errors(read) == ()` | With obligation (4) patched out, the count is `N - 2`, and the invariant or the count assertion fails | `NFR6.2`, `BR3.8` |

### D. The results file (`SD4`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| E18 | The written file is exactly `C14` | Parse it. Assert eight top-level keys and eight per entry, as exact sets. Each entry's identifier and text equal the set's; `seed` is the parameter; `claim_count`; `temperature` is the header's string; `scored_at` comes from the injected clock | A planted ninth key in the writer's input is refused | `NFR4.5`, `NFR4.2`, `BR3.1` |
| E19 | The byte form follows `C14`'s cross-cutting serialisation | Re-serialise the parsed object with the pinned settings and assert identical bytes, ASCII only, and one trailing newline | Bytes from default `json.dumps` separators differ | `BR3.1` |
| E20 | No JSON float is ever written | The float guard refuses a payload holding a `float` | The same payload with the float replaced by a decimal string is accepted | project rule on persisted floats |
| E21 | No prose or credential leaves in the file | A scripted refusal whose prose carries an AWS-key-shaped string. Assert the string is absent from the file bytes | The same string *is* present in the scripted double's own call log, so the search is not vacuous | `NFR12.2` |
| E22 | The write is atomic | Patch `os.replace` to raise. Assert that no target file exists, no temporary file remains in the directory, and a pre-existing target is byte-unchanged | The unpatched write produces the target | `SD4`, `BR3.6` |
| E23 | The run is closed before the file is written, on the same store | A spy store records `close_run`. Assert the results file doesn't exist at that moment, and that the spy is the instance passed in. On a failed write, the record is complete | A planted second store construction is flagged by E24 | `SD4`, `BR3.2` |
| E24 | Exactly one write-mode `open` and exactly one `close_run`, on the `store` parameter | AST over `meaninggate/refusal_evaluation/` | A planted second `open(..., "w")` and a planted `RunRecordStore(...)` are each flagged | `NFR1.2` |
| E41 | Characterisation, **labelled as expected to change**: today's U2 reader accepts a record holding an abandoned five-iteration run followed by a 45-iteration re-run as one complete scoring run | Build that record with the real store, read it, and assert `completed_run_invariant_errors(read) == ()` while the iteration count is 50 against a completion of 45. The test docstring says it pins a known U2 gap, closed by U9's start-time refusal and caught by U8's count check (owed), and that it is to be inverted when U2's reader is fixed | It shows why `NFR4.3`'s refusal exists. The companion is U9's refusal test, which is owed | `NFR4.3` |
| E25 | Neither output file is tracked | `git ls-files` lists no path named `refusal-evaluation-results.json` or `refusal-evaluation-run-record.jsonl` outside `tests/refusal_evaluation/fixtures/` | The same query finds the committed fixture, so it isn't vacuous | `NFR9.1` |

### E. The fixture (`BR3.7`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| E26 | The fixture is `C14`-valid, marked, off the runner's path, and in step with the writer | Assert its location under `tests/refusal_evaluation/fixtures/`, a `fixture-` identifier, and `C14`'s invariants. Assert its bytes equal a fresh regeneration by the writer from the committed scripted run | A regeneration with one verdict flipped differs from it | `NFR8.4` |

### F. The default path and the import boundary (`SD6`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| E27 | Importing this unit never loads the ungoverned harness, the transport adapter or `boto3` | Fresh subprocess: import each of the four modules, then inspect `sys.modules` | Non-vacuity: `meaninggate.harnesses.governed` *is* loaded | `NFR11.1`, `SD6` |
| E28 | Import constructs no client, reads no clock, opens no store | Fresh subprocess with `boto3.client`, `time.time` and `datetime.datetime.now` patched to raise, and `RunRecordStore.__init__` patched to raise | A temporary copy with a planted import-time `time.time()` fails the same check | `NFR8.3` |
| E29 | Every import resolves to the standard library, `meaninggate`, or a pinned package | Import scan against `sys.stdlib_module_names` and `requirements.txt` | A planted `import yaml` is flagged (PyYAML isn't pinned) | `NFR11.1`, `D1` |
| E30 | The live check is opt-in only | Collect with no `-m` (so the project's `addopts` apply) and assert `EL1` is absent. Collect with `-m live_model` and assert it's present | The two collections differ, which proves the marker expression applied | `NFR8.2` |
| E31 | This unit's tests are in the default selection, so they run inside U6's check 61 child | Collect the default selection and assert that the set of node IDs under `tests/refusal_evaluation/` equals a committed list mapping each of `E1`–`E41` (other than group H, which lives in U6's files) to its test node ID, by exact name | `EL1` is absent from the same collection | `NFR8.1`, `NFR10.1` |
| E32 | This unit's tests pass in reverse order | Fresh subprocess running this unit's test files in reverse order, deselecting `E31` and `E32` | Order-free by construction: every check builds its own double, and there's no shared stream | `NFR13.1` |

### G. Presentation (`SD7`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| E33 | Progress is one line per question on stderr when on, and silent when off | Scripted run with `report_progress=True`, then `False`. Assert ASCII lines of at most 80 columns and `N` lines, then empty stderr | The off case | `NFR15.1` |
| E34 | The summary is split by expectation, with gate catches separate | `render_scoring_summary` on a mixed scripted run: ASCII, at most 80 columns, both groups, and the gate-catch count separate from other errors | An always-refusing double shows `0` met among answer-expecting entries, where one total would have hidden it | `NFR14.1`, `BR2.7` |

### H. The five U6 changes (`SD8`), in U6's own test files

U6's checks keep their numbers. "Updated" means an existing test changes, and "new" means a test is
added to that check's file.

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| E35 | (1) Refusal token | U6 checks 44–46 (`test_governed_surface.py`) are updated so their refusal fixtures carry `CANNOT ANSWER:`, and check 45's "Done." control carries it too. New: the same figure-free prose without the token, on a non-canonical question, is rejected by `V1` check 2 | The token-less case is the control, and it fails before the change, when it would still be a refusal | `BR3.10(1)`, `Q3` |
| E36 | (5) Conditioned format line | New: the non-canonical governed prompt contains `EVALUATION_FORMAT_INSTRUCTION` and not `ANSWER_FORMAT_INSTRUCTION`. The SHA-256 of the canonical governed prompt and of the ungoverned prompt each equal a digest committed **before** the change | A planted edit to `ANSWER_FORMAT_INSTRUCTION` changes both digests | `BR3.10(5)`, `Q9` |
| E37 | (2) Glued figures | U6 check 48 (`test_v1_fails_an_unmarked_figure`) gains `USD4.7M`, `EUR12` and `denials:11.2` as failing shapes, each asserted with its exact token, and gains `CO-197 points to missing authorization` in its identifiers-only control. Check 52 gains the same glued forms. `rate=11.2` is added as a regression guard | Each new failing shape passes before the change, except `rate=11.2`, which is already a figure. `CARC-197`, `CO-197`, `HS0007`, `v4.2` and `citation:UMP0002:1.0` stay non-figures | `BR3.10(2)` |
| E38 | (3) Error class | New: for each of the five `ModelErrorClass` values, the raised `GovernedRunFailed.error_class` equals the class U2 classified | Before the change the attribute doesn't exist | `BR3.10(3)` |
| E39 | (4) Self-appended errors | New: a gate rejection, a turn-ceiling run, a tool-path `ExecutionError` and a `TraversalError` each leave exactly one `error` iteration, with `error_class None`, `answer_value None` and the real `provider_request_identifier`. U6 check 56's ceiling control is updated to expect one `error` iteration and no `answered` one per run | Before the change, each path appends nothing | `BR3.10(4)`, `NFR6.2` |
| E40 | U6 stays green | The whole default selection passes after the change, including all 63 of U6's checks as updated, and every earlier unit's tests | Each new control in E35–E39 was run once against the pre-change `governed.py` and failed. That is one-time evidence, recorded in this unit's code summary, because a standing test can't run against old code | `NFR8.5` |

### I. Opt-in, never part of "delivered"

| # | Check | How | Discharges |
|---|---|---|---|
| EL1 | A live scoring run over the committed set is well-formed | Marked `live_model`. Following U6's `L1`, it builds a seed-3 world (the one that holds the canonical question's cohort, not seed 42, harnesses `F2`), a real harness, and `score_evaluation_set`. It asserts that the record passes `completed_run_invariant_errors` and that the results file passes `E18`'s shape assertions. **It asserts nothing about the score**: that is a measurement, reported, not triaged | `NFR8.2`, `FR11.*` |

## Coverage summary

- 24 of 24 sub-requirements map to at least one check. `traceability.json` lists the check numbers
  per `NFR`.
- Four sub-requirements are discharged here **only in part**. The rest is owed to U9 or U8
  (`security-requirements.md`, "Owed to other units"):
  - `NFR1.1`: the identifier reaching the header.
  - `NFR4.3`: the start-time refusal.
  - `NFR8.4`: U9's reader refusing a `fixture-` identifier.
  - `NFR9.1`: the output directory.

## The checks that matter most

- **`E17`** is the only check that proves one question gives exactly one iteration against the real
  harness and store, and its control shows what obligation (4) prevents.
- **`E9` and `E10`** are the identity checks, and each compares two independent routes. The
  previous stage's review found the first draft's versions could only pass.
- **`E36`** keeps the full run's prompts byte-identical while the evaluation prompt changes.
- **`E34`'s always-refusing control** keeps a harness that refuses everything from looking good.

## Checks deliberately NOT in this unit

- The **start-time refusal** of an existing scoring record, the header's `question_text`, and the
  output directory: U9 opens the run and names the paths.
- **Matching `C14.run_record_identifier` against the scoring record, and `iteration_count` against
  the iterations present**: U8 (`Q10`).
- **Correctness of the canonical answer**: U8's `VC-1` diff on the full run (`Q4`), rendered by U9
  only when the worlds match (`Q6`).

## What must never be in this unit's checks

- A test that passes because the scoring run is not executed: every check in groups B–E runs the
  entry point.
- A live model call in the default selection.
- An assertion about the score of the live run.

## What other units must change

| Unit | Change | Where decided |
|---|---|---|
| U6 `harnesses` | The five changes of `BR3.10`, made in this unit's code generation (group H) | `BR3.10`, `SD8` |
| U9 `runner` | The nine items owed in `security-requirements.md`, picked up at U9's requirements stage | `security-requirements.md` |
| U8 `verification` | The two identifier and count checks | `Q10`, `BR3.9` |

No change to `pyproject.toml` is needed: `testpaths` already covers `tests/`, and the `live_model`
marker exists.

## Sources

- `./../nfr-design/security-design.md` (`SD1`–`SD8`) and `logical-components.md`.
- `./../nfr-requirements/security-requirements.md` and `tech-stack-decisions.md`.
- `./../functional-design/functional-spec.md` and `rules.md`.
- `<record>/inception/domain-design/components.md`: `RefusalEvaluationSet`.
- `<record>/inception/contract-design/contract-summary.md`: `C6`, `C13`, `C14`.
- `<record>/construction/harnesses/infrastructure-design/cicd-pipeline.md`: U6's checks 44–63 and
  `L1`.
- **Built source read:**
  - `tests/harnesses/test_governed_surface.py`, `test_validation.py`, `test_determinism.py` and
    `test_live.py`: the check markers and the seed-3 live world.
  - `pyproject.toml`: `testpaths`, `addopts`, the `ruff` rule selection.
  - `.gitignore`: the note on `run-record.jsonl`.

## Assumptions & Open Questions

- **`E17` needs a world with at least 45 answerable scripted turns.** It uses U6's small world and
  scripts every turn, so no ground truth is involved.
- **`E36`'s pre-change digests are captured as the first act of code generation**, before
  `governed.py` is touched. If they're captured afterwards, they pin the new prompts rather than the
  old ones, and the check becomes a tautology. The code-generation plan makes this structural: the
  digest capture and its test are the first step, run and passing against the unmodified
  `governed.py` before any obligation step begins. The code summary records that run's output.
