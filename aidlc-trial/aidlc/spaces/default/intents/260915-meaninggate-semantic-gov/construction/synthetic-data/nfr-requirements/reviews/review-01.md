## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-09-24T15:11:39Z
**Iteration:** 1

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | `aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/construction/synthetic-data/nfr-requirements/traceability.json` > coverage row NFR4 | NFR4 is marked "OK" with derived requirements NFR4.1–NFR4.3, but the inception NFR4 criterion is "100% of governed prose claims resolve to a metric version, a graph path, a policy citation, and a lineage identifier" (VC-6). NFR4.1–NFR4.3 address VC-7 protection — the column register's unreachability from the ungoverned harness — which is not the same thing. The note acknowledges "the usual reading of NFR4 is not this unit's" and correctly redirects VC-6 to U5, but the "OK" status nonetheless implies the inception criterion is satisfied here when the three derived requirements test an entirely different property. A system-level traceability audit reading "NFR4: OK in synthetic-data" would believe VC-6 coverage exists in this unit and might not notice U5 has not yet provided it. | Mark NFR4 as N/A in the coverage row (with the note that VC-6 belongs to U5) and refile NFR4.1–NFR4.3 under NFR12 (data confidentiality / DC-1) where they correctly belong as requirements that keep the column register from reaching the ungoverned path. | New |
| R-02 | Minor | `aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/construction/synthetic-data/nfr-requirements/security-requirements.md` > NFR12.5 | NFR12.5's pass/fail criterion reads "Follows from NFR12.2–NFR12.4: names and identifiers are drawn from invented vocabularies, and no field sources from outside the generator." This is a logical argument, not a test. A developer asked to write tests for NFR12.5 has no concrete assertion to implement. The artifact honestly acknowledges this asymmetry ("NFR12.3 is the only one of these that is strongly checkable") but the NFR12 coverage is marked "OK" without flagging NFR12.5 as untestable in the way A1 flags the broader DC-1 gap. The concern is limited: NFR12.2–NFR12.4's tests do collectively make the argument plausible, and no requirement has a stronger test available. | Add an inline note to NFR12.5 (matching the candour of the broader A1 statement) recording that this requirement has no independent pass/fail test — its criterion is satisfied by the combination of NFR12.1 and NFR12.2–NFR12.4, and that is the honest position. This prevents Code Generation from searching for a test that does not exist. | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| `seed-stability-verification.py` (`.venv/bin/python`) | Exit 0, 4/4 PASS | All recorded D3 claims reproduce. `hash('claim-0001')` returned -3172991151209873675 under PYTHONHASHSEED=1 and -794970058434345834 under PYTHONHASHSEED=2 (different, as D3 warns). `blake2b` over the same input returned 11635067130330302063 in both processes (stable, as D3 requires). `random.Random(42)` yielded an identical sequence in both. The script correctly proves the sub-seed derivation primitive's properties; full-generation byte-identity is separately required by NFR1.5 and is not what this script tests — that division of responsibility is explicit and correct. |

### Ran clean — independent verification

**Evidence script output:** All four checks PASS. Exit code 0.

**Independent OK/N/A counts:**

| Unit | OK count | N/A count | Artifact claims |
|---|---|---|---|
| synthetic-data | NFR1, NFR3, NFR4, NFR8, NFR10, NFR11, NFR12, NFR13 = **8** | NFR2, NFR5, NFR6, NFR7, NFR9, NFR14, NFR15 = **7** | "Eight OK, seven N/A" — CORRECT |
| foundations | NFR6, NFR8, NFR10, NFR11, NFR12, NFR14, NFR15 = **7** | NFR1, NFR2, NFR3, NFR4, NFR5, NFR7, NFR9, NFR13 = **8** | "seven OK, eight N/A" — CORRECT |

**The foundations-GAP-versus-this-unit-OK question for DC-1:**

The dispatch brief's premise — that foundations marked its DC-1 row (NFR12) a GAP — is factually incorrect. Foundations' `traceability.json` marks NFR12 "OK" with 8 derived requirements (NFR12.1–NFR12.5, NFR12.7, NFR12.8, and the input-handling requirements under NFR12.7–NFR12.8). Both units mark NFR12 "OK". Both are coherent for the same reason: DC-1 is "operationalised but not enforced" — the generated values are made safe and checkable by the derived NFR12.x requirements, while A1 in both units explicitly records that hand-introduced real data has no mechanical detection. Marking NFR12 "OK" while A1 states the enforcement gap is not an overclaim; it is the same honest pattern both units apply. The inconsistency the brief hypothesised does not exist.

**SR-3 inheritance check:**

The five settings stated in NFR12.7 (autoinstall off, autoload off, unsigned extensions off, external access disabled, configuration locked last) exactly match packaging's SR-3 specification. The ordering claim (lock_configuration applied last) is accurately carried. Packaging's "verified in both directions" characterisation is accurate: the table under SR-3 shows both that a plain read-only connection does NOT confine (COPY TO, read_csv, glob, INSTALL all succeed) and that the corrected five-setting configuration DOES confine (all four escape routes return PermissionException). The restatement rather than re-verification posture is explicitly justified in A2 and is legitimate — the tests in this unit will assert the settings on the live connection, so the property is verifiable at Code Generation time without reproducing packaging's both-directions experiment again.

**NFR12.5 deeper check:**

The argument that NFR12.5 "follows from" NFR12.2–NFR12.4 is logically sound within its stated scope: if all data originates from the generator (NFR12.1) and the generator uses invented vocabularies for every named field (NFR12.2–NFR12.4), no real date of birth or address can enter as a generator output. The remaining gap — that a probabilistically generated date such as "1985-03-15" could technically match a real person's birthday — is the exact gap A1 covers in the broader DC-1 framing, and requiring the generator to avoid all real birthdays would be computationally unsatisfiable. The requirement is honest about what it can and cannot guarantee.

**faker rejection soundness:**

The reasoning in D2 is sound and not post-hoc. FR1.8 and US9.6 pre-existed the tech stack decision and require plainly invented values. faker is documented to generate plausibly-real values, which directly conflicts with NFR12.2–NFR12.4 and R-7. The argument names the specific requirements violated and is grounded in the library's stated purpose.

### Summary

The design is sound and implementable. The two findings are both defects in traceability accuracy rather than in the requirements content itself: the requirements are real, the tests they specify are appropriate, and the evidence is verified. R-01 is the more consequential of the two — mislabeling VC-7 protection requirements under the VC-6 auditability NFR creates a traceability gap that could cause a system-level audit to believe VC-6 is covered in this unit when it is not, potentially leaving U5 under-specified. R-02 is a documentation honesty note about an inherently untestable requirement. Neither blocks implementation.
