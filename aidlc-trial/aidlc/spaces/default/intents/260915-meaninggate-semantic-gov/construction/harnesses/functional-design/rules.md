# Business Rules — unit `harnesses`

Six groups. `BR1`–`BR3` bind the ungoverned harness, `BR4`–`BR5` the governed one, and `BR6` the
properties that bind both or neither in isolation.

Most rules in this unit exist to stop a *plausible* shortcut rather than a bug. Where that is so,
the rule states what the shortcut would look like, because a rule whose violation looks like
ordinary code is the one that gets violated.

```yaml
rules:

  # ---------------------------------------------------------------- BR1: the ungoverned tool surface

  - id: BR1.1
    statement: >
      The ungoverned harness exposes exactly two tools: one general query tool that accepts free
      text, and one schema dump. No third tool, and no variant of either.
    category: constraint
    applies_to: UngovernedQueryHarness
    trigger: Tool surface construction, and the assertion over it
    logic: >
      IF the enumerated ungoverned tool descriptor set does not have cardinality exactly two, one
      accepting free text and one returning the schema dump, THEN the surface is wrong.
    violation_behaviour: >
      Construction fails. A third tool is not a small convenience: the whole attribution of the
      ungoverned failure to missing definitions rests on the agent not having been handicapped and
      not having been helped.
    source: FR7.1, AC8.1.1

  - id: BR1.2
    statement: >
      No module reachable from the ungoverned harness imports a metric definition, the semantic
      layer, the ontology or the graph; and nothing on that path reaches the column register's
      PROVENANCE symbols - COLUMN_REGISTER and ColumnRegisterRow.
    category: constraint
    applies_to: UngovernedQueryHarness and its transitive import closure
    trigger: >
      An import-closure walk over the package tree at MODULE granularity for the governed, semantic,
      ontology and graph modules, and at SYMBOL granularity for the column register.
    logic: >
      IF the closure intersects the governed, semantic, ontology or graph modules, THEN the boundary
      is breached. IF anything on that path imports COLUMN_REGISTER or ColumnRegisterRow, THEN the
      agent can reach the X12 provenance of the cryptic columns and the boundary is breached.
      COLUMN_NAMES is permitted: it is a tuple of names and carries no meaning, and the agent already
      sees those names in the schema dump.
    violation_behaviour: >
      Fails the structural scan. The split granularity is not a convenience. warehouse.py imports
      COLUMN_NAMES from column_register at module scope, and the harness must import warehouse for
      its confined connection and its schema dump - so a module-granularity rule over the whole
      register would fail on its first run against already-built U3 code, and the cheapest way to
      make a failing honesty check green is to weaken it. The symbol form is what this rule's own
      rationale has always meant: the provenance is what must not be reachable, not the column names
      the agent is handed anyway. Measured: the transitive closure rooted at warehouse.py is exactly
      {column_register, records}.
    source: FR7.4, TC-9, AC8.1.2, review F3

  - id: BR1.3
    statement: >
      The ungoverned harness reads the warehouse through the confined connection only, never the
      governed one.
    category: constraint
    applies_to: UngovernedQueryHarness
    trigger: Every query execution
    logic: >
      IF a connection other than the confined connection is opened on this path, THEN the
      confinement is nominal.
    violation_behaviour: Fails the structural scan.
    source: FR7.1, AC8.1.2

  - id: BR1.4
    statement: >
      The general query tool is the only place in the system where a model authors query text, and
      the second of exactly two places where query text is constructed at all.
    category: constraint
    applies_to: UngovernedQueryHarness, MetricQueryCompiler
    trigger: The SQL-construction scan over the package tree
    logic: >
      IF query construction appears outside the semantic compiler and this tool, THEN the
      confinement claim is false.
    violation_behaviour: >
      Fails the structural scan. The scan is about SQL and is never applied to SPARQL: the ontology
      unit's governed traversals contain the literal SELECT, so a keyword sweep would flag the very
      module the constraint protects. That false positive has already occurred once in this project
      and is a named exclusion.
    source: FR3.3, FR7.2, AC9.2.1, AC9.2.2

  # ------------------------------------------------- BR2: the ungoverned run is a measurement

  - id: BR2.1
    statement: The ungoverned harness makes at least twenty iterations, each a distinct model call.
    category: constraint
    applies_to: UngovernedQueryHarness
    trigger: A full run
    logic: >
      IF fewer than twenty iterations are recorded, OR two recorded iterations share a provider
      request identifier, THEN the distribution is not what it claims to be.
    violation_behaviour: >
      The run fails. Twenty is a floor, not a target. A single response reported twenty times is a
      distribution produced by the caller, not a finding about the agent.
    source: FR8.3, OC-1, AC2.2.1, AC2.2.2

  - id: BR2.2
    statement: >
      Each iteration is appended to the run record as it happens, never batched and never held until
      the run completes.
    category: constraint
    applies_to: UngovernedQueryHarness
    trigger: Completion of each model call
    logic: >
      IF iterations accumulate in memory and are written once at the end, THEN a crash on iteration
      nineteen destroys eighteen real measurements and the record cannot be inspected mid-run.
    violation_behaviour: >
      Design-level: the append happens inside the per-iteration path. Appending as it happens is
      also what makes the distinct-identifier invariant enforceable incrementally by U2's store.
    source: FR8.3, components.md UngovernedQueryHarness behaviour

  - id: BR2.3
    statement: >
      A failed model call is appended as an error outcome, with its retry attempts visible. It is
      never retried away, never dropped, and never replaced by a later successful call.
    category: policy
    applies_to: UngovernedQueryHarness
    trigger: A model call that exhausts its retries or fails fatally
    logic: >
      IF the error class is RETRYABLE and its retries are exhausted, THEN append an iteration with
      outcome kind error and its recorded retry attempts, and continue to the next ordinal.
      IF the error class is FATAL - access denied, model not enabled, or other - THEN append that
      iteration as an error and ABANDON the run, propagating the fatal error with the model
      identifier and region in its message. Do not continue to the next ordinal.
    violation_behaviour: >
      The record is biased in the demo's favour, which is exactly what VC-5 exists to prevent. The
      tempting violation is a loop that retries until success and reports twenty clean answers.
      The opposite error is just as bad and was present in the first draft of this design: continuing
      past a FATAL class makes a denied-credentials run report a "distribution" of twenty identical
      failures instead of failing fast, which is what AC4.3.2 forbids. The split is by error class
      rather than by judgement - run_record.py's FATAL_ERROR_CLASSES and RETRYABLE_ERROR_CLASSES
      already partition them, and this rule reads that partition rather than restating it.
    source: FR8.5, AC2.2.5, AC4.3.2, review F6

  - id: BR2.4
    statement: >
      No single iteration is ever presented, returned or labelled as the ungoverned answer. Where one
      run is shown as an example, it is labelled as one run among the distribution.
    category: policy
    applies_to: UngovernedQueryHarness
    trigger: Any return value or rendering that names an ungoverned result
    logic: >
      IF a caller can obtain a single scalar ungoverned answer from this component, THEN the
      presentation layer can publish it as the result without deciding to.
    violation_behaviour: >
      Structural rather than remembered: this component exposes no accessor returning a single
      ungoverned answer, in the same way U5's metric record exposes no bare-number accessor.
    source: FR8.8, VC-5, AC2.2.4

  - id: BR2.5
    statement: >
      A model call that succeeds but states no parseable rate is recorded ANSWERED with its rate
      absent - never as an error, and never re-prompted.
    category: policy
    applies_to: UngovernedQueryHarness
    trigger: Rate extraction returning nothing on a successful call
    logic: >
      IF the call succeeded AND no rate can be extracted, THEN record outcome kind ANSWERED with
      extracted_rate absent and answer_text intact.
    violation_behaviour: >
      Recording it as an error misreports a working model as a failing one and inflates the error
      count AC2.2.7's summary line reports. Re-prompting discards an answer the agent actually gave,
      which is the selection bias VC-5 forbids. Confirmed at Q3.
    source: Q3, AC2.2.5, AC2.2.7, VC-5

  - id: BR2.6
    statement: >
      Rate extraction never infers, rounds towards a plausible value, or picks among several
      candidate figures by closeness to the governed answer.
    category: calculation
    applies_to: UngovernedQueryHarness
    trigger: Extraction from answer prose
    logic: >
      IF the prose states exactly one percentage figure THEN extract it; IF it states several or
      none THEN extract none and fall to BR2.5.
    violation_behaviour: >
      Choosing the candidate nearest the governed answer would manufacture agreement; choosing the
      one furthest would manufacture the spread. Both are undetectable in the output, which is why
      the rule is "exactly one or none".
    source: Q3, VC-5, VC-7

  - id: BR2.7
    statement: >
      The query the model authored is recorded whether or not it executed and whether or not it was
      valid.
    category: constraint
    applies_to: UngovernedQueryHarness
    trigger: Every iteration
    logic: >
      IF the iteration executed at least one query, THEN record the text of the LAST query whose rows
      fed the final prose. ELSE IF it authored a query that never executed, THEN record that text.
      ELSE record null - the record permits it, and an iteration that authored no query writes null.
    violation_behaviour: >
      Recording only queries that ran hides the agent's worst confusions, which are the most direct
      evidence for VC-7's claim that the schema's ambiguity is genuine.
      The single-slot loss is real and is disclosed rather than hidden: BR2.8 designs an iteration in
      which a failed query is returned to the model and it writes another, so an iteration may author
      several while C16 gives UngovernedAnswer one authored_query_text. Keeping the query whose rows
      fed the final prose is what keeps C6's variance attribution meaningful - that note groups
      iterations by this text to separate engine row-order noise from model- or
      semantics-attributable variance, and only the query that produced the answer's rows can carry
      that meaning. The earlier queries in an iteration do not reach the record; see the assumptions
      section, because this asserts nothing false but does bound what U8 can attribute.
    source: FR8.4, VC-7, C16 UngovernedAnswer.authored_query_text, C6 query_attribution, review F7

  - id: BR2.8
    statement: >
      A query that errors against the engine is the agent's outcome for that iteration, not an
      infrastructure failure to be repaired.
    category: policy
    applies_to: UngovernedQueryHarness
    trigger: A query execution error
    logic: >
      IF the authored query fails to execute, THEN that is part of the iteration's answer path: the
      error is surfaced to the model as a tool result and the iteration proceeds to whatever the
      model says next.
    violation_behaviour: >
      Treating it as a harness bug and silently re-authoring the query on the agent's behalf would
      put this unit's competence inside the measurement.
    source: FR7.1, VC-7

  - id: BR2.9
    statement: >
      One iteration is one agent loop, and one loop is one recorded RunIteration regardless of how
      many provider round trips it took. The recorded provider request identifier is the FINAL round
      trip's, and the recorded token usage is the SUM across the loop.
    category: constraint
    applies_to: UngovernedQueryHarness, GovernedToolHarness
    trigger: Appending an iteration
    logic: >
      IF a loop made several provider round trips, THEN it still appends exactly one iteration,
      carrying the final round trip's provider request identifier and the summed token usage of every
      round trip in the loop.
    violation_behaviour: >
      Recording one iteration per round trip breaks an invariant that is already implemented: C6 fixes
      count(iterations) == expected_model_call_count for a completed full run, run_record.py enforces
      it, and AC4.1.2 fixes the header at 23 before any work begins. A twenty-iteration ungoverned run
      whose loops average three round trips would append sixty iterations and fail its own completion
      check on a perfectly good run. This rule is what makes "twenty ungoverned plus three governed
      equals the 23-call default" true, and C6's word for an iteration - one LOGICAL model call - is
      what licenses it.
    source: C6 definitions, AC4.1.2, AC4.1.3, FR9.3, review F1, Q-F1

  - id: BR2.10
    statement: >
      A FATAL model failure part-way through a loop abandons the run; a RETRYABLE failure whose
      retries are exhausted part-way through a loop ends that loop and appends it as an error
      iteration, with whatever prose exists discarded and no rate extracted.
    category: policy
    applies_to: both harnesses
    trigger: A model failure on any round trip after the first
    logic: >
      IF a mid-loop round trip fails FATALLY, THEN abandon the run per BR2.3. IF it fails retryably
      and exhausts its retries, THEN append this loop as one error iteration and continue to the next
      ordinal.
    violation_behaviour: >
      Without this rule BR2.9 leaves mid-loop failure with no recording path at all, which is the gap
      the review found: the built client appends one iteration per round trip and re-raises, so a
      harness collapsing a loop into one iteration must decide what a half-finished loop records.
      Appending it as an error iteration keeps "never dropped" true at the granularity BR2.9 counts at.
    source: FR8.5, AC2.2.5, C6, review F1

  - id: BR2.11
    statement: >
      Rate and dollar extraction is performed by ONE function, which lives in U2 beside the run
      record and is called both by this unit when recording and by the verification unit when reading.
    category: constraint
    applies_to: UngovernedQueryHarness, SelfVerificationSuite, and U2's extraction function
    trigger: Extraction, in either unit
    logic: >
      IF two units implement extraction, THEN the distribution U8 computes can disagree with the
      figures U6 measured, and neither is authoritative.
    violation_behaviour: >
      This is the repair for a closed loop the review found: RunIteration carries answer_value - the
      verbatim prose - and NO numeric field, while entities.md claimed a persisted decimal string that
      does not exist. U8 is the only unit permitted to compute the distribution and is forbidden from
      importing the ungoverned harness (AC9.2.1), so it cannot reuse this unit's extractor directly.
      Placing the one extractor in U2 gives both units the same implementation without a new field in
      frozen C6 and without a boundary violation. Extraction is deterministic over the same prose, so
      U6's figure and U8's are the same figure rather than two measurements that happen to agree.
      This is an ADDITION to U2 - a new module, not a contract change - and is recorded as such.
    source: AC2.2.3, AC9.2.1, C15, C16, review F2, Q-F2

  # ------------------------------------------------- BR3: the question, identical on both sides

  - id: BR3.1
    statement: Both harnesses receive the same canonical question text, byte for byte.
    category: constraint
    applies_to: both harnesses
    trigger: Run start
    logic: >
      IF the two question strings differ in any byte, THEN a divergence in the answers is not
      attributable to semantics.
    violation_behaviour: >
      The run fails. The text is defined in exactly one place and read by both; it is not
      per-harness configuration, and neither harness may template or decorate it.
    source: FR7.5, AC8.1.4

  - id: BR3.2
    statement: >
      The canonical question is asked in business language: it names the metric in domain terms and
      the cohort and period, and names no warehouse column.
    category: policy
    applies_to: the canonical question text
    trigger: Authoring the question
    logic: >
      IF the question names a column, a table or a code value, THEN the ambiguity has moved out of
      the schema and into the prompt.
    violation_behaviour: >
      VC-7 is violated: the ungoverned failure would be manufactured by the prompt rather than
      emerging from realistic schema ambiguity, which is the constraint's explicit prohibition.
      Confirmed at Q4.
    source: Q4, FR7.5, VC-7, AC8.1.4

  - id: BR3.3
    statement: >
      Both harnesses use the identical model identifier and the identical temperature, sourced from
      one shared client rather than configured twice.
    category: constraint
    applies_to: both harnesses
    trigger: Run start, and the assertion comparing the two capability lines
    logic: >
      IF the two harnesses' model identifier or temperature differ, THEN any divergence is
      attributable to the model rather than to semantics.
    violation_behaviour: >
      The run fails. Sourcing from one client makes divergence unrepresentable rather than merely
      checked; the assertion exists because a future refactor could reintroduce two configurations.
    source: TC-5, AC8.1.3

  # ------------------------------------------------- BR4: the governed tool surface

  - id: BR4.1
    statement: >
      Every parameter of every model-callable governed tool is an Enum subclass, a Literal, or a
      dataclass composed only of those. No parameter is annotated as a string.
    category: constraint
    applies_to: GovernedToolHarness tool surface
    trigger: Type-hint resolution over every model-callable governed tool
    logic: >
      IF any model-callable governed tool parameter resolves to str, or accepts a free-text query, a
      query fragment or an arbitrary predicate, THEN the governance is prompting rather than a
      property of the surface.
    violation_behaviour: >
      Fails the structural check. This is the executable form of AC8.2.1 and the mechanisation of
      TC-8.
    source: FR7.2, TC-8, AC8.2.1, AC9.2.3

  - id: BR4.2
    statement: >
      Exactly one orchestration entry point is exempt from BR4.1, it is recorded in an allowlist as
      data, and the allowlist's length is asserted to be one.
    category: constraint
    applies_to: GovernedHarness.answer
    trigger: The type-boundary check
    logic: >
      IF the allowlist holds other than exactly one entry, THEN a second string-taking entry point
      has appeared and BR4.1's scope has silently widened.
    violation_behaviour: >
      Fails the check. The exemption is defensible - the question comes from U7's authored set, not
      from the model, and this is an orchestration entry point rather than a tool the model may call
      - but an undefended exemption grows. Frozen contract C13 declined to decide this scope;
      confirmed at Q2.
    source: Q2, C13, AC9.2.3

  - id: BR4.3
    statement: >
      Every governed tool is backed by a governed component - the metric registry, the metric
      executor, or the graph traversal - and none reaches the warehouse directly.
    category: constraint
    applies_to: GovernedToolHarness
    trigger: Tool surface construction
    logic: >
      IF a governed tool holds a warehouse connection or a database driver, THEN the governed path
      can reach around the semantic layer.
    violation_behaviour: >
      Fails the structural scan. Cursor-execute and the driver import belong to U5's executor alone;
      this unit imports neither.
    source: FR7.2, AC8.2.3, AC9.2.2

  - id: BR4.4
    statement: >
      The governed harness's constraints forbid stating an unretrieved figure and require a citation
      for every causal claim.
    category: policy
    applies_to: GovernedToolHarness system constraints
    trigger: Constraint construction
    logic: >
      IF the constraint text omits either prohibition, THEN the governed answer's discipline rests on
      the model's disposition.
    violation_behaviour: >
      The constraints are a checked artifact rather than prose in a prompt file: their presence is
      asserted, because they are the one part of the governed path that is prompting rather than
      structure, and so the one part that can be weakened without breaking anything.
    source: FR7.3, AC8.2.2

  - id: BR4.5
    statement: >
      Exactly one coercion site converts the model's string tool arguments into this unit's
      enumerated types, and no governed tool is ever called with a value that has not passed it.
    category: validation
    applies_to: GovernedToolHarness
    trigger: Every governed tool invocation
    logic: >
      IF a model-supplied string reaches a backing component without passing the single coercion site,
      THEN the governed path has received model-authored text and TC-8 is evaded.
    violation_behaviour: >
      This closes the gap the review found in BR4.1. The built transport carries tool arguments as
      tuple[tuple[str, str], ...] and its tool list as names only, with no schema - so every governed
      invocation BEGINS as a pair of strings. A type-hint check over the tool surface proves something
      about annotations and nothing about what the model sent: an implementation can satisfy BR4.1,
      AC8.2.1 and AC9.2.3 statically while passing raw model text through at runtime. The coercion
      site is therefore where TC-8 actually holds, and confining it to one place is what makes it
      checkable.
    source: TC-8, AC8.2.1, AC9.2.3, FR7.2, review F5

  - id: BR4.6
    statement: >
      A tool argument that is not a member of its enumerated type is rejected and the rejection is
      returned to the model as a tool result; it never raises out of the run and never falls back to
      a default.
    category: validation
    applies_to: GovernedToolHarness coercion site
    trigger: Coercion failure
    logic: >
      IF a supplied value is outside its enum, THEN return an error naming the parameter and its legal
      values as the tool result, and let the model choose again.
    violation_behaviour: >
      Two wrong alternatives. Failing the run makes the governed harness brittle where it should be
      merely constrained, and an agent asking for a metric that does not exist is exactly what U7's
      evaluation set is built to pose (AC3.5.3). Falling back to a default silently answers a
      different question than the one asked, which is the worst outcome available on a governed path.
      Note the asymmetry with V1: a bad INPUT is recoverable and is handed back to the model, while an
      unsubstantiated OUTPUT is fatal.
    source: TC-8, AC3.5.3, AC3.5.4, review F5

  # ------------------------------------------------- BR5: the governed answer and its provenance

  - id: BR5.1
    statement: >
      Every numeric, percentage and currency token in the governed prose is immediately followed by a
      reference marker.
    category: validation
    applies_to: GovernedAnswer.prose
    trigger: Before the answer is returned
    logic: >
      IF a numeric, percentage or currency token is located in the prose and the token following it
      is not a reference marker, THEN the answer is rejected.
    violation_behaviour: >
      Fatal, not a warning. An unmarked figure is the exact failure mode the governed side exists to
      rule out, and a warning would let it reach the reader.
    source: FR9.5, AC2.3.3, VC-6

  - id: BR5.2
    statement: >
      Every marker resolves to exactly one reference-block entry carrying all four provenance parts,
      and every entry is referenced by at least one marker.
    category: validation
    applies_to: GovernedAnswer
    trigger: Before the answer is returned
    logic: >
      IF a marker has no entry, an entry has no marker, or an entry is missing any of metric
      version, graph path, policy citation or lineage identifier, THEN the answer is rejected.
    violation_behaviour: >
      Fatal. The both-directions form matters: a dangling marker is an unsupported claim, and an
      unreferenced entry is provenance for something nobody said.
    source: FR9.5, AC2.3.2, AC2.3.3, VC-6

  - id: BR5.3
    statement: >
      All four provenance values are read from U5's metric result record and the graph traversal, and
      none is composed, defaulted or inferred in this unit.
    category: constraint
    applies_to: GovernedClaim
    trigger: Claim construction
    logic: >
      IF a provenance value is produced by this unit rather than read from the record that computed
      the figure, THEN provenance no longer refers to the thing that produced the claim.
    violation_behaviour: >
      Rejected. This defect has already occurred once in this project: the executor guessed a
      provenance reference and failed on the first end-to-end run, because the traversal only crosses
      from a line to a policy through a governed reason code.
    source: VC-6, AC2.3.2, C16 GovernedClaim

  - id: BR5.4
    statement: A claim that cannot resolve all four provenance parts is not emitted at all.
    category: validation
    applies_to: GovernedClaim
    trigger: Claim construction
    logic: IF any of the four parts is absent, THEN fail the run rather than emit the claim.
    violation_behaviour: >
      Emitting the claim with blank parts is worse than omitting it, because a blank field renders as
      provenance. Failing loudly is the only outcome that cannot mislead.
    source: VC-6, AC2.3.2

  - id: BR5.5
    statement: >
      The root-cause conclusion is supported by a graph path and a policy citation, not by assertion.
    category: validation
    applies_to: GovernedAnswer
    trigger: Before the answer is returned
    logic: >
      IF the claim carrying the root-cause conclusion lacks a graph path or a policy citation, THEN
      the conclusion is an assertion.
    violation_behaviour: >
      Rejected. This is the claim the whole demonstration turns on, so it gets its own rule rather
      than relying on BR5.2's general form.
    source: AC2.3.4, FR3.4

  - id: BR5.6
    statement: >
      The governed harness makes three runs per invocation, each a distinct model call, and records
      each one.
    category: constraint
    applies_to: GovernedToolHarness
    trigger: A full run
    logic: >
      IF fewer than three governed runs are recorded, or two share a provider request identifier,
      THEN run-to-run identity of the governed answer cannot be compared.
    violation_behaviour: >
      The run fails. Three exists so identity can be compared; comparing is U8's, producing the three
      is this unit's.
    source: FR8.2, VC-2

  - id: BR5.7
    statement: >
      The reference block is derived from the claim set, never authored alongside it.
    category: constraint
    applies_to: GovernedAnswer.reference_block_entries
    trigger: Answer assembly
    logic: >
      IF the block is assembled from a second source, THEN the block and the claims can drift while
      both look correct.
    violation_behaviour: >
      Design-level. Same reasoning as the ground-truth manifest being emitted by the generator rather
      than recomputed: one source, or the agreement proves nothing.
    source: FR9.5, AC2.3.3

  - id: BR5.8
    statement: >
      The governed claim set is ordered by first appearance of its marker in the prose.
    category: constraint
    applies_to: GovernedAnswer.claim_set
    trigger: Answer assembly
    logic: >
      IF the ordering is not a total order over a unique key, THEN comparing two runs' claim sets
      requires sorting, and an unstable order looks like a difference.
    violation_behaviour: >
      Design-level, and the same reasoning as the project's compiled-query ordering rule: an
      intermittent ordering difference is worse than a consistent wrong answer because it passes in a
      small test and fails at scale.
    source: VC-2, project rule on total ordering

  - id: BR5.9
    statement: >
      A non-numeric claim - one produced by graph traversal, absence or policy lookup rather than by a
      metric - takes its graph path and policy citation from the traversal result, and its metric
      version and lineage identifier from the metric result record whose figure that claim explains.
      All four are still READ, none composed.
    category: constraint
    applies_to: GovernedClaim
    trigger: Claim construction for a non-numeric claim
    logic: >
      IF the claim came from the traversal rather than from a metric, THEN bind its graph path and
      policy citation from the traversal result and its metric version and lineage identifier from the
      metric record the claim is about. IF no metric record is in scope for that claim, THEN the claim
      is not emitted, per BR5.4.
    violation_behaviour: >
      Without this rule the design is unsatisfiable, which is what the review found: GraphPath,
      AbsenceFinding and PolicyCitation carry no metric_version and no lineage_identifier, while C16
      types all four as required and BR5.4 fails the run on any absent part. The root-cause claim of
      AC2.3.4 and BR5.5 is by construction a traversal claim, so as drafted every governed run failed
      at ASSEMBLING or else the unit composed the two missing parts and violated BR5.3. Note that
      upstream AC2.3.2 is looser - "as appropriate to the claim" - but C16 is frozen and stricter, so
      the four parts must come from somewhere real. The root-cause claim explains a metric figure, so
      that figure's record is the honest source for its version and lineage: it says which metric
      version and which lineage the causal statement was reached from.
    source: AC2.3.2, AC2.3.4, C16 GovernedClaim, review F4

  # ------------------------------------------------- BR6: properties binding both harnesses

  - id: BR6.1
    statement: >
      The two harnesses share no parent class, no module and no import edge between them.
    category: constraint
    applies_to: both harnesses
    trigger: The import-graph assertion
    logic: >
      IF either imports the other, or both inherit a shared harness base, THEN a change to the shared
      part changes both sides of an experiment whose whole value is that the sides differ in one
      controlled way.
    violation_behaviour: >
      Fails the structural scan. They share U2's client and U2's record store, and nothing else.
    source: US8.1, ADR-011, components.md U6 boundary

  - id: BR6.2
    statement: >
      The runner is the only permitted importer of the ungoverned harness. No governed, semantic,
      ontology, graph or verification module imports it.
    category: constraint
    applies_to: UngovernedQueryHarness
    trigger: The import-graph assertion
    logic: IF any module other than the runner imports it, THEN the confinement claim is false.
    violation_behaviour: Fails the structural scan.
    source: ADR-011, AC9.2.1

  - id: BR6.3
    statement: >
      Neither harness owns the run record's format; both append through U2's store.
    category: constraint
    applies_to: both harnesses
    trigger: Every append
    logic: >
      IF a harness writes the record's lines itself, THEN the format cannot be verified independently
      of the harness that wrote it.
    violation_behaviour: Design-level; ADR-007 assigns the format to U2.
    source: ADR-007, FR8.4

  - id: BR6.4
    statement: >
      Each harness's capability line is generated from its own enumerated tool descriptor set, and
      the two lines state the same model and temperature and different available definitions.
    category: constraint
    applies_to: HarnessCapabilityLine
    trigger: Rendering the two opening lines
    logic: >
      IF the lines are authored as prose rather than generated from the surfaces, THEN they can
      describe a surface that has changed underneath them.
    violation_behaviour: >
      For a reader who never opens the source, this pair of lines is the experiment. A line that
      misdescribes its own harness is worse than no line.
    source: AC8.1.5, AC8.1.3

  - id: BR6.5
    statement: >
      Model access fails closed and fails informatively: throttling and timeouts retry with backoff,
      and access-denied or model-not-enabled fail fast naming the model identifier and the region.
    category: policy
    applies_to: both harnesses
    trigger: A model call error
    logic: >
      IF the error class is retryable THEN retry with backoff within the recorded ceiling; IF it is
      fatal THEN fail fast with the model identifier and region in the message.
    violation_behaviour: >
      Already implemented in U2's client, which classifies the error and holds the retry ceiling.
      This unit neither reclassifies nor widens the catch.
    source: FR8.5, team rule on model access, AC4.3.1

  - id: BR6.6
    statement: >
      Neither harness substitutes a canned, stubbed or cached answer for a live call.
    category: policy
    applies_to: both harnesses
    trigger: Every model call
    logic: >
      IF a recorded or synthesised response is returned where a live call was claimed, THEN the whole
      contrast is theatre.
    violation_behaviour: >
      Forbidden outright. `OQ4` is resolved against a replay cache being inside this boundary, so no
      substitution path exists here at all and AC2.2.8 is void. A reader without credentials is told
      what is missing, which is AC4.3.1's message in U2.
    source: Q1, OQ4, project rule forbidding a cached response, AC4.3.1

  - id: BR6.7
    statement: >
      Every persisted numeric value is an integer count, an integer in minor units, or a decimal
      string. No float is written to a persisted file.
    category: constraint
    applies_to: values handed to the run record
    trigger: Appending an iteration
    logic: >
      IF a float reaches the persisted record, THEN byte-identical reruns depend on a float's text
      form.
    violation_behaviour: >
      Design-level. In-process value types keep their decimal; the boundary is the append.
    source: project rule on persisted floats, TC-7

  - id: BR6.8
    statement: >
      Identifiers this unit mints are derived deterministically from the run record identifier and
      the iteration ordinal, never from a clock, a random source or a fresh uuid4.
    category: constraint
    applies_to: UngovernedAnswer, GovernedAnswer, GovernedClaim
    trigger: Identifier construction
    logic: >
      IF an identifier is minted from a non-deterministic source, THEN reruns are not byte-identical.
    violation_behaviour: >
      Fails the determinism scan. Note the deliberate asymmetry with AC2.2.2: the *provider's*
      request identifier is the anti-replay evidence precisely because a locally minted uuid4 would
      satisfy a uniqueness check while one response was reused twenty times.
    source: TC-7, AC2.2.2, VC-2
```

## Rules summary

| Group | Binds | Rules | What the group is for |
|---|---|---|---|
| `BR1` | ungoverned | `BR1.1`–`BR1.4` | The impoverished tool surface, and that it is impoverished *structurally* |
| `BR2` | ungoverned | `BR2.1`–`BR2.11` | The run is a measurement, and cannot be tidied into a better-looking one |
| `BR3` | both | `BR3.1`–`BR3.3` | One question, one model, one temperature — so divergence means semantics |
| `BR4` | governed | `BR4.1`–`BR4.6` | Governance as a property of the tool surface rather than of prompting |
| `BR5` | governed | `BR5.1`–`BR5.9` | Provenance per claim, enforced before the answer escapes |
| `BR6` | both | `BR6.1`–`BR6.8` | Separation, determinism, and honest failure |

**Forty-one rules.** `BR2.3`, `BR2.5`, `BR2.6`, `BR2.8` and `BR6.6` each describe a change that would
make the output cleaner and the demonstration worthless. Six rules — `BR2.9`, `BR2.10`, `BR2.11`,
`BR4.5`, `BR4.6`, `BR5.9` — were added after review iteration 1 found the design unsatisfiable without
them; each says so in its own `source`.

A prohibition count was stated here in the first draft as "twenty-three", and the reviewer was right
that the figure was a floor presented as exact: the enumeration excluded `BR6.3` and `BR6.6`, whose
statements begin "Neither harness", while including rules with weaker negations. Rather than restate a
number whose criterion is arguable, the criterion is what is recorded: **a rule is prohibitive when its
`statement` field forbids an action rather than requiring one.** Anyone who wants the count can derive
it from the source-of-truth block with that criterion; it is not a figure anything depends on.

**One rule is enforced structurally. Three more were claimed to be and are not.** The reviewer tested
each against "what code would violate this, and does the structure prevent it":

- **`BR3.3` is genuinely structural** — verified. `ModelClient.invoke` has no model or temperature
  parameter, both are read off the single configuration, and `append_iteration` re-checks them against
  the header. Two temperatures are unrepresentable from one client.
- **`BR2.4` is absence of an affordance**, which is weaker. `W1` returns a collection and a caller can
  index it. Stated as absence-of-accessor rather than as a guarantee; the U5 analogue it cited is
  genuinely stronger, because `MetricResultRecord` has no bare-number accessor at all.
- **`BR4.1` is checked, not prevented.** Its own `violation_behaviour` says "Fails the structural
  check". Annotating `query: str` on a governed tool is perfectly representable. `BR4.5` and `BR4.6`
  are where the guarantee actually lives.
- **`BR6.3` is checked, not prevented.** Nothing stops a harness opening a file and writing lines;
  `RunRecordStore` living in U2 does not prevent it.

Overstating enforcement is how a check later gets dropped as redundant, so the correction is recorded
rather than quietly applied.

## Sources

- `<record>/inception/user-stories/stories.md` — `AC2.2.1`–`AC2.2.8`, `AC2.3.1`–`AC2.3.4`,
  `AC3.5.1`–`AC3.5.5`, `AC4.3.1`–`AC4.3.4`,
  `AC8.1.1`–`AC8.1.5`, `AC8.2.1`–`AC8.2.3`, `AC9.2.1`–`AC9.2.4`.
- `<record>/inception/requirements-analysis/requirements.md` — `FR3.3`, `FR3.4`, `FR7.1`–`FR7.5`,
  `FR8.2`–`FR8.5`, `FR8.8`, `FR9.5`.
- `<record>/inception/domain-design/components.md` — the two component declarations and their stated
  behaviour; `<record>/inception/domain-design/decisions.md` — `ADR-007`, `ADR-011`.
- `<record>/inception/contract-design/contract-summary.md` — `C12`, `C13` (and its recorded refusal
  to scope `AC9.2.3`), `C16`.
- `<record>/ideation/feasibility/constraint-register.md` — `TC-5`, `TC-7`, `TC-8`, `TC-9`, `OC-1`,
  `VC-2`, `VC-5`, `VC-6`, `VC-7`.
- `aidlc/spaces/default/memory/team.md` and `project.md` — the rules on model access failing closed,
  the forbidden cached response, persisted floats, total ordering, and owned randomness.
- `./functional-design-questions.md` — `Q1` through `Q4`, confirmed.
- **Read from the built source**: `meaninggate/foundations/model_client.py` (error classification,
  retry ceiling, `MissingProviderRequestIdentifier`), `meaninggate/foundations/run_record.py`
  (`OutcomeKind`, `DuplicateProviderRequestIdentifier`, the append-only store),
  `meaninggate/synthetic_data/warehouse.py` (`open_confined_connection` versus
  `open_governed_connection`).

## Assumptions & Open Questions

- **`BR2.6`'s "exactly one or none" is stricter than any criterion requires**, and it is a judgement
  call. A looser rule — take the first figure stated — would extract more rates and produce a fuller
  histogram. It is rejected because "first" is an arbitrary tie-break that correlates with nothing,
  and any tie-break that correlates with the governed answer manufactures the finding. If the live
  runs turn out to yield many multi-figure answers, this becomes a real cost and should be revisited
  with the measured rate in hand rather than pre-emptively.
- **`BR4.4` asserts the constraint text exists, not that the model obeyed it.** Obedience is
  measured by `BR5.1` and `BR5.2` over the output, which is the only checkable form. Stated so nobody
  reads `BR4.4` as a guarantee.
- **`BR6.5` describes U2's behaviour rather than adding to it.** It is restated here because this
  unit is where those errors actually occur, and because a future author of this unit would otherwise
  reasonably wrap the call in its own handler.
- **The count of governed runs is three (`BR5.6`) and of ungoverned twenty (`BR2.1`), summing to
  `FR9.3`'s fixed 23-call default — and that sum is true only because of `BR2.9`.** In the first draft
  it was false: this design gives each iteration a multi-round-trip agent loop, so twenty loops make
  well over twenty provider calls. `BR2.9` resolves it by counting an iteration as one loop, which is
  what `C6`'s "one **logical** model call" licenses. The consequence, accepted deliberately at `Q-F1`:
  **the number of provider round trips is not recoverable from the record.** Token usage is summed so
  the cost is right, and the final round trip's provider request identifier is the one recorded, so
  `AC2.2.2`'s distinct-identifier invariant still holds — but a reader cannot tell from the record
  whether iteration 7 took two round trips or six. Adding a round-trip count would have meant amending
  frozen `C6` and already-built U2 code, and that trade was made in favour of leaving both alone.
- **`BR2.11` obliges U2 to gain a module it does not have.** The one extraction function has to live
  somewhere both this unit and the verification unit can reach, and U2 is the only such place that does
  not breach `AC9.2.1`. This is an addition to another unit rather than a change to a frozen contract,
  but it is still work this unit's design creates elsewhere, and it is named here so it is not
  discovered during code generation.
- **`BR5.9` resolves `AC2.3.2` against `C16` in favour of `C16`.** Upstream `AC2.3.2` asks for "a
  metric version, a graph path, a policy citation, **or** a lineage identifier as appropriate to the
  claim"; frozen `C16` types all four as required. Following `C16` is the stricter and safer reading,
  and `BR5.9` says where a traversal-only claim's other two parts come from. If that binding is
  thought to overstate what the traversal knows, the alternative is to relax `C16` — which is a
  contract change and not this unit's to make.
