# Constraint Register — MeaningGate (provisional working name)

Constraints are boundaries this initiative must respect. They are not risks (which may or may
not happen) and not decisions still open (which are recorded as assumptions). Each entry
records where it comes from, so a later stage can tell a confirmed boundary from an inherited
suggestion.

Derived from the approved intent statement
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/intent-capture/intent-statement.md`)
and the feasibility questions answered in this stage.

## Technical Constraints

| ID | Constraint | Why it binds | Source |
|----|-----------|--------------|--------|
| TC-1 | Python 3.11 or newer, in a dedicated virtual environment. The system interpreter (3.9.25) is not the build target. | The ontology libraries drive the floor; building against 3.9 would foreclose current `pyshacl` and `rdflib` releases. | [Q1] |
| TC-2 | Dependencies pinned to exact versions in `requirements.txt`. | Reproducibility for anyone who clones the repository, and a precondition of the clone-and-run criterion. | [Q2] |
| TC-3 | Real, published packages only — no fabricated package names. | The clone-and-run criterion requires `pip install -r requirements.txt` to actually succeed. | [Q2] |
| TC-4 | The ontology and validation layer uses `rdflib` and `pyshacl`. A lighter hand-rolled substitute is not acceptable. | The validation gate must genuinely fail the test suite on seeded semantic violations; that is a confirmed success criterion, not an optional beat. | [Q9] of intent capture |
| TC-5 | Both harnesses use the identical model and identical temperature. | This is what makes the divergence attributable to semantics rather than to the model. A difference here invalidates the entire demonstration. | [Q3] |
| TC-6 | Model access via AWS Bedrock using `boto3` and this machine's default credential chain. | Confirmed provider routing; resolves an assumption left open at intent capture. | [Q3] |
| TC-7 | Data generation is deterministic from a fixed seed, and reruns are byte-identical. | Confirmed success criterion; also what makes the ground-truth manifest meaningful. | [Q3] of intent capture |
| TC-8 | The governed path never has the model author SQL. Queries are compiled deterministically from typed metric requests. | Reproducibility of the governed answer depends on it; a model authoring SQL reintroduces the variance the governed path exists to eliminate. | [Q3], [Q9] of intent capture |
| TC-9 | The ungoverned agent gets exactly one general query tool and a schema dump, and no definitions anywhere. | The contrast is only meaningful if the ungoverned path is genuinely ungoverned. | [Q9] of intent capture |
| TC-10 | The graph runs in-process. No hosted graph database. | Confirmed product boundary — a hosted graph database is explicitly deferred as fast-follow. | [Q8] of intent capture |

## Data and Compliance Constraints

| ID | Constraint | Why it binds | Source |
|----|-----------|--------------|--------|
| DC-1 | Synthetic data only, as a hard constraint. No real protected health information or personally identifiable information may enter the repository at any point, and the generator is the only source of data. | Confirmed as a hard constraint rather than a preference. It is also what makes ground truth knowable: the demo can verify itself precisely because the world is generated. | [Q5] |
| DC-2 | No regulatory framework applies to the artifact itself. | No real protected health information is present, so the healthcare privacy regime that would otherwise govern this domain does not attach. This follows from DC-1 and is void if DC-1 is ever broken. | [Q5] |

## Organizational Constraints

| ID | Constraint | Why it binds | Source |
|----|-----------|--------------|--------|
| OC-1 | No cost or run-count cap. At least 20 ungoverned iterations, with caching permitted for reproducibility only. | An honest variance distribution is a confirmed success criterion; a run cap imposed to save money would undercut it. | [Q6] |
| OC-2 | No integration with any existing system, no change freeze, and no competing approval to obtain. | Recorded so a later stage does not invent an integration surface or an approval chain that does not exist. | [Q7] |
| OC-3 | Decision authority rests with the person running this workflow. | Confirmed at intent capture; the parties named in the reference documents are documented history rather than live decision-makers. | [Q6] of intent capture |
| OC-4 | No reporting cadence and no external status reporting. | Confirmed at intent capture — the workflow's own approval gates are the whole of the communication requirement. | [Q7] of intent capture |

## Location and Packaging Constraints

| ID | Constraint | Why it binds | Source |
|----|-----------|--------------|--------|
| LC-1 | The code lives in this workspace, in a `meaninggate/` subdirectory at the repository root. | Confirmed; resolves an assumption left open at intent capture. The build-target path in the reference documents describes a different machine and does not bind this build. | [Q4] |
| LC-2 | `pip install -r requirements.txt` followed by running the demo must work from a clean clone. | Confirmed success criterion. It constrains how dependencies, paths, and generated data are handled — nothing may require a manual setup step that is not documented. | [Q3] of intent capture, [Q2] |

## Verification Constraints

These constrain how the build proves itself, and are separated out because they bind the test
suite rather than the implementation.

| ID | Constraint | Why it binds | Source |
|----|-----------|--------------|--------|
| VC-1 | The governed answer is diffed against the generated ground truth and the diff must be zero. Correctness is verified, never asserted. | Confirmed success criterion. It forecloses any presentation where the governed answer is simply claimed to be right. | [Q3] of intent capture |
| VC-2 | The governed answer must be identical across repeated runs, asserted in tests. | Confirmed success criterion; reproducibility is one of the governed path's claimed advantages, so it must be checked rather than described. | [Q3] of intent capture |
| VC-3 | The six rates computed through the semantic layer must fall within plus or minus **1** percentage point per rate of the reference implementation, with the ordering of the six definitions and the roughly 3x overall spread holding. The band is a **shape sanity check subordinate to the exact diff against the ground-truth manifest**, not the correctness oracle. | Confirmed tolerance, set against observed evidence: the reference implementation reproduces its published figures exactly in this workspace. **Narrowed from plus or minus 2 at the human's direction (2026-09-22).** The band compares the *generated* world's rates against the *reference* world's committed figures, and `ADR-017` records that those two worlds are deliberately different — so the band's centre is not the generated world's true value, and a wide band around a displaced centre measures very little. Correctness is carried by `VC-1`'s manifest diff and the pinned stdout digest. | [Q10], narrowed at contract-design |
| VC-4 | The validation gate must fail the test suite on seeded semantic violations and pass on clean data. Both directions are required. | A gate that never fails proves nothing; a gate that always fails is unusable. Confirmed success criterion. | [Q9] of intent capture |
| VC-5 | The ungoverned result is presented as a distribution across runs, never as a single selected run. | Confirmed success criterion — a cherry-picked screenshot would misrepresent the finding. | [Q9] of intent capture |
| VC-6 | Every governed claim must resolve to a metric version, a graph path, a policy citation, and a lineage identifier. | Confirmed success criterion; auditability is one of the governed path's claimed advantages. | [Q9] of intent capture |
| VC-7 | The ungoverned agent's failure must emerge from a realistically ambiguous schema modelled on real payor naming conventions, never from a rigged trap. | Confirmed success criterion. It is the constraint that makes the divergence evidence rather than theatre, and it is deliberately harder to satisfy than the alternative. | [Q9] of intent capture, [Q8] |

## Assumptions & Open Questions

- The specific real-payor column-naming conventions that VC-7 requires the warehouse to
  imitate are not documented in this workspace. Grounding them needs external reference
  material or domain judgement at build time. [assumption]
- Whether the intended Bedrock model is enabled and accessible in this account was not
  verified — only that `boto3` is absent. TC-6 assumes access exists. [assumption]
- The licence choice is unresolved (Apache-2.0, with MIT named as an acceptable alternative),
  so no licence constraint is recorded here. [assumption]
- Whether the provisional working name must stay unbranded for a customer-facing proof of
  concept is unresolved, so no naming constraint is recorded here. [assumption]
