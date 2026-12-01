# Security and Quality Design — unit `harnesses`

Ten design decisions, `SD1`–`SD10`, covering all 42 sub-requirements from
`../nfr-requirements/security-requirements.md`.

The shape of this design follows from one fact: **this unit holds the project's only egress and its
only execution of model-authored code.** So the design is organised around boundaries rather than
around layers — where data leaves, where untrusted text enters, and what each of those is confined
to.

Three of the requirements arrived here with **defective verification columns**, found at the
requirements review and unfixable there because the artifact was frozen once its verdict was
recorded. This stage resolves them rather than carrying them forward: `SD4`, `SD8` and `SD10` each
say which requirement they repair and how. That is the honest use of a design stage — a requirement
whose check cannot be written is not a requirement yet.

---

## `SD1` — One egress adapter on `B1`, reached through one client method

**Design.** Both harnesses hold a `ModelClient` handed to them at construction. The client is U2's and
is never subclassed, wrapped, or decorated here.

**This unit owes the Bedrock request/response mapping, and the first draft of this decision denied it.**
`_BedrockTransport.invoke` in U2 raises `NotImplementedError` whose message says the mapping "belongs to
the harnesses unit (U6); foundations supplies the transport boundary only", and `_resolve_transport`
builds exactly that object on the live path. So `ModelClient.invoke` raises on every real call today,
and the code that composes the wire request, decides whether tool definitions travel with it, and parses
the raw response is **this unit's to write**. The first draft claimed "neither harness talks to a
provider SDK" and offered "two call sites and `ModelClient.invoke`" as the whole audit story; that was
false, and it mattered because `NFR11.1` was recorded against it on precisely that premise.

**The corrected shape.** One module in this unit — call it the transport adapter — implements U2's
`ModelTransport` protocol and is the only place provider-shaped code exists:

- It is injected into `ModelClient` through its existing `transport_factory` seam, so U2 keeps
  ownership of the *contract* (`C7`) while this unit supplies the *body*. No dependency is inverted:
  U2 never imports U6, U6 implements U2's protocol, and the runner wires the two together. **U2 does
  change in one small place** — see `SD6`, which needs the retry count carried on the raised exception.
- It sits **on** `B1`, not behind it: it is the egress. The audit story is therefore three places —
  two harness call sites, `ModelClient.invoke`, and this adapter — and the adapter is where a reader
  looks for what actually goes on the wire.
- **It may log nothing.** Not the prompt, not the response, not the request identifier, not the
  credential. `NFR12.3`'s prohibition lands here first and hardest, because this is the one module
  where a credential, a region and the full prompt meet.
- It resolves credentials at **call** time, never at import (`SD7`), so importing it stays free.
- It stringifies nothing on the inbound path that `SD3` depends on: `_to_response` already
  stringifies every tool argument, so "every governed invocation begins as a pair of strings" is true
  regardless of what the adapter does. What the adapter **does** decide is whether the model is shown
  legal enum values with the tool list, and that choice drives `SD3`'s rejection rate directly.
- It introduces **no new dependency**: `boto3` is already pinned and already imported by U2.

**One call site means one *method*.** Under `SD6` the compatible entry point is bare `invoke`, not
`invoke_and_record` — see `SD6`, which explains why and what moves with it.

**Three responsibilities of the path the adapter replaces move with it.** `transport_factory` is a
**zero-argument** callable and it bypasses `_build_bedrock_transport` entirely, so everything U2 does on
that path stops applying. Review iteration 2 found the previous draft restated none of it. Each is now
part of the adapter's design, and each has a check:

1. **One configuration, not two.** `ModelTransport.invoke` carries only the prompt and the tools, so the
   adapter must put the model identifier, the temperature and `max_tokens` on the wire itself — and a
   zero-argument factory cannot hand it the client's configuration. Left alone, the adapter would hold
   its **own copy**, while `_to_response` stamps `model_identifier` and `temperature` from the
   *client's* configuration rather than from what was sent. `append_iteration`'s header re-check would
   then compare the configuration against itself, and a mismatched adapter could send one model and
   record another with every check passing. **Design:** the runner builds the adapter from the **same**
   `ModelInvocationConfiguration` instance it gives the client (the factory closes over it), and the
   adapter reads model and temperature only from that instance. **Check:** a test captures the outgoing
   request and asserts its model and temperature equal the client's configuration, with a negative
   control that builds an adapter from a different configuration and is detected.
2. **Retries stay visible.** `BOTOCORE_RETRY_CONFIG` (`max_attempts: 0`) is applied only inside
   `_build_bedrock_transport`. A boto3 client built without it inherits legacy retries, which happen
   silently inside one call and break the team rule that retries are visible in the record — measured
   at review. `resolved_total_max_attempts` would still pass, because it inspects a client the live path
   no longer uses: the factory-versus-wiring gap `SD2` found for the connection, one boundary over.
   **Design:** the adapter constructs its boto3 client with `BOTOCORE_RETRY_CONFIG` and **exposes that
   client** through a read-only property, the same seam U2's `_BedrockTransport.client` already
   provides. **Check:** read `meta.config.retries` on the **adapter's** client and assert it is exactly
   `{'mode': 'standard', 'total_max_attempts': 1}`. U2's `resolved_total_max_attempts` cannot be used
   for this — it takes a configuration and builds its own client — and a default client has **no**
   `total_max_attempts` key at all (measured: `{'mode': 'legacy'}`), so a check that defaults a missing
   key to 1 would pass on exactly the client it exists to reject.
3. **Provider errors are translated, with no provider text.** `classify` maps only U2's own four
   exception types, and a botocore `ThrottlingException` classifies as `OTHER`, which is **fatal** —
   measured. As the previous draft stood, the first throttle on a live run would abandon it. Only the
   adapter can translate. **Design:** the adapter maps provider errors onto `ModelThrottled`,
   `ModelTimeout`, `ModelAccessDenied` and `ModelNotEnabled`, and anything else onto `OTHER`:

   | Provider failure | Class |
   |---|---|
   | `ThrottlingException`, `ServiceUnavailableException`, `ModelNotReadyException`, `ServiceQuotaExceededException`, `InternalServerException` | throttled (retryable) |
   | `ModelTimeoutException`; botocore `ReadTimeoutError`, `ConnectTimeoutError`, `EndpointConnectionError`, `ConnectionClosedError` (not `ClientError`s) | timeout (retryable) |
   | `AccessDeniedException`, `UnrecognizedClientException`, `ExpiredTokenException`; botocore `NoCredentialsError` (not a `ClientError`) | access denied (fatal) |
   | `ResourceNotFoundException` for the model identifier | model not enabled (fatal) |
   | anything else | other (fatal) |

   Bedrock reports "model access not granted" with the same `AccessDeniedException` code as a
   credential failure, so the two cannot be told apart by code. The adapter does **not** read the
   provider message to separate them: both are fatal, and U2's fatal message names the model and region
   either way, so the distinction would buy guidance at the cost of handling provider text.

   The translated exception carries the class and **no provider message text**, and it is raised
   **`from None`**. That clause is load-bearing: a translation raised inside `except ClientError` with a
   clean `str` and `repr` still carries the provider exception on `__context__`, and the formatted
   traceback then contains the provider's text — measured with a planted secret. An exception's string
   form or its traceback propagating to the runner is a leak that "may log nothing" does not cover.
   **Check:** one fixture per row of the table asserts its class, and a planted credential-shaped
   provider message is asserted absent from the translated exception's **formatted traceback**.

**The runner cannot mismatch the adapter and the client, because it does not build them separately.**
This unit exports one constructor that takes a `ModelInvocationConfiguration` and returns a
`ModelClient` whose transport factory closes over that same instance. Checks on the adapter's
configuration therefore test the wiring the runner actually uses, not a copy the tests assembled.

**Two costs of `C7`'s split, recorded rather than fixed here because they are U2's code.** A
`ModelClient` built without a factory still raises `NotImplementedError`, which classifies as `OTHER`,
and the resulting fatal message tells a credentialed user to "configure model access" — misleading in
exactly the fail-informatively way the team rules forbid. And U2's module docstring ("the one component
that constructs a model client") becomes false once the adapter builds the boto3 client. Both belong to
U2; the runner avoids the first by always supplying the factory.

**Why this shape.** `TC-5` and `AC8.1.3` require identical model and temperature on both sides, and
`BR3.3` makes that structural *between the two harnesses*: `ModelClient.invoke` has no model or
temperature parameter, both are read off a single configuration, and one client instance serves both
harnesses. **That claim was overstated in the previous draft** — it called two temperatures
"unrepresentable", which stopped being true the moment the adapter had to put a temperature on the wire
itself. Between the harnesses it remains structural; between the client's record and the wire it is
**checked**, by responsibility 1's outgoing-request test above.

**Blast radius.** Everything that can reach a provider is reachable from three places: the two harness
call sites and this unit's transport adapter. An auditor asking "what leaves this machine?" reads those
three, not a framework — and the adapter is the one that answers the question. The adapter is a third
component of this unit and is listed as one in `logical-components.md`.

**Satisfies.** `NFR2.5`, `NFR8.3`, `NFR11.1`, `NFR12.3`, `NFR14.2`.

## `SD2` — Defence in depth at the SQL boundary, with the connection injected rather than opened

**Design.** The ungoverned harness **receives** an already-confined connection; it never calls
`open_confined_connection` itself and never calls `duckdb.connect`. The governed harness receives no
connection at all and reaches the warehouse only through U5's executor.

**Why injection rather than construction.** Two reasons, and the second is the real one.

1. It puts the connection's configuration outside the module that hands model-authored text to it,
   so a change to this unit cannot loosen the confinement.
2. **It makes the confinement testable without this unit.** `tests/synthetic_data/test_confinement.py`
   — 13 tests, already shipped in U3's suite and in the default selection — is the standing guard,
   and it guards the factory rather than the caller. If this unit opened its own connection, the
   guard would be testing something the harness does not use.

**The two mechanisms are independent and cover disjoint threats**, established by measurement rather
than argument:

| Mechanism | Protects | Evidence |
|---|---|---|
| `read_only=True` | The generated world from mutation | `CREATE`/`INSERT`/`DELETE`/`DROP` refused |
| `enable_external_access=false` | The host from the model's SQL | file read, file write, `ATTACH`, `INSTALL`, `LOAD`, `glob` all refused; DuckDB makes it irreversible for the process |
| `lock_configuration=true` | Configuration freeze — defence in depth | `SET lock_configuration = false` refused; **not** what holds the main guarantee up |

`read_only` alone blocks **none** of the filesystem probes, which is why both are required and why
"it's read-only, that's enough" is the dangerous simplification to guard against.

**The ungoverned harness probes the connection it is handed, at construction, and refuses to run if the
probe fails.** Injection keeps configuration out of this unit, but it also means a caller could hand
over the wrong connection — and U3's guard cannot see that, because it tests the *factory*, not the
*wiring*. So the harness checks the object it actually received.

- **The probe reads settings; it does not rely on a behavioural escape.** It asserts
  `current_setting('access_mode') = 'read_only'` **and** `enable_external_access = false`, and also
  `lock_configuration = true`. A single `glob` probe is **not** sufficient, and review measured why: a
  read-write connection with external access disabled refuses `glob` and **accepts writes**, so it
  would pass a glob-only probe while leaving the generated world mutable.
- **One negative control per mechanism.** A `read_only`-only connection (external access still on), a
  read-write connection with external access off, and a `read_only` connection with external access
  off but the configuration unlocked must each be refused. Both shapes were
  measured on DuckDB 1.5.5 and both are distinguishable from the confined connection by the settings the
  probe reads.
- **The failure mode is a named exception raised at construction**, before any model call. So it is
  never recorded as an iteration outcome and never reaches `SD6`'s error branching: a mis-wired
  connection is a programming error, not a measurement.
- **Cost.** The probe runs at construction, not import, so `SD7`'s import purity and the no-credential
  default path are untouched. Tests that construct the ungoverned harness must hand it a *real* confined
  connection rather than a stub; that is cheap — an empty warehouse file in a temporary directory,
  opened through `open_confined_connection` — and it is stated here so that nobody adds a bypass flag
  for tests.

**Satisfies.** `NFR1.1`, `NFR1.2`, `NFR12.1`, `NFR12.2`, `NFR12.4`.

## `SD3` — A closed typed tool surface, with one coercion site as the real boundary

**Design.** Four governed tools, enumerated as `GovernedToolDescriptor` records. Every parameter is
an `Enum`, a `Literal`, or a dataclass of those. **One** coercion function converts the model's
string arguments into those types, and no backing component is callable with a value that has not
passed it.

```
model → (name, [(str, str)]) → coerce_tool_arguments → typed request → backing component
                                      │
                                      └── out of enum → tool result naming the legal values
```

**Why the coercion site is the design's centre and not the type hints.** The built transport carries
tool arguments as `tuple[tuple[str, str], ...]` and its tool list as names only, with no schema. So
**every governed invocation begins as a pair of strings**, and a `typing.get_type_hints` check over
the surface proves something about annotations while proving nothing about what the model sent. An
implementation can satisfy `AC9.2.3` statically and still hand raw model text to the governed path.
The coercion site is where `TC-8` actually holds, and confining it to one place is what makes it
checkable by an AST scan.

**Rejection is recoverable, deliberately.** An out-of-enum argument returns a tool result naming the
parameter and its legal values, and the model chooses again. It does not raise, and it does not
default. Two wrong alternatives: raising makes the governed harness brittle where `AC3.5.3`'s
evaluation set is *built* to ask for metrics that do not exist; defaulting silently answers a
different question, which is the worst outcome available on a governed path.

**Note the asymmetry with `SD4`:** a bad **input** is handed back to the model; an unsubstantiated
**output** is fatal.

**Satisfies.** `NFR12.4` (with `SD2`), and the input half of `NFR12.5`.

## `SD4` — One validation gate, before the answer leaves the unit, fatal

**Design.** `V1` runs **five** checks on every governed answer before it is returned: every numeric
token followed by a marker; every marker resolving to exactly one entry and every entry referenced;
every entry carrying all four provenance parts; the root-cause claim carrying a graph path and a policy
citation; and **every marked figure exactly equal to the presented string of the tool result its marker resolves to**. Any failure
fails the run.

**The fifth check closes a gap nothing else owned.** On the governed path the **model** writes the
prose from tool results, and the first four checks test markers and provenance — none compares the
number a marker stands next to with the record behind it. So "15%[1]" beside a record whose value is
0.123 passed every check, U8's manifest-against-record diff passes too, and scan `A1` never sees
model-written text. **Decision (human, at NFR-design review iteration 2):** add a fifth check.

**How check 5 works — revised after infrastructure-design review iteration 1, which found the first
version would reject the approved answer.** That version compared each marked token with
`present(record)` under a rule covering rates and money. But the mockup's governed answer
(`refined-mockups/mockups.md` § 7) marks **seven** figures — "11.2%", "3.3 points", "71%", a date, "9",
"120" and "$4.7M" — and the rule covered two, so a fatal check 5 would have failed the design's own
target answer. It also left the rounding mode open while the model saw only a raw `repr`, and Python's
float formatting and half-up rounding disagree at ties (45/400 formats as "11.2", rounds half-up to
"11.3") — so a correct answer could fail the gate. Both measured.

**The design now:**

- **Every figure the prose may state arrives from a governed tool as a presented string**, alongside
  its value and provenance. The model copies strings; it never formats, rounds or computes.
- **The harness, not the model, assigns each tool result its marker, and each metric tool result
  carries exactly one presented string.** So the model cannot choose which result a marker points to,
  and a marker resolves to one string without any matching step. (Infrastructure-design review
  iteration 2 found the resolution step unspecified; `C16` carries no record identifier to do it.)
- **Check 5 is an exact string match**: every marked token in the prose must equal a presented string in
  the tool result its marker resolves to. This works for every kind of figure, because the tool, not
  the check, knows the kind.
- **There is one presentation site, `present`, with one rule per figure kind**, each fixed from the
  mockup: a rate is a percentage to one decimal place ("11.2%"); a money figure is millions of currency
  units to one decimal place ("$4.7M"); a count or a day count is an integer ("9", "120"); a date is
  ISO 8601 ("2026-04-01").
- **The rounding mode is pinned: half-even, applied to the exact rational value** (the record's integer
  numerator over its integer denominator, as a `Decimal`), never to a float. This matters beyond ties:
  float formatting and exact half-even disagree at 1 014 ties across denominators up to 4 000
  (measured at review), for example 23/80, which is "28.8%" exactly and "28.7%" through a float. Any
  other unit that renders the same record through a float will print a different figure, so `present`
  is the one place a governed figure is rendered.
- **The governed answer states no derived figure — no difference and no share.** Decision (human, at
  infrastructure-design review iteration 2), withdrawing the `derive` step the previous revision added.
  It could not be built: U5's `TypedMetricRequest` carries only `metric`, `version` and `time_anchor`,
  and `time_anchor` selects a date column rather than a window, so no prior period can be requested
  and neither of the mockup's derived figures — "up 3.3 points" and "71% of the excess" — can be
  computed from anything U5 returns. And frozen `C16`'s `GovernedClaim` holds one metric version and one
  lineage identifier, so a figure combining two records has nowhere honest to put its provenance.
  **The governed answer is therefore shorter than the approved mockup**, by those two figures. Restoring
  them needs a reporting-period field in built U5 and a declared `C16` deviation, both outside this
  unit.

A mismatch is fatal like the other four checks. Its negative control is a planted "15%[1]" against a
tool result whose presented string is "12.3%".

**What check 5 does not close, stated as a limit.** It closes fabrication: a figure no tool returned
cannot pass. It does not close misattribution in prose — a real presented string, correctly marked,
placed in a sentence about a different subject. That is a property of what the model says around the
figure, and no check here reads meaning. This is also where `NFR3.2`'s "rounding happens at
presentation only" becomes a checked property: `present` is the only rounding on the path.

**Provenance is read, never composed — including for non-numeric claims.** A numeric claim takes all
four parts from its metric result record. A non-numeric claim — graph path, absence finding, policy
citation, and therefore the root-cause conclusion itself — takes its graph path and citation from the
traversal result and its metric version and lineage identifier from the metric record whose figure it
explains. `GraphPath`, `AbsenceFinding` and `PolicyCitation` carry neither of the latter two, so
without this rule the claim the demonstration turns on is unemittable.

**`SD4` repairs `NFR3.2`, whose check as written cannot be implemented.** `NFR3.2` says to compare a
claim's `unrounded_value` against the record's. Frozen `C16`'s `GovernedClaim` has no such field: it
carries the two identifiers, `claim_text`, `reference_marker` and the four provenance identifiers. So
a generator following `NFR3.2` literally has two ways out and both are bad — add a field to a frozen
contract without declaring a deviation, or compare the record against itself, which is the
single-process tautology this project has a recorded learning about.

**The design decision:** no field is added, and **the numeric-fidelity comparison is assigned to the
contract that already specifies it** — U8 compares the manifest string against
`repr(record.unrounded_value)` for `AC7.1.3`–`AC7.1.8`. Two precisions the first draft got wrong:
that check exists **as a contract specification, not as code** — U8 is unbuilt — and it compares
*manifest against record*, not *claim against record*.

**Two residual obligations stay here.** `NFR3.2`'s "rounding happens at presentation only" is closed by
`V1` check 5 above, which is the claim-versus-record comparison U8's check does not make. And
`NFR3.1`'s no-arithmetic rule over **this unit's own code** needs a scan of its own. The first draft
pointed that at "`SD10`'s scan", which does not exist — `SD10`'s one scan is over test assertion
expressions. The designed check:

**Scan `A1` — no arithmetic on a record-derived numeric.** Over this unit's modules, for every name
bound from a `MetricResultRecord` field, assert that no arithmetic operator, no `round`, and no numeric
format conversion is applied to it. **This is a conservative syntactic approximation and the design says
so**: Python cannot decide the dataflow property statically, because a helper call, a dict or a tuple
unpack escapes the scan. It resolves the **direct** shape — attribute access on a name bound from the
record — and its negative control is a planted re-rounding, which makes it non-vacuous for that shape.
`mypy` already types `meaninggate/`, so a stricter form is available later if the approximation proves
too loose. **Exactly one site is allowlisted, and `A1` asserts the allowlist holds exactly it:**
`present`, the one place a figure is rounded or formatted. Rounding at presentation is what `NFR3.2`
requires, so `present` is the requirement's mechanism rather than an exception to `NFR3.1`. Everywhere
else in this unit, arithmetic or formatting on a record-derived value is flagged, including a lossy
conversion when serialising a record into a tool result; a lossless `repr` is permitted. `A1` covers this unit's code; `V1` check 5 covers the model's prose. Neither
substitutes for the other.

**Satisfies.** `NFR3.1`, `NFR3.2` (presentation half by `V1` check 5; record half by U8), `NFR4.1`, `NFR4.2`, `NFR4.3`, `NFR4.4`,
`NFR4.5`.

## `SD5` — Determinism by construction, with one deliberate exception

**Design.** Identifiers derive from the run record identifier and the iteration ordinal. No clock
reading, no `uuid4`, no builtin `hash` on either harness's path. Every governed answer carries a
`prose_rendering_digest` so identity across the three runs is a comparison of one value.

**The exception is load-bearing and must not be "fixed".** The **provider's** request identifier is
taken from the response and never synthesised. The two halves pull opposite ways on purpose:
derived identifiers give reproducibility, and a provider-supplied identifier is the only thing that
proves twenty distinct calls happened. Making both derived would satisfy determinism and destroy
`AC2.2.2`'s anti-replay evidence — which is exactly why that criterion was rewritten upstream to
demand the provider's own value.

**Satisfies.** `NFR2.1`, `NFR2.2`, `NFR2.3`, `NFR2.4`, `NFR2.5`, `NFR6.2`.

## `SD6` — The measurement is append-only, single-writer, and sequential

**Design.** One iteration is one agent loop. Each loop appends exactly one record entry as it
completes, carrying the final round trip's provider request identifier and the loop's summed token
usage. Iterations run sequentially.

**This forces three things into this unit, and the first draft of this decision stated none of them.**
`ModelClient.invoke_and_record` appends one `RunIteration` **per invoke**, taking `answer_value`,
`token_usage` and `retry_attempts` from that single round trip. It cannot sum across a loop, and using
it per turn produces exactly the completion-invariant failure the blast-radius table warns about. So
this unit calls bare `invoke` for each turn and appends the iteration itself. Consequently:

1. **U2's `BR1.5` never-drop-a-failure guarantee moves here** (this unit's counterpart is `BR2.10`).
   It currently lives in `invoke_and_record`'s `except` arm, which appends an `ERROR` iteration and only
   then re-raises. Bypassing that method leaves the guarantee with no implementation on the harness path
   — for the one requirement group whose whole point is that a failed call is a recorded outcome. This
   unit therefore reproduces that branch: append the error iteration, then propagate.
   **The error iteration needs its retry count, and today only a private attribute holds it.** `invoke`
   re-raises the original exception and leaves the count in `_last_retry_attempts`; U2's own error arm
   reads that private member. Recording zero instead would hide exactly the retries `BR1.5` and the team
   rule require to be visible. **Decision (human, at review iteration 2): U2 changes so the exception
   `invoke` raises carries `retry_attempts`.** The count then travels with the failure it describes,
   this unit reads a public field, and nothing here depends on U2's internals. `invoke_and_record`
   keeps working unchanged. This is a small change to built U2 code and its tests, and U2's existing
   suite must stay green.
   **The change has exactly one compatible form** (infrastructure-design review, measured): the count
   is attached as an attribute to the **original** exception, which is then re-raised with its type
   unchanged. `classify` looks up the exception's exact type, and U2's suite asserts
   `pytest.raises(ModelThrottled)` and similar, so a wrapper exception would turn every class into
   `OTHER` and break those tests. The attribute is also set on the `MissingProviderRequestIdentifier`
   path, which `_to_response` raises outside the retry loop.
2. **The synthetic `error:`-prefixed identifier becomes this unit's to mint**, where U2 documents it as
   the only identifier U2 mints. That is an explicit, named exception to `SD5`'s
   never-synthesise-a-provider-identifier rule, and it is narrow: it applies only where the provider
   returned none, and only on the error path.
3. **`invocation_timestamp` comes from a clock the runner injects, called once per invocation.** The
   field is required on every `RunIteration`, `AC2.2.2` requires it to be **each iteration's own**
   invocation timestamp, and `SD5`/`NFR2.4` forbid a clock reading in either harness's code. The
   previous draft resolved that by deriving the value "from the run header", which gave all twenty
   iterations the time the run started — **fabricated evidence in an anti-replay criterion**, the exact
   shape `SD5`'s asymmetry exists to forbid. **Decision (human, at review iteration 2):** the runner
   hands each harness a clock callable; the harness calls it immediately before each invocation, so
   every iteration records a real, distinct time while the clock itself is read outside this unit's
   code. Tests inject a fake clock with a fixed start and step, which keeps reruns deterministic. On
   the error branch the same call supplies the failed iteration's timestamp, so no branch lacks one.
   **"Per invocation" means per iteration:** the clock is called once, immediately before the
   iteration's first round trip, and that one value is the iteration's timestamp whether it succeeds or
   fails. Round trips inside a loop do not call it again.

**Sequential is a specification, not a preference.** `RunRecordStore` is **not synchronised**:
`_append` opens the file per call and its seen-identifier set is an unguarded `set`. Concurrent
appends would race on both the file and the distinct-provider-identifier invariant that `AC2.2.2`
rests on. Identifier determinism would survive concurrency; the invariant would not. Making this
concurrent therefore requires a lock in U2's store — another unit's change.

**`retry_attempts` counts only repeated failed calls, never a loop's ordinary tool turns.** `C6`
already points this way: it specifies that `ModelThrottled` and `ModelTimeout` retry with backoff and
each retry increments `retry_attempts`. Those are failures, not turns. A loop of four successful
round trips records zero retries.

**Failure branches by error class, not by judgement.** Retryable-and-exhausted appends an error
iteration and continues to the next ordinal. Fatal appends and **abandons the run**, propagating with
the model identifier and region. `run_record.py`'s `FATAL_ERROR_CLASSES` and
`RETRYABLE_ERROR_CLASSES` already partition every member, so this design reads that partition rather
than restating it. Continuing past a fatal class would report twenty identical failures as a
"distribution", which is what `AC4.3.2` forbids.

**Satisfies.** `NFR6.1`, `NFR6.3`, `NFR6.4`, `NFR7.1`, `NFR7.3`, `NFR12.3`.

## `SD7` — The no-credential path is the default path

**Design.** Importing either harness module resolves no credentials, constructs no client, and opens
no connection. The client is constructed by the caller and injected. Every live-call path sits behind
an explicit opt-in marker; the default test selection excludes it.

**Why import purity is called out.** A module-level client construction would make the *whole* suite
require credentials, and this project has already been bitten by import-time side effects once — the
reference spike seeds the global RNG at import, which is why any suite importing it becomes
order-dependent. The same shape here would be worse, because it would fail rather than merely
perturb.

**No substitution, ever — and `OQ4` is OPEN, not resolved.** The first draft of this decision said
`OQ4` "is resolved against a replay cache being inside this boundary". That overstated a human answer
into a record fact: `OQ4` is still open in `requirements.md` with a named owner, and open in
`stories.md`, `personas.md`, `mockups.md` and `components.md`. `AC2.2.8` is explicitly conditional on
it, and `personas.md` gives a credential-less reader a path that depends on it. Asserting it resolved,
in the direction that voids a criterion and removes a persona's path, is a scope decision belonging to
its owner.

The accurate statement: **this design builds no substitution mechanism of any kind, so `AC2.2.8` has
nothing to land against unless `OQ4` later resolves in favour of a cache.** The effect is in the safe
direction and the design does not depend on the question being settled. A reader without credentials is
told what is missing by U2's fatal message, which names the model, the region and the model-free
command.

**The interpreter floor is part of this decision, not an aside.** `NFR10.1` requires Python 3.11 or
newer inside the project's virtual environment. It belongs here because the default, credential-free
path *is* the environment: the venv is what the documented test command runs in, and no syntax below the
3.11 floor is used. Recorded explicitly because the first draft mapped `NFR10.1` here without `SD7`
mentioning it at all.

**Satisfies.** `NFR8.1`, `NFR8.2`, `NFR8.3`, `NFR8.4`, `NFR9.1`, `NFR10.1`, `NFR13.1`, `NFR13.2`.

## `SD8` — Untrusted generated text: constrained in, validated out, observed under a marker

**Design.** Generated policy-document text reaches the governed model's context as citation material.
It is treated as data. Two independent constraints bound what it can do, and neither is a filter on
the text itself:

- **Inbound**, `SD3`: the model can only act through four tools whose every parameter is an
  enumerated value. There is no tool that accepts free text, so an instruction cannot become a query.
- **Outbound**, `SD4`: every figure in the answer must resolve to a real metric record. A model that
  followed a planted instruction still cannot produce an untraceable figure.

**`SD8` repairs `NFR12.5`'s verification, which as written is vacuous or unrunnable.** `NFR12.5` asks
for a planted-imperative fixture fed through the governed path with the claim set and digest asserted
unchanged. Offline, the only available mechanism is the repo's `ScriptedTransport` pattern — and a
scripted response *cannot* follow a planted instruction, so the digest is unchanged by construction
and the test proves nothing. With a live model it needs credentials the default path forbids, and
"unchanged" has no baseline, because the prompt differs between the two runs and `NFR2`'s identity
guarantee covers three runs of **one** invocation on the same input.

**The design decision:** `NFR12.5`'s requirement stands; its verification becomes an **opt-in,
marker-gated observation** under `SD7`'s marker, reported rather than asserted, with the two
structural constraints above as the standing protection. Recorded as a limit rather than presented as
a test, because what actually protects the governed answer here is the tool surface and `V1`, not a
check on prose.

**Satisfies.** `NFR12.5` (requirement retained, verification reassigned).

## `SD9` — Progress as presentation, never as record

**Design.** Progress lines go to `stderr`, one per ungoverned iteration and one per governed run, so
no interval longer than one model call passes without output. ASCII, within eighty columns, and
**silent by default** — enabled explicitly, which matches the opt-in half of U4's gate pattern (the stream does not; see below).

Progress never enters the run record. The record holds measurements; the terminal holds presentation.
Twenty sequential live calls is the longest silent stretch in the demonstration, which is the whole
reason `NFR15` binds a `library` unit at all.

**`SD9` DIVERGES from U4's gate on the stream, and the first draft claimed it matched.** U4's gate is
silent by default in exactly the same way — that half matches — but it prints to **stdout**. This unit
uses `stderr`, because `NFR15.2` makes progress presentation while the report owns stdout. The
divergence is deliberate and is named here so nobody "fixes" it toward the existing pattern; whether U4
should then follow the demo's convention is a question for the runner unit, which owns the terminal.

**No credential material in progress output.** `NFR12.3` is partly `SD9`'s: a progress line names the
iteration ordinal and nothing about the request. The record half and the fatal-message half are
`SD1`'s and `SD6`'s.

**Satisfies.** `NFR12.3`, `NFR14.1`, `NFR15.1`, `NFR15.2`, `NFR15.3`.

## `SD10` — One extractor, in U2, pure and deterministic

**Design.** Rate and dollar extraction is a single pure function living in U2 beside the run record.
This unit calls it when recording; the verification unit calls it when reading `answer_value`.

**Why it cannot live here.** `RunIteration` carries the verbatim prose and no numeric field, so the
extracted figure reaches no file. U8 is the only unit permitted to compute the distribution and is
forbidden from importing the ungoverned harness. U2 is the one place both units may reach. Because
extraction is deterministic over the same prose, U6's figure and U8's are **one figure recovered
twice**, not two measurements that happen to agree.

**Extraction never selects.** Exactly one stated figure, or none. A tie-break among candidates that
correlated with the governed answer would manufacture the finding; one that correlated inversely
would manufacture the spread. Both are invisible in the output.

**`SD10` repairs `NFR7.2`'s verification, which used a forbidden shape.** `NFR7.2` proposed deciding
"no test asserts a property of the distribution's shape" partly **by reading the unit's own test
names**. A test's name is not evidence of what it asserts — a test called
`test_records_each_iteration` can assert a spread — and this is precisely the
substring-over-source-text pattern the project's standards name. The decidable form: scan the
**assertion expressions** in this unit's tests for references to distribution statistics, and treat
the naming convention as a review obligation rather than a check.

**Satisfies.** `NFR7.2` (verification repaired), `NFR7.4`, `NFR7.5`.

---

## Where each NFR category's pattern applies

| Category | Pattern | Decisions |
|---|---|---|
| Security — egress | One adapter on `B1`, one client method, one configuration, injected client | `SD1`, `SD7` |
| Security — code execution | Two independent confinement mechanisms, injected connection, guard in U3 | `SD2` |
| Security — untrusted input | Enumerated tool surface, one coercion site | `SD3`, `SD8` |
| Security — output integrity | One fatal five-check validation gate before egress, including figure-equals-record | `SD4` |
| Security — secrets | Never recorded, never logged; fatal messages name model and region only | `SD1`, `SD6` |
| Reproducibility | Derived identifiers, digest, one deliberate exception | `SD5` |
| Reliability | Append-as-it-happens, error-class branching, fail fast on fatal | `SD6` |
| Test independence | Import purity, injected collaborators, marker-gated live paths | `SD7` |
| Observability | `stderr`, per-iteration, silent by default | `SD9` |
| Measurement integrity | One pure extractor, no selection | `SD10` |

## Sources

- `../nfr-requirements/security-requirements.md` — all 42 sub-requirements `NFR1.1`–`NFR15.3`, the
  measured confinement tables, and the `read_only` negative control; `../nfr-requirements/
  tech-stack-decisions.md` — `D1`–`D8`; `../nfr-requirements/confinement-verification.py` — 17
  checks, exit 0; `../nfr-requirements/reviews/review-01.md` and `review-02.md` — the defective
  verification columns `SD4`, `SD8` and `SD10` repair.
- `../functional-design/functional-spec.md` — `W1`, `W2`, `V1`, `S1`, `S2`, `W3`;
  `../functional-design/rules.md` — the 41 `BRx.y` rules; `../functional-design/entities.md`.
- `<record>/inception/contract-design/contract-summary.md` — `C6` (record format, the iteration and
  retry definitions, and the `ModelThrottled`/`ModelTimeout` retry specification), `C12`, `C13`,
  `C16` (`GovernedClaim`'s field list, and `AC7.1.3`–`AC7.1.8`'s manifest comparison that `SD4`
  reassigns to), `DistributionObservation`.
- `<record>/inception/domain-design/components.md` — the two harness declarations and
  `RunRecordStore`; `decisions.md` — `ADR-007`, `ADR-011`.
- `<record>/inception/refined-mockups/mockups.md` § 7 — the governed answer's rendered figures, which
  fix `V1` check 5's presentation rule.
- `./reviews/review-01.md`, `./reviews/review-02.md` — iteration 2 ended NOT-READY with the review
  budget spent; the human chose to apply its four blocking findings in place (`N1`–`N4`) and have the
  infrastructure-design review verify them. The three human decisions it produced — the
  exception-carried retry count, the runner-injected clock, and `V1` check 5 — are marked as such where
  they appear.
- `<record>/ideation/feasibility/constraint-register.md` — `TC-5`, `TC-7`, `TC-8`, `TC-9`, `OC-1`,
  `VC-2`, `VC-5`, `VC-6`, `VC-7`, `DC-1`, `LC-2`.
- `aidlc/spaces/default/memory/team.md`, `project.md` — model access failing closed, the forbidden
  cached response, owned randomness, no import-time side effects, negative controls on every gate.
- **Read from the built source**: `meaninggate/foundations/model_client.py`,
  `meaninggate/foundations/run_record.py` (`_append`'s per-call open and the unguarded seen-identifier
  set that make `SD6` sequential), `meaninggate/synthetic_data/warehouse.py`,
  `tests/synthetic_data/test_confinement.py` (13 tests, the standing guard `SD2` relies on).

## Assumptions & Open Questions

- **`NFR3.2` is split between this unit and U8, and the split is worth seeing.** `V1` check 5 and
  `present` cover the presentation half here; the record half — the unrounded value surviving on the
  record — is U8's manifest comparison, which exists as a contract specification and not yet as code.
  Adding a field to frozen `C16` instead would be a contract change and not this unit's to make.
- **The governed answer omits the mockup's two derived figures, by human decision.** "Up 3.3 points"
  and "71% of the excess" need a prior period U5 cannot express. The answer is shorter rather than
  unchecked; restoring them is a U5 change plus a `C16` deviation, not this unit's work.
- **`SD8` downgrades `NFR12.5` from a test to a marker-gated observation.** The requirement is
  unchanged; what changes is the claim about how it is verified. The honest position is that the tool
  surface and `V1` are the protection and a prose check would be theatre.
- **`SD3`'s rejection path costs round trips the record cannot see.** `FR9.3`'s 23 is 20 + 3, and its
  own verification is that "the header states both, and the actual call count matches" — so the only
  coherent reading is **iterations**, not provider round trips, which `W1` and `W2` already guarantee
  are at least two per iteration before any rejection. Under `SD6` the completion invariant therefore
  holds.
  What is worth naming next to `SD3` is the blindness it creates: because `retry_attempts` counts only
  repeated **failed** calls, a loop in which the model guessed five illegal enum values records
  `retry_attempts = 0` and is **indistinguishable in the record from a clean loop**, except through
  summed token usage. That is the price of making rejection recoverable rather than fatal, and it is
  the right price — but a reader auditing call volume from the record will not see it. The agent-loop
  ceiling bounds the worst case; the ceiling's value is a code-generation decision.
- **`SD5`'s digest and the claim-set ordering are load-bearing together, but the first draft gave the
  wrong mechanism and it is worth correcting rather than deleting.** It claimed two answers with
  identical prose and differently-ordered claim sets would produce the *same* digest, with the ordering
  making that case unreachable. That is backwards: the digest covers the prose **and the reference
  block**, and `BR5.7` requires the block to be derived from the claim set — so a differently-ordered
  claim set yields a differently-ordered block and a **different** digest. The real risk is a false
  positive, which is exactly what `NFR2.3` says the ordering is for: so that "an unstable order cannot
  masquerade as a difference". The conclusion stands on that reasoning; the mechanism stated for it did
  not, and an editor who checked the stated mechanism would have found it false and might have
  concluded the ordering rule was decorative.
- **`SD2`'s construction-time probe reverses the first draft's claim that this unit could not verify
  the connection it was handed.** That claim was measurably false, and the probe now lives in `SD2`'s
  body, where a code generator will read it. The generalised lesson: "the mitigation lives in another
  unit" is a reason only when that unit's check covers the same proposition, and a factory guard does
  not cover the wiring.
- **`SD6`'s fatal-abandon path leaves a partial run record on disk.** That is correct — the
  iterations that did run are real measurements and the record is append-only — but it means a reader
  can encounter a record with fewer than twenty iterations and no completion entry. U2's
  completed-run invariants already distinguish that case; nothing in this unit rewrites or truncates
  it.
