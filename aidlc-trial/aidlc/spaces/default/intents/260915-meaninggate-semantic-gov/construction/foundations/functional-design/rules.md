# Business Rules — unit `foundations`

The decision logic for `RunRecordStore` (`BR1.x`), `ModelClient` (`BR2.x`) and `OutputVocabulary`
(`BR3.x`). The fenced block is the **source of truth**; the table after it is a derived summary.

Every rule here is a **transport or format** rule. None decides what a run *means* — that is U8's
verification and U9's presentation. The distinction is load-bearing: `BR1.3`'s distinct-call invariant is
a property of the *record*, which is exactly why neither harness nor the verifier can weaken it, and
`BR2.4`'s single configuration is what makes `TC-5` structural rather than a claim about two
configurations that could drift.

```yaml
rules:
  # ---- RunRecordStore -------------------------------------------------------
  - id: BR1.1
    statement: The run record is append-only; no line is ever rewritten or deleted.
    category: constraint
    applies_to: RunRecord, RunIteration, RunCompletion
    trigger: any write to the run-record file
    logic: >
      IF a fact about the run must be recorded THEN append a new line
      ELSE never modify or truncate a line already written.
    violation_behaviour: >
      A rewrite is a defect, not a runtime error. The format's value is that a crashed live run keeps
      every iteration already written, and a rewrite path would forfeit it.
    source: FR8.4, C6

  - id: BR1.2
    statement: >
      Every line carries schema_version and record_kind, and both are validated on read.
    category: validation
    applies_to: RunRecord, RunIteration, RunCompletion
    trigger: reading or writing any line
    logic: >
      IF a line lacks schema_version or record_kind, OR schema_version does not match the reader's
      expected version THEN fail fatally, naming both versions and the file
      ELSE dispatch on record_kind.
    violation_behaviour: Fatal. Never caught and continued (C6 read_failure_policy).
    source: C6

  - id: BR1.3
    statement: >
      The count of distinct provider_request_identifier values equals the count of recorded iterations.
    category: constraint
    applies_to: RunIteration
    trigger: appending an iteration, and asserting a record well-formed
    logic: >
      IF an iteration's provider_request_identifier already appears in the record THEN refuse the append
      with an error ELSE append.
    violation_behaviour: >
      Refused with an error. This is the structural defence against one model response being replayed as
      twenty — the dishonesty OC-1 and the forbidden cache rule exist to prevent. A locally minted
      identifier would satisfy a weaker distinctness check while the harness called the model once, which
      is why the identifier must be the PROVIDER's.
    source: AC2.2.2, OC-1, FR8.3

  - id: BR1.4
    statement: >
      An iteration is one logical model call. A retry is an additional provider round trip INSIDE one
      iteration, counted in retry_attempts and never as another iteration.
    category: constraint
    applies_to: RunIteration
    trigger: a retried call completing
    logic: >
      IF a call is retried THEN increment that iteration's retry_attempts and keep one iteration record
      ELSE retry_attempts stays 0.
    violation_behaviour: >
      Counting a retry as an iteration would make a throttled call fail AC4.1.3's estimate comparison on
      a perfectly good run.
    source: AC4.1.3, AC2.2.5, FR7.6

  - id: BR1.5
    statement: >
      A failed model call is recorded as outcome_kind=error with its error_class. It is never dropped and
      never silently retried away.
    category: policy
    applies_to: RunIteration
    trigger: a model call failing after its retry policy is exhausted
    logic: >
      IF a call fails THEN append an iteration with outcome_kind=error, answer_value null, error_class
      set, and retry_attempts reflecting what was attempted
      ELSE append with outcome_kind=answered.
    violation_behaviour: >
      Discarding failed iterations biases the distribution in the demo's favour, which is precisely the
      dishonesty VC-5 and VC-7 exist to prevent.
    source: FR8.5, AC2.2.5, AC2.2.7

  - id: BR1.6
    statement: >
      The record distinguishes error outcomes from successful ones so a statistic can state the count it
      was computed over.
    category: constraint
    applies_to: RunIteration
    trigger: U8 reading the record to build a distribution
    logic: >
      IF statistics are computed THEN the successful-outcome count is derivable from the record
      independently of the total iteration count.
    violation_behaviour: >
      Without it a median over seventeen successes is reported beside a header saying twenty — the VC-5
      bias arriving through the presentation layer.
    source: AC2.2.7, FR8.5

  - id: BR1.7
    statement: >
      A completion record is appended when a run ends normally. Its ABSENCE marks a run that crashed or
      was interrupted, and that absence is itself a signal rather than a defect in the file.
    category: constraint
    applies_to: RunCompletion
    trigger: a run ending
    logic: >
      IF the run ends normally THEN append exactly one completion record carrying completed_at and
      iteration_count ELSE the file legitimately ends without one.
    violation_behaviour: >
      A file with no completion record is well-formed and INCOMPLETE. Those are different things, and
      conflating them would make a crashed run's preserved iterations look malformed.
    source: C6

  - id: BR1.8
    statement: >
      The header records expected_model_call_count before any work begins — twenty-three for a full run.
    category: constraint
    applies_to: RunRecord
    trigger: opening a run
    logic: >
      IF command_name is full_run THEN expected_model_call_count is 23
      ELSE IF model_free THEN 0
      ELSE (scoring_run) the authored set's size.
    violation_behaviour: >
      The figure is a confirmed criterion. A run that makes a different number of calls than it announced
      has broken its cost promise to the reader.
    source: FR9.3, AC4.1.2, AC4.1.3

  - id: BR1.9
    statement: >
      command_name on the header selects which completed-run invariant set applies. Completion alone does
      not.
    category: validation
    applies_to: RunRecord, RunIteration
    trigger: asserting the invariants of a completed run
    logic: >
      IF command_name is full_run THEN iteration count equals expected_model_call_count AND at least 20
      ungoverned iterations are present
      ELSE IF scoring_run THEN 45 <= iteration count <= 55, all governed, none ungoverned
      ELSE IF model_free THEN no run-record file is written at all.
    violation_behaviour: Fatal on read; names the command and the invariant that failed.
    source: AC4.1.3, AC3.5.1, FR4.5, OC-1

  - id: BR1.10
    statement: >
      No JSON float is written to the record. Counts are integers; temperature is a decimal string.
    category: constraint
    applies_to: RunRecord, RunIteration, RunCompletion
    trigger: serializing any line
    logic: >
      IF a value is a count THEN write a JSON integer
      ELSE IF it is an exact or configured numeric THEN write its decimal string
      ELSE never emit a JSON float.
    violation_behaviour: >
      A float's text form is platform-sensitive. For this file the rule is consistency rather than
      determinism (C6 carries live timestamps and can never be byte-identical), and it keeps one
      serialization discipline across all three file contracts.
    source: project.md Code Style, C6, A4 of contract-summary

  - id: BR1.11
    statement: >
      authored_query_text is recorded per UNGOVERNED iteration, and is what makes the three sources of
      ungoverned variance separable.
    category: constraint
    applies_to: RunIteration
    trigger: appending an ungoverned iteration
    logic: >
      IF harness_kind is ungoverned THEN record the SQL the model authored, verbatim
      ELSE leave it null.
    violation_behaviour: >
      Without it the distribution conflates the thesis with engine noise: U8 groups iterations by this
      text, so identical text with differing answers is engine-attributable row-order noise while
      differing text is model- or semantics-attributable.
    source: C6 query_attribution, C15, TC-5

  - id: BR1.12
    statement: >
      The header records the facts that make a rerun comparable: seed, the question verbatim, model and
      temperature.
    category: constraint
    applies_to: RunRecord
    trigger: opening a run
    logic: IF a run is opened THEN all four facts are written to line 0 before any iteration is appended.
    violation_behaviour: >
      A reader cannot compare two runs, nor see that both harnesses were asked the same thing, without
      them.
    source: AC4.1.6, AC3.2.7, FR8.4

  - id: BR1.13
    statement: >
      model_identifier and temperature are identical across every iteration of a run, on both harnesses.
    category: validation
    applies_to: RunIteration
    trigger: appending any iteration, and asserting the record well-formed
    logic: >
      IF an iteration's model or temperature differs from the header's THEN the record is malformed and
      the run fails ELSE append.
    violation_behaviour: >
      Fatal. If the two harnesses could differ here, any observed divergence would be attributable to the
      model rather than to semantics, and the whole contrast would prove nothing.
    source: TC-5, FR7.4, AC8.1.3

  - id: BR1.14
    statement: >
      A replay cache, if one exists at all, may only replay a recorded set of DISTINCT runs. Reusing one
      recorded response for more than one iteration is refused.
    category: policy
    applies_to: RunIteration
    trigger: replaying a distribution from a cache
    logic: >
      IF the cache holds fewer distinct recorded provider_request_identifier values than there are
      iterations to report THEN refuse with an error
      ELSE replay, one recorded response per iteration.
    violation_behaviour: >
      Refused. Replaying one response twenty times is a distribution produced by the cache, not a finding
      about the agent. Conditional on OQ4 — whether a cache is inside this boundary is unresolved.
    source: AC2.2.8, OQ4, forbidden cache rule

  # ---- ModelClient ----------------------------------------------------------
  - id: BR2.1
    statement: >
      access-denied and model-not-enabled are FATAL and fail fast, naming the model identifier and the
      region.
    category: policy
    applies_to: ModelClient
    trigger: a model call returning an access or entitlement failure
    logic: >
      IF the failure is access_denied OR model_not_enabled THEN raise immediately, with the model
      identifier and region in the message, and do not retry.
    violation_behaviour: >
      Fails the run loudly. These are configuration faults that no amount of retrying fixes, and the
      message must name what to fix.
    source: FR7.6, AC4.3.2

  - id: BR2.2
    statement: throttling and timeouts are RETRYABLE with backoff, and each retry stays visible.
    category: policy
    applies_to: ModelClient
    trigger: a model call being throttled or timing out
    logic: >
      IF the failure is throttled OR timeout THEN retry with backoff, incrementing the iteration's
      retry_attempts on each additional round trip
      ELSE apply BR2.1.
    violation_behaviour: >
      Retries are never hidden. An invisible retry would make the iteration count and the provider's own
      call count disagree with nothing to explain the gap.
    source: FR7.6, AC4.3.3, AC2.2.5

  - id: BR2.3
    statement: >
      No canned, stubbed, or cached-as-if-live answer is EVER substituted for a live call, on either
      harness.
    category: policy
    applies_to: ModelClient
    trigger: any model failure, or any absence of credentials
    logic: >
      IF a live call cannot be made THEN fail per BR2.1 or BR2.2
      ELSE return the live response. There is no third branch.
    violation_behaviour: >
      A silent fallback would make the entire contrast theatre. This is the single most important rule in
      the unit: the demo's whole claim is that two agents on the SAME model diverge on semantics.
    source: FR7.7, AC4.3.4, affirmed no-silent-fallback rule

  - id: BR2.4
    statement: >
      One configuration supplies model and temperature to both harnesses. No caller supplies or overrides
      either.
    category: constraint
    applies_to: ModelInvocationConfiguration, ModelClient
    trigger: any invocation
    logic: >
      IF a caller passes a model or temperature THEN the signature does not permit it
      ELSE the client reads both from its single configuration.
    violation_behaviour: >
      Structural, not asserted: two configurations could drift, and TC-5 would then hold only by
      coincidence.
    source: TC-5, FR7.4, AC8.1.3, C7

  - id: BR2.5
    statement: >
      Every response carries the PROVIDER's own request identifier, and the client surfaces it.
    category: constraint
    applies_to: ModelResponse, ModelInvocationOutcome
    trigger: a call returning
    logic: >
      IF a call succeeds THEN the response carries the provider's request identifier, which the record
      store writes as the iteration's provider_request_identifier.
    violation_behaviour: >
      Without it BR1.3's distinct-call invariant degrades to a claim about locally minted identifiers,
      which is exactly the hole AC2.2.2 was rewritten to close.
    source: AC2.2.2, C7

  - id: BR2.6
    statement: >
      The client constructs nothing at import time — no model client, no credential read.
    category: constraint
    applies_to: ModelClient
    trigger: importing the module
    logic: >
      IF the module is imported THEN no client is constructed and no credential is read
      ELSE construction happens on first invocation.
    violation_behaviour: >
      Importing it in a test with no credentials configured must be safe, or the default test command
      cannot satisfy NFR8's zero-credential, zero-spend guarantee.
    source: NFR8, AC9.3.2, AC4.2.6, C7

  - id: BR2.7
    statement: temperature is carried as a decimal string, never as a float.
    category: constraint
    applies_to: ModelInvocationConfiguration, ModelResponse, RunIteration
    trigger: configuring, invoking, or recording
    logic: IF temperature is represented THEN it is a decimal string at every boundary.
    violation_behaviour: >
      Keeps one representation across the call boundary and the file, so a recorded temperature compares
      exactly against the configured one.
    source: C7, C6, project.md Code Style

  - id: BR2.8
    statement: >
      No credential is ever read from source or committed; credentials come from the machine's default
      chain.
    category: authorization
    applies_to: ModelClient
    trigger: constructing the transport
    logic: >
      IF credentials are needed THEN resolve them from the default provider chain
      ELSE never read a credential from a repository file, and never write one to any artifact.
    violation_behaviour: >
      A committed credential is a security defect and would also breach the packaging unit's
      credential-shaped-string check.
    source: TC-6, SR-2, construction phase Security guardrail

  # ---- OutputVocabulary ----------------------------------------------------
  - id: BR3.1
    statement: >
      Exactly four status tokens exist — PASS, FAIL, REPORTED, SKIPPED — rendered as words, fixed width
      8, left-aligned, never as symbols.
    category: constraint
    applies_to: OutputToken
    trigger: rendering any check row
    logic: >
      IF a check state is rendered THEN emit its literal word padded to 8 characters
      ELSE no other token is permitted.
    violation_behaviour: >
      The set is closed. A fifth token would break the vocabulary's contract with U8 and U9, and a symbol
      would break the non-colour, non-symbol accessibility property.
    source: C8, FR9.7, AC3.4.1, unit-of-work U2

  - id: BR3.2
    statement: >
      A check state is NEVER derived from a boolean. REPORTED and SKIPPED are not "not passed".
    category: constraint
    applies_to: OutputToken
    trigger: constructing a check state
    logic: >
      IF a measurement carries no verdict THEN REPORTED
      ELSE IF a check could not run THEN SKIPPED
      ELSE IF it passed THEN PASS
      ELSE FAIL.
    violation_behaviour: >
      A boolean derivation collapses four states into two, which would make the distribution line carry a
      verdict FR8.6 forbids and would make a clean clone's routinely SKIPPED evaluation check read as a
      failure. Only FAIL withholds exit 0.
    source: FR8.6, AC3.6.2, AC3.4.4, interaction-spec CheckRow

  - id: BR3.3
    statement: Every character of every rendered output has an ordinal below 128.
    category: validation
    applies_to: OutputVocabulary
    trigger: emitting any text
    logic: >
      IF a character would be emitted with ordinal >= 128 THEN it is a defect
      ELSE emit. No Unicode box-drawing, ever.
    violation_behaviour: >
      Fails the ASCII-only criterion, which is a pass/fail property of the output rather than a
      preference.
    source: FR9.9, NFR14, AC4.1.5

  - id: BR3.4
    statement: >
      Nothing is knowable from colour, symbol or position alone. Colour is strictly redundant emphasis
      over text that already says the same thing.
    category: constraint
    applies_to: OutputToken, TerminalCapabilityProfile
    trigger: rendering anything
    logic: >
      IF colour is stripped entirely THEN every meaning the output conveys is still present in its words
      ELSE the rendering is non-conformant.
    violation_behaviour: >
      This is the first of the three accessibility properties, and this unit is where it is enforceable —
      testable against the vocabulary alone rather than only through composed output.
    source: AC2.1.3, AC2.2.6, AC4.1.8, unit-of-work U2

  - id: BR3.5
    statement: >
      One terminal-detection decision drives two behaviours: colour on or off, and progress updating in
      place or appending. Both paths are tested.
    category: calculation
    applies_to: TerminalCapabilityProfile
    trigger: resolving terminal capability at run start
    logic: >
      IF not attached to a terminal THEN no colour AND progress appends
      ELSE IF NO_COLOR is set THEN no colour AND progress still updates in place
      ELSE IF TERM == "dumb" THEN no colour
      ELSE colour permitted AND progress updates in place.
      An explicit flag may force colour either way.
    violation_behaviour: >
      Four contexts resolve from three inputs, so a boolean would be wrong: NO_COLOR suppresses colour
      without changing the progress mode. Testing one path proves nothing about the other.
    source: C1 colour_resolution, C8, interaction-spec

  - id: BR3.6
    statement: >
      An undefined metric renders as words — never as a blank, a dash, a zero, or a symbol.
    category: constraint
    applies_to: OutputVocabulary
    trigger: rendering a value that is explicitly undefined
    logic: >
      IF a metric's selected value is undefined THEN render the undefined state in words
      ELSE render the value.
    violation_behaviour: >
      Rendering a zero is the exact failure the never-a-zero rule exists to prevent, arriving through the
      presentation layer after the data layer did its job correctly.
    source: AC2.1.5, AC7.1.11, affirmed never-a-zero rule

  - id: BR3.7
    statement: >
      A degenerate single-bucket histogram renders without collapsing or misaligning, and the
      summary-statistics line remains the histogram's readable equivalent.
    category: constraint
    applies_to: OutputVocabulary
    trigger: rendering a histogram whose every observation falls in one bucket
    logic: >
      IF all observations share one bucket THEN render the bar and the summary line normally
      ELSE render the multi-bucket form.
    violation_behaviour: >
      The degenerate case is the one an honest negative result produces, so it is the case the demo most
      needs to render correctly rather than the edge case it is easiest to leave broken.
    source: AC3.6.4, AC2.2.6, FR9.6

  - id: BR3.8
    statement: >
      The vocabulary holds no knowledge of what a section means; it owns rendering primitives only.
    category: constraint
    applies_to: OutputVocabulary
    trigger: any addition to this component
    logic: >
      IF a behaviour requires knowing which report section is being drawn THEN it belongs to U9's
      composer ELSE it may live here.
    violation_behaviour: >
      Section order and meaning are U9's. Mixing them in would make the three accessibility properties
      untestable in isolation, which is the entire reason this is a separate component.
    source: unit-of-work U2, C8, ADR-010
```

## Rules summary

| ID | Category | Statement | Source |
|---|---|---|---|
| BR1.1 | constraint | The run record is append-only | FR8.4, C6 |
| BR1.2 | validation | Every line carries and validates `schema_version` and `record_kind` | C6 |
| BR1.3 | constraint | Distinct provider request identifiers equal the iteration count | AC2.2.2, OC-1 |
| BR1.4 | constraint | An iteration is one logical call; retries counted separately | AC4.1.3, AC2.2.5 |
| BR1.5 | policy | A failed call is recorded as an error outcome, never dropped | FR8.5, AC2.2.5 |
| BR1.6 | constraint | Error outcomes are distinguishable so statistics state their denominator | AC2.2.7 |
| BR1.7 | constraint | A completion record closes a normal run; its absence marks a crash | C6 |
| BR1.8 | constraint | The header states the expected model-call count up front | FR9.3, AC4.1.2 |
| BR1.9 | validation | `command_name` selects the completed-run invariant set | AC4.1.3, AC3.5.1, FR4.5 |
| BR1.10 | constraint | No JSON float; counts integer, temperature a decimal string | project.md, C6 |
| BR1.11 | constraint | `authored_query_text` per ungoverned iteration | C6, C15 |
| BR1.12 | constraint | The header records seed, question, model, temperature | AC4.1.6, AC3.2.7 |
| BR1.13 | validation | Model and temperature identical across both harnesses | TC-5, AC8.1.3 |
| BR1.14 | policy | A cache may replay only distinct recorded runs | AC2.2.8, OQ4 |
| BR2.1 | policy | Access-denied and model-not-enabled fail fast, naming model and region | FR7.6, AC4.3.2 |
| BR2.2 | policy | Throttling and timeouts retry with visible backoff | FR7.6, AC4.3.3 |
| BR2.3 | policy | No canned, stubbed or cached-as-live answer ever substitutes for a live call | FR7.7, AC4.3.4 |
| BR2.4 | constraint | One configuration supplies both harnesses | TC-5, FR7.4, AC8.1.3 |
| BR2.5 | constraint | The provider's own request identifier is surfaced | AC2.2.2, C7 |
| BR2.6 | constraint | Nothing is constructed at import time | NFR8, AC9.3.2 |
| BR2.7 | constraint | Temperature is a decimal string at every boundary | C7, C6 |
| BR2.8 | authorization | Credentials come from the default chain, never from source | TC-6, SR-2 |
| BR3.1 | constraint | Exactly four word tokens, fixed width 8 | C8, AC3.4.1 |
| BR3.2 | constraint | A check state is never derived from a boolean | FR8.6, AC3.6.2, AC3.4.4 |
| BR3.3 | validation | Every output character ordinal is below 128 | FR9.9, AC4.1.5 |
| BR3.4 | constraint | Nothing knowable from colour, symbol or position alone | AC2.1.3, AC4.1.8 |
| BR3.5 | calculation | One terminal decision drives colour and progress mode | C1, C8 |
| BR3.6 | constraint | An undefined metric renders as words | AC2.1.5, AC7.1.11 |
| BR3.7 | constraint | A degenerate histogram renders correctly | AC3.6.4, AC2.2.6 |
| BR3.8 | constraint | The vocabulary holds no section meaning | unit-of-work U2, ADR-010 |

Thirty rules: fourteen on the record, eight on the transport, eight on the vocabulary.

**The three that would most quietly destroy the demonstration if weakened** are `BR2.3` (no silent
fallback — a stubbed answer makes the contrast theatre), `BR1.3` (the provider's own identifier — a local
`uuid4()` satisfies a weaker check while one response is replayed twenty times), and `BR3.2` (four states,
never a boolean — collapsing them makes a correct clean clone report itself broken).

## Sources

- `../../../inception/contract-design/contract-summary.md` — `C1` (colour resolution, exit statuses),
  `C6` (run record, its invariant split by command, the completion record), `C7` (the model call, its
  error taxonomy and the no-fallback clause), `C8` (the vocabulary and `CheckState`), `C15` (what U8
  derives from `authored_query_text`), and the cross-cutting file-serialization rules.
- `../../../inception/domain-design/components.md` — the three components' `behaviour` and
  `responsibilities` blocks; `ADR-007` (the record store owns the format), `ADR-010` (presentation split).
- `../../../inception/units-generation/unit-of-work.md` § U2 — transport not policy, the four fixed-width
  word tokens, the single terminal-detection decision, the first accessibility property.
- `../../../inception/requirements-analysis/requirements.md` — `FR4.5`, `FR7.4`, `FR7.6`, `FR7.7`,
  `FR8.3`–`FR8.5`, `FR8.6`, `FR9.3`, `FR9.6`, `FR9.7`, `FR9.9`, `NFR8`, `NFR14`.
- `../../../inception/user-stories/stories.md` — `AC2.1.3`, `AC2.1.5`, `AC2.2.2`, `AC2.2.5`–`AC2.2.8`,
  `AC3.4.1`, `AC3.4.4`, `AC3.5.1`, `AC3.6.2`, `AC3.6.4`, `AC4.1.2`, `AC4.1.3`, `AC4.1.5`, `AC4.1.6`,
  `AC4.1.8`, `AC4.2.6`, `AC4.3.2`–`AC4.3.4`, `AC8.1.3`, `AC9.3.2`.
- `../../../inception/refined-mockups/interaction-spec.md` — the `CheckRow` state rule that `REPORTED` and
  `SKIPPED` are not "not passed", and the colour/progress resolution.
- `../../../../ideation/feasibility/constraint-register.md` — `TC-5`, `TC-6`, `OC-1`, `VC-5`, `VC-7`.
- `aidlc/spaces/default/memory/team.md` and `project.md` — the affirmed error-handling policies, the
  no-JSON-float rule, and the forbidden cache rule.

## Assumptions & Open Questions

- **A1 — `BR1.14` is conditional on `OQ4`.** Whether a replay cache exists inside this boundary at all is
  unresolved. The rule states the checkable form `AC2.2.8` requires *if* one exists; it does not create
  one. If `OQ4` resolves that no cache exists, `BR1.14` is void and `AC2.2.8` is void with it. Owner: the
  `OQ4` owner in `requirements.md`.
- **A2 — the retry policy's backoff parameters are unspecified.** `BR2.2` fixes the *classification* and
  that retries stay visible; the attempt ceiling and backoff schedule are Code Generation's, and nothing
  upstream bounds them. Recorded because an unbounded retry would silently stretch a run's duration past
  the estimate the header promised.
- **A3 — `AC4.3.1` is deliberately NOT a rule here.** The story map's `A3` records that `AC4.3.1` (a bare
  full run with no credentials naming what to configure and naming the model-free command) is a *runner*
  behaviour; only `AC4.3.2`–`AC4.3.4` are model-boundary behaviours. This unit supplies the fatal error
  and its message content (`BR2.1`); U9 owns the startup-failure path and its exit status.
- **A4 — `BR3.6`'s exact wording is U9's.** This unit guarantees an undefined value renders as words; the
  specific string the comparison table shows (`AC2.1.5` quotes `undefined (no eligible population)`)
  belongs to the composer. Splitting it this way keeps `BR3.8` intact.
