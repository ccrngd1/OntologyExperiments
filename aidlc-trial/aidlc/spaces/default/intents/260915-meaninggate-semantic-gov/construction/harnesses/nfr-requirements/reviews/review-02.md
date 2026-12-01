**Verdict:** READY

**Reviewer:** aidlc-architecture-reviewer-agent

**Iteration:** 2

### Scope and what I executed

Re-reviewed `security-requirements.md`, `tech-stack-decisions.md`, `traceability.json` and
`confinement-verification.py` against my iteration-1 baseline, plus
`inception/contract-design/contract-summary.md`,
`inception/requirements-analysis/requirements.md`,
`construction/harnesses/functional-design/{rules,entities}.md`,
`tests/synthetic_data/test_confinement.py`, `requirements.txt`, `pyproject.toml` and
`aidlc/spaces/default/codekb/aidlc-trial/technology-stack.md`.

Executed, not read:

- `PYTHONPATH=. .venv/bin/python .../confinement-verification.py` — **17/17, exit 0**, on `duckdb 1.5.5`.
- **A negative control for every one of the eleven counted probes**, individually. For each probe I
  built a connection missing exactly the mechanism that probe tests — `read_only=True` plus the four
  settings with `enable_external_access` absent for probes 1-6; read-write with all five settings for
  probes 7-10; `read_only` plus four settings with `lock_configuration` absent for probe 11 — and
  re-ran the probe through the script's own `_check_blocked`. **All eleven reported FAIL. Zero
  vacuous probes remain.**
- `SET enable_external_access = true` on read-write, read-only, and in-memory connections, and after
  `SET ... = false` then `RESET`.
- On a no-lock confined connection: fifteen setting reverts followed by ten distinct escape shapes
  (`read_csv_auto`, `read_json_auto`, `read_parquet`, `read_blob`, `glob`, `INSTALL`, `LOAD`,
  `COPY TO` to a file and to `/dev/stdout`, `ATTACH`).
- `.venv/bin/python -m pytest tests/synthetic_data/test_confinement.py --collect-only -q` — **13
  collected**; and `pytest -q` — **293 passed** in 165s.
- `ruff check` with the project's rule set against a copy of the evidence script outside the excluded tree.

The blocking finding is resolved, and resolved by measurement rather than by rewording. Every probe
that was vacuous is gone or discriminating. Every count recomputes. What remains is F5: three of its
five rewritten verification cells relocate the vacuity rather than remove it, and two are concretely
unimplementable against the frozen contract. None of that makes the document unsafe to build against,
so it goes to the human at the gate.

### Findings

**F1 — RESOLVED, and verified true rather than merely different.**

Three claims now stand where the false one was, and I reproduced each:

- `enable_external_access = false` is the load-bearing mechanism. Removing it from the confined
  connection turns `read_csv_auto`, `COPY TO`, `INSTALL`, `LOAD` and `glob` from `PermissionException`
  to **succeeded** — and the write probe **created its file**. That is the strongest confirmation in
  this pass: the mechanism the document now nominates is the one whose removal opens the surface.
- It is irreversible on **every** connection, not just confined ones. `SET enable_external_access =
  true` raises `InvalidInputException: Cannot enable external access while database is running` on a
  read-write connection with no settings applied, on a read-only one, on an in-memory one, and even
  after setting it false and immediately back. `RESET` is refused identically. The document's "DuckDB
  itself makes it irreversible for the life of the process" (`security-requirements.md:68-69`) is
  accurate.
- `SET lock_configuration = false` discriminates in both directions: it **succeeds** on an unlocked
  connection and raises `InvalidInputException` on a locked one. The document cites the right probe
  now, and the script counts it (`confinement-verification.py:86`).

The correction is **honest, not softened**. `security-requirements.md:46-57` quotes the first draft's
own words back ("every row above flips back to allowed"), names the probe it promoted to "the proof",
and calls it "precisely the vacuous check this project's standards forbid." The script's
`NOT_DISCRIMINATING` block (`:89-96`) repeats the admission at the site of the defect and reports the
probe without counting it. That is the right shape for a withdrawal.

One accuracy note attached, in the conservative direction. The document says the lock's real job is
that "it prevents reverting `autoinstall_known_extensions` and `autoload_known_extensions`"
(`:58-60`) and calls it "defence in depth over the extension-autoload settings" (`:71-72`). Measured,
`lock_configuration` is a **blanket configuration freeze**, not a two-setting one. On a no-lock
connection these all change successfully and are all refused once the lock is on:
`allow_extensions_metadata_mismatch`, `custom_extension_repository`, `extension_directory`,
`home_directory`, `secret_directory`, `allow_persistent_secrets`, `enable_external_file_cache` — and
`lock_configuration` itself, which is the document's own probe 11. Three of those are filesystem
paths and one is a secrets directory, so the lock is worth more than the document now claims. This
understates a protection rather than overstating one, and the guard catches its removal either way,
so it is a precision note and not a repeat of F1.

**F2 — RESOLVED, and this is the strongest single improvement in the pass.**

`_check_blocked` now takes a per-probe `expected` type and reports `WRONG REFUSAL` with both type
names (`confinement-verification.py:116-137`). I attacked it as instructed and found no probe whose
declared type is wrong and none that survives its mechanism's removal. Two details worth recording:

- Two of the eleven discriminate by **wrong type** rather than by succeeding: `ATTACH` becomes
  `IOException` (read-only mode) once `enable_external_access` is gone, and `INSERT ... DEFAULT
  VALUES` becomes `ConstraintException` (NOT NULL on `WH_ROW_ID`) once `read_only` is gone. Both are
  scored FAIL, so the aggregate guard bites — which is exactly what the type assertion bought and
  what the old bare `except Exception` would have thrown away.
- Minor diagnostic wrinkle: `INSERT INTO CLM_LN_FACT DEFAULT VALUES` can never succeed even on a
  writable connection, so its failure mode reads "WRONG REFUSAL" rather than "NOT BLOCKED" and a
  maintainer might read a lost `read_only` as a broken probe. `INSERT INTO CLM_LN_FACT SELECT * FROM
  CLM_LN_FACT LIMIT 1` succeeds on a writable connection — I checked — and would make the diagnostic
  say what happened.

Removing the `read_text` probe leaves **no file-read shape uncovered**. On the confined connection
`read_text`, `read_blob` and `read_json_auto` all raise `PermissionException` from the same mechanism
`read_csv_auto` tests, and `read_csv_auto` discriminates. Coverage here is per mechanism, not per
table function, and the docstring at `:61-66` says so.

**F3 — RESOLVED.** `tests/synthetic_data/test_confinement.py` is cited in `NFR12.2`
(`security-requirements.md:236`), in Sources (`:306-308`), in the Assumptions (`:319-324`) and in the
script docstring (`:23-27`), with no second copy added. The figure **13** is right and my iteration-1
"15 tests" was wrong — `--collect-only` collects exactly 13, and they are in the default selection
(part of the 293).

**F4 — RESOLVED.** `NFR7.4` (`:185`) carries `requirements.md:192` verbatim — at least 5 distinct
answer values across 20 runs, at least a 5 percentage-point spread — and assigns computation to U8.
The named fields are real: `DistributionObservation.expected_distinct_value_count` and
`expected_spread_points` exist at `contract-summary.md:1327-1329`. `NFR7.5` correctly requires a
reported finding rather than a failing check.

**F5 — PARTLY RESOLVED. Two of five cells are now decidable; three relocate the problem.** This is
the substance of what goes to the gate.

`NFR7.2` (`:183`) — first clause decidable, **second clause is the forbidden shape**. "no test of
this unit asserts a property of the distribution's shape ... decidable by AST scan and by **reading
the unit's own test names**". A test's name is not evidence of what it asserts; a test called
`test_records_each_iteration` can assert a spread. This is the "assert about source text with a
substring search over that text" pattern the project's standards name explicitly. Decide it over the
assertion expressions, or state the prohibition as a review obligation rather than a check.

`NFR3.2` (`:144`) — **not implementable against the frozen contract.** It says "Assert that the
`unrounded_value` a claim was built from is bit-identical to the record's, by comparing the two
directly in a test." `MetricResultRecord.unrounded_value` exists (`contract-summary.md:1089`, `float`
or `None`). `GovernedClaim` does **not** carry it: its fields are the claim identifier, answer
identifier, `claim_text`, `reference_marker` and the four provenance identifiers
(`contract-summary.md:1397-1408`). So there is no claim side to compare. A generator has two ways out
and both are bad: add a field to frozen `C16` without declaring a deviation, or compare the record
against itself, which is the single-process tautology `project.md` records a learning about. The
canonical comparison already exists and is U8's — `contract-summary.md:236-240` specifies manifest
string against `repr(record.unrounded_value)` for `AC7.1.3`-`AC7.1.8`. Cite that and assign it, or
name the field this unit needs and record the deviation.

`NFR12.5` (`:239`) — **vacuous or unrunnable, depending on how it is built.** The planted-imperative
fixture is fed "through the governed path" and the claim set and digest asserted unchanged. Offline,
the only mechanism available is the `ScriptedTransport` pattern the repo already uses
(`tests/foundations/test_model_client.py:77`) — and a scripted response cannot follow the planted
instruction, so the digest is unchanged by construction and the test proves nothing. With a live
model it needs credentials, which `NFR8.1` and `NFR13.2` forbid on the default path, and "unchanged"
has no baseline: the prompt differs between the two runs, so `NFR2`'s identity guarantee (three runs,
one invocation, same input) does not extend to it. The honest repair is probably to keep `NFR12.5`'s
*requirement* and mark its verification as an opt-in marker-gated observation under `NFR8.2`, saying
so rather than implying a standing test.

`NFR3.1` (`:143`) — **decidable only as a conservative syntactic approximation, and the cell
overpromises.** "no arithmetic operator and no `round`, `format` or f-string numeric conversion is
applied to a value obtained from a `MetricResultRecord` field" is a dataflow property, and Python
cannot decide it statically: `v = record.unrounded_value` followed by a helper call, a dict, or a
tuple unpack all escape an AST scan. The named negative control ("a planted re-rounding is detected")
makes it non-vacuous for the direct shape, which is real value. Say which shape the scan resolves —
direct attribute access on a name bound from the record — or use the type information `mypy` already
has over `meaninggate/`, which can decide this properly.

`NFR2.1` (`:128`) — decidable half present, with two wrinkles. The static half (no clock, random
source, process id or environment variable on the governed path) is a sound scan and is the only half
runnable in the default suite; the digest-equality half is assigned to U8 in the same sentence that
claims it as "this unit's decidable half", and three governed runs need live calls. No negative
control is named, unlike its sibling `NFR2.4`.

**F6 — PARTLY RESOLVED.** `duckdb_settings()` is now probed (`MUST_BE_ALLOWED`, `:107`), which was
the substance of the finding, and I confirmed both `SELECT COUNT(*)` (the script) and `SELECT *` (the
table at `:42`) are allowed. The headline table still covers 13 of the 17 checks: `LOAD httpfs` and
three of the five allowed reads are absent. Advisory only.

**F7 — RESOLVED, and better grounded than the document claims.** `NFR6.4` (`:176`) is now a
requirement with its own assertion ("a fixture loop with three tool turns and no failure records zero
retries"). It does **not** contradict `C6`; it resolves an ambiguity in the direction `C6` itself
points. `contract-summary.md:826-828` specifies "`ModelThrottled` and `ModelTimeout` retry with
backoff, and each retry increments the iteration's `retry_attempts` (FR7.6)" — failed calls, not tool
turns. The document does not cite that line and would be stronger for it; the Assumptions bullet
(`:335-338`) still frames the reading as an open item carried to the gate when the `ModelClient`
contract largely settles it.

**N1 — Concrete stale figure, and it is in the one place a reader checks a measurement.**
`tech-stack-decisions.md:212` still reads "`./confinement-verification.py` — executed, **18 checks**,
exit 0." The script is 17 and every other artifact says 17. The F2 repair moved the count in
`security-requirements.md` and `traceability.json` and missed this Source line.

**N2 — `tech-stack-decisions.md`'s stale-baseline table is itself now inaccurate, and it carries
`D1`'s argument.** Line 195 gives the "Now" cell as "`duckdb`, `rdflib`, `pyshacl`, `owlrl`,
`pyparsing` exactly pinned". Two of those five are transitive (`owlrl` under `pyshacl`, `pyparsing`
under `rdflib`), and the list **omits `boto3`** — which `requirements.txt:19` pins at 1.42.3 and which
`meaninggate/foundations/model_client.py` imports, making it the single most relevant dependency to a
harness unit. `requirements.txt:16` declares "Seven direct dependencies; twenty transitive", so line
200's "has added five deliberately" and "adding a sixth for an agent loop would be the first addition
not forced by a constraint" undercount the real figure. `D1`'s reasoning survives — the point that
every addition is pinned and justified is true — but the number it leans on is wrong. Everything else
in that table checks out: Python 3.12.13, `pytest` pinned, 293 passing (reproduced), five units built.

**N3 — The negative controls that the document says make the probes evidence are not committed
anywhere.** `security-requirements.md:301-305` states that "Two negative controls are what make those
probes evidence" and names them. Neither is in the committed script, which only ever opens
`open_confined_connection()`. So the 17 positive checks are reproducible and the discrimination
behind them is not — the same gap F6 raised about `duckdb_settings()`, at a level that matters more.
I reconstructed all eleven controls by hand for this review and every one held, so the claim is
**true**; it is just not repeatable from the repository. Three variant connections and a mechanism
column on the probe tuples would commit it, and it is roughly fifteen lines.

**N4 — The stage found a strictly better lock probe than the one in the shipped standing guard, and
the "no second copy" stance stops it reaching there.** `tests/synthetic_data/test_confinement.py:91-110`
proves the lock with `SET enable_external_access = true` plus a **message substring** assertion
("lock" or "configuration" or "read-only"). That assertion does discriminate — I confirmed the
no-lock message is `Cannot enable external access while database is running`, containing none of the
three, against `Cannot change configuration option "enable_external_access"` when locked — but it is
a substring over an engine error string, and the standing guard is precisely what protects `NFR12.2`
across a DuckDB upgrade that could reword it. The stage's own `SET lock_configuration = false` probe
needs no message matching. Declining to add a second copy is right; routing the better probe into the
existing guard is a one-line improvement `NFR12.2` could ask for.

**N5 — `NFR7.5` misassigns the exit status, though it does not conflict with the closed set.** I
checked the conflict the brief asked about and there is none: `C1` gives exit 2 as "the thesis was not
demonstrated" and exit 0 as requiring "the distribution met its stated expectation"
(`contract-summary.md:332-336`), so a degenerate distribution lands on the existing exit 2 and no
fourth status is implied against `closed_set: true`. But `NFR7.5` says "U8 owns the exit status", and
`contract-summary.md:1372` says "U9 turns these into exit status and rendered output; it never
re-derives a verdict". U8 owns `VerificationReport.thesis_demonstrated` (`:1367-1368`, "Drives exit 2,
never exit 1"); U9 owns the mapping. The document's own `NFR9` entry already names U9 as the runner.

**N6 — Suppression judgement, and the count is three rather than two.** `confinement-verification.py`
carries `# noqa: BLE001` at lines 128, 143 and 178. Line 128 is the load-bearing one and is correct:
the broad catch is immediately followed by the type assertion, and the comment says so. Line 178 is
explained ("informational only") and correct for a reported-not-counted probe. **Line 143 has no
rationale** — a bare catch in `_check_allowed`, where any exception genuinely is a failure, so the
suppression is right but unexplained, which is the half of the team rule it misses. All three are
inert in practice: `pyproject.toml:55` selects only `E,F,I,UP,B`, and `extend-exclude` deliberately
covers the workflow record tree with a documented rationale. For the same reason the 11 `E501`
violations I found by linting a copy of the script outside that tree are **not** project violations,
and I am not raising them.

### Claims I verified as true

- **17/17, exit 0**, reproduced. Eleven blocked plus five allowed plus the write-probe absence is
  exactly 17, and the write probe left no file on the confined connection (it did create one on the
  variant lacking `enable_external_access`, which is the point).
- **Every count in the brief recomputes.** 42 sub-requirements (41 table rows plus `NFR9.1` inline at
  `:209`), and 42 distinct `NFRx.y` identifiers in the prose; 15 upstream ids and 15 coverage entries
  in `traceability.json`, 13 `OK` and 2 `N/A`; 11 counted blocked probes; 5 allowed probes; 5 entries
  in `CONFINEMENT_SETTINGS`; 13 tests in the shipped guard; 293 passing tests.
- **Every cross-reference resolves.** All 42 `NFRx.y` in `traceability.json` targets exist in
  `security-requirements.md` and every identifier in the document appears in the traceability record —
  the mapping is total in both directions. All 20 distinct `BRx.y` references resolve to a rule
  defined in `functional-design/rules.md`. `AC2.2.2` resolves. All 15 upstream `NFR{n}` are present.
- **`duckdb==1.5.5`** is exactly pinned (`requirements.txt:19`), so `NFR12.2`'s "version-pinned in
  practice" holds.
- **`D3` is still true after F1's correction.** `tech-stack-decisions.md:76-79` rests only on the
  `read_only`-alone negative control, which I re-confirmed: a `read_only=True`-only connection still
  reads arbitrary files, still writes one via `COPY TO`, and still globs. `D3` makes no claim about
  `lock_configuration`, so the correction does not touch it.
- **`NFR7.4`'s field names, `NFR6.4`'s contract basis, and the exit-status semantics** are all as
  quoted, checked against `contract-summary.md` line by line.

### What goes to the human at the gate

F5's three cells — `NFR3.2` (compares against a field `GovernedClaim` does not have), `NFR12.5`
(vacuous with a scripted transport, unrunnable on the default path with a live one), and `NFR7.2`'s
test-name clause — plus `N1` (the stale "18 checks"), `N2` (the dependency count `D1` leans on), and
`N3` (the uncommitted negative controls). None of these changes what gets built; each changes how a
requirement would be checked, which is nfr-design's own subject matter. The unit's one genuinely
dangerous surface is now correctly described and measured, and the description is verified true rather
than merely changed — which is why this is READY with findings rather than another pass.
