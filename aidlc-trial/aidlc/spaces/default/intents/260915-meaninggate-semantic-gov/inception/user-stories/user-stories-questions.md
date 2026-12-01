# User Stories — Plan and Questions

## The plan

**Story format.** Standard form — "As a [persona], I want [goal], so that [benefit]" — with
acceptance criteria in Given/When/Then, as the inception rules require. Each story gets a stable
`US{group}.{seq}` identifier and each criterion an `AC{group}.{seq}.{n}`. Those identifiers are
permanent traceability keys.

**INVEST.** Every story checked against Independent, Negotiable, Valuable, Estimable, Small,
Testable. The one criterion that will strain here is Independent: the confirmed build order is
strictly bottom-up, so stories in higher layers genuinely cannot be delivered before lower ones.
Where a story is not independent, the plan records the dependency rather than pretending otherwise.

**Prioritisation.** MoSCoW per story. Note that all nine scope items are already confirmed
must-have, so priority will be uniform at the story level too unless a story turns out to cover
something beyond the confirmed boundary — in which case that is a scope question, not a priority
one. The formal minimum-viable boundary is decided at Delivery Planning; these priorities inform it.

**Traceability.** A `traceability.json` enumerating all 93 requirement identifiers — 12 group,
66 leaf, 15 non-functional — each mapped to the stories covering it, or marked deferred to a named
downstream stage, or marked not-applicable with a justification.

**The mob.** After I draft, three specialists review independently and blind to each other: the
designer on experience and persona fidelity, the developer on implementability and sizing, the
quality engineer on whether the acceptance criteria are actually testable. I integrate their work,
and any disagreement between them that is a judgement call rather than a matter of fact comes to
you mid-stage rather than being settled quietly.

## Questions

## Q1. Who are the personas?

The intent statement records one audience — prospective customers — and you as builder and sole
stakeholder. Stories need someone to be "as a". The risk in the other direction is inventing
personas nobody asked for.

A. One persona: the prospective customer who clones and runs the demo. Everything the system does
   is ultimately for them, and a single honest persona beats several invented ones.
B. Two: the prospective customer, and you as the builder — because several confirmed requirements
   exist for the builder's benefit rather than the reader's (determinism so the manifest can be
   trusted, the pinned reference output, the test suite).
C. Three: the prospective customer, the builder, and a future maintainer who did not write this and
   needs the definitions to be legible.
D. Two, but the second is a sceptical evaluator rather than the builder — someone whose goal is
   specifically to disbelieve the claim and try to break it, since that is who the demo has to
   survive.
X. Other (please specify)

[Answer]: D

## Q2. How should the stories be grouped?

This decides the shape of the whole set and how it maps onto the build.

A. By layer, matching the confirmed build order and the affirmed file organisation: generation,
   warehouse, semantic layer, ontology and graph, harnesses, verification, presentation. Stories
   line up one-to-one with the order they will be built and with the package tree.
B. By what the reader experiences: seeing the thesis proven without a model, seeing two agents
   diverge, seeing the correct answer verify itself, being able to reproduce it. Groups follow the
   demonstration rather than the architecture.
C. By domain area: denial-rate semantics, authorisation and policy, provider hierarchy, remittance
   coding. Groups follow the payor domain the demo models.
D. Both A and B: layer groups for the build-facing stories, experience groups for the reader-facing
   ones, since the two kinds of story genuinely differ.
X. Other (please specify)

[Answer]: D

## Q3. How granular should the stories be?

There are 66 leaf requirements. The choice trades navigability against fidelity.

A. Around 20 to 25 stories: roughly two per requirement group, each covering a coherent
   deliverable. Fine enough to be independently testable, coarse enough to read in one sitting.
B. Around 12 stories, one per requirement group. Shortest set, but some would bundle work that is
   plainly separable — the validation gate and graph traversal, for instance.
C. Around 40 or more, close to one per leaf requirement. Highest fidelity, but many stories would
   restate a single requirement with no added information, and the set stops being readable.
D. Deliberately uneven: fine-grained where the domain logic is intricate (the metric definitions,
   inference from absence, the self-verification behaviours) and coarse where the work is
   mechanical (flattening a table, writing a README).
X. Other (please specify)

[Answer]: D

## Q4. How should the non-functional requirements be handled?

Fifteen NFRs — determinism, reproducibility, tolerances, sample size, interpreter floor, data
confidentiality. Forcing them into story form tends to produce dishonest stories.

A. As acceptance criteria on the stories they constrain, not as stories of their own. Determinism
   becomes a criterion on the generator story; the interpreter floor becomes a criterion on setup.
   In the traceability file they are marked covered by those stories.
B. As their own small group of stories, so each has a visible home and none is lost among criteria.
C. Deferred to the dedicated non-functional-requirements stage later in the workflow, and marked
   deferred in the traceability file rather than covered here.
D. Split: the ones that are observable behaviour (a reproducible answer, a distribution reported
   against expectation) become criteria on stories; the ones that are environmental (interpreter
   floor, dependency pinning, no real data in the repository) are deferred to the later stage.
X. Other (please specify)

[Answer]: D

## Q5. Should the six metric definitions be one story or six?

The six denial-rate definitions differ only in their eligibility rules, and those differences are
the whole point of the demonstration — the same data yielding a 3.4-times spread.

A. One story for the semantic layer's ability to compute a named metric from a definition, with
   the six definitions as six acceptance criteria carrying their worked expected values.
B. Six stories, one per definition, each with its own criteria — because each definition's
   eligibility rules are the substance, and bundling them hides exactly what the demo exists to
   expose.
C. Two stories: one for the compiler machinery, one for the six definitions as data, with the
   definitions' differences as criteria on the second.
X. Other (please specify)

[Answer]: A

## Q6. Do the build-facing behaviours get stories at all?

Some confirmed requirements have no user in any ordinary sense: the manifest must be produced
independently of the semantic layer; free-form query construction must be structurally unreachable
from governed modules; no test may depend on being first to draw from a random stream. These are
real, confirmed, and load-bearing — and no persona wants them.

A. Yes, as stories from the builder's or maintainer's perspective, since a story is the unit this
   workflow tracks and an untracked requirement is one nobody is accountable for.
B. No — they stay as requirements and appear in the traceability file as covered by the stories
   whose implementation they constrain, rather than being restated as stories.
C. Yes, but grouped separately and labelled plainly as structural constraints rather than user
   stories, so nobody mistakes them for something a person asked for.
X. Other (please specify)

[Answer]: C

## Consolidated Summary Confirmation

Summary of confirmed answers:

- Two personas: the prospective customer who clones and runs the demo, and a sceptical evaluator
  whose goal is to disbelieve the claim and try to break it. [Q1]
- Grouping is dual: layer groups for the build-facing stories, matching the confirmed build order
  and file organisation, and experience groups for the reader-facing ones. [Q2]
- Granularity is deliberately uneven: fine-grained where the domain logic is intricate (the metric
  definitions, inference from absence, the self-verification behaviours) and coarse where the work
  is mechanical (flattening a table, writing a README). [Q3]
- The fifteen non-functional requirements split by kind: those that are observable behaviour become
  acceptance criteria on the stories they constrain; those that are environmental (interpreter
  floor, dependency pinning, no real data in the repository) are deferred to the dedicated
  non-functional-requirements stage and marked deferred in the traceability file. [Q4]
- The six metric definitions are one story about computing a named metric from a definition, with
  the six definitions as six acceptance criteria carrying their worked expected values. [Q5]
- Build-facing structural behaviours do get stories, grouped separately and labelled plainly as
  structural constraints rather than user stories, so nobody mistakes them for something a person
  asked for. [Q6]

Additions since this summary was first written, from the three judgement calls Q7 to Q9 below and
the integration they drove:

- Governed reproducibility asserts the **claim set** (metric values, versions, graph paths, policy
  citations, lineage identifiers) identical across runs, and **reports** prose identity as an
  observation carrying no verdict. This preserves identical temperature on both harnesses and the
  expected ungoverned variance, and reworks NFR2's "character for character" wording. [Q7]
- The six-rate tolerance narrows to **plus or minus 1 percentage point**, and an exact check is
  added: the ground-truth manifest carries each definition's numerator and denominator from the same
  generative pass, and the semantic layer must reproduce those exactly. [Q8]
- Three exit statuses: 0 all good, 1 the demo is broken, 2 the thesis was not demonstrated. [Q9]
- The two stories that wore a persona while being structural constraints have moved into the
  structural-constraints group, with their identifier changes stated.
- Every previously empty traceability row now has a real criterion behind it rather than a
  downgraded status.
- Final shape: 28 items (21 stories, 7 structural constraints) carrying 144 acceptance criteria, all
  93 requirement identifiers traced.

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct

Mid-stage judgement calls from the mob follow, as questions Q7 through Q9.

Three questions the three independent reviews raised that cannot be settled by integration, because
each would change a confirmed decision. Per the stage's triage rule these come to you mid-stage
rather than being resolved quietly.

## Q7. Reproducibility of the governed answer: prose, or claims?

Raised independently by the developer and the quality engineer, which is why it leads.

Three confirmed things cannot hold together. `NFR2` requires the governed answer identical across
repeated runs, character for character. `TC-5` requires both harnesses to use the identical model
*and temperature*. `NFR7` expects the ungoverned side to vary across at least twenty runs. A
temperature low enough to make model-written prose byte-identical collapses the ungoverned
variance; a temperature high enough to produce that variance makes the identity assertion flaky for
reasons that have nothing to do with governance. Note what *is* genuinely deterministic: the
compiled queries, the metric values, the graph paths and the citations — the governed path's actual
machinery. It is only the model's sentence-by-sentence wording that is not.

A. Narrow the identity claim to the governed **claim set** — the metric values, versions, graph
   paths, citations and lineage identifiers must be identical across runs; the prose wording need
   not be. This is what compiled queries actually make reproducible, and it keeps `TC-5` and `NFR7`
   intact. It reworks `NFR2`'s wording, so the criterion claims slightly less than it does today.
B. Keep character-for-character prose identity and accept the consequence: run the governed harness
   at temperature zero and the ungoverned harness at the same temperature, then discover empirically
   whether the ungoverned side still varies. If it does not, the demo has no contrast to show.
C. Keep character-for-character prose identity and drop the identical-temperature requirement,
   letting the governed side run colder than the ungoverned one. This makes the divergence partly
   attributable to temperature rather than purely to semantics, which is the thing `TC-5` exists to
   prevent.
D. Assert both: the claim set must be identical (a hard check) and the prose identity is reported as
   an observation rather than asserted, so a wording difference is visible without failing the run.
X. Other (please specify)

[Answer]: D (delegated to conductor judgement: assert the governed claim set identical across runs, report prose identity as an observation; keeps TC-5 and NFR7 intact, reworks NFR2's wording)

## Q8. The six-rate tolerance, now that the arithmetic is known

The confirmed tolerance is plus or minus 2 percentage points per rate. Measured facts that were not
available when it was set: the six committed rates are 25.7, 22.8, 20.3, 15.8, 12.8 and 7.6 per
cent, so adjacent gaps are 2.9, 2.5, 4.5, 3.0 and 5.2 points. A band of plus or minus 2 points is 4
points wide, so it **overlaps for three adjacent pairs**. The developer separately measured that a
lazy-evaluation reorder of the reference implementation shifts every rate by 1.3 to 2.2 points, and
five of those six shifts land inside the tolerance while the descending ordering still holds.

So the tolerance as set cannot distinguish a correct implementation from one with a real defect.

A. Keep the generated world deliberately different from the reference world, and add a second,
   exact check: extend the ground-truth manifest to carry each definition's numerator and
   denominator, computed in the same generative pass, and assert the semantic layer reproduces those
   exactly. The plus-or-minus-2-point band survives only as a weaker claim that the generated world
   has the reference world's shape.
B. Make the new generator reproduce the reference world exactly for the claim-and-line slice, and
   set the tolerance to zero. Two deterministic implementations over identical data should agree
   exactly; the affirmed per-entity-seeding practice makes this reachable.
C. Narrow the band to plus or minus 1 percentage point, which no longer overlaps any adjacent pair,
   and keep everything else as confirmed.
D. Keep plus or minus 2 points and accept that it cannot detect a defect of that size, relying on
   the pinned reference digest to catch drift instead.
X. Other (please specify)

[Answer]: C (narrow the band to plus or minus 1 percentage point; conductor additionally adopts the exact numerator/denominator manifest check, because plus or minus 1 still admits the low end of the measured 1.3-2.2pp reorder shift)

## Q9. When the thesis does not hold, is that a failure?

The designer proposed a story for the case the feasibility assessment identified as the initiative's
defining risk: the ungoverned agent answers correctly and no divergence appears. The confirmed
handling is to iterate once on the schema's realism and then report the negative result honestly.
But the drafted criteria say a run whose checks fail exits non-zero, and it is not obvious which
kind of thing an absent divergence is.

A. Exit zero. An honest negative result is the demo working correctly — it verified its own claim
   and the claim did not hold. Only a broken check (a non-zero diff, a gate that misses a violation,
   governed answers disagreeing) exits non-zero.
B. Exit non-zero. The demo's purpose is to show a contrast, and a run that shows none has failed at
   its purpose regardless of how honestly it says so.
C. A distinct third exit status, so a script can tell "demo broken" from "thesis not demonstrated"
   from "all good" without parsing output.
X. Other (please specify)

[Answer]: C (delegated to conductor judgement after the collision was surfaced: a distinct third exit status — 0 all good, 1 demo broken, 2 thesis not demonstrated; honours FR8.6 and the affirmed no-red-build practice while keeping the outcome visible and scriptable)
