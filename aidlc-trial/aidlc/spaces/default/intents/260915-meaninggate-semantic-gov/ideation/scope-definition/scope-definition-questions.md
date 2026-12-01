# Scope Definition & Prioritization — Questions

Context. The approved intent statement
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/intent-capture/intent-statement.md`)
already confirmed the seven-item product boundary and the four deferred exclusions, so the
in-versus-out question is settled and is not re-asked here. The feasibility assessment
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/feasibility/feasibility-assessment.md`)
found the initiative feasible, and the constraint register
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/feasibility/constraint-register.md`)
recorded the boundaries it must respect. Budget and deadline questions were answered during
feasibility (no cost or time cap) and are likewise not re-asked.

What remains for this stage is priority, order, and three boundary edges the seven-item list
does not settle on its own.

## Q1. Are all seven in-scope items must-have, or do some rank lower?

The seven confirmed items are: the seeded generator plus its ground-truth manifest; the
six-rate divergence reproduced through the semantic layer; the semantic layer and its
compiler; the ontology with the validation gate and inference from absence; both harnesses on
the one canonical question; the self-verifier; and the command-line runner. All seven were
confirmed as in scope, but "in scope" and "must-have" are different claims — a must-have is
something whose absence means the demo has failed.

A. All seven are must-have. The demo does not work as a demonstration without any one of
   them, so there is no internal priority to draw.
B. Six are must-have, and the command-line runner is a should-have: the layers and the
   verification are what matter, and if the runner were rough or partly manual the demo would
   still make its case.
C. Five are must-have: the generator, the semantic layer, the ontology with its gate, the
   six-rate proof, and the self-verifier. The two harnesses and the runner are should-have,
   because the thesis is already proven without a model and the harness contrast is the
   topping.
D. A different split — I will describe which items are must-have and which are should-have.
X. Other (please specify)

[Answer]: A

## Q2. What sequencing principle should order the work?

The feasibility assessment established that the layers below the harnesses need no model at
all, and that the one irreducible risk (whether the ungoverned agent actually fails) lives in
the harnesses. That shapes the choice but does not make it.

A. Foundation first: build strictly upward — generator, then warehouse, then semantic layer and
   ontology, then harnesses. Each layer is complete and tested before the next begins.
B. Risk first: attack the ungoverned-divergence uncertainty as early as possible, building the
   thinnest warehouse and harness needed to learn whether divergence appears, before investing
   in the full semantic layer and ontology.
C. Foundation first, with one deliberate exception: build the layers upward, but insert an
   early throwaway probe of the ungoverned harness against a draft schema purely to learn
   whether divergence is likely, without committing to that harness's final form.
D. Value first: build the parts that demonstrate best, in the order that produces something
   showable soonest, accepting rework.
X. Other (please specify)

[Answer]: A

## Q3. Is the README a scope item in its own right?

The seven-item boundary does not name documentation, but the confirmed clone-and-run criterion
requires that installing dependencies and running the demo works from a clean checkout — which
implies something that tells a reader how. The reference documents list a README alongside the
runner in their final build phase.

A. Yes: a README is an eighth in-scope deliverable, and it must carry the pitch, the run
   instructions, and the note that the working name is provisional.
B. Yes, but as part of the command-line runner item rather than as a separate deliverable —
   the runner is not done until someone else can run it.
C. No: documentation is out of scope for this pass and can follow later.
X. Other (please specify)

[Answer]: A

## Q4. Is the evaluation question set in scope?

The reference documents describe an evaluation set of questions including adversarial ones, in
one place sized at around 50 questions. It is not among the seven confirmed in-scope items,
and the demo's central claim rests on a single canonical question rather than on breadth.

A. Out of scope for this pass: the one canonical question carries the demonstration, and a
   50-question evaluation set is a different kind of artifact — deferred alongside the other
   fast-follow work.
B. In scope but minimal: a small handful of questions including at least one adversarial one,
   to show the governed path holds up beyond the single question it was built for.
C. In scope at full size: the evaluation set is part of what makes this credible rather than
   anecdotal.
X. Other (please specify)

[Answer]: C

## Q5. Are the tests a scope item, or part of each item?

Five of the confirmed success criteria are assertions the test suite must make: byte-identical
reruns, the validation gate failing on seeded violations and passing on clean data, a zero
diff against generated truth, identical governed answers across runs, and a non-degenerate
ungoverned distribution. The feasibility assessment flagged that this verification burden is
heavier than a demo of this size would normally carry.

A. Tests are part of each item's definition of done: no layer counts as delivered until its own
   assertions pass. There is no separate testing item to sequence or defer.
B. Tests are their own scope item, sequenced after the layers, so the suite is written once
   against the finished system.
C. Split: each layer carries its own unit-level assertions as part of its definition of done,
   and the cross-cutting self-verification (the zero diff, the reproducibility, the ungoverned
   distribution) is a separate item.
X. Other (please specify)

[Answer]: C

## Q6. What is the smallest thing that would count as a first useful increment?

Useful here means it would tell you something you do not already know, or would be worth
showing to someone.

A. The generator plus its ground-truth manifest, with byte-identical reruns proven. Nothing is
   demonstrable yet, but every later claim depends on this being trustworthy.
B. The generator plus the semantic layer reproducing the six rates through `query_metric`. This
   is the thesis itself, made real in the actual system rather than in a standalone script —
   showable, and it proves the load-bearing claim.
C. The full governed path end to end — generator, semantic layer, ontology, and the governed
   harness answering the canonical question and verifying itself. Less than this does not show
   the contrast that makes the point.
D. Both harnesses running, because the contrast is the demo and anything less is a component.
X. Other (please specify)

[Answer]: D

## Q7. Does the six-rate divergence need to remain visible as its own output?

The six-rate spread is the thesis proof and it is model-free. It currently exists as a
standalone script at the project root. Once the semantic layer can compute the same six rates,
there is a question about whether that comparison stays a first-class, runnable output or
becomes an internal test.

A. Both: it stays a first-class runnable output that anyone can see, and it is also asserted in
   the test suite. It is the strongest evidence the initiative has, so it should be visible
   rather than buried.
B. Test only: once the semantic layer reproduces the rates, the comparison's job is to guard
   against regression, and the demo's visible surface should be the two-harness contrast.
C. Output only: keep it runnable and visible, and do not duplicate it as a test assertion.
X. Other (please specify)

[Answer]: A

## Q8. Follow-up to Q1, Q3, and Q4 — what is the status of the two items just added?

Q1 confirmed that all seven items from the approved boundary are must-have. Q3 and Q4 then
added two items the approved intent statement did not include: a README as its own deliverable,
and the evaluation question set at full size. That is a scope expansion beyond the approved
boundary — legitimate, since you hold the scope decision, but the approved intent statement's
seven-item boundary now needs restating as nine, and the two new items need a priority of their
own rather than inheriting one.

A. Both new items are must-have alongside the original seven. The demo has not shipped without
   a README someone can follow or an evaluation set that shows it holds beyond one question.
B. Both are should-have: real deliverables of this pass, but their absence would not mean the
   demo failed the way a missing generator or validation gate would.
C. Split them: the README is must-have (the clone-and-run criterion depends on it), and the
   evaluation set is should-have (valuable, but the canonical question carries the
   demonstration).
X. Other (please specify)

[Answer]: A

## Consolidated Summary Confirmation

Summary of confirmed answers:

- Priority: all nine in-scope items are must-have — the original seven from the approved
  boundary, plus the README and the full-size evaluation question set added in this stage.
  [Q1, Q8]
- Boundary change: this stage adds two deliverables the approved intent statement did not
  include (a README as its own deliverable, and the evaluation question set at full size), so
  the approved seven-item boundary is restated as nine. [Q3, Q4]
- Sequencing: foundation first, strictly upward — generator, then warehouse, then semantic layer
  and ontology, then the harnesses. Each layer complete and tested before the next begins.
  [Q2]
- Tests: split. Each layer carries its own assertions as part of its definition of done; the
  cross-cutting self-verification (the zero diff against generated truth, reproducibility across
  runs, and the ungoverned distribution) is a separate item. [Q5]
- First useful increment: both harnesses running. The contrast is the demo, and anything short
  of it is a component rather than something worth showing. [Q6]
- Six-rate divergence: stays a first-class runnable output that anyone can see, and is also
  asserted in the test suite. [Q7]
- Accepted consequence, recorded rather than re-asked: nine must-have items, strictly sequenced,
  with nothing before the harnesses treated as showable, places the initiative's one
  irreducible risk (whether the ungoverned agent actually fails) at the end of a fully-ordered
  build. The early-probe mitigation was offered and declined. This pairs with the confirmed
  feasibility handling: discover late, iterate once on schema realism, then report the negative
  result honestly. [Q2, Q6, and Q9 of feasibility]

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
