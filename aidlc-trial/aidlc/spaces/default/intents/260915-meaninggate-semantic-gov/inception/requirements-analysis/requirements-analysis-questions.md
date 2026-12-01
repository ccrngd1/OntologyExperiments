# Requirements Analysis — Questions

Context. The request is to build MeaningGate per two onboarded reference documents: a
semantic-layer and ontology demo proving governed versus ungoverned agent behaviour on the same
model and warehouse. Assessed as a **standard-complexity, multi-component new build** — the scope
is nine must-have items across four data layers and two agent harnesses, the domain is
well-understood, and the load-bearing claim is already proven three times over.

What is already settled and is therefore **not** re-asked: the problem, the audience, five success
criteria, the nine-item boundary and four exclusions, twenty-five constraints, the sequencing, the
terminal output design, and the five affirmed practice areas.

What remains are eight questions that requirements cannot be written honestly without. Four are
findings carried forward from earlier stages that named this stage as their home; four surfaced
during practices discovery.

## Q1. Must the plain demo command work without model access?

This is the Major finding from the concept-sketch review, carried forward. The clone-and-run
constraint says installing dependencies and running the demo works from a clean clone. But you
chose to put the model-free path behind an explicit flag, so a plain run without AWS Bedrock
credentials fails, and the reconciliation was to make the flag the README's documented first step.

The affirmed practices resolved the neighbouring question — the everyday *test* run needs no model
access, no credentials, and no spend. This question is about the *demo* command itself. A
prospective customer is the confirmed primary audience and is unlikely to have Bedrock configured.

A. Record the constraint as narrowed: clone-and-run means installation and invocation work
   correctly given the documented prerequisites, and model access is one of them. The bare command
   failing informatively is correct behaviour, and requirements say so explicitly rather than
   leaving the constraint to be re-derived as bare-invocation-must-succeed.
B. Require the bare command to work: with no credentials it automatically runs the model-free path
   and states plainly that the two-harness contrast was skipped and why. This reverses the earlier
   flag-only decision.
C. Split the requirement: the bare command runs the model-free path and prints how to enable the
   full contrast; a flag opts into the full run. Clone-and-run then holds unconditionally and no
   reader meets a failure.
X. Other (please specify)

[Answer]: A

## Q2. How is the six-rate divergence invoked?

Carried forward from the concept-sketch review and the scope document, both of which left it open.
The six-rate spread is your strongest evidence and is model-free. It currently exists as a
standalone script at the repository root. You confirmed it stays a visible runnable output and is
also asserted in tests, but not how someone reaches it.

This shapes the runner's interface and whether the six-rate proto-Unit is a component of the
runner or a separately invocable command.

A. A subcommand of the one runner: the runner is the single entry point for everything, and the
   six-rate output is one of the things it can produce.
B. Its own command alongside the runner, so it can be shown on its own without invoking anything
   model-related — which matters because it is the part that needs no credentials.
C. Both: a dedicated command, and also included in the full run's output.
X. Other (please specify)

[Answer]: C

## Q3. What is the evaluation set, concretely?

You confirmed it in scope at full size, and the reference documents mention roughly fifty
questions including adversarial ones. But "full size" was context in that question rather than a
number you set, and nothing defines what makes a question adversarial here. Requirements need
both to be testable.

Note the hard part: only the canonical question has known ground truth, because the generator
computes truth for it. Questions without ground truth cannot be scored for correctness.

A. Around fifty questions, scored on whether the governed path refuses to answer beyond its
   evidence rather than on correctness — adversarial means a question that invites an unsupported
   claim, a metric that does not exist, or a causal conclusion the graph cannot support.
B. A smaller set of ten to fifteen, same scoring basis, sized to what can be written carefully
   rather than to a round number.
C. Around fifty, and extend the generator to compute ground truth for all of them so correctness
   is scorable throughout. This is materially more generator work.
D. Around fifty, correctness-scored only for the canonical question and refusal-scored for the
   rest, with the split recorded explicitly per question.
X. Other (please specify)

[Answer]: A

## Q4. How many governed runs does the default invocation make?

Carried forward as a review finding. The concept sketch showed an up-front estimate of
twenty-one model calls, one governed plus twenty ungoverned. But you also confirmed that the
governed answer must be asserted identical across repeated runs — which needs more than one
governed run to check. If the estimate says twenty-one and the run makes more, the up-front
honesty the estimate exists to provide is undermined.

A. Three governed runs in the default invocation, so reproducibility is verified in the same run
   that demonstrates it, and the estimate says so.
B. One governed run by default; reproducibility is verified in the test suite instead, and the
   estimate stays honest at twenty-one.
C. Two governed runs — the minimum that can demonstrate identity — with the estimate stating it.
X. Other (please specify)

[Answer]: A

## Q5. Where do the deliberately invalid validation fixtures come from?

This surfaced during practices discovery and it is a genuine conflict. The validation gate must be
proven to reject three specific violation shapes: a denied line with no reason code, patient
responsibility typed as a denial, and a service date outside the coverage span. Something has to
produce that invalid data.

But synthetic-data-only is a hard constraint and the generator is the only permitted source of
data. Hand-writing a small invalid fixture file would be data that did not come from the
generator.

A. Add a violation-injection mode to the generator: it can emit a deliberately invalid world on
   request. Keeps the data rule absolute, and adds layer-one work whose only consumer is a
   layer-four test.
B. Treat hand-written invalid fixtures as test scaffolding rather than data, and record that
   reading of the constraint explicitly so it is a decision rather than a quiet exception.
C. Derive fixtures from valid generated output by a documented mutation step, so the data still
   originates from the generator and the mutation is auditable.
X. Other (please specify)

[Answer]: A

## Q6. What counts as a non-degenerate ungoverned distribution?

Also from practices discovery. The ungoverned result must be shown as a distribution across at
least twenty runs, and the practices record that non-degeneracy is reported as a finding rather
than triaged as a defect. But no threshold defines it.

The timing matters more than the number: a threshold chosen after the runs are observed is a
threshold chosen to fit the answer.

A. Set it now, before any run: at least a stated minimum number of distinct answers and a stated
   minimum spread, both written into requirements so the finding is measured against a
   pre-registered bar.
B. Report the distribution's shape with no threshold at all — distinct-answer count, range, and
   median — and let a reader judge. Nothing to game because nothing is being passed or failed.
C. Set it now, but as a reported band rather than a pass mark: state what was expected, report
   what happened, and let the two be compared.
X. Other (please specify)

[Answer]: C

## Q7. Is the existing spike a frozen oracle or a second live implementation?

The tolerance you set for the six-rate reproduction is plus or minus two percentage points. The
developer reviewer pointed out that this only makes sense if the new generator produces a
*different* world than the spike's — two deterministic implementations over identical data should
agree exactly, not within two points.

Which reading is right determines whether the pinned-output check on the spike is a permanent
guard or a temporary migration aid, and whether that file is product code or reference material.

A. Frozen oracle: the spike stays as reference material with its output pinned permanently, the
   new generator produces its own world, and the two-point tolerance covers the difference between
   two different generated worlds.
B. The new generator reproduces the spike's exact world, the six rates must match exactly rather
   than within a tolerance, and the pin is a migration aid retired once the semantic layer
   reproduces it.
C. Frozen oracle as in A, and additionally the spike is absorbed into the package as the reference
   implementation the tests compare against.
X. Other (please specify)

[Answer]: C

## Q8. Which licence?

The reference documents propose Apache-2.0 and name MIT as an acceptable alternative. You
confirmed the licence lands before the repository is shared, and it is now a mandated rule — but
the choice itself is unresolved and no licence file exists.

A. Apache-2.0, as the reference documents propose: an explicit patent grant, and the more common
   choice for something intended to be adopted and reused.
B. MIT: shorter, more permissive, no patent clause.
C. Not yet decided — record it as an open question blocking external sharing.
X. Other (please specify)

[Answer]: A

## Consolidated Summary Confirmation

Summary of confirmed answers:

- Clone-and-run is recorded as narrowed: installation and invocation work correctly given the
  documented prerequisites, and model access is one of them. The bare command failing
  informatively is correct behaviour, and requirements state this explicitly rather than leaving
  the constraint to be re-derived as bare-invocation-must-succeed. This is consistent with the
  affirmed rule, which names the *documented* run command rather than the bare one. [Q1]
- The six-rate divergence gets both a dedicated command and inclusion in the full run's output.
  [Q2]
- The evaluation set is around fifty questions, scored on whether the governed path refuses to
  answer beyond its evidence rather than on correctness. Adversarial means a question that invites
  an unsupported claim, a metric that does not exist, or a causal conclusion the graph cannot
  support. [Q3]
- The default invocation makes three governed runs, so reproducibility is verified in the same run
  that demonstrates it, and the up-front estimate states it — twenty-three model calls, not
  twenty-one. [Q4]
- The deliberately invalid validation fixtures come from a violation-injection mode in the
  generator, keeping the synthetic-data-only rule absolute. This adds layer-one work whose only
  consumer is a layer-four test. [Q5]
- Non-degeneracy of the ungoverned distribution is stated now as an expected band rather than a
  pass mark: requirements record what was expected, the run reports what happened, and the two are
  compared. Nothing passes or fails on it. [Q6]
- The existing spike is a frozen oracle, absorbed: its output is pinned permanently, the new
  generator produces its own world, and the spike moves into the package as the reference
  implementation the tests compare against. The plus-or-minus-two-point tolerance covers the
  difference between two different generated worlds. [Q7]
- The licence is Apache-2.0. [Q8]

Does this all look correct before I generate the requirements artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
