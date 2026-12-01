# Intent Statement — MeaningGate (provisional working name)

## Problem Statement

Agentic and enterprise GenAI applied to structured data returns confidently wrong answers
not because the model is weak but because the *definitions* — metric grain, exclusions,
taxonomy — live in tribal knowledge rather than in a governed semantic layer and ontology.
This initiative makes that claim runnable and self-verifying rather than merely asserted:
one business question is posed to two agents sharing the same model and the same synthetic
warehouse, and the answers diverge because the semantics differ. [Q1]

The demonstration is a semantic-layer and ontology demo proving governed versus ungoverned
agent behavior on the same model and warehouse. [desc]

## Target Customer

Prospective customers are the primary audience. They are asking for something like this,
and the artifact exists to showcase a possible solution to their problems in a form they can
run rather than a claim they must take on faith. [Q4, Q10]

The builder and sole stakeholder is cc (cc). [Q5, Q10]

The internal homes named in the onboarded reference documents (a build-and-blog pipeline and
a healthcare AI/ML cookbook) are context carried by those documents; they are not delivery
commitments of this initiative and not stakeholders in it. [Q10]

## Success Metrics

The initiative is successful when all five confirmed outcomes hold. Each is measurable and
each is verified by the artifact itself rather than asserted about it.

| # | Outcome | Pass/fail criterion | Source |
|---|---------|---------------------|--------|
| 1 | Deterministic data with known ground truth | A seeded generator emits the synthetic world plus a `truth.json` manifest; rerunning with the same seed produces byte-identical output | [Q3] |
| 2 | The thesis proven without an LLM | Six defensible denial-rate definitions over identical rows reproduce the prior spike's 3.4x spread (7.6% to 25.7%) *through the real semantic layer* (`query_metric`), within a documented tolerance | [Q3] |
| 3 | The governance gate bites | A SHACL validation run (`pyshacl --fail-on Violation`) fails the test suite on seeded semantic violations — a denied line with no CARC code, patient-responsibility typed as a denial, a service date outside the coverage span — and passes on clean data | [Q9] |
| 4 | Governed correctness verified, not asserted | The governed answer diffed against `truth.json` yields a diff of 0, and the governed answer is identical across repeated runs | [Q3] |
| 5 | Honest failure and full auditability | The ungoverned agent's wrong answer emerges from a realistically ambiguous schema modelled on real payor column-naming conventions rather than a rigged trap, and is shown as a distribution across many runs rather than one screenshot; every governed claim resolves to a metric version, a graph path, a policy citation, and a lineage id | [Q9] |

Criterion 3 was explicitly reconfirmed after being left unselected on first pass, because the
onboarded requirements document treats the SHACL gate as required rather than optional. [Q9]

## Initiative Trigger

Customers are asking for something like this, so a working proof of concept is needed to
showcase a possible solution to their problems. [Q4]

## Initial Scope Signal

**Workflow-selected scope**: `mvp`. [scope]

**User-confirmed product boundary**: confirmed as exactly seven items, with four exclusions
deferred as fast-follow work rather than cancelled. [Q8]

In scope:

1. A deterministic seeded generator plus the `truth.json` ground-truth manifest. [Q8]
2. The six-denial-rate divergence reproduced through the semantic layer. [Q8]
3. The semantic layer and its compiler. [Q8]
4. The ontology, the SHACL gate, and inference from absence. [Q8]
5. Both harnesses — governed and ungoverned — answering the one canonical question. [Q8]
6. A self-verifier that checks the governed answer against known ground truth. [Q8]
7. A `demo.py` command-line runner producing the side-by-side contrast. [Q8]

Deferred as fast-follow, not in this boundary: a web user interface; a hosted graph database
(Neptune or Neo4j) in place of an in-process graph; the additional use cases numbered 2
through 9 in the reference documents; and live MCP server exposure of the governed tools. [Q8]

**Decision authority**: the person running this workflow decides scope and priority. The
parties named in the onboarded documents ("CC" and "Planner") are documented history rather
than live decision-makers; the decisions they recorded survive here as the confirmed success
criteria above, not as ongoing scope control. [Q6]

## Assumptions & Open Questions

- The reference documents flag a licence choice — Apache-2.0, with MIT named as an acceptable
  swap to be raised at review. Not confirmed in this stage; needs settling before packaging.
  [assumption]
- The reference documents name a repository home (`github.com/cc/ProtoGensis`, in a
  `meaninggate/` subdirectory) and a build target path. Neither was confirmed here.
  [assumption]
- Both harnesses are to use the same model and temperature via "existing provider routing".
  What that routing is in this workspace was not established and needs confirming before the
  harness work begins. [assumption]
- The working name `MeaningGate` is provisional in the reference documents, which direct that
  it not be branded or finalized. Whether that still holds for a customer-facing proof of
  concept was not asked. [assumption]
- The prior spike establishing the 3.4x spread is referenced by the documents at a path
  outside this workspace; a copy named `six-denial-rates.py` is present at the project root.
  Whether that copy is the same artifact the tolerance in criterion 2 should be measured
  against was not confirmed. [assumption]
