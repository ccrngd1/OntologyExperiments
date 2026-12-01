# Intent Backlog — MeaningGate (provisional working name)

Proto-Units for this initiative: candidate pieces of work, sized and ordered, that a later
stage will formalise into units with dependencies. Derived from the scope document in this
directory, which in turn narrows the approved intent statement
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/intent-capture/intent-statement.md`)
under the boundaries in the constraint register
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/feasibility/constraint-register.md`)
and the viability findings of the feasibility assessment
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/feasibility/feasibility-assessment.md`).

## How this backlog is prioritised

Every item is **Must Have**. That is a confirmed answer, not an unranked default: all nine
in-scope items were judged such that the demonstration fails without any one of them. [Q1, Q8]

Because MoSCoW cannot separate items that are all Must Have, **order here comes from the
confirmed sequencing principle** — foundation first, strictly upward, each layer complete and
tested before the next. [Q2] The `Order` column is therefore the actionable ranking, and the
`Priority` column records the confirmed uniform priority rather than distinguishing between
items.

Weighted scoring frameworks such as WSJF or RICE were not applied. They rank items by value
against effort to decide what to drop or defer, and there is nothing to drop: the scope is
uniformly must-have and the order is fixed by dependency. Applying such a framework here would
manufacture a ranking that no decision depends on.

## Proto-Units

| Order | ID | Proto-Unit | Priority | Size | Delivers | Depends on | Source |
|-------|----|-----------|----------|------|----------|-----------|--------|
| 1 | PU-1 | Seeded synthetic payor world and ground-truth manifest | Must Have | Large | Deterministic generation of members, coverage spans, claims and lines, remittance advice with reason codes, providers rolling up to a parent health system, utilization-management policies with effective dates, authorization requests with the deliberate gap — plus the manifest recording the correct rate, dollar figure, root cause, and accountable party. Byte-identical on rerun. | — | [Q8] of intent capture |
| 2 | PU-2 | Warehouse: the deliberately unhelpful wide table | Must Have | Medium | A flattening of PU-1 into one wide table with cryptic but realistic column naming, mixed grain, and meaning carried in values rather than labels. No definitions anywhere. This plus a schema dump is all the ungoverned harness will get. | PU-1 | [Q8] of intent capture |
| 3 | PU-3 | Semantic layer: metric definitions and compiler | Must Have | Large | The six named denial rates plus the dollars-at-risk metric, each with grain, numerator, exclusions, time anchor, owner, version, and its confusable neighbours named. A compiler turning a typed metric request into a deterministic query. The model never authors queries here. | PU-2 | [Q8] of intent capture |
| 4 | PU-4 | Six-rate divergence through the semantic layer | Must Have | Small | The six definitions computed through the semantic layer's own metric interface rather than a standalone script, landing within the confirmed tolerance of the reference implementation. Stays a first-class runnable output *and* is asserted in the test suite. | PU-3 | [Q8] of intent capture, [Q7] |
| 5 | PU-5 | Ontology and validation gate | Must Have | Large | Domain classes, the reason-code taxonomy, the disjointness between a denial and a rejection, terminology mappings, and the validation shapes that fail the build on seeded semantic violations while passing on clean data. Both directions are part of its definition of done. | PU-1 | [Q8] of intent capture, [Q5] |
| 6 | PU-6 | Graph traversal and inference from absence | Must Have | Medium | Loading instances into an in-process graph, traversal to the governing policy, the conclusion drawn from a *missing* authorization request, and the roll-up from the nine tax identifiers to the parent health system. | PU-5 | [Q8] of intent capture |
| 7 | PU-7 | Ungoverned harness | Must Have | Medium | One general query tool plus a schema dump. The agent authors its own queries against the wide table with no definitions available. | PU-2 | [Q8] of intent capture |
| 8 | PU-8 | Governed harness | Must Have | Medium | Typed tools with enumerated legal values over the semantic layer, the graph, and the policy documents. System constraints forbid stating unretrieved figures and require citations for causal claims. Same model and temperature as PU-7. | PU-3, PU-6 | [Q8] of intent capture |
| 9 | PU-9 | Cross-cutting self-verification | Must Have | Medium | The governed answer diffed against the manifest with a zero diff required; the governed answer identical across repeated runs; the ungoverned answer characterised as a non-degenerate distribution across at least twenty runs. Separate from the per-layer assertions, which belong to their own proto-Units. | PU-7, PU-8 | [Q8] of intent capture, [Q5] |
| 10 | PU-10 | Command-line runner | Must Have | Small | One command produces the side-by-side contrast and the verification report. | PU-9 | [Q8] of intent capture |
| 11 | PU-11 | README | Must Have | Small | The pitch, the run instructions that satisfy clone-and-run, and the note that the working name is provisional. | PU-10 | [Q3] |
| 12 | PU-12 | Evaluation question set | Must Have | Medium | A full-size question set including adversarial questions, showing the governed path holds beyond the single canonical question. | PU-10 | [Q4] |

Sizes are relative and provisional: Small means a focused piece of work, Medium a substantial
one, Large the pieces carrying real design uncertainty. They are estimates made during this
stage, not commitments.

## Critical path

PU-1 → PU-2 → PU-3 → PU-8 → PU-9 → PU-10 → PU-11 and PU-12.

The ontology branch (PU-5 → PU-6) hangs off PU-1 rather than the warehouse, so on the
dependency graph alone it could proceed alongside PU-2 and PU-3. The confirmed sequencing
principle is strictly upward with each layer complete before the next, which orders it after
PU-4 rather than beside it. [Q2] A later planning stage may revisit that, since the graph
permits the parallelism even though the chosen principle does not use it.

PU-7 is the only proto-Unit whose outcome cannot be predicted before it runs, and it sits late
in the order. That is the accepted consequence recorded in the scope document.

## Coverage against the confirmed success criteria

Each of the five confirmed success criteria from the intent statement maps to the proto-Units
that satisfy it. No criterion is unowned.

| Criterion | Owned by |
|-----------|----------|
| Determinism and known ground truth | PU-1 |
| Six-rate spread reproduced through the semantic layer, model-free | PU-3, PU-4 |
| Validation gate fails on seeded violations, passes on clean data | PU-5 |
| Governed answer verified against truth with a zero diff, and stable across runs | PU-8, PU-9 |
| Honest failure and full auditability | PU-7, PU-8, PU-9 |

## Assumptions & Open Questions

- Proto-Unit sizes are judgements made in this stage with no historical basis in this project.
  [assumption]
- PU-12's size depends on the unresolved question of what "full size" means numerically for the
  evaluation set, and on what qualifies a question as adversarial. Both are carried forward
  unresolved from the scope document. [assumption]
- PU-4's entry point is unresolved: whether the six-rate output keeps the existing standalone
  script as its front door or is reached through the runner was not asked. [assumption]
- The split between PU-5 and PU-6 (validation gate separate from traversal) is a decomposition
  choice made here for sequencing reasons; the reference documents treat the ontology as one
  layer. A later stage may merge or re-split them. [assumption]
