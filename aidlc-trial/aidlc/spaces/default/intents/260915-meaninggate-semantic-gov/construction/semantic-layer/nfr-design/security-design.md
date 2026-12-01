# Security and Quality Design — unit `semantic-layer`

Eight design decisions, `D1` through `D8`, discharging the 32 sub-requirements in
`../nfr-requirements/security-requirements.md`.

**The organising idea: every property this unit must hold is made structural rather than
remembered.** Three of the four warehouse facts established by execution would produce a
plausible wrong number rather than an error, and none of them is visible on inspection. A
convention that has to be re-applied by whoever writes the seventh metric definition is not
a mitigation; a compiler that cannot emit the wrong predicate is.

`../nfr-requirements/compiler-semantics-verification.py` **exits 0** with 18 checks across
seven property groups, and it is the evidence behind `D2`, `D3`, `D4` and `D6`.

## D1 — The registry holds data; only the compiler builds text

**Decision.** `MetricDefinitionRegistry` returns definition records and has no method that
emits a string of query text. `MetricQueryCompiler` is the only module that constructs SQL
on the governed path. `MetricQueryExecutor` receives text plus a parameter sequence and
passes both to the engine without touching either.

**Why.** The registry has the highest change rate in the package, because definitions are
edited while the demonstration is tuned. Query construction inside a frequently edited
module is where an interpolation eventually appears. Splitting them means the confinement
scan has a small, stable target: exactly one module on this path may contain SQL
construction, and the executor — the only governed module that imports the database driver
— provably holds none.

**Discharges.** `NFR3.4`, and the structural half of `NFR12.2`.

**How it fails if wrong.** A registry that formatted a predicate fragment would put SQL in
the module most likely to be edited by someone tuning a rate, and the scan would have to
allowlist it permanently.

## D2 — Predicates are emitted from a null-safe combinator, never hand-written

**Decision.** The compiler builds each exclusion through a small set of predicate
constructors that emit the null-admitting form by construction. There is no path by which a
definition author writes a raw comparison.

**Why.** Measured: `ADJ_TYP_CD` is null on **800 of 1,024 rows**, so a bare
`NOT IN ('R','D')` returned 26 rows where 826 is correct — a 97% loss of the eligible
population, surfacing as a rate that looks unremarkable. There is no error, no type failure
and nothing to notice on review. A convention would need re-applying for every exclusion in
every future definition; a combinator cannot emit the bare form at all.

**Discharges.** `NFR5.2`, and it is the mitigation for threat `T1`.

**Verified.** P2.

## D3 — Grain selects the aggregation, and the definition's grain field is the only input

**Decision.** The compiler branches on the definition's `grain` field to choose between a
distinct-claim aggregation and a row aggregation. No definition carries a hand-written
aggregation, and no aggregation is inferred from the column set.

**Why.** Header facts are stored on **every line row** — `DNL_FLG` and `CLP02_CD` are both
header grain in a line-grain table — so a row count over a header-grain definition
multiplies the answer by the average line count. A line-grain-only compiler would satisfy
every other requirement and simply get two of the six numbers wrong, with nothing indicating
why.

**Discharges.** `NFR5.1` in part, and it is what makes two definitions differing only in
`grain` compile to genuinely different queries.

**Verified.** P5, at three world sizes.

## D4 — Population source is resolved from the definition, and exactly one is the graph

**Decision.** The compiler reads `population_source` from the definition and dispatches to
the warehouse compiler or the graph compiler. The registry refuses to load if more than one
definition declares `semantic_graph`.

**Why.** A front-end rejection produces **no warehouse row**: measured 485 distinct claim
identifiers against a true population of 500. Definition 1's denominator is every submitted
claim, and the warehouse is fixed at one table by an acceptance criterion, so the graph is
the only source that holds it. Holding this as a field rather than a branch condition means
the decision is inspectable; refusing a second graph-sourced definition means a later
mistake fails loudly rather than quietly adding a second query language to the path.

**Discharges.** `NFR4.4`, `NFR12.2`, and it mitigates threat `T2`.

**Verified.** P1, including that a warehouse-sourced definition 1 would return a believable
110/485 where the truth is 125/500.

## D5 — The result record makes the undefined case unavoidable

**Decision.** A frozen record carrying a `result_kind` discriminator, the selected quantity
group, all four provenance fields, and `undefined_reason`. The ratio's value is `None` when
the population is empty, and there is no accessor that returns a number without the caller
handling that case. `ResultKind` is a **plain enumeration with no decorator**.

**Why.** A bare float cannot express an empty population, so a caller that receives one will
publish a zero — the exact condition a governed metric layer exists to surface. Undefinedness
is orthogonal to which group is selected: a money metric over an empty population has a
`None` amount and is **honest, not malformed**. Conflating the two would make the honest case
indistinguishable from a bug.

**The no-decorator part corrects a frozen contract.** `C11` declares
`@dataclass(frozen=True, slots=True)` on `class ResultKind(Enum)`, which parses and then
raises `AttributeError: 'dict' object has no attribute '_member_names'` on execution. A
compile check passes it. Everything else `C11` specifies — the discriminator's purpose, the
selection invariants, the orthogonal undefinedness — is adopted unchanged.

**Discharges.** `NFR3.1`, `NFR4.1`, `NFR4.2`, `NFR4.3`, and it mitigates `T5`.

## D6 — Ordering is emitted unconditionally, and the check has a negative control

**Decision.** The compiler appends an explicit `ORDER BY` to **every** compiled query, with
no condition on whether the query is judged to return more than one row. A test asserts the
clause on every compiled query; a second test strips it and asserts the scan detects the
absence.

**Why.** This is a correction. An earlier draft of this unit's design scoped the obligation
to multi-row queries and called the practice satisfied vacuously, because every current
metric is a scalar aggregate. `contract-summary.md`'s `mandatory_ordering` block states the
rule unconditionally and names the enforcement as "the compiler emits ORDER BY
unconditionally", plus a test that the key set is a **unique** key and a negative control.
The conditional form would have permitted a compiler that never emits the clause — compliant
with the weaker requirement, in breach of the contract — and the first grouped metric added
later would inherit the instability silently.

The measured basis is stronger than a single figure: `GROUP BY` without `ORDER BY` produced
**21, then 22, then 24** distinct row orderings across three separate 30-run measurements,
while a small 4-row case produced only 2 in 30. The instability passes in a small test and
fails at scale, which is precisely why it cannot be left to a judgement call.

**Three tests, because the contract names three enforcements** and two of them are easy to
mistake for enough:

1. The clause is present on **every** compiled query.
2. **The ordering key set is a unique key of the query's result** — not merely that the
   keyword appears. This is the enforcement most easily skipped, and the one that matters
   most: an ordering on a non-unique key leaves ties unordered, so a query can carry the
   keyword and still be unstable. The measured case was six groups, precisely the
   low-cardinality shape where ordering on the grouping key alone is not total.
3. A **negative control**: a query stripped of its clause is asserted to be detected.

**Where the key set is not unique**, the grain identifier is appended as a tiebreaker.

**Discharges.** `NFR2.2`, `NFR2.3`.

**Verified.** P7, including the negative control.

## D7 — Determinism by construction, and the cross-process comparison carries the claim

**Decision.** Compilation is a pure function of the definition and the request. Predicate
order is fixed by the definition's declaration order, not by set or dictionary iteration.
Identifiers are derived from content, never from a clock, a counter or builtin `hash()`.
Determinism is asserted **across a fresh interpreter**, not only twice in one process.

**Why.** `hash()` over a string is per-process randomised, so an identifier derived from it
differs between runs while looking stable within one. And comparing an expression against
itself in a single process is a tautology however important the property — this project's own
recorded learning. The in-process comparison catches an unstable sort; only the subprocess
comparison catches a per-process seed.

**Discharges.** `NFR1.1`, `NFR1.2`, `NFR2.1`, `NFR13.2`.

**Verified.** P7's identical-text check.

## D8 — No model access on this path, and progress is opt-in and bounded

**Decision.** No module in this unit imports a model SDK, a credential source, or a network
library, asserted by an AST scan plus the transitive import closure. Progress reporting is
off by default, routed lazily through the `foundations` renderer, and every message this unit
composes is plain ASCII within 80 columns **before** it reaches the renderer.

**Why.** The six-rate comparison is the only part of the demo needing no credentials, and it
runs entirely through this unit — so a model client constructed anywhere here makes the
credential-free claim false. Progress matters because materialising the graph for definition
1 at the production world is the slowest step on the path and a silent multi-second pass
reads as a hang. Bounding the message text here rather than delegating to the renderer is
what keeps the wrap-or-truncate decision from being unspecified in both units.

**Discharges.** `NFR8.1`, `NFR8.2`, `NFR9.1`, `NFR9.2`, `NFR12.4`, `NFR15.1`, `NFR15.2`,
`NFR15.3`, and it mitigates `T4`.

## Defence in depth

The unit's central risk is a **plausible wrong number**, and no single mechanism catches it.
Five independent layers, ordered by how early they fire:

1. **The combinator cannot emit an unsafe predicate** (`D2`) — the defect is unrepresentable
   rather than detected.
2. **The registry refuses a second graph-sourced definition** (`D4`) — a load-time failure,
   before any query runs.
3. **The type boundary refuses a bare string parameter.** This layer is **contract-level,
   not unit-owned**: `AC9.2.3` states it and the type checker enforces it. What this unit
   contributes is the raw material — `terms.py` declares the enumerations and `NewType`
   aliases that are the only permissible parameter types on the governed surface, so there is
   nothing a caller could pass that is a bare string. The distinction matters: a reader who
   took this for a local mechanism would look for a decision implementing it and find none.
4. **The exact diff against the ground-truth manifest** — the correctness oracle, owned by
   the verification unit, with no tolerance to absorb a divergence.
5. **The band, the ordering and the spread** — a shape check that would catch a gross error
   the diff somehow missed, and nothing stronger.

Layers 1 and 2 are this unit's own decisions (`D2`, `D4`). Layer 3 is a contract-level
boundary this unit supplies the types for. Layer 4 is deliberately **not** this unit's at
all: an oracle computed inside the path under test proves that code equals itself. Layer 5 is
the weakest and is labelled as such — it would catch a gross error, nothing finer.

## Considered and rejected

**A definition DSL with its own parser.** Rejected: a parser is exactly the free-text path
the governance constraint exists to remove, and it would need its own error handling,
grammar tests and negative controls to reach where the type checker already is.

**Coalescing nulls to a sentinel at load time**, so predicates could be written naively.
Rejected: it changes the warehouse the ungoverned harness sees, and that warehouse's
ambiguity is a confirmed success criterion.

**A single combined query returning all six rates.** Rejected: it would share a `WHERE`
clause across definitions whose exclusions genuinely differ, and the shared-denominator fact
would become implicit in the query shape rather than explicit on the record.

**Computing definition 1 in Python from the generated records**, avoiding the second query
language. Rejected: that is the oracle's job, and using it here would make the exact diff
compare two derivations of the same code.

**Caching compiled query text across requests.** Rejected as premature: compilation is
cheap, and a cache keyed on anything less than the full request is a determinism hazard for
no measured gain.

**Emitting `ORDER BY` only where the compiler judges the query multi-row.** Rejected, and
this one was in an earlier draft of this design — see `D6`.

## Sources

- `../nfr-requirements/security-requirements.md` — the 32 sub-requirements and the six
  threats.
- `../nfr-requirements/tech-stack-decisions.md` — `D1`–`D7` there: the engine, the SPARQL
  decision, definitions as in-language data, the null-safe emitter, parameter binding, the
  result record, and progress routing.
- `../nfr-requirements/compiler-semantics-verification.py` — executed 2026-09-25, **exit 0**,
  18 checks across seven groups.
- `../functional-design/functional-spec.md`, `rules.md` (34 rules), `entities.md` — the
  workflows, the result lifecycle, and the entity invariants this design implements.
- `<record>/inception/contract-design/contract-summary.md` — `C3`, `C9`, `C11` (including
  the `ResultKind` defect), `C12`, and the `mandatory_ordering` block that corrected `D6`.
- `aidlc/spaces/default/memory/team.md` and `project.md` — never-a-zero, single-implementation
  eligibility, no semantic literals, parameter binding, explicit ordering, division outside
  the query, and every-gate-gets-a-negative-control.

## Assumptions & Open Questions

- **`D6` reverses a decision this unit's own earlier drafts made twice**, in the functional
  design's `BR2.9` and in `NFR2.2`. Both are corrected. The reason it was wrong both times is
  worth stating: the single-row shape of today's metrics is a fact about today's metrics, not
  about the rule, and reasoning from the instance to the rule is what produced the weaker
  form.
- **`NFR5.3` remains the weakest requirement in the unit**, and five of the six definitions
  depend on it. The reason-code substitution for the absent line status is a generator
  invariant — a denied line always carries a denial reason code and vice versa — with zero
  counterexamples at eight seeds now, but it is not an X12 truth. It belongs in an executable
  assertion in Code Generation, and it is the first thing to re-check if generator parameters
  move.
- **`D4`'s refusal of a second graph-sourced definition is a design constraint, not a
  requirement anyone stated.** It exists so a mistake fails loudly. If a later requirement
  legitimately needs a second one, this refusal is the thing to revisit deliberately rather
  than to delete in passing.
- **`C11`'s `ResultKind` is still wrong on disk.** The contract is frozen; anyone copying its
  snippet gets a runtime error. The correction lives in `D5` and in the tech-stack decisions.
- **`dollars_at_risk` has no worked expected value** in any criterion. `D5` covers its shape;
  the verification unit owes the diff target.
- **`NFR9.2` carries no number here**, deliberately: the 60-second bound is the runner unit's
  criterion and measuring this unit's share of it belongs there.
