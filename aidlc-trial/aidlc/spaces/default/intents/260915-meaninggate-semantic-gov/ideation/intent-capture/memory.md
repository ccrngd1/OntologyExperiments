<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs. Add observations at the review step, not by editing here directly.

## Interpretations
- 2026-09-15T17:55:00Z — The request named two onboarded documents (`documents/requirements.md`, `documents/buildPlan.md`), but Step 1's document-input path takes exactly one path. Read both through the DocumentKB show path instead, which is the sanctioned reader for onboarded documents and carries the untrusted-data boundary. Their claims reach the artifacts only through confirmed `[Q<n>]` answers, so neither document is registered as a source.
- 2026-09-15T17:55:00Z — The documents' own stakeholder cast (CC, Planner, the Cookbook, a blog writer) turned out not to be this build's stakeholders: the human recorded himself as the sole stakeholder. Their locked decisions still bind the build, but they bind it as confirmed success criteria (Q3, Q9), not as stakeholder interests.
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->

## Deviations
- 2026-09-15T17:55:00Z — Split Q3's five options across two batches because the harness caps a question at four options; presented A-D first, then carried the unpresented option into follow-up Q9 rather than dropping it. Q9 also re-asked the SHACL gate explicitly, since it was offered and not selected while the requirements document calls it required — an unselected option is not an exclusion, so leaving it unconfirmed would have been the wrong silence.
- 2026-09-15T17:55:00Z — Added follow-up Q10 to resolve a three-way audience tension (Q2 named internal homes, Q4 named prospective customers, Q5 named the human alone) rather than picking one reading and writing it down.
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs
- 2026-09-15T17:55:00Z — Wrote the question options as full document-derived propositions rather than short labels, so that a single confirmation grounds a substantive claim. Costs verbosity in the questions file; buys a real grounding chain from document to artifact without registering the documents as sources.
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Open questions
- 2026-09-15T17:55:00Z — The requirements document flags a licence choice (Apache-2.0 with MIT as an acceptable swap, to be flagged at review) and a repository home (`github.com/cc/ProtoGensis`, `meaninggate/` subdir). Neither was confirmed here; both need settling before the build reaches packaging.
- 2026-09-15T17:55:00Z — The demo depends on LLM access via 'existing provider routing' with the same model and temperature on both harnesses. What that routing actually is in this workspace was not established and needs confirming before the harness work.
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
