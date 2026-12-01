**Verdict:** READY

**Reviewer:** aidlc-architecture-reviewer-agent

**Iteration:** 2

### Scope and method

I re-read my iteration-1 review, then the four repaired artifacts and
`functional-design-questions.md`. I re-verified every claim about built code against the
source rather than against the artifacts' description of it:
`meaninggate/foundations/run_record.py`, `meaninggate/foundations/model_client.py`,
`meaninggate/synthetic_data/warehouse.py`, `meaninggate/synthetic_data/column_register.py`,
`meaninggate/synthetic_data/records.py`, `meaninggate/ontology/traversal.py`, and frozen `C6`
in `contract-summary.md`. I recounted every counted claim from the files, including the
28-plus-13 partition, which is asserted nowhere in the artifacts but which I verified as a
property.

Every one of the six blocking findings is resolved or substantially resolved. The design is
implementable and its claims about built code are now accurate. The verdict is `READY`.
There are eight residual findings below that deserve the human's attention at the gate: two
are repairs applied to `rules.md` and `traceability.json` but **not** to `functional-spec.md`,
which is the designated review artifact and the file a code generator reads for workflows
and assertions; the rest are new interactions the repairs opened.

### Findings

#### Verification of counts — all correct

Recomputed from the files, nothing trusted:

- **41 rules.** `grep` over the YAML block returns exactly 41 ids. Group counts: `BR1` 4,
  `BR2` 11, `BR3` 3, `BR4` 6, `BR5` 9, `BR6` 8 — and both summary tables
  (`functional-spec.md:256-267`, `rules.md:701-710`) state exactly those. 35 plus the six new
  rules is 41; the six named as new (`BR2.9`, `BR2.10`, `BR2.11`, `BR4.5`, `BR4.6`, `BR5.9`)
  are the six actually added.
- **6 entities, 8 relationships, 8 mermaid edges**, and the eight edges map one-to-one onto
  the eight declared relationships with no extra and none omitted.
- **`traceability.json`: 33 criteria, 23 `OK`, 7 `N/A`, 3 `Deferred`**, and `upstream_ids`
  matches the `coverage` keys exactly.
- **The 28-plus-13 partition holds.** Forward-targeted distinct rules across all `coverage`
  `target` fields: `BR1.1`–`BR1.4`, `BR2.1`, `BR2.3`, `BR2.4`, `BR2.5`, `BR2.9`, `BR3.1`,
  `BR3.3`, `BR4.1`–`BR4.6`, `BR5.1`–`BR5.5`, `BR5.9`, `BR6.2`, `BR6.4`, `BR6.5`, `BR6.6`,
  `BR6.8` — 28. The `reverse` list holds 13. Intersection empty; union is all 41; nothing
  unaccounted for.
- **`FATAL_ERROR_CLASSES` and `RETRYABLE_ERROR_CLASSES` do partition `ModelErrorClass`**
  (`run_record.py:96-107`): fatal is access-denied, model-not-enabled, other; retryable is
  throttled, timeout; five members, no overlap, none missing. `BR2.3`'s branch is total.

#### Verification of the built-code claims the three human-decided repairs rest on — all four hold

- **`RunIteration` has no numeric field.** `run_record.py:152-174`: `answer_value` is string
  or null, `token_usage` is int or null, `retry_attempts` int, plus the metadata. Nothing
  numeric for a rate or a dollar figure, and `_iteration_line`/`ITERATION_LINE_KEYS`
  (`run_record.py:227-285`) make the whitelist exhaustive. `entities.md:49-57`'s corrected
  entry is accurate.
- **`warehouse.py`'s closure is exactly the two modules claimed.** `warehouse.py:39-45`
  imports `COLUMN_NAMES` from `column_register` and four names from `records`;
  `column_register.py:34` imports from `records`; `records.py` imports only stdlib. Closure
  equals column_register plus records, as `BR1.2` states.
- **The traversal payloads carry neither part.** `GraphPath` (`traversal.py:69-77`),
  `AbsenceFinding` (`traversal.py:86-95`) and `PolicyCitation` (`traversal.py:98-106`) have no
  `metric_version` and no `lineage_identifier`. `BR5.9`'s premise is verified.
- **Tool arguments cross as a tuple of string pairs.** `ToolCall.arguments` is
  `tuple[tuple[str, str], ...]` (`model_client.py:128-129`), populated with `str(k), str(v)`
  (`model_client.py:255-263`), and `ModelTransport.invoke` takes tool *names* only. `BR4.5`'s
  premise is verified.

#### F1 — resolved

`BR2.9` (`rules.md:228-248`) states the chosen rule cleanly: one loop is one iteration, final
round trip's provider request identifier, summed token usage. `W1`'s preamble
(`functional-spec.md:20-27`) states it where a reader meets it first. The arithmetic claim is
repaired honestly at `rules.md:776-785`, which now says the sum is true *only because of*
`BR2.9` and records the accepted cost — "the number of provider round trips is not recoverable
from the record" — in the same paragraph.

Checked for the interactions the brief names, and the choice survives all three.
`AC2.2.2`'s distinct-identifier invariant holds, because each loop's final round trip is a
distinct provider response and `C6`'s format invariant is
`count(distinct provider_request_identifier) == count(iterations)`. `AC4.1.3`'s comparison
holds, because `completed_run_invariant_errors` (`run_record.py:487-492`) compares
`len(iterations)` against the header's 23 and one-iteration-per-loop is what makes 20 plus 3
equal 23. `C6`'s `token_usage` carries no per-call semantics beyond being required by
`AC2.2.2` (`contract-summary.md:712`), so summing it is a widening the artifact discloses
rather than a contradiction. See the new finding N1 for the one field `BR2.9` forgot.

#### F2 — resolved, and the boundary it was meant to respect is intact

`BR2.11` (`rules.md:269-288`) puts the single extractor in U2, and I checked the three things
that could have gone wrong. `unit-of-work-dependency.md:111` declares the edge `U2 --> U8`,
and line 146 names U6, U8 and U9 as U2's dependents, so both callers may import it. The
extractor operates on `answer_value` prose and needs nothing from U6, so no cycle is created
and U2 does not gain an import of the ungoverned harness — `BR6.2` and `AC9.2.1` are untouched,
and U8 reaches the figure without importing U6. The module also sits inside the ungoverned
harness's own closure, which `BR1.2` permits because `foundations` is not a governed, semantic,
ontology or graph module. `entities.md:49-57` and `:393-399` now describe the real route, and
`traceability.json:53-57` records it against `AC2.2.3`. The obligation it creates on another
unit is named at `rules.md:786-790` rather than left to be discovered.

#### F3 — partly resolved: the repair reached `rules.md` and `traceability.json` but not the file that specifies the check

`BR1.2` (`rules.md:31-56`) implements the human's choice correctly and records the measurement
that justifies it. `traceability.json:176` carries the same split.

But `W3` row 2 in the designated review artifact still reads, verbatim
(`functional-spec.md:190`): "The ungoverned import closure reaches no governed, semantic,
ontology, graph **or register module**". That is the module-granularity form for the register —
the exact wording F3 showed fails on its first run, because `warehouse.py:39` imports from
`column_register` at module scope and the harness must import `warehouse`. `W3` is where the
assertion is specified; a code generator writing row 2 from `functional-spec.md` writes the
failing check, and F3's own warning was that the cheapest way to make a failing honesty check
green is to weaken it. One clause in one table row.

A second, narrower gap in the same repair: `BR1.2` names the forbidden symbols as an
**enumerated denylist** of two, `COLUMN_REGISTER` and `ColumnRegisterRow`. The register
publishes a third provenance symbol, `REGISTER_BY_COLUMN` (`column_register.py:166`), typed
`dict[str, ColumnRegisterRow]` — importing it yields the full provenance row for any column
while passing `BR1.2`'s check exactly as written, and `register_errors()`
(`column_register.py:171`) reads the register too. This project's own recorded learning is that
a protective exclusion keyed to an enumerable name silently stops matching when the name set
changes; the robust form here is an allowlist (`COLUMN_NAMES` is the only symbol the ungoverned
path may import from that module) rather than a denylist of two.

#### F4 — partly resolved: the design is now satisfiable, but the disambiguation `BR5.9` needs is missing and its absence has a `VC-2` consequence

`BR5.9` (`rules.md:559-583`) fixes the unsatisfiability: the two parts the traversal cannot
supply come from a metric record, all four are read, and a claim with no metric record in scope
is not emitted. That is the right shape and it removes the blocking defect.

Two things are still open, and the second is the one to look at.

First, "the graph path and policy citation come from the traversal result" speaks of one
result that carries both, and no such object exists. `resolve_path` returns a `GraphPath`
(graph path identifier, no citation), `resolve_policy_citation` returns a `PolicyCitation`
(citation identifier, no graph path), and `conclude_from_absence` returns an `AbsenceFinding`
that carries a `graph_path_identifier` and no citation (`traversal.py:177`, `:271`, `:208`).
So the root-cause claim, which `BR5.5` requires to carry **both**, binds its four parts from
three separate tool results. That is still "read, not composed" part by part, so it is not the
old defect returning — but `BR5.9` does not say it, and `BR5.3`'s "read off the record that
computed the figure" reads oddly against a claim assembled from three records.

Second, and more serious: **"the metric record whose figure that claim explains" is not
unambiguous, and the rule handles only the zero case.** `BR5.9`'s logic covers "IF no metric
record is in scope for that claim" and stops. This demonstration's whole premise is six
confusable denial-rate definitions, so a governed run in which the model calls `query_metric`
more than once is the expected case, not an edge case. With two or three metric records in
scope, the root-cause claim's `metric_version` and `lineage_identifier` are selected by an
unstated rule. That is not merely under-specified: the selection feeds
`prose_rendering_digest`, which `entities.md:127-133` exists so U8 can assert run-to-run
identity under `VC-2`. If two of the three governed runs compute the same metrics in a
different order and the implicit rule is positional ("the last record"), the digests differ
for a reason that is not a semantic difference, and `VC-2` fails on a correct system. One
sentence fixes it — name the metric whose figure the root-cause prose marker refers to, and
fail the claim under `BR5.4` when that reference is not resolvable.

Consequential and unrepaired in the entity model: `entities.md:303-309` still scopes the
`GovernedClaim`-to-`MetricResultRecord` relationship to "each **numeric** GovernedClaim",
which is the pre-`BR5.9` reading. Under `BR5.9` a non-numeric claim also resolves to a metric
record. The mermaid at `functional-spec.md:233` is now the accurate one, which inverts the
usual direction of authority — `entities.md` is declared the source of truth for the entity
model at `functional-spec.md:226`.

#### F5 — resolved

`BR4.5` and `BR4.6` (`rules.md:402-440`) say what the coercion site is, that there is exactly
one, that nothing uncoerced reaches a backing component, and what happens to an out-of-enum
argument. `W2` step 5.2 (`functional-spec.md:116-126`) places it in the workflow and states
why the type-hint check was insufficient. `W3` gains rows for both, including a
both-directions behavioural test for `BR4.6`. `traceability.json:198` and `:227` add both
rules to `AC8.2.1` and `AC9.2.3`. This closes the evasion route `TC-8` was exposed to.

Checked for the conflicts the brief names. `BR4.6` does **not** conflict with `V1`'s fatality:
`rules.md:437-439` states the asymmetry deliberately (a bad input is recoverable, an
unsubstantiated output is fatal), and it is the right asymmetry. It does **not** conflict with
`BR2.1`'s call budget either, and the reason is worth recording: a rejection costs another
provider round trip, and `BR2.9` is precisely what stops extra round trips inflating the
iteration count against the 23-call header. The two repairs are mutually supporting rather
than in tension. But see N2 — `BR4.6` does open an unbounded loop on the governed path that
`S2` does not terminate.

#### F6 — resolved

`BR2.3` (`rules.md:118-139`) now branches by error class, and the branch reads the built
partition rather than restating it — which I verified is a real partition. `W1` step 5.6
(`functional-spec.md:48-57`) matches, `S1` gains `RUN_ABANDONED` (`functional-spec.md:76`,
`:85`), and `traceability.json:152` records the correction against `AC4.3.2`. `BR6.5` and
`BR2.3` now say the same thing about the same event. No state in `S1` is left unreachable by
`BR2.10`: `ERRORED` is reached by retryable-exhausted and `RUN_ABANDONED` by a fatal class,
both from `INVOKING`, and a mid-loop failure re-enters `INVOKING` so the same two transitions
serve it. An abandoned run appends fewer than 20 iterations and is never closed, which
`completed_run_invariant_errors` tolerates by design (`run_record.py:474-481`, incomplete
records are not checked) — so the fatal path does not produce a spurious invariant violation.

#### F7 — partly resolved: the loss is disclosed, but the stated tie-break is not mechanically determinable and one cross-reference dangles

`BR2.7` (`rules.md:188-210`) now gives a total rule and discloses the single-slot loss, and it
correctly relies on `authored_query_text` being nullable in the built record — verified, it is
string or null at `run_record.py:173`. Two problems.

The first branch records "the text of the LAST query whose rows fed the final prose". The
harness cannot observe which query's rows fed the prose; only the model knows. The mechanically
determinable proxy is "the last query that executed successfully", and that is what a coder
will implement — which is a different rule when the final authored query errored. State the
proxy.

More substantively, the chosen tie-break optimises directly against this rule's own stated
purpose and the disclosure does not say so. `BR2.7`'s rationale (`rules.md:199-201`) is that
"recording only queries that ran hides the agent's worst confusions, which are the most direct
evidence for `VC-7`'s claim". Under the new logic, an iteration that ran one query successfully
and then authored a second that failed to parse records the **successful** one — so the
confusion, which is `VC-7`'s best evidence, is exactly what is dropped whenever a working query
also exists. The `C6` variance-attribution argument for keeping the answering query is sound
and I am not disputing the choice; what is missing is the admission that it trades away the
evidence the rule was written for.

And the disclosure points at nothing: `rules.md:208-209` says "see the assumptions section,
because this asserts nothing false but does bound what U8 can attribute". `rules.md`'s
Assumptions section (`:762-796`) carries entries for `BR2.6`, `BR4.4`, `BR6.5`, the 23-call
sum, `BR2.11` and `BR5.9`, and **none for `BR2.7`**; `functional-spec.md`'s assumptions
(`:299-343`) carry none either. The disclosure F7 asked for exists in the rule's
`violation_behaviour` and nowhere a reader of the assumptions will find it.

#### F8 — partly resolved: the correction is in the prose, the overstatement is still in the two machine-read artifacts

`rules.md:722-738` is an honest and well-argued correction, and it gets all four
classifications right. But the rule body it corrects was not changed. `BR2.4`'s
`violation_behaviour` (`rules.md:151-153`) still reads "**Structural rather than remembered**:
this component exposes no accessor returning a single ungoverned answer, **in the same way**
U5's metric record exposes no bare-number accessor" — both the claim F8 objected to and the
analogy that the correction 570 lines later explains is not equivalent. And
`traceability.json:62` still tells `AC2.2.4`'s reader "**Enforced structurally**: this unit
exposes no accessor...". `BR4.1` and `BR6.3`'s bodies are consistent with the correction;
`BR2.4`'s is not. Since `rules.md:718-720` itself insists the YAML block is the source of
truth, the correction needs to reach the YAML.

#### F9 — resolved

`BR6.5` and `BR6.6` are gone from `reverse`, and I verified the whole partition rather than
the claim: 28 forward-targeted, 13 reverse, empty intersection, union equals all 41. The file
now says one thing about every rule.

#### F10 — resolved

`entities.md:384-392` records both missing disclosures in the words the finding asked for: the
cache was pre-assigned to U2's `RunRecordStore` and was never inside U6, so what `Q1` voided
was a criterion on another unit's component; and frozen `C6` carries a now-dead `cache_policy`
block that a reader will otherwise implement. `contract-summary.md` is added to the
conditional-wording list. Both sit in the Assumptions section, which is where a gate reader
looks. `C6`'s `cache_policy` block is indeed still there and still carries its
`checkable_form` (`contract-summary.md:757-763`), so the disclosure is accurate and load-bearing.

#### F11 — resolved as to the omission and the direction; the notation over-corrected

`entities.md:314-320` declares the eighth relationship and says plainly that the YAML was the
side with the omission. The capability-line edges now read line-to-descriptor one-to-many,
matching the YAML. Eight relationships, eight edges, and they correspond.

The `RunIteration` edges were changed from mandatory-one on both sides to zero-or-one on both
sides. That fixes the contradiction with "never both" on the answer side but asserts something
new and false on the other: an `UngovernedAnswer` with no `RunIteration`. `iteration_identifier`
is `required: true` (`entities.md:33-37`) and the entity constraint is "Exactly one
UngovernedAnswer per recorded RunIteration". The honest notation is mandatory-one on the
`RunIteration` side and zero-or-one on the answer side. Related: `entities.md:290-298` still
types both relationships `cardinality: one-to-one`, so the derived diagram and its declared
source still disagree — in the opposite direction from iteration 1.

#### F12 — partly resolved: the requirement is right, and every row number in the new table is stale

`functional-spec.md:203-206` states the general requirement correctly. The table at `:208-213`
that implements it addresses rows by number against a `W3` table that gained two rows in this
same revision, at positions 6 and 7. Counting the rows of `:187-198`: 1 `BR1.1`, 2 `BR1.2`,
3 `BR6.2`, 4 `BR1.4`, 5 `BR4.1`, 6 `BR4.5`, 7 `BR4.6`, 8 `BR4.2`, 9 `BR3.3`/`BR6.4`,
10 `BR6.1`. So the non-vacuity table's "rows 2, 3, 8 (import walks)" names the `BR4.2`
allowlist-length assertion as an import walk, and its separate entry "6 (allowlist length)"
names the `BR4.5` coercion-site AST scan. Row 5 and row 1 are still correct by luck, because
they did not move.

The consequence is not cosmetic: `BR6.1`'s import-graph-and-class-hierarchy walk, now row 10,
is the row F12 named and it ends up with no non-vacuity assertion at all, while two rows get
assertions that make no sense for them. `BR1.4`'s AST scan (row 4) has the same vacuity
failure mode — a scan that resolves no modules passes every exclusion — and is in neither
table. The rows are unnumbered in the markdown, so a reader counts them; address them by rule
id instead.

#### F13 — resolved

`rules.md:715-720` withdraws the figure, explains why it was a floor, names the two excluded
rules, and states the criterion instead — a rule is prohibitive when its `statement` forbids
rather than requires. It then says the count is not a figure anything depends on, which is
true and is the right note to end on. The criterion is still arguable for `BR6.3`, whose
statement forbids in its first clause and requires in its second, but the artifact no longer
depends on resolving that.

#### F14 — resolved

`functional-spec.md:320-329` records both consequences and the cross-unit conclusion. Verified
against the source: `_append` opens the file per call (`run_record.py:341-344`) and
`_seen_provider_request_identifiers` is an unguarded `set` mutated in `append_iteration`
(`run_record.py:290-340`), so concurrent appends race on the file and on the
duplicate-identifier invariant exactly as stated. "Sequential is the specified behaviour;
anything else is a deliberate cross-unit decision" is the right disposition.

#### The `Q3` escalation — resolved

It is now the first bullet of `functional-spec.md`'s Assumptions, labelled "CROSS-UNIT RISK,
for the gate" (`:301-307`), and it states precisely what cannot be drawn and why. That is
where the gate reader will find it.

#### N1 (new, should fix) — `BR2.9` aggregates two fields and leaves `retry_attempts` undefined, and `C6`'s own definition of a retry now reads against it

`BR2.9` names exactly two fields to aggregate across a loop: the provider request identifier
(final) and token usage (summed). `RunIteration.retry_attempts` is a required int
(`run_record.py:171`) and `BR2.3` requires a failed call's "retry attempts visible". Under
one-iteration-per-loop the built client's per-round-trip retry counts — `invoke` returns one
per call (`model_client.py:216-247`) — have no specified aggregation. Record only the final
round trip's and a loop whose second round trip was throttled and retried twice before
succeeding reports `retry_attempts: 0`, which the team rule "retries, where used, are visible
in the record" forbids and which `traceability.json:158` treats as a correctness property
("would make the recorded retry attempts wrong").

Worse, frozen `C6` defines a retry as "**an additional provider round trip inside one
iteration**, counted in `retry_attempts`" (`contract-summary.md:716`). Read literally against
`BR2.9`, every tool-calling round trip after the first is now such a round trip and would be
counted there — which would collide with `C6`'s format invariant that "`retry_attempts` are
reported SEPARATELY from the iteration count" for `AC4.1.3`, since the estimate comparison
would then see an attempt count inflated by ordinary tool use. The two readings differ in what
the published record says about failure rates. `BR2.9` should state which: `retry_attempts` is
the sum of genuine error retries across the loop, and round trips are not retries. This is one
sentence, and its absence is the only part of the `F1` repair that leaves a required field
without a value.

Lesser members of the same gap, worth a clause each: which round trip's
`invocation_timestamp` is recorded, and that `answer_value` is the final round trip's prose
(implied by `W1` step 5.4 but never stated).

#### N2 (new, should fix) — `BR4.6` makes the governed loop unbounded, `S2` has no ceiling transition, and an assumption claims it does

`BR4.6` returns an out-of-enum argument to the model as a tool result and lets it choose again.
A model that keeps supplying invalid enum members therefore loops indefinitely, and the
governed side has no stated exit. `S2` (`functional-spec.md:160-173`) has ten transitions and
**none for a turn ceiling** — `TOOL_RUNNING` goes only to `INVOKING` on "governed value
returned", which a rejection is not, so `S2` does not model `BR4.6`'s own outcome either,
where `S1` does model the analogous `BR2.8` case explicitly (`functional-spec.md:78`).

And `functional-spec.md:316-317` asserts "`S1` and `S2` **both** have a ceiling transition".
`S1` does (`:79`). `S2` does not. That is a false claim in the artifact, and it is the sentence
that defers the ceiling to code generation on the grounds that both machines already have the
transition. `functional-spec.md:3-5` says lifecycle transitions live only in this file, so
there is nowhere else for the missing one to be. Two rows: a coercion-rejection transition
back to `INVOKING`, and a ceiling transition with its terminal state named — and on the
governed side the honest terminal is `FAILED`, since a run that never produced substantiated
prose has nothing to validate.

#### N3 (new, minor) — "three of them are owned by U8's verification unit" is now unverifiable

`functional-spec.md:184` says three of the `W3` assertions belong to U8. `W3` had eight rows
when that was written and now has ten, the two new ones being a structural AST scan and a
behavioural test, and `entities.md:407-409` assigns "the structural scans" to U8 generally.
Which three is not stated, so the claim cannot be checked and is probably stale. Naming the
owner per row costs a column.

### What I checked and found sound, beyond the findings

- `V1` still has exactly four checks and the ordering claim matches the table. The
  "deliberately stricter than the model is reliable" paragraph and the named tempting
  weakening are the right framing and I would not touch them.
- The `S1`/`S2` asymmetry survives the `RUN_ABANDONED` addition intact, and
  `functional-spec.md:87-91` explains why a fatal class is not a measurement, which is the
  correct reading of `VC-5` against `AC4.3.2`.
- `BR3.3` remains the one genuinely structural rule, re-verified: `ModelClient.invoke` has no
  model or temperature parameter (`model_client.py:216-218`), `_to_response` reads both off the
  single configuration (`model_client.py:264-272`), and `append_iteration` re-checks them
  against the header (`run_record.py:299-310`).
- Per the brief, I treated the cryptic warehouse column names as a confirmed requirement
  throughout. F3's residual repair is an allowlist over one import, and touches neither the
  names nor their documentation. And I have not reopened the three human decisions — N1 and
  N2 are gaps in the *implementation* of `BR2.9` and `BR4.6`, not objections to
  one-loop-one-iteration or to returning a rejection to the model.
- One trap for code generation that the artifacts very nearly state but do not: under `BR2.9`
  the harness **cannot use** `ModelClient.invoke_and_record`, because that method appends one
  iteration per provider round trip (`model_client.py:303-347`) and is the only recording path
  in the built client. U6 must call `invoke` and append the aggregated iteration itself through
  `store.append_iteration`, which also means U6 mints the `error:`-prefixed provider request
  identifier that `invoke_and_record` mints today. `BR2.10`'s `violation_behaviour`
  (`rules.md:263-266`) gets within one sentence of saying this. Saying it outright would save
  a false start, and it is worth checking against `BR6.3` that constructing U2's `RunIteration`
  in U6 is the intended division of labour — I read it as compliant, since the store still
  owns serialization.
