<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs. Add observations at the review step, not by editing here directly.

## Interpretations
- 2026-09-25T17:40:00Z — read the three named components as three CONCERNS rather than three modules: eight modules, split so the import boundaries can be asserted. Splitting the predicate combinators out of the compiler is what lets a test assert the registry reaches no query construction.
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->

## Deviations
- 2026-09-25T17:40:00Z — declined every classic NFR pattern the stage prompts for (rate limiting, circuit breaking, retry, caching, auth, pooling, tracing) with a stated reason per pattern rather than inventing a target. There is one process, one read-only file, no network and no caller identity, so a retry would be retrying a local file read.
- 2026-09-25T17:40:00Z — marked `NFR5.3` Deferred rather than OK. No design decision can discharge a GENERATOR invariant; the only honest move is an executable assertion in Code Generation. Claiming a design mitigation would have hidden the unit's weakest link behind a tidy table.
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs
- 2026-09-25T17:40:00Z — made the null-safe form a property of a combinator (`D2`) rather than a convention. The defect is invisible on inspection, so a checklist cannot work; the cost is more verbose emitted SQL, which is mechanical.
- 2026-09-25T17:40:00Z — had the registry REFUSE a second graph-sourced definition (`D4`). Nobody required that. It exists so a later mistake fails at load rather than quietly adding a second query language to the governed path, and it is flagged as a design constraint to revisit deliberately if a real second one appears.
- 2026-09-25T17:40:00Z — kept provenance resolution as a call into the ontology unit rather than re-implementing it in the executor, accepting a cross-unit dependency to avoid two graph-walking paths and two meanings of the four-part provenance.
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Open questions
- 2026-09-25T17:40:00Z — the import graph in `logical-components.md` is a design INTENT, not a measured fact. The ontology unit's equivalent was asserted by test once built; this one must be too. A documented import direction that nothing checks is exactly the inert guard this project has found before.
- 2026-09-25T17:40:00Z — `NFR1.6` appears in the pattern table and is not a real sub-requirement id; the behaviour is `BR1.6` in the functional design. Flagged rather than renumbered, because inventing an NFR id to tidy a table is worse than the note.
- 2026-09-25T17:40:00Z — `D6` reverses a decision this unit made twice (in `BR2.9` and in `NFR2.2`). Worth recording WHY it was wrong both times: the single-row shape of today's metrics is a fact about today's metrics, not about the rule, and reasoning from the instance to the rule produced the weaker form.
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
