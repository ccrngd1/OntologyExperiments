# Functional Specification — unit `harnesses`

The source of truth for this unit's **workflows** and **state machines**. `entities.md` holds the
data shape and `rules.md` the decision logic; ordered behaviour and lifecycle transitions live only
here.

Two components, deliberately not symmetrical. The ungoverned harness runs an agent loop twenty times
and measures what comes out. The governed harness runs three times and **validates its own output
before returning it**. That asymmetry is the design: the governed side can check itself because its
claims resolve to something, and the ungoverned side cannot because there is nothing to resolve to.

---

## Workflow W1 — The ungoverned run

Twenty iterations, each a distinct model call (`BR2.1`). Each iteration is an independent agent loop
with its own conversation; iteration *n* knows nothing of iteration *n−1*, because shared context
would make the twenty runs one run with twenty turns.

**One loop is one iteration, however many provider round trips it took** (`BR2.9`). This is the
load-bearing definition and review iteration 1 found the first draft had not made it: frozen `C6`
defines an iteration as one *logical* model call and fixes
`count(iterations) == expected_model_call_count` for a completed full run, a check already implemented
in U2 and fed a header of 23 fixed before any work begins. A loop that queried the warehouse twice and
then answered is **one** iteration carrying the final round trip's provider request identifier and the
summed token usage of the whole loop. Recording a round trip per iteration would append sixty-odd
iterations and fail the completion check on a perfectly good run.

1. Read the canonical question text from its single definition (`BR3.1`).
2. Open the confined warehouse connection (`BR1.3`). The column register is not reachable from here
   and is not opened (`BR1.2`).
3. Build the tool surface: `run_query` and `describe_schema`, exactly two (`BR1.1`).
4. Emit the ungoverned capability line from that surface (`BR6.4`).
5. For each iteration ordinal 1 through 20:
   1. Derive the iteration identifier from the run record identifier and the ordinal (`BR6.8`).
   2. Start a fresh conversation with the canonical question and the two tools.
   3. Run the agent loop until the model stops calling tools or the turn ceiling is reached:
      - `describe_schema` returns the seventeen-column dump and nothing else.
      - `run_query` executes whatever text the model wrote against the confined connection, records
        that text (`BR2.7`), and returns either rows or the engine's error. **An engine error is
        returned to the model as a tool result and the loop continues** (`BR2.8`).
   4. Extract a rate and a dollar figure from the final prose under `BR2.6`'s exactly-one-or-none
      rule; extract the root-cause statement if one was offered, else record its absence.
   5. Append **one** iteration for the whole loop to the run record **now**, not at the end
      (`BR2.2`, `BR2.9`), with outcome kind `ANSWERED` — including when no rate was extractable
      (`BR2.5`) — carrying the final round trip's provider request identifier and the loop's summed
      token usage, and the query text selected by `BR2.7`.
   6. On a model-call failure, branch **by error class** (`BR2.3`, `BR2.10`), which is the correction
      review iteration 1 forced:
      - **Retryable** (throttled, timed out) with retries exhausted, whether on the first round trip
        or mid-loop: append this loop as one `ERROR` iteration with its retry attempts visible and
        continue to the next ordinal. Do not re-prompt, do not substitute, do not skip.
      - **Fatal** (access denied, model not enabled, other): append that iteration as an error and
        **abandon the run**, propagating the error with the model identifier and region in its
        message. Continuing would append twenty identical failures and report them as a
        "distribution", which is what `AC4.3.2` forbids and what the first draft of this workflow
        did.
6. Return the collection of iterations. **There is no return path that yields a single ungoverned
   answer** (`BR2.4`).

**What W1 never does**, each corresponding to a rule and each a change that would make the output
look better: retry until twenty succeed; re-prompt until a rate appears; repair the model's SQL;
drop an iteration whose query would not parse; carry context between iterations; or return a
representative run as the result. **And one thing it must not do in the other direction**: grind
through twenty doomed calls when the first one proves the credentials are denied.

### State machine S1 — one ungoverned iteration

| From | Event | To | Notes |
|---|---|---|---|
| `PENDING` | iteration begins | `INVOKING` | identifier derived deterministically (`BR6.8`) |
| `INVOKING` | model responds with a tool call | `TOOL_RUNNING` | |
| `INVOKING` | model responds with prose | `EXTRACTING` | |
| `INVOKING` | retryable error, attempts remain | `INVOKING` | backoff; attempt recorded (`BR6.5`) |
| `INVOKING` | retryable error, retries exhausted | `ERRORED` | this loop ends; next ordinal proceeds |
| `INVOKING` | **fatal** error class | `RUN_ABANDONED` | `BR2.3`, `BR2.10` — the run stops here |
| `TOOL_RUNNING` | query ran, rows returned | `INVOKING` | query text recorded either way (`BR2.7`) |
| `TOOL_RUNNING` | query failed against the engine | `INVOKING` | error returned to the model (`BR2.8`) |
| `TOOL_RUNNING` | turn ceiling reached | `EXTRACTING` | whatever prose exists is the answer |
| `EXTRACTING` | exactly one rate found | `ANSWERED_WITH_RATE` | |
| `EXTRACTING` | none, or more than one, found | `ANSWERED_WITHOUT_RATE` | `BR2.5`, `BR2.6` |
| `ANSWERED_WITH_RATE` | appended | `RECORDED` | |
| `ANSWERED_WITHOUT_RATE` | appended | `RECORDED` | outcome kind `ANSWERED`, rate absent |
| `ERRORED` | appended | `RECORDED` | outcome kind `ERROR`, retries visible |
| `RUN_ABANDONED` | appended, then error propagated | *terminal for the run* | `AC4.3.2` — fails fast with model identifier and region |

**Every terminal path appends an iteration** — which is the structural form of "never dropped".
`ANSWERED_WITH_RATE`, `ANSWERED_WITHOUT_RATE` and `ERRORED` all reach `RECORDED` and the loop moves to
the next ordinal. `RUN_ABANDONED` also appends, and then stops the run: a fatal error class is not a
measurement of the agent, it is the absence of a working model, and reporting twenty of them as a
distribution is what `AC4.3.2` forbids.

`ANSWERED_WITHOUT_RATE` and `ERRORED` are distinct states reaching the same `OutcomeKind` boundary
differently, and that distinction is what U8 needs and cannot currently express (see Assumptions).

Note that a state here spans **a whole loop**, not one round trip (`BR2.9`): `TOOL_RUNNING → INVOKING`
may cycle several times inside one iteration, and every cycle is the same iteration.

---

## Workflow W2 — The governed run

Three runs (`BR5.6`), each a distinct model call, each validated before it is allowed to return.

1. Read the same canonical question text as W1, from the same single definition (`BR3.1`).
2. Assert the shared client's model identifier and temperature match W1's (`BR3.3`); emit the
   governed capability line (`BR6.4`).
3. Build the typed tool surface from `GovernedToolDescriptor`: `list_metrics`, `query_metric`,
   `traverse_graph`, `search_policy`. Every parameter is enumerated (`BR4.1`); each tool is backed by
   a governed component and holds no warehouse connection (`BR4.3`).
4. Attach the system constraints forbidding an unretrieved figure and requiring a citation for any
   causal claim (`BR4.4`).
5. For each run ordinal 1 through 3:
   1. Start a fresh conversation with the canonical question, the typed tools and the constraints.
   2. Run the agent loop. Each tool call passes first through **the single coercion site**
      (`BR4.5`): the model's arguments arrive as strings — the built transport types them
      `tuple[tuple[str, str], ...]` and carries tool *names* only, with no schema — and the coercion
      site is the one place that turns them into this unit's enumerated types. A value outside its
      enum is rejected and the rejection is returned to the model as a tool result naming the
      parameter and its legal values (`BR4.6`); it never raises out of the run and never falls back
      to a default. Only coerced values reach a backing component.
      Then the tool returns a governed value — a metric result record, a graph path, an absence
      finding, or a policy citation — carrying its own provenance.
      **This step is where `TC-8` actually holds.** A type-hint check over the tool surface proves
      something about annotations and nothing about what the model sent; review iteration 1 found
      that `BR4.1` alone could pass statically while model text reached the governed path at runtime.
   3. Assemble the claim set: for each claim the model made, read all four provenance parts off the
      governed value that produced it (`BR5.3`). For a **numeric** claim all four come from the metric
      result record, which carries and validates them. For a **non-numeric** claim — a graph path, an
      absence finding, a policy citation, and therefore the root-cause conclusion itself — the graph
      path and policy citation come from the traversal result and the metric version and lineage
      identifier from the metric record whose figure that claim explains (`BR5.9`). All four are read;
      none is composed. A claim that cannot resolve all four **fails the run** rather than being
      emitted with blanks (`BR5.4`).
      Review iteration 1 found this unsatisfiable as first drafted: `GraphPath`, `AbsenceFinding` and
      `PolicyCitation` carry no metric version and no lineage identifier, so the one claim the
      demonstration turns on had two parts with no source.
   4. Order the claim set by first marker appearance in the prose (`BR5.8`) and derive the reference
      block from it (`BR5.7`).
   5. **Validate before returning** (`V1` below). A violation is fatal.
   6. Compute the prose rendering digest and append the run to the record.
6. Return the three governed answers. Comparing them for identity is U8's, not this unit's.

### Validation gate V1 — run before any governed answer is returned

Four checks, in order. The first failure fails the run; none is a warning.

| Check | Rule | Fails when |
|---|---|---|
| Every numeric, percentage and currency token is immediately followed by a marker | `BR5.1` | an unmarked figure exists in the prose |
| Every marker resolves to exactly one entry, and every entry to at least one marker | `BR5.2` | a marker dangles, or an entry is unreferenced |
| Every entry carries all four provenance parts | `BR5.2`, `BR5.4` | any part is absent or blank |
| The root-cause claim carries a graph path and a policy citation | `BR5.5` | the conclusion rests on assertion |

`V1` is where the governed side earns its claim. It is deliberately stricter than the model is
reliable: the harness rejects its own model's output rather than publishing a figure that cannot be
traced. The tempting weakening — log a warning and return the answer — would let exactly the failure
the governed path exists to rule out reach the reader.

### State machine S2 — one governed run

| From | Event | To | Notes |
|---|---|---|---|
| `PENDING` | run begins | `INVOKING` | |
| `INVOKING` | tool call | `TOOL_RUNNING` | typed parameters only (`BR4.1`) |
| `INVOKING` | prose returned | `ASSEMBLING` | |
| `INVOKING` | retryable error, attempts remain | `INVOKING` | backoff (`BR6.5`) |
| `INVOKING` | retries exhausted, or fatal | `FAILED` | the whole run fails; no partial answer |
| `TOOL_RUNNING` | governed value returned | `INVOKING` | provenance travels with the value |
| `ASSEMBLING` | all claims resolved four parts | `VALIDATING` | |
| `ASSEMBLING` | any claim cannot resolve four parts | `FAILED` | `BR5.4` — never emitted with blanks |
| `VALIDATING` | all four `V1` checks pass | `RECORDED` | digest computed, run appended |
| `VALIDATING` | any `V1` check fails | `FAILED` | fatal, never a warning |

**Note the asymmetry with `S1` deliberately.** An ungoverned iteration always reaches `RECORDED`,
because its failures *are* the measurement. A governed run can reach `FAILED`, because a governed
answer that cannot substantiate itself is not a result to be reported — it is a bug.

---

## Workflow W3 — The structural assertions

These are not runtime behaviour; they are the checks that make this unit's claims true rather than
stated. They run in the test suite, and three of them are owned by U8's verification unit. They are
specified here because this unit is what they are about.

| Assertion | Rule | Form |
|---|---|---|
| The ungoverned tool surface has exactly two entries | `BR1.1` | count over the descriptor set |
| The ungoverned import closure reaches no governed, semantic, ontology, graph or register module | `BR1.2` | transitive import-closure walk, with a non-vacuity assertion |
| No module but the runner imports the ungoverned harness | `BR6.2` | import-graph assertion |
| SQL construction exists only in the compiler and the ungoverned harness | `BR1.4` | AST scan, **excluding SPARQL and docstrings** |
| No model-callable governed tool parameter is `str` | `BR4.1` | `typing.get_type_hints` over the surface |
| Exactly one coercion site converts model strings to enumerated types | `BR4.5` | AST scan: one site, and no backing-component call reachable from an uncoerced argument |
| A value outside its enum is rejected back to the model, not defaulted and not raised | `BR4.6` | behavioural test, both directions |
| The orchestration-entry-point allowlist holds exactly one entry | `BR4.2` | length assertion, with a negative control |
| Both capability lines state the same model and temperature | `BR3.3`, `BR6.4` | comparison of the two lines |
| The two harnesses share no import edge and no base class | `BR6.1` | import-graph and class-hierarchy assertion |

Every one of these needs a **negative control** under the affirmed testing posture: a check whose
value is failing when something is wrong is paired with a test proving it does fail.

**Every walk-based and enumeration-based row also needs a non-vacuity assertion, not just the closure
walk.** The first draft required it of row 2 alone; review iteration 1 was right that rows 3, 5 and 8
fail the same way. A walk that resolves nothing, or a surface enumeration that comes back empty,
passes every exclusion trivially:

| Row | Non-vacuity assertion |
|---|---|
| 2, 3, 8 (import walks) | the walk resolved a known-present import, and the closure is non-empty |
| 5 (`get_type_hints` over the surface) | the surface holds four tools and each has at least one resolved parameter |
| 1 (descriptor count) | the descriptor set is non-empty before its cardinality is asserted |
| 6 (allowlist length) | the allowlist is read from the module under test, not re-declared in the test |

The built suite already carries this pattern for the closure case in the `ontology` unit; it is
extended here rather than reinvented.

The SQL-construction scan's exclusions are not optional politeness. Scanning for `SELECT` without
excluding docstrings flagged `ontology/gate.py`'s own module docstring in U5, on precisely the module
`AC9.2.2` exists to protect, and `AC9.2.2` names that false positive explicitly.

---

## Derived view — entity relationships

Derived from `entities.md`, which is the source of truth for the entity model.

```mermaid
erDiagram
    RunIteration |o--o| UngovernedAnswer : "records"
    RunIteration |o--o| GovernedAnswer : "records"
    GovernedAnswer ||--|{ GovernedClaim : "asserts"
    GovernedClaim }|--|| MetricResultRecord : "resolves to"
    GovernedToolHarness ||--|{ GovernedToolDescriptor : "exposes"
    UngovernedQueryHarness ||--|{ UngovernedToolDescriptor : "exposes"
    HarnessCapabilityLine ||--|{ GovernedToolDescriptor : "generated from"
    HarnessCapabilityLine ||--|{ UngovernedToolDescriptor : "generated from"
```

**Text fallback.** A `RunIteration` records exactly one `UngovernedAnswer` **or** one
`GovernedAnswer`, never both — which is why those two edges are zero-or-one on each side rather than
mandatory. Review iteration 1 found the first draft's mandatory-one notation contradicted this
sentence.
A `GovernedAnswer` asserts one or more `GovernedClaim`s, and each `GovernedClaim` resolves to exactly
one `MetricResultRecord` owned by U5. Each harness exposes one or more tool descriptors of its own
kind, and each descriptor set is what its `HarnessCapabilityLine` is generated from. `RunIteration`
and `MetricResultRecord` are owned by U2 and U5 respectively and appear here only as the endpoints
this unit references.

---

## Derived view — rules summary

Derived from `rules.md`, which is the source of truth.

| Group | Rules | Binds | Concern |
|---|---|---|---|
| `BR1` | 4 | ungoverned | The tool surface is impoverished structurally, not by convention |
| `BR2` | 11 | ungoverned | The run is a measurement and cannot be tidied |
| `BR3` | 3 | both | One question, one model, one temperature |
| `BR4` | 6 | governed | Governance is a property of the surface, not of prompting |
| `BR5` | 9 | governed | Provenance per claim, validated before the answer escapes |
| `BR6` | 8 | both | Separation, determinism, honest failure |

Forty-one rules. Six of them — `BR2.9`, `BR2.10`, `BR2.11`, `BR4.5`, `BR4.6`, `BR5.9` — were added
after review iteration 1 found the design unsatisfiable without them. `rules.md` records the criterion
for calling a rule prohibitive rather than restating a count whose criterion is arguable.

---

## Sources

- `<record>/inception/units-generation/unit-of-work.md` § `U6 — harnesses` — the unit's owns,
  delivers, boundary and five implementation notes; `unit-of-work-story-map.md` — `US2.2`, `US2.3`,
  `US8.1`, `US8.2`, `US9.2` assigned to U6, and the three stories' spans across U2, U5 and U9.
- `<record>/inception/user-stories/stories.md` — `AC2.2.1`–`AC2.2.8`, `AC2.3.1`–`AC2.3.4`,
  `AC3.5.1`–`AC3.5.5`, `AC4.3.1`–`AC4.3.4`,
  `AC8.1.1`–`AC8.1.5`, `AC8.2.1`–`AC8.2.3`, `AC9.2.1`–`AC9.2.4`.
- `<record>/inception/requirements-analysis/requirements.md` — `FR3.3`, `FR3.4`, `FR7.1`–`FR7.5`,
  `FR8.2`–`FR8.5`, `FR8.8`, `FR9.3`, `FR9.5`; `OQ4`, now resolved.
- `<record>/inception/domain-design/components.md` — the two component declarations, their behaviour
  paragraphs and entity blocks, and the `RunRecordStore` declaration; `decisions.md` — `ADR-007`
  (the record's format belongs to U2), `ADR-011` (the runner is the only permitted importer).
- `<record>/inception/contract-design/contract-summary.md` — `C12` (the governed tool protocol and
  its forbidden parameter shapes), `C13` (the governed entry point and its recorded refusal to scope
  `AC9.2.3`), `C16` (frozen field types), and `DistributionObservation` (statistics computed in U8).
- `<record>/inception/refined-mockups/mockups.md` § 7 — the reader-visible tool line and the governed
  answer's marker style; § on the contrast grid — the ungoverned spread as a distribution.
- `<record>/ideation/feasibility/constraint-register.md` — `TC-5`, `TC-7`, `TC-8`, `TC-9`, `OC-1`,
  `VC-2`, `VC-5`, `VC-6`, `VC-7`.
- `aidlc/spaces/default/memory/team.md`, `project.md` — the affirmed rules on model access failing
  closed, the forbidden cached response, persisted floats, total ordering, negative controls, and
  every gate having one.
- `./entities.md`, `./rules.md`, `./functional-design-questions.md` (`Q1`–`Q4`, confirmed).
- **Read from the built source rather than assumed**: `meaninggate/foundations/model_client.py`,
  `meaninggate/foundations/run_record.py`, `meaninggate/synthetic_data/warehouse.py`,
  `meaninggate/semantic_layer/` (the metric record's provenance fields this unit reads).

## Assumptions & Open Questions

- **CROSS-UNIT RISK, for the gate: the confirmed `Q3` answer currently has nothing to render from.**
  `Q3` is a human decision — a run that answered without stating a rate appears as its own labelled
  non-numeric row, excluded from the statistics with the excluded count stated. This unit can make the
  distinction *recordable*, and does (`BR2.5`, and `S1`'s two answered states). But neither U8's
  `DistributionObservation` nor U9's rendering has a field for that count, so as things stand the row
  the human asked for cannot be drawn. Raised here rather than left as a closing footnote, because it
  is a confirmed answer that will otherwise be quietly dropped in a later unit.
- **`DistributionObservation` cannot express `Q3`'s outcome, and that is an obligation on U8.** It
  carries `successful_run_count` and `error_outcome_count` and no count of runs that answered without
  stating a rate. Under `Q3` the statistics are computed over rate-bearing runs only, so
  `AC2.2.7`'s "number of successful runs the statistics were computed over" is **not**
  `20 − error_outcome_count`. U6's part is to make the distinction recordable — `ANSWERED` with the
  rate absent — and `S1` gives it two distinct states for exactly that reason. `C16` is frozen and
  this unit does not own that entity, so the field is not added here.
- **The turn ceiling's VALUE is not fixed by any criterion, though `BR2.9` now fixes what a turn
  IS.** `S1` and `S2` both have a
  ceiling transition, and its value is a code-generation decision. It needs to be generous enough
  that the ungoverned agent's confusion is the agent's and not the ceiling's — a ceiling that cuts
  the agent off mid-exploration would manufacture the failure `VC-7` forbids manufacturing.
- **`W1` runs iterations sequentially, and making them concurrent is a change to another unit.**
  Twenty live calls at a realistic latency is minutes of wall clock, so concurrency is tempting and is
  not specified either way upstream. Identifier determinism does survive it, because identifiers derive
  from the ordinal rather than from completion order — but review iteration 1 found two things that do
  not. `RunRecordStore` is **not synchronised**: `_append` opens the file per call and its seen-identifier
  set is an unguarded `set`, so concurrent appends race on both the file and the duplicate-identifier
  invariant. And the record's line order would become completion order rather than ordinal order.
  So concurrency here requires a lock in U2's store, which is another unit's change and not a free
  code-generation choice. Sequential is the specified behaviour; anything else is a deliberate
  cross-unit decision.
- **`AC2.2.8` is void**, `OQ4` having been resolved against a replay cache being inside this
  boundary. Upstream artifacts still carry conditional wording about it and are not edited here.
- **The governed tool names reconcile two upstream artifacts.** The approved mockup renders
  `query_metric`, `traverse_graph` and `search_policy` on the line `AC8.1.5` makes reader-visible;
  frozen `C12` illustrates the same surface as `list_metrics` and `compute_metric`. This unit takes
  the mockup's three names plus `C12`'s `list_metrics`, on the ground that the mockup is the artifact
  a reader compares the output against. `components.md` remains the authority on the *set* — registry,
  executor, traversal, policy — and nothing upstream contradicts the typing. Recorded rather than
  presented as planned.
- **Whether the ungoverned agent gets the schema dump unprompted or must call for it** is left to
  code generation. `AC8.1.1` requires the tool to exist; nothing says the dump is pushed into the
  first turn. Pushing it is more generous to the ungoverned side and therefore strengthens the
  finding, which is the tie-break this project has used elsewhere.
