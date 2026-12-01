# Security and Quality Design — unit `refusal-evaluation`

This unit is kind `library`. Its one non-functional risk is **measurement integrity**: a scoring run
that looks complete but is not, a score that cannot fail, or a fixture mistaken for a result. Each
design item below answers one or more `NFR` sub-requirements in `security-requirements.md`, and
names the check that proves it. The four service-shaped design documents are not produced
(`produces_kinds`). The progress design that binds a library is `SD7`.

Nothing here opens a network connection, holds a credential, or builds a SQL string. The model
call happens inside the governed harness (U6), which this unit only calls.

| Item | Pattern | Answers |
|---|---|---|
| `SD1` | One keyword-only entry point that checks every precondition before the first model call | `NFR4.1`, `NFR4.2`, `NFR8.3`, `NFR2.1` |
| `SD2` | One total classifier: a closed table from returned type or exception type to `observed` | `NFR4.4`, `NFR6.2`, `NFR12.3` |
| `SD3` | Two independent routes to the run's identity | `NFR4.1`, `NFR4.2` |
| `SD4` | Close the record, then write the results file atomically, by hand, to `C14`'s field list | `NFR1.2`, `NFR4.5`, `NFR12.2`, `NFR9.1` |
| `SD5` | The authored set as a pure data module, pinned by a committed digest | `NFR1.1`, `NFR12.1`, `NFR13.1` |
| `SD6` | Opt-in by marker, with nothing at import | `NFR8.1`, `NFR8.2`, `NFR8.3`, `NFR8.4`, `NFR10.1`, `NFR11.1` |
| `SD7` | Progress and the split summary as presentation, never as record | `NFR14.1`, `NFR15.1` |
| `SD8` | The five U6 changes of `BR3.10`, each confined to one site | `NFR8.5`, `NFR6.1` |

## `SD1` — One entry point, every precondition before the first call

```python
def score_evaluation_set(
    *, harness: GovernedAnswering, store: RunRecordStore, header: RunRecord,
    seed: int, claim_count: int, clock: Callable[[], str],
    results_path: Path, report_progress: bool = False,
) -> ScoringOutcome: ...
```

- **Keyword-only, and `seed` and `claim_count` have no default** (`BR3.5`, `Q2`). A caller can't
  forget them, and they can't be passed in the wrong order.
- **`GovernedAnswering` is a `Protocol`** with the single method `answer(question: str)`. U7 depends
  on `C13`'s one method, not on the harness class. Tests pass a scripted double that satisfies the
  protocol and needs no model.
- **Preconditions run in this order. Each raises `ScoringRefused`, naming the rule, before any
  `answer()` call:**
  1. `W1` validates the set, including the digest (`SD5`).
  2. `header.command_name` is `SCORING_RUN`.
  3. `seed == header.seed` (`SD3`).
  4. `header.expected_model_call_count == len(EVALUATION_SET)`.
  5. `store.path.name == "refusal-evaluation-run-record.jsonl"`, and `results_path` is a different
     path, named `refusal-evaluation-results.json` (`BR3.9`).
- **U7 doesn't check whether the scoring record already existed.** U9 opened the run before calling
  U7, so the file always exists by then. The start-time refusal, and its "move it aside" message,
  are U9's (owed, `NFR4.3`).
- **Questions are posed strictly in `question_identifier` order, one at a time** (`NFR2.1`). A plain
  `for` loop over the data module's tuple: no sorting at runtime, no concurrency, no sampling.
- **`clock` is called exactly twice:** once for the completion record's `completed_at`, and once for
  `scored_at`. The harness calls its own clock once per iteration (harnesses `SD6`).

**Check.** A scripted harness records each `answer()` call, and the test asserts the calls come in
the set's order. For each precondition, a control breaks it and asserts `ScoringRefused` with zero
`answer()` calls.

## `SD2` — One total classifier

A single function turns each call's outcome into an `observed` value. It never reads `.prose`
(`NFR12.3`).

| `answer()` returns or raises | `observed` | Continue? | Summary bucket |
|---|---|---|---|
| returns `GovernedRefusal` | `refused` | yes | by expectation |
| returns `GovernedAnswer` | `answered` | yes | by expectation |
| `GovernedAnswerRejected` | `error` | yes | gate catch (`BR2.8`) |
| `GovernedTurnCeilingExhausted` | `error` | yes | other error |
| `ExecutionError`, `TraversalError` | `error` | yes | other error |
| `GovernedRunFailed`, `error_class` in `RETRYABLE_ERROR_CLASSES` | `error` | yes | other error |
| `GovernedRunFailed`, fatal class | — | **abandon** | — |
| anything else | — | **abandon** | — |

- **The five `error` rows are named `except` clauses, and no other handler exists.** There is no
  `except Exception` and no bare `except`. "Anything else" is simply never caught, so it propagates
  with its own traceback. The fatal-class row re-raises the caught `GovernedRunFailed` unchanged.
  The project's `ruff` selection catches a bare `except` (`E722`) but not `except Exception`
  (`BLE001` isn't selected, and this unit doesn't widen the project config), so the AST scan below
  is the enforcing check.
- **Abandonment writes nothing:** no completion record and no results file. The record then reads as
  a crashed run (`is_complete` is `False`), which is the honest state (`BR2.6`). The error iterations
  the harness already appended stay in it.
- **`verdict` is a pure function of `expected_behaviour` and `observed`** (`BR2.2`). It's a
  four-line match with no other input, and an `error` is always `not_met`.
- **No iteration is appended here** (`BR3.8`). Every `error` row relies on the harness having
  appended its own iteration first (`SD8`, obligation 4).

**Check.** One fixture per row, each raised or returned by the scripted harness. A planted
`KeyError` must propagate and leave no results file. An AST scan asserts that the unit has no
`except Exception`, no bare `except`, no `.prose` attribute access, and no `append_iteration` call.

## `SD3` — Two independent routes to the run's identity

A value copied from the header and then compared with the header can only pass. So each identity
check compares two things that reach U7 by different routes (project testing rule).

- **Seed.** The `seed` parameter comes from U9's command-line argument. `header.seed` comes from the
  header U9 built. They're compared in `SD1` step 3, and the **parameter** is what gets written.
- **Run identifier.** Every `GovernedAnswer` and `GovernedRefusal` carries an `iteration_identifier`,
  which the harness stamps from its **own** header. U7 asserts that each one starts with
  `header.run_record_identifier + ":"`. A mismatch means the harness was built from a different
  header than the one U7 was handed. U7 then raises `ScoringRefused` straight away, and it's treated
  as an abandonment.
- **Model and temperature** are copied from the header. They aren't identity checks: U2's
  `append_iteration` already refuses an iteration whose model or temperature differs from the
  header's (U2 `BR1.13`).

**Check.** One control per route: a mismatched seed parameter, and a harness built from a second
header. Each is refused, and no results file is written.

## `SD4` — Close the record, then write the results atomically

- **Order.** After the last entry, U7 calls `store.close_run(RunCompletion(...))`, with
  `iteration_count = len(EVALUATION_SET)`, on the **same store instance** the harness appends to.
  U9 constructs that one store and hands it to both. Only after the close succeeds does U7 write
  the results file. If the write then fails, the record is complete and there is no results file.
  U8 reports that as absent, which is true.
- **Serialisation.** A `dict` is built by hand with exactly `C14`'s eight top-level keys, and each
  entry has exactly its eight keys (`D2`). It's written with `C14`'s cross-cutting settings:
  `ensure_ascii`, `sort_keys`, separators `(",", ":")`, a `"\n"` newline and a trailing newline.
  - Before serialising, a recursive walk asserts that no value is a `float` (project rule on
    persisted floats).
  - `temperature` stays the header's decimal string.
- **Atomic write** (`D3`):
  1. Write to a temporary file in `results_path.parent`, then flush and `os.fsync`.
  2. `os.replace` it onto the target.
  3. On any exception, unlink the temporary file and re-raise.
  - A stale results file from an earlier run is overwritten on success. It's never guarded at start
    (`Q10`): U8 detects a leftover by matching identifiers.
- **Only `C14`'s fields leave the process** (`NFR12.2`). The in-process `ScoredEntry` carries the
  gate-catch flag the summary needs, and the writer never serialises it.

**Check.**
- A round trip: parse the written file, and compare its entries' identifiers and texts with the set
  (`NFR4.5`).
- Key sets are compared as exact sets.
- A planted `float` in a copy is refused.
- A planted credential-shaped string in a scripted refusal's prose is absent from the file.
- An AST scan finds exactly one `open` for writing (the temporary file) and exactly one `close_run`,
  called on the `store` parameter.
- `git ls-files` lists neither output file (`NFR9.1`). Whether those paths are ignored is U9's
  decision, since U9 names the directory, and it must be consistent with `.gitignore`'s recorded
  choice to leave `run-record.jsonl` visible.

## `SD5` — The set as data, pinned by a committed digest

- `meaninggate/refusal_evaluation/questions.py` holds the literal tuple `EVALUATION_SET` of frozen
  `EvaluationQuestion` records, plus two literals: `EVALUATION_SET_VERSION` and
  `EVALUATION_SET_DIGEST`.
  - The digest literal is written by hand, **never computed at import**. Otherwise the
    fresh-interpreter comparison would compare the function with itself.
  - The canonical entry's text is `CANONICAL_QUESTION`, imported from U6 (`BR1.4`).
- **The digest function** is SHA-256 over the canonical JSON of the set: the same settings as `SD4`,
  a list of each entry's six authored fields in set order, with enumerations as their string values.
- **`evaluation_set_identifier()`** returns
  `f"refusal-evaluation-set:v{EVALUATION_SET_VERSION}:sha256:{digest}"`. U9 puts it into the
  header's `question_text` (owed).
- **Editing a question without updating the digest fails `W1`**, which names the new digest. The
  edit then becomes a reviewable two-line diff, and it changes every later result's identifier.
- **`NFR12.1`.** `W1` also rejects any question text that contains a ten-digit run (NPI-shaped), an
  SSN-shaped `ddd-dd-dddd`, or a member-identifier shape. The authored vocabulary check (`BR1.6`)
  stays a review obligation.

**Check.**
- A fresh interpreter computes the digest and compares it with the literal.
- A control changes one character in a copied set and asserts that the digest changes and `W1`
  fails.
- A second control plants an NPI-shaped number in a copy.

## `SD6` — Opt-in by marker, nothing at import

- **Default path.** `W1` and every scorer test use the scripted `GovernedAnswering` double. They
  run inside harnesses check 61's child process, with sockets refused and no AWS configuration
  (`NFR8.1`, `NFR10.1`).
- **The one live test** is marked `live_model`, and the existing
  `addopts = "-ra -m 'not live_model'"` already deselects it (`NFR8.2`). The command itself is
  U9's (`D5`).
- **Imports.** Module level holds only constants, dataclass and enum definitions, and the data
  tuple. No client, store, clock, file or environment read happens at import (`NFR8.3`).
- **Dependencies.** Standard library, `meaninggate.foundations`, `meaninggate.harnesses.governed`
  and `meaninggate.harnesses.question`, plus the two tool-error types from `semantic_layer` and
  `ontology` (`NFR11.1`). The harness package's lazy `__init__` means none of these loads the
  ungoverned harness or the transport adapter.
- **The fixture** (`BR3.7`) is `tests/refusal_evaluation/fixtures/refusal-evaluation-results.json`.
  Its identifier starts `fixture-`. It's generated once by the writer from a scripted run, and a
  test asserts that the committed bytes equal a fresh generation, so the fixture can't drift from
  the writer.

**Check.**
- An import-graph walk from `meaninggate.refusal_evaluation` asserts that
  `meaninggate.harnesses.ungoverned` and `meaninggate.harnesses.transport` never load.
- A fresh-interpreter import runs with `boto3.client`, `time.time` and `datetime.datetime.now`
  patched to raise. A copy with a planted import-time clock read fails the same test, which proves
  the test isn't vacuous.
- A collection test asserts that the live test is absent from the default selection and present
  under `-m live_model`.

## `SD7` — Progress and the summary as presentation

- **Progress.** When `report_progress` is on, U7 writes one line per question to stderr, truncated
  to 80 columns: `[evaluation] question {i}/{n} {question_identifier} {observed}`. When it's off,
  U7 writes nothing (`NFR15.1`). U9 builds the scoring harness with `report_progress=False`, so the
  harness's own `run {k}/3` line never appears (owed).
- **Summary.** `ScoringOutcome` carries the written path, the run identifier, and a `ScoringSummary`:
  - for answer-expecting entries: `met` and `not_met`;
  - for refuse-expecting entries: `met`, `not_met`, and within `not_met`, `gate_catches` and
    `other_errors`;
  - the canonical entry's `observed` and `verdict`.

  `render_scoring_summary()` returns plain ASCII lines of at most 80 columns (`NFR14.1`, `BR2.7`),
  and U9 prints them. It never prints a single combined total.

**Check.** Progress: one line per question when on, empty stderr when off. The rendered summary is
ASCII, at most 80 columns, and contains both expectation groups. A control summary for an
always-refusing harness shows 0 met among answer-expecting entries.

## `SD8` — The five U6 changes, each at one site

These are made in U7's code generation. U6's 63 checks stay green and are updated only where named
(`NFR8.5`).

| Obligation | Single site | Checks changed |
|---|---|---|
| (1) Refusal token | `REFUSAL_TOKEN = "CANNOT ANSWER:"`. `is_refusal(prose)` now also requires `prose.lstrip().startswith(REFUSAL_TOKEN)` | 44–46 gain the token plus a token-less control; 45's "Done." control gains the token |
| (5) Conditioned format line | `EVALUATION_FORMAT_INSTRUCTION`, which carries the token instruction. `_render_prompt` uses it in place of `ANSWER_FORMAT_INSTRUCTION` only when the question is not canonical. It isn't a member of `GOVERNED_CONSTRAINT_CLAUSES` (46 keeps length 2) | New: a digest of the canonical governed prompt and of the ungoverned prompt, pinned before and after |
| (2) Glued figures | Two branches in `_figure_tokens`, before the identifier skip: a closed `CURRENCY_CODES = ("USD", "EUR", "GBP")` prefix with an optional `K`/`M`/`B`, and a `:` join to a lowercase word of two or more letters that isn't itself glued to an identifier character | 48 gains both forms, plus `CO-197 points to` as an identifier control; 52 gains the glued forms |
| (3) Error class | `GovernedRunFailed.__init__(message, error_class)`. `_record_failure` passes the class it already computed | None |
| (4) Self-appended errors | A single private `_record_error_iteration(...)`, called before the rejection raise, before the ceiling raise, and in a narrow `except (ExecutionError, TraversalError)` around the tool call that appends and then re-raises. `error_class=None`, `answer_value=None`, and the real `provider_request_identifier` of the response that led to the failure. `ExecutionError` and `TraversalError` are added to `governed.py`'s existing `executor` and `traversal` import lines | 56's ceiling control now expects one `error` iteration and no `answered` one per run. The ceiling message's "was not recorded" becomes "was recorded as an error" |

- **Obligation (4) applies on every path.** A `V1` rejection of the canonical question in
  `full_run` now leaves an error iteration before the run fails, and the full run's record stays
  crash-shaped.
- **Duplicate provider identifier.** The failure path never also reaches the success append, so a
  response id can't be recorded twice.
- **The `NFR6.1` counting check** comes from the same scripted harness as `SD1`: `N` questions make
  exactly `N` `answer()` calls. There is no cache anywhere in the unit to test for.

**Check.** U6's full suite passes after the change. Each new control is shown to fail against the
pre-change code, except `rate=11.2`, which is already a figure and is kept as a regression guard.

## Where each NFR category's pattern applies

| Category | Applies? | Where |
|---|---|---|
| Security | Yes, narrowly | `SD2` (no broad catch), `SD4` (only `C14`'s fields leave), `SD5` (`NFR12.1` shapes), `SD6` (no egress, no credentials) |
| Reliability | Yes | `SD2` (abandonment is total and leaves an honest crashed record), `SD4` (atomic write, close before write) |
| Observability | Yes | `SD7` |
| Performance, scalability | No | The run is 45 to 55 sequential live calls, bounded by U2's client. Nothing here is on a hot path. |

## Sources

- `./../nfr-requirements/security-requirements.md`: `NFR1.1`–`NFR15.1` and the "Owed to other
  units" table.
- `./../nfr-requirements/tech-stack-decisions.md`: `D1`–`D5`.
- `./../functional-design/functional-spec.md` (`W1`–`W3`, `S1`); `rules.md` (`BR1.4`, `BR1.6`,
  `BR2.1`–`BR2.8`, `BR3.1`–`BR3.10`); `functional-design-questions.md` (`Q1`–`Q10`).
- `<record>/inception/contract-design/contract-summary.md`: `C6`, `C13`, `C14`, and the
  cross-cutting file-contract rules.
- `<record>/construction/harnesses/nfr-design/security-design.md`: `SD6` (the clock), `SD9`
  (progress).
- **Built source read:**
  - `meaninggate/harnesses/governed.py`: exception types, `answer`, `_run_governed`,
    `_record_failure`, `_render_prompt`, `_figure_tokens`, `is_refusal`.
  - `meaninggate/harnesses/__init__.py`: the lazy surface.
  - `meaninggate/foundations/run_record.py`: `RunRecordStore`, `RunCompletion`, `ModelErrorClass`,
    `RETRYABLE_ERROR_CLASSES`, and the `completed_run_invariant_errors` scoring branch.

## Assumptions & Open Questions

- **`SD3`'s identifier route relies on U6's `iteration_identifier` format**
  (`{run_record_identifier}:governed:NN`). That format is built code. If it changes, the prefix
  check breaks loudly rather than passing silently.
- **Abandonment leaves a crash-shaped scoring record**, and a re-run first needs it moved aside.
  That is U9's refusal (`NFR4.3`), and it's the intended cost of never appending onto an abandoned
  run.
- **`W1`'s PHI-shape scan is a backstop, not a proof.** The set is authored by hand from the
  generated world's invented vocabulary (`BR1.6`). The scan catches an accidental real-looking
  identifier.
