<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs. Add observations at the review step, not by editing here directly.

## Interpretations
- 2026-09-16T20:25:00Z — Checked two decisions I had told the human were open before asking about them, and one was not: the validation gate was settled three stages earlier by a confirmed constraint mandating pyshacl, which is a SHACL implementation. A review had flagged it as unowned and I repeated that without verifying. Corrected in the questions file before the human answered anything.
- 2026-09-16T20:25:00Z — Read the stage's own boundary strictly: it says plainly it does not choose the tech stack, so the warehouse query engine is recorded as an external dependency with ownership marked elsewhere rather than quietly decided here, even though the catalogue schema forces the dependency to be named.
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->

## Deviations
- 2026-09-16T20:25:00Z — Verified the catalogue's seven well-formedness rules with my own script rather than accepting the generating agent's report: 20 unique names, 33 symmetric edges, 61 entities each with one owner and an identifier, 29 references resolving, no cycles. Also verified all 28 stories traced and the 17 decision records carry their four required sections.
- 2026-09-16T20:25:00Z — Flagged that the human's split-by-concern entity answer only holds if the two sets carry distinct names, and made that explicit in the brief. Otherwise the same entity name appears under two owners, which the stage calls a design smell — the answer would have been self-defeating implemented literally.
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs
- 2026-09-16T20:25:00Z — The human chose finer boundaries in three consecutive places, yielding 20 components for a project whose scope is nine deliverables. That suits the strictly bottom-up build order and makes each structural assertion a narrower import surface, but Units Generation now has more pieces to group than a project this size would usually carry. Recorded rather than resisted.
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Open questions
- 2026-09-16T20:25:00Z — My own summary to the human said twelve components while the table beneath it listed seventeen, and the actual catalogue has twenty. An arithmetic slip in a projection I made before generation; corrected in the same turn it was discovered.
- 2026-09-16T20:25:00Z — The three-way semantic split invalidated an existing story criterion recording where query execution may occur: construction is now in the compiler and execution in a separate executor, so the recorded allowlist is unsatisfiable as written. Intent unchanged, wording owed.
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
