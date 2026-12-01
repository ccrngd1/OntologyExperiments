<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs. Add observations at the review step, not by editing here directly.

## Interpretations
- 2026-09-15T18:58:00Z — The stage's suggested questions (minimum viable scope, must-have vs nice-to-have, deadlines) were already answered upstream: the seven-item boundary at intent capture and the no-cap budget at feasibility. Asked what genuinely remained instead — priority within a confirmed set, sequencing, and three boundary edges the seven-item list is silent on (README, evaluation set, tests) — rather than re-running the stage's question list verbatim.
- 2026-09-15T18:58:00Z — Treated 'in scope' and 'must-have' as separate claims and asked about them separately. The seven items were confirmed in scope at intent capture, which says nothing about whether the demo fails without each one; the answer turned out to be that it does for all of them.
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->

## Deviations
- 2026-09-15T18:58:00Z — Did not apply WSJF or RICE despite the stage prose naming them. Weighted scoring ranks items to decide what to drop or defer, and with a uniformly must-have scope and a dependency-fixed order there is no such decision. Recorded the reason in the backlog rather than producing a ranking nothing depends on.
- 2026-09-15T18:58:00Z — Split the ontology into two proto-Units (validation gate, then traversal and inference from absence) where the reference documents treat it as one layer, because the strictly-upward sequencing principle makes the gate's completion a checkpoint. Flagged as a decomposition choice a later stage may undo.
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs
- 2026-09-15T18:58:00Z — The answers combined into a big-bang delivery shape: nine must-have items, one strict order, and nothing before the harnesses considered showable. Surfaced the consequence — the initiative's defining risk lands last, and its usual mitigation is forbidden — as an accepted consequence in the scope document rather than re-asking, since the early-probe mitigation had been offered in the same batch and declined. Badgering a declined mitigation would have been worse than documenting the cost.
- 2026-09-15T18:58:00Z — The dependency graph permits the ontology branch to run alongside the warehouse and semantic layer, since both hang off the generator. The chosen sequencing principle does not use that parallelism. Recorded the available concurrency in the backlog's critical-path note so a later planning stage can reclaim it without rediscovering it.
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Open questions
- 2026-09-15T18:58:00Z — 'Full size' for the evaluation set was confirmed without a number; the roughly-50 figure was context in the question, not a target. What makes a question adversarial for this demo is also undefined. Both need settling before that proto-Unit can be sized honestly.
- 2026-09-15T18:58:00Z — Whether the six-rate output keeps the existing standalone script as its entry point or is reached through the runner was never asked, only that it stays visible and is also a test assertion.
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
