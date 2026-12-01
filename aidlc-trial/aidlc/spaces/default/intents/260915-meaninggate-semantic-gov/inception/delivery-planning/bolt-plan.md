# Bolt Plan — MeaningGate

Ten **Bolts**, where a Bolt is one build pass over a piece of the work that ends in something that runs. Nine
of them are a single Unit of Work from `../units-generation/unit-of-work.md`; the tenth exists because one
check has to move out of its unit to satisfy a confirmed criterion.

**There is no walking skeleton here** — no thin end-to-end slice built ahead of the real work to prove the
architecture hangs together. That ceremony was offered at practices discovery and declined: the confirmed
scope sequences the layers strictly bottom-up and treats nothing before the two harnesses as showable, so
Bolt 1 is an ordinary gated increment rather than a throwaway proof.

Every Bolt is executed in this session by the AI developer agent, with the human approving as we go. There is
one operator, so there are no mobs to assign and no Program Board.

## The sequence

| # | Bolt | Unit(s) | Complexity | Ends with |
|---|---|---|---|---|
| 1 | `packaging-and-corrections` | U1 `packaging` | S | A clean clone installs and `pytest` runs, with ten upstream corrections applied |
| 2 | `reference-pin` | part of U8 `verification` | S | The reference implementation's output pinned by digest; its freeze lifted |
| 3 | `foundations` | U2 `foundations` | M | Run-record format, model transport and output vocabulary, all testable without credentials |
| 4 | `synthetic-data` | U3 `synthetic-data` | L | A deterministic world, its ground-truth manifest, the wide table, and a signed-off column register |
| 5 | `ontology` | U4 `ontology` | M | A formal model whose validation gate bites in both directions |
| 6 | `semantic-layer` | U5 `semantic-layer` | L | Seven metric definitions as data, compiled deterministically, each result carrying four-part provenance |
| 7 | `harnesses` | U6 `harnesses` | M | Two agents over the same data and model — the first point the thesis is observable |
| 8 | `refusal-evaluation` | U7 `refusal-evaluation` | S | 45–55 adversarial questions and their scored results |
| 9 | `verification` | U8 `verification` (remainder) | L | The zero diff, run-to-run identity, every negative control |
| 10 | `runner` | U9 `runner` | M | One command, seven output sections, three exit statuses |

The order follows the dependency topology exactly, with one deliberate exception at Bolt 2. The rationale,
including why no risk-first reordering was available, is in `risk-and-sequencing-rationale.md`.

---

## Bolt 1 — `packaging-and-corrections`

**Units.** U1 `packaging`.

**Also carries the correction pass.** Ten corrections owed to upstream artifacts land here, before any unit is
designed, so that Functional Design and NFR Requirements read corrected inputs rather than inheriting a queue.
Two of the ten change what gets built rather than how it reads: the model-free path is currently
unrepresentable in three contracts, and `TC-5`'s text contemplates two sources of divergence where three were
measured. The full list is in `../contract-design/reviews/` and the assumption registers of the two
`units-generation` artifacts.

**Definition of done.**
- A fresh virtual environment on Python 3.11 or newer, a clean clone, `pip install -r requirements.txt`, and
  the documented command — all working with no undocumented manual step (`LC-2`).
- Every dependency pinned to an exact version (`TC-2`), every package confirmed real and published (`TC-3`).
- `ruff`, `mypy` and `pytest` configured in `pyproject.toml`; `ruff` at 88 columns; `mypy` over `meaninggate/`.
- The lint and type exclusion protecting the reference implementation is in place at **both** its current root
  path and the glob covering wherever it lands after the rename, and it is not lifted in this Bolt.
- `.gitignore` excludes the virtual environment directory.
- A licence file exists.
- The trunk is renamed from `master` to `main`.
- The ten corrections are applied and each one's destination artifact names the change and its date.

**Confidence hypothesis.** That clone-and-run works on a machine that is not this one. `LC-2` is a confirmed
success criterion and this is the earliest point it can be tested; everything after this Bolt assumes it.

**Expected demo.** A clean clone in a throwaway directory, installed and running `pytest` to a green (empty)
suite.

---

## Bolt 2 — `reference-pin`

**Units.** The `ReferenceDenialRateSpike` component, carved out of U8 `verification`.

**Why it is not in Bolt 9 with the rest of its unit.** `FR12.2` requires the reference implementation's output
to be pinned by digest **before the file is modified in any way**, and `AC9.5.1` states the same requirement
as repository history: the pin's commit must be an ancestor of every commit that touches the file. The
component sits at depth 6 of the dependency chain but depends on nothing, so a purely topological reading
would schedule the pin seventh — long after `packaging` has had to configure tooling around a file it must not
touch, and long after the first opportunity to modify it. It goes second instead. It cannot go *first*,
because its own verification is a test and `pytest` does not exist until Bolt 1.

**Definition of done.**
- The pinned digest test exists and passes: the script's stdout hashes to
  `096eb20d63602fb9afe416947cd953906ab2313a237b26192231164d71783ee7`.
- The six rates, their descending order and the spread ratio are all covered by that digest.
- The check runs the script as a **subprocess**, never importing it, so a fresh interpreter gets a fresh
  random stream and the test cannot depend on being first to draw from a shared one.
- Only then: the file is renamed into the package under an importable module name, and the comment recording
  that the line-count draw is load-bearing is added. Both are exempt from the freeze and both come after the
  pin.

**Confidence hypothesis.** That the six figures this project cites as evidence are reproducible and now
protected. Until this passes, every published rate is an unguarded claim — a lint autofix or an import
reorder would shift all six by 1.3 to 2.2 percentage points and nothing would notice.

**Expected demo.** The digest test passing, then deliberately reordering the draw in a scratch copy and
watching it fail.

---

## Bolt 3 — `foundations`

**Units.** U2 `foundations` — the run-record store, the model client, the output vocabulary.

**Definition of done.**
- The run record's two-level format (one run header, many iterations, a terminal completion record) round-trips,
  and the invariant that distinct provider request identifiers equal recorded iterations holds.
- The model client's error taxonomy behaves as specified: throttling and timeouts retry with backoff;
  access-denied and model-not-enabled fail fast naming the model and region.
- **No canned, stubbed or cached-as-live answer can be returned in place of a live call**, asserted.
- The output vocabulary renders all four status tokens at fixed width, and terminal capability detection is
  tested on both the attached and piped paths.
- Every assertion in this Bolt runs with no credentials.

**Confidence hypothesis.** That the identical-model-and-temperature guarantee is structural rather than
asserted. Both harnesses will draw from this one client, so if it is right here it cannot drift later.

**Expected demo.** The vocabulary rendering a sample report block, piped and attached, showing identical
content and different progress behaviour.

---

## Bolt 4 — `synthetic-data`

**Units.** U3 `synthetic-data` — generator, manifest emitter, violation injector, warehouse.

**This Bolt carries a mitigation pulled forward from the top risk.** `AC6.1.3`'s human sign-off on the column
register happens here rather than being deferred, so the schema's naming is judged realistic before four more
units are built on top of it. See `risk-and-sequencing-rationale.md`.

**Definition of done.**
- Generation is deterministic: two runs at the same seed produce byte-identical world and manifest.
- The manifest is emitted in the same pass as the data, and an import-graph assertion proves the emitter
  cannot reach the path it validates.
- The manifest carries all four values it owes — the governed denial rate, the dollar figure, the root cause,
  the accountable party — plus per-definition numerator, denominator and exact value.
- The wide table exists with both header-grain and line-grain columns and at least one whose meaning is
  carried in coded values; the schema dump contains names and types and nothing else.
- Every column has a register row carrying its ambiguity class; **a person has signed off that the naming is
  realistically ambiguous rather than deliberately misleading, naming the source consulted.**
- Three violation shapes are independently addressable, plus one clean control.
- Randomness is owned: seeds passed as parameters, no module-level side effects at import.

**Confidence hypothesis.** That a realistically cryptic schema can be generated without becoming a rigged
trap — the property `VC-7` makes a success criterion and the one that no test can fully establish.

**Expected demo.** The schema dump beside the column register, read together, plus the same seed run twice
with identical digests.

---

## Bolt 5 — `ontology`

**Units.** U4 `ontology` — formal model, validation gate, graph traversal.

**Definition of done.**
- The gate has three distinguishable outcomes, and a validation *error* is never reported as a caught
  semantic violation.
- A passing test asserts the gate **rejects each of the three seeded violation shapes** and **accepts clean
  data** — both directions, as the subject under test.
- The validation invocation is not wrapped in a bare or broad `except`.
- Traversal supports the inference from absence, and resolves policy citations.
- Every traversal input is an enumerated type; no free text reaches the graph.

**Confidence hypothesis.** That the gate bites. A gate with no negative control is unproven however green the
suite looks, and this is the Bolt where that stops being an aspiration.

**Expected demo.** The gate run against each violation fixture in turn, naming the shape it caught, then
against the clean world and passing.

---

## Bolt 6 — `semantic-layer`

**Units.** U5 `semantic-layer` — definition registry, compiler, executor.

**Definition of done.**
- Seven metric definitions exist as data, each carrying grain, numerator, exclusions, time anchor, owner,
  version and its confusable neighbours.
- Every eligibility rule has exactly one implementation, authored as data, never re-implemented as a Python
  filter.
- No semantic literal appears in a computation; the status and group codes are enumerations.
- Every compiled query carries an `ORDER BY` whose key set is a unique key of the result, with a negative
  control proving the check fails on a non-total ordering.
- SQL returns integer counts and integer minor-unit sums only; every division happens in Python.
- The result record carries four-part provenance and an explicit undefined for an empty population — never a
  bare number, never a zero.
- The six rates reproduce within one percentage point of the reference figures, with ordering and spread
  holding, each asserted separately.

**Confidence hypothesis.** That definitions-as-data actually produces the six divergent rates from one
dataset. This is the project's whole thesis expressed as code for the first time, and it is testable here
without any model involved.

**Expected demo.** The six rates printed from the metric layer, matching the pinned reference figures.

---

## Bolt 7 — `harnesses`

**Units.** U6 `harnesses` — the ungoverned and governed agents.

**This is the first Bolt at which the top risk is observable.** Everything before it is preparation.

**Definition of done.**
- Two independent harnesses sharing only the model client; an import-graph assertion proves the ungoverned
  one cannot reach the semantic layer, the ontology or the graph.
- A scan proves SQL construction happens in exactly two modules.
- No governed tool signature accepts free text, an SQL fragment or an arbitrary predicate.
- At least twenty ungoverned iterations, every one a distinct model call, each recorded with its provider
  request identifier, model, temperature, timestamp and token usage.
- A failed call is recorded as an error outcome, never dropped and never silently retried away.
- Identical model and temperature on both paths, sourced from one client.
- Ungoverned iterations are grouped by their authored query text, so variance from row order is separable
  from variance from the model or the semantics.

**Confidence hypothesis.** The thesis itself: that the same model over the same data diverges when the
semantics are ungoverned and converges when they are not. This Bolt can falsify the project's premise — and
if it does, that is an honest negative result reported as a finding, not a failed build.

**Expected demo.** Twenty ungoverned answers side by side with three governed ones, and the distinct-query
count beside the distinct-answer count.

---

## Bolt 8 — `refusal-evaluation`

**Units.** U7 `refusal-evaluation`.

**Definition of done.**
- Between 45 and 55 questions, each recording its expected behaviour and whether it is scored for correctness.
- At least one invites an unsupported claim, one asks for a metric that does not exist, and one asks for a
  causal conclusion the graph cannot support.
- Exactly one entry is scored for correctness, and the set records why.
- The scored-result artifact carries a run identifier and date.
- Authoring and format work need no credentials; only the scoring run does, and it is a separate opt-in
  command that never runs as part of the demo.

**Confidence hypothesis.** That the governed path is genuinely governed rather than tuned to one question —
the objection a sceptical reader raises first.

**Expected demo.** The governed harness declining to answer three questions it cannot support, with its
reasons.

---

## Bolt 9 — `verification`

**Units.** U8 `verification`, less the pin already delivered in Bolt 2.

**Definition of done.**
- The governed answer is diffed against the ground-truth manifest for a **zero diff**, comparing two
  independent paths.
- Run-to-run identity of the governed answer is asserted in tests.
- **Every gate has a negative control**: the self-verifier produces a non-zero diff when fed a deliberately
  wrong metric definition.
- The distribution is reported as a measurement with its range, median and distinct counts — never as a check
  that passes or fails.
- The evaluation-set check reports `SKIPPED` when no scored results exist, which is the normal case.
- The whole suite runs with no credentials and no spend.

**Confidence hypothesis.** That the artifact can check itself. Four of five confirmed success criteria are
assertions this unit makes, so this Bolt is where the project's distinguishing claim either holds or does not.

**Expected demo.** The verification block, then the same suite against a deliberately corrupted metric
definition, failing.

---

## Bolt 10 — `runner`

**Units.** U9 `runner` — the demonstration runner and the report composer.

**Definition of done.**
- One documented command produces the side-by-side contrast and the verification report.
- Exactly seven output sections in their specified order, each opening with a text header.
- Three exit statuses, with broken outranking not-demonstrated, and no status outside that set.
- A run with no credentials fails informatively, naming what to configure and the model-free command.
- The model-free command completes with no credentials at all.
- Plain ASCII; the comparison table fits 80 columns.
- Both output paths tested: colour and in-place progress attached, neither when piped.
- The three accessibility properties hold on both paths.

**Confidence hypothesis.** That a reader who has never seen this project understands the contrast in the time
it takes to read one screen. Everything before this is machinery; this Bolt is the only thing a prospective
customer actually looks at.

**Expected demo.** The command, run clean.

## Sources

- `../units-generation/unit-of-work.md` and `unit-of-work-dependency.md` — the nine units, their complexity
  estimates and the 27-edge topology this sequence walks.
- `../units-generation/unit-of-work-story-map.md` — the per-unit story assignments each definition of done
  draws on.
- `../contract-design/contract-summary.md` — the seventeen contracts, the query rules, and the corrections
  Bolt 1 carries.
- `../requirements-analysis/requirements.md`, `../user-stories/stories.md` — the criteria quoted in each
  definition of done.
- `../domain-design/components.md` — component-to-unit membership, including the spike carved out at Bolt 2.
- `aidlc/spaces/default/memory/team.md` — the affirmed practices fixing the bottom-up order, the absence of a
  walking skeleton, and the per-layer definition of done.
- `delivery-planning-questions.md` — the four confirmed answers this plan implements.

## Assumptions & Open Questions

- **A1 — Bolt 7 is the earliest observation of the top risk**, and the dependency chain does not permit moving
  it earlier. Recorded, with its mitigations, in `risk-and-sequencing-rationale.md`.
- **A2 — `OQ1` gates Bolt 4's sign-off.** No source for real payor column-naming conventions exists in this
  workspace; public X12 and CMS documentation is a proposal the human has yet to confirm. Bolt 4 cannot
  complete its register sign-off until that is settled.
- **A3 — Complexity estimates are inherited from Units Generation** and are relative rather than calibrated.
  They inform expectations, not commitments.
- **A4 — No Bolt is estimated in time.** One operator, no deadline recorded, and nothing upstream states a
  velocity; a duration here would be invention.
- **A5 — Bolt 2 splits a unit across Bolts**, which the unit-level topology does not anticipate. The rest of
  U8 arrives at Bolt 9, and Bolt 9's definition of done excludes what Bolt 2 already delivered.
