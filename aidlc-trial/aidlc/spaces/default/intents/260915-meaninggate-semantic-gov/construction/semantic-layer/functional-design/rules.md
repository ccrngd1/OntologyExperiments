# Business Rules — unit `semantic-layer`

Thirty-four rules in four groups: the definition registry (`BR1.x`, 8), compilation
(`BR2.x`, 11), execution and the result record (`BR3.x`, 10), and the governed tool surface
(`BR4.x`, 5).

**Seven of these rules were established by executing this project's own code**, not by
reading its documents: `BR1.5`, `BR2.2`, `BR2.4`, `BR2.5`, `BR2.6`, `BR3.2` and `BR3.7`.
Four of the seven contradict what a reasonable author would write first, and three of those
four would produce a metric layer that computes a confident wrong number:

- One of the six definitions **cannot be computed from the warehouse at all** (`BR1.5`).
- A `NOT IN` exclusion over the warehouse's most important coded column silently drops
  **97% of the eligible population**, because the column is null on most rows (`BR2.4`).
- `ADJ_TYP_CD = 'D'` means **denied**, not duplicate; the duplicate marker is a reason code
  (`BR2.5`).
- The **line's own** claim-status code is absent from the warehouse — only the claim's is
  there — so line-level denial has to be recovered from the reason code (`BR2.6`).

```yaml
rules:

  # --- BR1.x - the definition registry -------------------------------------

  - id: BR1.1
    statement: >
      Every eligibility rule on the governed path exists exactly ONCE, as data in a metric
      definition, and is never additionally implemented as a filter in code.
    category: constraint
    applies_to: MetricDefinitionRegistry
    trigger: any eligibility decision on the governed path
    logic: >
      IF a row must be included in or excluded from a metric population THEN the deciding
      predicate is declared in that metric's definition and executed by the compiler, and
      no equivalent predicate exists elsewhere in the package.
    violation_behaviour: >
      Two divergent versions of one exclusion would let the plus-or-minus-1-point band
      quietly absorb the difference, which is the failure the band's narrowing exists to
      close. Checkable by scanning for eligibility predicates outside a definition.
    source: FR3.5, AC7.1.15, team.md Code Style

  - id: BR1.2
    statement: >
      No semantic literal appears in a computation. Every code cited by a numerator rule or
      an exclusion resolves through a NamedValueSet carrying its intent.
    category: constraint
    applies_to: MetricDefinition, NamedValueSet
    trigger: authoring or evaluating a definition
    logic: >
      IF a definition references a reason code, status code, group code or adjustment type
      THEN it references a named value set, never an inline code string.
    violation_behaviour: >
      A literal in a computation is precisely what this project's thesis says destroys
      meaning. The spike did this partly; finishing it is the point of the registry.
    source: TC-8, team.md Code Style, AC7.1.1

  - id: BR1.3
    statement: >
      Each definition carries SEVEN descriptive fields as data - grain, numerator,
      exclusions, time anchor, owner, version, confusable neighbours - and they are readable
      by a caller without reading code.
    category: constraint
    applies_to: MetricDefinition
    trigger: inspecting the registry
    logic: >
      IF a definition is served THEN all seven fields are populated, and the descriptor the
      governed tool surface exposes carries all seven.
    violation_behaviour: >
      Without confusable_neighbours in particular, the governed model cannot choose between
      two plausible definitions on stated grounds, and the semantic layer is just a query
      builder.
    source: FR3.1, AC7.1.1

  - id: BR1.4
    statement: >
      Where two definitions share an eligible population, the sharing is recorded on BOTH
      definitions and carried onto every result record.
    category: constraint
    applies_to: MetricDefinition, MetricResultRecord
    trigger: resolving a definition or assembling a record
    logic: >
      IF two definitions draw on the same eligible population THEN each names the other in
      shared_denominator_with, and each result record repeats that list.
    violation_behaviour: >
      Implied sharing is sharing that a reader has to reconstruct from the order of the
      code. Measured: first_pass_line_denial_rate and authorization_defect_slice share a
      denominator of 36,087 at the 20,000-claim world.
    source: AC7.1.13, team.md Code Style

  - id: BR1.5
    statement: >
      Every definition declares WHERE its population comes from, and exactly one declares
      the semantic graph rather than the warehouse.
    category: constraint
    applies_to: MetricDefinition, DefinitionPopulationSource
    trigger: compiling any definition
    logic: >
      IF the definition is naive_header_with_front_end_rejections THEN its population source
      is the semantic graph, ELSE it is the warehouse.
    violation_behaviour: >
      ESTABLISHED BY EXECUTION, and it is not a preference. A front-end rejection was never
      adjudicated and has no service lines, so the warehouse holds no row for it: measured
      at seed 7 over 500 claims, 485 distinct claim identifiers against a true population of
      500. Definition 1's denominator is every submitted claim, so the warehouse cannot
      supply it, and the warehouse is fixed at ONE table by AC6.1.1 so a second table is not
      available. The graph materialises all 500 claims including the 15 rejections and
      yields 125/500, matching the independent oracle exactly. A compiler that silently used
      the warehouse would return 110/485 - a plausible 22.7% where the truth is 25.0% - and
      every other criterion would still pass.
    source: AC7.1.3, AC6.1.1, C3, C9, measured 2026-09-25

  - id: BR1.6
    statement: >
      The registry serves definitions by name AND version, and refuses a version it does not
      hold rather than serving the nearest one.
    category: validation
    applies_to: MetricDefinitionRegistry
    trigger: resolving a typed request
    logic: >
      IF the requested (name, version) pair is absent THEN the request is refused with both
      values named, and no query is compiled.
    violation_behaviour: >
      Serving a different version than asked for makes metric_version on the result record a
      lie, and metric_version is one of the four provenance parts.
    source: FR3.1, VC-6, AC2.3.2

  - id: BR1.7
    statement: >
      The six denial-rate definition names are IDENTICAL to the generator's own
      DEFINITION_NAMES, and the agreement is asserted rather than assumed.
    category: constraint
    applies_to: MetricDefinitionRegistry
    trigger: loading the registry
    logic: >
      IF the registry loads THEN the set of its six denial-rate names equals
      synthetic-data's DEFINITION_NAMES set.
    violation_behaviour: >
      The ground-truth manifest keys its recorded figures by those strings. A second
      spelling means the exact diff has nothing to match against and would report a missing
      definition rather than a wrong number - or, worse, a mapping table would be introduced
      and the diff would compare the wrong pair.
    source: AC7.1.3-AC7.1.8, VC-1, C4

  - id: BR1.8
    statement: >
      The registry constructs no query text of any kind.
    category: constraint
    applies_to: MetricDefinitionRegistry
    trigger: any registry operation
    logic: >
      IF the registry is asked for a definition THEN it returns data; query construction is
      the compiler's and nobody else's.
    violation_behaviour: >
      The registry has the highest change rate in the package because definitions are edited
      while the demonstration is tuned. Query construction in a frequently edited module is
      where an interpolation would eventually appear.
    source: components.md, FR3.3

  # --- BR2.x - compilation -------------------------------------------------

  - id: BR2.1
    statement: >
      Compiling the same typed request twice produces IDENTICAL query text and an identical
      parameter sequence.
    category: constraint
    applies_to: MetricQueryCompiler
    trigger: compiling a request
    logic: >
      IF a request is compiled twice THEN both compilations are byte-identical, including
      predicate order and whitespace.
    violation_behaviour: >
      Non-determinism here would make the governed answer's reproducibility depend on
      dictionary iteration order. Asserted in tests rather than described.
    source: FR3.2, AC7.1.2, NFR3

  - id: BR2.2
    statement: >
      The compiler ACTS on the definition's grain field: claim_header compiles to a
      distinct-claim aggregation, service_line to a row aggregation.
    category: calculation
    applies_to: MetricQueryCompiler
    trigger: compiling any definition
    logic: >
      IF grain is claim_header THEN the aggregation counts DISTINCT claim identifiers, ELSE
      it counts rows.
    violation_behaviour: >
      ESTABLISHED BY EXECUTION. Header facts are stored on every line row - DNL_FLG and
      CLP02_CD are both header grain in a line-grain table - so a row count over a
      header-grain definition multiplies the answer by the average line count. Measured at
      seed 7: the correct header aggregation gives 110/485; a row count over the same
      predicate gives a number with no domain meaning at all. A line-grain-only compiler
      would satisfy every other criterion here and simply get two of the six numbers wrong.
    source: AC7.1.14, C3 column grains, measured 2026-09-25

  - id: BR2.3
    statement: >
      Every value is BOUND as a parameter. No value is interpolated into query text by
      f-string, format, percent or concatenation.
    category: constraint
    applies_to: MetricQueryCompiler
    trigger: constructing query text
    logic: >
      IF a query needs a value THEN a placeholder goes in the text and the value goes in the
      parameter sequence.
    violation_behaviour: >
      Checkable: no element of parameter_sequence may appear anywhere in the query text. If
      one does, it was interpolated and the guarantee is void.
    source: AC9.2.4, TC-8, team.md Code Style

  - id: BR2.4
    statement: >
      EVERY exclusion predicate is null-safe. A three-valued comparison against a nullable
      column is written so that a null row is included rather than silently dropped.
    category: constraint
    applies_to: MetricQueryCompiler
    trigger: compiling any exclusion
    logic: >
      IF an exclusion tests a nullable column THEN the predicate explicitly admits the null
      case, rather than relying on a bare inequality or NOT IN.
    violation_behaviour: >
      ESTABLISHED BY EXECUTION, and it is the most dangerous rule in this unit because the
      failure is silent and looks like a plausible answer. Measured at seed 7 over 500
      claims: ADJ_TYP_CD is null on 800 of 1,024 rows, so
      `WHERE ADJ_TYP_CD NOT IN ('R','D')` returned 26 rows where the null-safe form returned
      826 - a 97% loss of the eligible population. A rate computed over 26 rows is not
      obviously wrong on inspection; it is just wrong.
    source: measured 2026-09-25, project.md Code Style (SQL division rule, same class)

  - id: BR2.5
    statement: >
      A reversal is identified by the adjustment type code; a DUPLICATE is identified by its
      reason code. The adjustment type code's `D` value means DENIED, not duplicate.
    category: constraint
    applies_to: MetricDefinition, MetricQueryCompiler
    trigger: compiling an exclusion for reversals or duplicates
    logic: >
      IF excluding reversals THEN the predicate tests adjustment type code for `R`. IF
      excluding duplicates THEN the predicate tests the adjustment reason code for the
      duplicate code, NOT the adjustment type code.
    violation_behaviour: >
      ESTABLISHED BY EXECUTION against the generator's own value mapping: `P` is patient
      responsibility, `D` is a denied line, `R` is a reversal, null otherwise. The column
      register records that `D` and `P` are one character apart and mean opposite things
      about who owes the money, and this is the column that most misleads the ungoverned
      path. Reading `D` as duplicate excludes every denied line from the population - which
      drives the numerator to zero while leaving a plausible denominator. Measured: at seed
      7 the mistaken form returned numerator 0 for definitions 5 and 6.
    source: measured 2026-09-25, column_register.py, team.md Code Style

  - id: BR2.6
    statement: >
      Line-level denial is recovered from the adjustment reason code, because the LINE's own
      claim-status code is not in the warehouse.
    category: constraint
    applies_to: MetricQueryCompiler
    trigger: compiling a line-grain numerator
    logic: >
      IF a line-grain definition needs to know whether a line was denied THEN it tests the
      reason code against the denial value set, NOT the status code column, which carries
      the CLAIM's status.
    violation_behaviour: >
      ESTABLISHED BY EXECUTION. The warehouse row carries the CLAIM's status code, so
      `CLP02_CD = '4'` is true for every line of a denied claim. Measured at seed 7 over 500
      claims: adding that column to definition 3's numerator inflated it from the correct 191
      to 403, and the bare column matches 248 rows while only 165 lines are denied at line
      level. (An earlier draft of this rule attributed the 403 figure to the bare column
      rather than to the compound numerator it actually came from. Both numbers are real and
      both show the overcounting; the attribution was wrong, and a reviewer caught it by
      re-measuring rather than by reading.) The recovery is sound because, verified over the
      same world, no line is denied without carrying a denial reason code and no line
      carries a denial reason code without being denied - zero counterexamples in both
      directions. That equivalence is a property of the generator and is asserted, not
      assumed.
    source: measured 2026-09-25, C3 column grains

  - id: BR2.7
    statement: >
      Query text is constructed in exactly two places in the codebase, and only one of them
      is on the governed path.
    category: constraint
    applies_to: MetricQueryCompiler
    trigger: any query construction
    logic: >
      IF query text is built THEN the builder is this compiler or the ungoverned harness; no
      governed, semantic, ontology, graph or verification module reaches the ungoverned
      harness.
    violation_behaviour: >
      The governed path's guarantee is worthless if a governed module can build a query.
      Checkable by an import-graph closure and an allowlisted scan of cursor call sites.
    source: FR3.3, AC9.2.1, AC9.2.2, team.md Code Style

  - id: BR2.8
    statement: >
      The SQL-construction scan is never applied to graph query text.
    category: constraint
    applies_to: MetricQueryCompiler
    trigger: running the confinement scan
    logic: >
      IF the scan runs THEN it locates database-cursor execute call sites and compares their
      modules against a recorded allowlist; it does not keyword-match on SELECT.
    violation_behaviour: >
      A keyword grep would flag every graph query in the ontology unit - the very module the
      constraint exists to protect - because graph queries contain the literal SELECT too.
      A textual scan is also defeated by fragment assembly.
    source: AC9.2.2

  - id: BR2.9
    statement: >
      The compiler emits an explicit ORDER BY on EVERY compiled query, unconditionally, and
      its key set is a UNIQUE key of the result - a total ordering, not merely some
      ordering.
    category: constraint
    applies_to: MetricQueryCompiler
    trigger: compiling any query
    logic: >
      IF a query is compiled THEN it carries an explicit ORDER BY. IF its grouping key is
      not unique THEN the grain identifier is appended as a tiebreaker, because an ordering
      on a non-unique key leaves ties unordered.
    violation_behaviour: >
      CORRECTED after an adversarial review. An earlier draft of this rule scoped the
      obligation to queries returning more than one row, and reasoned that the practice was
      satisfied vacuously because every metric query is a scalar aggregate. That was wrong
      on the authority: contract-summary.md's mandatory_ordering block states the rule
      UNCONDITIONALLY and names the enforcement as "the compiler emits ORDER BY
      unconditionally", and project.md states it with no qualifier either. The conditional
      form would have let Code Generation build a compiler that never emits the clause -
      satisfying the rule as written while violating the contract - and the first grouped
      metric added later would inherit the instability silently. Measured on this project's
      engine at this project's scale: GROUP BY without ORDER BY produced 21, then 22, then
      24 distinct row orderings across three separate 30-run measurements, and a small
      4-row case produced only 2 in 30, so the instability passes in a small test and fails
      at scale.
    source: project.md Code Style, contract-summary.md mandatory_ordering, NFR2.2

  - id: BR2.13
    statement: >
      The ordering check carries a NEGATIVE CONTROL: a compiled query stripped of its
      ORDER BY is asserted to be detected.
    category: constraint
    applies_to: MetricQueryCompiler
    trigger: checking the ordering rule
    logic: >
      IF the ordering scan runs THEN a fixture lacking the clause is asserted to fail it.
    violation_behaviour: >
      The affirmed every-gate-gets-a-negative-control rule, and the contract names this
      control explicitly. Without it the scan passes against a matcher that finds nothing -
      the exact failure this project has already hit twice on source-text scans.
    source: contract-summary.md mandatory_ordering enforcement, team.md Testing Posture

  - id: BR2.10
    statement: >
      No model-supplied text reaches query construction, and no governed signature admits
      any.
    category: constraint
    applies_to: MetricQueryCompiler, GovernedTools
    trigger: any governed call
    logic: >
      IF a governed parameter is resolved THEN its type is an enumeration, a literal, a date,
      or a composite of those, and never a bare string.
    violation_behaviour: >
      This is the mechanised form of the governance claim. Checkable by resolving the type
      annotations of every public governed callable.
    source: TC-8, AC9.2.3, AC8.2.1

  # --- BR3.x - execution and the result record -----------------------------

  - id: BR3.1
    statement: >
      The executor constructs no query text. It receives text and a parameter sequence and
      passes both to the engine.
    category: constraint
    applies_to: MetricQueryExecutor
    trigger: executing a compiled query
    logic: >
      IF the executor runs a query THEN the text came from the compiler unchanged.
    violation_behaviour: >
      This is why the executor is the only governed module that imports the database driver
      while holding no SQL - a separation the confinement scan depends on.
    source: components.md, FR3.3, AC9.2.2

  - id: BR3.2
    statement: >
      Every rate is divided in the host language, never in the query. The query returns
      integer counts only.
    category: calculation
    applies_to: MetricQueryExecutor
    trigger: computing a ratio metric
    logic: >
      IF a rate is needed THEN the query returns numerator and denominator as integers and
      the division happens outside it.
    violation_behaviour: >
      ESTABLISHED BY EXECUTION on this project's engine: it does not raise on division by
      zero - it returns infinity, and zero over zero returns not-a-number - so a rate
      computed in the query over an empty population yields a value that formats as text and
      survives arithmetic. Keeping the division outside is what lets the record return an
      explicit undefined instead of a number.
    source: project.md Code Style, AC7.1.11

  - id: BR3.3
    statement: >
      An empty eligible population produces an explicit undefined, never a zero.
    category: constraint
    applies_to: MetricResultRecord
    trigger: assembling a record whose denominator is zero
    logic: >
      IF the denominator is zero THEN unrounded_value is null and undefined_reason is set;
      numerator and denominator are still carried.
    violation_behaviour: >
      A formatted zero over an empty population is the exact condition a governed denial-rate
      layer exists to surface, dressed up as a publishable number. The spike returns 0.0
      here; this unit must not inherit that.
    source: AC7.1.11, team.md Code Style, FR3.4

  - id: BR3.4
    statement: >
      Undefinedness is ORTHOGONAL to which quantity group the record selects. An undefined
      result is not a malformed one.
    category: constraint
    applies_to: MetricResultRecord
    trigger: validating a record
    logic: >
      IF result_kind selects a group THEN the other group's fields are null; and
      INDEPENDENTLY, the selected group's own value may be null with undefined_reason set.
    violation_behaviour: >
      Conflating the two would make a dollars-at-risk metric over an empty population
      "malformed" in exactly the case the never-a-zero rule exists to surface.
    source: C11, AC7.1.11

  - id: BR3.5
    statement: >
      Every record carries all four provenance parts - metric version, graph path, policy
      citation, lineage identifier - including a record whose value is undefined.
    category: constraint
    applies_to: MetricResultRecord
    trigger: assembling any record
    logic: >
      IF a record is produced THEN all four fields are populated.
    violation_behaviour: >
      Satisfying the four-part provenance structurally rather than per call site is what
      makes it impossible for a caller to state a figure it cannot cite. An undefined result
      is still a governed claim.
    source: VC-6, FR3.4, AC7.1.10, AC2.3.2

  - id: BR3.6
    statement: >
      The record carries the UNROUNDED value. Rounding happens at presentation only.
    category: constraint
    applies_to: MetricResultRecord
    trigger: assembling a ratio record
    logic: >
      IF a ratio is defined THEN the record carries the exact quotient; no layer below
      presentation rounds it.
    violation_behaviour: >
      The exact diff against the manifest compares the unrounded value with no tolerance, so
      rounding early leaves nothing to diff.
    source: ADR-012, AC7.1.3-AC7.1.8, C11

  - id: BR3.7
    statement: >
      The governed result is identical across repeated executions in one process AND across
      a fresh process.
    category: constraint
    applies_to: MetricQueryExecutor
    trigger: executing the same request twice
    logic: >
      IF the same request is executed twice over the same world THEN both records agree on
      every field except any identifier deliberately derived from the attempt.
    violation_behaviour: >
      Comparing an expression against itself in one process is a tautology, so the
      cross-process comparison is the one that carries the claim. This is the default
      suite's home for the run-to-run identity criterion, and it needs no model access.
    source: VC-2, AC3.2.4, AC3.2.7, project.md Testing Posture

  - id: BR3.8
    statement: >
      Warehouse and graph errors surface at the boundary with their cause, and are never
      reported as an empty population.
    category: constraint
    applies_to: MetricQueryExecutor
    trigger: an engine or graph failure
    logic: >
      IF the engine raises THEN the failure propagates with the metric name and the failing
      source named; it is never converted into a zero denominator.
    violation_behaviour: >
      An engine failure rendered as an undefined result would be indistinguishable from an
      honest empty population - the one case the undefined is reserved for.
    source: phases/construction.md Error Handling, BR3.3

  - id: BR3.9
    statement: >
      No module in this unit constructs a model client, imports a model SDK, or opens a
      network connection.
    category: constraint
    applies_to: MetricDefinitionRegistry, MetricQueryCompiler, MetricQueryExecutor
    trigger: importing or running anything on this unit's path
    logic: >
      IF this unit's import closure is taken THEN it contains no model SDK, credential path
      or network module, and no code path constructs a model client.
    violation_behaviour: >
      The six-rate comparison is the only part of the demo that needs no credentials, and it
      runs entirely through this unit. A model client constructed anywhere on this path would
      make the credential-free claim false, and the criterion is asserted under a guard that
      raises on any attempt to construct one - so the failure would be loud but the promise
      would already be broken.
    source: AC1.1.5, NFR8, LC-2

  - id: BR3.10
    statement: >
      A multi-metric result set is returned in DESCENDING order of value, and the ordering is
      a postcondition of the set rather than a property of how a caller happens to print it.
    category: constraint
    applies_to: MetricQueryExecutor
    trigger: returning more than one metric result together
    logic: >
      IF a set of metric results is returned THEN it is ordered by unrounded value,
      descending; an undefined result sorts last rather than as a zero; and the ordering is
      computed from the records rather than assumed from the order the definitions were
      declared in.
    violation_behaviour: >
      AC7.1.9 requires the descending order to match the reference implementation's and the
      spread ratio to fall inside its band, ASSERTED SEPARATELY from the individual values.
      Leaving the ordering to workflow prose means a developer infers the sort contract
      rather than reading it, and an ordering that silently follows declaration order would
      satisfy every other criterion while the ordering criterion passed by coincidence.
      Sorting an undefined result as a zero would place it below every real rate and make an
      empty population look like the best-performing definition.
    source: AC7.1.9, AC1.1.3, BR3.3

  # --- BR4.x - the governed tool surface -----------------------------------

  - id: BR4.1
    statement: >
      The governed tool surface exposes exactly two operations: enumerate the metrics, and
      compute one named metric.
    category: constraint
    applies_to: GovernedTools
    trigger: exposing tools to the governed model
    logic: >
      IF the governed model acts THEN it either lists metric descriptors or requests one
      metric by enumerated name.
    violation_behaviour: >
      A third, more general operation is where a free-text parameter would eventually
      appear.
    source: C12, AC8.2.1

  - id: BR4.2
    statement: >
      Every parameter of every governed operation is an enumerated type, a literal, a date,
      or a composite of those. NO parameter is a bare string.
    category: constraint
    applies_to: GovernedTools
    trigger: resolving a governed signature
    logic: >
      IF a governed parameter's annotation resolves THEN it is not a bare string type.
    violation_behaviour: >
      This is the single highest-leverage check in the project, because it mechanises the
      no-model-authored-SQL constraint that is otherwise a code-review claim.
    source: AC9.2.3, TC-8, C12

  - id: BR4.3
    statement: >
      The metric descriptor the model is given carries all seven descriptive fields plus the
      return kind.
    category: constraint
    applies_to: GovernedTools
    trigger: enumerating metrics
    logic: >
      IF a descriptor is served THEN it carries grain, numerator description, exclusions,
      time anchor, owner, version, confusable neighbours, and whether it returns a ratio or
      money.
    violation_behaviour: >
      Without confusable_neighbours the model cannot distinguish two defensible definitions,
      which is the capability the demonstration turns on.
    source: FR3.1, C12, AC7.1.1

  - id: BR4.4
    statement: >
      The seven metric names are a CLOSED enumeration, and the dollars-at-risk metric is one
      of them.
    category: constraint
    applies_to: GovernedTools
    trigger: loading the tool surface
    logic: >
      IF the enumeration is inspected THEN it has exactly seven members: the six denial-rate
      definitions and dollars_at_risk.
    violation_behaviour: >
      With the enumeration as the only way the governed model can name a metric, a
      six-member enumeration would make the governed path structurally unable to produce the
      dollar figure the contrast table requires.
    source: C12, FR3.1, FR9.4

  - id: BR4.5
    statement: >
      No governed module imports the ungoverned harness, transitively.
    category: constraint
    applies_to: GovernedTools, MetricQueryCompiler, MetricQueryExecutor
    trigger: closing the import graph
    logic: >
      IF the import closure of any governed, semantic, ontology, graph or verification module
      is taken THEN it does not contain the ungoverned harness.
    violation_behaviour: >
      One level of checking is trivially defeated by a helper that imports it, so the closure
      is transitive.
    source: AC9.2.1, FR7.2
```

## Rules summary

| ID | Category | Statement | Source |
|---|---|---|---|
| BR1.1 | constraint | Each eligibility rule exists once, as definition data | FR3.5, AC7.1.15 |
| BR1.2 | constraint | No semantic literal in a computation | TC-8, AC7.1.1 |
| BR1.3 | constraint | Seven descriptive fields per definition | FR3.1, AC7.1.1 |
| BR1.4 | constraint | Shared denominators recorded on both definitions | AC7.1.13 |
| BR1.5 | constraint | Each definition declares its population source; one uses the graph | AC7.1.3, AC6.1.1 |
| BR1.6 | validation | Resolve by name AND version; refuse an absent version | FR3.1, VC-6 |
| BR1.7 | constraint | Definition names identical to the generator's | VC-1, C4 |
| BR1.8 | constraint | The registry builds no query text | FR3.3 |
| BR2.1 | constraint | Identical text on repeated compilation | FR3.2, AC7.1.2 |
| BR2.2 | calculation | Grain selects the aggregation | AC7.1.14 |
| BR2.3 | constraint | Values bound, never interpolated | AC9.2.4 |
| BR2.4 | constraint | Every exclusion is null-safe | measured |
| BR2.5 | constraint | Reversal by type code; duplicate by reason code | measured |
| BR2.6 | constraint | Line denial from the reason code, not the status column | measured |
| BR2.7 | constraint | Query text in exactly two places | FR3.3, AC9.2.1 |
| BR2.8 | constraint | The SQL scan never applies to graph queries | AC9.2.2 |
| BR2.9 | constraint | Explicit ORDER BY on EVERY compiled query, with a total ordering | project.md, contract mandatory_ordering |
| BR2.10 | constraint | No model-supplied text reaches compilation | TC-8, AC9.2.3 |
| BR2.13 | constraint | The ordering check has a negative control | contract enforcement |
| BR3.1 | constraint | The executor builds no query text | FR3.3 |
| BR3.2 | calculation | Counts in the query; division in the host language | project.md |
| BR3.3 | constraint | Empty population yields an explicit undefined | AC7.1.11 |
| BR3.4 | constraint | Undefinedness is orthogonal to group selection | C11 |
| BR3.5 | constraint | Four provenance parts on every record | VC-6, AC7.1.10 |
| BR3.6 | constraint | The record carries the unrounded value | ADR-012 |
| BR3.7 | constraint | Identical across runs and across processes | VC-2, AC3.2.4 |
| BR3.8 | constraint | Engine errors surface, never as an empty population | construction.md |
| BR3.9 | constraint | No model client, SDK or network access on this unit's path | AC1.1.5, NFR8 |
| BR3.10 | constraint | A multi-metric result set is ordered descending by value | AC7.1.9, AC1.1.3 |
| BR4.1 | constraint | Exactly two governed operations | C12, AC8.2.1 |
| BR4.2 | constraint | No governed parameter is a bare string | AC9.2.3, TC-8 |
| BR4.3 | constraint | Descriptors carry seven fields plus the return kind | FR3.1, C12 |
| BR4.4 | constraint | Seven closed metric names, including dollars-at-risk | C12, FR9.4 |
| BR4.5 | constraint | No governed module reaches the ungoverned harness | AC9.2.1 |

## Sources

- `<record>/inception/user-stories/stories.md` — the 49 criteria this unit carries.
- `<record>/inception/units-generation/unit-of-work.md` — the `U5` definition and its
  implementation notes.
- `<record>/inception/domain-design/components.md` — the three components' declared
  behaviour and responsibilities.
- `<record>/inception/contract-design/contract-summary.md` — `C3`, `C9`, `C11`, `C12`.
- `aidlc/spaces/default/memory/team.md` and `project.md` — the affirmed Code Style rules on
  single-implementation eligibility, no semantic literals, never-a-zero, parameter binding,
  the explicit-ordering rule, and division outside the query.
- **Executed in this project's venv on 2026-09-25**: `synthetic_data.eligibility`,
  `warehouse`, `column_register`, `ontology.materialise`, and `duckdb` over the generated
  table at seeds 7, 11 and 3 (500, 2,000 and 20,000 claims). All six definitions reproduced
  the independent oracle exactly at all three sizes. `BR1.5`, `BR2.2`, `BR2.4`, `BR2.5`,
  `BR2.6`, `BR3.2` and `BR3.7` rest on those runs.

## Assumptions & Open Questions

- **`BR2.9` was corrected after review and now matches the contract exactly.** The earlier
  draft scoped the ordering obligation to multi-row queries and called the practice
  satisfied vacuously. `contract-summary.md`'s `mandatory_ordering` block and `project.md`
  both state it unconditionally, and the contract names the enforcement as "the compiler
  emits ORDER BY unconditionally" plus a test that the key set is unique and a negative
  control. `BR2.13` carries that control. Nothing about the single-row shape of today's
  metrics licenses the weaker form.
- **`BR2.6`'s recovery depends on a property of the generator**, not of X12: that a denied
  line always carries a denial reason code and vice versa. Verified with zero
  counterexamples at seed 7, but it is the generator's invariant and it belongs in an
  assertion rather than in a comment. If the generator's parameters change, this is the rule
  that breaks first and it will break quietly.
- **`BR1.5` is a design decision this stage made, not one it inherited.** No upstream
  artifact anticipated that definition 1 is uncomputable from the warehouse. The alternative
  — amending `C3` to add a claim-header table — is a redo jump against a frozen contract and
  would change the ungoverned harness's trap, which `VC-7` depends on. Recorded so the
  decision is visible rather than discovered later in code.
- **`dollars_at_risk` has no worked expected value** in any criterion, unlike the six rates.
  Its rules are specified; its verification target is not.
