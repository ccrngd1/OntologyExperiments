# Scope Document — MeaningGate (provisional working name)

## Inputs

This document narrows the approved intent statement
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/intent-capture/intent-statement.md`)
into a delivery boundary, respecting the boundaries recorded in the constraint register
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/feasibility/constraint-register.md`)
and the viability findings of the feasibility assessment
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/feasibility/feasibility-assessment.md`).

## Change to the approved boundary

The intent statement's approved boundary was seven items. This stage adds two, so the boundary
is now **nine items**, all must-have. The addition is recorded prominently because it changes an
already-approved artifact's scope rather than merely elaborating it.

| Added item | Why it was added | Source |
|---|---|---|
| A README as a deliverable in its own right | The confirmed clone-and-run criterion requires that installing dependencies and running the demo works from a clean checkout, which implies something that tells a reader how. | [Q3] |
| The evaluation question set, at full size | Judged part of what makes the demonstration credible rather than anecdotal. | [Q4] |

Both are must-have alongside the original seven: the demo has not shipped without a README
someone can follow or an evaluation set showing the governed path holds beyond the single
question it was built for. [Q8]

## In Scope

All nine items are must-have. There is no internal priority ranking to fall back on: the
demonstration does not work if any one of them is absent. [Q1, Q8]

| # | Item | What "delivered" means | Source |
|---|------|------------------------|--------|
| 1 | Seeded generator plus ground-truth manifest | The synthetic payor world is generated deterministically from a fixed seed, alongside a manifest recording the correct answer the demo will later check itself against. Reruns are byte-identical. | [Q8] of intent capture |
| 2 | Six-rate divergence reproduced through the semantic layer | The six denial-rate definitions are computed through the real semantic layer rather than a standalone script, and land within the confirmed tolerance of the reference implementation. | [Q8] of intent capture |
| 3 | Semantic layer and its compiler | Metric definitions with their grain, exclusions, and versions, and a compiler that turns a typed metric request into a deterministic query. The model never authors queries on this path. | [Q8] of intent capture |
| 4 | Ontology with validation gate and inference from absence | The domain model, the validation shapes that fail the build on seeded semantic violations, and graph traversal including the conclusion drawn from a missing authorization request. | [Q8] of intent capture |
| 5 | Both harnesses on the one canonical question | The ungoverned harness with a single general query tool and a schema dump, and the governed harness with typed tools over the semantic layer and ontology. Same model, same temperature. | [Q8] of intent capture |
| 6 | Self-verifier | The governed answer is diffed against the generated ground truth, and the ungoverned answer is characterised as a distribution across runs. | [Q8] of intent capture |
| 7 | Command-line runner | One command produces the side-by-side contrast and the verification report. | [Q8] of intent capture |
| 8 | README | Carries the pitch, the run instructions, and the note that the working name is provisional. | [Q3] |
| 9 | Evaluation question set, full size | A question set including adversarial questions, showing the governed path holds beyond the single canonical question. | [Q4] |

## Out of Scope

Deferred as fast-follow work, not cancelled. Recorded so a later stage does not quietly
readmit them.

| Item | Source |
|------|--------|
| A web user interface with two chat windows | [Q8] of intent capture |
| A hosted graph database in place of the in-process graph | [Q8] of intent capture |
| The additional use cases numbered 2 through 9 in the reference documents (appeals, utilization management, risk adjustment, and the rest) | [Q8] of intent capture |
| Live exposure of the governed tools as a running server | [Q8] of intent capture |

## Sequencing

**Principle: foundation first, strictly upward.** Each layer is complete and tested before the
next begins. [Q2]

| Order | Work | Why here |
|-------|------|----------|
| 1 | Generator and ground-truth manifest | Everything downstream is measured against this. Nothing else can be trusted until reruns are proven byte-identical. |
| 2 | Warehouse | A flattening of layer 1's output; it is what the ungoverned harness will later be given. |
| 3 | Semantic layer and compiler, including the six-rate reproduction | The thesis proof, made real in the system. Verifiable against the existing reference implementation without any model. |
| 4 | Ontology, validation gate, and inference from absence | The most technically uncertain layer, and independent of the harnesses. |
| 5 | Both harnesses | Requires model access; the only part that does. |
| 6 | Cross-cutting self-verification, runner, README, evaluation set | Depends on everything below being in place. |

The alternative of probing the ungoverned harness early, purely to learn whether divergence
appears, was offered and declined. [Q2]

## Testing Boundary

Tests are split rather than deferred or bundled. [Q5]

- **Each layer carries its own assertions as part of its definition of done.** No layer counts
  as delivered until they pass. In particular, the validation gate's own behaviour — failing on
  seeded violations, passing on clean data — belongs to layer 4's definition of done.
- **Cross-cutting self-verification is item 6 in the in-scope list**: the zero diff against
  generated truth, identical governed answers across repeated runs, and the ungoverned
  distribution being non-degenerate.

## Value Stream

How the nine items connect from generated data to the outcome the audience sees.

```mermaid
flowchart TD
    A["1. Seeded generator<br/>+ ground-truth manifest"] --> B["2. Warehouse<br/>wide, no definitions"]
    A --> V["6. Self-verifier<br/>diff vs known truth"]
    B --> C["3. Semantic layer<br/>+ compiler"]
    B --> U["5a. Ungoverned harness<br/>one general query tool"]
    C --> S["2. Six-rate divergence<br/>through query_metric"]
    C --> G["5b. Governed harness<br/>typed tools"]
    D["4. Ontology + validation gate<br/>+ inference from absence"] --> G
    A --> D
    G --> V
    U --> V
    V --> R["7. Runner<br/>side-by-side + report"]
    S --> R
    R --> E["9. Evaluation set"]
    R --> M["8. README"]
    E --> O["Outcome: a runnable demonstration<br/>a prospective customer can<br/>clone, run, and check"]
    M --> O
```

<!-- Text fallback: The seeded generator feeds both the warehouse and the self-verifier. The warehouse feeds the semantic layer and, separately, the ungoverned harness. The semantic layer produces the six-rate divergence output and feeds the governed harness. The ontology, which also draws on the generator, feeds the governed harness. Both harnesses feed the self-verifier, which feeds the runner. The six-rate output also feeds the runner. The runner supports the evaluation set and the README, and those two together produce the outcome: a runnable demonstration a prospective customer can clone, run, and check. -->

## Delivery Shape and Its Accepted Consequence

The confirmed answers combine into a specific and deliberate shape: nine must-have items, one
strict order, and nothing before the harnesses treated as showable. [Q1, Q2, Q6, Q8]

The consequence is recorded here rather than left implicit. This shape places the initiative's
one irreducible risk — whether the ungoverned agent actually fails, which the feasibility
assessment identified as its defining risk — at the very end of a fully-ordered build. It is
also the risk whose usual mitigation is forbidden, since worsening the schema to force
divergence is explicitly not allowed.

This was surfaced during this stage and accepted rather than mitigated: the early-probe option
was offered and declined. [Q2] It pairs coherently with the confirmed feasibility handling —
discover late, iterate once on the schema's realism, then report the negative result honestly
rather than continuing to adjust. What the shape costs is early information; what it buys is a
build with no throwaway work and no partial artifact to maintain.

## Minimum Viable Scope

The minimum viable scope equals the full in-scope list. This is a direct consequence of all
nine items being must-have and of both harnesses being the first increment considered useful:
there is no smaller subset that constitutes a working demonstration. [Q1, Q6, Q8]

The one qualification worth recording is that the initiative retains value below this line even
though nothing below it is *deliverable*: the six-rate divergence is model-free and already
proven, so the thesis survives even if the harness layer disappoints. That is a fallback for
the argument, not a reduced scope.

## Assumptions & Open Questions

- The evaluation question set is confirmed at "full size", which the reference documents put at
  roughly 50 questions. That figure was context in the question rather than a confirmed target,
  so the exact count is unresolved. [assumption]
- What makes an evaluation question "adversarial" for this demo is not defined. [assumption]
- Whether the six-rate divergence output should keep the existing standalone script as its
  entry point or be reached through the runner was not asked; only that it stays visible and is
  also asserted in tests. [assumption]
- The licence choice and whether the provisional working name must stay unbranded both remain
  unresolved, carried forward from the intent statement. Neither affects this boundary.
  [assumption]
