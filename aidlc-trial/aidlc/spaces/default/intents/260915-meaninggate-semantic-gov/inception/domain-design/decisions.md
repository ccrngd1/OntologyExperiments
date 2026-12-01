# Architecture Decision Records — Domain Design

Seventeen decisions. Seven of them are the confirmed answers from
`domain-design-questions.md`, whose rejected options are recorded here verbatim in substance rather than
invented — they were put to the human with their trade-offs and one was chosen. Ten more are boundary and
ownership calls this stage had to make to produce a well-formed catalogue, four of which answer items
that `stories.md` assigned to **Domain Design** by name.

Every record carries Context, Decision, Consequences and Alternatives Rejected, per the inception phase
rules. Security and compliance implications are addressed on every decision where they bite; the two that
recur are the hard synthetic-data-only constraint `DC-1` and the credential path for model access.

---

## ADR-001: Decompose along the confirmed layer boundaries, because here the layers are the features

- **Context.** The affirmed practices already fix the package tree to layer boundaries: "generation,
  warehouse, semantic definitions and compiler, ontology and validation, graph, the two harnesses,
  verification, and the CLI are distinct problem domains rather than horizontal slices of one, so a
  layer-shaped tree under `meaninggate/` is also the feature-shaped tree". The confirmed build order is
  strictly bottom-up, and the scope document declines any early thin end-to-end slice. So the frame for
  this catalogue was not a free choice; what was open is where boundaries fall *within* each layer.
- **Decision.** Take the layer structure as the frame, one package per component, and spend the stage's
  judgement on the intra-layer boundaries and on entity ownership instead. `tests/` mirrors the package
  tree and is not itself a component.
- **Consequences.** Positive: the catalogue is directly implementable, the bottom-up build order maps onto
  the dependency graph without translation, and each structural assertion (`US9.1`, `US9.2`) gets a
  narrow, named import surface to root itself at. Negative: the graph is almost entirely serial —
  twenty of the twenty-one stories declare a dependency — so there is very little parallelism for
  Delivery Planning to exploit, and a layer-shaped tree resists any later feature that genuinely cuts
  across layers. Neutral: it produces more components than a project of this size would usually carry.
- **Alternatives Rejected.** (a) *Vertical feature slices* — one component per demonstrable beat (the
  six-rate thesis, the contrast, the self-check). Rejected because the beats all traverse every layer, so
  slices would each contain a copy of generation, semantics and presentation, and the mandated
  one-implementation-per-eligibility-rule practice would be immediately violated. (b) *One package with
  internal modules* — rejected because `US9.1` and `US9.2` are import-graph assertions over package
  boundaries; without boundaries there is nothing to assert, and the project's central guarantee would
  degrade to a code-review claim.
- **Security and compliance.** Neutral. The layer frame does, however, put `DC-1`'s single-source-of-data
  rule in one place (the generator package), which makes a violation visible as a new data source rather
  than as a diffuse change.

---

## ADR-002: Generation splits three ways — world generator, manifest emitter, violation injector

- **Context.** [Q1]. The generator emits the synthetic world and, in the same pass, the ground-truth
  manifest. `FR1.5` and `US9.1` require the manifest to be structurally incapable of being produced by
  the path it validates, enforced by an import-graph assertion. `FR1.7` and `US9.7` additionally require a
  violation-injection mode producing three distinct invalid worlds, and the mandated synthetic-data rule
  means those fixtures cannot be hand-written.
- **Decision.** Three components: `SyntheticWorldGenerator`, `GroundTruthManifestEmitter`,
  `ViolationInjector`.
- **Consequences.** Positive: the emitter becomes a named root node for `US9.1`'s import-graph and
  `sys.modules` assertions, with the smallest import closure in the package; the injector's fixture
  concern is separated from the demonstration path, and its own record of what it injected supplies the
  non-circular oracle `AC9.7.2` needs. Negative: three components must stay in step on the world's shape,
  and the manifest's field set has to be maintained alongside the generator's output — the drift risk
  option A was chosen to avoid. That risk is mitigated by `ADR-003`'s edge direction (the emitter is fed
  during generation, never afterwards) and by `AC3.1.1`'s requirement that the verifier fail if it
  compares fewer fields than the manifest carries.
- **Alternatives Rejected.** (a) *One component owning both world and manifest* — they must be produced in
  a single pass and splitting them invites exactly the drift the constraint forbids. Rejected because the
  single pass is preserved by the edge direction rather than by fusion, and fusion leaves `US9.1` with no
  root node: a module that produces both the world and the manifest cannot be shown not to reach the
  warehouse, because it is the thing the warehouse is built from. (b) *Two components, world generator
  plus manifest emitter, with no injector* — cleaner single responsibility but leaves the invalid worlds
  unowned; rejected because `FR1.7` is a confirmed requirement and hand-written fixtures would breach the
  mandated generator-only rule and drift from the generator's shape.
- **Security and compliance.** `DC-1` is a hard constraint: no real protected health information or
  personally identifiable information may enter the repository at any point, and the generator is the only
  permitted source of data. This split keeps that true of the fixtures as well as the demonstration data —
  the injector generates invalid worlds rather than importing or hand-authoring them, so there is no code
  path by which externally sourced data could arrive as a "test fixture". `FR1.8` and `US9.6` keep every
  generated value plainly fictional, which is what makes `DC-2`'s conclusion (no regulatory framework
  attaches) hold.

---

## ADR-003: The world generator depends on the manifest emitter, not the reverse

- **Context.** Given `ADR-002`'s split, the edge between generator and emitter can point either way, and
  the direction decides how strong `US9.1` is. If the emitter reads the generator's output, the emitter's
  import closure includes the generator and everything the generator can reach, and the manifest is
  computed *from the data* rather than from the generative process — which is the tautology `VC-1` exists
  to prevent, arriving through the back door.
- **Decision.** `SyntheticWorldGenerator` depends on `GroundTruthManifestEmitter`. The generator pushes
  each generative fact into the emitter at the moment it creates it; the emitter imports nothing and has
  no outbound dependencies at all.
- **Consequences.** Positive: the emitter is a leaf of the dependency graph, so `US9.1`'s transitive
  closure over the `meaninggate.*` namespace is trivially empty of warehouse and semantic modules, and the
  `sys.modules` half is equally cheap; the manifest is provably a record of the generative process rather
  than a measurement of its output; the affirmed practice that the manifest is "produced in the same pass
  that produces the data" is satisfied structurally. Negative: the generator must know the manifest's
  field set, which couples it to the oracle's shape — including the per-definition numerator and
  denominator `AC5.1.6` requires, which the generator must therefore accumulate as it decides each line's
  eligibility. That is real work, and it is the price of a non-tautological oracle.
- **Alternatives Rejected.** (a) *Emitter reads the generator's in-memory output* — the shape [Q1]'s
  option B described. Rejected because it makes the manifest a second implementation of the eligibility
  rules, breaching the affirmed one-implementation rule and letting the zero diff compare two artifacts
  that can silently drift. (b) *A third orchestrator that calls both and mediates* — rejected as a
  component with no business logic of its own, and it would put the orchestrator in the emitter's import
  closure for no gain.

---

## ADR-004: The semantic layer splits three ways — registry, compiler, executor

- **Context.** [Q2]. The semantic layer holds metric definitions as data and compiles a typed request into
  a query. Definitions are authored content and will be edited often while the demonstration is tuned; the
  compiler is machinery and changes rarely once correct. `TC-8` forbids the model authoring queries on the
  governed path, and the affirmed practice confines query construction to two places in the whole package.
- **Decision.** Three components: `MetricDefinitionRegistry` (loads, validates and serves definitions),
  `MetricQueryCompiler` (typed request plus definition to query text and parameters), and
  `MetricQueryExecutor` (executes against the warehouse and assembles the metric result record).
- **Consequences.** Positive: what talks to the warehouse is isolated from what builds queries, so exactly
  one governed module imports the database driver and it holds no SQL; the registry — which is what the
  governed tools actually talk to — can change at content speed without touching machinery; the
  confinement assertion has a single named construction site. Negative: three hops from a governed tool
  call to a number, and the `AC9.2.2` allowlist wording no longer matches the split (see `ADR-011`).
- **Alternatives Rejected.** (a) *One semantic-layer component owning both definitions and compiler* — a
  definition without a compiler is inert and the two are usually changed together. Rejected on change rate:
  the definitions are the demonstration's content and the compiler is its machinery, and fusing them makes
  every content edit a change to the module that the confinement assertion protects. (b) *Two components,
  registry plus compiler, with the compiler also executing* — rejected because the executor is where the
  warehouse boundary's error handling lives and where the four-part provenance record is assembled;
  fusing execution into construction would put the database driver in the same module as the query text
  and weaken the useful half of the confinement claim.
- **Security and compliance.** Governed SQL is built from definition data and bound as parameters, never
  by interpolating model-supplied text. Splitting construction from execution means a review of "can
  model-supplied text reach a query" has exactly one module to read.

---

## ADR-005: The ontology splits three ways — formal model, validation gate, graph traversal

- **Context.** [Q3]. The ontology layer holds the formal model and the validation shapes; the graph layer
  loads instances and traverses them, including the inference from absence. `US7.2` covers the model and
  gate, `US7.3` covers traversal, and they were deliberately separated as stories. The confirmed build
  order completes the gate before traversal exists.
- **Decision.** Three components: `DomainOntologyModel`, `SemanticValidationGate`,
  `SemanticGraphTraversal`.
- **Consequences.** Positive: the gate can run entirely on its own, which matters because `VC-4` makes its
  two-direction behaviour a confirmed success criterion and `AC3.3.4` deliberately runs it over a small
  clean world for performance reasons; the build order is honoured without a component that only half
  exists; traversal — the demo's most distinctive behaviour — gets its own testable boundary. Negative:
  three components share one in-process graph and one library, so a change to the model's class names
  touches all three; and the gate and traversal both need instances, which raises the question `ADR-006`
  answers.
- **Alternatives Rejected.** (a) *One ontology component owning model, shapes, gate and traversal* — they
  share the same in-process graph and the same library. Rejected because it makes the gate unrunnable
  without the traversal code present, and `VC-4`'s standalone two-direction check is the single most
  load-bearing gate in the project. (b) *Two components, ontology-and-validation plus graph* — matches the
  story split and the build order. Rejected in favour of three because fusing the model with the gate
  would put the shapes and the classes in one module, and the shapes are the part that changes when a new
  violation shape is added while the classes are not.
- **Security and compliance.** Neutral, with one note: the gate's three-outcome contract (`FR5.6`) means a
  validation *error* is never reported as a caught semantic violation, so a broken shapes file cannot
  masquerade as a passing compliance check.

---

## ADR-006: The formal model owns record-to-instance materialisation

- **Context.** `ADR-005` leaves both the gate and the traversal needing instances in the graph. Three
  placements are possible: each loads its own, the traversal loads and the gate depends on it, or the
  formal model loads and both depend on the model. The gate's standalone requirement rules out the second.
- **Decision.** `DomainOntologyModel` owns materialisation: it reads generated records and produces the
  in-process instance graph. `SemanticValidationGate` and `SemanticGraphTraversal` both depend on it, and
  neither depends on the other.
- **Consequences.** Positive: instance loading exists exactly once, so the mapping from
  `ClaimLineRecord` to `ClaimLineClass` cannot diverge between the gate's view and the traversal's; the
  gate's dependency chain is `gate to model to generator` with no traversal module in it, so standalone
  execution is structural; the generator has exactly one ontology-side reader. Negative: the formal model
  now has two responsibilities — defining classes and materialising instances — which is a mild cohesion
  compromise, accepted because both are "the formal representation of the domain" and separating them
  would produce a fourth ontology component for a purely mechanical concern.
- **Alternatives Rejected.** (a) *Gate and traversal each load their own instances* — rejected as two
  implementations of one mapping, which the affirmed one-implementation practice forbids in spirit and
  which would let the gate validate a differently-shaped graph than the one traversal reasons over.
  (b) *Traversal owns loading, gate depends on traversal* — rejected because it destroys the standalone
  gate that `ADR-005` was chosen to get. (c) *A separate instance-loader component* — rejected as a
  fourth ontology component with no rules of its own.

---

## ADR-007: A separate run-record component owns the record's format

- **Context.** [Q4]. Each ungoverned run's answer, provider request identifier, model and temperature are
  recorded, and the self-verifier reads that record to report the distribution. Both the harness that
  produces it and the verifier that consumes it have a claim on owning it. `AC2.2.2` additionally requires
  that the count of distinct provider request identifiers equal the count of recorded iterations — the
  structural defence against one model response being replayed twenty times.
- **Decision.** `RunRecordStore` owns the format. `UngovernedQueryHarness` and `GovernedToolHarness`
  append through it; `SelfVerificationSuite` reads through it. Neither harness nor verifier owns it.
- **Consequences.** Positive: the format can be verified independently of both, so `AC2.2.2`'s
  distinct-identifier invariant is a property of the record rather than a claim by the component that
  benefits from it; the verifier reads the ungoverned side without importing the ungoverned harness, which
  is exactly what `AC9.2.1` requires of a verification module; the governed harness's three runs land in
  the same structure as the ungoverned twenty, so identity and distribution checks read one format.
  Negative: a third component sits between writer and reader, and the record's schema becomes a contract
  three components must agree on.
- **Alternatives Rejected.** (a) *The ungoverned harness owns it, ownership following the writer* —
  rejected because it makes the honesty invariant self-certified by the component whose distribution it
  constrains, and because the verifier would then have to import the ungoverned harness to read the
  record, breaching `AC9.2.1`. (b) *The verifier owns it, since the record exists to serve verification* —
  rejected because the writer would then depend on the verifier, inverting the natural direction and
  putting the verifier in the harness's import closure.
- **Security and compliance.** The record carries model identifiers, temperatures, token usage and answer
  text — no credentials and no personal data, because `DC-1` guarantees the underlying world is synthetic.
  If `OQ4` resolves in favour of a replay cache, it belongs here (see `components.md` open questions), and
  never in `ModelClient`.

---

## ADR-008: Two independent harnesses sharing only a small model-client component

- **Context.** [Q5], delegated to conductor judgement. `US8.1` requires the ungoverned harness to have no
  access to the semantic layer, the ontology or the graph, and `US9.2` makes that structurally enforced.
  `TC-5` requires both harnesses to use the identical model and identical temperature, and calls a
  difference there invalidating for the whole demonstration.
- **Decision.** Two independent harness components with no shared parent, plus one small `ModelClient`
  both use. The client is the only place a model client is constructed or credentials are read.
- **Consequences.** Positive: `TC-5` becomes structural rather than asserted across two configurations
  that could drift — there is one `ModelInvocationConfiguration`, so `AC8.1.3` compares a value with
  itself by construction; the retry, fail-fast and no-fallback policies (`FR7.6`, `FR7.7`) exist once;
  the provider's own request identifier is surfaced in one place, which is what makes `AC2.2.2` checkable.
  Negative: the two harnesses are no longer *completely* isolated, so `US8.1`'s isolation claim needs
  stating precisely: a model transport is not the semantic layer, the ontology or the graph, and the
  import-graph assertion in `AC9.2.1` is unaffected because it is rooted at governed, semantic, ontology,
  graph and verification modules and asks whether they reach the *ungoverned harness* — not whether they
  share a transport.
- **Alternatives Rejected.** (a) *Two components with no sharing at all, each holding its own model
  access* — maximum isolation, but the identical-configuration requirement then has no single place to be
  enforced, and `TC-5` would degrade to a test comparing two independently maintained constants.
  (b) *One harness component parameterised by which tool surface it is given* — least code, but it puts
  the governed and ungoverned paths in the same module, which the structural-confinement constraint makes
  awkward to prove: the module would legitimately contain model-authored query construction, so no
  import-graph or SQL-site assertion could distinguish the governed half.
- **Security and compliance.** This is the credential path, and it is now a single boundary. Credentials
  are read from the machine's default chain per `TC-6` and never hardcoded, never committed, never logged.
  The client constructs nothing at import time, so importing it in a test with no credentials configured
  is safe — which is what lets `NFR8` hold (the default test command needs no credentials, no network to a
  provider and no spend) while `AC9.3.2` asserts that no module constructs a model client at import.
  Access denied and model-not-enabled fail fast naming the model and region; a canned or cached-as-live
  answer is never substituted for a live call, on either side.

---

## ADR-009: Entity ownership splits by concern, with deliberately distinct names

- **Context.** [Q6]. The domain entities — member, coverage span, claim, claim line, remittance advice,
  provider, health system, policy, authorization request — are created by the generator, flattened into
  the warehouse, and modelled in the ontology. Three components touch them and this stage's rule is that
  exactly one owns each. The human chose the split-by-concern option on the explicit understanding that
  these are "genuinely different things that happen to share names".
- **Decision.** The generator owns them as generated records, named with a `Record` suffix
  (`ClaimLineRecord`, `ProviderRecord`, …). The ontology owns them as formal classes, named with a `Class`
  suffix (`ClaimLineClass`, `ProviderClass`, …) or as terms where they are taxonomy members
  (`AdjustmentReasonCodeTerm`, `ProcedureGroupTerm`). The warehouse owns neither: it owns `WideClaimRow`,
  which is explicitly a flattening and declares a `references` edge to `ClaimLineRecord`. Each formal
  class that materialises a record declares that relationship in its `references`.
- **Consequences.** Positive: the exactly-one-owner rule holds as a mechanically checkable fact — the
  well-formedness script found no shared entity name across 61 entities — rather than as a caveat that the
  same name appears twice for different reasons; the naming is honest, because a `ClaimLineRecord` and a
  `ClaimLineClass` really do have different attributes, different lifecycles and different owners; the
  affirmed naming rule ("names carry their meaning") is satisfied, since the suffix carries the concern.
  Negative: the catalogue is longer, an implementer reads two vocabularies for one domain, and the
  materialisation mapping is a real piece of code that must be maintained (`ADR-006` gives it one home).
  A reader skimming the entity table may mistake the pairs for duplication; the `references` rows are
  what prevent that.
- **Alternatives Rejected.** (a) *The generator owns every domain entity* — it creates them and its
  manifest is the authority on what is true about them; the warehouse and ontology hold derived views.
  Rejected because the ontology's classes carry a taxonomy, a disjointness axiom and shape targets that
  the generated records do not have and should not acquire; calling those "the same entity" would leave
  the formal model's own data unowned. (b) *The ontology owns them, as the natural home of a formally
  defined domain entity* — rejected because the generator would then own no domain data at all while
  being the only source of data in the repository under `DC-1`, and the manifest's authority over what is
  true would sit in a component that owns nothing.
- **Security and compliance.** `DC-1` again: naming the generated records as a distinct, generator-owned
  family makes "every dataset comes from the seeded generator" a statement about a named set of entities
  rather than about the codebase in general.

---

## ADR-010: Presentation splits two ways, and the runner stays a separate orchestrator

- **Context.** [Q7]. The runner produces seven output sections with a specific vocabulary — status tokens,
  two table styles, a histogram, footnote citations, progress lines. The refined mockups specify ten
  components at the interaction level, but those are presentation concerns rather than building blocks.
  Three accessibility properties (nothing knowable from colour, symbol or position alone; the
  summary-statistics line as the histogram's readable equivalent; text section boundaries) were designed
  at Rough Mockups and carried into `AC2.1.3`, `AC2.2.6` and `AC4.1.8` with no NFR behind them.
- **Decision.** Two presentation components — `OutputVocabulary` (tokens, tables, histogram, wrapping,
  colour and terminal detection) and `ReportComposer` (assembles the seven sections from it) — plus
  `DemonstrationRunner`, which is orchestration rather than presentation and was assumed present in both
  options put to the human.
- **Consequences.** Positive: the accessibility properties are testable against the vocabulary alone,
  rather than only through composed output; the composer receives every figure as a value and imports
  neither harness nor the verifier, keeping its import surface to the vocabulary; the runner owns the
  exit-status register and the cost estimate, which are neither rendering nor composition. Negative:
  three components in the runner area where the confirmed answer named two, which must not be read as
  scope creep — it is the orchestrator both options carried, made explicit. A value passed from runner to
  composer is a wide informal contract that Contract Design should pin.
- **Alternatives Rejected.** (a) *One presentation component owning the whole vocabulary and every section
  renderer, plus the thin orchestrator* — the vocabulary is used across every section, so splitting it
  invites inconsistency. Rejected because the accessibility properties are exactly the kind of claim that
  needs a narrow subject under test, and fusing them into the section renderers leaves them assertable
  only through end-to-end output. (b) *One component per output section, matching the interaction
  specification's ten* — rejected because those are section layouts rather than building blocks with
  their own business logic, and ten components sharing one vocabulary would multiply the inconsistency
  risk option A worried about.

---

## ADR-011: Query construction is confined to two components; execution to three

- **Context.** A mandated project rule and an affirmed practice: free-form SQL exists in exactly two
  places — the semantic compiler and the ungoverned harness — and is structurally unreachable from
  everywhere else; governed tool parameters are enumerated types; governed SQL is parameter-bound.
  `AC9.2.2` mechanises this by locating every database-cursor `execute` and `executescript` call site and
  comparing the set against a recorded allowlist, and it explicitly excludes SPARQL from the scan.
  `ADR-004`'s three-way split moves execution out of the compiler, which the criterion's wording did not
  anticipate.
- **Decision.** Query *construction* is permitted in `MetricQueryCompiler` and `UngovernedQueryHarness`
  only. Query *execution* is permitted in `MetricQueryCompiler` (none in practice),
  `MetricQueryExecutor` and `UngovernedQueryHarness`, so the recorded execute-site allowlist is
  `{MetricQueryCompiler, MetricQueryExecutor, UngovernedQueryHarness}` and the recorded
  construction-site allowlist is `{MetricQueryCompiler, UngovernedQueryHarness}`. No governed, semantic,
  ontology, graph or verification component imports `UngovernedQueryHarness`; the single permitted
  importer is `DemonstrationRunner`, which is none of those five. No governed tool signature accepts a
  free-text query, a fragment or an arbitrary predicate — every parameter is an `Enum` subclass, a
  `Literal`, or a dataclass composed only of those.
- **Consequences.** Positive: the guarantee stays mechanically checkable and gets stronger, because the
  module that executes holds no query text while the module that constructs holds no driver; the
  `DemonstrationRunner` exemption is stated rather than discovered by an implementer whose assertion
  fails; `AC9.2.3`'s type-boundary check is unaffected and remains the highest-leverage assertion in the
  set. Negative: `AC9.2.2`'s wording must be corrected to add the executor to its allowlist, which is a
  criterion change owed to a later stage and is recorded as an open item rather than repaired here.
  A second negative: the ungoverned harness legitimately holds both construction and execution, so the
  allowlist alone does not distinguish it from a governed module that acquired both — which is why the
  import-graph half (`AC9.2.1`) and the type-boundary half (`AC9.2.3`) are load-bearing rather than
  redundant.
- **Alternatives Rejected.** (a) *Let the compiler execute as well, keeping the allowlist as written* —
  rejected because it contradicts the confirmed three-way split of the semantic layer and puts the
  database driver in the module the confinement rule exists to protect. (b) *Have the executor construct
  the final text from fragments the compiler emits* — rejected outright: fragment assembly is precisely
  the defeat the practice warns about, and it would make the compiler's determinism claim unverifiable.
- **Security and compliance.** This is the project's main injection boundary. Governed queries are built
  from definition data and bound as parameters, never by string-interpolating model-supplied text
  (`AC9.2.4`). Model-authored SQL exists only in the ungoverned harness, whose entire purpose is to be
  ungoverned, and it runs against a synthetic warehouse containing no real data by `DC-1` — so the blast
  radius of a model-authored query is a wrong answer, which is the finding, not a data exposure.

---

## ADR-012: The metric result record is assembled by the executor, which is why the semantic layer depends on graph traversal

- **Context.** `FR3.4`, `AC7.1.10` and `VC-6` require a metric result to carry numerator, denominator,
  value, an explicit undefined where the population is empty, metric version, lineage identifier, policy
  citation and graph path — never a bare number. `US7.1` declares a dependency on `US7.3` for exactly this
  reason. The graph path and the policy citation are produced by traversal, not by the warehouse.
- **Decision.** `MetricQueryExecutor` assembles `MetricResultRecord` and depends on
  `SemanticGraphTraversal` to resolve the graph path and the policy citation it must carry. The record
  carries the unrounded value; rounding happens at presentation only. A shared denominator is named
  explicitly on the record (`AC7.1.13`).
- **Consequences.** Positive: `VC-6`'s four-part provenance is satisfied structurally rather than per call
  site, so no call site can obtain a number without deciding what to render for the undefined case — the
  spike's `pct()` returning a formatted `0.0` on an empty denominator cannot be inherited; the unrounded
  value survives for the exact diff against the manifest. Negative: the semantic layer now depends on the
  graph layer, which inverts the naive reading of the build order (semantics is layer 3, the graph layer
  4) and means the six-rate reproduction cannot be completed until traversal exists. That is not new — it
  is the dependency `US7.1` already declares — but it is a real sequencing constraint for Delivery
  Planning. It also means the model-free six-rate command exercises the graph, in process, with no model.
- **Alternatives Rejected.** (a) *Treat the graph path as a static string field on the metric definition,
  so the semantic layer needs no graph dependency* — rejected because a recorded string that no traversal
  ever produced is provenance theatre: `VC-6` asks that a claim *resolve* to a graph path, and a
  hand-written path resolves to nothing. (b) *Have the governed harness assemble provenance per claim* —
  rejected because it moves a structural guarantee into the component most exposed to model behaviour,
  and would leave the model-free six-rate path with no provenance at all.

---

## ADR-013: The reference script is absorbed into the package as a frozen component that nothing imports

- **Context.** The reverse-engineering scan recorded the disposition of `six-denial-rates.py` as an
  **unresolved decision for Domain Design or Units Generation**: whether it becomes product code, is
  absorbed, or is frozen at the root as a historical artifact. `FR12.1` requires it inside the package
  under an importable module name; `FR12.2` requires its stdout pinned by digest before any modification;
  the affirmed practices record a measured trap — a lazy-evaluation reorder of its line-count draw shifts
  every published figure by 1.3 to 2.2 points and the spread from 3.4x to 3.0x, and no linter objects.
  `AC9.3.2` requires that no module mutate process-global random state at import, which this file does.
- **Decision.** It becomes a component, `ReferenceDenialRateSpike`: moved into `meaninggate/` under an
  importable module name, pinned by the digest
  `096eb20d63602fb9afe416947cd953906ab2313a237b26192231164d71783ee7`, and **never imported by any module
  or test**. `SelfVerificationSuite` executes it as a subprocess. Exactly two modifications are permitted
  — the rename, and an inline comment on the load-bearing draw — and no lint autofix, refactor, import
  reordering or reflow touches it until the pin passes. Its six committed figures live beside the pin as
  literal constants.
- **Consequences.** Positive: the scan's open disposition is closed; `FR12.1`'s importable name holds as a
  latent property while `AC9.3.2` stays universally true, because the never-imported clause makes the
  global seeding harmless; a fresh interpreter per subprocess makes the check order-independent; the
  digest pin is interpreter-independent, verified byte-identical under Python 3.9.25 and 3.12.13.
  Negative: a component that nothing imports looks like dead code to a reader and to some tooling, and the
  freeze must be respected by every future contributor — a `noqa` with a stated reason, not a fix, is the
  correct response to any linter complaint about it. It also brings a file under version control that was
  previously untracked, which is a mandated rule, not a side effect.
- **Alternatives Rejected.** (a) *Freeze it at the repository root, outside the package* — rejected
  because `FR12.1` requires it inside the package and `six-denial-rates.py` cannot be imported by name at
  all, which obstructs the very check meant to protect it. (b) *Delete it once the pin and the committed
  figures exist* — rejected because `FR12.3` makes its figures the reference `AC7.1.3` through `AC7.1.8`
  compare against, and a digest over a deleted file cannot be regenerated. (c) *Absorb it as a library the
  verifier imports* — rejected because it seeds the global random stream at import, which would make the
  suite order-dependent and break `NFR13`.

---

## ADR-014: The warehouse query engine is recorded, not chosen; the validation gate is recorded as already settled

- **Context.** `stories.md` recorded that "two technology decisions gate several stories and nobody owns
  them" and named **Domain Design** as owner. (1) The warehouse's storage engine: `AC6.1.1`, `AC8.1.1`,
  `AC9.2.2` and `AC9.2.4` all presume a SQL engine; `sqlite3` is in the standard library and adds no pin,
  `duckdb` would be a pinned dependency. (2) Whether the validation gate is SHACL. Meanwhile this stage's
  own contract is explicit that Domain Design does not choose the tech stack.
- **Decision.** For (1): record the engine in `external_dependencies` as
  `Warehouse query engine - UNDECIDED, owned by a later stage`, on all three components that touch it,
  and reassign the decision to **NFR Requirements and then Infrastructure Design** rather than making it
  here. State what the choice must preserve: native parameter binding for `AC9.2.4`, a cursor with
  `execute` semantics for `AC9.2.2`'s scan, one wide table with mixed grain, and — if a pin is added —
  compliance with `TC-2` and `TC-3`. For (2): record that it is **already settled** by `TC-4`, which
  mandates `rdflib` and `pyshacl` and was confirmed at intent capture; `pyshacl` is a SHACL
  implementation, so the gate is a SHACL gate and no decision is open.
- **Consequences.** Positive: the catalogue names every external dependency each component uses, so no
  component's boundary is left vague, while no tech choice is smuggled into a stage that does not own one;
  the review finding that the gate was unowned is answered with a citation rather than a fresh decision;
  the three consequences of the SHACL choice are recorded where an implementer will meet them — two
  pinned dependencies, the performance reason behind `AC3.3.4`'s deliberately small clean world, and the
  SPARQL keyword collision that `AC9.2.2` guards against by excluding SPARQL from the SQL scan. Negative:
  four stories (`US6.1`, `US7.1`, `US8.1`, `US9.2`) remain gated on a decision this stage will not make,
  so Delivery Planning must sequence the engine choice before the warehouse increment. That is a real
  schedule risk, stated rather than hidden.
- **Alternatives Rejected.** (a) *Choose `sqlite3` now, since it is in the standard library, adds no pin
  under `TC-2` and `TC-3`, and offers native `?` binding* — genuinely attractive, and rejected only
  because it is a tech-stack decision that this stage's contract assigns elsewhere; recording the
  reasoning here means the later stage inherits the argument rather than starting cold. (b) *Choose
  `duckdb` now, for a more warehouse-like engine* — rejected for the same reason, and it would add a pin
  and a wheel-availability question that belongs with the dependency stage. (c) *Leave the engine out of
  the catalogue entirely until it is chosen* — rejected because a component whose external dependencies
  are silent about its storage is not a usable boundary description, and Units Generation would have to
  infer it.

---

## ADR-015: No separate policy-document component; citation resolution belongs to graph traversal

- **Context.** `FR7.2` gives the governed harness typed tools over three things: the semantic layer, the
  graph, and *the policy documents*. That reads like a third component. But the medical-policy documents
  are generated records owned by the generator, and the traversal already ends at the governing
  utilization-management policy — a citation is the tail of a traversal.
- **Decision.** No `PolicyDocumentLibrary` component. `SemanticGraphTraversal` owns `PolicyCitation` and
  resolves it to a `MedicalPolicyDocumentRecord` and a section. The governed harness's policy tool is
  therefore backed by the traversal component.
- **Consequences.** Positive: one fewer component, and the four-part provenance is assembled from two
  sources rather than three; a citation cannot be produced without the traversal that justifies it, which
  is what `AC2.3.4` wants ("supported by a graph path and a policy citation rather than by assertion").
  Negative: `SemanticGraphTraversal` gains a retrieval responsibility alongside traversal and inference,
  and if the policy corpus ever grows into a searchable body of text — a retrieval concern with rules of
  its own — this boundary should be revisited. That is a reversible decision: extracting a library later
  moves one entity and one method.
- **Alternatives Rejected.** (a) *A separate `PolicyDocumentLibrary` component* — rejected because
  retrieval here is a keyed lookup over generator-owned records with no business rules of its own, and a
  component with no logic is a package, not a building block. (b) *The governed harness owns citation
  resolution* — rejected because the model-free six-rate path also needs policy citations on its metric
  result records, and putting resolution in a harness would make provenance unavailable without a model.

---

## ADR-016: The evaluation question set is its own component

- **Context.** `FR11` requires 45 to 55 questions, each recording what the governed path is expected to
  refuse or answer, with at least one of each of three adversarial kinds and exactly one entry scored for
  correctness. `US3.5` depends only on `US8.2`, and the delivery backlog has `PU-12` depending on `PU-10`
  — a divergence `stories.md` flagged as sequencing rather than dependency.
- **Decision.** `RefusalEvaluationSet` is a component. It depends on `GovernedToolHarness` and on nothing
  else — not on the runner.
- **Consequences.** Positive: the catalogue agrees with `US3.5` rather than with the backlog's edge, so the
  question set can be authored and exercised without the runner existing; its change rate (content) is
  separated from the harness's; the "which entry is correctness-scored, and why" record has an owner.
  Negative: it confirms the divergence from the delivery backlog rather than resolving it, which stays
  Delivery Planning's item.
- **Alternatives Rejected.** (a) *Fold it into `GovernedToolHarness`* — rejected on change rate: the
  questions will be edited far more often than the tool surface, and a content edit should not touch the
  component whose parameter types mechanise `TC-8`. (b) *Treat it as data files with no owning component*
  — rejected because refusal scoring is behaviour, not data: something must decide whether a given answer
  counts as a refusal.

---

## ADR-017: The generated world deliberately differs from the reference world, and the per-rate band is therefore a shape check only

- **Context.** `stories.md` assigned assumption `A3` to **Domain Design**: the per-rate band compares the
  generated world's rates against the *reference* world's committed figures, so it only means something if
  the two worlds are deliberately different — and if they are, the band's centre is not the generated
  world's true value. The recorded options were to give `A3` its own criterion (a declared, deliberate
  difference in the generator's parameters or cardinalities) or to understand the band as a loose sanity
  check only. Meanwhile `AC5.1.6` requires the manifest to record each definition's numerator and
  denominator from the generative pass, and `AC7.1.3` through `AC7.1.8` diff against those exactly.
- **Decision.** Both halves, explicitly. (1) The generated world **is** deliberately different from the
  reference world: `SyntheticWorldGenerator` declares its parameter set — the probability ladder, the
  front-end-rejection rate, the line-count weights, the CARC bag and the claim count — as data rather than
  as inline literals, and records that this set is intentionally not the spike's. (2) Consequently the
  per-rate band against the committed figures is **a shape sanity check, not the correctness oracle**;
  correctness is carried entirely by the exact diff against `DefinitionGroundTruth`, which is why that
  entity exists and why `GroundTruthManifestEmitter` is fed during generation.
- **Consequences.** Positive: `A3` stops being an unchecked assumption underwriting a tolerance — the
  difference is declared data, so it is inspectable and a future edit to it is visible in a diff; the band
  keeps a real but modest job (the generated world has the reference world's shape and ordering) and is no
  longer asked to do work the exact oracle does better; the affirmed practice that magic numbers become
  configuration the moment a second dataset shape is needed is satisfied at the moment it becomes true.
  Negative: the band's centre is admittedly not the generated world's true value, so a rate can pass the
  band while being wrong — which is exactly why it is demoted rather than trusted. And a declared
  parameter set invites tuning to make the band pass, which is the pressure `AC3.6.6` and `VC-7` exist to
  resist; the mitigation is that the exact oracle would fail loudly first.
- **Alternatives Rejected.** (a) *Understand the band as a loose sanity check and declare no deliberate
  difference* — rejected because it leaves `A3` an unchecked assumption behind an assertion that is in the
  suite, and because the practices already require the parameters to become configuration. (b) *Make the
  generated world identical to the reference world so the rates should match exactly* — rejected because
  it would make the band vacuous, would force the new generator to reproduce the spike's shared-random-
  stream behaviour (which `AC9.3.5` and the owned-randomness practice forbid), and would remove the
  authorization-request gap, the health-system roll-up and the policy corpus that the demonstration turns
  on. (c) *Delete the band entirely and rely only on the exact oracle* — rejected because `VC-3` is a
  confirmed constraint and `NFR5` a stated target; demoting a check is this stage's to do, deleting a
  confirmed criterion is not.
- **Security and compliance.** `DC-1` again, from the other side: the declared parameter set is what makes
  the world's realism a property of the *schema* rather than of the values, which is what `VC-7` needs and
  what keeps the values plainly fictional.

---

## Assumptions & Open Questions

- **`ADR-014` reassigns a decision `stories.md` gave to this stage.** The warehouse engine is recorded, not
  chosen, and the ownership is moved to NFR Requirements and Infrastructure Design with the argument for
  `sqlite3` written down so the later stage inherits it. If a reviewer holds that Domain Design must
  choose, the material for that choice is in `ADR-014` and the decision is one line — but this stage's
  contract says it does not choose the tech stack, and the two corrections carried into the stage said the
  same.
- **`ADR-011` requires a criterion correction elsewhere.** `AC9.2.2`'s recorded execute-site allowlist must
  gain `MetricQueryExecutor`. Owner: **NFR Requirements**, with the other requirement-text corrections
  queued in `components.md`.
- **`ADR-012` makes the model-free six-rate path traverse the graph.** Nothing forbids that — the graph is
  in process and needs no credentials (`FR6.4`, `TC-10`) — but it means the "model-free" surface is
  broader than a reader might assume, and it interacts with the undefined model-free run mode recorded as
  owed to **NFR Requirements**.
- **`ADR-010` leaves a wide informal contract between runner and composer.** Every figure crosses that
  boundary as a value. Owner: **Contract Design**, to pin the shape.
- **`ADR-017`'s declared parameter set needs a specification.** This stage decides that the difference is
  declared data and that the band is demoted; which parameters, and what their declared values are, is
  **Functional Design**'s.
- **No decision here fixes deployment topology.** Twenty components will group into far fewer deployable
  units, and that is **Units Generation**'s call.
