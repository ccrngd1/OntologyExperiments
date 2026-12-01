**Verdict:** NOT-READY

**Reviewer:** aidlc-architecture-reviewer-agent

**Iteration:** 1

### Scope and what I executed

Reviewed `security-requirements.md`, `tech-stack-decisions.md`, `traceability.json` and
`confinement-verification.py` in `<record>/construction/harnesses/nfr-requirements/`, against
`../functional-design/{entities,rules,functional-spec}.md`,
`<record>/inception/requirements-analysis/requirements.md`,
`<record>/inception/contract-design/contract-summary.md`,
`aidlc/spaces/default/memory/{team,project}.md`,
`aidlc/spaces/default/codekb/aidlc-trial/technology-stack.md`, and the built code under
`meaninggate/`.

Executed, not read:

- `PYTHONPATH=. .venv/bin/python .../confinement-verification.py` — reproduced **18/18, exit 0**, on
  `duckdb 1.5.5`, with real `PermissionException` / `InvalidInputException` types on every blocked
  probe (no parser or catalog error passing as a refusal).
- Four independent connection variants built by hand against the same loaded warehouse: unconfined
  read-write; `read_only=True` only; `read_only` plus the first four settings with
  **no** `lock_configuration`; and the five settings without `read_only`.
- `.venv/bin/python -m pytest -q` — **293 passed** in 165s, confirming that counted claim.
- `meaninggate/foundations/run_record.py` and `meaninggate/synthetic_data/warehouse.py` read for the
  `D8` and `D3` claims.

The document's central claim is largely vindicated by measurement, and the `read_only` negative
control — its strongest and most load-bearing assertion — is independently confirmed true. One
mechanism attribution inside that same section is measurably false, and the probe the document
nominates as its proof passes with confinement entirely absent. That is what blocks.

### Findings

**F1 — BLOCKING. The `lock_configuration` attribution is measurably false, and the probe presented
as its proof passes on a connection with zero confinement applied.**

`security-requirements.md:44-48` states that `lock_configuration = true` is "what makes the first
setting hold — without it a model-authored `SET` would simply turn the confinement off again, and
the seventh row is the proof that it does not." `security-requirements.md:76-77` repeats it: "without
it a model-authored `SET` restores external access and every row above flips back to allowed."
`confinement-verification.py:66-67` carries the same claim as a code comment: "Without
lock_configuration, a model-authored SET turns the confinement off and every probe above starts
passing."

Measured on `duckdb 1.5.5`, three separate ways, all contradicting it:

| Measurement | Result |
|---|---|
| `SET enable_external_access = true` on a **fully unconfined read-write** connection, zero settings applied | refused: `InvalidInputException: Cannot enable external access while database is running` |
| Every filesystem probe on `read_only` + the four settings, **no** `lock_configuration` | all still blocked with `PermissionException` — read_csv_auto, read_text, COPY TO, ATTACH, INSTALL, LOAD, glob |
| `SET autoinstall_known_extensions = true` and `SET autoload_known_extensions = true` on that same no-lock connection, then retry the escapes | both settings **revert successfully**, yet INSTALL, LOAD, read and glob remain blocked by `PermissionException` |

So: `enable_external_access` is one-way in DuckDB 1.5.5 — the engine refuses to re-enable it after
start on *any* connection, confined or not. The document's table row 7
(`security-requirements.md:40`) and the script's probe 12 therefore discriminate nothing: they report
`blocked` / `PASS` against a connection carrying no confinement whatsoever. This is exactly the
vacuous probe the project's own standard forbids — "never let a walk or scan pass vacuously" — and it
is promoted in prose to "the proof".

What `lock_configuration` demonstrably does do is narrower and different: it prevents reverting
`autoinstall_known_extensions` and `autoload_known_extensions` (both revert freely without it, both
refused with it), and it blocks `RESET`. `allow_unsigned_extensions` is refused with or without it
("Cannot change ... while database is running"). In no configuration I could construct did removing
`lock_configuration` restore any filesystem reach.

Two mitigating facts, stated so the fix is scoped correctly rather than over-scoped. First, the
script's **probe 13** (`SET lock_configuration = false`) *does* discriminate — ALLOWED without the
lock, refused with it — so the script as a whole would drop to 17/18 and exit 1 if the lock were
removed. The aggregate guard works. Second, the already-shipped
`tests/synthetic_data/test_confinement.py:91-110` is sound where the script is not: its message
assertion (`"lock" in message or "configuration" in message or "read-only" in message`) genuinely
discriminates, because the no-lock refusal message contains none of those three substrings — I
verified that directly.

This is blocking rather than advisory because this document is the specification the NFR12.2 shipped
test and code generation will be written from, it is the only security document in the project, and
it currently teaches a false causal mechanism about the unit's single real attack surface while
nominating the one non-discriminating probe as the evidence. A maintainer who trusts it will build
the wrong guard. Required: correct the three sentences to the measured mechanism; present probe 13
(not probe 12) as the lock's control; and either drop probe 12 or annotate it as non-discriminating
so it is never mistaken for evidence.

**F2 — Significant. `_check_blocked` asserts nothing about the exception type, and one of the 18
probes cannot discriminate in this environment.**

`confinement-verification.py:87-92` catches bare `Exception` under `# noqa: BLE001 - any refusal is a
pass; the KIND is reported`. Reported, yes — asserted, no. Any error counts as a pass: a typo'd table
name, a `CatalogException`, a missing module. I hit this concretely while probing: a stray
`CatalogException: Table with name "escaped" already exists!` was counted as `blocked` in one of my
variants.

That is not hypothetical here. Probe 2, `read_text` (`confinement-verification.py:56`), fails on an
**unconfined** connection in this venv with `InvalidInputException: Required module 'pytz' failed to
import`. It therefore reports PASS with confinement fully absent. It happens to return
`PermissionException` on the confined connection today, so nothing is currently misreported — but
the script exists precisely to catch a future loosened default, and this probe would stay green
through exactly that event. Probe 1 covers the same threat and does discriminate.

Judged against the team rule that a suppression is permitted when load-bearing and explained: this
one is explained but is not the correct fix. It is what converts "refused by permission" into
"errored for any reason". The repo already demonstrates the right pattern — the shipped
`test_confinement.py:17-27` pins the expected type per probe and `:220-231` asserts the two refusal
types are distinguishable, reasoning explicitly that "a bare `pytest.raises(Exception)` would pass on
a typo in the table name". The stage's own evidence script is weaker than the test already in the
repository. Carry the expected exception type per probe.

**F3 — Significant. NFR12.2's "shipped test" already exists, and the document does not know it.**

Answering the brief's question directly: the test is real and required today, not only promised in
prose — but not where the document says. `tests/synthetic_data/test_confinement.py` is 15 tests in
U3's suite, running in the default `pytest` selection (part of the 293 I ran), asserting the resolved
settings, the lock ordering, four filesystem escapes separately, three DML routes separately, and the
governed connection's designed asymmetry.

`security-requirements.md:207` presents "A shipped test re-runs it so a DuckDB upgrade that loosens a
default fails the suite" as a future deliverable, and the script docstring
(`confinement-verification.py:21-23`) says "The shipped test that `NFR12.2` calls for belongs to the
harnesses unit's own suite and imports nothing from here." Neither cites the existing file. A code
generator reading only this document will write a second, weaker copy of a test that already exists
and is better than the script it would be derived from. State what the existing U3 test covers, and
what the harnesses-unit test adds beyond it.

**F4 — Moderate. `NFR7` is marked `OK` while the requirement's only measurable content is dropped.**

Inception `NFR7` (`requirements.md:192`) reads: "at least 5 distinct answer values across 20 runs,
and a spread of at least 5 percentage points between the lowest and highest. Observed values are
reported alongside these." Neither threshold appears anywhere in `security-requirements.md`; `NFR7.1`
to `NFR7.3` are three prohibitions. `traceability.json` marks `NFR7` `OK`.

The prohibitions are genuinely this unit's and are well-judged — `NFR7.3`'s "never selects among
candidates" is a real trap closed. But unlike `NFR5` and `NFR9`, which get honest `N/A` entries
naming their owners, the thresholds here are neither stated, nor deferred, nor assigned. `NFR7.2`
says "U8 reports it", which is the right owner. As written the `OK` overclaims. Either name the two
figures and point them at U8, or split the status the way `NFR5` and `NFR9` are split.

On the rest of the coverage question: I checked each `OK` against what this unit owns and found the
prohibition-based claims (`NFR1`, `NFR3`, `NFR9`, `NFR11`) **legitimate rather than padding** — each
names the owning unit for the positive deliverable, states the prohibition as a requirement with a
verification, and explains why it is worth stating (`NFR1.1`'s protection of the once-produced
manifest and `NFR11.1`'s "a harness is exactly where an agent framework gets added casually" are both
real). `NFR5` and `NFR9`'s `N/A` justifications are substantive, not convenient. Carrying `NFR15`
here is correct: this unit makes the 20 sequential calls that are the longest silent interval.

**F5 — Moderate. Five verification cells describe nothing a test could decide.**

| ID | Verification as written | Problem |
|---|---|---|
| `NFR3.1` | "A claim's numeric text traces to the record it was read from." | Restates the requirement. No mechanism; nothing decides that a value was not re-rounded. |
| `NFR3.2` | "Inherited from U5's record design; asserted here as a non-regression." | No check named. Non-regression of what, asserted how? |
| `NFR7.2` | "this unit's obligation is to produce no pressure toward a livelier distribution" | Not decidable. `NFR7.1` and `NFR7.3` are the testable forms of this; `NFR7.2` adds no check. |
| `NFR12.5` | "An imperative inside a generated policy document must not redirect the harness." | Restates the requirement. Honestly acknowledged as bounded in Assumptions, which mitigates but does not make it verifiable. |
| `NFR2.1` | "this unit's obligation is to introduce no per-run variation of its own" | Delegates entirely to U8; no local check. |

Contrast with the cells that get it right and should be the model: `NFR2.4` ("AST scan with a
negative control"), `NFR14.1` ("Assert over the generated lines, not over a sample"), `NFR15.1`
("with a negative control that silences it").

**F6 — Minor. The document tabulates a probe the committed script does not run.**

`security-requirements.md:42` lists "Settings introspection, `SELECT * FROM duckdb_settings()`,
allowed" as a probed row, and lines 50-52 build an argument on it. `MUST_BE_ALLOWED` contains only
count, select-columns, aggregate and describe — `duckdb_settings()` is absent from the script
(`grep` count: 0). The claim is factually correct (I ran it: allowed, 160 rows), but
`security-requirements.md:268-270`'s point is that the measurement is "repeatable rather than a
claim", and this row is not repeatable from the committed evidence. The document's headline table
also shows 9 of the script's 17 statement probes and omits `read_text`, `INSERT`, `DELETE`, `DROP`
and the one genuinely discriminating lock probe. Align the table with the script.

**F7 — Minor, for the gate rather than for change. `NFR6.3`'s open item is defensibly read but sits
where a reader may not act on it.**

I checked the document's reading against the frozen contract. `contract-summary.md:717` defines
"retry: an additional provider round trip inside one iteration, counted in `retry_attempts`" and
`:720` requires retries "reported SEPARATELY from the iteration count". Read literally against
`BR2.9`'s one-loop-per-iteration, ordinary tool turns would count as retries, which collides with
`:720`. The document's reading — `retry_attempts` counts only round trips that repeated a *failed*
call — is the defensible one and is the only reading that keeps both `C6` clauses true. `BR2.9` is
quoted accurately.

The problem is placement. `NFR6.3`'s Verification cell says only "`BR2.9`. See the open item below",
and the resolution lives in an Assumptions bullet. A code generator implementing `retry_attempts`
reads the requirement, not the Assumptions section. Put the operative definition in the requirement
row and leave the contract tension in Assumptions.

### Claims I verified as true

Recording these because several are load-bearing and were worth attacking; each survived.

- **The `read_only` negative control — the document's strongest claim — is true**, confirmed
  independently row by row. On a `read_only=True`-only connection: `read_csv_auto` over an arbitrary
  path **allowed**; `COPY ... TO` **allowed** and it wrote the file; `glob('/etc/*')` **allowed**;
  `DELETE` blocked. `security-requirements.md:66-69`'s "`read_only=True` alone does not confine
  anything that matters here" is accurate and important, and the disjoint-threats conclusion at
  `:71-77` is right in substance even though its third bullet is F1.
- **18/18 and exit 0** reproduced; 13 escapes plus 4 allowed reads plus the write-probe absence is
  exactly 18; the write probe left no file.
- **Counts all recompute correctly.** 39 sub-requirements (38 table rows plus `NFR9.1` stated inline
  at `:179`); 15 upstream NFRs as 13 `OK` plus 2 `N/A`; 5 settings in `CONFINEMENT_SETTINGS`; 41
  distinct `BRx.y` in `rules.md`; 293 passing tests. Every `NFRx.y` in `traceability.json`'s targets
  exists in `security-requirements.md`; all 41 `BRx.y` references resolve to a defined rule; all 8
  `ACx.y.z` references resolve within the record.
- **`D8` verified in source**, not trusted: `run_record.py:293` is a plain unguarded
  `set[str]`, `_append` at `:342-346` opens the file per call, and there is no `threading` import or
  lock anywhere in the module. The race on `AC2.2.2`'s invariant is real.
- **`D5`'s rejection of `pydantic` is correctly grounded in `BR4.6`**, which does require the
  rejection be "returned to the model as a tool result ... never raises out of the run". The argument
  is from this project's constraints, not from taste. `D1`'s four reasons and `D2`'s structural
  argument (`ModelClient.invoke` taking no model or temperature parameter) are likewise constraint-
  driven, and `D1` states its cost honestly.
- **All four stale-baseline rows check out** against `codekb/aidlc-trial/technology-stack.md`: Python
  3.9.25 as the only interpreter (`:29`, `:31-32`), zero third-party libraries (`:54`), no test
  framework in use (`:43`), stack "decided but not adopted" (`:18`), scanned at `ace5e59` (`:3`).
  Citing the scan artifact and explaining it, rather than editing it, is the right handling —
  rewriting it would destroy the baseline it exists to be, and the document says so at `:202-203`.
- `duckdb==1.5.5` is exactly pinned in `requirements.txt:20`, so `NFR12.2`'s "version-pinned in
  practice" is accurate.
- `NFR2.5`'s deliberate asymmetry between derived identifiers and the provider's own request
  identifier is a genuine trap correctly closed, and worth the paragraph it gets.

### What would clear the verdict

F1 only. Correct the mechanism attribution, move the proof to the probe that discriminates, and mark
or remove the one that does not. F2 and F3 are strongly recommended in the same pass since they touch
the same evidence, and F4 through F7 are gate material for the human.
