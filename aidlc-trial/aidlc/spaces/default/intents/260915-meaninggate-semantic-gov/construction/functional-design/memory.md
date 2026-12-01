<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs. Add observations at the review step, not by editing here directly.

## Interpretations
- 2026-09-25T16:55:00Z — `AC7.1.1`'s "seven fields" and `AC7.1.10`'s "eight fields" are read as the definition's descriptive fields and the ratio record's fields respectively; the money shape carries four provenance fields plus its amount, and the wording amendment stays owed to User Stories rather than being assumed.
- 2026-09-25T16:55:00Z — `U5` is primary for US1.1, US1.2 and US7.1, but many of US1.1/US1.2's criteria are about a printed command. Those are dispositioned to the runner unit with this unit's contributing rule named, rather than claimed as satisfied here.
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->

## Deviations
- 2026-09-25T16:55:00Z — added an entity (`DefinitionPopulationSource`) that `components.md` does not list. It is data the registry holds, not a new component; the alternative was a branch in the compiler, which would hide the decision `BR1.5` records.
- 2026-09-25T16:55:00Z — added `BR3.9` (no model client, SDK or network on this unit's path) so `AC1.1.5` had a rule to trace to. Without it the criterion was untraceable rather than uncovered.
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs
- 2026-09-25T16:55:00Z — definition 1 draws its population from the semantic graph rather than the warehouse. The alternative was amending the frozen warehouse contract to add a claim-header table, which is a redo jump AND would change the ungoverned harness's trap that `VC-7` depends on. Recorded as a definition field so it is inspectable.
- 2026-09-25T16:55:00Z — `BR2.9` states the explicit-`ORDER BY` practice is satisfied vacuously by one-row aggregates instead of adding an ordering clause that orders nothing. Claiming less, visibly, beat a guard that looks active over nothing to guard.
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Open questions
- 2026-09-25T16:55:00Z — `BR2.6`'s reason-code recovery rests on a generator invariant (a denied line always carries a denial reason code and vice versa), verified with zero counterexamples at seed 7 only. It belongs in an assertion, and it is the rule that breaks first and most quietly if generator parameters change.
- 2026-09-25T16:55:00Z — `dollars_at_risk` has no worked expected value in any criterion, unlike the six rates. Its rules are specified; its verification target is owed.
- 2026-09-25T16:55:00Z — `C11` declares `@dataclass(frozen=True, slots=True)` on an `Enum`, which raises `AttributeError` at execution. Correction carried here; `C11` is frozen and still wrong on disk.
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
