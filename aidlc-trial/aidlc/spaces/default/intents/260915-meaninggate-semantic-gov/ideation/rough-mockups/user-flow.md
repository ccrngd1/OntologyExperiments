# User Flow — MeaningGate (provisional working name)

Interaction flows for a command-line artifact. Derived from the concept sketches in this
directory, the approved scope document
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/scope-definition/scope-document.md`),
the intent backlog
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/scope-definition/intent-backlog.md`),
and the approved intent statement
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/intent-capture/intent-statement.md`).

There is no navigation to design, because there are no screens. What there is instead: the order
in which a first-time reader encounters things, and what happens when each step goes wrong.

## Persona

One persona, from the approved intent statement: a **prospective customer** — someone who has
asked for something like this and is evaluating whether a governed semantic layer is worth
investing in. Assumptions about them, since none were confirmed: technically capable enough to
clone a repository and run a command; sceptical, because the claim being made is one that demos
routinely fake; and unlikely to have AWS Bedrock credentials already configured for this purpose.

The builder is the same person as the sole stakeholder and is not a separate persona here.

## Flow 1: First run, the documented path

This is the flow the README leads with, and the one confirmed to make clone-and-run hold. [Q8]

```
Flow: First run
Persona: Prospective customer
Trigger: Clones the repository, wants to see whether the claim is real

Steps:
  1. Reads the README     -> sees the pitch and the first command
                          -> learns the model-free run comes first
  2. Installs deps        -> pip install -r requirements.txt
                          -> pinned versions, no surprises
  3. Runs the model-free  -> sees the six-rate divergence: 7.6% to 25.7%
     path (documented        on identical rows, no model involved
     first step)          -> sees the validation gate catch seeded
                             violations and pass clean data
  4. Decides whether to   -> if yes, configures Bedrock credentials
     see the contrast     -> if no, they have already seen the thesis proven

  5. Runs the full demo   -> up-front estimate: stages, model calls, duration
  6. Watches progress     -> per-stage lines; ungoverned counter 1..20
  7. Reads the comparison -> the five-second read: two rates, two dollar
     table                   figures, two conclusions, one verifiable
  8. Reads the ungoverned -> distribution across 20 runs, not one answer
     answer
  9. Reads the governed   -> footnoted claims, inline verdict
     answer
 10. Reads verification   -> every check named, PASS or FAIL

Success outcome: the reader has seen the thesis proven without a model,
  then seen two agents diverge on the same data with the same model, and
  seen the correct answer checked against a known truth rather than
  asserted. They can re-run it and get the same governed answer.

Error paths:
  - Python below 3.11         -> install fails loudly on the version floor
                              -> README states the floor
  - Dependency install fails  -> pip's own error; pinned versions mean this
                                 is an environment problem, not a drift one
  - No model access at step 5 -> fails with a message naming the model-free
                                 flag; the reader has already run that path
                                 at step 3, so this is not a dead end
  - A verification check fails-> the full contrast is still shown, with the
                                 failed check named and its expected vs
                                 observed values; exit status reflects it
```

The ordering here is the load-bearing design decision. Putting the model-free path first means
the reader meets the strongest, cheapest, most reproducible evidence before they have configured
anything — and before they encounter any failure that depends on their environment.

## Flow 2: The sceptical re-run

The demo's central claim is that the governed path is reproducible and the ungoverned path is
not. A sceptic tests exactly that, so it needs to be the easiest thing to try.

```
Flow: Verifying the reproducibility claim
Persona: Prospective customer, sceptical
Trigger: Does not believe the governed answer is stable

Steps:
  1. Runs the demo again  -> same seed, same question
  2. Compares governed    -> identical, to the digit
     answers
  3. Compares ungoverned  -> different distribution, different
     answers                 representative answer

Success outcome: the asymmetry is demonstrated by the reader rather than
  claimed by the demo. This is the cheapest possible test of the claim,
  and it should require nothing but running the same command twice.

Error paths:
  - Governed answers differ -> the reproducibility check fails and says so;
                               the demo has surfaced its own defect, which
                               is preferable to the reader finding it
```

## Flow 3: What happens when the demo cannot make its point

The feasibility assessment
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/feasibility/feasibility-assessment.md`)
identified one irreducible risk: the ungoverned agent might answer correctly. This is the flow
for that case, and it exists because the confirmed handling is to report honestly rather than
adjust the schema. [Q9 of feasibility]

```
Flow: The ungoverned agent gets it right
Persona: Prospective customer
Trigger: Runs the demo; the ungoverned distribution is tight and correct

Steps:
  1. Comparison table     -> the two answers agree
  2. Verification report  -> governed still verifies against truth
                          -> ungoverned distribution flagged as degenerate
  3. Reads the note       -> plain statement that on this schema the
                             ungoverned path did not diverge

Success outcome: the reader sees an honest negative result. The governed
  path still verifies itself, which is a real property; what is missing is
  the contrast. Nothing pretends otherwise.

Error paths: none. This is not an error, it is a finding.
```

Designing this flow at all is the point. A demo with no path for its own thesis failing is a demo
that will quietly fake it.

## Information order and why

For a command-line artifact, "information architecture" is the order in which output appears,
because a reader cannot navigate — they scroll, and they mostly read top-down once.

| Position | Content | Why here |
|----------|---------|----------|
| 1 | Question and up-front estimate | Nobody should be surprised by a wait or a cost. |
| 2 | Per-stage progress | Silence during model calls reads as broken. |
| 3 | Comparison table | The five-second read. If a reader stops here, they have the point. |
| 4 | Ungoverned answer and distribution | The wrong answer first, so the governed one lands as a correction. |
| 5 | Governed answer with citations and verdict | The corrected answer, never seen unverified. |
| 6 | Verification report | The honesty mechanism, in full, after the claims it checks. |
| 7 | Six-rate divergence | Model-free evidence, last but not least: it is what survives if everything above disappoints. |

The one deliberate inversion is putting the wrong answer before the right one. A reader who sees
the governed answer first has nothing to compare it against, and the divergence — not the
correctness — is the thing being demonstrated.

## Accessibility notes for a text interface

The concept sketches carry the detail. In summary: nothing means anything by colour or position
alone; the histogram's summary-statistics line is its accessible equivalent rather than
redundancy; section headers are text a screen reader announces; and `PASS` and `FAIL` are words.

There is no keyboard navigation to specify, no focus order, and no landmark regions, because
there is no interactive interface. The keyboard entry point is the shell.

## Assumptions & Open Questions

- The persona's characteristics — technically capable, sceptical, without pre-configured model
  access — are inferred from the confirmed audience rather than researched. No specific customer
  was named. [assumption]
- Flow 2 assumes running the demo twice is cheap enough to be casual. With 20 or more ungoverned
  model calls per run, it may not be; whether a reproducibility-only mode is needed was not
  asked. [assumption]
- Whether the demo accepts a question other than the canonical one was not asked. The runner's
  interface as sketched takes a question argument, but only one question has confirmed ground
  truth. [assumption]
- The number of governed runs in a default invocation is unresolved, carried forward from the
  concept sketches; it affects both the estimate and Flow 2. [assumption]
