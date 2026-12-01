# Risk and Sequencing Rationale — MeaningGate

Why the ten **Bolts** — each one build pass over a piece of the work, ending in something that runs — are in
the order they are in, and what that order cannot fix.

## No scoring model was used, and that is a decision rather than an omission

A **WSJF**-style ranking — Weighted Shortest Job First, from Reinertsen's cost-of-delay work and carried into
SAFe, where a sequence score is value plus time criticality plus risk reduction, divided by job size — earns
its keep when many independent items compete for a scarce team, and the ordering is genuinely unobvious.

Neither condition holds here. The dependency topology is a chain of eight depths with a single fork, so eight
of nine unit positions are fixed by what depends on what. The one genuine choice the graph offers — building
`foundations` and `synthetic-data` concurrently — is unavailable because there is one operator. A score
computed over that would produce numbers that agree with the graph and then be cited as though they had
decided something.

So the sequencing heuristic here is **dependency order, with one exception taken for a confirmed criterion and
one mitigation pulled forward for the top risk.** Both are below.

## The one deviation from topological order

**Bolt 2 pulls the reference-spike pin out of `verification` (U8, depth 6) and runs it second.**

`FR12.2` requires the reference implementation's output to be pinned by digest before the file is modified in
any way. `AC9.5.1` states the same requirement as repository history: the pin's commit must be an ancestor of
every commit that touches the file. The `ReferenceDenialRateSpike` component depends on nothing at all, but it
sits inside a unit at depth 6 because that is where verification work naturally groups.

A purely topological reading therefore schedules the pin seventh of ten — after `packaging` has already had to
configure `ruff` and `mypy` around a file it must not touch, and after six Bolts' worth of opportunity to edit
it. That would satisfy the graph and violate the criterion.

It runs second rather than first because its own verification is a *test*, and `pytest` does not exist until
`packaging` lands. First possible position, therefore second.

**What the freeze costs while it holds.** Between Bolt 1 and Bolt 2, the reference file cannot be linted,
formatted, refactored, reflowed or import-reordered. `packaging` must exclude it from both `ruff` and `mypy`,
at its current root path and at a glob covering where it will land after the rename — because the rename
itself is exempt from the freeze but must still follow the pin. The cost of this deviation is two Bolts of
awkward tooling configuration; the cost of not taking it is that a lint autofix silently shifts all six
published rates by 1.3 to 2.2 percentage points and the spread from 3.4× to 3.0×, with nothing to catch it.

## The top risk, and why sequencing cannot solve it

**The risk: the ungoverned agent fails to fail.**

`VC-7` makes it a success criterion that the ungoverned agent's confusion arise from a realistically ambiguous
schema modelled on real payor naming, rather than from a rigged trap. If the schema is too clear, there is no
confusion and no contrast. If it is rigged, the contrast is manufactured and the demonstration proves nothing.
The honest road is narrow and it is the one the project committed to.

**Why it cannot be moved earlier.** The risk is observable only at **Bolt 7 of 10**. Whether an agent is
genuinely confused requires the agent, which requires the model client (Bolt 3), the warehouse (Bolt 4), and —
for the governed side of the comparison — the ontology and semantic layer (Bolts 5 and 6). No reordering
reaches it sooner, because every prerequisite is a genuine dependency rather than a convenience. This is a real
limitation of a strictly bottom-up sequence and it should be stated rather than glossed: **the project's
largest uncertainty resolves seven tenths of the way through the build.**

**What sequencing can do instead — three mitigations, all available earlier.**

1. **`AC6.1.3`'s human sign-off moves into Bolt 4** rather than being deferred to the verification Bolt. The
   column register and its ambiguity classification are built in Bolt 4; that is the moment a person can read
   the schema dump beside the register and judge whether the naming is realistically ambiguous. Doing it there
   means the judgement precedes three more Bolts of construction on top of it, instead of arriving after them.
2. **`OQ1` must be settled before Bolt 4 completes.** The sign-off requires naming the source consulted, and
   no source for real payor column-naming conventions exists in this workspace. Public X12 837/835 and CMS or
   NUCC documentation is the current proposal; it is not yet confirmed. This is a human-owned prerequisite with
   a Bolt-4 deadline, not a Bolt-7 one.
3. **An optional early probe is available and is not scheduled.** After Bolt 4 the warehouse and schema dump
   exist; a throwaway spike could hand that dump to a model with one general query tool and observe whether it
   is confused, three Bolts before the real harness. It is not in the plan because it costs live model calls
   for a result that the real harness will produce anyway, and because a throwaway probe is exactly the
   walking-skeleton move the team declined. It is recorded here so that the option is visible if Bolt 4's
   sign-off leaves anyone uneasy.

**What happens if the risk materialises.** Nothing breaks. `VC-5` and `FR8.6` make the ungoverned result a
measurement reported as a finding rather than a check that passes, the affirmed practice states that
non-degeneracy is "reported as a finding rather than triaged as a defect", and the exit-status register has a
dedicated status `2` meaning the thesis was not demonstrated. A well-behaved ungoverned agent therefore
produces an honest negative result and a green suite.

This is worth being precise about, because it is easy to mistake for reassurance. The project cannot be
**embarrassed** by this outcome — no test goes red, no claim is falsified, nothing was rigged. It can be
**disappointed** by it: ten Bolts of work would have produced a demonstration whose headline contrast is
absent. The structural accommodation protects the project's honesty, not its usefulness.

## The other three risks considered, and where they land

These were the alternatives offered; each is real and each is handled by the sequence rather than by
reordering it.

- **The governed answer being wrong.** Handled at Bolt 9 by `VC-1`'s zero diff against the ground-truth
  manifest, comparing two genuinely independent paths — the manifest is emitted during generation, and an
  import-graph assertion proves the emitter cannot reach the path it validates. The risk is low precisely
  because the oracle was designed to be independent, and Bolt 4 delivers that oracle five Bolts before the
  check that uses it.
- **Determinism breaking.** Partly realised already: the query engine was measured producing 21, 22 and 24
  distinct row orderings across three thirty-run trials at this project's own scale. That is why every compiled
  query must carry an `ORDER BY` over a unique key, with a negative control, from Bolt 6 onward, and why money
  columns are integers. The residual risk is that some other non-determinism goes unnoticed; Bolt 4's
  byte-identical rerun check and Bolt 9's run-to-run identity assertion are the defences.
- **Clone-and-run failing elsewhere.** Deliberately placed **first**. Bolt 1's confidence hypothesis is exactly
  this, because every later Bolt assumes it and because `LC-2` is a confirmed success criterion. Testing it at
  Bolt 10 would mean discovering an environment problem after ten Bolts of work.

## What the sequence is optimised for, stated plainly

Not speed, and not early value — there is no deadline recorded and nothing is shippable before Bolt 7.

It is optimised for **each layer being verifiable before the next one depends on it**, which is the affirmed
practice restated as an order: implement the layer, then write and run its own assertions, before the next
layer begins. Two consequences follow, and both are deliberate:

- The first genuinely interesting output arrives late, at Bolt 7.
- Nothing is ever built on an unverified foundation, so a defect found at Bolt *n* is a defect in Bolt *n*.

For a project whose distinguishing property is that it checks itself, that trade is the right one.

## Sources

- `../units-generation/unit-of-work-dependency.md` — the 27-edge topology, its eight depths and single fork,
  and the parallel opportunity recorded as forgone.
- `../units-generation/unit-of-work.md` — `ReferenceDenialRateSpike`'s empty dependency list, and the U8
  intra-unit ordering note that the pin comes first.
- `../requirements-analysis/requirements.md` — `FR12.2`, `FR4.5`, `FR8.6`.
- `../user-stories/stories.md` — `AC9.5.1`, `AC9.5.2`, `AC9.5.4`, `AC6.1.2`, `AC6.1.3`, and `OQ1`.
- `../../ideation/feasibility/constraint-register.md` — `VC-1`, `VC-5`, `VC-7`, `TC-7`, `LC-2`, `OC-3`.
- `../contract-design/contract-summary.md` and `engine-verification.py` — the measured ordering instability and
  the committed evidence for it.
- `aidlc/spaces/default/memory/team.md` — the bottom-up order, the declined walking skeleton, the per-layer
  definition of done, and the measured 1.3-to-2.2-point consequence of disturbing the reference file.
- `delivery-planning-questions.md` — `Q4`'s confirmed top risk.

## Assumptions & Open Questions

- **A1 — The top risk resolves at Bolt 7 and no sequence fixes that.** Stated above rather than mitigated,
  with three earlier mitigations and one declined probe recorded.
- **A2 — `OQ1` is a human-owned prerequisite with a Bolt-4 deadline.** Currently a proposal, not a resolution.
- **A3 — No cost-of-delay input exists**, so even had a WSJF score been wanted, its time-criticality term
  would have been invented. No deadline, no external commitment and no competing initiative is recorded
  anywhere upstream.
- **A4 — The deviation at Bolt 2 splits a unit across two Bolts.** The unit-level topology does not anticipate
  that; Bolt 9's definition of done excludes what Bolt 2 delivered.
