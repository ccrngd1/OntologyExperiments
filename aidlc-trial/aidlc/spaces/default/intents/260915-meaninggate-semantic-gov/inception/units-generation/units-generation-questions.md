# Units Generation — Decomposition Plan and Questions

## What this stage decides, and what it does not

This stage produces the **dependency topology**: which units exist and what can depend on what. It
does **not** choose a build order or identify a critical path — those are economic decisions belonging
to Delivery Planning, which consumes this topology as input.

## The input, in one view

Twenty components with 33 dependency edges, all acyclic. The shape, condensed:

```
GroundTruthManifestEmitter   <- SyntheticWorldGenerator <- ViolationInjector
                                                       <- ClaimWarehouse
                                                       <- DomainOntologyModel
MetricDefinitionRegistry     <- MetricQueryCompiler <- MetricQueryExecutor
DomainOntologyModel          <- SemanticValidationGate
                             <- SemanticGraphTraversal <- MetricQueryExecutor
RunRecordStore, ModelClient  <- UngovernedQueryHarness, GovernedToolHarness
ReferenceDenialRateSpike     <- SelfVerificationSuite
OutputVocabulary             <- ReportComposer
everything above             <- DemonstrationRunner
GovernedToolHarness          <- RefusalEvaluationSet   (nothing depends on this)
```

Three cross-cutting components are depended on from more than one layer: `RunRecordStore` (both
harnesses and the verifier), `ModelClient` (both harnesses), and `OutputVocabulary` (the composer and
the runner). Those are where a layer-shaped grouping stops being clean.

Also relevant and already settled, so not asked: there is **no deployment** — distribution is the
repository, and shipping means a clean clone runs correctly. Everything is one installable Python
package. So questions about deployment targets and independent deployability have largely been
answered upstream; what remains is how the code is grouped for *building*, not for shipping.

## Questions

## Q1. What is the unit boundary strategy?

A. By layer, following the component catalogue's own frame and the affirmed practice that here the
   layers are the features: generation, warehouse, semantic, ontology-and-graph, harnesses,
   verification, presentation. The three cross-cutting components go to the layer that owns their
   contract rather than the one that uses them most.
B. By deliverable, following the nine confirmed scope items, so each unit maps to something the scope
   document already named and progress reads directly against the boundary you approved.
C. By risk profile, isolating the parts whose outcome is uncertain (the ungoverned harness, the
   warehouse's realistic ambiguity) from the parts that are ordinary engineering.
D. By test seam, grouping components that are verified together, since the verification burden is
   this project's dominant characteristic.
X. Other (please specify)

[Answer]: A

## Q2. How coarse should the units be?

Twenty components have to group into something. The trade-off is between units small enough to finish
and check independently, and few enough that the topology is legible.

A. Around six or seven units, roughly one per layer. Each is a coherent, independently testable piece
   of work, and the dependency graph stays readable.
B. Around three or four coarse units: the data foundation, the semantics-and-ontology, the agents,
   and the presentation. Fewer boundaries to coordinate, but each unit is large.
C. Around ten or more fine units, close to one per two components. Maximum parallelism visible in the
   topology, at the cost of a graph nobody reads.
D. Deliberately uneven, as with the stories: fine where the work is uncertain or intricate, coarse
   where it is mechanical.
X. Other (please specify)

[Answer]: A — with the arithmetic corrected in Q7 below, which the answers to Q1, Q3 and Q4 forced.

## Q3. Where do the three cross-cutting components live?

`RunRecordStore`, `ModelClient` and `OutputVocabulary` are each depended on from more than one layer.
Whichever unit owns them, another unit will depend on that unit.

A. A shared-foundations unit owning all three. Honest about them being cross-cutting, and it gives
   the mandated identical-model-and-temperature check a single home. Costs: nearly everything depends
   on this unit, so it is on every path.
B. Each goes to its primary consumer's unit: the record store and the model client to the harnesses
   unit, the output vocabulary to the presentation unit. Fewer units, but the verifier then depends on
   the harnesses unit merely to read a record format.
C. Each becomes its own tiny unit, so nothing bundles unrelated things. Most precise, and it inflates
   the unit count with units of one component.
X. Other (please specify)

[Answer]: A

## Q4. Does the evaluation set become its own unit, and where do its results go?

This is the Major review finding from Domain Design, carried forward because it bites here.
`RefusalEvaluationSet` depends on the governed harness, and **nothing depends on it** — no component
consumes its scored results, the runner does not reach it, and the report has no section for it. It is
a leaf that produces output nobody reads.

A. Its own unit, and define its consumer now: it emits a scored-result artifact that the verification
   unit reads and the report composer renders as an additional section. This closes the hole and adds
   an output section the refined mockups do not currently specify.
B. Its own unit, invoked standalone and writing its results to a file a person reads directly. No
   component consumes it, and that is recorded as deliberate rather than an omission — the evaluation
   set is a credibility artifact for a reader, not an input to the demo.
C. Folded into the verification unit, since scoring refusals is a form of verification and the
   verifier already owns the register of what-checks-what.
X. Other (please specify)

[Answer]: A

## Q5. Does packaging get its own unit, and what kind is the runner?

Each unit is tagged `service`, `spec`, `ui`, `packaging` or `library`, and the tag decides which
design artifacts that unit owes in Construction. There is no deployed service here and no frontend, so
most units are libraries — but the packaging work is real, and the affirmed practice is explicit that
a dependency manifest has to exist before any runner, linter or type checker can, making that manifest
"Construction's first act".

A. Its own `packaging` unit for the manifest, tool configuration, licence and README, with nothing
   able to precede it — which the topology should say out loud rather than leave implicit. The runner
   is tagged `library`: there is no deployed process here, only a module with a command-line entry
   point.
B. Packaging folded into the runner unit, which is then tagged `packaging` and owns the manifest,
   licence and README alongside the command-line interface. Keeps the unit count down, and buries a
   dependency that the whole build has on it.
C. Its own `packaging` unit as in A, but the runner is tagged `service` as the executable entry point,
   which pulls the fuller design-artifact matrix into Construction for that unit.
X. Other (please specify)

[Answer]: A

## Q6. How much parallelism should the topology expose?

The dependency graph permits work on independent branches at the same time — the ontology branch and
the semantic branch both hang off the generator, for instance. Whether to *record* that is this
stage's call; whether to *use* it is Delivery Planning's.

A. Record every genuine parallel opportunity the graph permits, even though the confirmed build order
   is strictly bottom-up. Delivery Planning should see the options it is choosing between rather than
   inheriting a single path.
B. Record only the parallelism that survives the confirmed sequencing, so the topology matches how the
   work will actually run and nobody is tempted by an option already declined.
C. Record every opportunity and explicitly note which the confirmed sequencing forgoes and why.
X. Other (please specify)

[Answer]: C

## Q7. Nine units, not six or seven — how is that reconciled?

Follow-up question, raised because the answers to Q1, Q3, Q4 and Q5 together contradict the answer to
Q2 and the contradiction had to be resolved rather than quietly absorbed. A layer-shaped decomposition
of twenty components yields eight units; the shared-foundations unit from Q3 makes nine; the standalone
evaluation unit from Q4 makes ten; the packaging unit from Q5 makes eleven. That is not "around six or
seven".

Two merges cost nothing, because in both cases the merged unit has exactly one relationship to the rest
of the graph: the warehouse depends only on the generator, so generation and warehouse together *are*
the synthetic data foundation; and the report composer has exactly one consumer, the runner.

A. Take the two free merges and accept nine units, recording why the count exceeds the target rather
   than pretending it hit it. No boundary is forced against the dependency graph.
B. Force seven by also folding the evaluation set into the verification unit — which partly reverses
   the Q4 answer, since the consumer relationship Q4 exists to create becomes internal to one unit and
   therefore invisible in the topology.
C. Keep all eleven, so every layer boundary is also a unit boundary. Most faithful to Domain Design's
   finer components; a busy topology for a project this size.
X. Other (please specify)

[Answer]: A

## Q8. Plan Approval

Step 4's plan-approval gate, held before any artifact was generated. The plan put to the human was nine
units with the kinds shown below, and the dependency structure derived from the component catalogue.

- Approve Plan
- Revise Plan

[Answer]: Approve Plan

## Consolidated Summary Confirmation

Summary of confirmed answers:

- Unit boundaries follow the layer structure, which is also the feature structure here — the affirmed
  practice says so explicitly and the confirmed build order is strictly bottom-up, so the boundaries
  are largely inherited rather than newly chosen. [Q1]
- Granularity is one unit per layer, corrected upward to nine once the cross-cutting, evaluation and
  packaging units are counted. [Q2, Q7]
- The three cross-cutting components — the run-record store, the model client and the output
  vocabulary — form a single shared-foundations unit. This gives the mandated identical model and
  temperature a single structural home, at the cost of putting that unit beneath almost everything
  else. [Q3]
- The refusal evaluation set becomes its own unit and gets a consumer defined: it emits a scored-result
  artifact that the verification unit reads and the report composer renders **inside the existing
  `VERIFICATION` section**. [Q4, narrowed post-review — see below]
- Packaging is its own unit — the dependency manifest, tool configuration, licence and README — with
  nothing able to precede it. The runner is tagged `library`, not `service`, because nothing here is a
  deployed process. [Q5]
- Every genuine parallel opportunity the dependency graph permits is recorded, together with an
  explicit note of which ones the confirmed bottom-up sequencing declines and why. Recording the
  topology is this stage's job; choosing a path through it is Delivery Planning's. [Q6]
- Nine units, reached by two merges that cost nothing because each merged unit has exactly one
  relationship to the rest of the graph: the warehouse into generation, and the report composer into
  the runner. [Q7]

Two consequences recorded rather than discovered later.

First, closing the evaluation set's missing consumer adds a dependency edge that did not exist before:
the verification unit now depends on the evaluation unit, and the evaluation unit depends on the
harnesses. Verification therefore sits behind the harnesses in the topology, where previously it needed
only the run-record format. That is the price of the fix, and it is the honest price — the alternative
was a unit whose output nobody reads.

Second, the evaluation results have to be rendered somewhere. This was first written as an eighth output
section, on the reading that the refined mockups simply had not specified one. **The advisory review
found that wrong, and the correction was confirmed by the human:** `FR9.2` enumerates the seven sections,
`AC4.1.7` makes those seven headings in order its pass/fail condition, and `interaction-spec.md` types
the section header as one of seven literals. An eighth section would have failed all three rather than
merely lacking a design. The results therefore render **inside the existing `VERIFICATION` section**,
which needs no new heading literal and no amendment to three confirmed artifacts. Only the subsection's
internal layout is unspecified, and that belongs to Functional Design.

Two further decisions were taken after the review and are recorded here because they narrow what was
confirmed above:

- **The scoring run is a separate opt-in, marker-gated command, not part of the one command.** `FR9.3`
  and `AC4.1.2` fix the run header at twenty-three model calls by default; scoring 45 to 55 questions
  through the governed harness would have taken it to roughly 68 to 78 and silently contradicted a
  confirmed criterion.
- **A `SKIPPED` evaluation check does not withhold exit `0`.** Because the scoring run is opt-in, a clean
  clone normally has no scored-result artifact, so that check reports `SKIPPED` on the default path. Read
  literally, `AC3.4.4` grants exit `0` only where *every* check passes, which would make a clean clone
  report "the demo is broken". Exit `0` is withheld only by a `FAIL`. This is an interpretation of
  `AC3.4.4` rather than its text, and the wording correction it implies is recorded as owed to User
  Stories.

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
