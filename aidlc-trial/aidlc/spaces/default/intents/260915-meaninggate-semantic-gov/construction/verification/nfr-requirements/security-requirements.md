# Security and Quality Requirements — unit `verification`

This unit is the project's self-verification suite. It reads what U2 to U7 produce, compares it with
an oracle it never produces, and hands `C15`'s report to U9. It writes no file, makes no model call on
any default path, and holds no domain logic. Its non-functional risk is **verification integrity**.
The failure it exists to prevent is a check that stays green while proving nothing: a comparison of
one path with itself, a gate that cannot fail, a scan that walks only part of the tree, or a pin that
history cannot show preceding the change. Every requirement below says how its verification could
fail, and names the negative control that shows it can fail.

This unit is kind `library`, so the four service-shaped NFR documents are not produced
(`produces_kinds`). The runtime and progress requirements that do bind are carried here, under `NFR9`
and `NFR15`.

## Carried from functional design, for this stage's reviewer to verify

Functional design ended READY at iteration 1. Its three findings were applied in place after the
verdict and are unreviewed:

| Finding | Where the repair lives |
|---|---|
| R-1 (Major): the warehouse's `SET` loop binds `name` and `value` from `CONFINEMENT_SETTINGS`, which a scope-only scan would falsely flag | `BR9.2` permits names bound by a `for` target over a module-level name, and adds two planted controls. `NFR3.7` below |
| R-2 (Minor): `Q3` option A listed four envelope fields and 11 in total, against six and 13 after `C4`'s amendment | The dated note under `Q3`; `BR1.6` is authoritative. `NFR3.5` below |
| R-3 (Minor): `BR2.6`'s different-seed control was vacuous if the cohort identifier were fixed | `BR2.6` derives `GovernedClaimPathHandles` from each child's own world. `NFR2.2` below |

## Measured at this stage

Executed on 2026-09-28. Every probe ran under `/tmp/u8nfr/`, against a copy of the reference script,
never the file itself.

| Measurement | Result |
|---|---|
| Default selection, cache-free (`-p no:cacheprovider`, bytecode off) | 423 passed, 3 deselected, 392 s wall |
| of which: check 61's child re-running the default selection | 200 s |
| of which: U5's 20,000-claim fixture setup (`test_correctness.py`) | 94 s |
| U4's gate on one small world, per call, in U4's own tests | 2.1 s to 2.4 s |
| Spike stdout sha256 under `PYTHONHASHSEED` 0, 1, 2, 12345 and `random`; under `-I -B`; under Python 3.12.13 and 3.9.25; under a different file name | `096eb20d…1783ee7` in every case; stderr empty under `-I -B` |
| Spike blob in the index | `38a09ac95e3aeb7b0ca38eb51774977a5e6a5feb`, staged, in no commit |
| Spike lint findings under the project's ruff rules, if the exclusions were lifted today | 17: 12 `E741`, 3 `E501`, 2 `E702`. mypy reports none |
| `git rev-parse --is-shallow-repository` on a depth-1 clone | `true` |
| `git rev-parse --show-toplevel` on a source archive extracted inside another repository | the outer repository's root |
| `git status` on a scratch repository | rewrote `.git/index`. With `--no-optional-locks`, the index was untouched |
| The same default run's residue in the working tree | `.ruff_cache` (U1's ruff subprocess) and `__pycache__` under `meaninggate/` and `tests/semantic_layer/` (U5's child environment omits the bytecode flag). Removed after measuring |

## Requirements

Each requirement inherits its inception `NFR{n}` and appends a sub-number.

### `NFR1` — Determinism of generation

| ID | Requirement | Verification |
|---|---|---|
| `NFR1.1` | This unit generates no data and draws no randomness. The small gate worlds come only from U3's injector at `gate_fixture_seed`. No verification module, apart from the reference implementation (excluded by path), calls the global `random` module, `uuid`, or a clock. | AST scan over `meaninggate/verification/**`, with function-local calls included. Planted `random.random()`, `uuid.uuid4()` and `time.time()`, each placed inside a function body, must each be flagged. A scan that walked only module-level statements would miss all three. |
| `NFR1.2` | The oracle is read, never produced. No verification module imports U3's manifest accumulator, writer or serializer, or calls the generator to obtain a manifest (`BR1.2`). | AST scan covering both `import x` and `from x import y`, with a planted control of each form. The manifest's own independence from the semantic layer is U3's property and U3's tests. |

### `NFR2` — Reproducibility of the governed answer

| ID | Requirement | Verification |
|---|---|---|
| `NFR2.1` | The model-free claim path is evaluated three times, and each evaluation re-executes its queries against the engine (`BR2.5`). | A counting wrapper around the executor asserts three executions per metric, so one result compared with itself three times fails. A stub executor that returns rows in a different order on each call must make the row `FAIL`, naming the first differing field. |
| `NFR2.2` | Two child interpreters at one seed print byte-identical signature text, and a third at a different seed prints a different text. Each child derives its handles, the governed cohort identifier included, from its own generated world (`BR2.6`, review R-3). | Three subprocesses. The different-seed child is the control. The test also asserts that the cohort identifier appears in the children's output and differs between the two seeds, so a shared constant cannot pass. |
| `NFR2.3` | A claim-set signature is the sorted multiset of four-part provenances. Claim text, markers and prose are excluded (`BR2.1`). | Controls: equal provenance with different `claim_text` gives equal signatures; one changed `lineage_identifier` gives different ones; one duplicated claim gives a different signature, which proves it is a multiset and not a set. |
| `NFR2.4` | Prose identity is `REPORTED` from `prose_rendering_digest` only, and is never `PASS` or `FAIL` (`BR2.4`). | AST: the function that builds the row reads no `answer_value`. A report holding the row with differing digests has a `failed_count` unchanged by it. |
| `NFR2.5` | The live three-answer check is marked `live_model` and is absent from the default selection (`BR2.7`, `Q6`). | A collection test asserts that it is absent by default and present under `-m live_model`. |

### `NFR3` — Correctness of the governed answer

| ID | Requirement | Verification |
|---|---|---|
| `NFR3.1` | The four answer fields are compared exactly. Integers are the primary oracle and `repr` of the unrounded value the secondary. Root cause and accountable party are compared by identity (`BR1.4`, `Q2`). | Two controls. The string agrees but an integer differs: `FAIL`. The integers agree but the string differs: `FAIL` on that field. Either control passing would show the comparison was one-sided. |
| `NFR3.2` | The six definitions are diffed exactly and matched by name, never by position. An undefined value needs both sides undefined, with matching reasons (`BR1.8`). | Controls: the manifest's definitions reordered still `PASS`; one side undefined and the other defined gives `FAIL`; both undefined with different reasons gives `FAIL`. |
| `NFR3.3` | The correctness rows are proved able to fail. A mutated definition that changes at least one line's eligibility, run through a real executor, makes the governed-rate or six-definition row `FAIL` with a non-zero difference (`BR1.9`). | The control asserts first that the mutation changes a numerator or denominator. A mutation that changes nothing fails the control loudly, rather than passing vacuously. |
| `NFR3.4` | A manifest read failure is fatal and is never turned into a row. No verification module has a bare `except`, or an `except` of `Exception` or `BaseException` (`BR1.1`, `BR3.3`). | One fixture for each of U3's five typed read errors, asserting the exception propagates and no report exists. AST scan for broad handlers, with a planted `except Exception:` control. |
| `NFR3.5` | Every top-level manifest field actually present is either compared or listed as envelope, and the accounted count equals `field_count`. That is 11 as built today (U3's `MANIFEST_TOP_LEVEL_FIELDS`), and 14 once U3's change lands: `C4`'s two identity fields plus `manifest_identifier` (`BR1.6`, functional-design `Q3`, review R-2, this stage's `Q2`). | Controls: a planted extra field fails and is named; `field_count` off by one fails; an answer that states three of the four answer fields fails. Because the rule counts present fields, the `manifest_identifier` divergence recorded below fails loudly if the field appears, rather than passing silently. |
| `NFR3.6` | An empty metric population is `FAIL`, naming the metric, and never zero (`BR1.3`). | A world whose governed cohort has no eligible lines yields an undefined record. The row is `FAIL` and its detail says "undefined". |
| `NFR3.7` | The package-wide SQL-role scan implements `BR9.2` as fixed after review R-1. The allowlist is by role and asserted by set equality, and every allowlisted module holds at least one site. | The real `CONFINEMENT_SETTINGS` loop is not flagged. A call built from a function parameter is flagged, and so is a call built from a loop variable that iterates over a function parameter. A planted execute call in a scratch module is flagged. Removing the real site from an allowlisted module fails the non-vacuity assertion. |

### `NFR4` — Auditability

| ID | Requirement | Verification |
|---|---|---|
| `NFR4.1` | On a full run, every claim carries all four provenance parts, and every marker resolves to exactly one reference entry (`BR2.8`). | Three controls: an empty `lineage_identifier`; a marker that resolves to two entries; an unreferenced entry. Each is `FAIL` and names the claim or entry. |
| `NFR4.2` | Every claim is bound to a verified provenance. A field counts as compared only if a bound claim states it (`BR1.5`). | A planted claim whose provenance is not among the verified ones is named by its marker. An answer that omits the dollar figure compares 3 of 4 fields and fails. |
| `NFR4.3` | Every iteration and the completion record belong to the header's run, and model and temperature match the header on every line (`BR5.2`). | The E41 record is rebuilt (`BR5.5`), and the check reports five foreign iterations. A single well-formed record `PASS`es. The subject is this unit's check, not U2's reader, so the control holds when the reader is fixed. |
| `NFR4.4` | The completion record is present, and its `iteration_count` equals the iterations present (`BR5.3`). Received from U7's "Owed to other units", item 2. | E41 again: 45 declared against 50 present, with both numbers stated. A record with no completion reports "the run did not end normally". |
| `NFR4.5` | A present results file's `run_record_identifier` equals the scoring record header's. A mismatch, an absent scoring record, and a `fixture-` identifier at the runner's path are each `FAIL` (`BR7.4`, `Q4`). Received from U7's "Owed to other units", item 1. | Three controls, one per case, each naming both identifiers or the missing file, and the remedy. U7's committed fixture, read at its own path, `PASS`es this unit's reader (`BR7.6`). |
| `NFR4.6` | Every row has at least one detail line, its first detail line names what was compared against what, and no detail line begins with a token word (`BR1.7`, `BR11.2`). | Constructing a row with no details, or with a detail beginning `PASS`, raises. Each comparing row's first detail is asserted to name both sides. |
| `NFR4.7` | A row's state comes from U2's `derive_check_state`, never from a boolean, and `failed_count` counts `FAIL` rows only (`BR11.1`, `BR11.3`). | A report of only `PASS`, `SKIPPED` and `REPORTED` rows has `failed_count` 0. AST: no row state is assigned from a comparison expression. |

### `NFR5` — Six-rate fidelity

| ID | Requirement | Verification |
|---|---|---|
| `NFR5.1` | Each rate lies within ±1 point of its pinned figure. The figure is held as a decimal string, the rate as an exact rational, and the boundary is inclusive, with no float compared at the edge (`BR4.1`). | Planted records sit exactly 1 point away (`PASS`) and just beyond it (`FAIL`). A float comparison would misjudge at least one of the two. A 2-point shift fails only its own sub-result (`BR4.5`). |
| `NFR5.2` | The strict descending order is asserted separately. An undefined rate fails the ordering and never sorts as zero (`BR4.2`). | A swapped adjacent pair fails the ordering while every value stays inside its band. |
| `NFR5.3` | The spread ratio, computed exactly, lies in [2.87, 4.05], and is printed to two decimal places (`BR4.3`). | A planted spread outside the band fails only the spread sub-result. |
| `NFR5.4` | The shape row is `SKIPPED` on any world other than 20,000 claims, naming that default, while the exact diff runs at every size (`BR4.4`, `Q8`). The 20,000 is a literal in this unit, and a drift guard compares it with U3's `GenerationParameters.claim_count` default. | A 4,000-claim verification gives the shape row `SKIPPED` and the six-definition row evaluated. The drift guard fails if U3's default moves, because the band was calibrated at 20,000 and a moved default would otherwise apply it uncalibrated. |
| `NFR5.5` | The reference figures are read only from the pinned constants, which are proved from the script's stdout (`BR8.3`). | A subprocess run parses the six rates and denominators and asserts equality with the constants. 25.7 over 7.6, rounded, equals 3.38. Drift guards compare against U3's `REFERENCE_RATES` and `SPREAD_RATIO_BAND` by name. |

### `NFR6` — Ungoverned sample size

| ID | Requirement | Verification |
|---|---|---|
| `NFR6.1` | U2's `completed_run_invariant_errors` is applied to a complete full-run record, and every string it returns becomes a detail line (`BR5.4`). | Controls: a record with 19 ungoverned iterations, and a record with 22 iterations against an expected 23. Each is `FAIL`, with U2's message quoted. |
| `NFR6.2` | Every ungoverned iteration is exactly one of error, rated or no-rate. None is dropped, and retries are summed (`BR6.2`). `C15`'s three count invariants are checked when the observation is built. | A scripted record with 2 errors, 3 no-rate answers and 15 rated answers yields exactly those counts. An observation built with counts that do not sum refuses construction. |
| `NFR6.3` | Rates come only from U2's `extract_rate` (`BR6.3`). | AST: `answer_value` is read only as the argument of an `extract_rate` call, and no verification module imports the ungoverned harness. Planted controls: a regular expression applied to `answer_value`, and a harness import. |

### `NFR7` — Ungoverned variance expectation

| ID | Requirement | Verification |
|---|---|---|
| `NFR7.1` | The expectation is `NFR7`'s: the literals 5 and 5.0, never derived from an observation (`BR6.7`). | AST: both are assigned from a `Constant` node. A planted assignment from a function result is flagged. |
| `NFR7.2` | The distribution row is `REPORTED` and never counts in `failed_count`. The thesis outcome is `demonstrated`, `not_demonstrated` or `not_evaluated` (`BR6.8`, `BR6.9`). | A degenerate distribution (every rate 28.7) gives `not_demonstrated` with `failed_count` 0. Exactly 5 distinct values with a 5.0-point spread gives `demonstrated`, which proves the boundary is inclusive. Four distinct values give `not_demonstrated`. A model-free run gives `not_evaluated`. |
| `NFR7.3` | The statistics are exact decimals over rated runs only. `extract_rate` returns a float, which is converted through its `repr`. With no rated runs the four statistics are null, with a reason, and never zero (`BR6.4`). | A record with 0 rated runs gives nulls and a reason. The mockup's own range is the control. Rates 23.1 and 41.4 must give a spread of exactly 18.3. Float subtraction gives `18.299999999999997` (measured), so a float implementation fails. |
| `NFR7.4` | Histogram buckets follow `BR6.5`, and error and no-rate outcomes are never buckets. | The mockup's cases: 23.1 to 41.4 gives `22-26%` to `38-42%`; a degenerate 28.7 gives one bucket, `28-30%`. The bucket counts sum to `rated_run_count`. |
| `NFR7.5` | Governed iterations never enter the distribution (`BR6.1`), and engine row-order variance is counted separately (`BR6.6`). | Adding governed error iterations to a record leaves every distribution count unchanged. Two rated iterations with one query text and two rates count in `same_query_different_answer_count`. |
| `NFR7.6` | No public callable of this unit returns one ungoverned iteration as the result (`BR6.8`, `FR8.8`). | An inspection test over `meaninggate.verification`'s public surface: no callable's return annotation is a single `RunIteration` or a single answer value. |

### `NFR8` — Test-run independence from model access

| ID | Requirement | Verification |
|---|---|---|
| `NFR8.1` | Every default-path test of this unit needs no model, no credentials and no network, and runs inside check 61's child. This unit's child interpreters inherit the parent's environment, adding only what they need, so check 61's socket guard stays armed in its grandchildren. The one exception is the reference script's run under `-I` (`D4`). The script imports only `random` and `dataclasses`, so the exception costs nothing. | A test runs this unit's child helper under a planted guard environment and asserts that the grandchild reports the guard class as `socket.socket`. A helper that rebuilt the environment from nothing, as check 61 itself does, would fail it. |
| `NFR8.2` | The only live check of this unit is `BR2.7`'s, and it carries `live_model`. | Collection test, shared with `NFR2.5`: every other U8 test is in the default selection. |
| `NFR8.3` | Importing `meaninggate.verification` constructs no client, reads no clock, and leaves neither the harness packages nor the reference implementation in `sys.modules` (`BR9.3`, `BR8.2`). | A fresh interpreter with `boto3.client`, `time.time` and `datetime.datetime.now` patched to raise. The control is a scratch copy with a planted import-time clock read, and the test must fail on it. |
| `NFR8.4` | The model-free verification path (`W2`) constructs no model client anywhere. | `W2` runs over a small world with client construction patched to raise and sockets refused, and produces a report whose thesis outcome is `not_evaluated`. |

### `NFR9` — Clone-and-run

| ID | Requirement | Verification |
|---|---|---|
| `NFR9.1` | This unit writes no file and adds no install step (`BR11.5`). | AST scan: no `open` in a write, append or exclusive mode, no `Path.write_text` or `write_bytes`, no `os.replace`, and no `tempfile`, in verification modules. A planted control of each is flagged. |
| `NFR9.2` | The ancestry check (`BR8.5`) never fails on a clone that cannot answer. It skips, naming the reason, when: `git` is not on `PATH`; the root is not a git work tree; `--show-toplevel` is not this repository's root; the clone is shallow; or the pin commit is not yet in history and the file is pristine. It fails only on a real violation. | Scratch repositories under `tmp_path`, with the check taking the root as a parameter. Pin then rename: `PASS`. File modified in a commit before the pin: `FAIL`. One commit holding both the pin and the change: `FAIL`, the reflexive-ancestor case `Q1` rejected. Working-tree modification with no pin commit: `FAIL`. Depth-1 clone: skip. Archive: skip. Archive inside another repository: skip, because the toplevel is the outer repository's, as measured. |
| `NFR9.3` | The ancestry check never writes to the repository. Every git call goes through one helper, which passes `--no-optional-locks` and `-C <root>` and uses read-only plumbing. | In a scratch repository, the bytes and mtime of `.git/index` are unchanged after the check. Measured: plain `git status` rewrites the index. AST: one `subprocess` call site for git, in the helper. |
| `NFR9.4` | **Decided `Q1` (option A, 2026-09-28).** This unit's default-path tests use small worlds and planted records only, and add at most 120 s to one default pass, which is at most 240 s once check 61's re-run is included. Running the verifier end to end on the default 20,000-claim world is owed to U9's model-free command test. | Wall time is measured cache-free at code generation, with and without this unit's tests, and stated in the code summary. Exceeding the budget is a finding at that gate. No timing assertion enters the suite, because one would fail on a slower machine that is working correctly. |
| `NFR9.5` | In any tree state, exactly one of the two reference paths exists, and the pin runs whichever does (`BR8.1`). | Controls in a scratch tree: both paths present fails; neither present fails. |

### `NFR10` — Interpreter floor

| ID | Requirement | Verification |
|---|---|---|
| `NFR10.1` | This unit runs on Python 3.11 or newer in the project venv. | Covered by check 61's child assertion over the whole default selection. |
| `NFR10.2` | The pin runs under `sys.executable` only. That the digest does not depend on the interpreter is evidence, not a suite check. | Measured at this stage under 3.12.13 and 3.9.25, five hash seeds, `-I -B` and a different file name, all `096eb20d…`. Restated in the code summary rather than asserted, because 3.9 is below the floor and is not a supported runtime. |

### `NFR11` — Dependency reproducibility

| ID | Requirement | Verification |
|---|---|---|
| `NFR11.1` | This unit adds no third-party dependency, and `requirements.txt` keeps its 27 pins unchanged. The shuffle is standard library (`D1`). `pytest-randomly` 5.0.0 and `pytest-random-order` 1.2.0 were both confirmed on PyPI on 2026-09-28, and neither is adopted. | An import scan over verification modules and this unit's tests resolves every import to the standard library, `meaninggate`, `pytest`, or a pinned package. `test_packaging.py`'s full-pin assertion still holds. |
| `NFR11.2` | `git` is a prerequisite of one check only, and never of the default run. Its absence skips that check, naming `git`. | The check runs with a `PATH` that has no `git`, and asserts a skip whose reason names it. |

### `NFR12` — Data confidentiality

| ID | Requirement | Verification |
|---|---|---|
| `NFR12.1` | This unit's fixtures — the E41 rebuild, planted records, stub answers and scratch repositories — use invented identifiers only. The scratch repositories use a fixed throwaway identity with `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_CONFIG_NOSYSTEM=1`, so the developer's name, email, signing configuration and hooks never reach a fixture. | A scan asserts that no fixture string is shaped like an NPI, an SSN or a member ID. A scratch commit's author is asserted to be the throwaway identity. |
| `NFR12.2` | No row carries model prose, credentials or provider message text. Error iterations are counted by `error_class`, and prose is read only through `extract_rate`. | A planted credential-shaped string in an ungoverned `answer_value` is absent from every row's name, expected, observed and detail text. |
| `NFR12.3` | Governed prose and `C14` question text are treated as data, never as instructions. This unit reads claim sets and digests, not prose, and does not render question text, which is U9's job. | AST: no `.prose` read, and no `answer_value` read outside an `extract_rate` call (shared with `NFR6.3`). |

### `NFR13` — Test independence

| ID | Requirement | Verification |
|---|---|---|
| `NFR13.1` | This unit's tests pass in any order. | A reverse-order run in a fresh interpreter, as U6 and U7 do, plus both runs of the order-independence command. |
| `NFR13.2` | The shuffle (`D1`) reorders, reproducibly, and never touches the global random stream. There is no per-test reseeding (`BR9.5`). | In a child: collection under seed S, run twice, gives an identical order that differs from file order; seed S′ gives a different order; the multiset of node IDs is unchanged. A planted test asserting that `random.getstate()` equals its import-time value passes under the shuffle. A planted reseeding variant of the hook must make that test fail. |
| `NFR13.3` | The order-independence command runs the default selection twice, under two recorded seeds. It prints each seed before its run, and exits non-zero, naming the seed, if either run fails (`BR9.5`, `D2`). Expected cost is about twice one default pass: roughly 13 minutes on the measuring machine. | The command is invoked explicitly at code generation, and both runs are recorded. A collection test asserts that it is not a member of the default selection. |
| `NFR13.4` | The reference script is never imported. It runs only as a subprocess, by path (`BR8.1`, `BR8.2`). | AST scan over `meaninggate/**` and `tests/**`: no `Import`, `ImportFrom`, `importlib` or `runpy` naming it. A fresh interpreter imports `meaninggate.verification` and has no key for it. A planted `importlib.import_module` literal is flagged. |
| `NFR13.5` | Importing every package module, the reference excepted, leaves the global random state unchanged and constructs no client (`BR9.4`). | A fresh interpreter records the state before and after. A planted import-time reseed in a scratch module is detected. |
| `NFR13.6` | The register's child run (`BR10.1`) never re-enters the default selection. Check 61 is the one registered gate whose body spawns the default selection, and its control is inline. The register child therefore collects it but does not run it, and the default selection runs it. The register loader refuses any runnable entry whose node ID is in a committed literal set of default-selection-spawning nodes. Today that set has one member, check 61's node ID, `tests/harnesses/test_determinism.py::test_default_selection_needs_no_credentials_or_network`, matched exactly. It is an explicit list, not an AST inference: a new spawning check must be added to it, and `BR10.2`'s completeness rule makes that addition visible. | Without this, `BR10.1` runs check 61, whose child runs `BR10.1`, which runs check 61 again. That recursion is bounded only by check 61's 1,500 s timeout. The control is a planted register naming check 61 as runnable, which must be refused before any child starts. |
| `NFR13.7` | This unit's child processes leave no cache in the working tree. Every Python child runs with `-B`, every pytest child with `-p no:cacheprovider` and a `--basetemp` under `tmp_path`, and any ruff child with `--no-cache`. | A scan of this unit's subprocess argument lists. The before-and-after cache listing of the working tree is recorded at code generation. Of the residue measured today, the ruff cache goes with U1's guard test, which this unit deletes in the rename change (`BR8.7`). The `__pycache__` is owed to U5, as listed below. |

### `NFR14` — Output portability

| ID | Requirement | Verification |
|---|---|---|
| `NFR14.1` | Every row string — name, expected, observed and each detail line — is printable ASCII, with no newline or control character. Wrapping to 76 columns at indent 14 is U9's. | Constructing a row with a non-ASCII character or an embedded newline raises. Planted `é` and `\n` controls. |
| `NFR14.2` | Figures in rows are formatted by this unit in fixed forms, for example the spread to two decimal places, so U9 prints them and never computes them (`BR4.3`, `C15`). | Asserted over the detail strings of a planted shape row. |

### `NFR15` — Observability of a long run

| ID | Requirement | Verification |
|---|---|---|
| `NFR15.1` | Runtime verification prints one progress line to stderr at each row boundary. It is silent by default, enabled explicitly, ASCII, and at most 80 columns, in the `report_progress` pattern of U4, U5 and U6. The same flag is passed to U4's gate, so its stage-boundary lines appear during the four gate runs, which are the longest stretch in this unit. | Enabled, the output has one line per emitted row, plus the gate's own lines. Disabled, stderr is empty. Every line is ASCII and at most 80 columns. |

## Owed to other units

Assertions this unit cannot make, in one place.

| Owed by | Assertion | Origin |
|---|---|---|
| U9 | Append the full run's completion record before invoking verification. Otherwise every full run fails `BR5.3`. | `BR5.3`, `NFR4.4` |
| U9 | A test of the model-free command runs the verifier end to end on the default 20,000-claim world, so the shape row is seen evaluated rather than `SKIPPED` | `NFR9.4`, decided `Q1` |
| U9 | The README documents the order-independence command, its two seeds and its cost | `NFR13.3`, `D2` |
| U9 | Wrap detail lines to 76 columns at indent 14. This unit emits single-line ASCII. | `NFR14.1`, `C15` |
| U9 | Map `failed_count` and `thesis_outcome` to the three exit statuses, and decide the model-free exit status | `BR6.9`, `AC3.4.5` |
| U3 | Add the two identity fields and the drift guard, as `C4`'s additive amendment, at this unit's code generation | `BR1.4`, `Q2` |
| U3, as `C4`'s owner | Write `manifest_identifier`, which `C4` declares but the built manifest omits (11 fields, measured), in the same change as the two identity fields. `BR1.6` lists it as envelope. The manifest then carries 14 top-level fields | `NFR3.5`, decided `Q2` |
| U5 | `tests/semantic_layer/_support.py` starts a child without the bytecode flag, which writes `__pycache__` into the tree. The directory is gitignored, so this is hygiene rather than a gate. | `NFR13.7`, measured |
| User Stories | The wording amendments to `AC9.2.2` (the executor and the loader) and `AC3.2.5` (a live run's three governed answers) | `BR9.2`, `BR2.7` |

**Received from other units.** U7's "Owed to other units" table lists two items for U8. Item 1, the
`C14` identifier match, is `NFR4.5`. Item 2, the completion `iteration_count`, is `NFR4.4`.

## Sources

- `aidlc/spaces/default/codekb/aidlc-trial/technology-stack.md` — the reverse-engineered baseline,
  scanned at `ace5e59`, which records one interpreter (3.9.25), zero third-party libraries and no test
  framework. It is stale. The current state is 27 exact pins and pytest 9.1.1. This unit keeps the
  count unchanged (`NFR11.1`). Its note that the spike imports only `random` and `dataclasses` is what
  makes `D4`'s isolated run safe.
- `../functional-design/rules.md` (68 rules, including the post-verdict `BR9.2` and `BR2.6`),
  `functional-spec.md` (`W1`–`W6`, `S1`–`S3`), `entities.md`, `functional-design-questions.md`
  (`Q1`–`Q8`, all decided), and `reviews/review-01.md` (R-1 to R-3).
- `<record>/inception/requirements-analysis/requirements.md` — `NFR1`–`NFR15`, `FR8`, `FR12`.
- `<record>/inception/contract-design/contract-summary.md` — `C4` and `C15` (amended 2026-09-28),
  `C6`, `C14`, the file rules and the read-failure policy.
- `<record>/construction/refusal-evaluation/nfr-requirements/security-requirements.md` — its "Owed to
  other units" table; `<record>/construction/harnesses/nfr-requirements/` — `NFR2.1`, `NFR6.2`,
  `NFR7.4` and `NFR7.5`, which place their halves on this unit.
- `aidlc/spaces/default/memory/team.md` and `project.md` — Testing Posture, Code Style, Forbidden,
  Mandated and Corrections.
- **Built source read:** `pyproject.toml`, `requirements.txt`, `tests/test_packaging.py`,
  `tests/harnesses/test_determinism.py` (checks 61 and 62), `tests/semantic_layer/_support.py`,
  `meaninggate/ontology/gate.py`, `meaninggate/foundations/run_record.py`, `answer_extraction.py`,
  `output_vocabulary.py`, `meaninggate/synthetic_data/parameters.py`, `warehouse.py`,
  `meaninggate/refusal_evaluation/results.py`.
- **Executed under `/tmp/u8nfr/`:** the default selection, timed; the spike copy under five hash seeds,
  two interpreters and `-I -B`; ruff and mypy over the spike copy; git on full, shallow, archived and
  nested scratch repositories; a prototype of the `D1` shuffle under pytest 9.1.1.

## Assumptions & Open Questions

- **`Q1` and `Q2` are decided** (2026-09-28, recommended options), in `nfr-requirements-questions.md`.
- **No NFR is `N/A`.** This unit is the spine, and all fifteen bind, several in a narrowed form: `NFR1`
  binds as "generates nothing", and `NFR10` as a floor already covered by check 61.
- **The 120 s budget is an estimate, not a measurement.** It is built from U4's per-call gate time on
  small worlds, the number of verifications this unit's tests run, and the register child's reruns of
  other units' controls. The register child is the largest unknown.
- **`NFR13.6` narrows `BR10.1`'s "every named test ... passes" for one entry.** Check 61 still runs,
  in the default selection itself, rather than a second time inside the register child. This is a
  termination fix, not a relaxation: the check-61 pass the register relies on is the same session's.
- **`C4` and the built manifest disagree on `manifest_identifier`.** Found at this stage by reading
  `meaninggate/synthetic_data/manifest.py` against `C4`'s field list. The human decided that U3 writes
  it (`Q2`), so the built code comes into line with the contract and `C4`'s text is unchanged.
- **`NFR8.1` inherits the parent's environment on purpose**, so a guard armed by check 61 survives into
  grandchildren. The cost is that a developer's ambient `AWS_*` variables also reach this unit's
  children. `NFR8.3` and `NFR13.5` assert that no client is constructed, so those variables are never
  read.
