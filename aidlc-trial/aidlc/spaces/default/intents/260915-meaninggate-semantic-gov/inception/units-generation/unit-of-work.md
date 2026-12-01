# Units of Work — MeaningGate

Nine units, grouping the twenty components of `../domain-design/components.md` along the layer
boundaries the affirmed practices already fix ("file organization follows the layer boundaries, because
here the layers are the features"). Every unit is a directory under `meaninggate/` in one installable
Python package; there is no deployed service and no environment, so "deployment model" here describes
how a unit is *consumed* inside that package rather than where it runs.

This artifact describes **what each unit is and owns**. The topology is in
`unit-of-work-dependency.md`. Neither chooses a build order — that is Delivery Planning's economic
decision, taken with this DAG as its input.

## Unit register

| Unit ID | Directory | Name | Kind | Deployment model | Complexity |
|---|---|---|---|---|---|
| U1 | `u1-packaging` | `packaging` | `packaging` | shared | S |
| U2 | `u2-foundations` | `foundations` | `library` | embedded | M |
| U3 | `u3-synthetic-data` | `synthetic-data` | `library` | embedded | L |
| U4 | `u4-ontology` | `ontology` | `library` | embedded | M |
| U5 | `u5-semantic-layer` | `semantic-layer` | `library` | embedded | L |
| U6 | `u6-harnesses` | `harnesses` | `library` | embedded | M |
| U7 | `u7-refusal-evaluation` | `refusal-evaluation` | `library` | embedded | S |
| U8 | `u8-verification` | `verification` | `library` | embedded | L |
| U9 | `u9-runner` | `runner` | `library` | standalone | M |

Every unit is tagged `library` except U1 (`packaging`) and, notably, U9. The runner is **not** a
`service`: `service` means a deployed executable, and this project has no deployment at all — the
runner is a module with a command-line entry point, consumed from a clean clone. Tagging it `service`
would pull a scalability and deployment design-artifact matrix into Construction for a unit that has
neither.

Complexity is relative and unitless. `L` marks the three units carrying the project's hard problems:
determinism plus a deliberately ambiguous eighty-column schema (U3), metric definitions as data with
four-part provenance on every claim (U5), and the self-verification spine (U8).

---

## U1 — `packaging`

**Owns.** The dependency manifest with exact pins, the tool configuration, the licence, and the README
carrying the run instructions and the exit-status register.

**Delivers.** `requirements.txt` (exact pins, `TC-2`), `pyproject.toml` (the `ruff`, `mypy` and
`pytest` configuration), `LICENSE`, `README.md`, and the `meaninggate/` package skeleton with its
`__init__.py`.

**Boundary.** Build and distribution artefacts only. No domain logic, no application code beyond the
empty package structure. The README's *content* about what the demo does is written here; the values
it quotes come from the units that produce them.

**Why it is a unit rather than a chore.** The affirmed practice is explicit: "a dependency manifest has
to exist before any runner, linter or type checker can, and that manifest is Construction's first act."
Every other unit's definition of done includes its own passing assertions, and no assertion can run
before `pytest` is installed and configured. Making this a unit puts that fact in the topology instead
of leaving it as an assumption.

**Implementation notes.**
- The package directory is `meaninggate/` at the repository root (`LC-1`); it does not exist yet.
- Python 3.11 or newer in a dedicated virtual environment (`TC-1`); the verified interpreter is
  `~/.local/bin/python3.12`.
- Every declared package must be confirmed real and published before it is written down (`TC-3`).
- The licence lands before the repository is shared outside the team, not at the end.
- `ruff` is configured to 88 columns for both lint and format; `mypy` covers `meaninggate/`.
- **The `ruff` and `mypy` configuration must exclude the reference implementation until U8 pins its
  output**, and the exclusion must cover **both** the current root path `six-denial-rates.py` **and**
  wherever the file lands after the rename. `FR12.1` and `AC9.5.5` move it into the package under an
  importable module name, and `AC9.5.4` exempts exactly that rename from the freeze — so a
  filename-keyed exclusion at the root silently stops matching the moment the rename lands, and
  `ruff format` acquires the highest-severity file in the codebase while every check still looks green.
- **The post-rename exclusion is written as a glob or a directory, never as a guessed filename.** No
  artifact fixes the new module name: `FR12.1` says only that it "shall keep an importable module name"
  and `AC9.5.5` only that it lives "inside the package under an importable module name". A second
  exclusion entry naming a path nobody has decided is a no-op that looks like a mitigation, which
  reproduces the original trap with the guard visibly in place. Exclude the directory that will hold it
  (or a pattern such as `meaninggate/**/*denial*rate*.py`) so the entry cannot miss. Whoever chooses the
  module name owes U1 that name; until then the glob is the contract.
- **The exclusion is removed only in the same change that lands the passing pin**, never earlier and
  never as a tidy-up. **`FR12.2` is the governing requirement and it is unambiguous: the pin "shall be in
  place before the file is modified in any way", verified as "the pinned digest test exists and passes
  before any edit to the file."** `AC9.5.1` says the same thing in history terms — the pin's commit is an
  ancestor of every commit that modifies the file — and both exempt moves are such commits. So **the pin
  precedes the rename and the comment**, and `AC9.5.4`'s two exemptions are exemptions from the *freeze*,
  not permission to go first. The pin needs no rename to work: `AC9.5.5` requires the file never be
  imported at all, and the check executes it as a subprocess by path.
- **The exclusion binds `ruff` and `mypy` invocations and nothing else.** It does not bind an editor's
  format-on-save, a pre-commit hook, or anyone running a formatter by hand. Recorded in the same spirit as
  `DC-1` (assumption A7): this is the only mechanism in place, and it is not a complete one.
- This is the one place U1 has to know something about another unit's content, and getting it wrong is
  expensive and quiet.

---

## U2 — `foundations`

**Owns.** `RunRecordStore`, `ModelClient`, `OutputVocabulary` — the three components Domain Design
identified as cross-cutting at the *component* layer. Read the corrected rationale below before relying
on that description: only one of the three is cross-cutting at *unit* granularity.

**Delivers.** The run-record format and its append/read surface; the model transport with its error
classification and retry policy; the output vocabulary (status tokens, the two table styles, the
histogram, wrapping, colour and terminal detection).

**Boundary.** Transport and format, never policy. The record store owns the record's *shape* and
knows nothing about what a run means; the model client owns the call and knows nothing about which
harness is calling; the vocabulary owns how a token is rendered and nothing about which section it
appears in. No component here imports any other unit.

**Why these three are together, stated accurately.** Only **one** of the three is genuinely
cross-unit. Checked against `../domain-design/components.md`: `RunRecordStore` is consumed from U6, U8
and U9 — three units — so it has no single home. But `ModelClient`'s only consumers are
`UngovernedQueryHarness` and `GovernedToolHarness`, **both in U6**; and `OutputVocabulary`'s only
consumers are `ReportComposer` and `DemonstrationRunner`, **both in U9**. Each of those two could move
to its single consuming unit at zero new unit edges.

So the honest statement is: **U2 holds one genuinely shared component plus two placed here for
cohesion.** They are cross-cutting at the *component* layer, which is the frame Domain Design worked in,
and that is where the "depended on from more than one layer" description came from — but at unit
granularity it is true of `RunRecordStore` alone. The boundary is confirmed at `Q3`; what is corrected
here is the reasoning, which as first written would have failed the same single-edge test this
decomposition applies to keep the warehouse inside U3 and the report composer inside U9.

The cohesion argument is still worth something. Grouping the model client with the record store keeps
the call and the record of the call together, which is where `OC-1`'s distinct-call requirement and the
never-drop-a-failure rule both have to hold at once. And `TC-5` — identical model, identical temperature
— is structural either way, since both harnesses sit inside U6; U2 does not earn its existence from
`TC-5`, and the artifact should not claim it does.

**Implementation notes.**
- `ModelClient` fails closed and fails informatively: throttling and timeouts retry with backoff;
  access-denied and model-not-enabled are fatal and name the model identifier and region
  (`AC4.3.2`, `AC4.3.3`).
- `ModelClient` never substitutes a canned, stubbed or cached-as-live answer for a live call
  (`AC4.3.4`) — a silent fallback would make the whole contrast theatre.
- The record store records a failed call as an error outcome in the distribution. It is never retried
  away silently and never dropped; discarding failures biases the distribution in the demo's favour.
- Where a cache exists, it may only replay a recorded set of distinct runs. It may never manufacture
  variance that was not observed.
- `OutputVocabulary` carries four fixed-width word tokens: `PASS`, `FAIL`, `REPORTED`, `SKIPPED`.
- Terminal detection here is the single decision behind two behaviours: colour on or off, and progress
  lines updating in place or appending. Both are tested on both paths.
- Nothing means anything by colour or position alone — the first of the three accessibility properties,
  and this unit is where it is enforceable.

---

## U3 — `synthetic-data`

**Owns.** `SyntheticWorldGenerator`, `GroundTruthManifestEmitter`, `ViolationInjector`,
`ClaimWarehouse`, and the domain entities *as generated records*.

**Delivers.** The seeded synthetic world; the ground-truth manifest emitted in the same pass; the
deliberately invalid worlds the validation gate is tested against; and the flattened eighty-column
warehouse table with its cryptic column names.

**Boundary.** Everything that produces data, and nothing that interprets it. This unit knows nothing
about metric definitions, the ontology, or either harness.

**Why the warehouse is here rather than its own unit.** It depends on the generator and on nothing
else, and together they are the synthetic data foundation. Splitting them would create a unit boundary
with a single edge across it and no independent meaning.

**Implementation notes.**
- Generation is deterministic from a fixed seed such that reruns are byte-identical (`TC-7`).
- Generators take an explicit seed and draw from their own `random.Random` instance passed in as a
  parameter; per-entity randomness derives from a stable function of the root seed and the entity's own
  identity, so generation order and newly added fields cannot perturb unrelated entities. No
  module-level side effects at import and no mutation of process-global state at import.
- The manifest is emitted **in the same pass** that produces the data, from the generative process —
  never by querying the warehouse through the semantic layer. An import-graph assertion enforces that
  the manifest emitter cannot reach the path it validates (`FR1.5`, `US9.1`). A manifest produced by the
  path under test would make U8's zero diff prove that code equals itself.
- **The warehouse's column names are deliberately cryptic and are never renamed, clarified, linted for
  naming, or tidied by a style pass.** Mixed grain, meaning carried in values rather than labels. This
  is `VC-7` and `PU-2`, a confirmed success criterion — an agent handed a clear schema has nothing to be
  confused by. Anyone who "improves" them destroys the demonstration's premise while appearing to comply
  with the project's naming rule.
- Realism lives in the schema, not the values: real code systems (`CLP02`, `CARC`, `277CA`, the
  `CO`/`PR` responsibility groups) and the header-versus-line grain ambiguity, with member identifiers,
  provider names, National Provider Identifiers and payor names plainly invented (`US9.6`). This
  mitigates the recorded risk that the synthetic world is mistaken for real data and costs `VC-7`
  nothing.
- No real protected health information or personally identifiable information enters this repository at
  any point; this generator is the only permitted source of data (`DC-1`, hard constraint).
- `ViolationInjector` produces **three violation shapes independently**, not one combined dirty
  fixture: a denied line with no reason code; patient responsibility typed as a denial; a service date
  outside the coverage span. Plus one clean control. A combined fixture would pass even if two of the
  three were never detected.
- The invalid worlds come from this generator too (`US9.7`) — not hand-written fixtures that can drift
  from the schema.
- `Line.group` from the reference spike is renamed `adjustment_group_code` in new code: it is the X12
  Claim Adjustment Group Code, reads as generic English "grouping", and would collide with the grain and
  grouping vocabulary the metric definitions need.

---

## U4 — `ontology`

**Owns.** `DomainOntologyModel`, `SemanticValidationGate`, `SemanticGraphTraversal`, and the domain
entities *as formal classes*.

**Delivers.** The formal model with its taxonomy and disjointness; the shapes and the validation gate;
instance loading, traversal, and the inference from absence.

**Boundary.** The formal model and what can be concluded from it. This unit reads generated records and
publishes traversal results; it holds no metric definitions and constructs no SQL.

**Implementation notes.**
- `rdflib` and `pyshacl` are mandated (`TC-4`), settled at intent capture. `pyshacl` *is* the SHACL
  implementation; this was never an open decision.
- The gate has **three distinguishable outcomes**: conformant; non-conformant with its violations (the
  designed failure `VC-4` tests for); and a validation *error* with its cause, which fails the run
  loudly and is never reported as a caught semantic violation.
- **Never wrap the validation invocation in a bare or broad `except`.** A gate that "fails" because its
  shapes file would not parse satisfies `VC-4`'s letter while proving nothing.
- The gate is tested in both directions as the subject under test, with a *passing* test asserting it
  rejects each of the three seeded violation shapes and accepts clean data (`VC-4`). A
  fail-on-violation requirement is never satisfied by leaving the suite red.
- Entity ownership is split by concern with the generator (Domain Design `Q6`): U3 owns the entities as
  generated records, U4 owns them as formal classes, implemented under distinct names so the
  one-owner-per-entity rule holds rather than the same name appearing twice.
- `SemanticGraphTraversal` supports concluding something from what is *not* there (`US7.3`) — the
  inference from absence, which is the ontology's distinctive contribution to the governed answer.

---

## U5 — `semantic-layer`

**Owns.** `MetricDefinitionRegistry`, `MetricQueryCompiler`, `MetricQueryExecutor`.

**Delivers.** The six metric definitions as data; deterministic compilation of a typed metric request
into a query; execution against the warehouse and the returned metric record with its provenance.

**Boundary.** Definitions and compilation. This is one of exactly two places in the codebase permitted
to construct SQL, and it does so deterministically from a typed request — never from model-supplied
text.

**Implementation notes.**
- **The model never authors SQL on this path** (`TC-8`). Governed tool parameters are enumerated types;
  no governed tool signature accepts a free-text query, an SQL fragment, or an arbitrary predicate.
- Governed SQL is built with parameter binding, never by string-interpolating model-supplied text.
- **No semantic literal appears in a computation.** Every eligibility decision cites a named value set
  or a metric-definition field. The status and group codes become enumerations, which makes the
  remaining inline literals unrepresentable.
- **Each eligibility rule has exactly one implementation** — authored as data in the metric definition
  and executed by the compiler, never additionally re-implemented as a Python filter. Two divergent
  versions of the same exclusion would let `VC-3`'s tolerance quietly absorb the difference.
- **An empty or degenerate population is never a zero.** The executor returns a *record* of **eight**
  fields — numerator, denominator, **value**, an explicit undefined where the population is empty, metric
  version, lineage identifier, policy citation, graph path — not a bare float. *(Corrected at Contract
  Design: this note first listed seven, omitting `value`. `FR3.4` names eight and its verification
  condition says "the return type carries all eight fields".)* This satisfies `VC-6`'s four-part provenance
  structurally rather than per call site, keeps the unrounded value alive for `VC-3` to check (rounding
  happens at presentation only), and makes a shared denominator explicit on the record rather than
  implied by the order of the code.
- Definitions carry, as structured data, what the reference spike carries as comments: grain, numerator,
  exclusions, time anchor, owner, version, and confusable neighbours. That is this project's own thesis
  applied to its own source.
- The per-rate band against the reference figures is **a shape sanity check, not the correctness
  oracle** (`ADR-017`). Correctness is carried entirely by U8's exact diff against the ground-truth
  manifest, which is why that manifest exists. The generated world is *deliberately different* from the
  reference world — its parameter set is declared as data and recorded as intentionally not the spike's —
  so the band's centre is admittedly not the generated world's true value. The band checks that the
  generated world has the reference world's **shape and ordering**, and nothing stronger. `ADR-017` also
  makes the parameter set this unit's neighbour to declare: the probability ladder, the
  front-end-rejection rate, the line-count weights, the CARC bag and the claim count become
  configuration in U3 rather than inline literals.
- The executor depends on U4's traversal, which is why the semantic layer sits above the ontology rather
  than beside it.

---

## U6 — `harnesses`

**Owns.** `UngovernedQueryHarness`, `GovernedToolHarness`.

**Delivers.** The ungoverned agent with one general SQL tool over the cryptic schema, run at least
twenty times as distinct calls; the governed agent with typed tools over the semantic layer and
ontology.

**Boundary.** Two independent components with no shared parent and no import between them. They share
only U2's model client. The ungoverned harness has **no access** to the semantic layer, the ontology or
the graph (`US8.1`), and that is structurally enforced rather than asserted.

**Implementation notes.**
- **Free-form SQL exists in exactly two places**: U5's compiler (deterministically, from a typed
  request) and this unit's ungoverned harness (the one general query tool it is required to have). No
  governed, semantic, ontology, graph or verification module imports the ungoverned harness. Both halves
  are checkable — an import-graph assertion over the package tree, and a scan for SQL construction
  outside the two permitted modules (`US9.2`).
- **Identical model and identical temperature on both harnesses** (`TC-5`), sourced from U2's single
  client so any divergence is attributable to semantics rather than to the model.
- **Every one of the at least twenty ungoverned iterations is a distinct model call** (`OC-1`).
  Replaying one cached response twenty times is a distribution produced by the cache, not a finding
  about the agent.
- The ungoverned result is a **measurement, not an assertion**. Each run's answer, run identifier, model
  and temperature go to U2's record store. Whether the distribution is non-degenerate is a separately
  labelled thesis expectation reported as a finding, never triaged as a defect (`VC-5`, `FR8.6`) — so a
  well-behaved ungoverned agent yields an honest negative result instead of a red build.
- **The failure must emerge from the realistically ambiguous schema, never from a rigged trap**
  (`VC-7`). This is the constraint most easily satisfied dishonestly, and it is deliberately the harder
  road.
- The governed harness resolves every claim to a metric version, a graph path, a policy citation and a
  lineage identifier (`VC-6`) — reading them off U5's metric record rather than composing them here.

---

## U7 — `refusal-evaluation`

**Owns.** `RefusalEvaluationSet`.

**Delivers.** Between 45 and 55 questions the governed path was not built for, each recording what the
governed path is expected to refuse or answer and whether it is scored for correctness; the
scored-result artifact format; and a **separate opt-in, marker-gated command** that runs the set and
writes that artifact.

**Boundary.** Authoring and scoring the question set. It calls the governed harness and reads nothing
else.

**The scoring run is not part of the one command.** `FR9.3` and `AC4.1.2` fix the run header at
**twenty-three model calls by default**, and scoring 45 to 55 questions through the governed harness
would take the total to roughly 68 to 78 — silently contradicting a confirmed criterion. So the scoring
run is gated exactly as the live ungoverned runs already are under the affirmed practice that "the live
runs that produce the ungoverned distribution are a separate opt-in, marker-gated command". The default
run's model-call count stays at twenty-three.

**What needs no credentials, stated precisely**, because an earlier draft of this note said "clone-and-run
needs no credentials to complete" and that is false: a twenty-three-call run needs credentials by
definition. What needs none is (a) the everyday test suite, per the affirmed practice, and (b) the
model-free six-rate command, per `FR4.5` — "the dedicated command completes successfully with no
credentials configured". **The full run needs credentials and fails informatively without them**, naming
what to configure and naming the model-free command (`FR9.8`, `AC4.3.1`). It is never made to "complete"
without them, which would require substituting a canned or stubbed answer for a live call — forbidden by
`FR7.7`, `AC4.3.4` and the affirmed no-silent-fallback rule, and fatal to the contrast the demo exists to
show.

**Why it is its own unit, and what changed.** This unit exists because Domain Design's architecture
review raised finding **R-01**: `RefusalEvaluationSet` depended on the governed harness and *nothing
depended on it* — no component consumed its scored results, the runner never reached it, and the report
had no section for it. It was a leaf producing output nobody reads. That is resolved here by giving it a
consumer: it emits a scored-result artifact that U8 reads and asserts well-formed, and that U9's report
composer renders **inside the existing `VERIFICATION` section** — not as a new section, which would have
failed `AC4.1.7`'s ordered seven-heading check.

**Implementation notes.**
- At least 45 and at most 55 entries (`AC3.5.1`) — the decidable form of the confirmed "approximately
  fifty", preserving the deliberate imprecision while being automatable.
- At least one entry invites an unsupported claim, at least one asks for a metric that does not exist,
  and at least one asks for a causal conclusion the graph cannot support (`AC3.5.3`).
- The canonical question is the **only** entry scored for correctness, and the set records why
  (`AC3.5.5`). Everything else is scored on refusal behaviour, not on answer quality.
- **`AC3.5.1` to `AC3.5.3` need no harness at all** — they are properties of the authored set. Only
  `AC3.5.4` requires the governed harness to run. The unit's dependency on U6 is therefore narrower than
  it looks; see the parallelism note in `unit-of-work-dependency.md`.
- The scored-result artifact's format is this unit's to define, and it is what U8 and U9 consume. It must
  exist before either can be written against it. It carries a **run identifier and a date**, because both
  consumers read a stored artifact rather than a live result and a scored set of unknown age is exactly the
  provenance failure `VC-5` exists to prevent, transposed onto the evaluation set.
- **Defining the format does not require running the set.** The format is authored alongside the
  questions, so U8 and U9 can be written and tested against a fixture without any credentialed run.

---

## U8 — `verification`

**Owns.** `SelfVerificationSuite`, `ReferenceDenialRateSpike`.

**Delivers.** The zero-diff check against the ground-truth manifest; run-to-run identity of the governed
answer; the negative controls; the pinned reference figures; the distribution report; and the
well-formedness assertion over U7's scored results **when that artifact is present, reporting `SKIPPED`
when it is absent**.

That `SKIPPED` clause is load-bearing, not defensive padding. U7's artifact is produced only by a
credentialed opt-in run, while the affirmed practice requires the everyday test run to need no model
access, no credentials and no spend, and `LC-2` requires a clean clone to run. Without the clause U8's
definition of done would be unreachable in a clean clone. This is why `SKIPPED` is in the confirmed
four-token vocabulary: a check that could not run is visibly absent rather than silently missing.

**The failed-check count counts `FAIL` only.** `REPORTED` and `SKIPPED` are excluded from it. This has to
be said here because introducing a `SKIPPED` row that fires on the *default* path is new, and
`AC3.4.1` requires "a closing line stating the count of failed checks" without saying which tokens
count. The authority is `../refined-mockups/interaction-spec.md` § CheckRow, whose `state` input is
"never derived from a boolean: `REPORTED` and `SKIPPED` are not 'not passed'", together with `AC3.6.2`'s
precedent excluding a distribution shortfall from the failed-check count. See U9 for what this means for
the exit status, and A2 for the wording correction it implies.

**Boundary.** Assertions over other units' outputs. This unit reads the manifest, the metric record, the
gate's outcomes, the run record and the evaluation results. It writes no domain logic and — critically —
never produces any value it also checks.

**Why this is the project's spine.** Four of the five confirmed success criteria are assertions the
artifact makes about its own correctness. This unit is those assertions.

**Implementation notes.**
- **Correctness is verified, never asserted** (`VC-1`): the governed answer is diffed against U3's
  ground-truth manifest for a zero diff, and the diff compares two genuinely independent paths.
- **Every gate gets a negative control** (`US9.4`). Any check whose value lies in failing when something
  is wrong is paired with a test proving it does fail: the validation gate rejects each seeded violation
  shape and accepts clean data; the self-verifier produces a non-zero diff when fed a deliberately wrong
  metric definition. A gate with no negative control is unproven however green the suite looks.
- Run-to-run identity of the governed answer is asserted in tests, not described in prose (`VC-2`).
- Reruns of generation are byte-identical (`TC-7`).
- The six-rate reproduction tolerance is **±1 percentage point** against the reference implementation's
  committed figures, with the descending ordering holding and the spread ratio inside its confirmed band
  — each asserted separately rather than as one combined check, plus the exact diff against the manifest.
  *(The rationale first written here was wrong and is corrected: a ±2 band would* not *let two definitions
  swap places, because the descending ordering is asserted separately from the band and a swap fails that
  assertion whatever the band's width. The real reason to narrow it is `ADR-017`: the band compares the
  **generated** world's rates against the **reference** world's committed figures, and those two worlds
  are deliberately different, so the band's centre is not the generated world's true value. A wide band
  around a centre known to be displaced measures very little. `ADR-017` therefore demotes the band to a*
  **shape sanity check** *subordinate to the manifest diff, and the narrowing keeps that modest job
  meaningful. `AC5.1.6`'s exact manifest oracle and `AC9.5.2`'s digest are what actually close the hole.)*
- **`VC-3` and the affirmed practice both still say ±2.** The constraint register's `VC-3` and
  `team.md` § Testing Posture record plus or minus 2 percentage points; the human narrowed it to ±1 after
  the adjacent gaps were measured. Until that is written back, a Construction agent reading the rule layer
  will see ±2. See assumption A2.
- **`six-denial-rates.py` is frozen until this unit pins it.** At line 36 a line-count draw is taken and
  consumed at line 45, but on the 8% front-end-rejection branch its *value* goes unused while the draw
  itself still advances the shared seeded stream for every one of the 4,000 claims. The threat is not a
  linter deleting an unused variable — it is any reordering that moves the draw relative to the branch,
  measured to shift the figures by 1.3 to 2.2 percentage points. So no lint autofix, no refactor, no
  import reordering and no reflow touches that file until this unit's golden-output check pins its six
  figures, their ordering and the spread (`AC9.5.4` states exactly this).
- **The pin lands before the two exempt moves, not after.** `AC9.5.4` exempts precisely two
  modifications from the freeze — renaming the file to an importable module name (`FR12.1`) and adding
  the comment `AC9.5.3` requires — because neither can perturb the seeded stream. But `AC9.5.1` requires
  the pin's commit to be an **ancestor of every commit that modifies the reference implementation**, and
  both exempt moves are such commits. So the ordering is: pin first, then rename, then comment. The pin
  does not need the rename in order to work — `AC9.5.5` requires the file never be imported by any module
  or test, so the check executes it as a subprocess by path either way. Sequencing the rename first would
  satisfy `AC9.5.4` and violate `AC9.5.1`, and would also slip the file past U1's exclusion.
- The pinned reference values, verified by execution: 25.7%, 22.8%, 20.3%, 15.8%, 12.8%, 7.6% over 5,904
  rows across 4,000 claims, spread ratio 3.38×, stdout sha256
  `096eb20d63602fb9afe416947cd953906ab2313a237b26192231164d71783ee7`, byte-identical on Python 3.9.25
  and 3.12.13.
- **Tests are independent and order-free.** No test may depend on being the first to draw from a shared
  random stream. Until the generator takes its seed per call, a check over the reference spike runs it as
  a **subprocess** rather than importing it, because a fresh interpreter gets a fresh stream (`US9.3`).
- **The everyday test run needs no model access, no credentials and no spend.** Clone-and-run is a
  confirmed success criterion; if the default test command made live calls, a prospective customer would
  need their own model access and budget to see green. The live runs producing the ungoverned
  distribution are a separate opt-in, marker-gated command.
- No numeric coverage floor. `VC-1` through `VC-7` are the bar — a suite could reach 90% line coverage
  while getting every one of the four load-bearing properties wrong. Line coverage may be reported as a
  number; it is not a gate.
- **`ReferenceDenialRateSpike` depends on nothing.** Its work is unblocked the moment U1 exists. See the
  parallelism note in `unit-of-work-dependency.md`; that this component sits in a late unit is a
  consequence of unit granularity, not a real constraint.

---

## U9 — `runner`

**Owns.** `DemonstrationRunner`, `ReportComposer`.

**Delivers.** The one command that produces the side-by-side contrast and the verification report; the
seven output sections assembled from U2's vocabulary, with U7's scored results rendered inside
`VERIFICATION`; the three exit statuses.

**Boundary.** Sequencing and presentation. It orchestrates every other unit and holds no domain logic of
its own. The composer assembles sections; it does not decide what a number means.

**Why the composer is here.** `ReportComposer` has exactly one consumer, the runner. A separate
presentation unit would be a boundary with a single edge across it. The *vocabulary* stays in U2 for
cohesion rather than because the graph forces it — both of `OutputVocabulary`'s consumers are in fact in
this unit, so the same single-edge test would permit moving it here. See U2's corrected rationale, which
records that trade rather than restating the superseded "two consumers" reasoning.

**Implementation notes.**
- One command produces the result; the README documents it (`LC-2`).
- Three exit statuses: `0` all good, `1` the demo is broken, `2` the thesis was not demonstrated. A run
  that both failed a check and fell short of the distribution expectation exits `1` — **broken outranks
  not-demonstrated** (`AC3.4.5`), which is the precedence that stops `US3.4` and `US3.6` colliding. No
  run produces a status outside that set, and the README and `--help` state all three.
- A final one-line verdict always prints last, naming the outcome in words, so a reader who does not
  check the shell's exit code still knows which of the three happened.
- The distribution line carries `REPORTED`, not `PASS`, with expected and observed side by side. It
  aligns with the other check rows but is visibly not a verdict — this is the correction Refined Mockups
  owed, since the concept sketches printed `PASS` on it and `FR8.6` forbids passing or failing on it.
- Output assumes 80 columns and wraps prose to it; the comparison table is built to fit (`NFR14`). The
  assumption is documented.
- Progress updates in place when attached to a terminal and appends when piped; colour is strictly
  redundant emphasis, auto-disabled when not a terminal or when a no-colour variable is set, with an
  explicit flag to force it either way. **Both output paths are tested, and the three accessibility
  properties must hold on both.**
- **The report renders seven sections, and the evaluation results go inside `VERIFICATION`.** This is a
  correction: the R-01 fix was first written here as adding an eighth section, which would have failed a
  confirmed acceptance criterion rather than merely lacking a design. `FR9.2` enumerates the seven
  sections *in order*; `AC4.1.7` makes that ordered list of headings its pass/fail condition; and
  `interaction-spec.md` types `SectionHeader.name` as "one of seven literals" — `RUN`, `PROGRESS`,
  `CONTRAST`, `UNGOVERNED`, `GOVERNED`, `VERIFICATION`, `SIX DEFINITIONS`. An eighth header would have
  broken all three. Folding the scored results into `VERIFICATION` needs no new literal, no new
  criterion, and no amendment to three confirmed artifacts — and `VERIFICATION` is already the section
  U8 populates, so the results arrive with the run identity the section carries.
- **When no evaluation run is recorded, that subsection states so and its check reports `SKIPPED`.** The
  scoring run is a separate opt-in command (see U7), so the default run and a clean clone will normally
  have no artifact to render. Printing nothing would make an absent check silently missing, which is the
  precise failure the `SKIPPED` token was added to the vocabulary to prevent. When an artifact *is*
  present, its run identifier and date are printed with it — a scored set of unknown age is a provenance
  failure of the same family `VC-5` forbids for the ungoverned distribution.
- **A `SKIPPED` evaluation row does not prevent exit `0`.** This needs stating because the fold above
  puts a routinely non-`PASS` row into `VERIFICATION` on every default run, and `AC3.4.4` grants exit `0`
  to "a run where **every** verification check passes and the observed distribution met the stated
  expectation" — read literally, a skipped check has not passed, and a clean clone would exit `1`, meaning
  "the demo is broken". That is the demo's headline signal and the first thing a prospective customer
  sees, so it cannot be left to an implementer's guess. The resolution follows the interaction
  specification's own rule that `REPORTED` and `SKIPPED` "are not 'not passed'", and `AC3.6.2`'s
  precedent of excluding a shortfall from the failed-check count: **exit `0` is withheld only by a
  `FAIL`.** A run with every check either `PASS`, `REPORTED` or `SKIPPED`, and a distribution meeting its
  expectation, exits `0`.
- That reading is an interpretation of `AC3.4.4`, not something its text says, so the wording correction
  is recorded in A2 rather than assumed to be free.
- A run without model credentials fails with a message naming what to configure and naming the
  model-free command (`AC4.3.1`). The model-free mode's exact scope — which checks report `SKIPPED` —
  is one of the corrections owed to NFR Requirements.

---

## Sources

- `../domain-design/components.md` — the twenty components, their dependency edges and entity
  ownership; and its review finding R-01, resolved by U7.
- `../domain-design/decisions.md` — the seventeen architecture decisions.
- `../requirements-analysis/requirements.md` — 12 functional requirement groups (66 leaves) and 15
  non-functional requirements.
- `../user-stories/stories.md` — 21 stories and 7 structural constraints, 144 acceptance criteria.
- `../refined-mockups/interaction-spec.md` — the seven specified output sections, the status vocabulary,
  the colour and progress behaviour.
- `../../ideation/feasibility/constraint-register.md` — the 25 constraints, including the 7 Verification
  Constraints `VC-1` to `VC-7`.
- `../../ideation/scope-definition/scope-document.md` — the nine must-have scope items and the confirmed
  strictly-bottom-up build order.
- `aidlc/spaces/default/memory/team.md` and `project.md` — the affirmed practices and the 17 mandated
  plus 7 forbidden rules quoted throughout.
- `units-generation-questions.md` — the seven confirmed answers this decomposition implements.
- Verified by execution rather than inherited: the reference spike's six figures, row and claim counts,
  spread ratio and stdout digest quoted under U8.

## Assumptions & Open Questions

- **A1 — RESOLVED at Contract Design: the warehouse query engine is DuckDB 1.5.5**, embedded and
  file-backed, accessed over Python DB-API 2.0. No requirement or constraint named one, which is why this
  stage could not answer it. The four stories that gated on it — `US6.1`, `US7.1`, `US8.1`, and `US1.1`
  through the executor — are unblocked. See `../contract-design/contract-summary.md` `C3`.

  **Correction to an earlier version of this entry.** A previous draft of this bullet claimed the engine was
  "verified rather than assumed", that a `cp312` manylinux wheel "installs without a build step", and that
  "every SQL shape the compiler needs was executed". None of that had happened when it was written: the
  package was not installed under either interpreter and no virtual environment existed, so no SQL could
  have been executed and no wheel observed. The claim also pointed at contract `C5`, which is the
  violation-fixtures contract and has nothing to do with an engine. It has since been made true. The
  verification actually performed, on Python 3.12.13 in the project's virtual environment:

  - `duckdb==1.5.5` installs from PyPI with no build step, and is the current latest release.
  - `apilevel` is `2.0` and `paramstyle` is `qmark`. Both qmark and named parameter binding work, and a
    bound value carrying `'; DROP TABLE ...; --` was treated as data: it matched zero rows and the table
    survived (`AC9.2.4`).
  - `cursor()` returns an object with `execute`, `fetchone`, `fetchall` and a populated `description`
    (`AC9.2.2`).
  - One wide table holding both header-grain and line-grain columns was created and queried.
  - **Two findings that only execution produced, both load-bearing — see `C3` and the cross-cutting rules
    in `contract-summary.md`:** row ordering without an explicit `ORDER BY` is not stable (21 distinct
    orderings in 30 runs at this project's own scale of 5,904 rows over 6 groups), which threatens `TC-7`
    and `VC-2` directly; and division by zero returns `inf` rather than raising, with `0/0` returning
    `nan`, so a rate computed in SQL over an empty population yields a value that formats as a number.
- **A2 — Seven corrections are owed to NFR Requirements** and are carried, not resolved, here: the ±1
  tolerance narrowing, the narrowed reproducibility claim, the undefined model-free mode, the stretched
  exit-status register, the executor's allowlist under `AC9.2.2`, the absent accessibility
  non-functional requirements, and the README's cost line. `NFR10`, `NFR11` and `NFR12` are recorded
  `Deferred` to that stage in `../user-stories/traceability.json`.
  **Two destinations were missing from that list and are added here.** The ±1 narrowing is owed not only
  to NFR Requirements but to `VC-3` in `../../ideation/feasibility/constraint-register.md` and to
  `team.md` § Testing Posture, both of which still say plus or minus 2. Those two are the layer a
  Construction agent actually reads at runtime, so routing the correction only to a downstream stage
  would leave the affirmed rule contradicting the artifact. The `team.md` write goes through the §13
  learnings ritual, not a direct edit.
  **A third destination, outside NFR Requirements:** `AC3.4.4` grants exit `0` only to a run where "every
  verification check passes", which does not accommodate the routinely `SKIPPED` evaluation check the
  R-01 fix introduces. U9 resolves it by interpretation — exit `0` is withheld only by a `FAIL` — on the
  authority of the interaction specification's "`REPORTED` and `SKIPPED` are not 'not passed'" and
  `AC3.6.2`'s precedent. If the human would rather tighten the criterion than rely on an interpretation,
  that amendment is owed to User Stories.
- **A3 — Complexity estimates are relative and unvalidated.** They are one architect's judgement on a
  project with no comparable prior work in this repository, offered to inform Delivery Planning rather
  than to bound it.
- **A4 — U8's dependency on U7 is new**, and it partly voids the reason `Q3` was answered as it was.
  The edge did not exist in the component catalogue and is a direct consequence of resolving R-01. It
  pushes the verification unit behind the harnesses in the topology, where previously it needed only the
  run-record format. The part worth stating plainly: `Q3` rejected placing each cross-cutting component
  with its primary consumer **on the stated ground that "the verifier then depends on the harnesses unit
  merely to read a record format"** — and after the `Q4` fix, U8 reaches U6 anyway, through U7. So the two
  confirmed answers together bought a shared unit whose avoided cost was incurred regardless, plus one
  extra depth level. Both answers are confirmed and no boundary is being redrawn on this basis; the human
  should simply know the trade did not pay what it was expected to.
- **A5 — The evaluation results render inside `VERIFICATION`**, not as an eighth section. Corrected under
  U9 above after the eighth-section framing was found to fail `AC4.1.7`, `FR9.2` and the interaction
  specification's seven-literal header type rather than merely to lack a design. The subsection's layout
  still belongs to Functional Design.
- **A6 — Nine units exceeds the six-or-seven granularity that was chosen.** Recorded and reconciled in
  `units-generation-questions.md` `Q7` rather than absorbed silently: the shared-foundations, evaluation
  and packaging units each answer a separate confirmed question, and the two merges `Q7` identified were
  taken. U2 records **two more** that the same single-edge test would permit — `ModelClient` into U6 and
  `OutputVocabulary` into U9 — declined for cohesion and recorded rather than hidden. Taking them would
  reach seven units; the count was not forced down that way because the cohesion argument is real and the
  boundary is confirmed at `Q3`.
- **A7 — `DC-1` stands on discipline alone.** All three mechanical enforcement options for the
  no-real-data constraint were declined. U3's implementation notes restate it; nothing checks it.
