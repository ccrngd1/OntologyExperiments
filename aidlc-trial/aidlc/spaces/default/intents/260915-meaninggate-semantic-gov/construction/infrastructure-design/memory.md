<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs. Add observations at the review step, not by editing here directly.

## Interpretations
- 2026-09-25T18:05:00Z — with no deployment, no environment and nothing to provision, read this stage as producing the CHECK LIST Code Generation implements. That is the only artifact it can produce honestly for a unit whose runtime footprint is one process and one read-only file handle.
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->

## Deviations
- 2026-09-25T18:05:00Z — designed every check around the question "what would make this fail?" rather than around requirement coverage. A check that cannot fail looks like coverage and is worse than none, and all three of this unit's components fail SILENTLY.
- 2026-09-25T18:05:00Z — specified test SEAMS as a deliverable (checks 13, 15, 17, 45 need the compiler driven wrongly on purpose). A seam is a real cost and a small risk, so the artifact requires them to be test-only constructor arguments rather than module-level switches.
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs
- 2026-09-25T18:05:00Z — 79 checks against the ontology unit's 48, and 32 of them are negative controls. Justified by the affirmed every-gate-gets-one rule rather than by ambition; the ratio is the point, not the total.
- 2026-09-25T18:05:00Z — check 3 (mutate a definition, assert the diff goes non-zero) is placed HERE rather than in the verification unit, because only this unit can mutate a definition. It is the check that proves the zero diff is not a tautology.
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Open questions
- 2026-09-25T18:05:00Z — deriving rule coverage rather than reading it found `BR3.8` with NO check: engine errors surfacing rather than becoming an empty population. Added as checks 78 and 79. Six further rules had checks that existed but were uncited. The lesson is that a coverage table read forwards looks complete; only cross-checking the register backwards finds the hole.
- 2026-09-25T18:05:00Z — check 3 is the most important check in the list and the easiest to write badly. A mutation that changes nothing observable would pass while proving nothing; it must change an eligibility OUTCOME for at least one row.
- 2026-09-25T18:05:00Z — check 18's generator invariant is sampled at five seeds, not proved. If generator parameters change it is the check that breaks first, and it breaks in the unit that did not change.
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
