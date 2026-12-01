<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs. Add observations at the review step, not by editing here directly.

## Interpretations
- 2026-09-25T19:30:00Z — read `AC9.2.2`'s "the semantic compiler" at UNIT granularity so SQL construction and cursor-execute could live in two modules with two allowlists. Read at module granularity the criterion forbids the split that `components.md` requires.
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->

## Deviations
- 2026-09-25T19:30:00Z — shipped NINE source modules where `logical-components.md` specified eight. `result.py` holds the record's invariants, which neither the executor (which assembles records) nor `terms.py` (which holds no logic) could own.
- 2026-09-25T19:30:00Z — kept a PROVABLY REDUNDANT predicate in definition 5 and added a test asserting the redundancy. Removing it would have been simpler and wrong: it states the semantic rule, and the redundancy is the generator's property, not X12's.
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs
- 2026-09-25T19:30:00Z — passed record fields EXPLICITLY in three branches rather than unpacking a shared dict. mypy reported 29 errors on the dict form because `**common` makes every field `object`, so the record's annotations stopped being enforced at the one site that builds it. More verbose, and the verbosity is the point.
- 2026-09-25T19:30:00Z — modelled the compiled query as `statements: tuple[str, ...]` plus a shape discriminator rather than one string with a separator. The separator design was the actual defect behind the ORDER BY parse error, and per-statement emission is what keeps the rule unconditional.
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Open questions
- 2026-09-25T19:30:00Z — `dollars_at_risk` computed a ROW COUNT (56) where an amount in minor units was required, and no check would have caught it because no criterion states its expected figure. Fixed to a filtered SUM, cross-checked at 2,494,377 against an independent sum - but that cross-check is a development probe, not a shipped test. The verification unit owes the diff target.
- 2026-09-25T19:30:00Z — the derivation of this stage's traceability could not expand the check list's RANGE notation (`AC7.1.3`-`AC7.1.8`), leaving four criteria apparently unmapped. Worth knowing before trusting a derived coverage table: a range in a source column defeats an id regex.
- 2026-09-25T19:30:00Z — the self-referential substring trap recurred for the THIRD time in this project, in a test asserting no re-import appears in its own module. The rule is now unambiguous: never assert about source text with a substring search over that same text; walk the AST.
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
