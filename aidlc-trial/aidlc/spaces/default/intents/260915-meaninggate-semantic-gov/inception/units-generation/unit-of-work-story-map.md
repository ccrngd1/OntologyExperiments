# Unit / Story Map — MeaningGate

All 28 items from `../user-stories/stories.md` — 21 user stories plus 7 structural constraints — mapped
to the nine units of `unit-of-work.md`. **Primary unit** is the unit that owns the story's delivery and
whose definition of done includes its acceptance criteria. **Also spans** lists units that carry some of
its criteria but do not own it.

Ordering *within* a unit is recorded below where the criteria imply one. Ordering *between* units is not
this artifact's decision.

## Map

| Story | Title | Primary | Directory | Also spans |
|---|---|---|---|---|
| US1.1 | Six definitions, one dataset, a large spread | U5 | `u5-semantic-layer` | U8, U9 |
| US1.2 | Reaching it two ways | U5 | `u5-semantic-layer` | — |
| US2.1 | The headline contrast in five seconds | U9 | `u9-runner` | U2 |
| US2.2 | The ungoverned answer as a distribution | U6 | `u6-harnesses` | U2, U9 |
| US2.3 | The governed answer, with its provenance | U6 | `u6-harnesses` | U5, U9 |
| US3.1 | Correct against a known truth, not against itself | U8 | `u8-verification` | U3 |
| US3.2 | The same answer every time | U8 | `u8-verification` | U5 |
| US3.3 | A gate that demonstrably bites | U4 | `u4-ontology` | U3 |
| US3.4 | Failing loudly rather than quietly | U9 | `u9-runner` | U2, U8 |
| US3.5 | Holding up beyond the one question | U7 | `u7-refusal-evaluation` | U6, U9 |
| US3.6 | An honest negative result when the contrast does not appear | U8 | `u8-verification` | U9 |
| US4.1 | One command, and knowing what it will cost | U9 | `u9-runner` | U1, U2 |
| US4.2 | Working from a clean clone | U1 | `u1-packaging` | U9 |
| US4.3 | Being told plainly what is missing | U2 | `u2-foundations` | U6, U9 |
| US5.1 | A deterministic world with a known truth | U3 | `u3-synthetic-data` | — |
| US6.1 | A realistically unhelpful table | U3 | `u3-synthetic-data` | — |
| US7.1 | Metrics defined as data, compiled deterministically | U5 | `u5-semantic-layer` | U3 |
| US7.2 | A formal model with a gate | U4 | `u4-ontology` | — |
| US7.3 | Concluding something from what is not there | U4 | `u4-ontology` | U5 |
| US8.1 | An agent with nothing but the data | U6 | `u6-harnesses` | U3 |
| US8.2 | An agent with governed tools only | U6 | `u6-harnesses` | U4, U5 |
| US9.1 | The oracle cannot be the system under test | U3 | `u3-synthetic-data` | U8 |
| US9.2 | Free-form queries are structurally confined | U6 | `u6-harnesses` | U5, U8 |
| US9.3 | Randomness is owned, and tests do not depend on order | U3 | `u3-synthetic-data` | U8 |
| US9.4 | Every gate has a negative control | U8 | `u8-verification` | U4 |
| US9.5 | The reference implementation is frozen until pinned | U8 | `u8-verification` | U1 |
| US9.6 | The generated world is plainly invented | U3 | `u3-synthetic-data` | — |
| US9.7 | The invalid worlds come from the generator too | U3 | `u3-synthetic-data` | U4 |

## Coverage verification

**Every story assigned.** 28 of 28 items have exactly one primary unit. No item is unassigned and none
has two primaries.

**Every unit has stories.** Primary counts: U1 one (`US4.2`), U2 one (`US4.3`), U3 six (`US5.1`, `US6.1`,
`US9.1`, `US9.3`, `US9.6`, `US9.7`), U4 three (`US3.3`, `US7.2`, `US7.3`), U5 three (`US1.1`, `US1.2`,
`US7.1`), U6 five (`US2.2`, `US2.3`, `US8.1`, `US8.2`, `US9.2`), U7 one (`US3.5`), U8 five (`US3.1`,
`US3.2`, `US3.6`, `US9.4`, `US9.5`), U9 three (`US2.1`, `US3.4`, `US4.1`). Total 28.

The distribution is deliberately uneven and it tracks the complexity estimates: U3 and U8 carry six and
five primaries respectively and are both rated `L`, while U1, U2 and U7 carry one each and are rated `S`,
`M` and `S`. The one place the correspondence breaks is U5 — rated `L` on three stories — because its
difficulty is concentrated in the provenance record and the definitions-as-data discipline rather than in
story count.

## Cross-cutting stories

Nine of the 28 span three or more units. These are where an integration contract has to be right, and
they are worth naming because a story that spans units is a story no single unit's tests fully cover.

- **`US2.2` — the distribution** spans U6 (produces the runs), U2 (owns the record format) and U9
  (renders the histogram). Three units, and the constraint that binds them is that every one of the at
  least twenty iterations is a **distinct** model call (`OC-1`) and that a failed call appears as an error
  outcome rather than vanishing.
- **`US2.3` — the governed answer with provenance** spans U6, U5 and U9. `VC-6`'s four parts — metric
  version, graph path, policy citation, lineage identifier — originate on U5's metric record, so U6 reads
  them rather than composing them and U9 renders them as footnotes. If any unit re-derives a provenance
  field, `VC-6` is satisfied in appearance only.
- **`US3.4` — failing loudly** spans U9 (exit statuses, the `FAIL` token, the failed-check count), U2
  (the token vocabulary) and U8 (which check failed and with what expected/observed values). `AC3.4.5`'s
  precedence — broken outranks not-demonstrated — lives in U9 and is the rule that stops this story
  colliding with `US3.6`.
- **`US4.1` — one command** spans U9, U1 (the documented command and the cost line in the README) and U2
  (the model client, since knowing the cost means knowing how many calls will be made).
- **`US4.3` — being told what is missing** spans U2, U6 and U9, and the split is unusual: `AC4.3.1` is a
  runner behaviour, while `AC4.3.2` to `AC4.3.4` are model-boundary behaviours the story itself records as
  living "inside the harnesses, not runner behaviours". They land in U2 because that is where the single
  model client lives.
- **`US1.1` — the six rates** spans U5 (the definitions), U8 (the `±1` percentage point reproduction, the
  ordering, the spread ratio) and U9 (the table). The numbers are produced once, in U5, and never
  recomputed downstream.
- **`US3.5` — holding up beyond the one question** spans U7, U6 and U9. Its span *is* the R-01 fix: the
  U9 leg — rendering the scored results inside the `VERIFICATION` section — is the consumer that did not
  exist before this stage. Two constraints bind that span: the U6 leg (`AC3.5.4`) runs only from U7's
  separate opt-in command, so the default run stays at `FR9.3`'s twenty-three model calls; and the U9 leg
  must handle an absent artifact, which is the normal case in a clean clone.
- **`US9.2` — free-form queries structurally confined** spans U6 (the one permitted general query tool),
  U5 (the other permitted SQL site) and U8 (the import-graph assertion and the SQL-construction scan).
  This story is checkable precisely because it spans units: the assertion is about the boundary between
  them.
- **`US9.5` — the reference implementation frozen until pinned** spans U8 (the pin) and U1 (the `ruff`
  **and `mypy`** exclusion that holds the freeze, at both the pre- and post-rename paths, lifted only in
  the change that lands the passing pin). It is the only story where an earlier unit must carry a
  configuration whose sole purpose is to protect a later unit's input — and `FR12.2` makes that protection
  a requirement rather than a courtesy: the pin "shall be in place before the file is modified in any way".

## Implementation order within each unit

Where the criteria imply an order inside a unit, it is recorded here. This is intra-unit sequencing, not
the inter-unit build order.

- **U1** — package skeleton and dependency manifest first, since nothing else in the project can be
  installed or tested before it; then the tool configuration **including the lint and type exclusion for
  the reference implementation at both its root path and its post-rename package path**; then the licence;
  the README last, because it quotes values other units produce. The exclusion is lifted only in the same
  change that lands U8's passing pin.
- **U2** — the run-record format before the model client, because the client's error outcomes are
  recorded through it. The output vocabulary is independent of both and can be done at any point.
- **U3** — the generator and its ground-truth manifest in the same pass, never as two passes; then the
  warehouse flattening; then the violation injector, which needs a valid world to make invalid. `US9.3`'s
  seed-ownership discipline is a property of the first step and cannot be retrofitted.
- **U4** — the formal model, then the shapes and gate, then traversal. This matches the story split
  (`US7.2` covers model and gate, `US7.3` covers traversal) and lets the gate be run standalone before
  traversal exists.
- **U5** — the definition registry, then the compiler, then the executor. The metric *record* shape must
  be settled with the registry rather than discovered at the executor, because `VC-6`'s four fields are a
  property of the definition.
- **U6** — either harness first; they share no code. The import-graph assertion of `US9.2` is written
  against the boundary, so it comes after both exist.
- **U7** — author the question set first (`AC3.5.1`–`AC3.5.3`, `AC3.5.5`), which needs no harness, no
  model and no credentials; then the scored-result artifact format including its run identifier and date,
  which U8 and U9 both consume and both need a fixture of before they can be tested; then the separate
  opt-in, marker-gated scoring command (`AC3.5.4`), which is the only part needing U6 and the only part
  that spends anything.
- **U8** — **the reference-spike pin first**, and this one is not a preference: `AC9.5.1` requires the
  pin's commit to be an ancestor of every commit that modifies the reference implementation, including the
  two moves `AC9.5.4` exempts from the freeze. So the pin precedes the rename and the load-bearing comment,
  and it needs neither — `AC9.5.5` keeps the file unimported and the check runs it as a subprocess by path.
  It also lifts the exclusion constraining U1's tooling, depends on nothing, and is cheap and
  interpreter-independent. Then the manifest zero diff, then run-to-run identity, then the negative
  controls, then the distribution report, then the well-formedness assertion over U7's results — which is
  written to report `SKIPPED` when that artifact is absent, since a clean clone will not have one. Each
  negative control is written alongside the check it proves, never batched at the end.
- **U9** — the report composer's seven sections before the runner's orchestration, so the runner sequences
  something that already renders; the evaluation subsection inside `VERIFICATION` comes with that section,
  including its absent-artifact line. The exit-status register and its precedence rule come with the
  orchestration. **Both output paths — terminal and piped — are built together**, not one then the other,
  because the terminal-detection decision drives both colour and progress behaviour and testing one path
  proves nothing about the other.

## Assumptions & Open Questions

- **A1 — `NFR10`, `NFR11` and `NFR12` are not mapped here.** They are recorded `Deferred` to NFR
  Requirements in `../user-stories/traceability.json` and have no story to map. Once that stage resolves
  them they will attach to units — most likely U2 and U9, since two of the three concern the output
  surface.
- **A2 — U9's leg of `US3.5` has no upstream layout.** The scored results render inside the existing
  `VERIFICATION` section rather than as an eighth section, so no confirmed criterion is broken — `FR9.2`,
  `AC4.1.7` and `../refined-mockups/interaction-spec.md` all still describe seven sections and need no
  amendment. What is unspecified is the subsection's internal layout, and that belongs to Functional
  Design.
- **A3 — Primary/spans assignment is judgement, not derivation.** The component catalogue fixes which
  component holds which behaviour; which *unit* owns a story that touches three of them is an editorial
  call. **`US4.3` → U2 is the clearest example, and its reason needs stating accurately**: the story's own
  INVEST note says `AC4.3.2`–`AC4.3.4` are model-boundary behaviours "inside the harnesses, not runner
  behaviours" — and *harnesses* is U6, not U2. Those criteria land in U2 because that is the unit holding
  `ModelClient`, which is a units-generation placement decision (`Q3`), not something the note says. The
  note correctly rules out U9; it does not choose between U2 and U6.
- **A4 — Four stories gate on the undecided warehouse query engine** (`US6.1`, `US7.1`, `US8.1`, and
  `US1.1` through the executor). Their primary units are assigned; their completability is not this
  stage's to assert.

## Sources

- `../user-stories/stories.md` — all 28 items, their requirement links, their `Depends on` rows and their
  INVEST notes; `AC3.4.1`–`AC3.4.5`, `AC3.5.1`–`AC3.5.5`, `AC4.3.1`–`AC4.3.4` quoted directly.
- `../user-stories/traceability.json` — the 93 upstream identifiers and the three `Deferred` rows.
- `../domain-design/components.md` — which component holds which behaviour, and its review finding R-01.
- `../requirements-analysis/requirements.md` — `FR8.6`, `FR11.1`–`FR11.4`, `FR9.7`, `FR9.8`.
- `../refined-mockups/interaction-spec.md` — the seven specified output sections.
- `unit-of-work.md` and `unit-of-work-dependency.md` — the units and edges this map assigns against.
- `aidlc/spaces/default/memory/team.md` — the reference-spike freeze and the per-layer
  definition-of-done practice that the intra-unit ordering above follows.
