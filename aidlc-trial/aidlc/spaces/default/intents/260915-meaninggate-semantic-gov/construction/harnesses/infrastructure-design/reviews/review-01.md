**Verdict:** NOT-READY

**Reviewer:** aidlc-architecture-reviewer-agent

**Iteration:** 1

### Scope and what I executed

I reviewed `cicd-pipeline.md` (62 checks, groups A to G, plus L1 and L2) and `traceability.json` in `construction/harnesses/infrastructure-design/`. I also reviewed the four in-place nfr-design repairs against `nfr-design/reviews/review-02.md`, `security-design.md`, `logical-components.md` and the built source. Line numbers are `cat -n` numbering of the files as they are now. The only thing I wrote inside the workspace is this file. Scratch work went under `/tmp/rv-infra`. Every Python run set `PYTHONDONTWRITEBYTECODE=1`, and every pytest run used `-p no:cacheprovider`.

Executed:

- `confinement-verification.py`: **17/17, exit 0**. `tests/synthetic_data/test_confinement.py`: **13 passed**. Default collection: **293**. All three of the artifact's execution claims hold.
- **Five** DuckDB 1.5.5 connection shapes over an empty warehouse file under `/tmp`. For each I read the three settings the probe reads, then tried `glob('/etc/*')`, `CREATE TABLE` and `.sql()`. The four shapes in review-02 reproduce exactly. A fifth shape, `read_only` plus external access off with **no** lock, is correctly refused by a three-setting probe, and no check covers it.
- `DuckDBPyConnection.execute` cannot be monkeypatched. It raises `AttributeError: ... attribute 'execute' is read-only`.
- botocore 1.42.97 and boto3 1.42.3, with every AWS variable unset, config files pointed at nothing, and `socket.socket` patched to raise:
  - `transport_factory` is called with zero arguments (`model_client.py:212`).
  - A raw `ClientError` with code `ThrottlingException` classifies as `OTHER`, which is fatal.
  - A client built without `Config` resolves retries to `{'mode': 'legacy'}` and has **no `total_max_attempts` key**.
  - With `BOTOCORE_RETRY_CONFIG`, it resolves to `{'mode': 'standard', 'total_max_attempts': 1}`.
  - `Stubber` works offline, returns the stubbed `RequestId`, and raises `StubAssertionError` on a temperature mismatch.
  - `ReadTimeoutError` and `ConnectTimeoutError` are **not** subclasses of `ClientError`.
  - "Model not enabled" arrives as code `AccessDeniedException`, the same code as access denied.
  - A translated `ModelThrottled` raised inside the `except` block has clean `str` and `repr`, but `traceback.format_exception` **contains the planted secret** through implicit chaining.
- Rounding: `unrounded_value` is a `float` (`semantic_layer/result.py:69`). For 45/400, 9/80 and 37/400, Python's own formatting gives `11.2%`, `11.2%` and `9.2%`. Half-up rounding gives `11.3%`, `11.3%` and `9.3%`. For money, 425 000 000 minor units gives `$4.2M` under Python's formatting and `$4.3M` under half-up.
- The **whole default suite, 293 tests, passes** with a `sitecustomize` socket guard in every process and no AWS configuration. It took 180 s. So check 61's guard is buildable.
- Recomputed the Discharges column, the counts, and nfr-design's `traceability.json` against its `Satisfies` lines (results below).

### Findings

**F1 (blocking; N4). The presentation rule for `V1` check 5 is too narrow for the mockup it cites, and its rounding mode is left open.**

- **The approved answer uses figure kinds the rule does not cover.** `security-design.md:208-213` and check 53 (`cicd-pipeline.md:109`) fix `present` as a rate to one decimal place and money as millions to one decimal place. Both say the rule is taken from `mockups.md` section 7. But that governed answer (`mockups.md:470-477`, listed at `:555-556`) marks seven tokens: `11.2% [1]`, `3.3 points [1]`, `71% [2]`, `2026-04-01 [3]`, `9 [5]`, `120 [6]` and `$4.7M [7]`. The rule covers two of them:
  - `71%` has zero decimals, so the rule expects `71.0%`.
  - `3.3 points` sits on marker `[1]`, whose record presents as `11.2%`. It is also a model-derived difference, which `NFR3.1` forbids.
  - A date, a count and a day count have no rule at all.
- **The consequence.** `NFR4.1` (check 48) requires every numeric token to be marked, and check 5 requires every marked token to equal `present(record)`. A fatal check 5 therefore rejects the approved answer's own shape. Code generation would have to either invent rules for five token kinds or weaken check 5.
- **The rounding mode is left undeclared, and it matters.** The design says the mode is "declared once beside `present`" (`cicd-pipeline.md:228-230`). Scan `A1` gives the model only a lossless `repr` (`security-design.md:251-254`), so the model sees `0.1125` and has to guess the mode. I measured Python's formatting and half-up rounding disagreeing on 45/400, 9/80, 37/400 and $4.25M. With a 4,000-claim world, such tie ratios are plausible. A correct answer can therefore fail the fatal gate in all three governed runs.
- **Check 53 cannot catch this.** Its fixtures, `0.1123` and 470 000 000 minor units, give the same result under every rounding mode, so it passes whichever mode is implemented.
- **Required changes:**
  - Scope check 5 to the token kinds `present` defines, or define `present` for every kind the mockup marks.
  - Decide whether a model-derived delta such as `3.3 points` is permitted.
  - Pin one rounding mode over the exact value.
  - Put `present(record)` itself into the tool result, so the model copies the figure rather than rounding it.
  - Add a tie fixture (45/400) to check 53.

**F2 (blocking; N1). Check 12 cannot be built as written, and its negative control describes a value that does not exist.**

- **The function it names cannot take the adapter's client.** `cicd-pipeline.md:48` says to "apply `resolved_total_max_attempts` to the adapter's constructed client". That function takes a `ModelInvocationConfiguration` and constructs its own client (`model_client.py:378-395`), so it cannot inspect the adapter's client. The cross-unit table has no row for changing it.
- **The negative control is wrong.** It says a client built without the config "resolves to more than one". I measured it: such a client has no `total_max_attempts` key at all. The obvious defensive implementation, `retries.get("total_max_attempts", 1) == 1`, therefore passes on exactly the client it exists to reject.
- **Required changes:**
  - Read `adapter_client.meta.config.retries` directly, or add a U2 change to the table.
  - Build the control from `Config(retries={'max_attempts': 1})`, which resolves to 2, and assert on the mode as well as the count.
  - Give the adapter a seam that exposes its client. Checks 10 and 13 need the same seam, because `SD1` has the adapter build its client lazily.

**F3 (blocking; N3 interplay). Check 9 conflicts with the N3 probe, and a scan for `.execute(` alone is easy to evade.**

- **Collision.** Check 9 (`cicd-pipeline.md:40`) says only the query tool calls `execute`. The N3 probe must run `SELECT current_setting(...)` at construction, which is a second `execute` site in the same harness. Either check 9 flags the repair, or the probe switches to another API.
- **Evasion.** Switching API is the evasion path. I measured `.sql()` working on every connection shape, and DuckDB also exposes `query`, `executemany`, `from_query` and `read_csv`. A governed module that calls `con.sql(...)` passes check 9.
- **Required changes:**
  - Scan every query-issuing method of the connection type.
  - Allowlist exactly two call sites, the query tool and the probe.
  - Add a planted `.sql(` negative control.

**F4 (blocking; N1.3). Check 14 can pass while provider text still reaches the runner.**

- **The gap.** Check 14 (`cicd-pipeline.md:50`) asserts only on the translated exception's `str` and `repr`. I measured a translation raised inside `except ClientError` with a clean `str` and `repr`, and the formatted traceback still contained the planted secret through `__context__`.
- **Why it matters.** `SD1` item 3 exists because "an exception's string form propagating to the runner is a leak". A traceback is exactly that propagation.
- **Required changes:**
  - Require `raise ... from None`.
  - Assert on `"".join(traceback.format_exception(e))`, or on `__cause__ is None and __suppress_context__`.

**F5 (blocking). Checks 61 and 62 both include themselves.**

- **Check 61 recurses.** It is in the default selection and runs "the default command in a subprocess" (`:122`). That subprocess collects check 61 again, and so on.
- **Check 62 recurses the same way.** It runs "the unit's test files in reverse order in a fresh interpreter" (`:123`), which includes check 62.
- **Cost.** The default suite takes 180 s today, so even a single nested run of check 61 roughly doubles the default command.
- **Required changes:**
  - Specify an explicit self-exclusion, such as an environment sentinel or a deselect.
  - Say how the socket guard reaches child interpreters. A `sitecustomize` on `PYTHONPATH` worked in my run.
  - Point the AWS config files at nothing as well as unsetting the variables, or "no credentials" is not what gets tested.

**F6 (blocking, small; N3). Check 6 cannot be built without breaking one of this artifact's own rules.**

- **The conflict.** Check 6 (`:37`) asserts that the probe reads three settings and makes no filesystem call. A spy on the real connection is impossible because `execute` is read-only, which I measured. A proxy connection is the "stubbed confined connection" that `:185` forbids. Asserting on the probe's SQL string constants is assertion over source text.
- **Required changes:**
  - Fold check 6 into check 5, which already carries the behavioural discrimination.
  - Add the fifth shape as its own control. `read_only` plus external access off with no lock is refused by a three-setting probe, but nothing proves that the lock assertion bites. "One negative control per mechanism" currently covers two of the three mechanisms the probe asserts.

**F7. Check 13's error fixtures do not match how Bedrock actually fails.**

- **Timeouts are not `ClientError`s.** A client-side timeout (`ReadTimeoutError`, `ConnectTimeoutError`) or an `EndpointConnectionError` is not a `ClientError`. It would classify as `OTHER`, which is fatal: the same failure mode check 13 exists to prevent, one exception family over.
- **Model not enabled cannot be told apart by code.** It shares the code `AccessDeniedException` with access denied.
- **Required change:** list the real codes and the non-`ClientError` transport exceptions in the fixture set, and state how "not enabled" is told apart from "access denied" without carrying the provider's message.

**F8 (N1). Checks 10 and 11 test wiring that the tests build, not the runner's.**

- The cross-unit row for U9 (`:196`) says these checks are "tested here with the same wiring built by the tests". That is the factory-versus-wiring gap that N1.2 and F3 were raised against, now at the adapter.
- U9 has no stated obligation to check that its adapter and client share one configuration instance.
- **Required change:** give U9 that check, or have this unit export a single constructor that builds both the adapter and the client from one configuration, so the runner cannot mismatch them.

**F9. Check 2's negative control does not discriminate.**

- The control is: collect with `-m live_model` and assert zero (`:33`).
- I ran it today, before the marker exists or is excluded anywhere, and got "no tests collected (13 deselected)". It gives zero whatever the default selection is.
- **Required change:** a discriminating control plants a `live_model`-marked copy of a confinement test and asserts the **default** collection excludes it. The main assertion should also read the default expression from `pyproject.toml` rather than pass one explicitly.

**F10. Check 37 conflicts with checks 21 and 25.**

- It flags assertions that reference a "distinct-count" (`:83`). Check 21 asserts 20 **distinct** provider identifiers, and check 25 asserts that timestamps are distinct.
- An expression-level scan flags both. Narrowing it to identifier names turns it back into the name scan that `SD10` rejected.
- **Required change:** scope the scan to assertions whose operands derive from the extractor's output.

**F11 (N2). The retry-count mechanism is only compatible with U2 in one form, and the design does not say which.**

- **What breaks under a wrapper.** `classify` looks up `type(error)` exactly (`model_client.py:84`), and U2's suite asserts `pytest.raises(ModelThrottled)` and similar in at least five tests. An implementation that wraps the error in a new exception type would reclassify everything as `OTHER` (measured) and break those tests. The only compatible form is attaching `retry_attempts` to the original exception and re-raising it unchanged, which I measured keeps `THROTTLED`.
- **A second raise path.** `MissingProviderRequestIdentifier` is raised from `_to_response`, outside the `try` (`:246-254`). It needs the attribute too.
- **Required change:** pin both points in the U2 row of the cross-unit table.
- **Clock ambiguity.** Separately, "calls the clock once per invocation" leaves open whether that means per iteration or per round trip. Checks 25 and 26 ("equal the clock's sequence", "the clock's next value") only work under the per-iteration reading. Check 26's negative control imagines the error branch making its own clock call, while `SD6:311-312` says it reuses the pre-invocation call.

**F12. The component and resource counts in `logical-components.md` disagree after the N1 repair.**

- `:144` says "Six resources ... A seventh", but `:196-198` still says "share four resources ... A fifth".
- `:24` says that neither harness importing the adapter "is checkable and is one of `W3`'s assertions". No `W3` row (`functional-spec.md:187-198`) and no check here asserts it. Checks 30 and 32 cover governed modules and harness-to-harness edges only.
- Stale remnants of the earlier probe remain: `:105` says "confined from `read_only`-only from unconfined" (three shapes), and `:127` says "A two-statement probe".

**F13. Coverage honesty.**

- `NFR7.4` and `NFR7.5` are marked `N/A` here. nfr-design's `traceability.json` marks both `OK` against `SD10`, and `NFR7.4` states an obligation on this unit: "produce the runs ... and do nothing that steers them". Checks 21, 36 and 37 discharge that obligation, so `OK` with those targets is the honest status. `N/A` understates it and contradicts the upstream stage.
- `NFR10.1` points at check 61, but check 61 asserts neither the 3.11 floor nor that it runs inside the virtual environment.
- `NFR12.4`'s "never interpolated into another query" has no check. Check 9 covers only the call-site half.
- `NFR3.2`'s record half is U8's under `SD4`. The target should say so rather than read as fully discharged by checks 52 and 53.

**F14. Cross-unit table and counts.**

- `:225` says "Four other units must change". The table has four **changes** across **three** units.
- Missing rows:
  - the change to `resolved_total_max_attempts` (F2);
  - U9's wiring check (F8);
  - the exception-mechanism constraints (F11).
- The U2 extractor is also an addition to built U2 code. `:225-226` counts only two such changes.
- Check 53's AST ban on "any other ... numeric format call" would hit check 60's progress ordinals. It needs the same record-derived scoping as check 55.

**Non-findings, recorded.** Checks 1, 3 to 5, 10 (given a seam), 11, 18 to 21, 23, 24, 28 to 32, 41, 42, 44 to 52, 54 to 57 and 59 are buildable against the named APIs:

- `completed_run_invariant_errors` detects a count mismatch on a closed `full_run` (`run_record.py:474-500`).
- `MissingProviderRequestIdentifier` exists and is raised (`:169`, `:251`).
- `sleep` is injectable, so the throttle tests do not wait.
- botocore is pinned (`requirements.txt`), so an adapter that imports `botocore.exceptions` passes check 17.
- `COLUMN_NAMES` has 17 entries, as check 58 assumes.

### Counts, recomputed

| Item | Claimed | Recomputed |
|---|---|---|
| Checks | 62, contiguous | 62, numbered 1 to 62 with no gaps |
| N-tagged | 15: N1 10-14, N2 22/25/26, N3 3-7, N4 52/53 | 15, identical |
| Sub-requirements | 42 = 39 `OK` + 2 `N/A` + 1 `Deferred` | 42; `upstream_ids` equals `coverage` |
| `OK` targets against the Discharges column | match | all 39 match exactly; no Discharges ID is outside `upstream_ids` |
| nfr-design `traceability.json` | 41 `OK` + 1 `Deferred` | 41 `OK` rows match `Satisfies` exactly; `NFR12.5` is `Deferred` against `SD8`, with `SD3` claiming the input half |
| Units that must change | four | three units, four changes (F14) |

### Job 2: verification of the N1 to N4 repairs

| Repair | Status | Basis |
|---|---|---|
| N1 (`SD1`) | **Partly verified** | The design text now carries all three responsibilities (`security-design.md:56-88`). "Nothing in U2 changes" is gone (`:38-39`). The "unrepresentable" claim is withdrawn and restated (`:97-103`). The adapter is a third component, with blast-radius rows (`logical-components.md:106-110`) and a shared-resources row (`:138`). The facts behind it were measured: a zero-argument factory, and a raw throttle that classifies as `OTHER`. What remains: check 12 cannot be built as written (F2); "no provider text" misses chaining (F4); the wiring is tested only in the tests' own form (F8); and the repair introduced a four-versus-six count contradiction and an unbacked `W3` claim (F12). |
| N2 (`SD6`) | **Partly verified (not blocking)** | Both human decisions are stated (`:294-298`, `:303-312`). `BR1.5` is cited as U2's (`:286`). The header-derived timestamp is gone. The decision is compatible with `invoke_and_record` and every existing U2 test **only** if the count is attached to the original exception without changing its type, and the `_to_response` raise path must be covered too. Neither point is written down (F11). |
| N3 (`SD2`) | **Verified** | The probe is in `SD2`'s body (`:139-160`). It reads all three settings. There is one negative control each for the external-access and `read_only` mechanisms. It fails with a named exception at construction. Tests use a real confined empty warehouse, with no bypass flag. The contradicting paragraph at old `:167-170` is gone. I reproduced all four shapes. The residue is at check level, not design level: there is no control for the lock (F6), check 9 collides with the probe (F3), and stale probe wording remains at `:105` and `:127` (F12). |
| N4 (`SD4`) | **Partly verified (blocking)** | The fifth `V1` check exists and closes the gap review-02 named. `A1` permits a lossless `repr` (`:251-254`, check 55). `SD10` no longer claims `NFR3.1` (`:440`). But the declared presentation rule covers two of the seven marked tokens in the mockup it is taken from, and it leaves the rounding mode open while the model sees only the `repr`. So the fatal check rejects the approved answer shape and can fail a correct answer at a tie (F1). One stale point: `:492-495` still says `SD4` "reassigns `NFR3.2` rather than satisfying it", while `:256` now claims the presentation half. |

### What must change before this proceeds

- **F1:** Scope `V1` check 5 to the token kinds `present` defines, or define `present` for all of them. Decide whether a model-derived delta such as "3.3 points" is permitted. Pin the rounding mode over the exact value, put `present(record)` into the tool result, and give check 53 a tie fixture.
- **F2:** Restate check 12 against `meta.config.retries` on the adapter's own client, and build its control from `max_attempts: 1`.
- **F3:** Make check 9 cover every query method, allowlist two call sites, and add a planted `.sql(` control.
- **F4:** Require `raise ... from None`, and make check 14 assert on the formatted traceback.
- **F5:** Give checks 61 and 62 an explicit self-exclusion, say how the socket guard reaches child interpreters, and point the AWS config files at nothing.
- **F6:** Replace check 6 with a lock-off control shape.
- **F7 to F14:** Each needs a sentence or a table row, as described in its finding.
