<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs. Add observations at the review step, not by editing here directly.

## Interpretations
- 2026-09-25T17:20:00Z — read "metric definitions as data" as data STRUCTURES rather than an external data file (`D3`). The requirement admits either; the reading is stated in the artifact because someone expecting a YAML definition file will not find one.
- 2026-09-25T17:20:00Z — treated `NFR1` as applicable even though its inception statement is about generation determinism: the generation half is the generator's, but compilation determinism is this unit's own and is `NFR1.1`.
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->

## Deviations
- 2026-09-25T17:20:00Z — shipped an executable verification script (`compiler-semantics-verification.py`) as this stage's evidence, following the ontology unit's precedent rather than any instruction in the stage file. Four of its seven property groups establish facts that contradict what the schema suggests.
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs
- 2026-09-25T17:20:00Z — compiled definition 1 to SPARQL against the graph while the other five compile to SQL (`D2`). Two query languages in one unit reads like a violation of the two-places-only rule; it is not, because that rule governs SQL construction and exempts SPARQL. Flagged in the artifact so a reader counting languages does not conclude the rule is broken.
- 2026-09-25T17:20:00Z — made null-safety a property of the emitter rather than a review convention (`D4`), accepting more verbose SQL. The defect is invisible on inspection, which is exactly why a checklist would not work.
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Open questions
- 2026-09-25T17:20:00Z — `NFR5.3` is the weakest requirement here. The reason-code substitution for the absent line status is a generator invariant with zero counterexamples, not an X12 truth, and the functional-design reviewer noted the oracle IS the reason-code test so it partly holds by construction. An independent confirmation would need a line-status column the warehouse does not carry.
- 2026-09-25T17:20:00Z — `NFR9.2` deliberately carries no number: the 60-second bound is the runner unit's criterion and its measurement belongs there. This unit states only that its path must fit inside it.
- 2026-09-25T17:20:00Z — `dollars_at_risk` still has no worked expected value in any criterion. `NFR3.1` covers its shape; the verification unit owes the diff target.
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
