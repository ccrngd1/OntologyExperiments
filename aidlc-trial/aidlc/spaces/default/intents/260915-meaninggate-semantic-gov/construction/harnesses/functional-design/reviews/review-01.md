**Verdict:** NOT-READY

**Reviewer:** aidlc-architecture-reviewer-agent

**Iteration:** 1

### Scope and method

I read all four artifacts and `functional-design-questions.md`, then held every claim about
already-built code against the source: `meaninggate/foundations/model_client.py`,
`meaninggate/foundations/run_record.py`, `meaninggate/synthetic_data/warehouse.py`,
`meaninggate/synthetic_data/column_register.py`, `meaninggate/semantic_layer/` and
`meaninggate/ontology/traversal.py`. I recomputed every counted claim, computed the
transitive import closure of `warehouse.py` myself, and executed the built package to
count columns and metric members.

The artifacts are unusually strong on the things this unit is most able to cheat on, and
the honesty architecture (`BR2.3`–`BR2.8`, `BR6.6`, `BR6.8`, `V1`) is the right shape. The
verdict is `NOT-READY` for six findings, four of which are contradictions with frozen
contract `C6`/`C16` or with code that already exists, and two of which make specified
behaviour unsatisfiable rather than merely under-specified. Each has a bounded repair.

### Findings

#### F1 (blocking) — the agent loop and the frozen definition of an iteration are irreconcilable as written, and the 23-call arithmetic is false

`functional-spec.md:16-18` introduces a concept no upstream artifact contains: "Each
iteration is an independent agent loop with its own conversation", and `functional-spec.md:28-32`
runs that loop "until the model stops calling tools or the turn ceiling is reached". An
agent loop that calls one tool takes at least two model calls, and the ungoverned agent
must call `run_query` to answer at all.

Against that, frozen contract `C6` (`contract-summary.md:715-716`) defines
"`iteration: one logical model call, counted against expected_model_call_count`" and
"`retry: an additional provider round trip inside one iteration`" — a turn is neither. Its
completed-full-run invariant (`contract-summary.md:725`) is
`count(iterations) == expected_model_call_count`, and that invariant is already implemented:
`run_record.py:487-492` fails a `FULL_RUN` whose iteration count differs from the header's
`expected_model_call_count`, which `AC4.1.2` fixes at 23 *before any work begins*. The only
recording path in the built client, `invoke_and_record` (`model_client.py:276-348`), appends
exactly one iteration per provider round trip.

So the design admits only two implementations and chooses neither:

- record each turn: a 20-iteration run appends 40 to 100 iterations, and the run fails its
  own completion invariant on a perfectly good run;
- record one iteration per loop: `C6`'s definition of an iteration becomes false, the
  intermediate calls are unrecorded, and `C6`'s format invariant "a failed call is recorded
  as `outcome_kind=error`, never dropped" has no implementation for a failure on turn 2 —
  which is also the only branch that mints the `error:` identifier (`model_client.py:315`).

`rules.md:600-602` then asserts as settled that "The count of governed runs is three
(`BR5.6`) and of ungoverned twenty (`BR2.1`), summing to `FR9.3`'s fixed 23-call default."
Under this document's own agent loop that sum is false, and it is the claim the header, the
cost estimate and `AC4.1.3` all rest on. `rules.md:80` ("each a distinct model call",
singular) carries the same collapse.

This is not the deferred turn-*ceiling* value; the ceiling's number can be a
code-generation decision. What cannot be deferred is whether a turn is an iteration, because
that decides the record's contents, the header's number, and whether the completed-run check
passes. Resolve it here and state the rule for recording a mid-loop failure.

#### F2 (blocking) — `extracted_rate` has no persisted carrier, so the unit that must compute the distribution cannot see it

`entities.md:49-52` says `extracted_rate` is "In-process only; the persisted form is a
decimal string (`BR6.7`)", and `entities.md:370-372` says "The persisted side is U2's record,
so this unit hands it a decimal string." **There is no such field.** `RunIteration`
(`run_record.py:152-174`) carries `answer_value` (set to `response.text`, the verbatim prose,
at `model_client.py:336`), `outcome_kind`, `retry_attempts`, `error_class`,
`authored_query_text` and the metadata — and no numeric answer of any kind. The serializer's
whitelist (`run_record.py:228-254`) makes this exhaustive: a field nobody named cannot reach
the file.

The consequence is a closed loop with no exit. `entities.md:77-80` forbids it explicitly:
"No attribute of this entity is ever read by a governed, semantic, ontology, graph or
verification module ... U8 reads the run record rather than this entity." U8 is the
verification module, and `C15` makes U8 the sole computer of `histogram_buckets`,
`observed_median`, `observed_range_low/high` and `observed_distinct_value_count`, while
forbidding U9 from computing statistics. So the extracted rates exist only in objects U9
holds and may not use, and are absent from the one artifact U8 is permitted to read. The
only way U8 delivers `AC2.2.3` is by re-implementing `BR2.6`'s extraction over
`answer_value` — a second extractor that can diverge from U6's, which is exactly the
divergence `C15` cites when it forbids two implementations of the denominator.

`traceability.json:53-57` marks `AC2.2.3` `Deferred` to U8 on the ground that "U6 produces
one answer per call and counts nothing". Producing the answer is not the issue; the numeric
it extracted has no route to the counter.

#### F3 (blocking) — the ungoverned import closure reaches the column register today, so `BR1.2` and its `W3` assertion fail as specified

`functional-spec.md:21-22` states: "Open the confined warehouse connection (`BR1.3`). The
column register is not reachable from here and is not opened (`BR1.2`)." That is false as
soon as the harness imports the warehouse module, which by design it must
(`components.md` gives `UngovernedQueryHarness` a `ClaimWarehouse` dependency, and `W1` steps
2-3 need `open_confined_connection` and `schema_dump`). `warehouse.py:39` is a module-level
`from meaninggate.synthetic_data.column_register import COLUMN_NAMES`. I computed the
closure: rooted at `warehouse.py` it is exactly
`{meaninggate.synthetic_data.column_register, meaninggate.synthetic_data.records}`.

`BR1.2` (`rules.md:31-45`) is written at module granularity — "No module reachable from the
ungoverned harness imports ... the column register" — and `W3` row 2 implements it as a
"transitive import-closure walk". Written that way it fails on the first run. The register's
own docstring anticipates the collision ("NOTHING ON THE UNGOVERNED PATH MAY IMPORT THIS
MODULE") and `tests/ontology/test_boundaries.py:52-63` already records that "The full
property needs `U6` to exist as a walk target", so this assertion will be written and will
fail. The danger is the repair: the cheapest way to make a failing honesty check green is to
weaken it, and this is the check that protects `VC-7`'s premise.

The two honest repairs differ materially and one of them touches an already-built U3 module,
so the choice belongs here, not to code generation: scope the rule to the register's
provenance rows (`COLUMN_REGISTER`/`ColumnRegisterRow`, symbol granularity, which is what
`BR1.2`'s own rationale about X12 provenance actually means), or relocate `COLUMN_NAMES` out
of `column_register.py`. This is the project's own recorded learning — a property established
at one granularity may be false at the next — landing again.

#### F4 (blocking) — a non-metric claim cannot resolve four provenance parts, so `BR5.4` fails the run that `AC2.3.4` requires

`BR5.3` (`rules.md:342-356`) says all four parts are "read from U5's metric result record and
the graph traversal, and none is composed, defaulted or inferred in this unit"; `BR5.4`
fails the run if any part is absent; `BR5.5` requires the root-cause conclusion to rest on a
graph path and a policy citation. I checked the built payload types the traversal returns.
`MetricResultRecord` (`semantic_layer/result.py`) does carry all four — `metric_version`,
`graph_path_identifier`, `policy_citation_identifier`, `lineage_identifier` — and validates
them non-empty, so the metric-backed half of `BR5.3` is verified. But `GraphPath`,
`AbsenceFinding` and `PolicyCitation` (`ontology/traversal.py:68-105`) carry **no**
`metric_version` and **no** `lineage_identifier`.

The root-cause claim is by construction the one produced from `traverse_graph` /
`conclude_from_absence` / `search_policy`, and `entities.md:294-297` scopes the metric-record
relationship to "each **numeric** GovernedClaim". So for the claim the whole demonstration
turns on, two of the four parts have no source: `BR5.4` fails every governed run at
`ASSEMBLING`, or the unit composes the missing parts and violates `BR5.3`. Note that
upstream `AC2.3.2` permits "a metric version, a graph path, a policy citation, **or** a
lineage identifier **as appropriate to the claim**", while frozen `C16` types all four as
required `str` — the artifacts adopt `C16`'s stricter form without saying where a graph-only
claim's other two parts come from. State it (for example: a non-numeric claim cites the
metric record whose figure it explains, and that record's lineage and version are the
claim's), or the first end-to-end governed run fails — the same defect `BR5.3`'s own
violation note says already happened once in this project.

#### F5 (blocking) — the point where model input actually crosses into the governed surface is unspecified, so `BR4.1` is a signature check, not the structural guarantee claimed

`BR4.1` and `W3` row 5 check the governed tool surface with `typing.get_type_hints`: no
parameter resolves to `str`. That proves something about Python annotations. It proves
nothing about what the model sends, because the built transport carries tool arguments as
strings: `ToolCall.arguments: tuple[tuple[str, str], ...]` (`model_client.py:128-129`),
populated with `(str(k), str(v))` at `model_client.py:255-263`, and `ModelTransport.invoke`
takes `tools: tuple[str, ...]` — names only, no schema.

So every governed tool invocation begins as a pair of strings that something must coerce
into `MetricName`, `TimeAnchor`, `TraversalName`, `PolicySubject` and friends, and must
reject a value outside the enum. `W2` step 5.2 (`functional-spec.md:86-88`) says only "Each
tool call returns a governed value". Nothing in `rules.md` governs the coercion: not its
location, not its failure behaviour (fatal run, or an error returned to the model as a tool
result), and not the prohibition on passing an unvalidated model string through to a backing
component. An implementation can satisfy `BR4.1`, `AC8.2.1` and `AC9.2.3` statically while
handing model-authored text to the governed path at runtime. `TC-8` is the constraint that
bites here, and this is the one place it can be evaded without failing any specified check.

#### F6 (blocking) — `BR2.3` and `BR6.5` give opposite instructions for the same event, and `W1` picks the one that burns twenty doomed calls

`W1` step 5.6 (`functional-spec.md:37-38`): "On a model-call failure, append outcome kind
`ERROR` with its retry attempts visible and continue to the next ordinal (`BR2.3`). Do not
re-prompt, do not substitute, do not skip." Unconditionally, for any failure. `BR6.5`
(`rules.md:481-494`) and `AC4.3.2` say the opposite for the fatal classes: "access-denied or
model-not-enabled fail fast naming the model identifier and the region". The built client
agrees with `BR6.5` — `ACCESS_DENIED`, `MODEL_NOT_ENABLED` and `OTHER` are in
`FATAL_ERROR_CLASSES` (`run_record.py:101-107`), are not retried, and `invoke_and_record`
appends then re-raises (`model_client.py:328`), so continuing requires U6 to swallow that
exception deliberately.

Under `W1` as written, a run with denied credentials appends twenty error iterations and
reports a "distribution" of twenty failures instead of failing fast with the message
`AC4.3.1`/`AC4.3.2` promise. Which rule wins, per error class, is a one-line decision and it
is missing. `traceability.json` marks `AC4.3.2`, `AC4.3.3` and `AC4.3.4` `OK` here — correctly
assigned, per `US4.3`'s INVEST note at `stories.md:537` — but `AC4.3.2` is not satisfied by a
workflow that continues past a denial.

#### F7 (should fix) — one `authored_query_text` slot, an agent loop that authors several queries, and a U8 statistic that depends on the difference

`BR2.7` requires the authored query to be recorded "whether or not it executed and whether or
not it was valid", and `BR2.8` explicitly designs an iteration in which a failed query is
returned to the model and "the iteration proceeds to whatever the model says next" — i.e. a
second and third authored query. Frozen `C16` gives `UngovernedAnswer` a single
`authored_query_text: str`, and `RunIteration` a single optional field.

That is not only lossy, it corrupts a named downstream statistic. `C6`'s `query_attribution`
note (`contract-summary.md:744-749`) makes this field load-bearing: "U8 groups iterations by
that text: identical text with differing answers is engine-attributable row-order noise,
differing text is model- or semantics-attributable." If one arbitrary query of three is
recorded, `distinct_authored_query_count` and `same_query_different_answer_count` attribute
variance on a sample, which is the conflation that note exists to prevent. Say which query is
kept and why (the last executed? the one whose rows fed the final prose?), or record the
sequence. Related, smaller: `C16` types the field required while `BR2.7`'s logic is
conditional ("IF a query was authored") and the record permits null — state what an iteration
that authored no query writes.

#### F8 (should fix) — three of the four "enforced structurally rather than checked" rules are not

`rules.md:559-562` claims `BR2.4`, `BR4.1`, `BR3.3` and `BR6.3` are "enforced structurally
rather than checked". Testing each against "what code would violate this, and does the
structure prevent it":

- `BR3.3` — verified genuinely structural. `ModelClient.invoke` (`model_client.py:215-226`)
  has no model or temperature parameter, `_to_response` reads both off the single
  configuration, and `append_iteration` re-checks them against the header
  (`run_record.py:323-332`). Two temperatures are unrepresentable from one client. Correct.
- `BR4.1` — not structural, and self-contradicting: its own `violation_behaviour` says
  "Fails the structural **check**" and `W3` row 5 implements that check. Annotating
  `query: str` on a governed tool is perfectly representable; it is detected, not prevented.
  See also F5.
- `BR6.3` — not structural. Its own `violation_behaviour` says "Design-level". Nothing stops a
  harness opening a file and writing lines; `RunRecordStore` living in U2 does not prevent it.
- `BR2.4` — absence of an affordance, not unrepresentability. `W1` step 6 returns "the
  collection of iterations", and a caller can index it. That is weaker than the U5 analogue
  it cites, where `MetricResultRecord` genuinely has no bare-number accessor
  (`semantic_layer/result.py`, `is_undefined`). Worth stating as absence-of-accessor rather
  than as a structural guarantee.

Overstating enforcement is how a check later gets dropped as redundant.

#### F9 (should fix) — `traceability.json` classifies `BR6.5` and `BR6.6` two contradictory ways

`coverage` maps `AC4.3.2` and `AC4.3.3` onto `BR6.5` and `AC4.3.4` onto `BR6.6`
(`traceability.json:149-165`), while `reverse` lists both as having no acceptance criterion
of their own (`traceability.json:288-297`, "already implemented in U2's client", "derived from
Q1"). One of the two classifications is wrong. The arithmetic survives — the union of forward
targets (24 rules) and the reverse list (13) is exactly 35 distinct rules with those two
double-counted — so no rule is unaccounted for, but the file states two incompatible things
about two rules.

#### F10 (should fix) — the `OQ4` resolution is legitimate; its disclosure is incomplete in two places that matter

The void is sound, not convenient: `AC2.2.8` is written conditionally upstream
(`stories.md:204-209`, "If it is not, this criterion is void and `AC4.3.1` is the whole story"),
`OQ4`'s owner is the human, and the human answered `Q1` option A explicitly. I checked the
built code for an orphaned path: `RunRecordStore` has no cache and `ModelClient` has no
fallback branch, so nothing already built is stranded. `BR6.6` plus `AC4.3.1` do cover the
credential-less reader — a missing-credentials failure classifies to `OTHER`, which is fatal
(`run_record.py:101-107`), and `fatal_message` (`model_client.py:87-102`) names the model, the
region and the model-free command.

Two disclosures are missing. First, `components.md:1286-1290` **pre-assigned** the cache's
boundary — "it belongs to `RunRecordStore` ... and never to `ModelClient`" — so the cache was
never inside U6 in the first place, and `Q1`'s framing ("is a replay cache inside this unit's
boundary at all?") invited a broader answer than the question's own subject. The human's
answer is authoritative and I am not reopening it; the artifacts should record that the
decision voided a criterion assigned to another unit's component. Second, the list of upstream
artifacts left carrying conditional wording (`entities.md:366-369`) names `personas.md`,
`stories.md`, `mockups.md` and `components.md` but omits `contract-summary.md`, whose `C6`
carries a now-dead `cache_policy` block with its own `checkable_form`
(`contract-summary.md:757-763`). That block is U2's and U8's per `contract-summary.md:1528`,
and a reader of `C6` will otherwise implement it.

#### F11 (minor) — the derived mermaid does not match `entities.md`

`functional-spec.md:164` claims the diagram is derived from `entities.md`, which is the source
of truth. Three mismatches. It has eight edges where `entities.md` declares seven
relationships: `UngovernedQueryHarness ||--o{ UngovernedToolDescriptor` has no counterpart in
the YAML (which declares only the governed descriptor-to-harness edge — arguably the YAML is
the one with the omission, but then fix the YAML). `RunIteration ||--|| UngovernedAnswer` and
`RunIteration ||--|| GovernedAnswer` together assert that every iteration has one of each,
contradicting the text fallback's "exactly one `UngovernedAnswer` **or** one `GovernedAnswer`"
two lines below. And the `HarnessCapabilityLine` edges render as descriptor-to-line
one-to-zero-or-one where `entities.md` declares line-to-descriptor one-to-many.

#### F12 (minor) — non-vacuity is required of one walk when three checks can pass vacuously

`W3` is right to require a negative control for all eight assertions, and right that the
import-closure walk needs a non-vacuity assertion. But rows 3 (`BR6.2` import graph), 8
(`BR6.1` import graph and class hierarchy) and 5 (`get_type_hints` over the surface) fail the
same way: a walk that resolves nothing, or a surface enumeration that is empty, passes every
exclusion trivially. The built suite already carries the fix for the one case
(`tests/ontology/test_boundaries.py:36-49`); extend it to every walk-based and
enumeration-based row rather than to the closure alone. For row 5 the non-vacuity assertion is
that the surface holds four tools and that each has at least one resolved parameter.

#### F13 (minor) — two counted claims, one exactly right and one presented as exact when it is a floor

Recomputed, all correct: 35 rules (4 + 8 + 3 + 4 + 8 + 8, and the group counts in both
summary tables match); 6 entities and 7 relationships in `entities.md`; `traceability.json`
carries 33 criteria, 23 `OK`, 7 `N/A`, 3 `Deferred`, and its `upstream_ids` list matches its
`coverage` keys exactly. The enumeration behind "twenty-three of them carry an explicit
prohibition" (`rules.md:552-557`) also sums to 23. But the classification is a floor, not a
count: `BR6.6` ("**Neither** harness substitutes a canned, stubbed or cached answer",
"Forbidden outright") and `BR6.3` ("**Neither** harness owns the run record's format") are
excluded while carrying prohibitions at least as explicit as several included rules. Either
state the criterion used, or state 23 as a floor.

#### F14 (minor) — the concurrency deferral understates one consequence

`functional-spec.md:246-250` leaves sequential-versus-concurrent to code generation and argues
determinism survives "because identifiers derive from the ordinal rather than from completion
order". Identifier determinism does survive. Two other things do not: the record's line order
becomes completion order, and `RunRecordStore` is not synchronised — `_append` opens the file
per call and `_seen_provider_request_identifiers` is an unguarded `set`
(`run_record.py:313-346`), so concurrent appends race on both the duplicate-identifier
invariant and the file. If concurrency stays on the table, the deferral should say that U2's
store would need a lock, which is another unit's change.

### What I checked and found sound

Worth recording, because these are the claims most likely to be doubted at the gate, and
because three findings above turn on the same reading of the same files.

- The built-source claims in the `Sources` sections are accurate item by item: `OutcomeKind`
  has exactly `ANSWERED` and `ERROR` (`run_record.py:58-68`); `MissingProviderRequestIdentifier`
  and `DuplicateProviderRequestIdentifier` exist and refuse exactly what is claimed;
  `open_confined_connection` and `open_governed_connection` are distinct
  (`warehouse.py:268-300`); the register really has seventeen columns and `MetricName` really
  has seven members (both counted by executing the package). What is wrong is not the
  observations but two inferences drawn from them (F2, F3).
- `BR5.3`'s metric half is verified: `MetricResultRecord` carries all four `VC-6` parts and
  validates them non-empty in `__post_init__`, so "read off U5's record, never composed here"
  is implementable for a numeric claim. The four governed tool names map cleanly onto built
  methods — `list_descriptors`, `compute`, `resolve_path`/`conclude_from_absence`,
  `resolve_policy_citation` — and `SemanticGraphTraversal` is `components.md:1041`'s citation
  resolver, so `search_policy` has a real backing component despite the three-member
  `backing_component_name` list.
- **The `AC2.2.7` denominator analysis is correct**, and recording it as U8's obligation was
  the right call. `DistributionObservation` (`contract-summary.md:1321-1343`) has
  `successful_run_count` and `error_outcome_count` and no count of runs that answered without a
  rate; `ReadRunRecord.successful_iteration_count` (`run_record.py:203-205`) counts every
  `ANSWERED` iteration including rate-absent ones. So under `Q3` the count the statistics were
  computed over is neither of those and is not `20 − error_outcome_count`. `C16` is frozen and
  U6 does not own the entity, so resolving it here was not available. One escalation though:
  `Q3` is a confirmed human answer whose rendering half — "its own labelled non-numeric row"
  with its excluded count — now has no field to render from in either U8 or U9. That deserves
  to be a gate-visible cross-unit risk rather than a closing footnote.
- The two `unit-local` entities are justified and honestly disclosed. `UngovernedToolDescriptor`
  converts `AC8.1.1` from prose into a counted fact and its absence upstream is stated
  plainly; `HarnessCapabilityLine` is the right answer to `AC8.1.5` (generated from the two
  surfaces rather than written twice) and correctly distinguishes itself from `C16`'s unrelated
  `TerminalCapabilityProfile`. Neither widens a frozen shape.
- The `Deferred` and `N/A` assignments hold. `AC2.2.3`, `AC2.2.6` and `AC2.2.7` are rendering
  and statistics, which `C15` places in U8 and forbids U9 recomputing — subject to F2, which is
  about a missing input rather than a wrong assignment. `AC3.5.1`-`AC3.5.3` and `AC3.5.5` are
  properties of U7's authored set; `AC3.5.4` is correctly kept here because it is the one leg
  that needs the governed harness to run, and satisfying it with the same `V1` machinery rather
  than a special case is the right instinct. `AC4.3.1` is correctly U2/U9 and `AC9.2.4`
  correctly U5's compiler. `AC4.3.2`-`AC4.3.4` are correctly claimed here per `stories.md:537`,
  subject to F6.
- `V1`, `S1` and `S2` are well-formed as state machines: no unreachable state, every terminal
  path in `S1` reaches `RECORDED`, and the deliberate `S1`/`S2` asymmetry (an ungoverned
  failure is the measurement, a governed failure is a bug) is the correct reading of `VC-5`
  against `VC-6`. The `BR2.6` "exactly one figure or none" rule, and its recorded reason for
  rejecting "take the first", is the strongest single decision in the unit.
- Per the brief, I did not treat the cryptic warehouse column names as debt at any point;
  F3's repair options are chosen so that neither renames nor documents them.

### Two smaller notes for the gate, not findings

The schema-dump push-versus-pull deferral (`functional-spec.md:260-263`) is genuinely
inconsequential: `AC8.1.1` requires the tool to exist and `BR1.1` counts two descriptors
either way, and the stated tie-break (be generous to the ungoverned side) is the right one.
The turn-ceiling *value* is likewise safe to defer, once F1 settles what a turn is.

`GovernedToolDescriptor.tool_name` renaming `C12`'s `compute_metric` to the mockup's
`query_metric` is disclosed in both `entities.md` and `functional-spec.md`, and it does not
break `C12`: the protocol name is U5's API and the descriptor name is what the model and the
reader see. The reconciliation is recorded rather than smuggled, which is the right handling.
