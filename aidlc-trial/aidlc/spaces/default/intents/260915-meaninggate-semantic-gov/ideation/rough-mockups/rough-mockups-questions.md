# Rough Mockups & Concept Visualization — Questions

Context and how this stage applies. The approved scope document
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/scope-definition/scope-document.md`)
places a web user interface out of scope and deferred. So there is no graphical interface to
wireframe, and this stage runs in its non-graphical mode: system context and interaction flows.

But this initiative is not surfaceless. Two of the nine must-have deliverables are things a
person looks at — the command-line runner and the README — and the runner's terminal output is
what a prospective customer actually sees when they clone and run the demo. Per the approved
intent statement
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/intent-capture/intent-statement.md`),
prospective customers are the primary audience, and the confirmed sequencing in the intent
backlog
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/scope-definition/intent-backlog.md`)
makes the runner the thing everything else is presented through. So the questions below are
about that surface: what the demo looks like when it runs.

Constraint already in force: text diagrams use plain ASCII only, no Unicode box-drawing
characters, since those render inconsistently across terminals.

## Q1. How should the two answers be laid out?

The demo's whole point is a contrast between an ungoverned answer and a governed one. In a
terminal, that contrast can be shown several ways, and the choice affects whether a reader
grasps the point in five seconds or has to work for it.

A. Side-by-side columns: ungoverned on the left, governed on the right, so differences line up
   horizontally and the divergence is visible at a glance. Costs horizontal space and assumes a
   reasonably wide terminal.
B. Sequential sections: the ungoverned answer in full, then the governed answer in full, then an
   explicit comparison block naming the differences. Reads top-to-bottom, works at any width,
   but the reader holds the first answer in their head while reading the second.
C. Sequential sections with a compact comparison table at the top, so the headline divergence
   (the two rates, the two dollar figures, the two root-cause conclusions) is visible
   immediately, and the full answers follow for anyone who wants the detail.
D. Interleaved by claim: each claim the two agents make about the same thing, paired — their
   rates together, their dollar figures together, their conclusions together.
X. Other (please specify)

[Answer]: C

## Q2. Where does the self-verification result appear?

The governed answer is diffed against the generated ground truth and must match exactly. This
is the demo's honesty mechanism, and where it appears changes how much a reader trusts what
they just read.

A. Immediately after the governed answer, before anything else, so the answer and its
   verification are read together and the answer is never seen unverified.
B. As a separate verification report at the end, covering both answers: the governed diff, the
   ungoverned distribution, and the reproducibility check together in one place.
C. Both: a one-line verdict beside the governed answer (verified against known truth, no
   difference), and the full verification detail at the end.
X. Other (please specify)

[Answer]: C

## Q3. How is the ungoverned variance shown in a terminal?

The confirmed criteria require the ungoverned result to be shown as a distribution across at
least twenty runs, never a single selected run. A distribution is easy in a chart and awkward in
text.

A. A text histogram: buckets of answer values with a bar of characters showing how many runs
   landed in each, so the spread is visually obvious.
B. A summary line: the range, the median, and the count of distinct answers, with the full list
   of per-run values available in the verification detail.
C. Both: a text histogram for the shape, plus the summary statistics for precision.
D. A table of every run and its answer, unsummarised, so nothing is hidden by aggregation.
X. Other (please specify)

[Answer]: C

## Q4. How are the governed answer's citations presented?

Every governed claim must resolve to a metric version, a graph path, a policy citation, and a
lineage identifier. That is a lot of provenance for a terminal, and it competes with the answer
itself for attention.

A. Inline markers in the prose with a numbered reference block below it, the way a footnoted
   document works — the answer reads cleanly, and the provenance is one glance away.
B. A provenance block after the answer listing each claim with its supporting metric, path, and
   citation — clear separation, but the reader must map claims to entries themselves.
C. Inline and complete: each claim carries its metric version and citation directly in the
   sentence, so nothing needs cross-referencing even though the prose is denser.
X. Other (please specify)

[Answer]: A

## Q5. What does the reader see while the demo is working?

At least twenty ungoverned runs against a model means the demo will not return instantly. A
terminal that prints nothing for a long stretch looks broken.

A. Per-stage progress lines as each phase completes: generating the world, building the
   warehouse, validating the ontology, running the governed agent, running the ungoverned agent
   run 3 of 20, and so on.
B. A progress counter for the ungoverned runs specifically, since that is the only slow part,
   and silence elsewhere.
C. Per-stage progress lines plus an up-front estimate of how long the whole run will take and
   how many model calls it will make, so nobody is surprised by either the wait or the cost.
X. Other (please specify)

[Answer]: C

## Q6. How should the demo behave when it detects its own failure?

The confirmed criteria mean the demo can fail honestly in ways that matter: the governed diff
could be non-zero, the validation gate could pass data it should have rejected, or repeated
governed runs could disagree. A demo that fails quietly is worse than one that fails loudly.

A. Fail loudly and stop: print what failed, what was expected, what was observed, and exit with
   a non-zero status. A broken demo should not present output as though it worked.
B. Fail loudly and continue: mark the failed check clearly in the verification report but still
   show the full contrast, so a reader can see both the demo and its defect.
C. Both behaviours, selectable: stop by default, with a flag to continue past failures for
   anyone debugging.
X. Other (please specify)

[Answer]: B

## Q7. What should someone see if they run the demo with no model access configured?

The confirmed provider routing is AWS Bedrock via the machine's default credentials. A reader
who clones the repository may well not have that. The layers below the harnesses need no model
at all, and the thesis proof is model-free.

A. Detect the missing access up front and offer the model-free path: run the generator, the
   semantic layer, the six-rate divergence, and the validation gate, then explain plainly that
   the two-harness contrast needs model access and how to configure it. The reader still sees
   the thesis proven.
B. Fail immediately with a clear message about what to configure. The demo is the contrast, so a
   partial run misrepresents it.
C. Offer the model-free path only when explicitly asked for by a flag; without the flag, fail
   with a message that mentions the flag.
X. Other (please specify)

[Answer]: C

## Q8. Follow-up to Q7 — the clone-and-run criterion and the default failure

Q7 chose to offer the model-free path only behind an explicit flag, so a plain run with no model
access fails with a message naming that flag. That collides with a confirmed criterion.

The approved intent statement's clone-and-run criterion, recorded as constraint LC-2 in the
constraint register
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/feasibility/constraint-register.md`),
requires that installing dependencies and then running the demo *works* from a clean clone. A
prospective customer — the confirmed primary audience — who clones the repository without AWS
Bedrock credentials would, under Q7's answer, get a failure rather than a working demo. Both
positions are defensible, so this needs your ruling rather than an assumption.

A. Keep the flag as the only model-free route, and narrow what clone-and-run means: it promises
   that installation and invocation work correctly given the documented prerequisites, and model
   access is one of those prerequisites, stated plainly in the README. A reader without
   credentials gets an accurate, actionable failure rather than a partial demo they might mistake
   for the whole thing.
B. Keep the flag, and also make the failure message run nothing but print exactly what the
   model-free path would show them and how to invoke it, so the failure is maximally useful
   without silently doing partial work.
C. Change the default: without model access, automatically run the model-free path and say
   clearly that the two-harness contrast was skipped and why. Clone-and-run then holds for
   everyone, and nobody has to discover a flag to see the thesis proven.
D. Keep the flag as the default behaviour, but treat the model-free path as the documented first
   step in the README, so a reader is told to run that first anyway and never meets the failure
   by surprise.
X. Other (please specify)

[Answer]: D

## Consolidated Summary Confirmation

Summary of confirmed answers. This stage runs in its non-graphical mode, since the web interface
is out of scope; the design work is the runner's terminal output, which is what a prospective
customer sees.

- Layout: sequential sections with a compact comparison table at the top carrying the headline
  divergence (the two rates, the two dollar figures, the two root-cause conclusions), with the
  full answers below. [Q1]
- Verification: a one-line verdict beside the governed answer, plus the full verification detail
  at the end. [Q2]
- Ungoverned variance: a text histogram for the shape plus summary statistics for precision.
  [Q3]
- Citations: footnote style — inline markers in the prose with a numbered reference block below.
  [Q4]
- Progress: per-stage progress lines, plus an up-front estimate of total runtime and model-call
  count. [Q5]
- On self-detected failure: fail loudly and continue — mark the failed check clearly in the
  verification report but still show the full contrast, so a reader sees both the demo and its
  defect. [Q6]
- Without model access: the model-free path is available behind an explicit flag, and a plain run
  without credentials fails with a message naming it. [Q7]
- Clone-and-run reconciliation: the model-free path becomes the README's documented first step,
  so a reader runs it before ever meeting the failure. Clone-and-run is satisfied by the
  documented route rather than by the bare default invocation. [Q8]
- Text diagrams use plain ASCII only, no Unicode box-drawing characters.

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
