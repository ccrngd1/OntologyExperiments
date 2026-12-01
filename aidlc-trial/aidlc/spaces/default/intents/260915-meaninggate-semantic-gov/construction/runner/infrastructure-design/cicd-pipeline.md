# CI/CD Pipeline — unit `runner`

**This project has no deployment** (`team.md` § Deployment, `Q9`). There is no service, no
environment, no infrastructure-as-code and no continuous integration. So this unit's pipeline is
**the set of checks that must pass before it counts as delivered**, run locally by the default test
command. It also includes **the eight procedures that code generation executes and records, which no
test can express**. That is the same shape as every earlier unit. This stage's directive lists only
`cicd-pipeline` and `traceability` for a `library` unit, so `infrastructure-specification.md` and
`monitoring-design.md` are not produced.

**This unit adds ninety-six checks, `R1`–`R96`, two opt-in live checks, `RL1` and `RL2`, and eight
code-generation procedures, `CG1`–`CG8`.**

- The prefix `R` keeps the checks apart from every earlier unit's numbers. Group L covers the changes
  to other units' test files (`SD1`, and U8's literals). Each existing check changed there keeps its
  own unit's number: U3's check 32, U6's check 61, U8's `V12`, `V20`, `V22`, `V71` and `V82`, and U7's
  `E31`.
- Every default-path check runs in the default `pytest` selection (`testpaths = ["tests"]`, new
  directory `tests/runner/`), with no credentials and no network. Every check except those in
  `tests/runner/test_default_world.py` runs a second time inside U6's check 61 child. That module is
  deselected there (`SD1` step 6, decided `Q10`).
- Exactly two groups run a real, un-stubbed model-free command:
  - the shared default-world fixture (`R70`), once per default pass;
  - the pseudo-terminal pair at 300 claims (`R51`).

  Every other row-level check uses `RunnerDependencies` stubs, planted reports or planted files. That
  is what keeps the budget below.
- **The rule for every gate in this unit.** Its negative control fails when the property is broken, and
  it is fed through the same function as the real subject. A scan's control is planted source text,
  and it is also planted inside a function body and inside an `if TYPE_CHECKING: ... else:` branch
  (`SD9`).
- **CG procedures are not checks.** They run once, at code generation, and are recorded in the code
  summary. No timing assertion and no clean-clone run enters the suite.

`N/C` means negative control. "→ n" means check *n* is this check's negative control.

## The checks this unit contributes

### A. The parser and one stream (`SD3`, `tests/runner/test_command_line.py`)

Every case captures stdout and stderr **separately**. A merged capture would credit stderr text to
stdout.

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| R1 | `--help` goes to stdout and exits 0 | Child `python -B -m meaninggate --help`. Stderr is empty. The text holds the three statuses, "1 outranks 2" and the 80-column assumption. Each is compared with `exit_decision`'s register literal, not with a second copy typed in the test | A planted help text with "1 outranks 2" removed fails the same comparison, naming the phrase | `BR1.8`, `NFR14.1` |
| R2 | Every argument error goes to stdout and exits 1 | Children for `--seed é`, `--color x`, `--nope`, two commands combined, `--claim-count 0`, and the scoring command without `--seed`. Each has empty stderr, ASCII stdout, the usage, the trailer and exit 1. `é` shows as `\u00e9` | → R3 | `BR1.9`, `NFR14.1` |
| R3 | The stream checks can fail | A stock `argparse.ArgumentParser` in a scratch child, given `--seed é`, fails R2's own predicate: it writes stderr, exits 2 and echoes `é`, as measured at NFR requirements | **control for R2** | `NFR14.1` |
| R4 | The parser raises and prints nothing | In-process, with `redirect_stdout` and `redirect_stderr`. `StdoutArgumentParser` raises `ArgumentsRefused` with the measured messages `"argument --seed: invalid int value: 'é'"` and `'unrecognized arguments: --nope'`. Both captured streams are empty | A planted subclass that prints and then raises fails the empty-stream assertion | `D1`, `NFR14.1` |
| R5 | A closed stdout stops the run cleanly | A child whose stdout pipe is closed by the test after the first line. It exits 1, and stderr is empty, with no "Exception ignored" line | A scratch child that writes to a closed pipe without `OutputStream`'s `os.devnull` switch shows "Exception ignored" on stderr, so the probe can see it | `SD3`, `NFR14.1` |
| R6 | No option reaches the claim count on the three default commands | The parser's actions are enumerated. No `dest` equals `claim_count_for_tests`. `--claim-count` on the full, model-free or six-rate command is an argument error. `run_command`'s keyword is keyword-only | A planted parser with a `--claim-count-for-tests` option is flagged | `BR1.3`, `NFR1.1` |

### B. Preflight, the refusal catalogue and credentials (`SD4`, `SD6`, `tests/runner/test_preflight.py`)

Every test of the **real** credential check runs in a child under `tests/runner/_guard.py`'s
environment, which is built from nothing: `PATH=/usr/bin:/bin`, `HOME=<tmp>`, empty
`AWS_CONFIG_FILE` and `AWS_SHARED_CREDENTIALS_FILE`, `AWS_EC2_METADATA_DISABLED=true`, no `AWS_*`
credential, `PYTHONDONTWRITEBYTECODE=1`, and `PYTHONPATH=<guard>:<root>`. Unit tests stub
`RunnerDependencies.credential_check`.

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| R7 | The three settings patterns, by `re.fullmatch` | Refused: `nan`, `1e-1`, `-0.1`, `" 0.7"`, `"0.7 "`, `abc`, `inf`, `""` and `+1`; the region `us east 1`; identifiers holding ESC, three spaces, `a b` or `é`. Accepted: `0.7`, `0` and `1.0`; `us-east-1`, `eu-central-2` and `us-gov-west-1`. AST: `setting_is_valid` is the only caller of the patterns, and it calls `fullmatch` | The accepted values are the controls. `"0.7 "` is the control against a `re.match` regression | `NFR9.4`, `D4` |
| R8 | A missing or malformed identifier refuses before stage 1 | Stubbed runs: the identifier unset, three spaces, or empty gives `model_identifier_not_configured`. A malformed one gives `model_setting_invalid`, naming the variable, with ESC rendered `\x1b`. Each prints after RUN and before `[1/6]`, names `python -m meaninggate --model-free` as a runnable line, and exits 1. Counting stubs show 0 generator calls and 0 transport invocations | A stubbed full run with both settings configured passes the preflight and reaches the generator | `NFR9.3`, `NFR9.4` |
| R9 | No resolvable credential refuses before stage 1 | Stubbed `credential_check` returns "not resolvable" with `ProfileNotFound`. The kind is `credentials_not_found`. The block names the AWS variables, the class name and the model-free command. Exit 1, and 0 generator calls | R8's configured control, which resolves | `NFR9.3` |
| R10 | The real check resolves nothing under the guard | Guarded child calling U6's `resolve_credential_source("us-east-1")`: "not resolvable", and the guard's report records no `connect` | Sentinel `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` give `env`, with no `connect` recorded (measured at NFR design) | `NFR8.3` |
| R11 | The metadata setting is what keeps R10's report empty | The same guarded child with `AWS_EC2_METADATA_DISABLED` removed records at least one `connect` to `169.254.169.254`, although botocore swallows the refusal and returns `None` (measured: 2 attempts) | **control for R10**. It shows the recorder sees a swallowed attempt, which a raise-only guard would not | `NFR8.3`, `NFR8.1` |
| R12 | The model-free and six-rate commands read no `MEANINGGATE_*` setting | Stubbed runs of both, with `MEANINGGATE_MODEL_TEMPERATURE=nan` in the injected environment mapping, exit 0. The mapping records its reads, and no `MEANINGGATE_` key was read. `credential_check` is called 0 times | A stubbed full run with the same mapping refuses with `model_setting_invalid`, so the value would have been read | `NFR8.2` |
| R13 | A pre-claim refusal writes nothing | Children in an empty `tmp_path` working directory, whose recursive listing is identical before and after. The cases are every argument error in R2; `model_identifier_not_configured`; `model_setting_invalid`; `credentials_not_found`; `seed_binds_no_governed_term`; and `run_directory_exists`, `scoring_record_exists` and `scoring_results_exist` at their read-only P8 pre-checks. `warehouse_file_exists` is R17's, because it fires after the claims | A stubbed model-free run in the same kind of directory creates the output root, so the listing is shown to move | `NFR9.5` |
| R14 | The catalogue is closed at nine kinds | `RefusalKind` has exactly the nine members of `SD4`. Each has a message builder. Each is raised by at least one test in `tests/runner/`, found by searching the test sources for its name. The two credential kinds carry the model-free command | A planted tenth member, with no raising test, is reported by name | `SD4`, `NFR9.3` |

### C. Files: claim before work, check before claim, never overwrite (`SD5`, `tests/runner/test_output_files.py`)

The clock is injected, so the invocation identifier `run-<UTC basic>-s<seed>` is known in advance.
Without that, a pre-created file could never be proved to sit at the claimed path.

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| R15 | Nothing under the output root is overwritten | Three stubbed cases, each with a counting stub transport showing 0 invocations, and the existing bytes and `st_mtime_ns` unchanged: an existing scoring record; an existing results file with no record, where the listing also shows no record was created; an existing run directory | A fourth case, with neither file present, proceeds and creates both files | `NFR4.5`, `BR12.5` |
| R16 | A results file that appears after the record claim is refused | A stub stage creates the results file between S1' and the re-check. The kind is `scoring_results_exist`. The empty record this invocation claimed stays in place, and the refusal names it. The transport shows 0 invocations. Nothing is deleted | The same run with no file appearing proceeds to S2 | `NFR4.5`, `D3` |
| R17 | **R-1.** `warehouse_file_exists` fires after the claims, and what the claims left is exact | A pre-existing file at the claimed `meaninggate-warehouse/<id>.duckdb`. **Scoring command:** exit 1, `could_not_start`, kind `warehouse_file_exists`; the warehouse's bytes are unchanged; 0 transport invocations; no results file. **The record this invocation claimed at S1' is asserted to exist, to be 0 bytes (claimed, and no header, because the header is appended at S3), and to be named on stdout.** In S2's diagram that is `CREATED_EMPTY`, and later runs treat it exactly as `ABANDONED`: a second scoring invocation, with a later clock, is refused as `scoring_record_exists` with 0 invocations, and the zero-byte record is unchanged. U9 never removes it. **Full and model-free runs:** the listing afterwards holds exactly the run directory and its manifest, and both are named on stdout | The same runs with no pre-existing warehouse file pass S2 | `NFR9.9`, `NFR4.2`, `NFR9.5` |
| R18 | The warehouse never outlives its invocation | A stub stage raising a typed error leaves neither the file nor its `.wal`. So does a child whose stub stage sends `SIGINT` to its own process, which exits 1. A normal stubbed run leaves nothing under `meaninggate-warehouse/` for its identifier | A copy of `claimed_warehouse` with the `finally` removed, run through the same assertion, leaves the file. So the assertion can fail | `NFR9.9` |
| R19 | Output stays visible to git, and the warehouse stays ignored | `D7`: a scratch repository under `tmp_path` holding a byte copy of `.gitignore`, with `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_CONFIG_NOSYSTEM=1`. `git --no-optional-locks check-ignore --no-index` reports each output path visible, and the warehouse and `.wal` ignored. It skips naming `git` when git is absent | The warehouse result is the control. It shows the probe detects ignoring | `NFR12.1`, `BR12.2` |
| R20 | The only deletion is the claimed warehouse (added at this stage) | AST over `meaninggate/runner/**`: every `unlink`, `rmdir`, `os.remove`, `os.unlink` and `shutil.rmtree` call lies inside `claimed_warehouse`, on the claimed path or its `.wal` | A planted `path.unlink()` in a scratch module is flagged. So is a planted `shutil.rmtree(root)` | `BR12.5`, `NFR9.9` |

### D. Composition and the exit status (`SD2`, `test_sequencing.py`, `test_exit_register.py`, `test_composition.py`)

Stubbed full runs share one module-scoped 300-claim world. The composer's inputs are planted reports
and planted observations.

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| R21 | The three answers reach the request unmodified and in order | A stub harness returns three answers with distinct sentinel prose. Each `request.governed_answers[i] is` the stub's object. GOVERNED shows answer 1's sentinel and neither of the others | Swapping the stub's order swaps what GOVERNED shows. So the choice is by position, and the assertion can fail | `NFR2.1`, `BR2.10` |
| R22 | The request's fields are the run's own | A stub verifier records the request. `manifest_path`, the cohort and policy identifiers, `gate_fixture_seed` and the two scoring paths are each compared with the objects the stubbed stages returned, at seed 7 and at seed 11 | The seed-11 run's identifiers differ from seed 7's, so a literal would fail one of the two | `NFR3.1`, `BR2.10` |
| R23 | The completion is appended before verification, and counted from return values | The stub verifier reads the record with U2's store when it is called. The completion is present, with `iteration_count` 23 from stub harnesses | One extra iteration line planted in the file, between the harness return and the completion, leaves `iteration_count` at 23. So the count did not come from the file | `NFR4.3`, `BR2.8` |
| R24 | Binding happens before any write | A stub binding that raises `GovernedTermUnavailable` gives `seed_binds_no_governed_term`: exit 1, and no run directory and no manifest. For the scoring command, no record is claimed | A binding stub that succeeds reaches S1' and writes the manifest | `SD2`, `NFR9.5` |
| R25 | The exit register, one planted report per reason | A `FAIL` row gives 1. `not_demonstrated` with no `FAIL` gives 2. Both give 1. All `PASS`, `REPORTED` or `SKIPPED` give 0. A model-free report gives 0. A start-up refusal gives 1, and so does an argument error. The six-rate command gives 1 for `SpreadReading.position == "outside"` and 0 for `"within"`. The scoring command gives 0 whatever the scores. Each trailer names its reason | Each case's neighbour is its control: removing the one planted input that should move the status moves it back | `BR15.3`, `BR10.1`, `NFR5.1`, `NFR7.1`, `NFR2.2` |
| R26 | The report-shape, tally and class-sum refusals. **The tally cross-check is a drift guard, not independent evidence (R-2)** | Planted report views, each giving `VerificationReportRefused`, exit 1 and `could_not_complete`: a `failed_count` that disagrees with the `FAIL` rows (`BR8.3`); a model-free report with a distribution, and a full report without one (`BR8.4`); class counts that do not sum to `error_outcome_count` (`BR6.5`). **The `BR8.3` row is labelled a drift guard in the test's name and docstring.** It cannot fail against U8's built report, because U8 defines `failed_count` as that tally, so the only report that can trip it is a planted one. It shows that the guard runs, not that U8's count is right. That is `V64`'s job | A consistent planted report passes all three | `BR8.3`, `BR8.4`, `BR6.5` |
| R27 | The verdict cells come from rows found by `check_identifier` | The claim-set row `FAIL`, with all else `PASS`: "no - see VERIFICATION", and exit 1. The same row `PASS`: "yes - " plus its observed text. `SKIPPED`: "not checked - " plus its reason. The same for the verifiable cell and GOVERNED's inline lines | A planted report whose rows are reordered renders the same cells, so the rows are found by identifier and not by position | `NFR2.2`, `BR5.5`, `BR7.5` |
| R28 | The exit-2 note states `C15`'s expectation | A planted `not_demonstrated` report carries expected values 7 and 9.5, which are not `NFR7`'s. The note states 7 and 9.5, and the exit is 2 | The same report with `demonstrated` exits 0 and prints no note | `NFR7.1`, `BR8.5` |
| R29 | The canonical correctness line needs matching worlds | Four planted cases: equal seed and claim count, where the verdict token shows; seed differs, where the line is suppressed and both worlds are named; claim count differs, suppressed; model-free, where the line says the answer was not generated | The matching case is the control for the three suppressions | `NFR3.2`, `BR8.7` |
| R30 | A fixture identifier is never rendered | U7's committed `tests/refusal_evaluation/fixtures/refusal-evaluation-results.json` (`fixture-refusal-evaluation-0001`) is copied to the output-root path. Stdout holds no `fixture-` string, no entry content, and the guard line | A planted valid file with a `run-` identifier renders its counts, so the guard discriminates | `NFR4.4`, `BR8.8` |
| R31 | The reference block prints every field | A stub answer with three entries carrying twelve distinct sentinel values. Each value appears, and so does the policy note | A rendering with one field dropped fails the same check | `NFR4.1`, `BR7.3` |
| R32 | An undefined record renders in words | "undefined (no eligible population)" appears. No `0.0%` appears. A spy on `present` records 0 calls for that record | A defined record renders its rate through one `present` call | `NFR5.2`, `BR5.7` |
| R33 | The one ungoverned run shown is chosen by position | Iteration 1 an error and iteration 2 answered: run 2 is shown, labelled as not the result. With every iteration an error, no run is shown, and the section says so | Swapping the texts of iterations 2 and 3 leaves run 2 shown. The choice does not read content | `NFR7.2`, `BR6.2` |
| R34 | Figures print as presented | A planted observation holding U8's exact `18.3` renders `18.3`, never `18.299999999999997`. Every rate cell's text equals U6's `present()` of the same record | A cell built with `f"{x:.1f}"` from a float differs on a planted value where rounding and presentation disagree | `SD2`, `NFR5.1` |
| R35 | Every `C15` field has its line | `dataclasses.fields` of the distribution observation and of the report are enumerated. Each field is either in `SD2`'s field-to-line table, and a sentinel value placed in it appears in stdout, or it is one of the three with no line of U9's own (`distinct_authored_query_count`, `same_query_different_answer_count`, `observation_identifier`) | A planted extra field on a scratch dataclass is reported as unmapped | `SD2`, `BR6.4` |
| R36 | The header's call count is read from U6 | In-process, patching `UNGOVERNED_ITERATION_COUNT` to 21 makes the header state 24 | The unpatched header states 23. The patch is what moves it | `NFR6.1`, `BR2.7` |
| R37 | The scoring header describes the evaluation set | The header's `question_text` equals `evaluation_set_identifier()`, and `expected_model_call_count` equals `len(EVALUATION_SET)` (49, measured) | A planted header with one question fewer is refused by the same comparison | `BR15.5`, `BR3.5` |
| R38 | Without model access there is no fallback | A full run with no model access, in a directory that holds an earlier run's record, exits 1 and prints no UNGOVERNED or GOVERNED content | The same directory with stubbed model access completes, and the earlier record is untouched | `NFR6.4`, `BR2.14` |

### E. Failure paths (`SD6`, `tests/runner/test_failure_paths.py`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| R39 | A typed stage error stops the run | Parametrised over `stops.typed_stage_errors()` itself, so a class added to `BR2.9` is covered. Each is raised by a stub stage. The stub verifier is called 0 times, there is no completion line, the ErrorBlock and trailer print, and the exit is 1 | A stub stage that raises nothing reaches the verifier exactly once, so the count can move | `NFR3.3`, `BR2.9` |
| R40 | Access denied and model-not-enabled fail closed and fast | A stub transport raises `ModelAccessDenied`, and separately `ModelNotEnabled`, on the first call, each carrying `PROVIDER-TEXT-SENTINEL`. Each shows 1 invocation and no sleep recorded, the model and region on stdout, the sentinel in no stream and no file, exit 1, and no completion line | A successful stub completes | `NFR6.3`, `NFR12.3` |
| R41 | A throttle is visible and bounded | Iteration 5 throttled once: "retry 1", `retry_attempts` 1, a header of 23, and 20 iterations. Throttled three times: "error: throttled" and "retry 2", 20 iterations, and one error outcome in `C15` | With no throttle, no "retry" appears anywhere | `NFR6.2`, `BR3.3` |
| R42 | The last-resort handler never continues | A stub stage raises an unlisted `RuntimeError`. The traceback prints through `render_untrusted`, then an ErrorBlock and the trailer. The exit is 1, and the next stage's stub is called 0 times. A `GovernedAnswerRejected` prints its check, its detail and its prose through `render_untrusted`, under `BR10.5`'s label, and none of that is in the record | A stub stage that returns normally reaches the next stage | `NFR3.3`, `BR10.2`, `BR10.5` |

### F. Progress (`SD7`, `tests/runner/test_progress.py`)

Every exact line count runs on the piped path. A count taken on the pseudo-terminal would count
rewrites.

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| R43 | A stage start is flushed before its work | Child: a stub load stage blocks on a pipe until the test has read `[2/6]`'s start line from stdout, with a 10 s read timeout. Stderr is empty | A reporter copy that writes without flushing makes the same read time out. So an unflushed line fails | `NFR15.1`, `BR4.1` |
| R44 | An iteration line is written before its first model call | A stub transport blocks until the test has read "run k of 20". A fatal stub on iteration 3 shows "error: access_denied" for run 3, and then `ERROR:` | The same stub without the callback shows no "run 3 of 20" before `ERROR:` | `NFR15.3`, `BR4.3` |
| R45 | The scoring run prints one line per question | A stub harness. Exactly 49 per-question lines on stdout, each "[4/4] Scoring, question k of 49", then its outcome. Stderr is empty. No "run k of 3" line appears. A throttled harness event annotates the open line with "retry n" | The same scoring path driven without the callback, as a test-only call, gives 0 lines. That is what W4 step 7 as written would have produced | `NFR15.2`, `BR11.4` |
| R46 | Append mode gives one line per iteration, and a retry never advances the counter | Piped stubbed run: 20 ungoverned lines and 3 governed lines, each exactly one line. The iteration throttled once keeps its ordinal | A planted event stream that advances the ordinal on a retry gives 21 lines, and the same count fails | `BR4.3`, `NFR6.2` |

### G. Untrusted text and output portability (`SD8`, `test_composition.py`, `test_terminal_path.py`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| R47 | Control characters never reach the terminal | Stub prose carrying ESC `[2J` and U+009B. Stdout shows `\x1b[2J` and `\u009b`. No 0x1B byte appears except inside `BR13.4`'s allowed spans | A scratch rendering that bypasses `render_untrusted` is caught by the same byte scan | `NFR12.4`, `BR13.1` |
| R48 | Non-ASCII model prose is rendered, not fatal | An em dash, `≈` and `×` in GOVERNED, in the shown UNGOVERNED run, and in the `BR10.5` diagnostic. The run completes, and stdout shows `\u2014`, `\u2248` and `\u00d7` | Project-authored `é` through `assert_ascii` still raises | `NFR14.2` |
| R49 | Colour is on tokens and rules only | An SGR scan over a colour-on capture: every `\x1b[...m` span wraps exactly a token or a section rule, and resets after it | A planted coloured detail line is flagged | `NFR14.3`, `BR13.4` |
| R50 | Every capture is ASCII, at most 80 columns, and stderr is empty | Applied to every capture in the suite: the default-world fixture, the six-rate child, every stubbed full run, `--help`, every argument error and every refusal. Content wraps at 76, detail lines at indent 14. A token longer than the room left runs to 80 at most | A planted 81-column line, and a planted `é`, are each flagged | `NFR14.1`, `BR13.2` |
| R51 | Both output paths, at 300 claims (decided `Q3`) | Two children, **started concurrently**. One is under `pty.openpty()`, with stdout on the replica side and stderr on a pipe. The other is piped. Both run `python -B -c` calling `run_command(["--model-free"], claim_count_for_tests=300)`, under the guard, in their own `tmp_path`. `TERM` and `NO_COLOR` are set per case. With SGR spans and `\r` rewrites stripped, the terminal output equals the piped output byte for byte. On both paths: the seven headings in order, ASCII, at most 80 columns, and `BR13.5`'s three accessibility properties. Inline mode rewrites the in-flight line, and finished lines stay | Changing one byte of the stripped terminal output makes the comparison fail. The unstripped terminal output differs from the piped output, so the strip is doing work | `BR15.2`, `BR13.5`, `NFR14.3`, `NFR9.8` |
| R52 | With colour off, no SGR byte appears at all | Stubbed runs: pipe; `NO_COLOR` on a terminal; `TERM=dumb`; `--color never`. None holds `\x1b[` | `--color always` on a pipe holds SGR spans | `NFR14.3`, `C1` |

### H. Structural confinement (`SD9`, `tests/runner/test_structure.py`)

`tests/runner/_scan.py` reuses U8's `tests/verification/_static_scan.py` (`iter_modules`,
`runtime_imports`, `sql_sites`, `broad_handlers`, `file_writes`, and the `TYPE_CHECKING` rule). There
is no second walker. The scope is `meaninggate/runner/**`, `meaninggate/__main__.py` and
`meaninggate/six_definitions.py`. Every control is planted three times: at module level, in a function
body, and in an `if TYPE_CHECKING: ... else:` branch.

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| R53 | No file read | Flags: `open` in a read mode; `read_text`; `read_bytes`; an attribute call named `read`; `glob`, `iterdir`, `listdir`, `scandir` and `walk`; imports of `pickle`, `shelve`, `marshal` and `dbm`; `functools.cache` and `lru_cache` | `store.read()`, and `Path("meaninggate-output/runs").iterdir()` | `NFR6.4` |
| R54 | No SQL, and no runtime driver import | U8's `sql_sites` finds none, and there is no runtime `import duckdb` | A planted `c.execute(q)` | `BR2.12` |
| R55 | One client constructor | No `ModelClient(`, `BedrockConverseTransport(` or `boto3` name. `build_model_client` is the only route | A planted `ModelClient(cfg)` | `BR2.3`, `BR15.4` |
| R56 | Exactly one broad handler, in `entry.py` | U8's `broad_handlers` gives exactly one hit, in `meaninggate/runner/entry.py` | A planted second handler in a scratch module makes it two | `NFR3.3`, `BR10.2` |
| R57 | No computed statistic | No `max`, `min`, `sum` or `statistics.*`, and no `/` or `//` applied to `.numerator`, `.denominator`, `.value` or a `C15` statistic field | `max(r.numerator for r in records)` | `NFR5.1`, `BR6.7` |
| R58 | No count literal | Integer constants 23, 20 and 3 in a count role: the keywords `expected_model_call_count`, `iteration_count` or `run_count`, or an arithmetic operand. Also no `claim_count=` integer literal | `expected_model_call_count=23` | `NFR6.1`, `NFR1.1` |
| R59 | No bound-term literal | No string constant equal to seed 7's bound cohort or policy identifier, taken from `bind_governed_terms` on a seed-7 world at test time | A planted `"NC0002"` | `NFR3.1` |
| R60 | The composer imports only the vocabulary and itself | Every import under `composer/` is `meaninggate.foundations.output_vocabulary` or `meaninggate.runner.composer.*` | `from meaninggate.harnesses import present` | `BR2.11` |
| R61 | One neutraliser | No call to `neutralise`, `.encode("ascii"` or `unicodedata` in the runner | `text.encode("ascii", "replace")` | `SD8`, `BR13.1` |
| R62 | Every import has a known origin | Over the runner scope **and `tests/runner/**`**: the standard library, `meaninggate`, `pytest`, or a distribution named in `requirements.txt` | A planted `import requests` | `NFR11.1` |
| R63 | Importing the entry points has no side effect | A fresh `-B` interpreter imports `meaninggate.runner`, `meaninggate.six_definitions` and `meaninggate.__main__`, with sockets, `ModelClient` construction and `time.time` patched to raise, in an empty `tmp_path`. No file appears, and nothing raised | A scratch module that calls `main()` at import is caught | `NFR13.3`, `BR2.13` |
| R64 | `__main__.py` holds only its call | AST: beyond imports, its only statement is `if __name__ == "__main__": raise SystemExit(main())`. `six_definitions.py` has the same shape | A planted second statement is flagged | `NFR13.3` |
| R65 | The model-free paths never import the transport | The guard's `atexit` report, after R70's model-free run and R72's six-rate run: `boto3` and `meaninggate.harnesses.transport` are absent from `sys.modules`. After the six-rate run, `meaninggate.ontology.gate` and `meaninggate.verification.verifier` are absent too | A scratch child that imports `meaninggate.harnesses.transport` reports it present | `NFR8.2`, `SD4` |
| R66 | The lazy public surface | `meaninggate/runner/__init__.py` and `composer/__init__.py`: the literal `__all__` equals the export mapping's keys, and a fresh interpreter importing the package has no submodule in `sys.modules` | A planted eager `from .entry import main` is detected | `SD9` |

### I. Persisted files (`SD10`, `tests/runner/test_persisted_files.py`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| R67 | No persisted JSON float | Every file under the output root after R70's run and after a stubbed full run is parsed with `json.loads(..., parse_float=<raise>)`: each line of each `.jsonl`, and each `.json` whole. `ModelAccessSettings` refuses a non-`str` temperature at construction | A planted file holding `0.7` is rejected. `"0.7"` and `"4.2"`, which are strings, pass | `NFR1.3`, `D6` |
| R68 | Every written file is named on stdout | After R70's run and after a stubbed full run, every path under the output root appears in stdout | A planted extra file in the run directory is reported as unnamed | `NFR4.2`, `BR12.3` |
| R69 | No credential or environment value leaks | A stubbed full run and a preflight refusal, each with sentinel `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` and `AWS_SESSION_TOKEN`. No sentinel appears in stdout, stderr or any file under the output root | A scratch file with one sentinel planted is found by the same scanner | `NFR12.2` |

### J. The default world and test-run independence (`SD11`, `test_default_world.py`, `test_structure.py`)

**`tests/runner/test_default_world.py` holds every check that needs the default 20,000-claim world,
and nothing else.** Check 61's child deselects it by path (R87), so it runs once per default pass.

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| R70 | The model-free command, end to end, on the default world | A module-scoped fixture runs `python -B -m meaninggate --model-free` once, under the guard, at seed 7, in its own `tmp_path`. It asserts exit 0; the seven headings in order; U8's shape row evaluated, not `SKIPPED`; and an empty guard report | U8's `V51`: the same row is `SKIPPED` at 300 claims, naming 20,000. R73 is the guard's control | `BR15.1`, `NFR8.1` |
| R71 | The run's manifest is U3's own bytes | The fixture's manifest equals, byte for byte, `serialize()` of a fresh `generate(GenerationRequest(7, None))` in a separate `-B` interpreter | Seed 8's manifest differs | `NFR1.1` |
| R72 | The six-rate command prints nothing run-specific, and fits one screen | `python -B -m meaninggate.six_definitions` runs once, as a child. Its SIX DEFINITIONS block equals the fixture's block byte for byte. A scan finds no ISO 8601 timestamp, no `run-` identifier, and neither `meaninggate-output` nor `meaninggate-warehouse`. The output fits 24 lines of 80 columns | A planted line carrying `run-20260928T000000Z-s7` is flagged | `NFR1.2`, `BR9.6`, `NFR9.6` |
| R73 | The guard records what it refuses | Scratch children under the guard: one connects a socket inside `try: ... except OSError: pass`, and one constructs a `ModelClient`. Each is recorded in the report | **control for R70's empty report** | `NFR8.1` |
| R74 | Check 61's child deselects exactly the default-world module | `pytest --collect-only -q tests/runner` with the `--deselect` arguments built from U6's `CHECK_61_DESELECTED`: `test_default_world.py`'s node IDs are absent, and every other `tests/runner` node is present | The same collection without those arguments lists the module | `NFR9.8`, `BR15.1` |
| R75 | No U9 test makes an unmarked live call | Collect `tests/runner` by default and with `-m live_model`. Every test that constructs a real client (`RL1`, `RL2`) is absent from the first and present in the second | The two collections differ, which proves the marker applied | `NFR8.4`, `BR15.7` |
| R76 | Every child is cache-free and isolated by directory | AST over `tests/runner/**`: every Python child has `-B`; every pytest child has `-p no:cacheprovider` and `--basetemp` under `tmp_path`; every child's `cwd` is a `tmp_path` value, never the repository root; every guarded child's environment comes from `_guard.py` | A planted argument list without `-B`, and a planted `cwd=REPO_ROOT`, are each flagged | `NFR13.1`, `NFR13.2` |

### K. The README (`SD12`, `SD7`, `BR14`, `tests/runner/test_readme.py`)

Each control is a planted copy of the README with one clause broken. Today's README is one such copy.

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| R77 | The install line admits the floor | The install block contains "3.11 or newer" and `python3 -m venv .venv`, and does not name `python3.12` as its only interpreter | Today's README, which carries `python3.12 -m venv .venv` at line 29, is rejected | `NFR9.2`, `BR14.3` |
| R78 | No figure predating U9's tests survives | Neither `663 s`, "about 11 minutes", nor `1,315.5 s` appears | A planted copy holding "about 11 minutes" is rejected | `NFR9.7`, `BR14.5` |
| R79 | The header's range is stated from its literal | The README states `EXPECTED_DURATION_MINUTES`' figures, read from `runner/demonstration_run.py` by name, and labels the model-call allowance unmeasured | A planted copy with a different range is rejected | `NFR9.7`, `BR3.2` |
| R80 | The long silences are stated from the constants | The README's "what it costs to run" section states the load, the gate and the six-rate command's silence, and the per-iteration bound. The bound's numbers are compared by name with U2's `MAX_ATTEMPTS` (3), U6's `TURN_CEILING` (8), and `botocore.config.Config()`'s connect and read timeouts (60 s each) | A planted mismatched figure is rejected | `NFR15.4` |
| R81 | The README's other clauses | Each clause is its own assertion: the model-free run is the first run instruction and the six-rate command the second (`BR14.2`); the prerequisites name the variables `model_settings` reads (`BR14.3`); "provisional" (`BR14.4`); the three test commands, with seeds 1729 and 90210 (`BR14.5`); the exit statuses, matching R1's literal (`BR14.6`); the 80-column assumption, the output root, and the statement that its files are not ignored (`BR14.6`); the four limits, as the same sentences the output uses (`BR14.7`); and neither "Bolt 1 of 10" nor "frozen until Bolt 2" (`BR14.1`) | Today's README fails several clauses, and each is named | `BR14.1`–`BR14.7` |

### L. Changes to other units' checks (`SD1`, `BR16.2`, decided `Q12`)

Each existing check changed here keeps its own unit's number. **The protocol for every step:**

1. Write the step's failing-first test, and run it alone. It must fail, for the reason stated.
2. Make the change at its one site.
3. Run the failing-first test again, and see it pass.
4. Run the "green after" suites. Only then does the next step start.

Every run in these steps uses `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p
no:cacheprovider`. The failing run and the green run are both recorded in the code summary (`CG1`). No
runner module exists until step 12 is green.

**Two bookkeeping rules.** Missing either one makes the "green after" run fail, so both are part of the
step:

- A new top-level test in `tests/verification/test_*.py` needs a line in
  `tests/verification/test_node_ids.txt`, labelled with this unit's check number, for U8's `V82`. It
  also needs a register entry in `negative_control_register.py`, for U8's `V71`. That entry names a
  cheap control that `V74`'s child can run.
- A new test in `tests/refusal_evaluation/` needs a line in its `test_node_ids.txt`, for U7's `E31`.

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| R82 | **Step 1, U8:** `read_spread` and `SpreadReading`, plus the reader exports | Failing first: `tests/verification/test_shape.py::test_the_spread_reading_is_exported_and_agrees_with_the_shape_row` (new). Planted records inside and outside the band give a `position` equal to the shape row's detail word, and the same ratio text. It fails with `ImportError`. Green after: `tests/verification/` | The outside-band records are the control for the within-band ones | `NFR5.1`, `BR16.2` |
| R83 | **Step 2, U8:** per-expectation counts, on a clean row only | Failing first: a new test in `tests/verification/test_results.py`. A planted valid file with known splits shows "answer-expecting: m met, n not met, of k" and the refuse-expecting line, and flipping one verdict moves them. It fails because the lines are absent. Green after: `tests/verification/` | A `fixture-` file, which is `FAIL`, shows neither line (`BR8.6`) | `BR8.6`, `BR16.2` |
| R84 | **Step 3, U8:** `C15` amendment 5 | Failing first: a new test in `tests/verification/test_distribution.py`. Each invariant breach is refused at construction. Answered iterations stating `$2.1M`, `$3.4M` and nothing give a count of 2 and the minor-unit bounds. The class counts sum to `error_outcome_count`. It fails with `TypeError`. Green after: `tests/verification/` | Each breach case is a control for the construction that succeeds | `BR16.2`, `BR6.5` |
| R85 | **Step 4, U6:** `resolve_credential_source` | Failing first: a new test in `tests/harnesses/test_transport.py`, run in a child under `SD6`'s environment. It gives "unresolvable" with no `connect` recorded, `env` with sentinel keys, and `ProfileNotFound` for a missing `AWS_PROFILE`. It fails with `ImportError`. AST: the `except` names `BotoCoreError` and nothing broader. Green after: `tests/harnesses/` (check 61 included), `tests/refusal_evaluation/`, `tests/verification/` | The sentinel-key case is the control for "unresolvable" | `NFR8.3`, `BR16.2` |
| R86 | **Step 5, U6:** `harnesses/progress.py` and both callbacks. **U8's `V12` (`44 + 14`, `test_structure.py:112`) and `V20` (`58`, `test_structure.py:312`) literals both become 59 in this step** | Failing first: new tests in `tests/harnesses/test_measurement.py` and `test_governed_surface.py`, using a stub transport that records the events seen at call time. Each started event precedes its iteration's first `invoke`. A throttled-once iteration finishes with `retry_attempts` 1. A fatal error on iteration 3 is reported before `UngovernedRunAbandoned` propagates. A `V1` rejection is reported before `GovernedAnswerRejected`. These fail with `TypeError`. Green after: `tests/harnesses/`, `tests/refusal_evaluation/`, `tests/verification/` | With no callback there are no events | `NFR15.3`, `NFR13.4`, `BR16.2` |
| R87 | **Step 6, U6 check 61:** `CHECK_61_DESELECTED` | A module literal in `tests/harnesses/test_determinism.py` holds `CHECK_61`, `CHECK_62` and `tests/runner/test_default_world.py`. Each becomes a `--deselect` in check 61's child arguments, which today name `CHECK_61` and `CHECK_62` directly (lines 404–407). Failing first: a new static test that the literal holds the U9 path. This lands before the module exists, because pytest 9.1.1 returns 0 for a `--deselect` of an absent path (measured at NFR design). Green after: `tests/harnesses/` | R74 is the collection-level control, once the module exists | `NFR9.8`, `BR16.2` |
| R88 | **Step 7, U7:** `progress_callback` on `score_evaluation_set` | Failing first: a new test in `tests/refusal_evaluation/test_scoring.py`, with a stub `GovernedAnswering`: exactly 49 started and 49 finished events, in order, each started before that question's `answer` call. It fails with `TypeError`. The U7 node-ID line is added (`E31`). Green after: `tests/refusal_evaluation/`, `tests/verification/` | Without the callback there are no events | `NFR15.2`, `BR16.2` |
| R89 | **Step 8, U2:** the `\uXXXX` neutraliser | Failing first: a new test in `tests/foundations/test_output_vocabulary.py`. `render_untrusted("23.1% — ok ≈ 3×")` gives `23.1% \u2014 ok \u2248 3\u00d7`, and U+009B gives `\u009b`. It fails with `ValueError`. Measured: no existing test asserts that `render_untrusted` raises on non-ASCII. Green after: **the whole default selection**, because every unit imports `foundations` | `test_assert_ascii_rejects_a_non_ascii_character`, unchanged, still raises on `é` | `NFR14.2`, `BR16.2` |
| R90 | **Step 9, U2:** `progress_mode` and `TERM=dumb` | Failing first: an extension of `test_terminal_capability_resolves_four_contexts` with four cases: a terminal with `TERM=dumb` appends; a pipe with `inline` rewrites; `NO_COLOR` on a terminal turns colour off and still rewrites; a pipe with auto appends. It fails with `TypeError`. Green after: the whole default selection | The existing four contexts are unchanged | `C1`, `BR16.2` |
| R91 | **Step 10, U2:** the three renderers, in three sub-steps | `render_comparison_table`, then `render_histogram`, then `render_summary_statistics`. Each sub-step has its own failing-first test, with exact expected lines from the `mockups.md` § 5 and § 6 fixtures, every line at most 80, and a long cell whose every word survives. The built `[:value_width]` truncation fails the last. U2's existing renderer tests (`test_every_comparison_table_line_fits_eighty_columns`, the two histogram tests, and the summary-line test) are updated in the same sub-step. Measured: only U2's own tests call the three. Green after: `tests/foundations/` | The long-cell case is the control against truncation | `BR16.2`, `BR5.6`, `BR6.3` |
| R92 | **Step 11, U3:** the batched load, and **U3's check 32 amended in the same change** | Failing first: `tests/synthetic_data/test_warehouse.py::test_the_load_uses_two_fixed_statements_and_loads_what_one_row_statements_load` (new). It asserts `_INSERT_STATEMENTS == (_BATCH_INSERT, _ROW_INSERT)` and a placeholder count of `LOAD_BATCH_ROWS * 17`. A world of more than 1,000 rows, and not a multiple of 1,000, gives an `ORDER BY ALL` digest equal to that of the same rows loaded by `executemany(_ROW_INSERT, rows)` into a scratch file, which is the independent route. It fails with `AttributeError`. Check 32, `test_the_load_path_binds_every_value`, permits a `Name` as SQL only as the `for` target over `_INSERT_STATEMENTS`. Green after: every suite except `tests/foundations/`. U8's `V26` literal is unchanged (5 and 4, measured) | Check 32 as built fails the prototype with `line 269: SQL built by Name` (measured), which is why it is amended | `NFR10.1`, `BR16.2` |
| R93 | **Step 12, U1:** the two pins, the header, and the installed-set check | `importlib_metadata==9.0.1` and `zipp==4.1.0` are added. The header says the lock is regenerated on 3.11 and 3.12. `installed_set_differences` and `test_installed_distributions_equal_the_pins` are added. Failing first: in the clean-clone 3.11.15 venv, before the pins, it fails naming both. In the 3.12 venv it names both as "not installed" until `pip install -r requirements.txt` is re-run. Green after: `tests/test_packaging.py` on both interpreters, then the whole default selection on 3.12.13. `test_requirements_is_fully_pinned` passes at 29 lines | The planted extra distribution is named by the comparison function | `NFR11.2`, `BR16.2` |
| R94 | **With the runner, U8's literals** | `V12` and `V20` take the module count measured from disk after the runner lands: 59 plus the runner's modules, 92 if the 33 of `logical-components.md` land as planned. `V22`'s closure literal is re-measured if it moves. `V20`'s reverse half, "every direct importer of the ungoverned harness lies in `meaninggate/runner/`", stops being vacuous | Each literal fails before its update, which is its own control (`NFR13.4`) | `NFR13.4`, `BR15.6` |
| R95 | **With the runner, U8's register** | A register entry for each new exception class under `meaninggate/**`: `ArgumentsRefused`, `StartRefused`, `VerificationReportRefused`, and any other the tree holds. The universe goes from 47 (reproduced here by AST) to at least 50. Each entry is a gate with a cheap control in `tests/runner/`, or `not_a_gate` with a reason. No control sits behind R70's fixture, and none is in `SUITE_SPAWNING_NODE_IDS` | U8's `V71` fails on an unclassified class, naming it | `NFR13.4`, `BR15.6` |
| R96 | Every earlier unit stays green | After step 12 and again with the runner: the whole default selection passes. That includes check 61 (its child now runs `tests/runner/` minus the default-world module), `V74`'s register child, `V82`'s and `E31`'s node-ID lists, and `test_requirements_is_fully_pinned` at 29 pins | Each step's failing-first run is its one-time evidence, recorded in `CG1` | `BR16.2`, `NFR11.2` |

### M. Opt-in, never part of "delivered"

| # | Check | How | Discharges |
|---|---|---|---|
| RL1 | A live full run | Marked `live_model`. It runs `python -m meaninggate` in `tmp_path` with the caller's real `MEANINGGATE_*` settings and credentials. It asserts: the header states 23; the record ends with a completion whose `iteration_count` is 23; the seven headings; empty stderr; exit 0 or 2. **It asserts nothing about the ungoverned distribution or the thesis outcome.** Those are measurements, reported and not triaged | `NFR8.4`, `BR15.7` |
| RL2 | A live scoring run | Marked `live_model`. `--score-refusal-evaluation --seed 7 --claim-count 300` in `tmp_path`. It asserts: exit 0; 49 per-question lines; the results file's `run_record_identifier` equals the scoring record's; no JSON float in either file. It asserts no score | `NFR8.4`, `NFR15.2` |

Command: `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest tests/runner/test_live.py -m
live_model -p no:cacheprovider`. It needs model access and spend, and it is never run by default.

## Procedures run at code generation, never in the suite

Each procedure is executed and recorded in the code summary: the command line, the interpreter, the
exit status, the wall time, and the machine. Scratch space is `/tmp/u9cg/`. Nothing is installed
outside `/tmp`, and no cache is left in the workspace.

| # | Procedure | Discharges |
|---|---|---|
| CG1 | `SD1`'s twelve steps, in the order of group L. Each failing-first run is seen failing for the stated reason, then passing, and its "green after" suites are recorded | `BR16.2`, `NFR5.1`, `NFR11.2`, `NFR13.4`, `NFR14.2`, `NFR15.2` |
| CG2 | `.venv/bin/mypy --python-version 3.11 --cache-dir /tmp/u9cg/mypy-cache meaninggate/` is clean. Its control is a scratch file under `/tmp/u9cg/` calling `itertools.batched`, which fails under `--python-version 3.11` (measured at NFR requirements) | `NFR10.1` |
| CG3 | The budget pair, below | `NFR9.8` |
| CG4 | A reverse-order run of `tests/runner/test_*.py` in a fresh `-B` interpreter. Then `.venv/bin/python -B tests/order_independence.py`, with seeds 1729 and 90210 | `NFR13.1` |
| CG5 | The repository root's listing, taken before and after one default pass. `meaninggate-output/` and `meaninggate-warehouse/` never appear. U5's known `__pycache__` residue is compared with the list U8 recorded, and then removed | `NFR13.2` |
| CG6 | `D9`'s clean clone, on 3.12.13 and 3.11.15, below | `NFR9.1`, `NFR9.2`, `NFR10.2`, `NFR11.2` |
| CG7 | `AC1.2.4`'s protocol, below | `NFR9.6` |
| CG8 | The README figures, measured and written in, below | `NFR9.7`, `BR14.5` |

### The commit point, which `D9` needs

`D9` clones a commit, not the working tree, so this unit names its commit point. The commit is made
under the workflow's Bolt rules. This stage makes none.

1. **Candidate commit A** is on the Bolt branch. It holds:
   - `SD1` steps 1–12;
   - every runner module;
   - `tests/runner/`;
   - U8's literals and register entries;
   - both node-ID lists;
   - `README.md`, with figures from the workspace measurements (the default pass that must be green
     before the commit, `CG4`'s order command, and one timestamped model-free run).

   It is taken only when the whole default selection is green in the workspace venv, and `CG1`, `CG2`,
   `CG4` and `CG5` are recorded.
2. `CG6`, `CG7` and `CG8` run on a clean clone of A. **The binding figures are the clean clone's.**
   - If every rounded README figure equals the clean clone's, A is the head.
   - Otherwise **commit B changes `README.md` only**. `git --no-optional-locks diff --name-only A B`
     must print exactly `README.md`. `CG6`'s 3.12.13 steps 1–5 and `tests/runner/test_readme.py` are
     re-run on a clean clone of B. The 3.11.15 run is not repeated, because nothing it exercises
     changed.
   - If the clean clone's parts change `EXPECTED_DURATION_MINUTES`' rounded range, that is a code
     change. It makes a new candidate commit, and `CG6`–`CG8` run again in full.
3. **After the squash-merge to `main`**, `git rev-parse <merge>^{tree}` must equal the head's tree, and
   that equality is recorded. Equal trees carry the clean-clone result over. Otherwise `CG6` is re-run
   on `main`.

### `CG6` — the clean clone (`D9`), on two interpreters (NFR-requirements `Q1`)

```bash
git clone -q ~/aidlc-trial /tmp/u9cg/c312 && git -C /tmp/u9cg/c312 checkout -q <A>
~/.local/bin/python3.12 -m venv /tmp/u9cg/c312/.venv
PIP_CACHE_DIR=/tmp/u9cg/pip-312 /tmp/u9cg/c312/.venv/bin/pip install -r requirements.txt   # cwd: the clone
```

1. The clone's `git ls-files` equals `git --no-optional-locks ls-tree -r --name-only <A>` in the
   workspace. That is the uncommitted-module control: a module that is not committed is absent here, so
   its import fails.
2. The pip cache is a new, empty directory. A warm cache would hide a missing wheel.
3. With `PYTHONDONTWRITEBYTECODE=1`, and under `tests/runner/_guard.py`'s environment, run
   `python -m meaninggate --model-free` and then `python -m meaninggate.six_definitions`. Each exits 0
   and prints its headings, and the guard report is empty. So there is no model, no credential and no
   network beyond pip's own fetch.
4. `tests/test_packaging.py::test_installed_distributions_equal_the_pins` passes in the venv.
5. The whole default selection runs, and is recorded, in the 3.12.13 clone. That run is `CG8`'s default
   test command.

**Python 3.11.15 is not installed on this host.** It is fetched under `/tmp` only, and never into
`~/.local`:

```bash
UV_PYTHON_INSTALL_DIR=/tmp/u9cg/uv-python UV_CACHE_DIR=/tmp/u9cg/uv-cache UV_NO_CONFIG=1 \
  uv python install --no-bin 3.11.15
/tmp/u9cg/uv-python/cpython-3.11.15-linux-x86_64-gnu/bin/python3.11 -m venv /tmp/u9cg/c311/.venv
```

- `--no-bin` stops `uv` writing the `python3.11` launcher into `~/.local/bin/`.
- The two directory variables keep the interpreter and the download cache under `/tmp`.
- **Executed at this stage with uv 0.12.3.** Listings of `~/.local/bin`, `~/.local/share/uv`,
  `~/.cache/uv` and `~/.config/uv` were identical before and after. No launcher was written anywhere,
  and the interpreter reported `Python 3.11.15`.
- This replaces the earlier stages' "remove the launcher afterwards", which writes to `~/.local` first.

Steps 1–5 are repeated in `/tmp/u9cg/c311`, with `PIP_CACHE_DIR=/tmp/u9cg/pip-311`. Step 5 is
`NFR10.2`'s default selection on 3.11.15. Step 4 is where `R93`'s 3.11 half turns green.

**Order and load.** The procedures run one at a time, and `CG7` runs with no other load on the
machine. The 3.11 default selection takes about 18 minutes, and it is never run beside a timing.

### `CG7` — `AC1.2.4`'s protocol (`NFR9.6`, NFR-design review R-1, decided `Q4` option A)

It is run by `tests/runner/release_measurements.py`, which pytest does not collect (`D8`):

1. Use the 3.12.13 clean-clone venv, with `PYTHONDONTWRITEBYTECODE=1`.
2. Make **three consecutive** invocations of `.venv/bin/python -m meaninggate.six_definitions`.
3. Time each with `time.monotonic()`, read immediately before `subprocess.run` starts and immediately
   after it returns: an external clock, from process start to exit.
4. Record all three figures, and their maximum, in the code summary **before the Bolt is marked done**.
5. **If the maximum is over 60.0 s, code generation stops and puts the finding to the human.** It does
   not close the Bolt. It does not shrink the world (`AC1.2.3`). It does not amend `AC1.2.4`.
6. Measure and record the same on 3.11.15. That figure does not bind.

**None of this is in the suite.** The suite asserts only that the output fits 24 lines of 80 columns
(`R72`). For reference:

- the measured parts were 58.7 s and 59.5 s before U9's composition, a margin of 0.5–1.3 s;
- the batched load's prototype measured 53.0 s;
- the one lever that changes no requirement is `SD2`'s import discipline on the six-rate path, which
  `R65` pins.

### `CG8` — the README's figures, measured and written in (`NFR9.7`, `BR14.5`)

`release_measurements.py` measures on the 3.12.13 clean clone, cache-free (`PYTHONDONTWRITEBYTECODE=1`,
`-p no:cacheprovider`):

| Figure | Command | Measured as |
|---|---|---|
| The default test command | `python -m pytest`, run under `PYTHONDONTWRITEBYTECODE=1` with `-p no:cacheprovider` (`CG6` step 5) | Wall time by `time.monotonic()`, plus pytest's own summary seconds and counts |
| The order-independence command | `python -B tests/order_independence.py`, seeds 1729 and 90210 | Each pass's wall time, and the total |
| The model-free run's parts | `python -m meaninggate --model-free` | Every stdout line is timestamped by `time.monotonic()` as it arrives. Stage start lines are flushed before the work (`R43`), so the gap between two starts is that stage's duration. No code change is needed to get stage timings |
| The six-rate command | `CG7`'s maximum | as `CG7` |

**How each figure enters the README:**

1. Round durations under two minutes to the nearest 5 s. Round longer ones to the nearest minute.
2. State each as "measured on <machine>, CPython 3.12.13".
3. Put the raw seconds in the code summary.

**The header's range** is `EXPECTED_DURATION_MINUTES` in `runner/demonstration_run.py`: the measured
model-free parts, plus a per-call allowance for 23 calls. The README labels that allowance unmeasured,
because the live `L1` and `RL1` have never run. `R79` asserts that the README states the literal's
figures. `R78` asserts that no stale figure survives.

## The budget (`NFR9.8`, decided `Q3` and `Q10`)

No numeric bound was decided for U9. `NFR9.8` says the share is measured and stated. This estimate is
the reference that measurement is compared with. It is built from parts measured at this stage under
`/tmp/u9id/`, in a clean clone of `1b68411` with a 3.12.13 venv, cache-free.

**Measured at this stage:**

- A model-free emulation, at seed 7, run as one fresh `-B` child. It covers generate, the manifest, the
  warehouse load, materialise, the gate, and `verify_model_free` with real handles.
  - **Default world: 240.61 s wall**, made up of load 82.89 s, gate 141.52 s, `verify_model_free`
    11.61 s, materialise 2.52 s, generate 0.88 s and imports 0.25 s.
  - **300 claims: 14.15 s and 14.19 s** (load 1.22 s, gate 2.12 s, `verify_model_free` 9.97 s).
  - **Two 300-claim children started concurrently: 14.10 s**, on a 16-core host.
- A full-tree `--collect-only`: 1.19 s wall, 546 collected and 4 deselected.
- A child importing U2's vocabulary, `meaninggate.verification` and `meaninggate.synthetic_data` through
  their lazy surfaces: 0.04 s.

**Taken from the record:**

- the batched load at seed 7, 53.0 s (NFR-design prototype);
- the six-rate command, 58.7 s and 59.5 s (NFR requirements);
- `T1` at `1b68411`, 663.45 s (546 passed, 4 deselected), with check 61 at 333 s (U8 code summary). The
  NFR-requirements clean clone measured 652.37 s.

| Part | Basis | Parent pass | Check 61's child |
|---|---|---|---|
| `R70`, the default-world fixture | 240.61 − 82.89 + 53.0 | about 211 s | deselected |
| `R72`, the six-rate child | 58.7–59.5 s | about 59 s | deselected |
| `R71`, a fresh `generate` and `serialize` | generate 0.88 s, plus start-up | about 2 s | deselected |
| `R51`, the terminal pair at 300 claims, concurrent | 14.10 s | about 14 s | about 14 s |
| Every other `tests/runner` check | an estimate: about 50 stubbed children at about 0.5 s (U8 measured 0.4–0.5 s for importing children); four module-scoped 300-claim worlds at about 1.5 s; scans and in-process tests about 4 s | about 35 s | about 35 s |
| Group L's new tests in other units | step 11's double load of a world just over 1,000 rows, at about 2 ms a row one at a time (U5's measured rate), about 5 s; the rest stubbed | about 8 s | about 8 s |
| `V74`'s register child, running U9's new controls | three or more cheap controls | about 2 s | about 2 s |
| **U9's share** | | **about 331 s** | **about 59 s** |

**The expected default run is about 663 + 331 + 59 ≈ 1,053 s, which is about 17.5 minutes.**

- If `R51`'s two children run one after the other instead, add about 28 s, for about 1,080 s.
- Check 61's child grows from 333 s to about 392 s, well inside its 1,500 s timeout.
- The order-independence command runs the default selection twice, so it becomes about 2 × 1,053 s,
  about 35 minutes. `CG8` measures the real figure for the README.
- The batched load saves nothing in the existing suite. U5's `production` fixture uses its own
  row-by-row loader (`tests/semantic_layer/_support.py`), not `ClaimWarehouse.load`. Every other
  `ClaimWarehouse` test world is small.

**How it is measured (`CG3`).** No timing assertion enters the suite. Two runs are made on the same
machine, in the same session, one after the other, with no other load. Both use
`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider --durations=0`:

1. `T0`: a clean clone of `1b68411`, the pre-U9 tree;
2. `T1`: the clean clone of the head, which is `CG6` step 5's run.

- **U9's whole share is `T1 − T0`.** It includes group L's tests, the batched load's effect, and check
  61's longer child. That is the quantity the table estimates, parent and child together.
- The split between the two comes from `--durations=0`. Check 61's call time in `T1`, minus its call
  time in `T0`, is the child side.
- A `--ignore=tests/runner` subtraction is **not** used. Check 61 builds its own arguments, so its child
  would still run `tests/runner/`, and the difference would silently drop the child side. That is the
  mismatch U8's review-01 R-2 found in the mirror of this method.
- A measured share that differs from the estimate is reported with its parts at the code-generation
  gate. There is no bound to pass or fail, and it is never traded against `R51`'s world size or
  `R70`'s scope.

## Coverage summary

- **53 of 53 sub-requirements map to at least one check or procedure.** `traceability.json` lists them,
  with `upstream_ids` extracted mechanically from `security-requirements.md`. The list is identical to
  NFR design's.
- **Seven are discharged only by a code-generation procedure,** because they are properties of a
  machine or of history, not of a test run:
  - `NFR9.1` and `NFR10.2` (`CG6`);
  - `NFR9.6` (`CG7`);
  - `NFR10.1` (`CG2`, with `R92` for the batched load's slicing);
  - `NFR9.7`, in part (`CG8`, with `R78` and `R79` in the suite);
  - `NFR13.1` and `NFR13.2`, in part (`CG4` and `CG5`, with `R76` in the suite).
- **Check count by group:**

| Group | Checks | Count |
|---|---|---|
| A, parser and one stream | `R1`–`R6` | 6 |
| B, preflight and credentials | `R7`–`R14` | 8 |
| C, files | `R15`–`R20` | 6 |
| D, composition and exit | `R21`–`R38` | 18 |
| E, failure paths | `R39`–`R42` | 4 |
| F, progress | `R43`–`R46` | 4 |
| G, untrusted text and portability | `R47`–`R52` | 6 |
| H, structural confinement | `R53`–`R66` | 14 |
| I, persisted files | `R67`–`R69` | 3 |
| J, default world and independence | `R70`–`R76` | 7 |
| K, README | `R77`–`R81` | 5 |
| L, other units' checks | `R82`–`R96` | 15 |
| **Total** | | **96**, plus `RL1` and `RL2`, and `CG1`–`CG8` |

## The checks that matter most

- **`R70`.** It is the only default-path proof that the command a stranger runs first works end to end
  at the size U8's band was calibrated for, and it touches no model. Its guard is shown to record
  (`R73`), and `R11` shows the metadata setting is what keeps that report empty.
- **`R17`.** It is the one refusal that fires after a claim. It asserts exactly what the claims left, a
  zero-byte record or a run directory with its manifest, and that a later run refuses that record.
- **`R25` and `R26`.** They pin the exit register that scripts read. `R26` is labelled a drift guard, so
  nobody later reads it as proof that U8's count is right.
- **`R51`.** It is the only check on the terminal path, and it runs in a real pseudo-terminal, not a
  patched `isatty`.
- **`R82`–`R93`.** Each failing-first run is the only evidence that its test could fail. `R92`'s
  independent single-row load is what keeps the batched load's test from comparing the load with
  itself.
- **`CG7`.** `AC1.2.4` has a margin of about one second, and only this procedure can say whether it
  holds.

## Checks deliberately NOT in this unit

- **A timing assertion.** `AC1.2.4` is `CG7`, and the budget is `CG3`. A timing test fails on a slower
  machine that works correctly.
- **The clean clone and the second interpreter.** They are `CG6`, because they need a commit and an
  interpreter that is not installed.
- **U8's package-wide scans** (`V20`, `V21`, `V23`, `V26`). They pick up the runner automatically
  (`BR15.4`), and U9 does not duplicate them. It adds the runner-specific scans of group H only.
- **U4's two-direction gate tests and U5's correctness diff.** Both run in their own trees, and
  `R70` does not re-prove them.
- **A live call in the default selection.** It is `RL1` and `RL2` only.
- **Fixes owed elsewhere and not applied:**
  - U2's store float guard (U9 guards its own boundary with `R67`);
  - U6's `L1` two-connection defect;
  - U1's mypy `python_version` at the floor (`CG2` runs it explicitly);
  - U5's missing `-B` in `tests/semantic_layer/_support.py` (`CG5` removes the residue).
- **SIGTERM and SIGKILL.** They can leave a warehouse file under the ignored directory. That is
  accommodated, not mitigated, and not tested.
- **The warehouse identifier race**: the same seed in the same second. The second claimant is refused,
  which is `R17`'s mechanism, and the race itself is not engineered further.

## What must never be in this unit's checks

- A plain `git status`, or any git write, outside a scratch repository under `tmp_path`.
- A test of the real credential check on the ambient chain, or without `AWS_EC2_METADATA_DISABLED=true`.
  On this host, the IAM role resolves through IMDS.
- A guard that raises on `connect` without recording it.
- A default-world test outside `test_default_world.py`, or a register control behind its fixture.
- A timing assertion, or a `pytest-benchmark` dependency.
- A live call without `live_model`, or an assertion about `thesis_outcome` or the distribution in `RL1`.
- A child whose working directory is the repository root, or any test that writes `meaninggate-output/`
  or `meaninggate-warehouse/` there.
- A child without `-B`, or a pytest child without `-p no:cacheprovider`.
- Merged stdout and stderr capture, or a patched `isatty` standing in for the terminal path.
- A literal 23, 20 or 3 in a count role in the runner, or a regular-expression float scan.
- The new warehouse load compared with itself, or a second AST walker.
- A cached or replayed model answer, on any path.
- `uv pip install`, a working-tree copy standing in for the clean clone, anything installed outside
  `/tmp`, or a launcher written into `~/.local/bin`.

## What other units must change

| Unit | Change | Where decided |
|---|---|---|
| U8 `verification` | Steps 1–3 (`R82`–`R84`), with their node-ID lines and register entries. Then, with the runner, the `V12`, `V20` and `V22` literals and the register entries for U9's exception classes (`R94`, `R95`) | `BR16.2`, `BR15.6`, `Q7`, `Q8`, `Q12` |
| U6 `harnesses` | Steps 4–6 (`R85`–`R87`), including check 61's `CHECK_61_DESELECTED` | `BR16.2`, `Q6`, `Q10`, `Q12` |
| U7 `refusal_evaluation` | Step 7 (`R88`), with its node-ID line for `E31` | `BR16.2`, `Q6` |
| U2 `foundations` | Steps 8–10 (`R89`–`R91`), with U2's renderer tests updated in the same sub-step | `BR16.2`, NFR `Q2`, FD `Q5` |
| U3 `synthetic_data` | Step 11 (`R92`), with check 32 amended in the same change | `BR16.2`, FD `Q3` |
| U1 `packaging` | Step 12 (`R93`): 29 pins, the header, and the installed-set check | `NFR11.2`, NFR `Q1` |
| U5 `semantic_layer` | Still owed from U8: `-B` in `_support.py`'s child. It is hygiene, not a gate | verification `NFR13.7` |
| User Stories | `AC9.2.2` and `AC3.2.5` wording, carried from `BR16.1`. `AC1.2.4` is not amended | `BR16.1` |

`pyproject.toml` needs no new marker. `testpaths` covers `tests/runner/`. `python_files` keeps
`_support.py`, `_guard.py`, `_scan.py` and `release_measurements.py` uncollected. `live_model` already
exists.

## Sources

- `./../nfr-design/security-design.md` (`SD1`–`SD12`: the twelve ordered steps, the four command
  pipelines, the nine-kind refusal catalogue, the credential tests, and the clean-clone and timing
  protocol), `logical-components.md` (the module list, and the 33 runner modules planned), and
  `reviews/review-01.md`. From that review:
  - R-1 is recorded in `R17`;
  - R-2 is recorded in `R26`.

  The four service-shaped NFR-design artifacts are not produced for a `library` unit
  (`produces_kinds`): `performance-design`, `scalability-design`, `reliability-design` and
  `observability-design`. So none is cited. Their concerns bind here through `NFR9`, `NFR13` and
  `NFR15`, and through `SD7`, `SD11` and `SD12`.
- `./../nfr-requirements/security-requirements.md`: 53 sub-requirements, extracted mechanically and
  identical to NFR design's `upstream_ids`, plus the measurements of 2026-09-28. Also
  `tech-stack-decisions.md` (`D1`–`D11`), `nfr-requirements-questions.md` (`Q1`–`Q4`, decided on
  2026-09-29), and `reviews/review-01.md`.
- `./../functional-design/functional-spec.md` (W1–W7, and S2's `CREATED_EMPTY` and `ABANDONED` states),
  `rules.md` (`BR1.3`, `BR9.6`, `BR12.5`, `BR13.5`, `BR14.1`–`BR14.7`, `BR15.1`–`BR15.7`, `BR16.2`, and
  the obligations table), `entities.md`, and `functional-design-questions.md` (`Q1`–`Q12`, none
  reopened).
- `<record>/inception/domain-design/components.md`: `DemonstrationRunner` and `ReportComposer`. The
  boundary rules of group H, and the module scope that `R94` counts, derive from these two components.
  `ReportComposer` "imports neither harness nor the verifier" is `R60`. `DemonstrationRunner` as "the
  only component permitted to import the ungoverned harness" is `R94`'s reverse half of `V20`.
- `<record>/inception/contract-design/contract-summary.md`: `C1` as amended (the four commands, the
  `--progress` flag, the closed exit register and the seven sections), `C14`, and `C15` as amended.
- `<record>/inception/refined-mockups/mockups.md` § 5, § 6, § 8.5, § 9.1 and § 11. Also
  `interaction-spec.md` § OutputContext, and `accessibility-checklist.md`, which is behind `BR13.5`'s
  three properties.
- `<record>/construction/verification/infrastructure-design/cicd-pipeline.md` and its
  `reviews/review-01.md`: the structure mirrored here, and the lesson about the budget's comparison.
- Every earlier unit's `code-generation/unit-test-instructions.md`, for check numbers (U3's check 32, U6's
  checks 61 and 62, U7's `E31`, and U8's `V1`–`V91`). Also U8's `code-summary.md`, for `T1` = 663.45 s,
  check 61 at 333 s, and the 47-class register.
- `aidlc/spaces/default/memory/team.md` (Testing Posture, Deployment and Code Style) and `project.md`
  (Mandated and Corrections).
- **Built source read at `1b68411`:**
  - `tests/harnesses/test_determinism.py` (check 61's child arguments at lines 404–407, and its 1,500 s
    timeout);
  - `tests/verification/test_structure.py` (`V12` at line 112, `V20` at line 312, and `V22`'s literal);
  - `negative_control_register.py`;
  - `test_node_ids.txt` in both `tests/verification/` and `tests/refusal_evaluation/`;
  - `tests/synthetic_data/test_warehouse.py`;
  - `tests/foundations/test_output_vocabulary.py`;
  - `tests/semantic_layer/_support.py`;
  - `tests/test_packaging.py`;
  - `README.md`;
  - `meaninggate/synthetic_data/warehouse.py`, `meaninggate/ontology/gate.py`,
    `meaninggate/verification/verifier.py`, `gate_checks.py` and `request.py`.
- **Executed under `/tmp/u9id/`**, with `PYTHONDONTWRITEBYTECODE=1`, `-B` and `-p no:cacheprovider`, in
  a clean clone of `1b68411` and a 3.12.13 venv:
  - the model-free emulation at 20,000 claims and at 300 claims, including the concurrent pair;
  - the full-tree collection;
  - the bare child start;
  - the uv fetch of 3.11.15 under `/tmp`, with the listings of four home directories compared;
  - the module count (59 tracked, 58 scanned);
  - the exception-class count (47);
  - the `upstream_ids` extraction;
  - the searches: the callers of U2's renderers; tests asserting that `render_untrusted` raises (none);
    and default-world fixtures in the suite.

## Assumptions & Open Questions

- **No question is raised.** Every judgement this stage needed was settled by functional-design
  `Q1`–`Q12` or NFR-requirements `Q1`–`Q4`. The points below are consequences, stated so that the
  reviewer can check them.
- **`NFR9.5`'s "a refused start writes nothing" cannot hold for `warehouse_file_exists`.** By `SD2`'s
  order that refusal fires at S2, after S1' has claimed the run directory and written the manifest, or
  claimed the scoring record. `SD4`'s "the listing test covers all nine" is therefore read as covering
  eight kinds at their pre-claim sites (`R13`). The ninth is asserted by the exact listing of what the
  claims left (`R17`). This is NFR-design review R-1's point, and the reviewer required no design
  change.
- **R-1's "ABANDONED" is, by S2's diagram, `CREATED_EMPTY`**, because the header is appended at S3.
  Later runs treat the two identically, and `R17` asserts both the zero-byte state and the refusal.
- **`SD12` and `D9` say to remove the `python3.11` launcher afterwards.** This stage replaces that with
  `--no-bin` and `/tmp` directories, verified by execution, so nothing is ever written into `~/.local`.
- **`components.md` has `DemonstrationRunner` "reads back its header facts and counts" through
  `RunRecordStore`.** Later binding rules forbid it: `BR2.8`, `NFR4.3` and `NFR6.4`, where the runner
  reads no file. `R23` and `R53` follow the later rules.
- **Steps 1–3 and 7 carry bookkeeping `SD1` did not list:** U8's node-ID list and register (`V82`,
  `V71`), and U7's node-ID list (`E31`). Without it, the "green after" suites fail. It is stated so the
  failure is not mistaken for a defect in the step.
- **`R20` is added at this stage.** `BR12.5` and `NFR9.9` had only behavioural checks, and a deletion
  added anywhere else in the runner would pass them.
- **The budget is an estimate.** Its largest terms, `R70` and `R72`, come from measured parts. The
  stubbed term of about 35 s is an estimate from child start-up costs, and `CG3` confirms or refutes it.
  The default-world figure applies the prototype's 53.0 s load to parts measured with today's 82.89 s
  load.
- **`R51` runs its two children concurrently.** That is permitted by `D2`, and it measured as costing
  no more than one child on this host. A host with fewer cores pays up to about 28 s instead of 14 s.
- **The README's rounding rule is set here:** 5 s under two minutes, whole minutes above. `BR14.5` asks
  for figures "rounded", and names no rule.
