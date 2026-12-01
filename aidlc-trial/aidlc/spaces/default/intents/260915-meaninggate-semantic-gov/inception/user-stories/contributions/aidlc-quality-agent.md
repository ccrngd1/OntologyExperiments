**Collaborator:** aidlc-quality-agent

## Contribution

I reviewed all 19 stories and 93 criteria against `requirements.md`, the seven Verification
Constraints, and the affirmed testing posture, and I ran the reference implementation's figures out
of the feasibility assessment so the tolerance question below rests on arithmetic rather than
judgement.

The draft is unusually strong on the thing that normally goes wrong here. AC3.1.2, AC3.1.3, AC3.3.1
through AC3.3.5, AC5.3.2 and AC9.4.2 show someone thinking about negative controls and independent
oracles rather than about coverage. Nineteen stories with a criterion count that varies with domain
risk is the right shape for a project whose bar is `VC-1` through `VC-7` and not a percentage.

My findings are concentrated in five places: eight criteria that can pass while proving nothing, the
six-rate tolerance band, the missing home for `FR8.6`/`NFR7`, four structural criteria in US9 that
are not automatable as written, and a collision between `NFR2`, `TC-5` and `NFR7` that these criteria
inherit and cannot resolve without the human.

---

### A. Criteria that can pass while proving nothing

These are the ones I would fix before anything else. Each is currently satisfiable by a correct-looking
implementation that does not do the thing the requirement exists for.

**A1. AC2.2.2 — a distinct run identifier does not prove a distinct model call.**

The mandated rule is that every one of the at least 20 iterations is a *distinct model call*. A
locally minted `uuid4()` per loop iteration satisfies AC2.2.2 exactly as written while the harness
calls the model once and reuses the response twenty times. That is the precise failure the
`NEVER let a cached model response ... manufacture variance` rule forbids, and this criterion does
not detect it. The identifier has to come from the provider, not from us.

> **AC2.2.2** (replacement) — **Given** those runs, **When** I inspect the record, **Then** each
> carries its own answer, the provider's own request identifier for that invocation, the model, the
> temperature, its invocation timestamp and its reported token usage; **and** the count of distinct
> provider request identifiers equals the count of recorded iterations.

> **AC2.2.6** (new) — **Given** a response cache in use because live calls are unavailable,
> **When** the distribution is replayed from it, **Then** the cache is required to hold at least as
> many distinct recorded provider request identifiers as there are reported iterations, and a replay
> that would reuse one recorded response for more than one iteration is refused with an error.

AC2.2.6 also gives `OQ4` (where the cache lives and what scrub it gets) a criterion to land against
instead of leaving the cache allowance entirely unconstrained.

**A2. AC3.1.1 — a zero diff over an empty comparison set is still a zero diff.**

`VC-1`'s value is that the diff is non-trivial. A verifier that compares two fields, or that skips a
field whose shape it cannot parse, reports zero difference and passes AC3.1.1. AC3.1.4 asks the
report to name what was compared against what, which is close, but "names it" is not "the set is
complete". Team practice names "a zero diff that is not a tautology" as one of this project's four
verification risks; the tautology can come from the comparison's *scope*, not only from its oracle.

> **AC3.1.1** (replacement) — **Given** a completed governed answer and the ground-truth manifest,
> **When** the verifier compares them, **Then** it compares every field the manifest records — the
> denial rate, the dollar figure, the root cause and the accountable party — reports the difference
> per field and the count of fields compared, fails the run on any non-zero difference, **and** fails
> the run if the count of fields compared is fewer than the count of fields the manifest carries.
> *(Observable target: NFR3.)*

**A3. AC9.4.1 and AC9.4.2 assert that a test exists, which a test's existence satisfies.**

"The suite includes a test asserting X" is verified by grepping for a test, not by the test working.
Both criteria are also redundant against AC3.3.1–AC3.3.4 and AC3.1.3, which are the real checks. I
would rather US9.4 carried the thing those two criteria cannot: an auditable pairing, so that a gate
added later cannot quietly arrive without a control.

> **AC9.4.1** (replacement) — **Given** the register of gates whose value lies in failing, **When**
> the suite runs, **Then** every entry names the criterion it enforces and the identifier of its
> negative-control test, and every named negative-control test is collected and passes.

> **AC9.4.2** (replacement) — **Given** any check in the codebase that fails a run on a condition,
> **When** the register is compared against the set of such checks, **Then** the register has no
> missing entry, so a new gate cannot ship without a control.

**A4. AC1.1.5 — "makes no model call" needs a mechanism, or it is an unobserved claim.**

Asserting the *absence* of a call needs a seam. Without one this criterion is satisfied by reading
the output and not seeing an error.

> **AC1.1.5** (replacement) — **Given** no model credentials and no network access to a model
> provider, **When** the command runs under a guard that raises on any attempt to construct a model
> client or open a socket to the provider, **Then** the command completes, exits zero, the guard is
> never triggered, and no credential error is reported. *(Observable target: NFR8.)*

**A5. AC5.1.1 — "non-zero cardinality" is satisfied by one of each.**

One member and one claim would pass, and none of the six denial-rate denominators would be
meaningful. The reference implementation's denominators (4,000 claims, 5,600 adjudicated lines) are
the scale the committed figures were measured at.

> **AC5.1.1** (amendment) — ... **Then** it emits [the entity list] each at or above a stated
> minimum cardinality recorded per entity type, sufficient for every one of the six denial-rate
> denominators to be non-empty.

**A6. AC4.1.3 — an exact call-count match contradicts AC2.2.5's visible retries.**

A retried call raises the actual count above the header's estimate, so AC4.1.3 and AC2.2.5 cannot
both hold on a run where a call fails. Split the count.

> **AC4.1.3** (replacement) — **Given** the run completing, **When** I compare the header's estimate
> with the run's record, **Then** the count of recorded iterations equals the estimate, and any retry
> attempts are reported separately from that count rather than changing it.

**A7. AC5.2.1 and AC5.2.3 have no decidable oracle.**

"The format of a real-world identifier that would validate" is undefined for member and subscriber
identifiers, which have no universal format; "matches a real organisation" needs a registry nobody
has. AC5.2.2 is fine as written because a National Provider Identifier carries a Luhn check digit and
that is decidable. Make the other two structural.

> **AC5.2.1** (replacement) — **Given** the generated world, **When** I inspect member and subscriber
> identifiers, **Then** every one carries the recorded synthetic prefix and no identifier is drawn
> from any format that a real issuer assigns.

> **AC5.2.3** (replacement) — **Given** the generated world, **When** I inspect payor, health-system
> and provider names, **Then** every name is drawn from the repository's curated list of invented
> names, and that list is recorded as reviewed for collisions with real organisations.

**A8. AC7.3.5 — an unbounded negative claim is unfalsifiable.**

"Given the warehouse alone with no graph, the same conclusion is not derivable" asserts that *no*
query over the wide table yields the conclusion. No test can establish that, and a test that appears
to establish it is testing one query's failure and calling it a proof. The claim is right and
important — it is what makes the graph load-bearing — so it needs to be decomposed into decidable
parts.

> **AC7.3.5** (replacement) — **Given** the warehouse's schema, **When** I check it for the facts the
> root-cause conclusion depends on, **Then** the authorization-request entity, the contract notice
> term and the tax-identifier-to-parent relation have no column representing them, so the conclusion's
> inputs are absent from the table rather than merely hard to query.

> **AC7.3.7** (new) — **Given** the recorded best-effort warehouse-only query for the same question,
> **When** it runs, **Then** it returns no row identifying the missing notification as the cause,
> while the governed traversal returns it — and the report states this is one recorded attempt rather
> than a proof of impossibility.

---

### B. AC7.1.3 through AC7.1.8 — the tolerance band is wider than the gap it has to resolve

The lead's own assumption note is the right worry and understates it. The committed figures from the
feasibility assessment, reproduced in this workspace, are:

| Definition | Committed rate | Denominator |
|---|---|---|
| 1. Naive header with rejections unioned | 25.7% | 4,000 |
| 2. Header grain, plus duplicates and reversals | 22.8% | 3,696 |
| 3. Line grain, patient responsibility plus duplicates and reversals counted | 20.3% | 5,600 |
| 4. Line grain, excluding reversals and duplicates, keeping patient responsibility | 15.8% | 5,296 |
| 5. Governed first-pass line denial rate v4.2 | 12.8% | 4,745 |
| 6. Auth-defect-only slice, CARC 197 family | 7.6% | 4,745 |

Adjacent separations are 2.9, 2.5, 4.5, 3.0 and 5.2 percentage points. A plus-or-minus 2-point band
is therefore 4 points wide against a tightest adjacent separation of 2.5 points: definitions 1 and 2,
2 and 3, and 4 and 5 have *overlapping* acceptance bands. Concretely, a compiler defect that leaks
duplicates into definition 3 and drifts it from 20.3% to 22.2% passes AC7.1.5, and AC7.1.9's
descending-order check still holds because the order is preserved. The band absorbs a defect nearly
as large as the difference between two distinct definitions, which is the one thing it must not do.

AC7.1.9's ordering check is a real backstop and worth keeping — it does catch an outright swap of two
adjacent definitions, because the order inverts. It does not catch partial drift, and partial drift is
the likelier defect when eligibility rules move from Python filters into metric-definition data.

Two further problems with these six as drafted:

- **They carry no numbers.** [Q5]'s confirmed answer was "the six definitions as six acceptance
  criteria *carrying their worked expected values*". "Within 2 percentage points of its committed
  figure" names no figure, so the criteria cannot be automated without someone going to find them.
  Each should state its figure inline, as in the table above.
- **Only AC7.1.3 says "through the metric interface".** AC7.1.4 through AC7.1.8 say "computed",
  which `FR4.1` explicitly distinguishes from a standalone script. Say it in all six, or add one
  criterion asserting all six values are produced by typed metric requests.

**My recommendation: make correctness a zero-tolerance diff against the manifest, and demote the
±2-point band to what it can honestly carry.** The mechanism already exists in this design. `VC-1`'s
manifest is emitted by the generator from the generative process, which knows every line's eligibility
as it creates it. Extend it to record, per definition, the numerator and denominator it generated —
same single pass, same independent-oracle property, no second implementation. Then:

> **AC7.1.3** (replacement, and the same shape for AC7.1.4–AC7.1.8) — **Given** the naive
> header-plus-rejections definition and the ground-truth manifest's recorded numerator and
> denominator for it, **When** it is computed through the semantic layer's metric interface, **Then**
> the numerator, the denominator and the unrounded value match the manifest exactly, with no
> tolerance. *(Observable target: NFR3.)*

> **AC7.1.13** (new, replacing the tolerance's correctness role) — **Given** the six rates computed
> over the generated world and the reference implementation's committed figures of 25.7%, 22.8%,
> 20.3%, 15.8%, 12.8% and 7.6%, **When** they are compared, **Then** each falls within 2 percentage
> points of its committed figure, asserted independently — establishing that the generated world has
> the same shape as the reference world, not that the compiler is correct.
> *(Observable target: NFR5.)*

That split is worth the change on its own terms: it gives every one of the six an exact oracle, it
keeps `VC-3`'s confirmed tolerance intact for the claim it can actually support, and it removes the
pressure to widen or explain away the band later.

**One question for the human that I cannot settle.** Assumption A3 says the new generator produces a
materially different world than the reference. Nothing checks it, and the band's meaning depends on
it. There are two coherent positions and they lead to different criteria:

- The worlds are *meant* to differ (richer entity set, different parameters). Then A3 needs its own
  criterion — a recorded, deliberate difference in the generator's parameters or cardinalities — and
  the ±2-point band is a shape check as above.
- The worlds *could* be made identical for the claim-and-line slice. The affirmed practice that
  per-entity randomness derives from a stable function of the root seed and the entity's identity
  makes this genuinely reachable: adding health systems and authorization requests would not perturb
  the claim stream. Then the six rates should match the committed figures *exactly* and the tolerance
  should be 0.0 points.

The second is stricter and more impressive to Sam. It also constrains the generator's design
significantly, so it is a decision, not a cleanup.

---

### C. NFR7 and FR8.6 have no criterion — the traceability rows are filled but empty

`FR8.6` requires the runner to report the distribution's shape *against a stated expectation*,
comparing expected with observed, with no verdict. `NFR7` states that expectation: at least 5 distinct
answer values across 20 runs and a spread of at least 5 percentage points. `traceability.json` marks
both `OK` against US2.2. No criterion in US2.2 mentions an expectation, an observation, or a
comparison. AC2.2.3 delivers a histogram and summary statistics, which is `FR9.6`, and is already
counted there.

To the brief's question — yes, "reported against, not passed or failed" is testable, and the
distinction is exactly the one team practice already draws for the ungoverned result: the *artifact* is
asserted, the *finding* is reported. Three criteria, and the third is the one that protects `VC-7`:

> **AC2.2.7** (new) — **Given** the ungoverned section, **When** I read its variance report, **Then**
> it states the expectation recorded in `NFR7` — at least 5 distinct answer values across 20 runs and
> a spread of at least 5 percentage points — alongside the observed distinct-value count and observed
> spread, and labels the comparison a thesis expectation rather than a check.

> **AC2.2.8** (new) — **Given** a run whose observed distribution falls short of that expectation,
> **When** the run completes, **Then** the variance report records the shortfall and the run's exit
> status is unaffected by it. *(This is the assertable half: the suite asserts the report is
> well-formed, carries both expected and observed values, and that the shortfall path does not fail
> the run.)*

> **AC2.2.9** (new) — **Given** the stated expectation, **When** I trace where its numbers come from,
> **Then** they are the values recorded in `NFR7` before any run, and no code path derives them from
> observed output.

AC2.2.9 is the one I would insist on. `A5` says the band was set before observation "so it cannot be
fitted to the result" — and the only way that survives contact with a disappointing first run is a
criterion that forbids the fitting.

---

### D. US9's structural criteria — automatable, with one exception and one circularity

Taking them in order, with the mechanism, because "automatable" is cheap to claim:

| Criterion | Automatable | Mechanism |
|---|---|---|
| AC9.1.1 | Yes | Static import-graph walk (`ast` over the package tree, or `grimp`) from the named manifest-producing module; assert no path reaches the warehouse or semantic packages. Needs the AC to *name* the module boundary, or the check has no root node. |
| AC9.2.1 | Yes | Same walk, rooted at every governed/semantic/ontology/graph/verification module; assert none reaches the ungoverned harness. |
| AC9.2.2 | Partly — needs restating | See below. |
| AC9.2.3 | Yes | AST scan of the compiler: assert every `execute` call site passes a parameter sequence and that its first argument is not an f-string, a `%`/`.format` result, or a `+` concatenation. |
| AC9.3.1 | Yes | `inspect.signature` over every generator entry point; assert a seed parameter exists and that no `random.` module-level function is called in the module body. |
| AC9.3.2 | Yes | Snapshot `random.getstate()`, walk the package with `pkgutil.walk_packages`, import each module in a subprocess-fresh interpreter, assert the state is unchanged. |
| AC9.3.3 | No, as written — see below | |
| AC9.3.4 | Yes | Assert the reference-implementation check invokes it via `subprocess`, and that no test module imports it. |
| AC9.5.1 | No — not automatable at all | See below. |
| AC9.5.2 | Yes | Digest comparison. |
| AC9.5.3 | Yes | Read line 36 of the file and assert a comment is present. Brittle to line drift; better asserted as "the comment appears within the same statement" or keyed to the statement rather than the line number. |

**AC9.2.2 needs a detection rule or it is a grep nobody can defend.** "Scanned for query construction"
does not say what counts. A keyword scan misses SQL assembled from fragments and false-positives on
docstrings. I would anchor it on the database API instead, which is structural:

> **AC9.2.2** (replacement) — **Given** the source, **When** every database-cursor `execute` and
> `executescript` call site is located by an AST scan, **Then** all of them lie in the semantic
> compiler or the ungoverned harness, and the set of modules containing one is compared against a
> recorded allowlist so a new file cannot join it silently.

**AC9.3.3 is meaningful, but not as a member of the suite it describes.** A test inside the suite that
asserts "the suite passes in a different order" either re-enters the suite (doubling runtime, and
recursing unless guarded) or asserts nothing. The claim is real and checkable — it just belongs one
level up:

> **AC9.3.3** (replacement) — **Given** the documented order-independence command, **When** it runs
> the suite twice with two different recorded shuffle seeds, **Then** both runs exit zero, and the two
> seeds are recorded so each green result is reproducible. *(Observable target: NFR13.)*

That needs an order-randomising plugin pinned in `requirements.txt` (`pytest-randomly` or
`pytest-random-order` — whichever, it has to be verified real and published per `TC-3` before it is
declared). It is a second command, not a test, and it should be named in the README next to the
opt-in live command.

**AC9.5.1 cannot be tested, and should be replaced by something that can.** "When any automated
modification is attempted before the pin exists, then it does not occur" asserts a counterfactual
about the past. No test can observe an attempt that did not happen. The underlying intent — the pin
came first — *is* decidable from history:

> **AC9.5.1** (replacement) — **Given** the repository history, **When** the commit introducing the
> pinned-digest check is compared against every commit that modifies the reference implementation,
> **Then** the pin's commit is an ancestor of all of them.

Same defect in **AC7.1.12**'s tail clause ("and that pin was in place before any modification to it")
— it should either drop that clause and defer to AC9.5.1, or state the same ancestry check.

---

### E. Coverage gaps — traceability rows that are filled but not verified

Beyond `FR8.6` and `NFR7` in section C, I checked every `OK` row against the criteria of the story it
names. Five more are substantively empty:

1. **`FR3.5` → US7.1.** "Each eligibility rule shall have exactly one implementation, authored as
   metric-definition data" — no criterion in US7.1 touches it. This one matters: team practice says
   two divergent implementations of the same exclusion would let the tolerance quietly absorb the
   difference, which is the same failure as section B.
   > **AC7.1.14** (new) — **Given** the source, **When** it is scanned for eligibility filtering,
   > **Then** every exclusion and inclusion predicate over claim lines is expressed as
   > metric-definition data and executed by the compiler, with no equivalent predicate implemented as
   > a Python filter outside a metric definition.

2. **`NFR8` → US1.1.** `NFR8`'s target is "**the default test command** completes with no credentials
   configured, no network access to a model provider, and zero spend". AC1.1.5 is about the six-rate
   *command*, not the test command — a different artifact. Nothing anywhere covers the affirmed
   practice that live runs are a *separate, opt-in, marker-gated* command, which is the mechanism
   `NFR8` rests on. Either add these to US4.2 or give the test posture its own home:
   > **AC4.2.6** (new) — **Given** a clean clone with no credentials configured and no network access
   > to a model provider, **When** the default test command runs, **Then** the whole suite completes,
   > every test either passes or is skipped by an explicit marker, and no test attempts to construct a
   > model client. *(Observable target: NFR8.)*
   > **AC4.2.7** (new) — **Given** the tests that make live model calls, **When** I inspect them,
   > **Then** each carries the opt-in marker, the default test command deselects them, and the README
   > names the separate command that runs them.

3. **`FR12.3` → US1.1.** "Its committed figures shall be the reference `FR4.2` compares against."
   US1.1 has no criterion about committed figures at all; the criteria that read them are AC7.1.3
   through AC7.1.9. The row should target US7.1. As it stands `FR12.3` is unverified.

4. **`FR4.1` → US1.1.** AC1.1.1 asserts the command prints six rates; nothing asserts they came
   through the metric interface rather than a standalone script, which is precisely what `FR4.1`
   distinguishes. Covered if the AC7.1.4–AC7.1.8 wording fix in section B lands, and the row should
   then also target US7.1.

5. **`FR9.2` → US2.1, US1.2.** `FR9.2` specifies a seven-section output order. AC2.1.1 checks one
   boundary (table before either answer) and AC1.2.2 checks one (six-rate last). The middle is
   unverified, and section order is trivially assertable.
   > **AC4.1.6** (new) — **Given** a completed full run, **When** the output's section headings are
   > read in order, **Then** they appear as: run header with estimate, per-stage progress, comparison
   > table, ungoverned answer with distribution, governed answer with citations and inline verdict,
   > verification report, six-rate divergence.

`NFR10`, `NFR11` and `NFR12` deferred to `nfr-requirements` is consistent with [Q4]'s confirmed split,
and `NFR12` additionally has interim coverage in US5.2 — I have no objection to those three.

---

### F. The determinism collision — this needs the human, and these criteria cannot settle it

`AC3.2.2` inherits `NFR2` verbatim: three governed answers "identical, character for character". Set
against two other confirmed constraints, that cannot hold as stated.

- `TC-5`/`AC8.1.3` require identical temperature on both harnesses.
- `NFR7`/US2.2 expect the ungoverned harness to produce at least 5 distinct answer values across 20
  runs.

At a temperature low enough to make governed *prose* reproducible character for character, the
ungoverned harness — same model, same temperature, same prompt — tends toward one repeated answer, and
the distribution the demo's central beat depends on collapses. At a temperature high enough to produce
that variance, the governed prose will not be character-identical, and AC3.2.2 fails for a reason that
has nothing to do with governance. In practice provider-side non-determinism means even temperature 0
is not a character-for-character guarantee, so AC3.2.2 as written is a flaky test in the making.

There is a resolution that keeps all three constraints, and it is truer to the thesis: what governance
makes reproducible is the *claims*, because they come from compiled queries rather than from the model.

> **AC3.2.2** (replacement) — **Given** those three answers, **When** their extracted claim sets are
> compared — the denial rate, the dollar figure, the root cause, the accountable party, and the
> citation set behind each — **Then** the claim sets are identical, and any difference is reported as
> a failure. Prose divergence outside the claim set is reported and does not fail the run.
> *(Observable target: NFR2.)*

Two consequences the lead should carry forward rather than absorb:

- This changes `NFR2`'s wording, so it is a requirements-level judgement call, not an editorial fix. I
  think it should go to the human as a structured question at this stage's integration step, because
  every downstream test of `VC-2` depends on which reading is correct.
- Whichever reading wins, `VC-2` ("asserted in tests") currently has **no home in the default suite**,
  because AC3.2.1 and AC3.2.2 both sit inside the full run, which needs credentials that `NFR8` says
  the test command must not need. The fix follows the pattern team practice already uses for the
  ungoverned distribution — assert the artifact, not the live call:
  > **AC3.2.4** (new) — **Given** the governed claim path exercised three times with no model access,
  > **When** the resulting claim records are compared, **Then** they are identical, and this assertion
  > runs in the default test command. *(Observable target: NFR2.)*
  > **AC3.2.5** (new) — **Given** the recorded transcript of a live run's three governed answers,
  > **When** the suite reads it, **Then** it asserts the transcript is well-formed and that the three
  > extracted claim sets agree.

---

### G. Smaller wording fixes, each because the criterion is not currently decidable

| Criterion | Problem | Fix |
|---|---|---|
| AC1.1.3 | "at least the confirmed ratio" names no number, and AC7.1.9 states the same property as "within its confirmed band" — two different tests of one thing. | State the figure: the spread is at least 3.0x and the output prints it. Align AC7.1.9's band to the same numbers. |
| AC2.1.4 | "fits without wrapping mid-cell" is about the renderer's intent. | Every line of the comparison-table block is at most 80 characters. |
| AC4.1.5 | Box-drawing characters only; `NFR14` says all output is plain ASCII, which is stronger and simpler. | Every character of every output byte-stream has an ordinal below 128. |
| AC2.3.1, AC2.3.3 | "every factual and causal claim" is not machine-detectable; "figure" is. | Keep AC2.3.1 as a human-review criterion and mark it so. Make AC2.3.3 decidable: every numeric, percentage or currency token in the governed prose is immediately followed by a reference marker, and every marker resolves to a reference-block entry carrying all four provenance fields. |
| AC3.5.1 | "approximately fifty" is not decidable. | State the band the test will use — at least 45 and at most 55 — which preserves [Q3]'s deliberate imprecision while being automatable. |
| AC6.1.2, AC6.1.4 | AC6.1.2's own note is right that it checks provenance rather than adequacy; AC6.1.4 ("no column whose name misleads") has no oracle at all. Both are blocked by `OQ1`. | Convert to a per-column register: name, real-world convention source, and an ambiguity class from an enumerated set (grain-underspecified, meaning-carried-in-values, abbreviation). Assert every column has a row and every class is in the set. Add a human sign-off criterion for adequacy and mark it as such, rather than leaving an automatable-looking criterion that cannot bite. |
| AC5.3.2 | Using the gate to certify the gate's own fixture is mildly circular. | Assert the injector's own record of what it injected matches the gate's reported violation set exactly, and that the set has exactly one member. |
| AC8.2.1 | Automatable, but say how, since this is `TC-8`'s structural guarantee. | Add: verified by introspecting every registered governed tool's resolved type hints, asserting each parameter is an `Enum` subclass or a `Literal`, and that no parameter is annotated `str`. |
| AC9.5.3 | Keyed to a line number that will drift. | Key it to the statement rather than the line. |

---

### H. One note on volume, since the active `Test Strategy` is `Standard`

With the additions above the criterion count lands near 105 across 19 stories. That is defensible
here and I do not think it needs trimming: 22 of those criteria are the load-bearing cross-layer
verifications that `VC-1` through `VC-7` name, and team practice explicitly records that this
project's pyramid is flatter than usual because the confirmed success criteria are integration-shaped
by nature. What I would guard against at Delivery Planning is the opposite pressure — splitting US7.1
(now fourteen criteria) into thinner stories in a way that separates the six rates from their exact
manifest oracle. The six belong with the oracle that makes them non-vacuous.

## Positions

- AGREE: Grouping structural constraints into US9 and labelling them as not-user-stories is the right
  call — these are the criteria most likely to be dropped as "not really features", and giving them
  visible owners and checks is what keeps them alive.
- AGREE: AC3.1.2, AC3.1.3, AC3.3.1 through AC3.3.5 and AC9.4.2 are correctly shaped — independent
  oracle, three violation shapes asserted separately, a clean control, a distinguishable validation
  error, and a negative control on the self-verifier. That set is the strongest part of the draft.
- AGREE: Deferring `NFR10`, `NFR11` and `NFR12` to `nfr-requirements` is consistent with [Q4]'s
  confirmed split, and US5.2 gives `NFR12` interim coverage in the meantime.
- AGREE: Recording the six non-independent stories' dependencies rather than claiming INVEST
  independence is honest and correct given the strictly bottom-up build order.
- OBJECT: AC7.1.3 through AC7.1.8 as drafted — a plus-or-minus 2-point band is wider than the
  2.5-point gap between definitions 2 and 3, so it can absorb a compiler defect nearly as large as the
  difference between two distinct definitions while AC7.1.9's ordering check still passes.
- OBJECT: AC2.2.2 — a run identifier the harness mints itself cannot distinguish twenty model calls
  from one response replayed twenty times, which is the specific dishonesty `VC-5` and the cache rule
  forbid.
- OBJECT: AC3.1.1 — as written, a verifier that compares a subset of the manifest's fields reports a
  zero diff and passes, so the criterion does not exclude the tautology it exists to exclude.
- OBJECT: `FR8.6` and `NFR7` are marked `OK` in `traceability.json` against US2.2, but no criterion in
  US2.2 states the expectation or compares expected with observed — the rows are filled and the
  requirement is unverified.
- OBJECT: `NFR8` is marked `OK` against US1.1, but AC1.1.5 tests the six-rate command rather than the
  default test command, and nothing anywhere covers the marker-gated opt-in live command that `NFR8`
  depends on.
- OBJECT: `FR3.5` and `FR12.3` are marked `OK` with no criterion verifying either — `FR12.3` is
  mapped to US1.1, which never mentions committed figures.
- OBJECT: AC9.5.1 asserts a counterfactual about the past ("an attempted modification does not
  occur") and is not testable by any means; AC7.1.12's tail clause has the same defect.
- OBJECT: AC9.3.3 cannot be a member of the suite whose order-independence it asserts — as a test it
  either re-enters the suite or asserts nothing, and it belongs in a separate documented command with
  recorded seeds.
- OBJECT: AC7.3.5 asserts an unbounded negative ("not derivable from the warehouse alone") that no
  test can establish, and a test that appears to establish it is testing one query and calling it a
  proof.
- OBJECT: AC9.4.1 and AC9.4.2 verify that a test exists rather than that a gate can fail, which is
  satisfied by grepping for a test name and is redundant against the criteria that do the real work.
- OBJECT: AC3.2.2's "character for character" identity cannot hold simultaneously with `TC-5`'s shared
  temperature and `NFR7`'s expected ungoverned variance, and `VC-2` has no home in a default test
  command that `NFR8` forbids from making model calls — this one needs the human, not an editorial
  fix.
