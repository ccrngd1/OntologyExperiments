<!-- INVARIANT: examples are single-line HTML comments so a fresh template parses to total=0 (MEMORY_EMPTY). Do NOT un-comment or split across lines. t100 guards this. -->
> This file is kept up to date automatically while the stage runs. Add observations at the review step, not by editing here directly.

## Interpretations
- 2026-09-16T00:05:00Z — Read this stage as the place four carried-forward review findings had to land, since two of them named it explicitly. Asked only what requirements could not be written honestly without, rather than re-covering the six completeness dimensions from scratch: the problem, audience, success criteria, boundary, constraints, sequencing, output design and practices were all already settled and re-asking would have been noise.
- 2026-09-16T00:05:00Z — Treated the clone-and-run narrowing as consistent with the promoted rule rather than an override, because that rule says 'the documented run command' rather than 'the bare command'. Recorded the reasoning in the requirements so a later stage cannot re-derive bare-invocation-must-succeed from the same rule text.
<!-- example: 2026-05-29T10:14:32Z — chose REST over GraphQL; the consuming team only needs CRUD, revisit if subscriptions land -->

## Deviations
- 2026-09-16T00:05:00Z — Wrote an Intent Analysis section stating what the artifact is for rather than restating its features, and drew three consequences that shape the requirements: the build must be able to fail honestly, verification is the product rather than a phase, and the audience arrives sceptical and without credentials.
- 2026-09-16T00:05:00Z — Gave every functional requirement an explicit pass/fail criterion in its own column rather than leaving testability implied. Four of five success criteria are self-checks, so a requirement without a stated check would have been the easiest place for the verification burden to leak away.
<!-- example: 2026-05-29T10:14:32Z — skipped the optional caching layer the stage prose suggested; the dataset is small enough that it adds risk -->

## Tradeoffs
- 2026-09-16T00:05:00Z — Recorded assumption A3 (the new generator produces a materially different world than the reference) as load-bearing rather than incidental. It is what makes the plus-or-minus-two-point tolerance meaningful; if the worlds were identical the rates should match exactly and the tolerance would silently absorb real compiler defects.
- 2026-09-16T00:05:00Z — Set the variance expectation as numbers before any run rather than leaving it to observation, on the human's call. Costs the chance of being wrong in public; buys an expectation that cannot be fitted to the result after the fact, which is the whole reason it exists.
<!-- example: 2026-05-29T10:14:32Z — picked TDD over BDD this run; the team is unit-first and the domain is well-understood -->

## Open questions
- 2026-09-16T00:05:00Z — Eight open questions carried into the requirements, of which two gate real work: the source for real payor column-naming conventions blocks the warehouse design, and unverified Bedrock model access blocks both harnesses. Neither blocks the generator, semantic layer, six-rate reproduction, ontology, or reference implementation.
- 2026-09-16T00:05:00Z — The evaluation set at around fifty refusal-scored questions is the largest single piece of work the interview added, and it is must-have. Whether fifty refusal expectations can be authored carefully is assumption A4.
<!-- example: 2026-05-29T10:14:32Z — confirm the retention window with compliance before the next stage hardens the schema -->
