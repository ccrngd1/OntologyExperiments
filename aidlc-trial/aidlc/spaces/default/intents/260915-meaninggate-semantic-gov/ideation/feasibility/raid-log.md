# RAID Log — MeaningGate (provisional working name)

Risks, Assumptions, Issues, and Dependencies for this initiative. Derived from the approved
intent statement
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/intent-capture/intent-statement.md`)
and this stage's feasibility questions.

Likelihood and impact are scored Low / Medium / High. Treatment is one of mitigate, accept,
avoid, or transfer.

## Risks

| ID | Risk | Likelihood | Impact | Treatment | Detail | Source |
|----|------|-----------|--------|-----------|--------|--------|
| R-1 | The ungoverned agent answers the canonical question correctly and stably, so the intended contrast does not appear. | Medium | High | Mitigate, then accept | This is the initiative's defining risk and the mitigation is deliberately constrained: making the schema worse is forbidden. Confirmed handling is to iterate once on the schema's *realism*, and if divergence still does not appear, report the negative result honestly rather than continuing to adjust. Partially offset by evidence — the naive reading of the same data yields 25.7% against a governed 12.8%, and the naive reading is the reasonable one absent definitions. | [Q8], [Q9] |
| R-2 | The validation shapes produce false failures on legitimate data, or miss a seeded violation. | Medium | Medium | Mitigate | The gate is required to fail in one direction and pass in the other, so imprecise shapes break it either way. Mitigated by testing both directions explicitly rather than only the failure case. | VC-4 in the constraint register |
| R-3 | Inference from absence proves awkward to express cleanly in graph terms and consumes disproportionate build effort. | Medium | Medium | Mitigate | Reasoning from a missing authorization request is the demo's most distinctive move and the least routine part of the ontology layer. Mitigated by treating it as its own increment with its own test rather than as a detail of graph traversal. | Feasibility assessment, Layer 3 |
| R-4 | Python 3.11+ proves unavailable on the machine that ultimately runs the demo, and the ontology libraries are incompatible with 3.9. | Low | High | Mitigate | Confirmed handling is a dedicated 3.11+ virtual environment. The spike itself runs on 3.9, so this bites only at the ontology layer. Would force rework or substitution of that layer. | [Q1] |
| R-5 | Bedrock access or the intended model is unavailable in this account, so neither harness can run. | Low | Medium | Accept | Layers 1 through 4 and the LLM-free thesis proof remain buildable and demonstrable without any model. The demo would be diminished, not lost. | [Q3] |
| R-6 | The self-verification burden is heavier than a demo of this size would normally carry, and lands late. | Medium | Medium | Mitigate | Four of five success criteria require the artifact to check itself — byte-identical reruns, a gate that fails on purpose, a zero diff, and identical repeated answers. Mitigated by writing each assertion alongside the layer it verifies rather than deferring the suite. | Feasibility assessment, verification burden |
| R-7 | The synthetic world resembles a real payor, health system, or member closely enough to be mistaken for real data. | Low | Medium | Mitigate | The hard synthetic-only constraint governs where data comes from; it does not by itself govern whether generated names and identifiers look real. This option was offered and not selected, so it is carried as a risk rather than recorded as a constraint. | Derived from [Q5] |

## Assumptions

| ID | Assumption | Owner | Status | Detail | Source |
|----|-----------|-------|--------|--------|--------|
| A-1 | The real-payor column-naming conventions the warehouse must imitate can be grounded in reference material or domain judgement at build time. | cc (cc) | Unvalidated | The requirement that the schema be realistically ambiguous rather than rigged depends on knowing what real payor schemas look like; that reference is not present in this workspace. | Feasibility assessment |
| A-2 | The intended Bedrock model is enabled and accessible in this account. | cc (cc) | Unvalidated | Only the absence of `boto3` was established during this assessment; model access itself was not tested. | [Q3] |
| A-3 | The spike at the project root is the same artifact the reference documents describe. | cc (cc) | Unvalidated | Inferred from exact output match against the documents' published figures, which is strong evidence but not provenance. | Feasibility assessment |
| A-4 | The licence will be Apache-2.0, with MIT named as an acceptable alternative. | cc (cc) | Unvalidated | Carried forward unresolved from intent capture. Not a feasibility blocker; needs settling before packaging. | Intent statement |
| A-5 | The working name stays provisional and unbranded. | cc (cc) | Unvalidated | Carried forward unresolved from intent capture. Whether this still holds for a customer-facing proof of concept was not asked. | Intent statement |
| A-6 | No specific customer or organisation needs to validate the demo before it is considered useful. | cc (cc) | Unvalidated | Prospective customers are recorded as the audience in the general; no named external party exists to validate against. | Stakeholder map |

## Issues

Issues are problems that exist now, as distinct from risks that may occur.

| ID | Issue | Severity | Status | Detail | Source |
|----|-------|----------|--------|--------|--------|
| I-1 | Four required libraries are absent from the environment: `duckdb`, `rdflib`, `pyshacl`, and `networkx`. `boto3` is also absent. | Medium | Open, resolution confirmed | Closed by creating the virtual environment with pinned dependencies. A task, not a blocker. | [Q2] |
| I-2 | The available interpreter is Python 3.9.25, below the 3.11 floor the design calls for. | Medium | Open, resolution confirmed | Closed by installing and targeting 3.11+ in the dedicated virtual environment. | [Q1] |
| I-3 | No model provider routing is configured in this workspace. | Medium | Open, resolution confirmed | Closed by configuring Bedrock access via `boto3` on the default credential chain. Depends on A-2 holding. | [Q3] |

## Dependencies

| ID | Dependency | Type | Needed by | Detail | Source |
|----|-----------|------|-----------|--------|--------|
| D-1 | A Python 3.11+ interpreter available for the virtual environment. | Environment | Before the ontology layer is built | The spike runs on 3.9, so earlier layers are not blocked on this. | [Q1] |
| D-2 | The four missing libraries, installable from the public package index at pinned versions. | External package | Before the warehouse and ontology layers | All four are real, published, widely used packages. | [Q2] |
| D-3 | AWS Bedrock access with the intended model enabled, on this machine's default credential chain. | External service | Before either harness runs | Not needed for Layers 1 through 4 or the thesis proof, so it does not gate the majority of the build. | [Q3] |
| D-4 | Reference material or domain knowledge for real payor column-naming conventions. | Knowledge | Before the warehouse schema is finalised | Required by the constraint that the ungoverned failure be earned rather than rigged. | A-1 |
| D-5 | The prior spike as the reference implementation for the six rate definitions. | Internal artifact | Before the semantic layer's compiler is verified | Present in this workspace and verified to run; this dependency is already satisfied. | Feasibility assessment |

## Assumptions & Open Questions

- Every entry under Assumptions above is unvalidated by definition and is listed there rather
  than repeated here. [assumption]
- No likelihood or impact score in this log is derived from historical data; each is a
  judgement made during this assessment. [assumption]
