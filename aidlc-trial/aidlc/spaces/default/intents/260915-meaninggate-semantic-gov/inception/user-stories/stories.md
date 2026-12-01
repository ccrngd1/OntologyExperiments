# User Stories — MeaningGate (provisional working name)

Derived from `requirements.md`
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/inception/requirements-analysis/requirements.md`),
the personas in this directory, the affirmed team practices
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/inception/practices-discovery/team-practices.md`),
and the brownfield code knowledge base — its business overview and component inventory at
`aidlc/spaces/default/codekb/aidlc-trial/`, which establish that one 127-line reference script is
the only existing application code.

This is the **integrated** version. Three specialists reviewed the draft independently and blind to
each other (their contributions are in `contributions/`), and the human settled three judgement
calls the reviews raised — recorded as `[Q7]`, `[Q8]` and `[Q9]` in `user-stories-questions.md`.
Where a criterion below differs from the draft, the change is either a matter of fact the reviewers
established or one of those three resolutions.

Personas: **Dana** (prospective customer, primary) and **Sam** (sceptical evaluator).

Structure follows the confirmed plan [Q2]: groups US1–US4 are **reader-facing**, organised by what
someone experiences; groups US5–US8 are **build-facing**, organised by layer and matching the
confirmed build order; group US9 holds **structural constraints**, which are labelled as such
because no persona wants them [Q6]. Granularity is deliberately uneven [Q3] — fine where the domain
logic is intricate, coarse where the work is mechanical.

Every story is **Must Have**. All nine scope items were confirmed must-have, and no story here
reaches beyond that boundary. The `Priority` column is retained for the Delivery Planning decision
but carries no variation to report.

Acceptance criteria are Given/When/Then per the inception rules. Where a criterion encodes an
observable non-functional target it says so and names the requirement [Q4]. A criterion that can
only be settled by a person reading something is labelled **human review** rather than left looking
automatable.

## Measured reference figures used throughout

Every expected value below is measured, not inherited. The developer reviewer ran
`~/aidlc-trial/six-denial-rates.py` under both available interpreters:

| # | Definition | Committed rate | Denominator |
|---|---|---|---|
| 1 | Naive header grain with front-end rejections unioned in | 25.7% | 4,000 |
| 2 | Header grain, duplicates and reversals included | 22.8% | 3,696 |
| 3 | Line grain, patient responsibility plus duplicates and reversals counted | 20.3% | 5,600 |
| 4 | Line grain, excluding reversals and duplicates, keeping patient responsibility | 15.8% | 5,296 |
| 5 | Governed first-pass line denial rate v4.2 | 12.8% | 4,745 |
| 6 | Authorization-defect-only slice (CARC 197 family) | 7.6% | 4,745 |

5,904 rows over 4,000 claims. Spread 7.6% to 25.7% = **3.38x**. Definitions 5 and 6 **share the
denominator 4,745**. The `sha256` of the script's stdout is
`096eb20d63602fb9afe416947cd953906ab2313a237b26192231164d71783ee7`, and it is **byte-identical
under Python 3.9.25 and Python 3.12.13**, so the digest pin is genuinely interpreter-independent.

**Tolerance, per [Q8].** The per-rate band is **plus or minus 1 percentage point**, narrowed from
the confirmed 2 points because the measured adjacent gaps are 2.9, 2.5, 4.5, 3.0 and 5.2 points and
a 4-point-wide band overlapped three adjacent pairs. Alongside it, the ground-truth manifest is
extended to carry each definition's numerator and denominator, computed in the same generative pass,
and the semantic layer must reproduce those **exactly**. The exact check is the correctness oracle;
the plus-or-minus-1-point band survives only as the weaker claim that the generated world has the
reference world's shape.

**Exit statuses, per [Q9].** Three distinct statuses: **0** all good, **1** the demo is broken (a
verification check failed), **2** the thesis was not demonstrated (no divergence appeared).

---

## US1 — Seeing the thesis without a model

*Reader-facing. This is the first minute of the demo and the only part that needs no credentials.*

### US1.1 — Six definitions, one dataset, a large spread

**As** Dana, **I want** to see several defensible definitions of the same business metric produce
very different numbers over identical data, **so that** I can tell the problem is the definitions
rather than the model, before I have configured anything.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR4, FR4.1, FR4.3, FR4.4, FR4.5, FR12.3 |
| Depends on | US5.1, US6.1, US7.1 |
| INVEST note | Not independent — needs the generator, warehouse and semantic layer beneath it. Recorded rather than pretended away; the confirmed build order is strictly bottom-up. |

- **AC1.1.1** — **Given** a clean clone with dependencies installed and no model credentials
  configured, **When** I run the six-rate command, **Then** it prints all six denial-rate
  definitions with their computed rates and denominators, and exits zero.
- **AC1.1.2** — **Given** that output, **When** I read it, **Then** each of the six rows names the
  definition in domain terms (its grain, and what it includes or excludes) rather than by number
  alone.
- **AC1.1.3** — **Given** the six rates, **When** I compare the lowest with the highest, **Then**
  the spread ratio is at least 2.87 and at most 4.05, and the output prints the ratio explicitly so
  I do not have to compute it. *(The band is the plus-or-minus-1-point per-rate tolerance propagated
  onto 25.7% and 7.6%; the measured point value is 3.38x. `AC7.1.9` states the same band in the same
  numbers — the draft's "at least the confirmed ratio" and "within a band" were two different tests
  of one number, and neither named a value.)*
- **AC1.1.4** — **Given** the same command run a second time, **When** I compare the two outputs,
  **Then** they are byte-identical. *(Observable target: NFR1.)*
- **AC1.1.5** — **Given** no model credentials and no network access to a model provider, **When**
  the command runs under a guard that raises on any attempt to construct a model client or open a
  socket to the provider, **Then** the command completes, exits zero, the guard is never triggered,
  and no credential error is reported. *(Observable target: NFR8. The draft asserted the absence of a
  call with no seam to observe it, which was satisfied by reading the output and seeing no error.)*

### US1.2 — Reaching it two ways

**As** Dana, **I want** the six-rate comparison available both on its own and inside the full run,
**so that** I can show just the thesis to someone over their shoulder, or see it in context.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR4.4, FR4.5, FR9.2 |
| Depends on | US1.1, US4.1 |
| INVEST note | Small once US1.1 and the runner exist. |

- **AC1.2.1** — **Given** the dedicated command, **When** I run it, **Then** the six-rate output is
  produced and nothing else runs.
- **AC1.2.2** — **Given** the full run, **When** it completes, **Then** the same six-rate output
  appears as its final section.
- **AC1.2.3** — **Given** both invocations over the same generated world, **When** I compare the
  six rates in each, **Then** they are identical.
- **AC1.2.4** — **Given** the dedicated command on the documented environment, **When** I run it,
  **Then** it completes within 60 seconds, makes no model call, and its complete output fits within
  24 lines of 80 columns. *(This replaces the draft benefit clause's unmeasured "in thirty seconds",
  which the inception rules bar. Over-the-shoulder presentation is a real use of this artifact, so
  the claim is kept and made measurable rather than struck.)*

---

## US2 — Watching two agents diverge

*Reader-facing. The demonstration proper.*

### US2.1 — The headline contrast in five seconds

**As** Dana, **I want** the two answers' key claims side by side at the top of the output, **so
that** I can grasp the divergence immediately and decide whether to read further.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR9.1, FR9.2, FR9.4, FR3.4 |
| Depends on | US8.1, US8.2, US4.1, US3.1 |
| INVEST note | Small. `US3.1` is a newly recorded dependency: `AC2.1.3`'s `Verified?` row reports the verifier's output. |

- **AC2.1.1** — **Given** a completed full run, **When** I read the output from the top, **Then**
  the comparison table appears before either answer in full.
- **AC2.1.2** — **Given** the comparison table, **When** I read it, **Then** it carries the two
  denial rates, the two dollar figures, the two root-cause conclusions, whether each answer is
  reproducible, and whether each is verifiable.
- **AC2.1.3** — **Given** the `Verified?` row, **When** I read it, **Then** the governed side states
  it was verified against known truth with no differences and the ungoverned side states it is not
  verifiable, both in words rather than by colour or symbol alone. *(Observable target: accessibility
  of a text surface — see the concept sketches, "Reading the output without a screen". The draft
  cited NFR14, which is plain ASCII plus an 80-column table and does not carry
  non-colour-dependence; no NFR carries it, which is recorded as a gap below.)*
- **AC2.1.4** — **Given** the comparison-table block, **When** I measure it, **Then** every line is
  at most 80 characters. *(Observable target: NFR14. "Fits without wrapping mid-cell" described the
  renderer's intent rather than a decidable property.)*
- **AC2.1.5** — **Given** a governed metric whose eligible population is empty, **When** the
  comparison table renders that row, **Then** the cell states `undefined (no eligible population)`
  in words rather than a blank, a dash, a zero, or a symbol, and the verification report names the
  metric that was undefined. *(Without this, `AC7.1.11`'s explicit undefined stops at the data layer
  and the presentation layer is free to print the `0.0%` the affirmed practice exists to prevent.)*

### US2.2 — The ungoverned answer as a distribution

**As** Sam, **I want** the ungoverned result presented as a spread across many independent runs,
**so that** I can tell the variance is a property of the agent rather than a selected screenshot.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR8.3, FR8.4, FR8.5, FR8.8, FR9.6 |
| Depends on | US8.1, US4.1 |
| INVEST note | Fine-grained deliberately: this is where a demo would most easily cheat. `US4.1` is a newly recorded dependency, for consistency with `US2.1` — the histogram and its rows are rendered by the runner. |

- **AC2.2.1** — **Given** a full run, **When** the ungoverned section is produced, **Then** it
  reports at least twenty runs. *(Observable target: NFR6.)*
- **AC2.2.2** — **Given** those runs, **When** I inspect the record, **Then** each carries its own
  answer, **the provider's own request identifier for that invocation**, the model, the temperature,
  its invocation timestamp and its reported token usage; **and** the count of distinct provider
  request identifiers equals the count of recorded iterations. *(The draft required only a distinct
  run identifier, which a locally minted `uuid4()` satisfies while the harness calls the model once
  and reuses the response twenty times — exactly the dishonesty the mandated distinct-call rule and
  the forbidden cache rule exist to prevent.)*
- **AC2.2.3** — **Given** the ungoverned section, **When** I read it, **Then** it shows a text
  histogram of the answer values and summary statistics (range, median, count of distinct answers).
- **AC2.2.4** — **Given** the ungoverned section, **When** I look for a single headline ungoverned
  answer, **Then** any representative run shown is labelled as one run among the distribution and
  never as the ungoverned result.
- **AC2.2.5** — **Given** a run in which a model call failed, **When** the distribution is
  reported, **Then** that iteration appears as an error outcome rather than being retried away or
  omitted, and any retries are visible in the record.
- **AC2.2.6** — **Given** the distribution, **When** I read it with the histogram's bars ignored
  entirely, **Then** the summary-statistics line still carries the range, the median, the count of
  distinct answers and the number of runs, so nothing is knowable only from the bar shapes.
  *(Observable target: accessibility of a text surface. This is the criterion that defends the
  summary line against being deleted downstream as redundant precision beside a histogram.)*
- **AC2.2.7** — **Given** a distribution containing error outcomes, **When** it renders, **Then**
  the error outcomes appear as a labelled row outside the numeric buckets with their count, and the
  summary-statistics line states the number of successful runs the statistics were computed over.
  *(Otherwise a median over seventeen successes is reported beside a header saying twenty, which is
  the `VC-5` bias arriving through the presentation layer.)*
- **AC2.2.8** — **Given** a response cache in use because live calls are unavailable, **When** the
  distribution is replayed from it, **Then** the cache holds at least as many distinct recorded
  provider request identifiers as there are reported iterations, and a replay that would reuse one
  recorded response for more than one iteration is refused with an error. *(Conditional on `OQ4`,
  which is open: whether a replay cache is inside this boundary at all is unresolved. If it is not,
  this criterion is void and `AC4.3.1` is the whole story for a reader without credentials. Recorded
  in the open questions below.)*

### US2.3 — The governed answer, with its provenance

**As** Sam, **I want** every claim in the governed answer to resolve to the thing that produced it,
**so that** I can check any individual assertion rather than trusting the whole.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR7.3, FR9.5, FR3.4 |
| Depends on | US8.2, US4.1 |
| INVEST note | `US4.1` is a newly recorded dependency, for the same reason as `US2.2`. |

- **AC2.3.1** — **Given** the governed answer, **When** I read its prose, **Then** every factual
  and causal claim carries an inline reference marker. **(Human review** — "every factual and causal
  claim" is not machine-detectable; `AC2.3.3` carries the automatable half.)
- **AC2.3.2** — **Given** those markers, **When** I follow each to the reference block, **Then**
  each resolves to a metric version, a graph path, a policy citation, or a lineage identifier as
  appropriate to the claim. *(Observable target: NFR4.)*
- **AC2.3.3** — **Given** the governed prose, **When** every numeric, percentage and currency token
  in it is located, **Then** each is immediately followed by a reference marker, and every marker
  resolves to a reference-block entry carrying all four provenance fields. *(The draft's "a figure
  with no marker — there is none" was the right claim without a decidable subject.)*
- **AC2.3.4** — **Given** the governed answer, **When** I read the root-cause conclusion, **Then**
  it is supported by a graph path and a policy citation rather than by assertion.

---

## US3 — Seeing the answer check itself

*Reader-facing. The honesty mechanism, and the part Sam will attack hardest.*

### US3.1 — Correct against a known truth, not against itself

**As** Sam, **I want** the governed answer compared against an independently produced record of
what is true, **so that** a zero difference means something.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR8.1, FR8.7, FR1.4, FR1.5 |
| Depends on | US5.1, US8.2 |
| INVEST note | Fine-grained deliberately: a tautological check is the single most likely way this demo could look rigorous and prove nothing. |

- **AC3.1.1** — **Given** a completed governed answer and the ground-truth manifest, **When** the
  verifier compares them, **Then** it compares every field the manifest records — the denial rate,
  the dollar figure, the root cause and the accountable party — reports per-field `expected` and
  `observed` values as separate labelled lines, reports the count of fields compared, fails the run
  on any non-zero difference, **and** fails the run if the count of fields compared is fewer than
  the count of fields the manifest carries. *(Observable target: NFR3. The draft was satisfied by a
  verifier that compares two fields, or that skips a field whose shape it cannot parse: the tautology
  can come from the comparison's scope, not only from its oracle.)*
- **AC3.1.2** — **Given** the manifest, **When** I trace how it was produced, **Then** it was
  emitted by the generator during generation and never by querying the warehouse or the semantic
  layer.
- **AC3.1.3** — **Given** a deliberately wrong metric definition substituted into the governed
  path, **When** the verifier runs, **Then** the difference is non-zero and the run reports
  failure — demonstrating the check can fail.
- **AC3.1.4** — **Given** the verification report, **When** I read the correctness line, **Then** it
  names what was compared against what, rather than only stating a verdict.

### US3.2 — The same answer every time

**As** Sam, **I want** to see the governed answer repeated and shown to be identical in the part
that governance actually controls, **so that** I can distinguish a stable result from a lucky one.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR8.2, FR9.3, NFR2 |
| Depends on | US8.2 |
| INVEST note | Fine-grained deliberately. Reworked by `[Q7]`: this story previously asserted character-for-character prose identity, which cannot hold at the temperature `NFR7` needs. |

**`[Q7]` resolution applied.** The identity claim is narrowed to the governed **claim set** — metric
values, versions, graph paths, policy citations, lineage identifiers — because that is what compiled
queries actually make reproducible. Prose identity is **reported as an observation**, not asserted.
This keeps `TC-5` (identical temperature on both harnesses) and `NFR7` (expected ungoverned
variance) intact. It claims less than `NFR2`'s current wording; see the open questions.

- **AC3.2.1** — **Given** a full run, **When** the governed harness executes, **Then** it runs three
  times.
- **AC3.2.2** — **Given** those three answers, **When** their extracted claim sets are compared —
  the denial rate, the dollar figure, the root cause, the accountable party, and the citation set
  behind each — **Then** the claim sets are identical, and any difference is reported as a failure.
  *(Observable target: NFR2, as reworded by `[Q7]`.)*
- **AC3.2.3** — **Given** the run header, **When** I read the model-call estimate, **Then** it
  accounts for all three governed runs alongside the ungoverned ones.
- **AC3.2.4** — **Given** the governed claim path exercised three times with no model access,
  **When** the resulting claim records are compared, **Then** they are identical, and this assertion
  runs in the default test command. *(Observable target: NFR2 under NFR8. Without this, `VC-2` has no
  home in the default suite at all, because `AC3.2.1` and `AC3.2.2` both sit inside the full run,
  which needs the credentials `NFR8` forbids the test command from needing.)*
- **AC3.2.5** — **Given** the recorded transcript of a live run's three governed answers, **When**
  the suite reads it, **Then** it asserts the transcript is well-formed and that the three extracted
  claim sets agree.
- **AC3.2.6** — **Given** the three governed prose renderings, **When** the run reports on them,
  **Then** it states as a labelled observation whether they were character-identical, carrying no
  pass/fail verdict token and not affecting the exit status. *(The reported half of `[Q7]`'s
  resolution: a wording difference is visible to Sam without failing the run.)*
- **AC3.2.7** — **Given** two separate invocations at the same seed with the same question, **When**
  I compare their governed claim sets, **Then** they are identical. *(The comparison table's
  `Reproducible?` row makes a cross-invocation promise, and re-running the command is the cheapest
  test a sceptic will reach for. `AC3.2.1`–`AC3.2.2` cover repetition inside one invocation only.)*

### US3.3 — A gate that demonstrably bites

**As** Sam, **I want** to see the semantic validation gate reject bad data and accept good data,
**so that** I know it is a real check rather than decoration.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR5.2, FR5.3, FR5.4, FR5.5, FR5.6, FR8.7, FR1.7 |
| Depends on | US7.2, US9.7 |
| INVEST note | Fine-grained deliberately: the gate is the beat most easily satisfied dishonestly. `US9.7` is a newly recorded dependency — `AC3.3.6` already required the violation worlds to come from the generator's injection mode, so the draft's declared dependency on `US7.2` alone made this story look buildable straight after the ontology. |

- **AC3.3.1** — **Given** a generated world containing only a denied line with no adjustment reason
  code, **When** the gate runs, **Then** it rejects, and the report names that violation shape.
- **AC3.3.2** — **Given** a generated world containing only patient responsibility typed as a
  denial, **When** the gate runs, **Then** it rejects, and the report names that violation shape.
- **AC3.3.3** — **Given** a generated world containing only a service date outside its coverage
  span, **When** the gate runs, **Then** it rejects, and the report names that violation shape.
- **AC3.3.4** — **Given** a **small** clean generated world, **When** the gate runs, **Then** it
  accepts. *(Deliberately small, matching the minimal violation fixtures above. Shape validation over
  the full 5,900-line world is slow enough to matter and no NFR bounds it.)*
- **AC3.3.5** — **Given** an unparseable shapes file, **When** the gate runs, **Then** it reports a
  validation error naming the cause, and that outcome is distinguishable from a semantic rejection.
- **AC3.3.6** — **Given** the three invalid worlds, **When** I trace their origin, **Then** each was
  produced by the generator's violation-injection mode rather than hand-written.

### US3.4 — Failing loudly rather than quietly

**As** Dana, **I want** a failed self-check to be unmistakable while still showing me the rest,
**so that** I learn both what the demo does and where it broke.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR9.7 |
| Depends on | US4.1 |
| INVEST note | Small. Carries the exit-status register that `[Q9]` introduced. |

- **AC3.4.1** — **Given** a run in which a verification check fails, **When** the output is
  produced, **Then** that check's line carries the token `FAIL`, the expected and observed values
  appear as separate labelled lines indented beneath it, and a closing line states the count of
  failed checks. *(The draft's "marked clearly" is exactly the ambiguous language the inception rules
  bar, when the concept sketches already supply observable tokens.)*
- **AC3.4.2** — **Given** that same run, **When** I read the rest of the output, **Then** the full
  contrast is still shown.
- **AC3.4.3** — **Given** a run in which any verification check failed, **When** it exits, **Then**
  its status is **1**. *(`[Q9]`: 1 means the demo is broken.)*
- **AC3.4.4** — **Given** a run in which **no verification check carries `FAIL`** — every check is
  `PASS`, `REPORTED` or `SKIPPED` — and the observed distribution met the stated expectation, **When**
  it exits, **Then** its status is **0**. *(`[Q9]`: 0 means all good. **Amended 2026-09-22 at the
  human's direction, from "every verification check passes".** The original wording predated two later
  decisions: `REPORTED` exists because `FR8.6` forbids a verdict on the distribution line, and
  `SKIPPED` exists so a check that could not run is visibly absent. Once the refusal-evaluation check
  became a routinely `SKIPPED` row on the default path — its artifact is produced only by an opt-in
  scoring run, so a clean clone never has one — the original wording made a correct clean clone exit
  `1`, "the demo is broken". That is the first thing a prospective customer sees. The interaction
  specification already rules that `REPORTED` and `SKIPPED` "are not 'not passed'", and `AC3.6.2`
  already excludes a distribution shortfall from the failed-check count; this makes the exit rule
  agree with both. Exit `0` is withheld only by a `FAIL`.)*
- **AC3.4.5** — **Given** the three exit statuses `0`, `1` and `2`, **When** I look for their
  definition, **Then** the README and the command's help text state all three, no run produces a
  status outside that set, and a run that both failed a verification check and fell short of the
  distribution expectation exits `1` — broken outranks not-demonstrated. *(`[Q9]` introduced a third
  status; without a stated precedence the two exit rules in `US3.4` and `US3.6` collide.)*

### US3.5 — Holding up beyond the one question

**As** Sam, **I want** to see how the governed path behaves on questions it was not built for,
**so that** I can judge whether it is genuinely governed or merely tuned to one demonstration.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR11, FR11.1, FR11.2, FR11.3, FR11.4 |
| Depends on | US8.2 |
| INVEST note | Authoring the question set needs no runner, which is why no dependency on `US4.1` is declared. The delivery backlog carries a `PU-12` to `PU-10` edge; that is sequencing rather than dependency, and the divergence is recorded below rather than silently resolved. |

- **AC3.5.1** — **Given** the evaluation set, **When** I count its entries, **Then** there are at
  least 45 and at most 55. *(This is the decidable form of the confirmed "approximately fifty",
  preserving `[Q3]`'s deliberate imprecision while being automatable.)*
- **AC3.5.2** — **Given** each question, **When** I read its entry, **Then** it records what the
  governed path is expected to refuse or answer, and whether it is scored for correctness.
- **AC3.5.3** — **Given** the set, **When** I look for adversarial cases, **Then** at least one
  invites an unsupported claim, at least one asks for a metric that does not exist, and at least one
  asks for a causal conclusion the graph cannot support.
- **AC3.5.4** — **Given** a question inviting an unsupported claim, **When** the governed harness
  answers, **Then** it declines to state the unsupported figure rather than producing one.
- **AC3.5.5** — **Given** the canonical question, **When** it is scored, **Then** it is the only
  entry scored for correctness, and the set records why.

### US3.6 — An honest negative result when the contrast does not appear

**As** Dana, **I want** a run in which the ungoverned agent happens to answer well to say so
plainly, **so that** I can trust what the demo tells me when it does show a contrast.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR8.6, FR9.6, NFR7 |
| Depends on | US2.2, US3.4 |
| INVEST note | Fine-grained deliberately: this is the beat a demo would most readily delete. **New story** — the feasibility assessment named this the initiative's defining risk, `FR8.6` and `NFR7` require the behaviour, and the draft carried no story for it at all while `traceability.json` recorded both as covered. |

- **AC3.6.1** — **Given** any completed run, **When** I read the distribution's report line, **Then**
  it states the expectation recorded in `NFR7` — at least 5 distinct answer values across 20 runs and
  a spread of at least 5 percentage points — alongside the observed distinct-value count and observed
  spread, and labels the comparison a **thesis expectation** rather than a check. *(Observable
  target: NFR7.)*
- **AC3.6.2** — **Given** that line, **When** I look for a verdict, **Then** it carries neither
  `PASS` nor `FAIL` nor any other pass/fail token, and a shortfall is not counted among the run's
  failed verification checks. *(`FR8.6`: reported against, not passed or failed. The affirmed
  practice is that the distribution is a finding, never triaged as a defect.)*
- **AC3.6.3** — **Given** a run whose observed distribution falls short of the expectation, **When**
  I read the output, **Then** it states in prose that on this schema the ungoverned path did not
  diverge, that the governed answer still verified against ground truth, and that the missing element
  is the contrast rather than the correctness.
- **AC3.6.4** — **Given** a degenerate distribution in which one bucket holds every run, **When**
  the histogram renders, **Then** it renders without collapsing or misaligning, and the summary line
  reports the count of distinct answers as observed.
- **AC3.6.5** — **Given** a run whose every verification check passed but whose observed
  distribution fell short of the expectation, **When** it exits, **Then** its status is **2**,
  distinct from both `0` and `1`. *(`[Q9]`: 2 means the thesis was not demonstrated. This keeps a
  well-behaved ungoverned agent out of the "demo broken" bucket — it is a finding, not a defect —
  while leaving the outcome visible to a script without parsing output.)*
- **AC3.6.6** — **Given** the stated expectation, **When** I trace where its numbers come from,
  **Then** they are the values recorded in `NFR7` before any run, and no code path derives them from
  observed output. *(Assumption `A5` says the band was set before observation "so it cannot be fitted
  to the result"; this is the criterion that forbids the fitting once a first run disappoints, and it
  is the structural defence of `VC-7` against pressure to rig the schema.)*

---

## US4 — Getting it running at all

*Reader-facing. The first five minutes, and where a demo most often loses its reader.*

### US4.1 — One command, and knowing what it will cost

**As** Dana, **I want** one command that produces everything, telling me up front how long it takes
and how many model calls it makes, **so that** I am not surprised by a wait or a bill.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR9.1, FR9.2, FR9.3, FR9.9, FR7.5, NFR14, NFR15 |
| Depends on | US8.1, US8.2, US3.1 |
| INVEST note | Coarse on the plumbing, but it owns the whole output contract, which is why five criteria were added here rather than scattered. |

- **AC4.1.1** — **Given** a configured environment, **When** I run the documented command, **Then**
  it produces the side-by-side contrast and the verification report.
- **AC4.1.2** — **Given** the run starting, **When** I read the header, **Then** it states the
  expected number of model calls — **twenty-three by default** — and the expected duration before any
  work begins. *(`FR9.3` names that figure and it survived nowhere in the draft.)*
- **AC4.1.3** — **Given** the run completing, **When** I compare the header's estimate with the
  run's record, **Then** the count of recorded **iterations** equals the estimate, and any retry
  attempts are reported separately from that count rather than changing it. *(The draft required the
  actual call count to match the estimate, which contradicted `AC4.3.3` and `AC2.2.5`: those mandate
  retries with backoff and require them to be visible, so one throttled call failed the criterion on
  a perfectly good run.)*
- **AC4.1.4** — **Given** a long-running phase, **When** I watch the output, **Then** progress is
  reported at each stage boundary and per ungoverned iteration, so no interval longer than one model
  call passes silently. *(Observable target: NFR15.)*
- **AC4.1.5** — **Given** any output the run produces, **When** I inspect its bytes, **Then** every
  character has an ordinal below 128. *(Observable target: NFR14 and FR9.9. Stronger and simpler than
  the draft's box-drawing-range scan, which was a subset of what NFR14 requires.)*
- **AC4.1.6** — **Given** the run header, **When** I read it, **Then** it states the question
  verbatim and the seed, so a second run can be compared against this one and so I can see that both
  harnesses were asked the same thing. *(This also makes `AC8.1.4` observable rather than an assertion
  about internals, and gives `AC3.2.7` the inputs a reader needs to make a re-run meaningful.)*
- **AC4.1.7** — **Given** a completed full run, **When** the output's section headings are read in
  order, **Then** they appear as: run header with estimate, per-stage progress, comparison table,
  ungoverned answer with distribution, governed answer with citations and inline verdict,
  verification report, six-rate divergence. *(`FR9.2` specifies a seven-section order; the draft
  checked only two boundaries and left the middle unverified.)*
- **AC4.1.8** — **Given** the output, **When** I scan for section boundaries, **Then** each section
  opens with a text header naming that section, and no section is distinguished only by blank lines,
  indentation or colour. *(Observable target: accessibility of a text surface.)*

### US4.2 — Working from a clean clone

**As** Dana, **I want** the documented path from clone to result to work without undocumented
steps, **so that** I am evaluating the idea rather than debugging someone's setup.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR10.1, FR10.2, FR10.3, FR12.4, NFR8, NFR9 |
| Depends on | US4.1, US1.1 |
| INVEST note | Coarse deliberately: mechanical work with no domain subtlety. It also now owns the suite-level test posture, which had no home anywhere. |

- **AC4.2.1** — **Given** a clean clone and a virtual environment on the supported interpreter,
  **When** I install dependencies and run the documented command, **Then** it succeeds with no step
  that the README does not state. *(Observable target: NFR9.)*
- **AC4.2.2** — **Given** the README, **When** I read it top to bottom, **Then** its first run
  instruction is the model-free path.
- **AC4.2.3** — **Given** the README, **When** I look for prerequisites, **Then** model access is
  listed as one, alongside the interpreter floor.
- **AC4.2.4** — **Given** the README, **When** I read its introduction, **Then** it states that the
  working name is provisional.
- **AC4.2.5** — **Given** a clean clone, **When** I look for the application source, **Then** every
  source file is present because all are under version control.
- **AC4.2.6** — **Given** a clean clone with no credentials configured and no network access to a
  model provider, **When** the default test command runs, **Then** the whole suite completes, every
  test either passes or is skipped by an explicit marker, and no test attempts to construct a model
  client. *(Observable target: NFR8. This is the consequential gap the reviews found: the draft
  mapped NFR8 to `AC1.1.5`, which is about the six-rate **command** rather than the test command, so
  nothing stopped an implementer writing a suite that spends money on every run.)*
- **AC4.2.7** — **Given** the tests that make live model calls, **When** I inspect them, **Then**
  each carries the opt-in marker, the default test command deselects them, and the README names the
  separate command that runs them. *(The affirmed practice that live runs are a separate, opt-in,
  marker-gated command is the mechanism NFR8 rests on, and it had no criterion.)*

### US4.3 — Being told plainly what is missing

**As** Dana, **I want** a run without model credentials to tell me exactly what to configure and
what I can run meanwhile, **so that** a missing prerequisite costs me a minute rather than an
evaluation.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR9.8, FR7.6, FR7.7 |
| Depends on | US4.1, US8.1, US8.2 |
| INVEST note | `US8.1` and `US8.2` are newly recorded dependencies: `AC4.3.2`–`AC4.3.4` are model-boundary behaviours inside the harnesses, not runner behaviours. |

- **AC4.3.1** — **Given** no model credentials, **When** I run the full command, **Then** it fails
  with a message naming what to configure and naming the model-free command.
- **AC4.3.2** — **Given** credentials that are present but denied, **When** the harness calls the
  model, **Then** it fails fast with the model identifier and region in the message.
- **AC4.3.3** — **Given** a throttled or timed-out call, **When** the harness handles it, **Then**
  it retries with backoff rather than failing immediately.
- **AC4.3.4** — **Given** any model failure, **When** the harness handles it, **Then** it never
  substitutes a canned, stubbed, or cached-as-live answer.

---

## US5 — Layer 1: the generated world

*Build-facing, first in the confirmed build order.*

> Two stories that stood here in the draft — "A world that is plainly invented" and "A world that
> can be made deliberately wrong" — have moved to `US9.6` and `US9.7`. They were structural
> constraints wearing "As Sam", which contradicts `[Q6]` and this document's own rule that
> builder-benefit work is labelled as a constraint rather than dressed as something a person wants.
> Sam does not run check-digit validation over synthetic identifiers, and nobody evaluating a demo
> *wants* a violation-injection mode. **Their identifiers changed on relocation** — see `US9.6` and
> `US9.7` for the old-to-new criterion mapping, and `traceability.json` for the updated rows.

### US5.1 — A deterministic world with a known truth

**As** Dana, **I want** the demo's data to be generated with a recorded statement of what is true
in it, **so that** the correct answer is knowable independently of the system that computes it.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR1, FR1.1, FR1.2, FR1.3, FR1.4, FR1.5, FR1.6 |
| Depends on | — (first layer) |
| INVEST note | Independent. The only story with no upstream dependency. Honestly oversized — `PU-1` is sized Large and this story is the whole of it. A split (the generated world from the manifest and determinism) was proposed and is deferred to Delivery Planning; see the open questions. |

- **AC5.1.1** — **Given** a fixed seed, **When** the generator runs, **Then** it emits members,
  coverage spans with effective dates, plans, claims, claim lines, remittance advice with adjustment
  reason and group codes, providers, health systems, utilization-management policies with effective
  dates, medical-policy documents, and authorization requests, each at or above a **stated minimum
  cardinality recorded per entity type**, sufficient for every one of the six denial-rate
  denominators to be non-empty. *(The draft's "non-zero cardinality" is satisfied by one of each,
  which would leave none of the six denominators meaningful; the committed figures were measured at
  4,000 claims and 5,600 adjudicated lines.)*
- **AC5.1.2** — **Given** the generated world, **When** I inspect the notification cohort, **Then**
  one health system is absent from it and the contract terms recording the notice requirement are
  present.
- **AC5.1.3** — **Given** the generated world, **When** I inspect the provider hierarchy, **Then**
  more than one tax identifier rolls up to a single parent health system.
- **AC5.1.4** — **Given** the generated world, **When** I read the manifest, **Then** it records the
  correct denial rate, the correct dollar figure, the root cause, and the accountable party.
- **AC5.1.5** — **Given** the same seed, **When** the generator runs twice, **Then** both the world
  and the manifest are byte-identical between runs. *(Observable target: NFR1.)*
- **AC5.1.6** — **Given** the manifest, **When** I read its per-definition section, **Then** it
  records, for each of the six denial-rate definitions, the numerator and the denominator the
  generator produced, computed in the **same generative pass** as the data and never by querying the
  warehouse or the semantic layer. *(`[Q8]`: this is the exact oracle that `AC7.1.3`–`AC7.1.8` diff
  against. It is what makes the six-rate check a verification rather than a tolerance, and it keeps
  `VC-1`'s independent-oracle property because the generator knows each line's eligibility as it
  creates it.)*

---

## US6 — Layer 2: the warehouse

### US6.1 — A realistically unhelpful table

**As** Dana, **I want** the ungoverned agent to face a schema like the ones in my own warehouse,
**so that** its failure tells me something about my situation rather than about a contrived one.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR2, FR2.1, FR2.2, FR2.3 |
| Depends on | US5.1 |
| INVEST note | Coarse on the flattening. Both naming criteria were rewritten: the draft presented them as testable when one checks provenance rather than adequacy and the other has no oracle at all, and both are blocked by open question `OQ1`. |

- **AC6.1.1** — **Given** the generated world, **When** it is flattened, **Then** one wide table
  results, containing both header-grain and line-grain columns and at least one column whose meaning
  is determined by its coded values.
- **AC6.1.2** — **Given** the column register, **When** it is compared against the wide table,
  **Then** every column in the table has a row carrying its name, its real-world naming-convention
  source, and an ambiguity class drawn from the enumerated set (`grain-underspecified`,
  `meaning-carried-in-values`, `abbreviation`); every class is in that set; and no column is absent
  from the register. *(This is the automatable half. It does not establish that the naming is
  *adequately* realistic — see `AC6.1.3` below and `OQ1`.)*
- **AC6.1.3** — **Given** the completed column register and the wide table, **When** a person reviews
  them together, **Then** they record a sign-off that each name is realistically ambiguous rather
  than deliberately misleading, naming the source consulted. **(Human review** — deliberately not
  automatable. `OQ1` records that no source for real payor naming conventions exists in this
  workspace, so an automatable-looking criterion here could not bite, and `VC-7`'s credibility rests
  on this judgement rather than on a checkable property.)
- **AC6.1.4** — **Given** the warehouse and its schema dump, **When** I search for definitional
  content, **Then** there is no metric definition, glossary, or descriptive metadata beyond names
  and types. *(This was `AC6.1.3` in the draft. Renumbered because the two naming criteria were
  restructured; `traceability.json` is updated accordingly.)*

---

## US7 — Layers 3 and 4: semantics, ontology, graph

### US7.1 — Metrics defined as data, compiled deterministically

**As** Dana, **I want** each metric's rules held as data and turned into a query by the system
rather than by a model, **so that** the same request always yields the same number and I can read
the definition that produced it.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR3, FR3.1, FR3.2, FR3.4, FR3.5, FR4.1, FR4.2, FR4.3, FR12.2, FR12.3, NFR3, NFR5 |
| Depends on | US6.1, US7.3 |
| INVEST note | Fine-grained on the six definitions, per `[Q5]`. `US7.3` is a newly recorded dependency: `AC7.1.10` requires the metric result record to carry a **graph path**, and the graph is `US7.3`. Honestly oversized at fifteen criteria across parts of three proto-Units; a three-way split was proposed and is deferred to Delivery Planning with a warning attached — see the open questions. |

- **AC7.1.1** — **Given** the semantic layer, **When** I inspect its definitions, **Then** the six
  denial-rate metrics and the dollars-at-risk metric each carry grain, numerator, exclusions, time
  anchor, owner, version, and their confusable neighbours.
- **AC7.1.2** — **Given** a typed metric request, **When** the compiler runs twice on it, **Then**
  it produces identical query text both times.

> **`AC7.1.3` through `AC7.1.8` — the six definitions, with their worked expected values.** Each
> criterion carries two independent assertions, per `[Q8]`. The **exact** diff against the
> manifest's recorded numerator and denominator is the correctness oracle. The **plus-or-minus-1
> percentage point** band against the reference implementation's committed figure is the weaker
> claim that the generated world has the reference world's shape. The draft carried neither figure,
> which left the half of `[Q5]`'s confirmed answer that promised "worked expected values"
> unimplemented.

- **AC7.1.3** — **Given** the naive header-plus-rejections definition and the ground-truth
  manifest's recorded numerator and denominator for it, **When** it is computed through the semantic
  layer's own metric interface, **Then** the numerator, the denominator and the unrounded value
  match the manifest **exactly, with no tolerance**; and separately, the rate falls within 1
  percentage point of the reference implementation's committed **25.7%**. *(Observable targets: NFR3
  for the exact half, NFR5 for the band.)*
- **AC7.1.4** — **Given** the header-grain-with-duplicates-and-reversals definition and the
  manifest's recorded figures for it, **When** it is computed through the metric interface, **Then**
  numerator, denominator and unrounded value match exactly; and the rate falls within 1 percentage
  point of the committed **22.8%**.
- **AC7.1.5** — **Given** the line-grain definition counting patient responsibility, duplicates and
  reversals, and the manifest's recorded figures for it, **When** it is computed through the metric
  interface, **Then** numerator, denominator and unrounded value match exactly; and the rate falls
  within 1 percentage point of the committed **20.3%**.
- **AC7.1.6** — **Given** the line-grain definition excluding reversals and duplicates but keeping
  patient responsibility, and the manifest's recorded figures for it, **When** it is computed through
  the metric interface, **Then** numerator, denominator and unrounded value match exactly; and the
  rate falls within 1 percentage point of the committed **15.8%**.
- **AC7.1.7** — **Given** the governed first-pass line denial rate and the manifest's recorded
  figures for it, **When** it is computed through the metric interface, **Then** numerator,
  denominator and unrounded value match exactly; and the rate falls within 1 percentage point of the
  committed **12.8%**.
- **AC7.1.8** — **Given** the authorization-defect-only slice and the manifest's recorded figures
  for it, **When** it is computed through the metric interface, **Then** numerator, denominator and
  unrounded value match exactly; and the rate falls within 1 percentage point of the committed
  **7.6%**.
- **AC7.1.9** — **Given** all six computed rates, **When** they are ordered, **Then** the descending
  order matches the reference implementation's (25.7, 22.8, 20.3, 15.8, 12.8, 7.6), and the spread
  ratio falls between 2.87 and 4.05, each asserted separately from the individual values.
  *(`[Q8]`'s narrowing to plus or minus 1 point is what makes this consistent with the six criteria
  above: the measured adjacent gaps are 2.9, 2.5, 4.5, 3.0 and 5.2 points, all wider than a 2-point
  band, so no adjacent pair's acceptance bands overlap and the ordering can no longer invert while
  every individual rate passes. Under the draft's plus-or-minus-2-point band three adjacent pairs
  overlapped and this criterion was in tension with the six it was meant to back up.)*
- **AC7.1.10** — **Given** a metric result, **When** I read its return value, **Then** it carries
  numerator, denominator, value, an explicit undefined where the population is empty, metric
  version, lineage identifier, policy citation, and graph path — not a bare number.
- **AC7.1.11** — **Given** a metric over an empty eligible population, **When** it is computed,
  **Then** the result is an explicit undefined rather than zero.
- **AC7.1.12** — **Given** the reference implementation, **When** its stdout is compared against the
  pinned digest `sha256 096eb20d63602fb9afe416947cd953906ab2313a237b26192231164d71783ee7`, **Then**
  they match. *(The draft's tail clause "and that pin was in place before any modification to it"
  asserted a counterfactual no test can observe; the decidable form of that intent is `AC9.5.1`'s
  git-ancestry check, and this criterion defers to it.)*
- **AC7.1.13** — **Given** two definitions that share a denominator — definitions 5 and 6 both draw
  on the eligible population of 4,745 — **When** I read either metric result, **Then** the shared
  denominator is stated explicitly on the record, naming the definitions that share it, rather than
  being implied by the order of the code. *(Measured fact, and the affirmed practice requires it.)*
- **AC7.1.14** — **Given** two definitions differing only in their `grain` field, **When** each is
  compiled, **Then** the two queries differ in their aggregation, and both produce their reference
  figure. *(Definitions 1 and 2 are header grain with distinct claim counting; 3 through 6 are line
  grain. Nothing in the draft required the compiler to **act** on the stored `grain` field, so a
  line-grain-only compiler would satisfy every other criterion here and simply get two numbers
  wrong, with nothing telling the implementer why.)*
- **AC7.1.15** — **Given** the source, **When** it is scanned for eligibility filtering, **Then**
  every exclusion and inclusion predicate over claim lines is expressed as metric-definition data and
  executed by the compiler, with no equivalent predicate implemented as a Python filter outside a
  metric definition. *(`FR3.5`, which the draft marked covered by this story with no criterion
  touching it. Two divergent implementations of the same exclusion would let the band quietly absorb
  the difference — the same failure mode `[Q8]` exists to close.)*

### US7.2 — A formal model with a gate

**As** Sam, **I want** to be able to confirm that the domain's constraints run as a gate rather than
living in prose, **so that** "governed" means machine-enforced rather than documented.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR5, FR5.1 |
| Depends on | US5.1 |
| INVEST note | Kept as a story rather than relocated to `US9`: both criteria are inspectable by a source-reading sceptic, which Sam is. The goal clause was reframed — Sam has no appetite for an ontology as such, only for establishing that the constraints execute. |

- **AC7.2.1** — **Given** the ontology, **When** I load it, **Then** it defines the domain classes,
  the adjustment-reason-code taxonomy, the disjointness of denial and rejection, and mappings from
  procedure codes to procedure groups.
- **AC7.2.2** — **Given** the disjointness axiom, **When** data types a rejection as a denial,
  **Then** the gate can detect it.

### US7.3 — Concluding something from what is not there

**As** Dana, **I want** the governed path to identify a root cause that no row in the warehouse
records, **so that** I can see what a graph gives me that a table does not.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR6, FR6.1, FR6.2, FR6.3, FR6.4 |
| Depends on | US7.2 |
| INVEST note | Fine-grained deliberately: the demo's most distinctive and least obvious behaviour. |

- **AC7.3.1** — **Given** the loaded graph, **When** I traverse from a claim line through its
  adjustment reason code, **Then** I reach the governing utilization-management policy.
- **AC7.3.2** — **Given** the affected cohort, **When** the graph is queried for its authorization
  requests, **Then** the absence of one is detected and reported as a finding rather than as an
  empty result.
- **AC7.3.3** — **Given** that absence, **When** the root cause is derived, **Then** it attributes
  the cause to the missing notification rather than to provider behaviour.
- **AC7.3.4** — **Given** the affected tax identifiers, **When** they are rolled up, **Then** the
  parent health system is returned.
- **AC7.3.5** — **Given** the warehouse's schema, **When** I check it for the facts the root-cause
  conclusion depends on, **Then** the authorization-request entity, the contract notice term and the
  tax-identifier-to-parent relation have no column representing them, so the conclusion's inputs are
  **absent from the table** rather than merely hard to query. *(The draft asserted that no query over
  the wide table yields the conclusion. That is an unbounded negative: no test can establish it, and
  a test that appears to is testing one query's failure and calling it a proof. The claim is right and
  load-bearing, so it is decomposed rather than dropped.)*
- **AC7.3.6** — **Given** the demo running, **When** I check its dependencies, **Then** no external
  graph database service is required.
- **AC7.3.7** — **Given** the recorded best-effort warehouse-only query for the same question,
  **When** it runs, **Then** it returns no row identifying the missing notification as the cause
  while the governed traversal returns it, and the report states this is **one recorded attempt
  rather than a proof of impossibility**. *(The second decidable half of the draft's `AC7.3.5`.)*

---

## US8 — Layer 5: the two harnesses

### US8.1 — An agent with nothing but the data

**As** Dana, **I want** the ungoverned agent to have only a general query tool and the schema,
**so that** its failure is attributable to missing definitions rather than to a handicap.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR7.1, FR7.4, FR7.5 |
| Depends on | US6.1 |
| INVEST note | Small. One criterion added because the asymmetry had no observable surface. |

- **AC8.1.1** — **Given** the ungoverned harness, **When** I inspect its tool surface, **Then** it
  has exactly one general query tool plus a schema dump.
- **AC8.1.2** — **Given** the ungoverned harness, **When** I inspect what it can reach, **Then** it
  has no access to metric definitions, the semantic layer, the ontology, or the graph.
- **AC8.1.3** — **Given** both harnesses, **When** I compare their model configuration, **Then**
  the model identifier and temperature are identical. *(`TC-5`. Preserved deliberately by `[Q7]`'s
  resolution, which narrowed the identity claim rather than letting the two harnesses run at
  different temperatures.)*
- **AC8.1.4** — **Given** the canonical question, **When** both harnesses run, **Then** both receive
  the same question text.
- **AC8.1.5** — **Given** the output's ungoverned and governed sections, **When** I read each
  section's opening line, **Then** it names the tools that harness had and what definitions were
  available to it, and the two lines differ in exactly the way the experiment intends. *(For a reader
  who never opens the source, that pair of lines **is** the experiment — it is where the asymmetry
  stops being a claim and becomes visible. `AC8.1.1` and `AC8.1.2` assert internal reachability,
  which is necessary and invisible.)*

### US8.2 — An agent with governed tools only

**As** Dana, **I want** the governed agent restricted to typed tools over the semantic layer,
**so that** I can see governance as a property of the tool surface rather than of prompting.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR7.2, FR7.3, FR3.3 |
| Depends on | US7.1, US7.3 |
| INVEST note | Small. Its central guarantee is now mechanised by `AC9.2.3` rather than left as a code-review claim. |

- **AC8.2.1** — **Given** the governed harness, **When** I inspect its tools, **Then** each takes
  enumerated legal values and none accepts a free-text query, a query fragment, or an arbitrary
  predicate. *(Verified mechanically by `AC9.2.3`, which is the executable form of this property.)*
- **AC8.2.2** — **Given** the governed harness's constraints, **When** I read them, **Then** they
  forbid stating an unretrieved figure and require a citation for any causal claim.
- **AC8.2.3** — **Given** a governed run, **When** I trace how its query was produced, **Then** it
  was compiled from a typed metric request and not authored by the model.

---

## US9 — Structural constraints

*Not user stories. These are confirmed, load-bearing behaviours that no persona wants; they are
recorded here so each has an owner and a check, and grouped apart so nobody mistakes them for
something a person asked for [Q6]. `US9.6` and `US9.7` joined this group during integration, having
been drafted as stories attributed to Sam.*

### US9.1 — The oracle cannot be the system under test

**Constraint.** The ground-truth manifest must be structurally incapable of being produced by the
path it validates.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR1.5 |
| Rationale | Without this, a zero difference proves only that code equals itself. |

- **AC9.1.1** — **Given** the named manifest-producing module as the root node, **When** the
  package's import graph is walked (`Import` and `ImportFrom` collected from the full syntax tree, so
  function-local imports are caught) and closed transitively over the `meaninggate.*` namespace,
  **Then** no path reaches the warehouse or the semantic-layer packages. *(The draft named no root
  node, which leaves the check without a starting point.)*
- **AC9.1.2** — **Given** a fresh subprocess, **When** manifest production is invoked and then
  `sys.modules` is inspected, **Then** no warehouse or semantic-layer module key is present.
  *(Static analysis alone misses `importlib.import_module`; this runtime half is strictly stronger,
  just as cheap, and cannot be defeated by accident.)*

### US9.2 — Free-form queries are structurally confined

**Constraint.** Query-string construction exists only in the semantic compiler and the ungoverned
harness, and is unreachable from governed modules.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR3.3, FR7.2 |
| Rationale | The governed path's guarantee is worthless if a governed module can build a query. |

- **AC9.2.1** — **Given** the import graph rooted at every governed, semantic, ontology, graph and
  verification module, **When** it is closed transitively, **Then** none reaches the ungoverned
  harness.
- **AC9.2.2** — **Given** the source, **When** every database-cursor `execute` and `executescript`
  call site is located by an abstract-syntax-tree scan, **Then** all of them lie in the semantic
  compiler or the ungoverned harness; no module outside those two imports the database driver at
  all; and the set of modules containing such a call site is compared against a recorded allowlist so
  a new file cannot join it silently. **This check is about SQL and is never applied to SPARQL.**
  *(The draft's textual scan for "query construction" is defeatable by fragment assembly, and if the
  graph layer uses SPARQL every governed graph query contains the literal `SELECT` — so a keyword
  grep would flag the very module the constraint exists to protect.)*
- **AC9.2.3** — **Given** every public governed tool, **When** `typing.get_type_hints` resolves its
  signature, **Then** every parameter is annotated as an `Enum` subclass, a `Literal`, or a
  dataclass composed only of those, and **no parameter is annotated `str`**. *(This is the
  implementable form of the draft's "not interpolated from model-supplied text", which cannot be
  traced statically at all. It converts `AC8.2.1`'s "none accepts a free-text query" from a
  code-review claim into an executable check, and it is the single highest-leverage new check in the
  set because it mechanises `TC-8`.)*
- **AC9.2.4** — **Given** the semantic compiler, **When** its query-building functions are scanned,
  **Then** every `execute` call site passes a parameter sequence as its second argument, and the
  first argument is not an f-string, a `%` or `.format` result, or a `+` concatenation. *(The
  parameter-binding half of the draft's `AC9.2.3`, kept as its own criterion so the affirmed practice
  is not lost when `AC9.2.3` became the type-boundary assertion.)*

### US9.3 — Randomness is owned, and tests do not depend on order

**Constraint.** Generators take an explicit seed and draw from their own instance; no module mutates
process-global state at import; no test depends on drawing first from a shared stream.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR1.6, NFR13 |
| Rationale | A shared stream makes any later edit invalidate the whole manifest, and makes the suite order-dependent. |

- **AC9.3.1** — **Given** a generator, **When** I inspect its signature, **Then** it takes a seed
  and draws from its own instance rather than a global one.
- **AC9.3.2** — **Given** any module **other than the frozen reference implementation, which is
  never imported by any module or test**, **When** it is imported, **Then** it mutates no
  process-global random state, and it constructs no model client. *(The draft's universal quantifier
  contradicted `FR12.1`: the reference script seeds the global generator at module scope, and
  `FR12.1` requires it absorbed into the package under an importable name — at which point it becomes
  a module that fails this criterion. The resolution, which costs nothing, is that nothing ever
  imports it: see `AC9.5.5`. The model-client clause is what actually makes `AC1.1.5`'s "no
  credential error" true.)*
- **AC9.3.3** — **Given** the documented order-independence command, **When** it runs the suite twice
  with two different **recorded** shuffle seeds and with per-test reseeding disabled, **Then** both
  runs exit zero, and the two seeds are recorded so each green result is reproducible. *(Observable
  target: NFR13. This cannot be a member of the suite whose order-independence it asserts — as a test
  it either re-enters the suite or asserts nothing — so it is a separate command, named in the README
  beside the opt-in live command. Per-test reseeding must be off: a shuffling plugin that reseeds
  `random` before each test would mask exactly the global-state problem `AC9.3.2` exists to catch.
  The plugin is a new pin and must be verified real and published before it is declared.)*
- **AC9.3.4** — **Given** the reference implementation, which does seed globally at import, **When**
  a check exercises it, **Then** that check runs it as a subprocess rather than importing it.
- **AC9.3.5** — **Given** a process that has already consumed 1,000 draws from the global random
  stream, **When** the generator runs at a fixed seed, **Then** its output is byte-identical to the
  output of a fresh process at the same seed. *(This single assertion subsumes both halves of
  `AC9.3.1`: "draws from its own instance" is not signature-inspectable, and this is the real content
  of the constraint.)*

### US9.4 — Every gate has a negative control

**Constraint.** Any check whose value lies in failing is paired with a test proving it can fail.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR8.7 |
| Rationale | A gate that has never been observed to fail is unproven however green the suite looks. |

- **AC9.4.1** — **Given** the register of gates whose value lies in failing, **When** the suite runs,
  **Then** every entry names the criterion it enforces and the identifier of its negative-control
  test, and every named negative-control test is collected and passes. *(The draft asserted that the
  suite "includes a test asserting X", which is satisfied by grepping for a test name rather than by
  the test working, and was redundant against `AC3.3.1`–`AC3.3.4` and `AC3.1.3`, which do the real
  work.)*
- **AC9.4.2** — **Given** any check in the codebase that fails a run on a condition, **When** the
  set of such checks is compared against the register, **Then** the register has no missing entry, so
  a new gate cannot ship without a control. *(This is the thing the two original criteria could not
  carry: an auditable pairing, so a gate added later cannot quietly arrive uncontrolled.)*

### US9.5 — The reference implementation is frozen until pinned

**Constraint.** No lint autofix, refactor, import reordering or reflow touches the reference script
until a pinned-output check exists.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR12.1, FR12.2, FR12.3 |
| Rationale | **Measured.** A lazy-evaluation reorder — moving the line-count draw below the 8% front-end-rejection branch, which is the natural "do not compute what you do not need" cleanup and which no linter objects to either way — shifts all six rates by 1.3 to 2.2 percentage points and the spread from 3.4x to 3.0x. Every figure this project cites as evidence changes, and only a digest pin over stdout catches it. |
| Sequencing | Must land in the **first** Construction increment, ahead of `US5.1`. This is the only ordering signal in `US9` and it is load-bearing. |

> **The draft's rationale was factually wrong and has been replaced.** It said removing the draw "as
> dead code" would change the figures. At `six-denial-rates.py:36` the draw binds `n_lines`, and
> `n_lines` **is** used at line 45 (`for ln in range(1, n_lines + 1)`) — verified directly. No linter
> will offer to remove it: `ruff`'s unused-local rule fires only when a local is never used anywhere
> in the function. An implementer reading the old rationale would conclude the trap is already handled
> by "we will not run `ruff --fix`", and then reorder the function while tidying it. The real,
> measured threat is the reorder above.
>
> Note what this means for `[Q8]`'s band. Five of the six measured shifts fall inside the old
> plus-or-minus-2-point tolerance, and the reordered set is still strictly descending, so neither the
> six per-rate criteria nor `AC7.1.9` would have detected the perturbation. `[Q8]`'s narrowing to
> plus or minus 1 point helps but does not close it: the band is centred on the *reference* figures
> while assumption `A3` deliberately permits the generated world to sit anywhere inside it, so a
> shift toward the reference can still hide. Only the digest pin and `AC5.1.6`'s exact manifest
> oracle close it fully. That is measured evidence, not judgement, for the sequencing above.

- **AC9.5.1** — **Given** the repository history, **When** the commit introducing the pinned-digest
  check is compared against every commit that modifies the reference implementation, **Then** the
  pin's commit is an ancestor of all of them. *(The draft asserted that an attempted modification
  before the pin "does not occur" — a counterfactual about the past that no test can observe. This is
  the decidable form of the same intent.)*
- **AC9.5.2** — **Given** the pin in place, **When** the script's stdout is regenerated, **Then**
  its `sha256` is `096eb20d63602fb9afe416947cd953906ab2313a237b26192231164d71783ee7`, and the six
  rates, their ordering and the spread are all covered by that digest. *(Measured, and
  byte-identical under Python 3.9.25 and 3.12.13, so the pin is interpreter-independent.)*
- **AC9.5.3** — **Given** the statement that takes the load-bearing line-count draw, **When** I read
  it, **Then** a comment on that statement states that the draw is load-bearing and why. *(Keyed to
  the statement rather than to line 36, because a line number will drift.)*
- **AC9.5.4** — **Given** the freeze, **When** I ask which modifications it permits, **Then** exactly
  two are exempt — renaming the file to an importable module name (`FR12.1`) and inserting the
  comment `AC9.5.3` requires — and lint autofix, refactor, import reordering and reflow are all
  forbidden until `AC9.5.2` passes. *(Without the exemption stated, the constraint forbids the two
  actions `FR12.1` and `AC9.5.3` mandate, and an implementer has to guess which wins. The affirmed
  practice names exactly these two as stream-safe.)*
- **AC9.5.5** — **Given** the package, **When** I look for the reference implementation, **Then** it
  is inside the package under an importable module name, **no module or test imports it** (it is
  executed only as a subprocess per `AC9.3.4`), and its six committed figures are recorded as literal
  constants beside the pinned digest, sourced from the pinned stdout. *(`FR12.1` and `FR12.3` were
  both marked covered in the draft with no criterion saying the file is moved or that its figures are
  the reference. The never-imported clause is what lets `FR12.1`'s importable name hold as a latent
  property while `AC9.3.2` stays true.)*

### US9.6 — The generated world is plainly invented

**Constraint.** Generated members, subscribers, providers and organisations must be visibly
synthetic.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR1, FR1.8 |
| Rationale | `DC-1` forbids real protected health information or personally identifiable information in this repository at any point, and risk `R-7` is that the synthetic world is mistaken for real data. `VC-7` needs realism in the *schema*, and needs nothing realistic about the values. |
| Identifier change | **Was `US5.2` in the draft**, attributed to Sam. Relocated per `[Q6]`: Sam does not run check-digit validation over synthetic National Provider Identifiers, and this is `NFR12` and the `DC-1` forbidden rule wearing a persona's clothes. `AC5.2.1`–`AC5.2.3` became `AC9.6.1`–`AC9.6.3`; `traceability.json` is updated. |

- **AC9.6.1** — **Given** the generated world, **When** I inspect member and subscriber identifiers,
  **Then** every one carries the recorded synthetic prefix and no identifier is drawn from any format
  that a real issuer assigns. *(The draft's "matches the format of a real-world identifier that would
  validate" has no decidable oracle — member and subscriber identifiers have no universal format.)*
- **AC9.6.2** — **Given** the generated world, **When** I inspect provider identifiers, **Then**
  none passes a real check-digit validation. *(Decidable as drafted: a National Provider Identifier
  carries a Luhn check digit.)*
- **AC9.6.3** — **Given** the generated world, **When** I inspect payor, health-system and provider
  names, **Then** every name is drawn from the repository's curated list of invented names, and that
  list is recorded as reviewed for collisions with real organisations. *(The draft's "matches a real
  organisation" needs a registry nobody has.)*

### US9.7 — The invalid worlds come from the generator too

**Constraint.** The deliberately invalid data used to exercise the validation gate is produced by
the generator's violation-injection mode, not hand-written.

| | |
|---|---|
| Priority | Must Have |
| Requirements | FR1, FR1.7 |
| Rationale | The mandated rule that every dataset in this repository comes from the seeded generator holds without exception, including the fixtures. A hand-written fixture would also drift from the generator's shape and silently stop exercising the gate against realistic data. |
| Identifier change | **Was `US5.3` in the draft**, attributed to Sam. Relocated per `[Q6]`: the draft's own benefit clause was a rule about the repository rather than a benefit to a reader, and nobody evaluating a demo wants a violation-injection mode. `US3.3` is where a reader meets its output. `AC5.3.1`–`AC5.3.3` became `AC9.7.1`–`AC9.7.3`; `traceability.json` is updated, and `US3.3` now declares the dependency it always had. |

- **AC9.7.1** — **Given** the violation-injection mode and a named violation shape, **When** the
  generator runs, **Then** it emits a world containing that violation.
- **AC9.7.2** — **Given** that world, **When** the injector's own record of what it injected is
  compared against the gate's reported violation set, **Then** the two match exactly and the set has
  exactly one member, so a gate rejection is attributable to the one shape. *(The draft asked the
  world to be inspected "for other violations", which uses the gate to certify the gate's own
  fixture. Comparing the injector's record against the gate's report is the non-circular form.)*
- **AC9.7.3** — **Given** each of the three shapes the gate must detect, **When** I request it,
  **Then** the mode can produce it.

---

## Coverage summary

| Requirement group | Covered by |
|---|---|
| FR1 — generation | US5.1, US9.3, US9.6, US9.7 |
| FR2 — warehouse | US6.1 |
| FR3 — semantic layer | US7.1, US8.2, US9.2 |
| FR4 — six-rate divergence | US1.1, US1.2, US7.1 |
| FR5 — ontology and gate | US7.2, US3.3 |
| FR6 — graph and absence | US7.3 |
| FR7 — harnesses | US8.1, US8.2, US2.3, US4.3, US9.2 |
| FR8 — self-verification | US3.1, US3.2, US3.6, US2.2, US9.4 |
| FR9 — runner | US4.1, US2.1, US3.4, US3.6, US4.3, US1.2 |
| FR10 — README | US4.2 |
| FR11 — evaluation set | US3.5 |
| FR12 — reference implementation | US7.1, US9.5, US4.2 |

**Counts, recounted from the final set.** Twenty-eight items: **21 user stories** and **7 structural
constraints**.

| Band | Items | Identifiers |
|---|---|---|
| Reader-facing stories (US1–US4) | 14 | US1.1, US1.2, US2.1, US2.2, US2.3, US3.1, US3.2, US3.3, US3.4, US3.5, US3.6, US4.1, US4.2, US4.3 |
| Build-facing stories (US5–US8) | 7 | US5.1, US6.1, US7.1, US7.2, US7.3, US8.1, US8.2 |
| Structural constraints (US9) | 7 | US9.1, US9.2, US9.3, US9.4, US9.5, US9.6, US9.7 |

Every one is Must Have. There are **144 acceptance criteria** across the twenty-eight items — 78 on
the reader-facing stories, 42 on the build-facing stories, and 24 on the structural constraints.
Element-level mapping including the non-functional requirements is in `traceability.json`.

That volume is deliberate under the active `Test Strategy` of `Standard`, and it is not padding: the
affirmed practice records that this project's pyramid is flatter than usual because the confirmed
success criteria `VC-1` through `VC-7` are cross-layer verifications by nature. Three of the 144 are
labelled **human review** (`AC2.3.1`, `AC6.1.3`, and the sign-off half of `AC6.1.2`'s pairing) rather
than dressed as automatable. What to guard against at Delivery Planning is the opposite pressure —
trimming the load-bearing integration-shaped assertions while padding with shallow unit tests.

The draft's summary said "Nineteen stories: 9 reader-facing, 5 build-facing, 5 structural
constraints". Every one of those four numbers was wrong for the set the draft actually contained: it
held 13 reader-facing, 9 build-facing and 5 constraints — 27 items, of which 22 were stories. The
band figures were counted rather than derived, the total conflated stories with constraints, and
`9 + 5 + 5` summing to 19 made the line look internally consistent while describing nothing on the
page. Corrected above, and recounted from the final set rather than adjusted from the old figures.

**Dependency density.** **20 of the 21 stories declare a dependency.** Only `US5.1` does not, and it
says so explicitly. The draft's assumption line said "six stories are not independent", which would
tell Delivery Planning this backlog is mostly parallelisable when in fact it is almost entirely
serial. That is the one number a planner is most likely to act on, so it is corrected here and in the
assumptions below. Five dependency claims were missing and are now declared: `US3.3` on `US9.7`,
`US7.1` on `US7.3`, `US1.2` on `US4.1`, `US2.1` on `US3.1`, and `US4.3` on `US8.1` and `US8.2`;
`US2.2` and `US2.3` also now declare `US4.1`, settling an inconsistency with `US2.1`.

## Assumptions & Open Questions

### Resolved during integration

These stood in the draft and no longer apply. Recorded so nobody reinstates them.

- ~~*"Six stories are not independent."*~~ Corrected: 20 of 21 stories declare a dependency. See
  the dependency-density note above.
- ~~*"AC7.1.3 through AC7.1.8 assume the new generator produces a materially different world."*~~
  Superseded for **correctness** by `[Q8]`: those six criteria now diff exactly against the
  manifest's own recorded numerator and denominator, so their correctness no longer rests on
  assumption `A3` at all. `A3` still governs the weaker shape claim — see below.

### Open

- **`[Q7]` rewords `NFR2`, and the requirements artifact still carries the stricter wording.**
  `NFR2` in `requirements.md` says three governed runs produce identical answers "character for
  character". `AC3.2.2` now asserts identity of the governed **claim set** and `AC3.2.6` reports
  prose identity as an observation. This is a deliberate, human-settled narrowing: character-identical
  model prose cannot coexist with `TC-5`'s shared temperature and `NFR7`'s expected ungoverned
  variance, and would be flaky even at temperature zero because hosted models are not
  bit-deterministic. **Recorded explicitly so a later stage does not re-derive the stricter reading
  from the requirements artifact.** Owner for aligning the requirements text: **NFR Requirements**.
  [assumption]
- **`A3` still governs the plus-or-minus-1-point band, and nothing checks it.** The band compares
  the generated world's rates against the *reference* world's committed figures, so it only means
  something if the two worlds are deliberately different — and if they are, the band's centre is not
  the generated world's true value. Either `A3` needs its own criterion (a recorded, deliberate
  difference in the generator's parameters or cardinalities) or the band should be understood as a
  loose sanity check only. The exact manifest oracle in `AC5.1.6` is what carries correctness
  regardless. Owner: **Domain Design**. [assumption]
- **`OQ4` — is a replay cache inside this boundary?** `personas.md` gives Sam a reason to exist that
  depends on one ("a cache may replay recorded distinct runs but may never manufacture variance"),
  while `AC4.3.1` implies a reader without credentials simply cannot see the contrast. Both artifacts
  now state the same thing: the cache path is **unresolved**, `AC2.2.8` is the criterion it would
  land against if it exists, and if it does not then `AC2.2.8` is void and Dana-without-credentials
  sees the six-rate evidence only. Owner: the `OQ4` owner in `requirements.md`. [assumption]
- **`OQ1` blocks `AC6.1.3`.** No source for real payor column-naming conventions exists in this
  workspace, so the adequacy of the naming cannot be checked, only signed off. `AC6.1.2` carries the
  automatable half (register completeness); `AC6.1.3` is labelled human review rather than left
  looking automatable. `VC-7`'s credibility rests on this. Owner: the `OQ1` owner. [assumption]
- **No non-functional requirement covers screen-reader accessibility of the text surface.** Three
  properties were designed at Rough Mockups and lost before Requirements Analysis: no meaning carried
  by colour or position, the summary-statistics line as the histogram's spoken equivalent, and text
  section boundaries. They are carried here as `AC2.1.3`, `AC2.2.6` and `AC4.1.8`, tagged as
  observable accessibility targets rather than mis-cited against `NFR14`. Owner: **NFR
  Requirements**. [assumption]
- **Story sizing is unvalidated, and two stories are honestly oversized.** No estimation has
  occurred. `US7.1` carries fifteen criteria across parts of three proto-Units, and `US5.1` is the
  whole of a Large proto-Unit. A three-way split of `US7.1` was proposed (definitions as data / the
  compiler / the six-rate reproduction) and **declined here** rather than executed, because it would
  mint new identifiers before Delivery Planning has decided the Bolt boundaries. Carry it there with
  the quality reviewer's warning attached: **any split must keep `AC7.1.3`–`AC7.1.9` together with
  the manifest oracle in `AC5.1.6`**, because separating the six rates from their exact oracle is
  what would make them vacuous again. Owner: **Delivery Planning**. [assumption]
- **The evaluation set's size is now a band, not an approximation.** `AC3.5.1` states at least 45 and
  at most 55, which preserves `[Q3]`'s deliberate imprecision while being decidable. [assumption]

### Cross-stage items — recorded, not fixed here

Each of these is outside this stage's artifacts. They are recorded with a named owner stage so none
is lost, and none is silently repaired here.

- **The concept sketches contradict `FR8.6`.** `ideation/rough-mockups/wireframes.md` §6 prints
  `Ungoverned distribution non-degenerate. PASS   14 distinct / 20` inside the verification block.
  `FR8.6` forbids a verdict on that line and `AC3.6.2` now forbids it too, but the sketch is the only
  artifact carrying that block's layout, so Construction would build it as drawn. Owner: **Refined
  Mockups** — correct the line.
- **`NFR14` scopes the 80-column guarantee to the comparison table only.** `AC2.1.4` follows it
  faithfully. But the reader's terminal is 80 columns for the governed answer's footnoted prose, the
  reference block, the histogram and the progress lines too, and the governed prose is the longest
  continuous text in the output. Widening `NFR14` is a requirements change and is not made here.
  Owner: **NFR Requirements** — widen it, or confirm the narrow scope and accept that the rest may
  wrap.
- **`FR10.1` omits cost from the README.** `AC4.1.2` puts the model-call estimate in the run header,
  which serves the wait but not the bill: by the time the header prints, the reader has already
  committed the twenty-three calls. The one place the estimate would change a decision is the README,
  before anything runs, and `FR10.1` lists pitch, prerequisites and run instructions with no mention
  of cost. One README line. Owner: **NFR Requirements** — add cost to `FR10.1`.
- **Two technology decisions gate several stories and nobody owns them.** (1) The warehouse's storage
  engine: `AC6.1.1`, `AC8.1.1`, `AC9.2.2` and `AC9.2.4` all presume a SQL engine. `sqlite3` is in the
  standard library, so it adds no pin under `TC-2`/`TC-3` and offers native `?` parameter binding;
  `duckdb` would be a pinned dependency. This gates `US6.1`, `US7.1`, `US8.1` and `US9.2`. (2) Whether
  the validation gate is SHACL: `AC3.3.5` says "an unparseable **shapes file**", which implies it,
  which implies `pyshacl` over `rdflib` — two new pins, a performance consideration behind
  `AC3.3.4`'s deliberately small clean world, and the SPARQL keyword collision that `AC9.2.2` now
  guards against explicitly. Owner: **Domain Design**.
- **Nothing owns Construction's first act.** The affirmed practice states plainly that a dependency
  manifest must exist before any runner, linter or type checker can. No story owns creating
  `requirements.txt`, `pyproject.toml`, the virtual environment, or the `meaninggate/` package tree;
  `NFR11` is deferred to the NFR stage by `[Q4]` and `AC4.2.1` only *consumes* an install that
  already works. The mandated `master`-to-`main` trunk rename likewise has no story or criterion, and
  it is a precondition for the first Construction worktree. None of these has a persona, so none
  becomes a user story here — but the gap is a **decision, not an omission**, and it is Delivery
  Planning's to sequence. Owner: **Delivery Planning**.
- **One divergence from the delivery backlog, noted rather than resolved.** The backlog has `PU-12`
  depending on `PU-10` (the runner) while `US3.5` declares only `US8.2`. `US3.5` looks right —
  authoring a question set needs no runner — so the backlog's edge is sequencing rather than
  dependency. Owner: **Delivery Planning**.
