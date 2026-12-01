# CI/CD Pipeline — unit `harnesses`

**This project has no deployment** (`team.md` § Deployment, `Q9`). There is no service, no environment,
no infrastructure-as-code and no continuous integration; "shipping" means the demo runs correctly from a
clean clone. So this unit's pipeline is **the set of checks that must pass before it counts as
delivered**, run locally by the default test command — the same shape the `semantic-layer` unit used.
`infrastructure-specification.md` and `monitoring-design.md` are not produced: this stage's directive
lists only `cicd-pipeline` and `traceability` for a `library` unit, and there is nothing to provision or
monitor.

This unit contributes **sixty-three checks**. Two things make this list different from the earlier units'.

- **It carries the verification of four design repairs that were never reviewed at their own stage.**
  NFR design ended NOT-READY with its review budget spent, and the human chose to apply the four
  blocking findings in place (`N1`–`N4` in `../nfr-design/reviews/review-02.md`) and have them verified
  here. Each repair has checks of its own, marked **(N1)**–**(N4)**, so a reviewer can find them.
- **Every live model call is outside the default path.** The default command makes no network call,
  needs no credentials, and spends nothing (`NFR8.1`). Checks that need a live model are the last group,
  behind a new opt-in marker, and are never part of "delivered".

---

## The checks this unit contributes

`N/C` = negative control. "→ n" means check *n* is this check's negative control. A check marked
**script** has its own internal controls.

### A. The host boundary — confinement of model-authored SQL (`B2`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| 1 | Every escape a model's SQL could attempt is refused **with the right refusal type**, and ordinary reads still work | `python ../nfr-requirements/confinement-verification.py` | **script** — 17 internal checks, each refusal type asserted | `NFR12.2`, `NFR1.1` |
| 2 | U3's standing confinement guard stays in the **default** selection | collect `tests/synthetic_data/test_confinement.py` with **no** `-m` argument, so the expression comes from `pyproject.toml`; assert at least 13 tests | plant a `live_model`-marked copy of one confinement test in a temporary directory and collect it with `-c <project>/pyproject.toml` so the project's `addopts` apply; assert the default collection **excludes** it. (Without `-c` the control can pass because no marker expression applied at all.) | `NFR12.2`, `NFR8.2` |
| 3 **(N3)** | The ungoverned harness accepts a connection from `open_confined_connection` | construct the harness over an empty warehouse in a temporary directory | → 4, 5 | `NFR12.2`, `NFR1.1` |
| 4 **(N3)** | A `read_only`-only connection is **refused at construction** | hand it `duckdb.connect(path, read_only=True)` with no settings; assert the named exception | **is the control for 3** — external-access mechanism | `NFR12.2` |
| 5 **(N3)** | A read-write connection with external access off is **refused at construction** | hand it a read-write connection after `SET enable_external_access=false`; assert the named exception | **is the control for 3** — `read_only` mechanism. This is the shape a glob-only probe would wrongly accept | `NFR1.1` |
| 6 **(N3)** | A connection with `read_only` and external access off but the configuration **unlocked** is refused at construction | hand it that shape; assert the named exception | **is the control for 3** — the lock mechanism, the third setting the probe reads. With checks 4 and 5 this gives one control per mechanism. (A spy on the probe's reads is not buildable: the connection's `execute` is read-only, and a proxy is the stubbed connection this list forbids.) | `NFR12.2` |
| 7 **(N3)** | A probe failure records nothing and calls no model | refuse a bad connection with a spy client and an empty store; assert zero invocations and zero record lines | spy counts are non-zero when the harness is built with a good connection and run once | `NFR12.2`, `NFR7.1` |
| 8 | Neither harness module imports the database driver at runtime, and neither opens a connection | AST over runtime nodes: no `duckdb` import outside `if TYPE_CHECKING:`, no `connect`, `open_confined_connection` or `open_governed_connection` call | planted module with a runtime `duckdb.connect` is flagged | `NFR1.2` |
| 9 | Model-authored SQL runs at exactly one site, verbatim, and nothing else in this unit issues a query | AST scan of this unit's modules for every query-issuing method of `duckdb.DuckDBPyConnection`, **derived from the type at test time** (every public method that accepts SQL or a source path — including `execute`, `sql`, `query`, `from_query`, `read_csv`, `from_csv_auto`, `from_parquet`, `table`, `view`), not hand-listed; assert exactly **two** allowlisted call sites — the query tool and the construction probe — that the query tool passes the model's argument unformatted, and that **every argument at the probe site is a literal or module constant** | planted `.sql(` call in a governed fixture, a planted f-string wrapping the model's argument, and a planted non-literal probe argument are each flagged | `NFR12.4`, `AC9.2.2` |

### B. The egress — the transport adapter (`B1`, `SD1`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| 10 **(N1)** | The model and temperature **sent on the wire** equal the client's configuration | build the client through this unit's single exported constructor, then capture the outgoing request with botocore's `Stubber` on the adapter's exposed client; compare to the configuration the client holds | → 11 | `NFR14.2`, `TC-5` |
| 11 **(N1)** | An adapter built from a **different** configuration is detected | build an adapter from a copy with another temperature and pair it with the original client by hand, bypassing the constructor; assert check 10's comparison fails | **is the control for 10**. Without it, 10 could pass by comparing the configuration to itself — the defect review found | `NFR14.2` |
| 12 **(N1)** | The adapter's own boto3 client makes exactly one attempt, so retries stay visible | read `meta.config.retries` on the adapter's exposed client; assert it equals `{'mode': 'standard', 'total_max_attempts': 1}` exactly | a default client (`{'mode': 'legacy'}`, no `total_max_attempts` key) and a `max_attempts: 1` client (resolves to 2) must both fail the equality — so a check defaulting a missing key to 1 is caught | `NFR6.4`, `NFR7.1` |
| 13 **(N1)** | Every provider failure is translated into U2's classes | one fixture per row of `SD1`'s translation table, including `InternalServerException`, `ServiceQuotaExceededException`, `ConnectionClosedError`, `NoCredentialsError` and the botocore timeout and connection errors that are **not** `ClientError`s; assert the class | the **untranslated** throttle, and an untranslated `ReadTimeoutError`, both classify as `OTHER`, which is fatal — the measured defect and its sibling one exception family over | `NFR6.1`, `NFR7.1` |
| 14 **(N1)** | No provider text reaches the runner, including through exception chaining | plant a credential-shaped string in the provider message; assert it is absent from `"".join(traceback.format_exception(e))` of the translated exception, and that `e.__suppress_context__` is true | the same translation raised **without** `from None` leaks the planted string through `__context__` — measured, so the control proves the traceback assertion bites | `NFR12.3` |
| 15 | The adapter logs and prints nothing | AST scan: no `logging`, `print`, `warnings` or `sys.stderr` use | planted `print` is flagged | `NFR12.3` |
| 16 | Importing either harness or the adapter resolves no credentials and constructs no client | fresh interpreter with `boto3.client` and `boto3.Session` patched to raise; import all three modules | planted module constructing a client at import is flagged | `NFR8.3`, `NFR13.2` |
| 17 | This unit adds no third-party dependency | every import in this unit resolves to the standard library, `meaninggate`, or a package already pinned in `requirements.txt` | planted import of an unpinned package is flagged | `NFR11.1`, `NFR9.1` |

### C. The measurement — one loop, one iteration (`SD6`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| 18 | A three-round-trip loop records **one** iteration, with the final round trip's provider identifier and the **summed** token usage | scripted transport returning three responses; read the record back | → 19 | `NFR6.3` |
| 19 | Recording per round trip is detected by U2's completion check | append one entry per round trip for a scripted run; assert `completed_run_invariant_errors` names the count mismatch | **is the control for 18** | `NFR6.3` |
| 20 | A successful multi-turn loop records `retry_attempts = 0` | scripted three-turn loop with no failure | a loop with one throttled round trip records 1 | `NFR6.4` |
| 21 | A full scripted run records 20 ungoverned iterations with 20 distinct provider identifiers and passes U2's completed-run invariants at header 23 | scripted full run, 20 + 3 | a scripted transport that repeats one identifier is refused by U2's store | `NFR6.1`, `NFR6.2`, `NFR7.4` |
| 22 **(N2)** | A failed call's error iteration carries the retries that actually happened | scripted: two throttles then a timeout; assert the error iteration's `retry_attempts` read from the attribute U2 attaches to the **original** exception, whose type is unchanged; repeat for the `MissingProviderRequestIdentifier` path | a wrapper exception type classifies as `OTHER` under `classify`'s exact-type lookup — measured — so the check also asserts `classify` still returns the right class | `NFR6.4`, `NFR7.1` |
| 23 | A retryable failure appends an error iteration and the run **continues** | scripted: iteration 5 throttles past its retries; assert 20 iterations, one `ERROR` | → 24 | `NFR7.1` |
| 24 | A **fatal** failure appends an error iteration and **abandons** the run | scripted: iteration 5 raises access denied; assert exactly 5 iterations, the raise, and a message naming model and region | **is the control for 23** — continuing would record 20 failures as a distribution | `NFR7.1`, `NFR12.3` |
| 25 **(N2)** | Every iteration's `invocation_timestamp` is its own, taken once per **iteration** from the injected clock | fake clock with a fixed start and step, and a call counter; three-round-trip loops; assert timestamps are distinct, ordered, equal the clock's sequence, and that the clock was called exactly once per iteration | a header-derived constant timestamp fails distinctness; a per-round-trip clock call fails the call count | `NFR2.4`, `AC2.2.2` |
| 26 **(N2)** | A failed iteration records the timestamp taken before its first round trip | scripted: failure on the second round trip of a loop; assert the error iteration's timestamp is that iteration's single clock value | an error branch that calls the clock again makes the call count exceed the iteration count | `NFR2.4` |
| 27 | No clock, `uuid4`, builtin `hash`, random source or environment read on either harness's path | AST scan of this unit's modules | planted `time.time()` is flagged | `NFR2.4`, `NFR2.1` |
| 28 | The provider's request identifier is **read from the response**, never generated | scripted identifiers; assert the record holds exactly those | a response with no identifier raises U2's `MissingProviderRequestIdentifier` | `NFR2.5` |

### D. The ungoverned tool surface and its honesty rules

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| 29 | The ungoverned harness exposes exactly `run_query` and `describe_schema` | count the descriptor set, after asserting it is non-empty | planted third descriptor is detected | `AC8.1.1`, `BR1.1` |
| 30 | The ungoverned import closure reaches no governed, semantic, ontology or graph module | transitive closure rooted at the ungoverned harness | assert the walk resolves a known-present import (`meaninggate.synthetic_data.warehouse`) — non-vacuity | `AC8.1.2`, `BR1.2` |
| 31 | From the column register, the ungoverned path imports `COLUMN_NAMES` and **nothing else** | allowlist of one symbol over every `from ... column_register import` on the closure | planted import of `REGISTER_BY_COLUMN` is flagged — the symbol a two-name denylist would have missed | `AC8.1.2`, `BR1.2` |
| 32 | The two harnesses share no import edge and no base class | import graph and class MRO of both | assert both harness modules resolved and both classes found — non-vacuity | `BR6.1` |
| 33 | A successful call with no parseable rate is recorded `ANSWERED` with the rate absent | scripted hedging answer | the same answer classified as `ERROR` is detected by the outcome assertion | `NFR7.1`, `BR2.5` |
| 34 | Extraction takes exactly one figure or none | U2's shared extractor over one-figure, two-figure and no-figure prose | two-figure prose returns none — the "never select" rule | `NFR7.3`, `BR2.6` |
| 35 | This unit contains no extractor of its own and calls U2's | AST: no percentage-parsing regex in this unit; the call resolves to the foundations function | planted local regex is flagged | `NFR7.3`, `BR2.11` |
| 36 | No code path in this unit branches on an extracted figure's value | AST: no comparison or condition whose operand is an extracted rate or dollar figure | planted `if rate > …` is flagged | `NFR7.2`, `NFR7.1`, `NFR7.5` |
| 37 | No test of this unit asserts a property of the distribution's shape | AST over assertion expressions in this unit's tests, flagging only those whose operands derive from the **extractor's output** (extracted rates or dollar figures), not over test names | planted assertion on the spread of extracted rates is flagged; checks 21 and 25's distinct-count assertions, over identifiers and timestamps, are **not** — proving the scan is scoped | `NFR7.2`, `NFR7.4` |
| 38 | No accessor on the ungoverned harness returns a single answer | public surface: no method or property typed to return one `UngovernedAnswer` | planted `representative_answer()` is flagged | `BR2.4`, `VC-5` |
| 39 | The authored query is recorded even when it failed to execute | scripted loop whose last query errors; assert the recorded text is the attempted query | a loop that authors no query records null | `BR2.7` |
| 40 | An engine error is returned to the model as a tool result, and the loop continues | scripted: first query errors, model then answers | the iteration does not end at the error | `BR2.8` |

### E. The governed tool surface (`B3`, `SD3`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| 41 | No model-callable governed tool parameter resolves to `str` | `typing.get_type_hints` over the four tools | assert four tools, each with at least one resolved parameter — non-vacuity; planted `str` parameter is flagged | `AC9.2.3`, `AC8.2.1`, `BR4.1` |
| 42 | The orchestration-entry-point allowlist holds exactly one entry, read from the module under test | read the allowlist from the harness module, not a test copy | planted second entry fails the length assertion | `AC9.2.3`, `BR4.2` |
| 43 | Exactly one coercion site converts model strings into enumerated types, and no backing component is reachable from an uncoerced argument | AST scan for coercion call sites and for calls into the registry, executor or traversal | planted second site, and a planted direct call, are both flagged | `TC-8`, `BR4.5` |
| 44 | An out-of-enum argument is returned to the model as a tool result naming the legal values | scripted tool call with an illegal metric name | → 45 | `BR4.6`, `AC3.5.3` |
| 45 | The same argument is never defaulted and never raised | assert no backing call happened and no exception escaped | **is the control for 44** | `BR4.6` |
| 46 | The governed harness's constraints forbid an unretrieved figure and require a citation for causal claims | assert both clauses are present in the constraint text the harness sends | planted constraint text missing one clause is detected | `AC8.2.2`, `BR4.4` |

### F. The output gate — `V1`, five checks, all fatal (`B4`, `SD4`)

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| 47 | `V1` passes a well-formed governed answer | scripted answer whose every figure is marked, resolved and correct | → 48–52 | `NFR4.1`–`NFR4.4` |
| 48 | An unmarked figure fails the run | plant one unmarked percentage | **control for 47**, `V1` check 1 | `NFR4.1`, `NFR4.5` |
| 49 | A dangling marker, and an unreferenced entry, each fail the run | plant each separately | **control for 47**, `V1` check 2 | `NFR4.2` |
| 50 | An entry missing any one of the four provenance parts fails the run | four fixtures, one part blanked each | **control for 47**, `V1` check 3 | `NFR4.3`, `BR5.4` |
| 51 | A root-cause claim with no graph path, or no policy citation, fails the run | two fixtures | **control for 47**, `V1` check 4 | `NFR4.4`, `BR5.5` |
| 52 **(N4)** | A marked figure that is not the presented string of the tool result it resolves to fails the run | plant "15%[1]" where marker 1's tool result presents "12.3%" | **control for 47**, `V1` check 5 — the case that passed every check before | `NFR3.2`, `NFR4.5` |
| 53 **(N4)** | `present` renders every figure kind by one rule, half-even over the exact value | assert: rate 45/400 → "11.2%", 37/400 → "9.2%", **23/80 → "28.8%"**; 470 000 000 minor units → "$4.7M"; counts "9" and "120"; a date → "2026-04-01" | the ties fail under half-up ("11.3%", "9.3%"), and **23/80 fails under float formatting** ("28.7%") — measured — so the check discriminates both the rounding mode and a float implementation, which `SD4` forbids | `NFR3.2` |
| 54 | A non-numeric claim takes its version and lineage from the metric record it explains, and is not emitted when none is in scope | scripted traversal claim with and without a metric record in scope | the no-record case emits no claim and fails the run | `BR5.9`, `NFR4.3` |
| 55 | Rounding, formatting and arithmetic on record-derived values happen only in `present` (scan `A1`) | AST over names bound from record fields and tool-result values — **a conservative syntactic approximation over the direct shape**, stated as such; assert the allowlist holds exactly `present` | planted re-rounding outside it is flagged; a planted lossless `repr` is **not**; a progress ordinal's formatting is not record-derived and is **not** flagged | `NFR3.1` |

### G. Determinism, presentation, isolation and the default path

| # | Check | How | N/C | Discharges |
|---|---|---|---|---|
| 56 | Three governed runs over identical scripted responses produce identical digests | scripted transport, three runs, one invocation | a planted per-run variation (ordinal in the prose) changes the digest | `NFR2.1`, `NFR2.2` |
| 57 | The claim set is totally ordered by first marker appearance | assert no two claims share an ordering key | a planted duplicate marker position is detected | `NFR2.3`, `BR5.8` |
| 58 | Both harnesses receive the same canonical question, and it names no warehouse column | byte comparison; assert none of the seventeen `COLUMN_NAMES` occurs in it | planted question containing `CLP02_CD` is detected | `BR3.1`, `BR3.2`, `VC-7` |
| 59 | The two capability lines are generated from the descriptor sets, are ASCII within 80 columns, and state the same model and temperature with different definitions | generate both lines; assert all four properties | adding a descriptor changes the generated line | `NFR14.1`, `NFR14.2`, `AC8.1.5` |
| 60 | Progress: one line per ungoverned iteration and per governed run, to stderr, ASCII within 80 columns, silent by default, never in the record | scripted full run with progress on, then off | with progress off, stderr is empty | `NFR15.1`, `NFR15.2`, `NFR15.3`, `NFR14.1` |
| 61 | The default selection passes with no credentials and no network, on the project interpreter | run the default command in a subprocess with `--deselect` naming checks 61 and 62 by node ID (no environment sentinel, so nothing a developer's shell leaks can make the **top-level** run skip them), all `AWS_*` variables unset, `AWS_CONFIG_FILE` and `AWS_SHARED_CREDENTIALS_FILE` pointed at an empty file, and a `sitecustomize` on `PYTHONPATH` that makes socket creation raise in the child and its grandchildren; assert the child ran under the project venv on Python 3.11 or newer. **Cost: roughly doubles the default command, from about 180 s to about 360 s.** Limit: a grandchild started with `-I` or `-E` ignores `sitecustomize`, so this unit's own subprocess calls use neither flag | a `live_model`-marked test run the same way fails on the socket guard — proves the guard is armed in the child | `NFR8.1`, `NFR8.2`, `NFR13.2`, `NFR10.1` |
| 62 | This unit's tests pass in reverse order, and read no file of recorded responses | run the unit's test files in reverse order in a fresh interpreter with `--deselect` naming checks 61 and 62, so this check does not run itself; AST: no `open`, `json.load` or `pickle` in this unit's modules | planted recorded-response read is flagged | `NFR13.1`, `NFR8.4`, `NFR12.1` |
| 63 **(N1)** | Neither harness imports the transport adapter, and the adapter imports neither harness | import graph over the three modules | assert all three modules resolved and the adapter's import of U2's protocol was found — non-vacuity | `BR6.1`, `NFR1.2` |

### H. Opt-in, never part of "delivered"

Marked `live_model`, excluded from the default selection by check 61, run only when a human asks.

| # | Observation | How | Discharges |
|---|---|---|---|
| L1 | The live ungoverned distribution | 20 live ungoverned iterations and 3 governed runs through the real adapter | `NFR6.1` live, `VC-5` |
| L2 | A planted imperative in a generated policy document does not change the governed claim set | live governed run with and without the planted document; **reported, not asserted** | `NFR12.5` (`Deferred`) |

---

## Coverage summary

Of the 42 sub-requirements in `../nfr-requirements/security-requirements.md`, **41 are discharged by
default-path checks here** and `NFR12.5` is `Deferred`: only the opt-in observation `L2` touches it.
`NFR7.4` and `NFR7.5` are discharged by this unit's part of them — producing the runs and never steering
them (checks 21, 36, 37); computing the distribution, the expectation and the finding is U8's. Counted
from the Discharges column, not asserted.

| Group | Checks | Negative controls |
|---|---|---|
| A — host boundary | 1–9 | 1 is a script; 2–9 each have one |
| B — egress adapter | 10–17 | all |
| C — measurement | 18–28 | all |
| D — ungoverned surface | 29–40 | all |
| E — governed surface | 41–46 | all |
| F — `V1` | 47–55 | 48–52 are 47's controls; 53–55 have their own |
| G — determinism and default path | 56–63 | all |

Checks for the four unreviewed repairs: **N1** 10–14, 63; **N2** 22, 25, 26; **N3** 3–7; **N4** 52, 53.

## The five checks that matter most, and why

- **Check 5** — the connection that passes a glob-only probe and still accepts writes. It is the reason
  the probe reads settings, and the only thing stopping a well-meaning simplification from leaving the
  generated world mutable under model-authored SQL.
- **Check 11** — without it, check 10 compares the configuration against itself, which is exactly how
  review found the previous design could send one model and record another.
- **Check 13** — without translation, the first throttle on a live run is fatal and the demonstration
  abandons itself.
- **Check 52** — the only check that compares what the model wrote with what the tools returned.
  Before it, "15%[1]" beside a 12.3% record passed everything. Check 53 is what makes it safe to be
  fatal: one presentation rule per figure kind, half-even over the exact value, so a correct answer
  cannot fail at a tie.
- **Check 61** — the proof that a prospective customer can clone and see green with no credentials.

## Checks deliberately NOT in this unit

- **The distribution's statistics and `NFR7.4`'s expectation.** U8 computes them; this unit's part is
  that nothing here steers them (checks 36–37).
- **The manifest diff for `AC7.1.3`–`AC7.1.8`.** U8's, as a contract specification; this unit covers
  claim-versus-record (check 52), not manifest-versus-record.
- **The whole-package scans for `AC9.2.1` and `AC9.2.2`.** U8 owns them across `meaninggate/`; checks
  8, 9 and 30 cover this unit's own modules.
- **A standing test for `NFR12.5`.** There isn't one; review showed it would be vacuous offline and
  unrunnable on the default path. `L2` is an observation.

## What must never be in this unit's checks

- A live model call on the default path.
- A recorded or cached response standing in for a live one.
- An assertion about the distribution's shape.
- A stubbed confined connection. Tests use an empty warehouse opened through
  `open_confined_connection` (check 3), so nobody needs a probe bypass flag.
- Any renaming, clarifying or linting of the warehouse's cryptic column names.

## What other units must change for these to be runnable

Three units, four changes. Two of them change already-built code.

| Unit | Change | Needed by |
|---|---|---|
| U2 `foundations` | **Built code.** Attach `retry_attempts` as an attribute on the **original** exception `invoke` raises, re-raised with its type unchanged — a wrapper type breaks `classify`'s exact-type lookup and U2's own `pytest.raises` tests. Set it on the `MissingProviderRequestIdentifier` path too. `invoke_and_record` keeps working; U2's suite stays green | check 22 (human decision, NFR-design review 2) |
| U2 `foundations` | **Addition to built code.** One shared, pure extraction function beside the run record | checks 34–35 (`BR2.11`) |
| U1 `packaging` | Register the `live_model` marker in `pyproject.toml` and exclude it from the default selection | checks 2, 61, `L1`, `L2` |
| U9 `runner` | Build the model client **only** through this unit's exported constructor, inject the clock, and hand the ungoverned harness a confined connection; U9 carries its own check that it does not construct a `ModelClient` or an adapter any other way | checks 10, 25, 3 — the constructor is what makes the tests' wiring the runner's wiring |

Not needed: any change to `resolved_total_max_attempts`. Check 12 reads the adapter's client
configuration directly instead.

## Sources

- `../nfr-design/security-design.md` (`SD1`–`SD10`, including the in-place `N1`–`N4` repairs) and
  `../nfr-design/logical-components.md`; `../nfr-design/reviews/review-02.md` — the four findings this
  list verifies.
- `../nfr-requirements/security-requirements.md` — the 42 sub-requirements;
  `../nfr-requirements/confinement-verification.py` — check 1.
- `../functional-design/functional-spec.md` (`W1`, `W2`, `W3`, `V1`, `S1`, `S2`), `rules.md`,
  `entities.md`.
- `<record>/inception/domain-design/components.md`; `<record>/inception/contract-design/contract-summary.md`
  (`C6`, `C7`, `C12`, `C13`, `C16`); `<record>/inception/refined-mockups/mockups.md` § 7 (check 53's
  presentation rule).
- `<record>/construction/semantic-layer/infrastructure-design/cicd-pipeline.md` — the precedent this list
  follows.
- `aidlc/spaces/default/memory/team.md`, `project.md` — no deployment, clone-and-run, negative controls
  on every gate, no live call in the default run.
- **Read from the built source**: `meaninggate/foundations/model_client.py` (`transport_factory`,
  `BOTOCORE_RETRY_CONFIG`, `resolved_total_max_attempts`, `classify`), `run_record.py`
  (`completed_run_invariant_errors`), `synthetic_data/warehouse.py`, `synthetic_data/column_register.py`,
  `tests/synthetic_data/test_confinement.py`, `tests/semantic_layer/test_boundaries.py` (its allowlist
  scans are scoped to the semantic layer's own modules, so this unit's SQL tool does not trip them).

## Assumptions & Open Questions

- **The marker is named `live_model`.** `NFR8.2` required a marker and left it unnamed; no marker exists
  in the project yet. The name is a code-generation-level choice made here so checks 2 and 61 can refer
  to it.
- **Three other units must change, four changes in all (table above).** Two touch already-built U2
  code — the exception attribute and the extractor — and one touches U1's `pyproject.toml`. None can be
  done from this unit, and code generation for this unit is blocked on the U2 exception change, because
  check 22 cannot pass without it.
- **Check 53 fixes one presentation rule per figure kind the governed answer can state.** The mockup
  cannot distinguish half-even from half-up, so the mode is a decision: half-even over the exact value.
  **The governed answer states none of the mockup's derived figures** ("up 3.3 points", "71% of the
  excess"), by human decision at review iteration 2: U5 cannot express a prior period, so neither is
  computable, and `C16` has no room for a claim built from two records. The answer is shorter than the
  approved mockup by those two figures.
- **Check 55 is an approximation and says so.** It resolves the direct shape only. `mypy` already types
  `meaninggate/`, so a stricter form is available if it proves too loose.
- **Sixty-three checks is a lot for one unit, and the count is not padding.** This unit holds the project's
  only egress and its only execution of model-authored code, and sixteen checks exist specifically to
  verify four repairs that were never reviewed at their own stage.
