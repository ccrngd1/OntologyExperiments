<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs. Add observations at the review step, not by editing here directly.

## Interpretations
- 2026-09-15T19:20:00Z — The stage's condition offers skip-if-non-UI, but skipping would have thrown away real design work. The web interface is out of scope, yet two must-have deliverables (the runner and the README) are things a person reads, and the terminal output is what the confirmed primary audience actually sees. Ran the non-graphical branch and treated the runner's output as the design surface.
- 2026-09-15T19:20:00Z — Read 'information architecture' for a command-line artifact as output order rather than navigation, since a reader scrolls once top-down and cannot navigate. The one deliberate inversion is putting the wrong answer before the right one, because the divergence rather than the correctness is what is being demonstrated.
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->

## Deviations
- 2026-09-15T19:20:00Z — Designed a flow for the demo's own thesis failing (the ungoverned agent answering correctly), which no stage prose asked for. A demo with no path for its central claim not holding is a demo that will quietly fake it, and the confirmed feasibility handling is to report honestly rather than adjust the schema.
- 2026-09-15T19:20:00Z — Treated the histogram's summary-statistics line as its accessibility equivalent rather than as redundant precision. A row of hash characters conveys nothing read aloud, which is the actual reason both were needed, not just preference for detail.
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs
- 2026-09-15T19:20:00Z — The human made the model-free path flag-only, which collides with the confirmed clone-and-run criterion for any reader without model credentials. Asked rather than assumed, and the resolution moved the reconciliation into the README's documented first step: clone-and-run now holds via the documented route rather than the bare default invocation. Weaker than a working default, stronger than a silent contradiction.
- 2026-09-15T19:20:00Z — Chose failure that continues over failure that stops, on the human's call. Costs the property that a broken demo cannot present output as though it worked; buys a reader seeing both the demo and its defect in one run.
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Open questions
- 2026-09-15T19:20:00Z — Terminal width was never confirmed; the comparison table needs roughly 70 columns and would wrap below that. Whether to degrade gracefully or assume a minimum is open.
- 2026-09-15T19:20:00Z — The default invocation's governed run count is unresolved and it affects two things at once: the up-front model-call estimate, and whether reproducibility can be checked within a single run.
- 2026-09-15T19:20:00Z — Whether the runner accepts any question other than the canonical one is unasked. Only one question has confirmed ground truth, so accepting others would mean unverifiable output.
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
