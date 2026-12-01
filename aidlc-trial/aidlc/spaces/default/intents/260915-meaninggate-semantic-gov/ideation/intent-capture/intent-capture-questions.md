# Intent Capture & Framing — Questions

## Sources

- [desc] Initial description: "Build MeaningGate per the onboarded requirements.md and buildPlan.md — a semantic-layer + ontology demo proving governed vs ungoverned agent behavior on the same model and warehouse"
- [scope] Workflow-selected scope: `mvp`.

## Q1. What is the core business problem this demo exists to solve?

Two reference documents were onboarded for this work (`documents/requirements.md`,
`documents/buildPlan.md`). They describe the problem as: enterprise GenAI on structured
data fails on *meaning* rather than model quality — because metric definitions live in
tribal knowledge, a capable model returns a confidently wrong answer. Confirming an
option below is what lets that framing enter the intent statement.

A. Enterprise/agentic GenAI on structured data returns confidently wrong answers because
   the *definitions* (metric grain, exclusions, taxonomy) live in tribal knowledge rather
   than in a governed semantic layer and ontology — the demo makes that claim runnable and
   self-verifying rather than asserted.
B. The narrower problem that teams cannot tell whether an agent's SQL answer is correct,
   so the demo is primarily about answer verification/auditability.
C. The narrower problem that data warehouses have poor schemas, so the demo is primarily
   about schema quality and naming.
D. A sales/education problem: stakeholders do not believe the "meaning before models"
   thesis, so the demo exists purely as a persuasion artifact.
E. Not yet defined — the problem statement should be captured as an open question.
X. Other (please specify)

[Answer]: A

## Q2. Who is the audience for this demo, and what pain are they experiencing?

The onboarded documents describe two homes for the artifact — a build-and-blog pipeline
and a healthcare AI/ML cookbook — and no external paying customer.

A. Internal-only, dual-audience: (1) the ProtoGen build-and-blog pipeline as a
   build-and-blog artifact, and (2) readers of a healthcare AI/ML cookbook who
   need a flagship runnable demo. Their pain: they can only assert the semantics thesis,
   never demonstrate it, so the claim stays unconvincing and unverifiable.
B. External enterprise data/AI teams evaluating whether to invest in a semantic layer.
C. Payor-industry practitioners (healthcare claims analysts) who need a denial-rate
   reference implementation.
D. Both internal (A) and external enterprise buyers (B), with external as the primary
   audience.
E. Not yet defined.
X. Other (please specify)

[Answer]: D

## Q3. What does success look like, and which measurable outcomes matter?

The onboarded requirements document lists eleven acceptance criteria. Pick the set that
should govern this build (select all that apply).

A. Determinism and known ground truth: a seeded generator emits the synthetic world plus a
   `truth.json` manifest; rerunning with the same seed is byte-identical.
B. The thesis proof, LLM-free: six defensible denial-rate definitions over identical rows
   reproduce the spike's 3.4x spread (7.6% to 25.7%) *through the real semantic layer*
   (`query_metric`), within a documented tolerance.
C. The governance gate bites: a SHACL validation run (`pyshacl --fail-on Violation`) fails
   the test suite on seeded semantic violations (denied line without a CARC code,
   patient-responsibility typed as a denial, service date outside the coverage span) and
   passes on clean data.
D. Governed correctness is verified, not asserted: the governed answer is diffed against
   `truth.json` and the diff must be 0, and the governed answer is identical across
   repeated runs.
E. Honest failure and auditability: the ungoverned agent's failure emerges from a
   realistically ambiguous schema (not a rigged trap) and is shown as a distribution across
   many runs; every governed claim resolves to a metric version, graph path, policy
   citation, and lineage id.
X. Other (please specify)

[Answer]: A, B, D (options A-D presented in batch 1; option E presented in batch 2 — see follow-up Q9)

## Q4. What is the trigger — why build this now?

A. A de-risking spike has already been run and passed (`six-denial-rates.py`: 4,000
   synthetic claims, six definitions, 3.4x spread, deterministic, zero LLM), so the
   load-bearing claim is proven and the remaining work is to make it runnable end-to-end.
B. An external deadline (publication date, conference, customer commitment) is driving it.
C. Technical debt or a production incident made governance urgent.
D. A regulatory or compliance requirement.
E. Not yet defined.
X. Other (please specify)

[Answer]: X. Other — "customers are asking for something like this, so I need a working POC to showcase a possible solution to their problems"

## Q5. Who are the stakeholders, and what does each care about?

The onboarded documents name several parties. Confirm which of these are real
stakeholders for this build (select all that apply). Anything not selected will not be
recorded as a stakeholder.

A. "CC" — reviewed the plan's open questions and issued five locked decisions (honest
   failure design, ontology rigor via `rdflib` + `pyshacl`, provisional naming only, no
   cost cap on ungoverned runs, execution path). Cares that the divergence is *earned* and
   nothing is green-washed.
B. "Planner" — requirements author; holds the execution-path call that CC delegated. Cares
   that the build passes review approval against the acceptance criteria.
C. A healthcare AI/ML cookbook — consumes the result as its flagship runnable
   demo. Cares that it clones and runs from a clean checkout.
D. A downstream technical writer producing the blog companion. Cares that the demo's beats
   (the LLM-free spread, the two-harness divergence, SHACL failing the build) are
   demonstrable.
E. Not identified — stakeholders should be recorded as an open question.
X. Other (please specify)

[Answer]: X. Other — "I am the stakeholder, cc (cc)" (options A-D presented and none selected)

## Q6. Who decides scope and priority, and who only influences those decisions?

A. Planner decides (requirements author and execution-path holder); CC influences through
   the five locked decisions, which bind the build but were issued as review answers rather
   than ongoing scope control.
B. CC decides scope and priority; Planner executes.
C. You (the person running this workflow) decide scope and priority directly; both CC and
   Planner are documented history rather than live decision-makers.
D. Decision authority is shared and must be negotiated per change.
E. Not identified.
X. Other (please specify)

[Answer]: C

## Q7. Are there communication or reporting requirements for this work?

A. None beyond this workflow's own approval gates — no status cadence, no external
   reporting.
B. A review checkpoint against the eleven acceptance criteria before the build is
   considered approved.
C. A regular status cadence (for example weekly) to a named party.
D. Both a review checkpoint (B) and a recurring cadence (C).
E. Not yet defined.
X. Other (please specify)

[Answer]: A

## Q9. Follow-up to Q3 — two remaining success criteria

Q3's first four options were presented in batch 1; you selected determinism plus
`truth.json`, the LLM-free six-rate spread, and governed-verified-plus-stable. Two
criteria from the onboarded requirements document remain unresolved, and one of them the
document marks as mandatory rather than optional. Which of these should also govern the
build (select all that apply)?

A. The SHACL validation gate fails the test suite on seeded semantic violations (a denied
   line with no CARC code, patient-responsibility typed as a denial, a service date outside
   the coverage span) and passes on clean data. This was Q3 option C, which you did not
   select; the onboarded requirements document calls it a required beat rather than
   optional (its acceptance criterion 3 and its locked decision 2), so it is worth an
   explicit yes or no rather than being left unconfirmed.
B. Honest failure and auditability: the ungoverned agent's wrong answer emerges from a
   realistically ambiguous schema modelled on real payor column-naming conventions rather
   than a rigged trap, is shown as a distribution across many runs rather than one
   screenshot, and every governed claim resolves to a metric version, graph path, policy
   citation, and lineage id. This was Q3 option E, which was not presented in batch 1.
C. Neither — the build should not be held to either of these.
X. Other (please specify)

[Answer]: A, B

## Q10. Follow-up to Q2, Q4, and Q5 — who is the demo actually for?

Three answers pull in slightly different directions and the intent statement needs one
consistent audience. In Q2 you picked the option describing the internal audience as the
ProtoGen build-and-blog pipeline plus readers of a healthcare AI/ML cookbook, with
external enterprise buyers as primary. In Q4 you said customers are asking for something
like this and you need a working proof of concept to showcase a possible solution to their
problems. In Q5 you recorded yourself as the only stakeholder, selecting none of the
onboarded documents' parties (including the Cookbook). Which audience should the intent
statement record?

A. Prospective customers are the primary audience, with you as the builder and sole
   stakeholder. The onboarded documents' internal homes (ProtoGen build-and-blog pipeline,
   the cookbook) are context from those documents, not commitments of this build.
B. Both: prospective customers primary, and the internal homes (ProtoGen build-and-blog
   pipeline and the cookbook) are also real delivery targets for the result even
   though they are not stakeholders in the build.
C. Only the internal homes; the customer conversations are motivation rather than an
   audience for this artifact.
X. Other (please specify)

[Answer]: A

## Q8. This workflow was started under the `mvp` scope. Does that match your intended product boundary?

The `mvp` scope means: requirements, design, and build with tests, stopping short of
deployment and operations stages. The onboarded documents define an MVP boundary of seven
items (deterministic generator plus `truth.json`; six-rate divergence through the semantic
layer; semantic layer and compiler; ontology, SHACL gate, and absence inference; both
harnesses on the one canonical question; a self-verifier; and a `demo.py` CLI), explicitly
excluding a web UI, Neptune/Neo4j, use cases 2 through 9, and a live MCP server.

A. Yes — confirm both: the `mvp` workflow scope is right, and the product boundary is
   exactly the seven in-scope items above with those four exclusions deferred as
   fast-follow.
B. Confirm the `mvp` workflow scope, but the product boundary differs from the documents'
   MVP list — I will describe the difference.
C. The `mvp` workflow scope is wrong; this needs the fuller lifecycle (a different scope).
D. The `mvp` workflow scope is wrong; this is lighter than an MVP (a proof of concept).
E. Not yet defined.
X. Other (please specify)

[Answer]: A

## Consolidated Summary Confirmation

Summary of confirmed answers:

- Problem: agentic GenAI on structured data returns confidently wrong answers because metric
  definitions live in tribal knowledge rather than a governed semantic layer and ontology; the
  demo makes that runnable and self-verifying rather than asserted. [Q1]
- Audience: prospective customers, primary; the builder and sole stakeholder is cc
  (cc). The onboarded documents' internal homes are document context, not
  commitments of this build. [Q2, Q5, Q10]
- Trigger: customers are asking for something like this, so a working proof of concept is needed
  to showcase a possible solution to their problems. [Q4]
- Success criteria: deterministic seeded generator plus `truth.json` (byte-identical rerun);
  six denial-rate definitions reproducing the spike's 3.4x spread through the real semantic
  layer, LLM-free; SHACL gate failing CI on seeded violations and passing on clean data;
  governed answer diffed against `truth.json` at diff 0 and identical across repeated runs;
  honest failure and auditability (realistic schema ambiguity, variance shown as a distribution,
  every governed claim resolving to metric version, graph path, policy citation, lineage id).
  [Q3, Q9]
- Decision authority: the person running this workflow decides scope and priority; CC and Planner
  are documented history rather than live decision-makers. [Q6]
- Communication: none beyond this workflow's own approval gates. [Q7]
- Scope: `mvp` workflow scope confirmed; product boundary is exactly the seven MVP items from the
  onboarded documents, with the web UI, Neptune/Neo4j, use cases 2-9, and the live MCP server
  deferred as fast-follow. [Q8]

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct

## Assumption Confirmation

Both artifacts carry unresolved assumptions, listed below. Each is labelled `[assumption]` in
the artifact and stays an assumption regardless of the choice here — accepting them does not
turn any of them into fact.

From `intent-statement.md`:

1. Licence choice unsettled: the reference documents name Apache-2.0 with MIT as an acceptable
   swap to be raised at review.
2. Repository home and build target path named by the reference documents
   (`github.com/cc/ProtoGensis`, `meaninggate/` subdirectory) were not confirmed.
3. Both harnesses are to share one model and temperature via "existing provider routing"; what
   that routing is in this workspace was not established.
4. The working name `MeaningGate` is provisional per the reference documents; whether that still
   holds for a customer-facing proof of concept was not asked.
5. The prior spike establishing the 3.4x spread is referenced at a path outside this workspace; a
   copy named `six-denial-rates.py` sits at the project root, and whether it is the artifact the
   tolerance should be measured against was not confirmed.

From `stakeholder-map.md`:

6. Prospective customers are recorded in the general; no specific customer, organisation, or
   contact was named, so there is no named external party to validate the demo against.

A. Accept assumptions
B. Convert to follow-up questions

[Answer]: A. Accept assumptions
