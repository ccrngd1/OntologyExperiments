**Collaborator:** aidlc-design-agent

## Contribution

Reviewed for user experience and persona fidelity against the four upstream design artifacts. The
draft is good work: the reader-facing groups US1–US4 follow the confirmed information order, the
wrong-answer-before-right-answer inversion survives intact, and US9 is an honest home for work no
persona wants. What follows is where the stories do not faithfully carry the designed experience,
where a criterion describes internal state instead of something a reader observes, and where the
personas fail to justify a design decision that depends on them.

### A. Persona fidelity

**A1. The builder exclusion holds. Three stories violate it anyway.**

The reasoning in `personas.md` is sound and I endorse it: the builder is the sole stakeholder, not a
user, and [Q6] already assigned builder-benefit work to a labelled constraint group. But the draft
then attributes to Sam three things Sam does not want:

- **US5.2** ("As Sam, I want the generated entities to be obviously fictional") — Sam does not
  run check-digit validation over synthetic National Provider Identifiers. `AC5.2.2` ("none passes a
  real check-digit validation") is a test, not an experience. This is `NFR12` / the `DC-1` forbidden
  rule wearing a persona's clothes.
- **US5.3** ("As Sam, I want the invalid data ... to come from the generator too, so that the demo's
  rule about generated-only data holds without exception") — the benefit clause is a rule about the
  repository, not a benefit to a reader. Nobody evaluating a demo wants a violation-injection mode;
  `US3.3` is where the reader meets its output, and `AC3.3.6` already asserts the provenance.
- **US7.2** is borderline. `AC7.2.1`/`AC7.2.2` are inspectable by a source-reading sceptic, so I
  would keep it, but the goal clause is honest only if reframed: Sam does not want an ontology, Sam
  wants to be able to establish that "governed" is machine-enforced. Rewriting the **I want** as
  *"to be able to confirm that the domain's constraints run as a gate rather than living in prose"*
  costs nothing and stops the story claiming Sam has an appetite for OWL.

Recommendation: move `US5.2` and `US5.3` into US9 as `US9.6` and `US9.7` with their criteria
unchanged and a `Rationale` row each, exactly as `US9.1`–`US9.5` are structured. The draft's own
preamble says work existing for the builder's benefit is "recorded as structural constraints rather
than dressed as something a person wants" — these three are the exceptions to that rule and the
inconsistency is visible on one read.

**A2. Sam is a genuine persona, on the only test that matters — but one of Sam's five stated reasons
for existing has no criterion.**

The test of a persona is whether it changes decisions, and Sam demonstrably does: `AC2.2.4`,
`AC3.1.2`, `AC3.1.3` and `AC6.1.4` exist for no other reader. So Sam is a modelling device rather
than a mode in costume, and the draft's own honesty about that in its Assumptions is the right
handling. One defect: `personas.md` lists five reasons Sam exists, and the fifth — *"A cache may
replay recorded distinct runs but may never manufacture variance"* — is carried by no story and no
criterion. `AC4.3.4` covers the forbidden direction (`FR7.7`, no cached-as-live substitute on a live
path) but not the permitted one, and `OQ4` in the requirements records that where a cache lives and
what scrub it gets is unresolved.

This matters more than a missing criterion usually would, because the cache is the only mechanism by
which a reader without credentials could ever see the two-agent contrast — and `AC4.3.1` implies
there is none in this boundary (the full command fails and points at the model-free path). So either:

- the boundary contains no replay cache, in which case drop the fifth bullet from P2's "Why this
  persona exists" and state plainly in P1 that Dana-without-credentials sees the six-rate evidence
  and never the contrast; or
- it does, in which case it is a reader-facing surface with zero stories.

Either way, carry `OQ4` into the stories' open questions. Right now the two artifacts in this
directory disagree about whether a whole path exists.

**A3. Neither persona has any accessibility characteristic, which leaves the sketch's accessibility
design unjustified and therefore first in line to be cut.**

This is the sharpest persona gap. The concept sketches made three deliberate design choices for a
reader who cannot see the output as a shape — no meaning carried by colour or position, a summary
line as the histogram's spoken equivalent, text section boundaries — and nothing in either persona
gives those choices a person. A reviewer at Construction who reads `personas.md` will find two
sighted, high-tech-comfort readers and conclude that the summary-statistics line beside a histogram
is redundant precision. That is precisely the deletion the sketch argued against.

Recommendation — add to P1 under "Context that matters for the design", one paragraph:

> Some readers reach this output through a screen reader, a braille display, or a monochrome or
> high-contrast terminal, and some pipe it to a file or paste it into a ticket where colour does not
> survive. Nothing in the output should depend on being seen as a shape. This is why the
> comparison table's verdicts are words, why the distribution's summary-statistics line is the
> histogram's equivalent rather than extra precision beside it, and why every section boundary is
> text. [assumption — inferred from the audience being external readers on unknown terminals, not
> observed]

**A4. The claim that the personas never conflict is too comfortable, and one conflict is already on
record upstream.**

`personas.md` closes with "Nothing in the confirmed design actually puts them in conflict, which is
itself a sign the design is sound." They do conflict, in exactly one place: `NFR6`'s floor of twenty
distinct live model calls is what Sam needs to believe the distribution, and it is what makes the
re-run Dana would do casually cost twenty-three calls and three to five minutes a second time. The
`user-flow.md` open questions already record this ("Flow 2 assumes running the demo twice is cheap
enough to be casual. With 20 or more ungoverned model calls per run, it may not be"). Replace the
closing claim with the conflict and its resolution — Sam wins per the stated priority, and the cost
is accepted — rather than asserting an absence a reader can falsify from the upstream artifact.

**A5. `US1.2` posits a presenting mode and then measures nothing about it.**

Its benefit clause is "so that I can show just the thesis to someone in thirty seconds". That is a
third human in the room and a measurable claim, and the inception rules bar unmeasured thresholds.
`AC1.2.1`'s "nothing else runs" is close but incidental. Either add a criterion — *the dedicated
command completes in under N seconds on the documented environment, makes no model call, and its
output fits within one screen of 24 lines* — or strike "in thirty seconds" from the benefit clause.
I prefer the criterion: over-the-shoulder presentation is a real use of this artifact and a six-line
table plus a spread line is the one part of the demo that can survive it.

### B. Journey coverage: two of the three designed flows are not carried

**B1. Flow 3 — the demo's own thesis failing honestly — has no story at all.**

`user-flow.md` designs it deliberately ("A demo with no path for its own thesis failing is a demo
that will quietly fake it"), `FR8.6` requires the distribution be reported against a stated
expectation *with no verdict*, `NFR7` records the expectation, and `team.md` calls the outcome "a
separately labelled thesis expectation, reported as a finding rather than triaged as a defect". No
story in the draft covers any of it. Worse, `traceability.json` records `FR8.5`, `FR8.6` and `NFR7`
as `"status": "OK"` against `US2.2` — and none of `AC2.2.1` through `AC2.2.5` mentions an
expectation, an expected-versus-observed comparison, or the absence of a verdict. That is a coverage
claim with nothing behind it, and it is the one claim in the set that hides the demo's honesty
mechanism.

Recommended new story, reader-facing, in US3 where the honesty mechanisms live:

> **US3.6 — An honest negative result when the contrast does not appear**
>
> **As** Dana, **I want** a run in which the ungoverned agent happens to answer well to say so
> plainly, **so that** I can trust what the demo tells me when it does show a contrast.
>
> | | |
> |---|---|
> | Priority | Must Have |
> | Requirements | FR8.5, FR8.6, FR9.2 |
> | Depends on | US2.2, US3.4 |
> | INVEST note | Fine-grained deliberately: this is the beat a demo would most readily delete. |
>
> - **AC3.6.1** — **Given** any completed run, **When** I read the distribution's report line,
>   **Then** it states the expectation set before the run (at least five distinct answer values
>   across twenty runs, and a spread of at least five percentage points) alongside what was observed.
>   *(Observable target: NFR7.)*
> - **AC3.6.2** — **Given** that line, **When** I look for a verdict, **Then** it carries neither
>   `PASS` nor `FAIL` and no other pass/fail token, and the run's exit status does not depend on it.
> - **AC3.6.3** — **Given** a run whose observed distribution falls short of the expectation,
>   **When** I read the output, **Then** it states in prose that on this schema the ungoverned path
>   did not diverge, the governed answer still verified against ground truth, and the missing
>   element is the contrast rather than the correctness.
> - **AC3.6.4** — **Given** a degenerate distribution in which one bucket holds every run, **When**
>   the histogram renders, **Then** it renders without collapsing or misaligning, and the summary
>   line reports the count of distinct answers as observed.
> - **AC3.6.5** — **Given** that same run, **When** it exits, **Then** its status is zero, because a
>   well-behaved ungoverned agent is a finding rather than a defect.

`AC3.6.5` is the criterion that stops the honest negative result being quietly converted into a red
build, and it needs to be read against `AC3.4.3`/`AC3.4.4` so the two exit-status rules do not
collide.

**B2. The upstream sketch is wrong on one line, and the stories inherit the error by silence.**

`wireframes.md` § 6 prints `Ungoverned distribution non-degenerate. PASS   14 distinct / 20` inside
the verification block. That directly contradicts `FR8.6` and the affirmed practice. I am flagging
my own discipline's artifact: the sketch predates the requirement and the requirement is right. If
the stories say nothing, Construction will implement the block as drawn, because the sketch is the
only place the block's layout exists. `AC3.6.1`/`AC3.6.2` above are the fix; the lead should also
note in the stories' open questions that the sketch's verification block needs this line corrected
at Refined Mockups.

**B3. Flow 2 — the sceptical re-run — is not carried, and the comparison table makes a promise
nothing verifies.**

`US3.2` covers three governed runs *inside one invocation*, which is `NFR2` faithfully. Flow 2 is a
different experience: run the same command twice, compare. The comparison table's `Reproducible?`
row tells the reader "yes (identical across runs)", and that is the single claim a sceptic will test
first, by the cheapest available means. No criterion in the set asserts cross-invocation identity of
the governed answer, and no criterion gives the reader what they need to make the comparison
meaningful — the seed and the question are shown in the sketch's header and progress lines
(`(seed 42)`, `Question: "..."`) and appear in no acceptance criterion.

Recommended additions:

- **AC3.2.4** — **Given** two separate invocations at the same seed with the same question, **When**
  I compare their governed answers, **Then** they are identical character for character.
- **AC4.1.6** — **Given** the run header, **When** I read it, **Then** it states the question
  verbatim and the seed, so a second run can be compared against this one and so I can see that both
  harnesses were asked the same thing.

`AC4.1.6` also makes `AC8.1.4` ("both receive the same question text") observable rather than an
assertion about internals. If cross-invocation identity turns out not to be achievable — the
governed answer is still model-generated, even over typed tools — then the table's `Reproducible?`
row is overclaiming and that is a finding worth surfacing now rather than at Build and Test. I am
raising the experience promise, not adjudicating its feasibility; that is the developer's and
quality's call.

### C. Criteria that describe internal state where the reader has an experience

**C1. The tool-surface disclosure lines are the most visible element of the whole contrast, and no
criterion covers them.**

The sketch puts a line at the head of each harness's section: `Tool available: execute_sql(query)
Definitions available: none` and `Tools available: query_metric, traverse_graph, search_policy /
Definitions: governed semantic layer`. For a reader who will never open the source, that pair of
lines *is* the experiment — it is where the asymmetry stops being a claim and becomes visible.
`AC8.1.1` and `AC8.1.2` instead assert what the harness can reach, which is true, necessary, and
invisible.

- **AC8.1.5** — **Given** the output's ungoverned and governed sections, **When** I read each
  section's opening line, **Then** it names the tools that harness had and what definitions were
  available to it, and the two lines differ in exactly the way the experiment intends.

**C2. `AC3.4.1` uses the ambiguous language the inception rules bar.**

"the failed check is marked clearly" has no pass/fail edge. The sketch is concrete and the criterion
should borrow from it:

> **AC3.4.1** — **Given** a run in which a verification check fails, **When** the output is
> produced, **Then** that check's line carries the token `FAIL`, the expected and observed values
> appear as separate labelled lines indented beneath it, and a closing line states the count of
> failed checks.

The same treatment applies to `AC3.1.1`'s "reports the difference" — the sketch shows per-field
`expected` / `observed` pairs, and the criterion should say so.

**C3. `AC2.1.3` cites the wrong requirement, and the accessibility properties have no home at all.**

`NFR14` is "All output is plain ASCII; the comparison table renders in an 80-column terminal".
`AC2.1.4` and `AC4.1.5` are genuinely `NFR14`. `AC2.1.3` — verdicts in words rather than by colour
or symbol alone — is not `NFR14`, and checking the requirements confirms no NFR carries it, nor the
histogram's spoken equivalent, nor text section boundaries. Those three properties were designed at
Rough Mockups and lost between there and Requirements Analysis.

Per the confirmed [Q4] split they belong here as criteria, because all three are observable
behaviour rather than environmental. Recommended:

- Drop the `NFR14` tag from `AC2.1.3` and replace it with `*(Observable target: accessibility of a
  text surface — see the concept sketches, "Reading the output without a screen".)*`
- **AC2.2.6** — **Given** the distribution, **When** I read it with the histogram's bars ignored
  entirely, **Then** the summary-statistics line still carries the range, the median, the count of
  distinct answers and the number of runs, so nothing is knowable only from the bar shapes.
- **AC4.1.7** — **Given** the output, **When** I scan for section boundaries, **Then** each section
  opens with a text header naming that section, and no section is distinguished only by blank lines,
  indentation or colour.
- In the stories' Assumptions, record that no NFR covers screen-reader accessibility of the text
  surface and that this is a gap for the NFR Requirements stage to close. `AC2.2.6` is the criterion
  that makes the sketch's argument survive contact with a reviewer who thinks the summary line is
  redundant.

### D. States the design has to work in and the stories do not cover

My discipline's checklist is empty, loading, success, error, and partial or edge. Loading is well
covered (`AC4.1.4`), success and error are covered (`US3.4`, `US4.3`). Two gaps and one narrow
promise:

**D1. There is no reader-facing rendering for an undefined metric.** `AC7.1.11` correctly requires an
explicit undefined where the population is empty, and `team.md` is emphatic that the presentation
layer "cannot read a number out of it without deciding what to render". Nothing decides. What does
the comparison table's `Denial rate` cell contain when the governed metric is undefined — a blank, a
dash, `0.0%`, or a word? A blank cell is the empty state the sketch's own wireframing checklist
forbids, and `0.0%` is the exact failure the practice exists to prevent.

- **AC2.1.5** — **Given** a governed metric whose eligible population is empty, **When** the
  comparison table renders that row, **Then** the cell states `undefined (no eligible population)`
  in words rather than a blank, a dash, a zero, or a symbol, and the verification report names the
  metric that was undefined.

**D2. Error outcomes in the distribution have nowhere to go.** `AC2.2.5` correctly requires a failed
model call to appear as an error outcome. An error has no numeric answer, so it cannot sit in a
histogram bucket — and if the summary statistics are computed over seventeen successful runs out of
twenty while the header says twenty, the median silently misrepresents its own population. That is
the bias `VC-5` exists to prevent, arriving through the presentation layer instead of the data.

- **AC2.2.7** — **Given** a distribution containing error outcomes, **When** it renders, **Then**
  the error outcomes appear as a labelled row outside the numeric buckets with their count, and the
  summary-statistics line states the number of successful runs the statistics were computed over.

**D3. The 80-column promise covers only the table.** `AC2.1.4` and `NFR14` both scope 80 columns to
the comparison table. The reader's terminal is 80 columns for the governed answer's footnoted prose,
the reference block, the histogram and the progress lines too, and the governed answer as sketched is
the longest continuous prose in the output. I am not adding this silently, because widening `NFR14`
is a requirements change: recommend the lead either add a criterion on `US4.1` that no output line
exceeds 80 characters, or record in the stories' open questions that `NFR14` deliberately scopes the
80-column guarantee to the table and the rest may wrap.

### E. The cost estimate is at the wrong moment for the decision it informs

Dana's stated pain, in the draft's own words, is not being "surprised by a wait or a bill", and
`AC4.1.2` puts the estimate in the run header before work begins. That serves the wait. It does not
serve the bill: by the time the header prints, the reader has already committed the twenty-three
calls, and the sketch shows no confirmation step between the header and the first progress line. The
one place the estimate would change a decision is the README, before anything runs — and `FR10.1`
lists pitch, prerequisites and run instructions, with no mention of cost.

- **AC4.2.6** — **Given** the README, **When** I read the prerequisites, **Then** they state the
  number of model calls the full run makes and its approximate duration, alongside the model-access
  requirement and the interpreter floor.

This costs one README line and is the difference between an estimate that informs a choice and one
that narrates a fait accompli. It is also a requirements gap rather than a story gap, so record it
against `FR10.1` in the open questions.

### F. Where I found the draft right and would resist a later change

Recorded so a downstream reviewer does not "improve" these: the comparison table before either
answer in full (`AC2.1.1`), the ungoverned answer before the governed one, the model-free path as the
documented first step (`AC4.2.2`), the representative run labelled as one run among the distribution
and never as the result (`AC2.2.4`), `US9` as a labelled constraint group rather than fake stories,
and the six definitions as six criteria on one story. Each of those is a decision that looks
arbitrary from downstream and is load-bearing from here.

## Positions

- AGREE: Excluding the builder as a persona and routing builder-benefit work into `US9` as labelled
  constraints — the builder is the sole stakeholder, not a reader, and a fake "as a builder" story
  would misrepresent an import-graph assertion as something a person wants.
- AGREE: Sam is a genuine persona rather than a mode in costume, because Sam changes design
  decisions that Dana would not produce — `AC2.2.4`, `AC3.1.2`, `AC3.1.3` and `AC6.1.4` exist for no
  other reader.
- AGREE: The confirmed information order is carried faithfully into `AC2.1.1`, `AC2.2.x`, `AC2.3.x`
  and `US4.2` — including the deliberate inversion of showing the wrong answer first, which is the
  design decision most likely to be "corrected" downstream.
- AGREE: The dual grouping ([Q2]) works, and reader-facing US1–US4 read as experiences rather than
  as features with a persona bolted on.
- AGREE: Recording the six non-independent dependencies openly instead of claiming INVEST
  compliance — the build order is genuinely bottom-up and pretending otherwise would mislead
  Delivery Planning.
- OBJECT: `US5.2` and `US5.3` are structural constraints attributed to Sam, which contradicts [Q6]
  and the draft's own preamble; Sam does not run check-digit validation or want a violation-injection
  mode, and both belong in `US9`.
- OBJECT: Flow 3 — the demo's own thesis failing honestly — has no story, so `FR8.6`'s no-verdict
  rule, `FR8.5` and `NFR7` are uncovered while `traceability.json` records all three as `OK` against
  `US2.2`; that is a coverage claim with no criterion behind it.
- OBJECT: The stories leave the concept sketches' `PASS` verdict on the ungoverned-distribution line
  uncorrected, so the one artifact carrying that block's layout still contradicts `FR8.6` and
  Construction will build it as drawn.
- OBJECT: Flow 2 is not carried — `US3.2` covers repetition inside one invocation only, while the
  comparison table's `Reproducible?` row makes a cross-invocation promise no criterion verifies and
  no criterion gives the reader the seed or question needed to test.
- OBJECT: The tool-surface disclosure lines, which are what makes the asymmetry visible to a reader
  who never opens the source, have no acceptance criterion; `AC8.1.1` and `AC8.1.2` assert internal
  reachability instead of the observable line.
- OBJECT: `AC3.4.1`'s "marked clearly" is exactly the ambiguous language the inception rules bar,
  when the sketch already supplies observable tokens (`FAIL`, labelled expected/observed lines, a
  failed-check count).
- OBJECT: `AC2.1.3` mis-cites `NFR14` (which is ASCII plus an 80-column table), and the sketch's
  three accessibility properties have no requirement, criterion, or persona behind them — so the
  reasoning the brief asked me to check for is preserved in `AC2.2.3` as a shape but lost as a
  justification, and the summary-statistics line is undefended against deletion as redundant.
- OBJECT: Neither persona carries any accessibility characteristic, which leaves those design
  choices looking like ceremony to the next reader of `personas.md`.
- OBJECT: `personas.md`'s closing claim that nothing puts Dana and Sam in conflict is contradicted by
  `user-flow.md`'s own open question — `NFR6`'s twenty live calls are what make Sam's re-run
  expensive for Dana.
- OBJECT: There is no reader-facing rendering for an undefined metric or for error outcomes inside
  the distribution, so `AC7.1.11`'s explicit undefined and `AC2.2.5`'s error outcome both stop at the
  data layer and the presentation layer is free to print a blank, a zero, or a median over an
  unstated population.
- OBJECT: P2's fifth reason for existing — the replay cache — has no criterion anywhere, `OQ4` is
  open, and `AC4.3.1` implies the path does not exist, so `personas.md` and `stories.md` disagree
  about whether a whole reader path is in the boundary.
- OBJECT: `US1.2`'s "in thirty seconds" is an unmeasured threshold in a benefit clause, and the
  presenting mode it implies has no criterion for output length or run time.
