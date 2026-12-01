# Security and Quality Requirements — unit `runner`

This unit is the project's front door. It sequences U2 to U8, turns their values into the seven sections
and one exit status, and is the only code a person outside the team runs. It computes no statistic,
holds no SQL, and writes no JSON file itself (`BR2.12`, `BR12.4`). Its non-functional risk is the
honesty of what reaches that person. The failures it exists to prevent are:

- a clean clone that does not run as documented;
- a failure that is hidden, retried away, or replaced by something that looks like an answer;
- a figure presented as measured that was not measured;
- output that says more than the checks proved.

Every requirement below says how its verification could fail. Where one applies, it names the negative
control that shows the check can fail.

This unit is kind `library`, so the four service-shaped NFR documents are not produced
(`produces_kinds`). The runtime, progress and failure requirements that do bind are carried here, under
`NFR6`, `NFR9` and `NFR15`.

## Carried from functional design, for this stage's reviewer to verify

Functional design ended READY at iteration 1. Its two findings are on a frozen artifact and were not
applied there:

| Finding | Where it is honoured |
|---|---|
| R-1 (Major): `functional-spec.md` W4 step 7 shows the `score_evaluation_set` call without the progress callback that `BR4.3`, `BR11.4` and `BR16.2` require | `NFR15.2` below states the callback as an explicit requirement. Its verification fails if the scoring run prints no per-question progress line. W4 step 7's text is superseded by `NFR15.2` wherever the two differ |
| R-2 (Minor): the functional-design `traceability.json` reverse list lacks the cross-unit citations `BR3.6`, `BR3.7`, `BR3.9` and `BR6.9`, which the sensor flags as orphans | Not an NFR matter, and that file is frozen. This stage's `traceability.json` cites no other unit's rule ID as its own. The finding stands for the gate |

## Measured at this stage

Executed on 2026-09-28. Every probe ran under `/tmp/u9nfr/`, against clean clones of `1b68411` taken
with `git clone`. They ran with `PYTHONDONTWRITEBYTECODE=1`, and every pytest run used
`-p no:cacheprovider`. Nothing ran in the workspace.

| Measurement | Result |
|---|---|
| Python 3.11 on this machine | Not installed. Only 3.9.25 (`/usr/bin`) and 3.12.13 (`~/.local/bin`) are present. 3.11.15 was fetched with `uv` into `/tmp/u9nfr/` for this stage; the launcher it placed in `~/.local/bin/` was removed |
| Clean-clone `pip install -r requirements.txt`, fresh venv, cold dedicated pip cache | Succeeded on 3.12.13 (about 6 s) and on 3.11.15 |
| Installed set against the 27 pins | 3.12.13: equal. **3.11.15: 29 installed**, the extras being `importlib_metadata` 9.0.1 and `zipp` 4.1.0, pulled by `pyshacl`'s `python_version < "3.12"` marker. `test_requirements_is_fully_pinned` stays green, because it reads the file (`Q1`) |
| Default selection, clean clone, before U9 | 3.11.15: 546 passed, 4 deselected, 655.65 s. 3.12.13: 546 passed, 4 deselected, 652.37 s. The two runs were sequential, with no other load |
| The six-rate command's parts on the default world at seed 7, with a batched load of 1,000 rows per statement, process start to exit | 3.12.13: 58.7 s and 59.5 s (load 54.0 s and 54.8 s). 3.11.15: 57.2 s and 56.4 s (load 51.9 s and 51.1 s). Counts identical on both interpreters. No `.wal` file left after close |
| The same with 4,000 rows per statement, 3.12.13 | Load 56.8 s. A larger batch is not faster |
| `mypy --python-version 3.11` over `meaninggate/` | No issues in 59 files. A scratch file calling `itertools.batched` (3.12+) fails under `--python-version 3.11` and passes under the project's configured 3.12, so the configured check cannot see a 3.11 break |
| `render_untrusted` on model-style text | ESC becomes `\x1b`. An em dash, `≈` and `×` each raise `ValueError` (`Q2`) |
| U2's `RunRecordStore.open_run` with a float temperature | Writes a JSON float (`"temperature":0.7`) and reads it back as a float. U2 has no float guard. Only U7's results writer has one |
| `ModelClient.invoke` with a stub transport | `ModelAccessDenied` and `ModelNotEnabled`: 1 invocation, no sleep, `retry_attempts` 0. `ModelThrottled`: 3 invocations, sleeps 0.5 s and 1.0 s, `retry_attempts` 2. `fatal_message` names the model and region |
| botocore 1.42.97 timeouts under U2's retry configuration | connect 60 s, read 60 s, the library defaults. U6's transport does not set them |
| Credential chain with no `AWS_*` variable and an empty `HOME` | **Resolves, through the host's IAM role (IMDS), in 0.01 s.** With `AWS_EC2_METADATA_DISABLED=true`, it does not resolve. With sentinel `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`, it resolves as `env`, with no network |
| Stock `argparse` given `--seed é` | Writes the usage error to **stderr**, exits **2**, and echoes `é` |
| `git check-ignore --no-index` against the project's `.gitignore` | `meaninggate-output/**` (run record, manifest, both scoring files) visible. `meaninggate-warehouse/*.duckdb` and `*.duckdb.wal` ignored |

## Requirements

Each requirement inherits its inception `NFR{n}` and appends a sub-number.

### `NFR1` — Determinism of generation

| ID | Requirement | Verification |
|---|---|---|
| `NFR1.1` | U9 generates nothing itself. It passes `GenerationRequest(seed, None)`, and the claim count is never a U9 literal (`BR1.3`). U3 writes the manifest into the run directory, and U9 never re-serialises it. | The manifest from the shared model-free fixture run (`BR15.1`) equals, byte for byte, U3's `serialize()` of a fresh `generate` at seed 7 in a separate interpreter. That is two processes, so it is not one expression compared with itself. The control is seed 8, whose manifest differs. |
| `NFR1.2` | The six-rate command's output contains nothing specific to the run. Its `SIX DEFINITIONS` block is identical to the full and model-free runs' block at the same seed (`BR9.1`, `BR9.6`, `AC1.1.4`, `AC1.2.3`). | The command runs once, as a subprocess. Its block must equal, byte for byte, the block of the shared model-free fixture run: two fresh interpreters and two commands, so a per-process artifact cannot agree with itself. A scan then asserts that the output holds no ISO 8601 timestamp, no `run-` identifier, and neither `meaninggate-output` nor `meaninggate-warehouse`. The scan's control is a planted line carrying `run-20260928T000000Z-s7`, which it must flag. |
| `NFR1.3` | **No persisted JSON float.** U9 hands every writer integers and strings only. The temperature is a decimal string from start-up to the record. Measured: U2's store would write a float without complaint, so the guard is U9's own. `ModelAccessSettings` refuses a non-`str` temperature at construction. | After the shared fixture run and after a stubbed full run, every file under the output root is parsed with `json.loads(..., parse_float=<raise>)`: each line of each `.jsonl`, and each `.json` whole. The control is a planted file holding `0.7`, which the scan must reject. A regular-expression scan is not used, because version strings like `"4.2"` would give false positives (`D6`). |

### `NFR2` — Reproducibility of the governed answer

| ID | Requirement | Verification |
|---|---|---|
| `NFR2.1` | The three `GovernedAnswer` objects reach the `VerificationRequest` unmodified and in run order. The prose shown is run 1's, chosen by position (`BR2.10`, `BR7.2`). | A stub harness returns three answers with distinct sentinel prose. The test asserts each request element `is` the stub's object, in order, and that `GOVERNED` shows answer 1's sentinel and neither of the others. |
| `NFR2.2` | The reproducible and verifiable cells, and the three inline lines, are the state and text of `C15` rows found by `check_identifier`. None is derived from a boolean (`BR5.5`, `BR7.5`, `BR8.2`). | Planted reports, in both directions. With the claim-set row `FAIL` and all else `PASS`, the cell reads "no - see VERIFICATION" and the exit is 1. With the same row `PASS`, the cell reads "yes - " plus its observed text. With the row `SKIPPED`, it reads "not checked - " plus the reason. |

### `NFR3` — Correctness of the governed answer

| ID | Requirement | Verification |
|---|---|---|
| `NFR3.1` | The `VerificationRequest` uses the run's own manifest path, the cohort and policy identifiers bound by `bind_governed_terms`, and `gate_fixture_seed` equal to the run seed. No identifier is a literal (`BR2.10`). | An AST scan over `meaninggate/runner/**` flags any string constant that equals a bound cohort or policy identifier at seed 7. Its control is a planted `"NC0002"`. A stub verifier records the request, and each field is compared with the objects the stubbed stages returned. |
| `NFR3.2` | The canonical entry's `VC-1` verdict is shown only on a full run whose world matches the results file's: equal seed and equal claim count (`BR8.7`). | Four planted cases: matching, where the verdict is shown; seed differs, where the line is suppressed and both worlds are named; claim count differs, suppressed; and model-free, where the line says the answer was not generated. |
| `NFR3.3` | A typed stage error stops the run. It never becomes a row, a retry, or a substitute. No completion record is appended, and verification is not called. The run exits 1 as `could_not_complete` (`BR2.9`). The only broad handler in the runner is the last-resort one at the entry point (`BR10.2`), and it never continues the run. | Parametrised over every typed error in `BR2.9`, each raised by a stub stage. The stub verifier's call count is 0, the record has no completion line, and the exit is 1. An AST scan finds exactly one `except Exception` or `except BaseException` in `meaninggate/runner/**`, in the entry module. Its control is a planted second broad handler in a scratch module. |

### `NFR4` — Auditability

| ID | Requirement | Verification |
|---|---|---|
| `NFR4.1` | The reference block prints every entry of the shown answer with all four fields verbatim, then the policy note (`BR7.3`). | A stub answer carries three entries with distinct sentinel values. Each of the twelve values appears, and so does the note. The control is the same check run against a rendering with one field dropped, which must fail. |
| `NFR4.2` | Every file a run causes to be written is named on stdout (`BR12.3`). | After the fixture run and a stubbed full run, every path under the output root appears in stdout. The control is a planted extra file in the run directory, which the check reports as unnamed. |
| `NFR4.3` | The completion record is appended before verification. Its `iteration_count` is counted from the harnesses' return values, never read back from the file (`BR2.8`). Owed by U8, `BR5.3`. | A stub verifier reads the record when it is called, and asserts that the completion is present with 23 from stub harnesses. The control plants one extra iteration line in the file between the harness return and completion. `iteration_count` must still be 23, which shows the count did not come from the file. |
| `NFR4.4` | A `fixture-` identifier is never rendered. The runner reads `C14` only at the output root. If the file's `run_record_identifier` begins with `fixture-`, nothing from it is rendered, and the guard line appears (`BR8.8`). Owed by U7, `NFR8.4`. | U7's committed `tests/refusal_evaluation/fixtures/refusal-evaluation-results.json` (identifier `fixture-refusal-evaluation-0001`) is copied to the output-root path. Stdout contains no `fixture-` string and no entry content, and it does contain the guard line. The control is a planted valid results file with a `run-` identifier, whose counts do render, so the guard is shown to discriminate. |
| `NFR4.5` | **Nothing under the output root is ever overwritten** (`BR12.5`). The run directory is created with `mkdir(exist_ok=False)`, and the scoring record with `open(path, "x")`. Both happen before any model call, and a failure refuses with "move it aside, never delete". **U7's results writer replaces an existing results file (`os.replace`)**, so `BR11.3` alone does not satisfy `BR12.5`. The scoring command therefore also refuses, before any model call, when `refusal-evaluation-results.json` exists. ADDED: a `PreflightRefusal` kind `scoring_results_exist`, which carries the same "move it aside" remedy as `scoring_record_exists`. The record's exclusive create serialises concurrent scoring runs. | Three controls, each with a counting stub transport, which must show 0 invocations: an existing scoring record; an existing results file with no record; an existing run directory. In each, the existing bytes and mtime are unchanged. A fourth case, with neither file present, proceeds and creates both, so the refusals are shown to discriminate. |

### `NFR5` — Six-rate fidelity

| ID | Requirement | Verification |
|---|---|---|
| `NFR5.1` | U9 computes no rate, ratio or band membership. The spread line is U8's exported spread function, presented to two decimal places, and "within" or "outside" is U8's band check (`BR9.4`). The six-rate command exits 1 when the check says outside (`BR9.9`). | A stubbed band check, in both directions. "outside" gives exit 1 and the `spread_outside_band` trailer; "within" gives exit 0. An AST scan asserts that no runner module calls `max`, `min` or `/` on a record's numerator, denominator or value. |
| `NFR5.2` | Every rate is U5's record presented by U6's `present()`. An undefined record renders "undefined (no eligible population)", and `present()` is never called on it (`BR5.7`, `BR9.2`). | A planted undefined record renders the words, and no `0.0%` appears. The control is a defined record, which renders its rate. |

### `NFR6` — Ungoverned sample size, and the integrity of every live call

| ID | Requirement | Verification |
|---|---|---|
| `NFR6.1` | The header's `expected_model_call_count` is `GOVERNED_RUN_COUNT + UNGOVERNED_ITERATION_COUNT`, read from U6 (`BR2.7`). | AST: no integer literal 23 in `meaninggate/runner/**`. In-process, patching `UNGOVERNED_ITERATION_COUNT` to 21 makes the header state 24, which shows the value is read. |
| `NFR6.2` | **Throttling retries are visible and bounded, and never counted as iterations.** A retry is shown as "retry n" on the iteration's progress line, and the header estimate is unchanged (`BR3.3`, `BR4.4`). A retry is never a new iteration (`BR4.3`). A throttle that exhausts U2's `MAX_ATTEMPTS` of 3 is recorded as an error outcome of class `throttled`, and the run continues. It is never dropped (team Testing Posture). | Stub transports. Iteration 5 throttled once: its line shows "retry 1", the iteration's `retry_attempts` is 1, the header states 23, and the counter reaches 20. The control, with no throttle, shows no "retry" anywhere. Iteration 5 throttled three times: its line shows "error: throttled" and "retry 2", the run completes 20 iterations, and `C15` counts one error outcome. |
| `NFR6.3` | **Access denied and model-not-enabled fail closed and fast.** They are not retried, and no backoff sleep happens (measured). The ErrorBlock carries U2's `fatal_message`, naming the model identifier and region. The run exits 1 as `could_not_complete`, and the record ends without a completion, which is the record that the run stopped (`BR1.6`, `BR2.9`, `BR10.4`). | A stub transport raises `ModelAccessDenied`, and separately `ModelNotEnabled`, on the first call, both carrying the text `PROVIDER-TEXT-SENTINEL`. Each asserts: 1 transport invocation; no sleep recorded; stdout names the model identifier and region; the sentinel is absent from both streams and every file; exit 1; no completion line. The control, a successful stub, completes. |
| `NFR6.4` | **No cached answer is ever substituted.** The runner holds no cache, no replay path and no earlier result (`BR2.14`). It reads no file at all: `C4` and `C14` are read only through U8, and `C6` is never read (`BR6.7`). Without model access the full run fails at start-up and never falls back. | An AST scan over `meaninggate/runner/**` finds none of: `open` in a read mode; `read_text` or `read_bytes`; an attribute call named `read`; `glob`, `iterdir`, `listdir`, `scandir` or `walk`; an import of `pickle`, `shelve`, `marshal` or `dbm`; `functools.cache` or `lru_cache`. The planted controls are `store.read()` and `Path("meaninggate-output/runs").iterdir()`. A full run with no model access, in a directory holding an earlier run's record, exits 1 and prints no `UNGOVERNED` or `GOVERNED` content. |

### `NFR7` — Ungoverned variance expectation

| ID | Requirement | Verification |
|---|---|---|
| `NFR7.1` | The exit-2 note's numbers are `C15`'s `expected_distinct_value_count` and `expected_spread_points`, never an observation and never a U9 literal. The note prints only at exit 2 (`BR8.5`). | A planted report carries expected values 7 and 9.5, which are not `NFR7`'s. The note states 7 and 9.5. The control is the same report with `demonstrated`, which exits 0 with no note. |
| `NFR7.2` | The one ungoverned run shown is the lowest-numbered answered iteration, labelled as not the result, and chosen without reading its content (`BR6.2`). | A planted record: iteration 1 is an error and iteration 2 answered, so run 2 is shown. With every iteration an error, no run is shown, and the section says so. |

### `NFR8` — Test-run independence from model access

| ID | Requirement | Verification |
|---|---|---|
| `NFR8.1` | Every default-path U9 test needs no model, no credentials and no network. The shared default-world test runs its command under a guard that raises on a socket open, on `ModelClient` construction and on `boto3.client` (`BR15.1`, `AC1.1.5`). The guard's environment mirrors check 61's: `PATH=/usr/bin:/bin`, empty `AWS_CONFIG_FILE` and `AWS_SHARED_CREDENTIALS_FILE`, `AWS_EC2_METADATA_DISABLED=true`, and no `AWS_*` credential. | The guard has its own control: a scratch child that opens a socket under it must fail. So must one that constructs a `ModelClient`. |
| `NFR8.2` | The model-free run and the six-rate command never read `MEANINGGATE_*` and never resolve a credential (`BR9.8`). | Both run with `MEANINGGATE_MODEL_TEMPERATURE` set to `nan`, which `NFR9.4` refuses, and both still exit 0. The control is a stubbed full run with the same variable, which refuses at start-up. That shows the value would have been read. |
| `NFR8.3` | Tests of the credential preflight control the chain explicitly. **Measured: on this host an IAM role resolves credentials through IMDS with no `AWS_*` variable set.** A test that relied on the ambient chain would therefore pass on a laptop and fail on a cloud desktop, or the reverse. Unit tests stub U6's check. Any test of the real check runs under `NFR8.1`'s environment. | Under that environment, the real check reports "not resolvable". The control adds sentinel `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` values, and the check reports resolvable, as `env`, with no network (measured). |
| `NFR8.4` | No U9 test makes a live call unless it carries `live_model` (`BR15.7`). | A collection test: every U9 test that constructs a real client is absent from the default selection and present under `-m live_model`. |

### `NFR9` — Clone-and-run

| ID | Requirement | Verification |
|---|---|---|
| `NFR9.1` | **The documented path works from a clean clone.** The steps are: `git clone`; a virtual environment on Python 3.11 or newer; `pip install -r requirements.txt`; then `python -m meaninggate --model-free`. That run exits 0, prints the seven headings, and uses no model, no credentials, and no network beyond pip's own fetch from PyPI. The same holds for `python -m meaninggate.six_definitions` (`LC-2`, `NFR9`, `BR14.1`). | Executed at code generation, not described. The clone is taken with `git clone` from the committed head, not the working tree. An uncommitted module therefore fails the check, and that is its negative control. The venv is fresh, with a cold, dedicated pip cache. It runs on **3.12.13**, the documented environment, and on **3.11.15**, which is not installed here by default and is fetched into a temporary directory as it was at this stage. Both command lines, their exit statuses and their wall times are recorded in the code summary. |
| `NFR9.2` | The README's install line names an interpreter the floor admits. Today it reads `python3.12 -m venv .venv`, which a machine with only 3.11 cannot run. The line states "Python 3.11 or newer" and gives a command that works with either. | A README test asserts that the install block contains the phrase "3.11 or newer", and does not name `python3.12` as its only interpreter. The control is a planted copy of today's README, which the test rejects. |
| `NFR9.3` | **Model access is a documented prerequisite. Its absence fails informatively before any work** (`LC-2` narrowed; `BR1.5`, `BR1.6`). `MEANINGGATE_MODEL_IDENTIFIER` is required: unset, empty or whitespace-only is `model_identifier_not_configured`. No resolvable credential is `credentials_not_found`. Both print after the header and before stage 1. Both name what to configure, and give the model-free command as a runnable line. Both exit 1 as `could_not_start`. | Under `NFR8.1`'s environment: identifier unset; identifier set to three spaces; identifier set with no credentials. Each exits 1, and stdout names `MEANINGGATE_MODEL_IDENTIFIER` (or the AWS variables), and `python -m meaninggate --model-free`. A counting stub shows 0 generator calls and 0 transport invocations. The control is a stubbed full run with both configured, which passes the preflight. |
| `NFR9.4` | **Model settings are validated at the preflight, never at the first call.** ADDED: a `PreflightRefusal` kind `model_setting_invalid`, which names the variable. The rules are: the identifier is printable ASCII with no whitespace; `MEANINGGATE_MODEL_REGION` matches `^[a-z]{2}(-[a-z]+)+-[0-9]+$`; and `MEANINGGATE_MODEL_TEMPERATURE` matches `^[0-9]+(\.[0-9]+)?$`. That excludes `nan`, `inf`, exponents, signs and padding. The temperature is kept as the string given, never parsed to a float (`NFR1.3`). The provider still judges its own range. Without this check, an invalid temperature fails inside U6's transport (`float(Decimal(...))`) only after the warehouse load and the gate, which are about 3.5 minutes. | Planted values: `nan`, `1e-1`, `-0.1`, ` 0.7`, `abc`, a region `us east 1`, an identifier containing ESC. Each exits 1 before stage 1, names its variable, and renders the value only through `render_untrusted`. The controls are `0.7`, `0` and `1.0`, which pass. |
| `NFR9.5` | A refused start writes nothing: no output root, no run directory, no warehouse (W5 step 4). | Argument errors and each preflight refusal run in an empty temporary working directory, whose listing is identical before and after. The control is a stubbed model-free run in the same kind of directory, which creates the output root. |
| `NFR9.6` | **`AC1.2.4`: the six-rate command completes within 60 s on the documented environment, as written** (Decided `Q3`, 2026-09-28, option B; `BR9.7`). The environment is Linux with CPython 3.12.13, and the load is U3's batched load. **The margin is thin, and thinner than functional design recorded.** This stage measured the command's parts at 58.7 s and 59.5 s, process start to exit, before U9's composition is added. That leaves 0.5 s to 1.3 s. On 3.11.15 it measured 57.2 s and 56.4 s. A batch of 4,000 rows is not faster. | **Measured at code generation, not asserted in the suite.** The steps: a clean-clone venv; `PYTHONDONTWRITEBYTECODE=1`; three consecutive invocations of `python -m meaninggate.six_definitions`; each timed by an external wall clock from process start to exit (`D8`). Each figure and the maximum are recorded in the code summary, and the bound is met if the maximum is at most 60.0 s. The same is measured on 3.11.15 and recorded, not binding. A miss is a finding at the code-generation gate, never grounds to shrink the world (`AC1.2.3`). No timing assertion enters the default suite, because it would fail on a slower machine that works correctly. The suite does assert the output fits 24 lines of 80 columns. |
| `NFR9.7` | **The README's stated runtimes are measured, never copied** (`BR14.5`). They are re-measured after U9's tests land, on the documented environment, cache-free. The default test command is `python -m pytest`, run under `PYTHONDONTWRITEBYTECODE=1` with `-p no:cacheprovider` added. The order-independence command is `tests/order_independence.py`, with seeds 1729 and 90210. The README states each figure as that machine's, with its interpreter. The same applies to the header's duration range (`BR3.2`): measured parts plus a model-call allowance labelled unmeasured. | Each command, its raw seconds and the machine are recorded in the code summary, and the README figures are those numbers rounded. The check fails if the README carries 663 s, "about 11 minutes" or 1,315.5 s after U9's tests land, because those figures predate U9's default-world module (`Q10`). For reference, this stage measured the default selection before U9 at 652.37 s on 3.12.13 and 655.65 s on 3.11.15. |
| `NFR9.8` | **U9's default-suite cost** (decided `Q3`, option A, 2026-09-29). Two processes run the default world: the shared model-free fixture (`BR15.1`) and the six-rate command (`NFR1.2`). Both sit in the module that check 61's child deselects by node ID (Decided `Q10`). The pseudo-terminal path runs the model-free command at 300 claims, through an internal parameter of the runner's entry function. That parameter is never a command-line option, so `BR1.3` holds. U9's addition to one default pass is measured and stated (`NFR9.7`). | The runtime is measured at code generation, with and without U9's tests. The child's deselection is verified by a collection test: the module is absent from check 61's child selection and present in the parent's. |
| `NFR9.9` | **The warehouse is owned by exactly one invocation and never outlives it.** The rules are: U9 claims `meaninggate-warehouse/<invocation_identifier>.duckdb` with `open(path, "x")` before U3's load, so U3's unlink-if-exists can never remove another invocation's file; and the file and any `.wal` beside it are removed in a `finally` on every exit path, including a typed error and `KeyboardInterrupt`. U9 removes only the file it claimed (`BR12.2`, `BR12.5`). | The first control is a stub stage that raises a typed error, and a separate one that raises `KeyboardInterrupt`: afterwards neither the file nor its `.wal` exists. The second control is a pre-existing file at the claimed path: the run refuses, and the file's bytes are unchanged. A normal small run leaves nothing under `meaninggate-warehouse/` for its identifier. |

### `NFR10` — Interpreter floor

| ID | Requirement | Verification |
|---|---|---|
| `NFR10.1` | U9, and each `BR16.2` change, uses nothing newer than Python 3.11. For example, U3's batched load slices its rows and does not call `itertools.batched`, which is 3.12+. | `mypy --python-version 3.11` over `meaninggate/` at code generation, recorded. The project's configured `python_version = "3.12"` would not catch a 3.12-only API: measured with a planted `itertools.batched`, which is the check's negative control. |
| `NFR10.2` | The whole default selection passes on 3.11. | Run on a clean-clone 3.11.15 venv at code generation, and recorded. This stage's baseline, before U9: 546 passed, 4 deselected, 655.65 s. |

### `NFR11` — Dependency reproducibility

| ID | Requirement | Verification |
|---|---|---|
| `NFR11.1` | U9 adds no third-party dependency. Argument parsing, the pseudo-terminal, exclusive creation, settings validation, progress and the float scan are all standard library (`D1`–`D6`). | An import scan over `meaninggate/runner/**`, `meaninggate/six_definitions.py`, `meaninggate/__main__.py` and `tests/runner/**` resolves every import to the standard library, `meaninggate`, `pytest`, or a pinned package. |
| `NFR11.2` | **The installed set equals the pinned set on every supported interpreter** (decided `Q1`, option A, 2026-09-29). `importlib_metadata==9.0.1` and `zipp==4.1.0` are pinned unconditionally, so 29 pins install identically on 3.11 and 3.12. The requirements header states that the lock is regenerated on both interpreters. | A new check compares the distributions installed in the running venv, excluding `pip`, `setuptools` and `wheel`, against the parsed pins, by name and version. It runs on both interpreters at code generation. Its control is the comparison function fed a planted extra distribution, which must be named. Today, on 3.11.15, it would name the two packages above. |

### `NFR12` — Data confidentiality

| ID | Requirement | Verification |
|---|---|---|
| `NFR12.1` | Output stays visible to git, because `git status` is `DC-1`'s only detection mechanism (`BR12.2`). The run record, the manifest and both scoring files sit under the unignored `meaninggate-output/`. The warehouse sits under the ignored `meaninggate-warehouse/`. U9 adds no ignore rule. | In a scratch repository holding a copy of `.gitignore`, `git --no-optional-locks check-ignore --no-index` reports each output path visible and the warehouse path ignored (measured). The warehouse result is the control, since it shows the probe detects ignoring. A skip names `git` when it is absent (`D7`). |
| `NFR12.2` | No credential or environment value reaches the output. The header shows the model identifier, temperature and region only. | A stubbed full run, and a preflight refusal, both with sentinel values for `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` and `AWS_SESSION_TOKEN`. A scanner asserts every sentinel is absent from stdout, stderr and each file under the output root. The scanner's control is a scratch file with a sentinel planted in it. |
| `NFR12.3` | Provider text never reaches the ErrorBlock or any file (`BR10.4`). | Shared with `NFR6.3`: `PROVIDER-TEXT-SENTINEL` is absent everywhere, and the model identifier and region are present. |
| `NFR12.4` | Text from outside the project passes only through `render_untrusted`, so no control character reaches the terminal (`BR13.1`). That covers model prose, ungoverned answers, the environment-supplied model identifier, and argument values echoed in an error. | Stub prose carries ESC `[2J`. Stdout contains the visible `\x1b` and no 0x1B byte, except the SGR that `BR13.4` itself emits when colour is on. The control is a scratch rendering that bypasses `render_untrusted`, which the byte scan must catch. |

### `NFR13` — Test independence

| ID | Requirement | Verification |
|---|---|---|
| `NFR13.1` | U9's tests pass in any order. Each subprocess test uses its own temporary working directory, so no two tests share an output root or a run directory. | A reverse-order run in a fresh interpreter, plus both seeds of `tests/order_independence.py`, at code generation. |
| `NFR13.2` | U9's children leave no residue. Each Python child runs with `-B`, each pytest child with `-p no:cacheprovider`, and each runs in a temporary working directory. No test writes `meaninggate-output/` or `meaninggate-warehouse/` in the repository root. | A scan of the subprocess argument lists. The repository root's listing, before and after one default pass, is recorded at code generation, and neither directory appears. |
| `NFR13.3` | Importing `meaninggate.runner`, `meaninggate.six_definitions` or **`meaninggate.__main__`** has no side effect (`BR2.13`). `__main__.py`'s only statement beyond imports is the `if __name__ == "__main__":` call, so importing it does not start a run. | A fresh interpreter imports all three with sockets, client construction and `time.time` patched to raise, and no file appears. The control is a scratch module that calls `main()` at import, which must be caught. |
| `NFR13.4` | U8's structural literals are updated in the same change that adds the runner: the module count, the import-closure literal, and a register entry for every new exception class (`BR15.6`). | U8's V20, V22 and V71 are green on the tree that holds the runner. They fail before the literals are updated, which is their own control. |

### `NFR14` — Output portability

| ID | Requirement | Verification |
|---|---|---|
| `NFR14.1` | Every byte on stdout is printable ASCII or a newline, apart from `BR13.4`'s SGR spans and the terminal path's carriage returns. Every line is at most 80 columns. **Stderr is empty on every path, argument errors included** (`BR1.9`, `BR4.5`, `BR13.3`). Measured: stock `argparse` writes errors to stderr, exits 2, and echoes a non-ASCII argument. U9's parser overrides all three (`D1`). | Both streams are captured for: the model-free fixture; a stubbed full run; the six-rate command; `--help`; and argument errors, among them `--seed é`, `--color x`, and two commands combined. Each has empty stderr, ASCII stdout and exit 1, except `--help`, which exits 0. The control is a stock parser in a scratch child, which writes to stderr with status 2, so the test is shown to bite. |
| `NFR14.2` | **Non-ASCII model prose is rendered, not fatal** (decided `Q2`, option A, 2026-09-29). U2's `neutralise` renders any character at or above 128 as `\uXXXX`, so `render_untrusted` never raises on model text. `assert_ascii` stays strict for project-authored text. | Stub prose carrying an em dash, `≈` and `×` in `GOVERNED`, in the shown `UNGOVERNED` run, and in the `BR10.5` diagnostic. The run completes, stdout is ASCII, and it shows `\u2014`, `\u2248` and `\u00d7`. The control is project-authored text with `é`, which still raises. |
| `NFR14.3` | Colour is on the four tokens and the section rules only. With colour off (pipe, `NO_COLOR`, `TERM=dumb`, `--color never`), no SGR byte appears at all. The two paths are byte-identical apart from colour and in-place rewriting (`BR13.4`). | With SGR spans and carriage-return rewrites stripped from the pseudo-terminal output, it equals the piped output at the same world. A scan asserts that every SGR span wraps a token or a rule. Its control is a planted coloured detail line. |

### `NFR15` — Observability of a long run

| ID | Requirement | Verification |
|---|---|---|
| `NFR15.1` | Stage lines go to stdout, and each stage's start is written and flushed before its work begins, so the warehouse load and the gate sit inside an announced line (`BR4.1`). Every other unit's progress output is off (`BR4.5`). | A stub stage blocks until the test has read `[2/6]`'s start line from the pipe. The test fails if that line is not already there. Stderr is empty (`NFR14.1`). |
| `NFR15.2` | **Review R-1, carried forward.** The scoring run passes U9's progress callback to U7's `score_evaluation_set` as `progress_callback=`, with `report_progress=False`. It also passes the callback to the governed harness it builds. Each question prints one line on stdout, such as "[4/4] Scoring, question k of N", followed by its outcome. N is `len(EVALUATION_SET)` (`BR4.3`, `BR11.4`, `BR16.2`, Decided `Q6`). | A scoring run with a stub harness asserts exactly `len(EVALUATION_SET)` per-question lines on stdout, and an empty stderr. **It fails if the scoring run prints no per-question progress line**, which is what W4 step 7 as written would produce. The control drives the same scoring path without the callback, as a test-only call, and must yield zero per-question lines, so the assertion is shown to bite. |
| `NFR15.3` | Each ungoverned iteration writes its in-flight line and flushes it before its first model call. It ends with one of `BR4.3`'s four outcomes. On a fatal error, the error line is written before the ErrorBlock. | A stub transport blocks until the test has read "run k of 20". Separately, a fatal stub on iteration 3 shows "error: access_denied" for run 3, then the ErrorBlock. |
| `NFR15.4` | **The long silences are stated, not claimed away.** They are: the warehouse load, about 54 s; the gate, about 143 s; the whole six-rate command, which prints nothing for about 59 s (functional-spec open question); and one iteration. An iteration may make up to `TURN_CEILING` (8) round trips, each of up to `MAX_ATTEMPTS` (3) attempts, and each attempt is bounded only by botocore's 60 s connect and 60 s read defaults. These are **structurally accommodated, not mitigated**: every silence sits inside an announced line, but none is shortened. | The README's "what it costs to run" section states the three measured silences and the per-iteration bound. A README test asserts that the constants it names match U2's and U6's by name. The control is a planted mismatched figure. |

## Owed to other units

Assertions and changes this unit cannot make alone, in one place.

| Owed by | Assertion or change | Origin |
|---|---|---|
| U1, as `requirements.txt`'s owner | Pin `importlib_metadata==9.0.1` and `zipp==4.1.0`, and state in the header that the lock is regenerated on 3.11 and on 3.12. Made first at U9's code generation, under `BR16.2`'s one-at-a-time rule | `NFR11.2`, decided `Q1` |
| U1 | Consider setting mypy's `python_version` to the floor, 3.11. Until then, code generation runs `--python-version 3.11` explicitly. Recorded, not applied | `NFR10.1`, measured |
| U2 | `neutralise` renders non-ASCII as `\uXXXX`, with U2's tests updated in the same change. An addition to `BR16.2`'s approved list | `NFR14.2`, decided `Q2` |
| U2 | Its store writes a float without complaint. U9 guards its own boundary (`NFR1.3`); a guard in U2 is recommended, not applied | `NFR1.3`, measured |
| U6 | The transport leaves botocore's connect and read timeouts at 60 s. U9 states the bound (`NFR15.4`); U6 owns any change | `NFR15.4`, measured |
| U7 | The results writer replaces an existing file. U9's refusal covers the scoring command (`NFR4.5`); U7's writer is unchanged | `NFR4.5`, `BR12.5` |
| U8 | Its exports and `C15` fields (`BR16.2`), which `NFR5.1`, `NFR2.2` and `NFR4.4` assume are in place | `BR16.2`, decided `Q7`, `Q8`, `Q12` |
| Functional design | The `traceability.json` reverse-list citations of R-2, and W4 step 7's call text, which `NFR15.2` supersedes | review-01 R-1, R-2 |

**Received from other units.** Every obligation in `rules.md`'s table of 35 is honoured by a rule, and
the NFR-relevant ones are verified here:

- U7's fixture guard is `NFR4.4`, and its exclusive-create rule is `NFR4.5`.
- U8's completion-before-verification rule is `NFR4.3`.
- U8's owed end-to-end model-free test is `NFR9.8`, together with `BR15.1`.
- U8's README items are `NFR9.7`.

## Sources

- `aidlc/spaces/default/codekb/aidlc-trial/technology-stack.md` — the reverse-engineered baseline at
  `ace5e59`. It records one interpreter, 3.9.25, no lock and no test framework. It is stale: there are
  now 27 pins, pytest 9.1.1 and 546 default tests. It is cited for what it could not show. With no lock,
  there was no 3.11 install to observe (`NFR11.2`). With no model boundary, there was no credential
  chain to probe (`NFR8.3`).
- `../functional-design/rules.md` (111 rules, counted), `functional-spec.md` (W1–W7, S1–S2),
  `entities.md`, `functional-design-questions.md` (`Q1`–`Q12`, all decided, none reopened), and
  `reviews/review-01.md` (R-1, R-2).
- `<record>/inception/requirements-analysis/requirements.md` — `NFR1`–`NFR15`, `LC-2` as narrowed,
  `FR9.9`; `<record>/inception/user-stories/stories.md` `AC1.2.4` (60 s, kept by human decision `Q3` =
  B).
- `<record>/inception/contract-design/contract-summary.md` — `C1` as amended (four commands, the
  `--progress` flag, the closed exit register) and `C15` as amended (amendments 1–5), with the file
  rules and the read-failure policy.
- `<record>/construction/verification/nfr-requirements/` — the structure mirrored here, and its "Owed to
  other units" rows for U9.
- `aidlc/spaces/default/memory/team.md` and `project.md` — Testing Posture, Code Style, Deployment,
  Forbidden, Mandated and Corrections, including the no-JSON-float rule and the inherited-claim rule.
- **Built source read at `1b68411`:** `requirements.txt`, `pyproject.toml`, `.gitignore`, `README.md`,
  `tests/test_packaging.py`, `tests/harnesses/test_determinism.py` (check 61's environment and its
  1,500 s timeout), `tests/order_independence.py`, `meaninggate/foundations/model_client.py`,
  `run_record.py` and `output_vocabulary.py`, `meaninggate/harnesses/transport.py`, `ungoverned.py` and
  `governed.py`, `meaninggate/refusal_evaluation/scoring.py` and `results.py`,
  `meaninggate/synthetic_data/warehouse.py`, `manifest.py` and `generator.py`.
- **Executed under `/tmp/u9nfr/`:**
  - clean clones and fresh venvs on 3.11.15 and 3.12.13;
  - the default selection on 3.11.15 and on 3.12.13, run sequentially;
  - the six-rate parts, timed twice per interpreter, plus one run at batch size 4,000;
  - `mypy --python-version 3.11`, with its planted control;
  - `render_untrusted` on four strings;
  - the float probe against U2's store;
  - `ModelClient` against stub transports;
  - the credential chain under three environments;
  - stock `argparse`;
  - `git check-ignore` on six output paths.

## Assumptions & Open Questions

- **`Q1`–`Q4` were decided on 2026-09-29** with the recommended options. `NFR11.2`, `NFR14.2` and
  `NFR9.8` follow them. `Q4` keeps AC1.2.4's 60 s: code generation measures it, and stops to ask the
  human if it is exceeded.
- **No NFR is `N/A`.** All fifteen bind, several in a narrowed form. `NFR1` binds as "generates nothing,
  and prints nothing run-specific". `NFR5` binds as "computes nothing, and exits on U8's band check".
- **The 60 s margin is one machine's.** The figures come from one Linux host on two interpreters, with no
  other load, and they exclude U9's composition, which does not exist yet. A figure above 60.0 s at code
  generation is a finding for that gate. `AC1.2.4` was kept by the human at `Q3`, and this stage does not
  reopen it.
- **`KeyboardInterrupt` exits 1, not the conventional 130,** because `C1`'s register is closed at
  `{0, 1, 2}`. SIGTERM and SIGKILL are not intercepted. Either can leave a warehouse file, under the
  ignored `meaninggate-warehouse/`. That is accommodated by the directory being ignored, and it is not
  mitigated.
- **The warehouse claim leaves one residual race.** Two invocations with one identifier, meaning the
  same seed within the same second, are refused by the `x` claim, but only for the second to claim.
  This is recorded, not engineered further.
- **Two refusal kinds are added** to `entities.md`'s four `PreflightRefusal` kinds:
  `model_setting_invalid` (`NFR9.4`), and `scoring_results_exist` (`NFR4.5`). The first follows the
  construction-phase rule to validate every input at the system boundary. The second closes a gap
  between `BR11.3` and `BR12.5`. Neither changes a decided question.
