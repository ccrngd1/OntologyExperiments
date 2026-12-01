# Domain Design — Plan and Questions

## What this stage decides, and what it does not

This stage identifies the **logical building blocks** — the code you will write — and says which one
owns each entity. It does **not** decide deployment topology (that is Units Generation), and it does
**not** choose the tech stack or non-functional patterns (those belong to the later
non-functional-requirements and infrastructure stages).

Two corrections to what was said before this stage opened:

- **The validation gate is not an open decision.** Constraint TC-4 mandates `rdflib` and `pyshacl`,
  confirmed at intent capture, and `pyshacl` is a SHACL implementation. A review flagged it as
  unowned; it was settled three stages earlier.
- **The warehouse query engine is genuinely open, but not this stage's call.** No requirement or
  constraint names an engine; only the reference documents do, as an intention. The component
  catalogue must still name the external dependency each component uses, so it is recorded there
  with its ownership marked as belonging to a later stage rather than decided here.

## The plan

Build the catalogue from the confirmed layer structure, since the affirmed practices already fix the
package tree to follow layer boundaries ("here the layers are the features") and the confirmed build
order is strictly bottom-up. So the components are not a free choice — they are largely dictated by
decisions already approved. What is genuinely open is where the boundaries fall *within* those
layers, and which component owns each entity.

The entities are the interesting part. The domain has members, coverage spans, claims, claim lines,
remittance advice, providers, health systems, policies, authorization requests, plus the
generated-world artifacts (the ground-truth manifest, the metric definitions, the ontology, the run
records). Ownership of the domain entities is the substance of this stage.

Capture depth is ownership and shape only — which component owns what, its identifier, its attribute
names, cross-component references. Data types, validation rules, allowed values and cardinality
belong to Functional Design.

## Questions

## Q1. Where does the generator's boundary fall?

The generator emits the synthetic world and, in the same pass, the ground-truth manifest. Constraint
FR1.5 and story US9.1 require the manifest to be structurally incapable of being produced by the
path it validates — an import-graph assertion enforces it.

A. One component owning both the world and the manifest, since they must be produced in a single
   pass and splitting them invites exactly the drift the constraint forbids.
B. Two components — a world generator and a manifest emitter — with the manifest emitter reading the
   generator's in-memory output. Cleaner single responsibility, but two things that must stay in
   step.
C. Three: the world generator, the manifest emitter, and a separate violation injector for the
   deliberately invalid worlds the validation gate is tested against.
X. Other (please specify)

[Answer]: C

## Q2. Is the metric compiler one component or two?

The semantic layer holds metric definitions as data and compiles a typed request into a query. The
definitions are authored content; the compiler is machinery. They have very different change rates —
definitions will be edited often while the demo is tuned, the compiler rarely once correct.

A. Two components: a metric-definition registry (loads, validates and serves definitions) and a
   compiler (turns a typed request plus a definition into a query). Different change rates, and the
   registry is what the governed tools actually talk to.
B. One semantic-layer component owning both, because a definition without a compiler is inert and
   the two are always changed together in practice.
C. Three: registry, compiler, and a separate query executor, so the thing that talks to the
   warehouse is isolated from the thing that builds queries.
X. Other (please specify)

[Answer]: C

## Q3. Are the ontology and the graph one component or two?

The ontology layer holds the formal model and the validation shapes; the graph layer loads instances
and traverses them, including the inference from absence. Story US7.2 covers the model and gate,
US7.3 covers traversal — they were deliberately separated as stories.

A. Two components: an ontology-and-validation component (model, shapes, the gate) and a graph
   component (instance loading, traversal, inference from absence). Matches the story split and the
   confirmed build order, which completes the gate before traversal.
B. One ontology component owning model, shapes, gate and traversal, since they share the same
   in-process graph and the same library.
C. Three: model, validation gate, and traversal as separate blocks, so the gate can be run entirely
   on its own in continuous integration.
X. Other (please specify)

[Answer]: C

## Q4. Who owns the run record — the artifact holding every ungoverned iteration?

Each ungoverned run's answer, provider request identifier, model and temperature are recorded, and
the self-verifier reads that record to report the distribution. Both the harness that produces it
and the verifier that consumes it have a claim on owning it.

A. The ungoverned harness owns it: the harness writes each iteration as it happens, and the verifier
   reads it as an input. Ownership follows the writer.
B. A separate run-record component owns it, with the harness appending through it and the verifier
   reading through it. Neither harness nor verifier owns the format, so the format can be verified
   independently of both.
C. The verifier owns it, since the record exists to serve verification and the verifier is what
   asserts it is well-formed.
X. Other (please specify)

[Answer]: B

## Q5. How are the two harnesses represented?

Story US8.1 requires the ungoverned harness to have no access to the semantic layer, the ontology or
the graph, and story US9.2 makes that structurally enforced by an import-graph assertion. That
constrains the boundary but does not fix the component count.

A. Two independent components with no shared parent, plus a small shared model-client component both
   use. The shared client is what makes identical model and temperature checkable in one place, and
   the harnesses share nothing else.
B. Two independent components with no sharing at all, each holding its own model access. Maximum
   isolation, but the identical-configuration requirement then has no single place to be enforced.
C. One harness component parameterised by which tool surface it is given. Least code, but it puts
   governed and ungoverned paths in the same module, which the structural-confinement constraint
   makes awkward to prove.
X. Other (please specify)

[Answer]: A (delegated to conductor judgement: two independent harnesses plus a small shared model-client component, so TC-5's identical model and temperature is structural rather than asserted across two drifting configurations; a model transport is not the semantic layer, ontology or graph, so US8.1's isolation holds)

## Q6. Which component owns the domain entities?

The domain entities — member, coverage span, claim, claim line, remittance advice, provider, health
system, policy, authorization request — are created by the generator, flattened into the warehouse,
and modelled in the ontology. Three components touch them, and exactly one must own each.

A. The generator owns every domain entity, because it creates them and its manifest is the authority
   on what is true about them. The warehouse holds a derived flattening; the ontology holds a
   derived formal model. Neither owns.
B. The ontology owns them, because it is where they are formally defined with their taxonomy and
   disjointness, and a formal model is the natural home for a domain entity.
C. Split by concern: the generator owns the entities as generated records, and the ontology owns
   them as formal classes, treating those as genuinely different things that happen to share names.
X. Other (please specify)

[Answer]: C (split by concern: the generator owns the entities as generated records and the ontology owns them as formal classes — implemented with distinct names so the one-owner-per-entity rule holds rather than listing the same name twice)

## Q7. Does the runner's presentation belong in one component or several?

The runner produces seven output sections with a specific vocabulary — status tokens, two table
styles, a histogram, footnote citations, progress lines. The refined mockups specify ten components
at the interaction level, but those are presentation concerns, not necessarily separate building
blocks.

A. One presentation component owning the whole output vocabulary and every section renderer, plus a
   separate thin orchestrator that sequences the run. The vocabulary is used across every section,
   so splitting it invites inconsistency.
B. Two: an output-vocabulary component (tokens, tables, histogram, wrapping, colour and terminal
   detection) and a report composer that assembles sections from it. The vocabulary is then
   independently testable against the accessibility properties.
C. One component per output section, matching the interaction specification's ten components.
X. Other (please specify)

[Answer]: B (two components: an output-vocabulary component and a report composer, so the vocabulary is independently testable against the three accessibility properties)

## Consolidated Summary Confirmation

Summary of confirmed answers:

- The generator splits three ways: a world generator, a manifest emitter, and a violation injector
  for the deliberately invalid worlds the validation gate is tested against. [Q1]
- The semantic layer splits three ways: a metric-definition registry, a compiler, and a query
  executor, so what talks to the warehouse is isolated from what builds queries. [Q2]
- The ontology splits three ways: the formal model, the validation gate, and graph traversal, so the
  gate can run standalone. [Q3]
- A separate run-record component owns the record's format. The ungoverned harness appends through
  it and the verifier reads through it, so neither owns the format and it can be verified
  independently of both. [Q4]
- Two independent harnesses sharing only a small model-client component. This makes the mandated
  identical model and temperature structural rather than asserted across two configurations that
  could drift, and a model transport is none of the three things the ungoverned harness is forbidden
  to reach. Delegated to conductor judgement. [Q5]
- Entity ownership splits by concern: the generator owns them as generated records, the ontology owns
  them as formal classes. Implemented with distinct names, so the stage's exactly-one-owner rule
  holds rather than the same name appearing under two components. [Q6]
- The presentation splits two ways: an output-vocabulary component (tokens, tables, histogram,
  wrapping, colour and terminal detection) and a report composer, so the vocabulary is independently
  testable against the three accessibility properties. [Q7]

Consequence recorded rather than discovered later: these answers favour finer boundaries in three
separate places, which suits the bottom-up build order and makes each structural assertion a narrower
import surface, but yields more components than a project this size would usually carry. Units
Generation will feel that when it groups them into deployable units.

Two corrections carried into this stage: the validation gate was already settled by constraint TC-4
(`rdflib` and `pyshacl`), not open as an earlier review suggested; and the warehouse query engine
remains genuinely open but is not this stage's decision, so the catalogue records it as an external
dependency with ownership marked elsewhere.

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
