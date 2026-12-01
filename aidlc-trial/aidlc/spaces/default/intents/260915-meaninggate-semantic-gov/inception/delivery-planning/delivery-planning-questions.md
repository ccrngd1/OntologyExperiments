# Delivery Planning — Questions

This stage chooses the **build order**: the sequence of Bolts, where a Bolt is one build pass over a piece
of the work that ends in something that runs. Units Generation produced the dependency topology — what can
depend on what. It deliberately did not choose a path through it, because which path is best is an economic
judgement rather than something the graph can answer.

## What is already settled, and therefore not asked

- **No walking skeleton** — no thin end-to-end slice ahead of the real work. The affirmed practice records
  that an early slice through the riskiest end was offered and declined, and that the first increment is the
  seeded generator with its ground-truth manifest, run as an ordinary gated increment.
- **Strictly bottom-up** — the confirmed scope document sequences the layers bottom-up and treats nothing
  before the two harnesses as showable.
- **Serial, not parallel** — the topology permits `foundations` and `synthetic-data` to proceed at the same
  time, but there is one operator (`OC-3`), so there is nobody to parallelise onto. Recorded as a forgone
  opportunity rather than pretended away.
- **No formal scoring model.** A WSJF-style ranking — value and urgency divided by size — earns its keep
  when many independent items compete for a scarce team. Here the dependency chain fixes eight of nine
  positions and one person does all of it, so a score would decorate a decision the graph has already made.
- **Staffing: one session, one unit at a time.** Team ownership requires more than one team; there is one
  operator, so every Bolt is executed here with the human approving as we go.

## The one ordering constraint the topology does not express

`FR12.2` requires the reference implementation's output to be pinned by digest **before the file is modified
in any way**, and `AC9.5.1` states the same thing as history: the pin's commit must be an ancestor of every
commit that touches it. That pin lives in `verification` (U8), which sits at depth 6 of 8.

So a purely topological reading would schedule the pin seventh, long after `packaging` (U1) has had to
configure `ruff` and `mypy` around a file it must not touch. The pin depends on nothing, needs no other unit,
and lifts a constraint on U1's tooling. This is not an optimisation — it is a confirmed criterion that the
unit-level graph is too coarse to show, and Q1 below is partly about where it goes.

## Questions

## Q1. How are nine units grouped into Bolts?

The chain is `packaging` → {`foundations`, `synthetic-data`} → `ontology` → `semantic-layer` → `harnesses` →
`refusal-evaluation` → `verification` → `runner`, eight depths with one fork.

A. **Nine Bolts, one per unit, except that the reference-spike pin is split out of `verification` and
   joins `packaging` in Bolt 1.** Ten Bolts in total. Each Bolt is one unit's definition of done, which
   matches the affirmed practice that a layer is not delivered until its own assertions pass — and the pin
   lands where `FR12.2` requires rather than where the graph would put it.
B. Nine Bolts, one per unit, with the pin left inside `verification` where the graph puts it and the freeze
   on the reference file held for the whole build instead.
C. Five larger Bolts, bundling by affinity: `packaging`+`foundations`, `synthetic-data`, `ontology`+
   `semantic-layer`, `harnesses`+`refusal-evaluation`, `verification`+`runner`. Fewer approval gates; each
   Bolt's "done" covers more ground and says less.
D. Uneven — small Bolts where the work is uncertain (the warehouse's realistic ambiguity, the ungoverned
   harness) and larger ones where it is mechanical.
X. Other (please specify)

[Answer]: A

## Q2. When do the corrections owed to upstream artifacts land?

Ten corrections have accumulated, each with a named owner. Some are wording amendments; two are gaps that
change what gets built — the model-free path being unrepresentable in three contracts, and `TC-5`'s text
contemplating two sources of divergence where three were measured.

A. **Front-loaded: a correction pass as Bolt 1's companion**, before any unit is designed, so Functional
   Design and NFR Requirements read corrected inputs rather than inheriting a queue. Costs a pass up front;
   nothing downstream is designed against text known to be wrong.
B. Each correction lands in the stage that owns it, as that stage runs. Most orderly on paper, and it means
   Functional Design designs `C6`, `C15` and `C16` while their model-free contradiction is still live.
C. Only the two behaviour-changing gaps are front-loaded; the eight wording amendments land with their
   owning stages.
X. Other (please specify)

[Answer]: A

## Q3. Does Construction design-and-build one unit at a time, or run each design stage across all units?

Construction has five per-unit stages: functional design, non-functional requirements, non-functional
design, infrastructure design, and code generation. They can iterate two ways.

A. **One unit at a time** — design and build `packaging` completely, then `foundations` completely, and so
   on. First working code lands after one unit's design rather than after every unit's. This matches the
   affirmed testing practice exactly: "for each layer in the confirmed build order we implement the layer
   and then write and run its own assertions before the next layer begins." Per-stage approval gates still
   fire, but late and in a cascade at the end of each unit's block.
B. Each design stage across every unit, then the next stage, with code generation last. The framework
   default. It allows the autonomous parallel build, which one operator cannot use anyway, and it means no
   code exists until all nine units are fully designed.
X. Other (please specify)

[Answer]: A

## Q4. What worries you most about this build, so it can be tackled early?

Not a formality — the answer changes Bolt order within the freedom the graph allows, and it goes into the
sequencing rationale.

A. **The ungoverned harness failing to fail.** `VC-7` requires its confusion to come from realistically
   ambiguous naming rather than a rigged schema, `OQ1` records that no source for real payor naming exists
   in this workspace, and a well-behaved ungoverned agent yields an honest negative result — a demo with no
   contrast. This is the one risk that can make the whole artifact pointless while every test passes.
B. **The governed answer being wrong.** `VC-1`'s zero diff against the manifest is the correctness claim;
   if the semantic layer and the generator disagree, the demo shows governance producing a wrong answer
   confidently.
C. **Determinism breaking.** `TC-7` and `VC-2` require byte-identical reruns and a stable governed answer,
   and the engine has already been measured producing unstable row order.
D. **Clone-and-run failing on someone else's machine.** `LC-2` is a confirmed success criterion and the
   thing a prospective customer actually exercises first.
X. Other (please specify)

[Answer]: A

## Consolidated Summary Confirmation

Summary of confirmed answers:

- **Ten Bolts**, where a Bolt is one build pass over a piece of the work that ends in something that runs.
  Nine of them are one unit each; the tenth exists because the reference-spike pin is carved out of the
  `verification` unit and scheduled second. `FR12.2` requires the pin in place before the reference file is
  modified in any way, and `AC9.5.1` states the same as history, so the pin cannot wait for depth 6 of the
  dependency chain. It follows `packaging` rather than preceding it, because its own verification is a
  *test* and `pytest` does not exist until `packaging` lands. [Q1]
- **All ten owed corrections are front-loaded**, as Bolt 1's companion, before any unit is designed. Two of
  them change what gets built rather than how it reads, so Functional Design and NFR Requirements read
  corrected inputs instead of inheriting a queue. [Q2]
- **Construction designs and builds one unit at a time**, rather than running each design stage across all
  nine units. This matches the affirmed testing practice verbatim, and the first working code arrives after
  one unit's design rather than after all nine. Per-stage approval gates still fire, in a cascade at the end
  of each unit's block. [Q3]
- **The top risk is the ungoverned agent failing to fail.** `VC-7` requires its confusion to come from
  realistically ambiguous naming rather than a rigged schema, and `OQ1` records that no source for real
  payor naming exists in this workspace. [Q4]

Recorded rather than asked, because earlier decisions already settled them: no walking skeleton; strictly
bottom-up sequencing; serial execution, since one operator means there is nobody to parallelise onto; no
WSJF-style scoring model, because the dependency chain fixes eight of nine positions and a score would
decorate a decision the graph has already made; and one-session staffing with the human approving as we go.

Two consequences worth stating before the plan is written.

**The top risk is observable at the latest possible point.** Whether the ungoverned agent is genuinely
confused cannot be seen until the harnesses exist, which is Bolt 7 of 10. That is a real tension with
risk-first sequencing and the dependency chain does not allow it to be resolved by reordering — the harness
needs the warehouse, the semantic layer and the ontology beneath it. What sequencing *can* do is pull the
mitigations forward: the column register and its ambiguity classification are built in Bolt 4, and
`AC6.1.3`'s human sign-off on that register can happen there rather than being deferred, so the naming is
judged before four more units are built on top of it.

**That risk is already structurally accommodated, which is different from being mitigated.** `VC-5` and
`FR8.6` make the ungoverned result a measurement reported as a finding rather than a check that passes, and
the exit-status register has a dedicated status 2 for "the thesis was not demonstrated". So a well-behaved
ungoverned agent produces an honest negative result rather than a red build. The project cannot be
embarrassed by this outcome; it can only be disappointed by it.

Does this all look correct before I generate the artifacts?

- Looks correct
- Request changes

[Answer]: Looks correct
