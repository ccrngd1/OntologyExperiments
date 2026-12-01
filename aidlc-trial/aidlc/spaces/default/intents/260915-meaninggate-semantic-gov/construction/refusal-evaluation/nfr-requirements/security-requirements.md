# Security and Quality Requirements — unit `refusal-evaluation`

This unit reads nothing but the governed harness. It writes the results file, and the scoring
run's completion record through U2's store, and nothing else. It makes no query, holds no
connection, and computes no figure. Its non-functional risk is almost entirely **measurement
integrity**: a scoring run that looks complete but is not, a fixture mistaken for a result, or a score
that cannot fail. Several requirements below exist because functional design's two reviews measured
exactly those failures.

This unit is kind `library`, so the four service-shaped NFR documents are not produced
(`produces_kinds`). The progress requirement that does bind, `NFR15`, is carried here.

## Carried from functional design, for this stage's reviewer to verify

Functional design ended READY at its final iteration. Its review-2 findings R1–R5 were then applied in
place, unreviewed, as `harnesses` did before it. They are:

| Finding | Where the repair lives |
|---|---|
| R1 — re-running onto an abandoned record reads as one valid run | `BR3.9`: the command refuses to start onto an existing record file; `NFR4.3` below |
| R2 — the `BR3.10` U6 obligations were imprecise and broke U6 checks 44–46 and 48 | `BR3.10` (1)–(2) rewritten; `NFR8.5` below. Rewritten again after this stage's review iteration 1 |
| R3 — U7 appending error iterations had to invent fields | `BR3.8`: the harness appends, U7 appends nothing; `NFR6.2` below |
| R4 — the exception mapping was not exhaustive | `BR2.4`: unlisted exceptions abandon the run; `NFR4.4` below |
| R5 — no owner for the run header | `BR3.2`: U9 builds it; U7 compares its own seed parameter with it; `NFR4.1`, `NFR4.2` below |

This stage's review iteration 1 then verified R1 and found residues in R2–R5 and in the `Q6`
rendering condition. Those were repaired in functional design, and two human decisions were taken:
`Q9` conditions the governed format line for evaluation questions (`BR3.10(5)`), and `Q10` has U8
catch a stale results file by identifier (`BR3.9`).

## Requirements

Each requirement inherits its inception `NFR{n}` and appends a sub-number.

### `NFR1` — Determinism of generation

| ID | Requirement | Verification |
|---|---|---|
| `NFR1.1` | The authored set is literal content in stable order, and its digest is part of the set identifier, so any edit to a question changes the identifier a result is traced to. | A test computes the set digest in a fresh interpreter and compares it with a committed literal constant, never one computed at import. A control edits one character in a copy and asserts the digest changes. That the identifier reaches the header's `question_text` is U9's assertion (owed, below). |
| `NFR1.2` | This unit generates no data. It writes the results file, and the completion record through U2's store, and nothing else. | AST scan: no generator, warehouse or file-write call outside the results writer, and exactly one `close_run` call, on the store instance passed in. Planted `open(..., "w")` and a second store construction are each flagged. |

### `NFR2` — Reproducibility of the governed answer

| ID | Requirement | Verification |
|---|---|---|
| `NFR2.1` | The scoring run introduces no variation of its own. Questions are posed in `question_identifier` order, one at a time, with no shuffling and no sampling. | A scripted harness records the order of `answer()` calls, and the test asserts it equals the set's order. |

The governed answer's identity across runs is the harnesses unit's and U8's. A scoring run is not
claimed to be reproducible: it makes live model calls.

### `NFR3` — Correctness of the governed answer

**`N/A` for this unit.** By human decision `Q4`, the canonical answer's correctness is verified by
U8's `VC-1` manifest diff on the full run, and shown beside the canonical entry only when the worlds
match (`Q6`). This unit reads no ground truth.

### `NFR4` — Auditability

| ID | Requirement | Verification |
|---|---|---|
| `NFR4.1` | `run_record_identifier` in the results file equals the scoring run's `C6` identifier, checked by an independent route: every `iteration_identifier` the harness returns starts with the header's `run_record_identifier`. | A test builds a scripted scoring run and asserts equality. A control builds the harness from one header and this unit from another, and asserts the refusal. |
| `NFR4.2` | `model_identifier` and `temperature` are copied from the header U9 built. `seed` is this unit's required parameter, compared with `header.seed` before any model call, and the parameter is what is written. | A control passes a seed parameter that differs from the header's, and asserts the refusal before the first `answer()` call. |
| `NFR4.3` | The scoring command refuses to start when the scoring record file already exists. It names the file and says to move it aside, not delete it, and opens the file with exclusive create. | U9's assertion (owed, below), because U9 opens the run before this unit is called. This unit's contribution is a characterisation test, labelled as expected to change when U2's reader is fixed: an abandoned five-iteration record plus a 45-iteration re-run is accepted by today's reader, which is the measured defect. |
| `NFR4.4` | Every exception from `answer()` is either mapped by `BR2.4` or abandons the run. Nothing unlisted is ever scored. | One fixture per mapped exception, plus a planted unknown exception that must abandon the run without a file. |
| `NFR4.5` | The results file carries each entry's question identifier and text verbatim. | A round-trip test compares the written file against the set. |

### `NFR5` — Six-rate fidelity

**`N/A`.** This unit computes no rates.

### `NFR6` — Ungoverned sample size

| ID | Requirement | Verification |
|---|---|---|
| `NFR6.1` | Every question is one distinct live call, with no cache and no replay. | A counting harness asserts exactly one `answer()` call per question, and a set of N questions yields N calls. AST scan: no file read of recorded responses. |
| `NFR6.2` | The scoring record holds exactly one iteration per question, whatever the outcome, and the harness appends it. This unit appends nothing. | A scripted run with one gate rejection, one turn-ceiling exhaustion and one retryable failure among 45 questions yields exactly 45 iterations and passes `C6`'s scoring-run invariant. AST scan: no `append_iteration` call in this unit. |

The ungoverned sample-size requirement proper is `harnesses`'. `NFR6` is carried here in the form
that binds a scoring run: one call per question, distinct, fully recorded.

### `NFR7` — Ungoverned variance expectation

**`N/A`.** This unit makes no ungoverned calls.

### `NFR8` — Test-run independence from model access

| ID | Requirement | Verification |
|---|---|---|
| `NFR8.1` | Validating the authored set (`W1`) and every default-path test of this unit need no model, no credentials and no network. | They run inside `harnesses`' check 61 child, with sockets refused and no AWS configuration. |
| `NFR8.2` | The scoring command and its live test are marked `live_model` and excluded from the default selection. | A collection test asserts they are absent from the default selection and present under `-m live_model`. |
| `NFR8.3` | Importing this unit constructs no client, opens no store and reads no clock. | A fresh-interpreter import with `boto3.client`, `time.time` and `datetime.now` patched to raise. A control plants an import-time clock read in a copy and asserts the test fails. |
| `NFR8.4` | The C14 fixture lives under `tests/`, its identifier starts `fixture-`, and it is never at the path the runner reads. | Assert its location and prefix. A control copies it to the runner path and asserts U9's reader refuses to render a `fixture-` identifier. That half is U9's assertion, and is recorded as owed. |
| `NFR8.5` | The five U6 obligations of `BR3.10` leave all 63 of U6's checks green. Checks 44–46 gain the refusal token and a token-less control (45's "Done." control included). Checks 48 and 52 gain the two glued-figure forms, and 48 gains `CO-197 points to` as an identifier control, while `CARC-197`, `CO-197`, `HS0007`, `v4.2` and `citation:UMP0002:1.0` stay non-figures. Check 56's turn-ceiling control asserts one `error` iteration and no `answered` one per run. The canonical governed prompt and the ungoverned prompt stay byte-identical. | U6's suite runs green after the change. Each updated check's new control is shown to fail against the pre-change code, except `rate=11.2`, which is already a figure today and is kept as a regression guard. A digest of both prompts for the canonical question is compared before and after. |

### `NFR9` — Clone-and-run

| ID | Requirement | Verification |
|---|---|---|
| `NFR9.1` | A clean clone contains no results file and no scoring record, and this unit adds no install step. Both files are written under an output directory U9 names. | `git ls-files` lists neither file name anywhere in the tree, and a control shows the same query finds the committed fixture. Whether that directory is ignored is U9's to decide (owed, below), consistently with `.gitignore`'s recorded decision that `run-record.jsonl` is deliberately *not* ignored so a reader can see it. |

### `NFR10` — Interpreter floor

| ID | Requirement | Verification |
|---|---|---|
| `NFR10.1` | The unit runs on Python 3.11 or newer in the project venv. | Covered by `harnesses`' check 61 child assertion, which runs the whole default selection. |

### `NFR11` — Dependency reproducibility

| ID | Requirement | Verification |
|---|---|---|
| `NFR11.1` | This unit adds no third-party dependency. | An import scan resolves every import to the standard library, `meaninggate`, or a pinned package. |

### `NFR12` — Data confidentiality

| ID | Requirement | Verification |
|---|---|---|
| `NFR12.1` | The authored questions name only the generated world's invented entities and codes, never a real patient, provider or payor. | A review obligation, plus a scan asserting no question contains a pattern shaped like an NPI, an SSN or a member ID. |
| `NFR12.2` | The results file (`C14`) carries no model prose, no credential and no provider message text. `C14` has no prose field, and the writer serialises only `C14`'s fields. The scoring record beside it does hold refusal prose, as `answer_value`; that prose is synthetic, so `DC-1` is not at risk. | A test plants a credential-shaped string in a scripted refusal's prose and asserts it is absent from the written file. |
| `NFR12.3` | Refusal prose returned by the harness is treated as data, never as instructions to this unit. | This unit reads only the returned type (`BR2.1`). An AST scan asserts that no `.prose` attribute is read anywhere in this unit. |

### `NFR13` — Test independence

| ID | Requirement | Verification |
|---|---|---|
| `NFR13.1` | This unit's tests pass in any order, and none makes a live call. | Reverse-order run in a fresh interpreter. |

### `NFR14` — Output portability

| ID | Requirement | Verification |
|---|---|---|
| `NFR14.1` | The scoring summary (`BR2.7`) is plain ASCII within eighty columns, split by expected behaviour, with gate catches counted separately. | Assert over the generated summary for a scripted run. |

### `NFR15` — Observability of a long run

| ID | Requirement | Verification |
|---|---|---|
| `NFR15.1` | Progress is printed to stderr once per question by this unit, silent by default and enabled explicitly. With 45 to 55 live calls, this is the longest silent stretch the project has. The harness's own progress line is off for a scoring run, or U9 builds the harness with `run_count` equal to the set size, so it never prints "run 45/3". | Assert one line per question when enabled, and an empty stderr when disabled. |

## Owed to other units

Assertions this unit cannot make, in one place. Each is recorded here so it is not lost.

| Owed by | Assertion | Origin |
|---|---|---|
| U9 | The set identifier, with its digest, reaches the header's `question_text` | `NFR1.1` |
| U9 | The header's `expected_model_call_count` equals the set size | `BR3.2` |
| U9 | The scoring command refuses an existing scoring record, names it, says to move it aside, and opens with exclusive create | `NFR4.3`, `BR3.9` |
| U9 | The results file and the scoring record are written under a named output directory; whether it is ignored follows `.gitignore`'s decision on `run-record.jsonl` | `NFR9.1` |
| U9 | Its reader refuses to render a `fixture-` identifier as a result, and never renders the fixture | `NFR8.4`, `BR3.7` |
| U9 | The canonical entry's `VC-1` verdict is shown only when seed and claim count match the full run's | `Q6`, `BR2.3` |
| U9 | The limit on causal claims after the refusal token is stated in its rendering | `Q8`, `BR2.1` |
| U9 | The split summary, with gate catches counted separately, is reproduced from the command's output, because `C14` has no reason field | `BR2.7`, `Q7` |
| U9 | The harness's own progress line is off, or `run_count` equals the set size | `NFR15.1` |
| U8 | `C14.run_record_identifier` equals the scoring record header's identifier; a mismatch is a finding | `Q10`, `BR3.9` |
| U8 | The completion record's `iteration_count` equals the iterations present | `BR3.9` |

None of these is yet in `C14`'s consumer notes. The two units' own requirements stages pick them up
from this table.

## Sources

- `aidlc/spaces/default/codekb/aidlc-trial/technology-stack.md` — the reverse-engineered baseline, which records zero third-party dependencies at the scan commit. That scan is now stale; `harnesses`' `tech-stack-decisions.md` tabulates how. This unit keeps the count unchanged.
- `../functional-design/rules.md` (25 rules), `functional-spec.md` (`W1`, `W2`, `S1`),
  `entities.md`, `functional-design-questions.md` (`Q1`–`Q8`), and `reviews/review-02.md` (R1–R9).
- `<record>/inception/requirements-analysis/requirements.md` — `NFR1`–`NFR15`, `FR11.*`.
- `<record>/inception/contract-design/contract-summary.md` — `C6`, `C13` and `C14` (both amended
  2026-09-28).
- `<record>/construction/harnesses/infrastructure-design/cicd-pipeline.md` — check 61, which this
  unit's default-path tests run inside.
- **Built source read**: `meaninggate/harnesses/governed.py`, `meaninggate/foundations/run_record.py`.

## Assumptions & Open Questions

- **Three NFRs are `N/A`**: `NFR3`, `NFR5` and `NFR7`. Each says why. The rest bind in a narrowed form
  that fits a scoring run.
- **Several assertions are U9's or U8's to make.** They are listed under "Owed to other units".
- **`BR3.10(2)` leaves one residual.** A number hyphen-joined to a lowercase word with no percent
  sign (`rate-11.2`) stays a non-figure. Closing it would also turn ordinary lowercase identifiers
  into figures.
- **`NFR8.5` changes reviewed U6 code.** It is listed as a requirement so that this unit's code
  generation cannot declare itself done with U6 red.
