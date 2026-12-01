## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-09-25T14:53:16Z
**Iteration:** 1

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | `aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/construction/ontology/nfr-design/security-design.md` > D2 | D2 named two exception types as exhaustive, missing `pyparsing.exceptions.ParseException` for invalid `sh:select` SPARQL bodies, which propagated uncaught and broke D1's three-outcome contract | D2 must name three types (`rdflib…BadSyntax`, `pyshacl.errors.ConstraintLoadError`, `pyparsing.exceptions.ParseException`), pin `pyparsing` directly, add load-time pre-parse via `prepareQuery`, and state exhaustiveness as over three measured modes | Resolved |
| R-02 | Minor | `aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/construction/ontology/nfr-design/traceability.json` > NFR9.3 | NFR9.3's OK rested on an unverified sibling figure (`~1 s`) and compared unlike scales; equal-scale ratio was 148×, far outside the 10× bound; dependency on NFR9.2 unstated | Cite the measured 7.48 s figure, give small-world ratio as 1.2× and equal-scale ratio as 19.8×, and state that NFR9.3 depends on NFR9.2 | Resolved |
| R-03 | Minor | `aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/construction/ontology/nfr-design/security-design.md` > Defence in depth table row 5 (line 225) and Considered and rejected section (line 259) | Two surviving locations still claim two exception types after the R-01 fix. The defence-in-depth table row reads "Two named exception types (`D2`) \| … \| Yes — two independent tests" and the rejected-broad-except rationale reads "The two named types cost nothing and need no exemption." Both should say three. The one intentional historical mention ("An earlier revision of this decision named two types", D2 body) is correct and must stay. | Update the defence-in-depth row to "Three named exception types (`D2`) \| … \| Yes — three independent tests" and the rejected-except rationale to "the three named types cost nothing." | New |
| R-04 | Minor | `aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/construction/ontology/nfr-design/security-design.md` > D2, pre-parse claim | **Fourth mode found and tested.** An `sh:select` body containing syntactically valid SPARQL with an undeclared namespace prefix (e.g. `SELECT ?this WHERE { ?this UNDECL:foo ?x . }`) raises `Exception("Unknown namespace prefix : UNDECL")` from `rdflib.plugins.sparql.prepareQuery` — not a `ParseException`. This exception is not caught by any of the three named types and propagates. D2's framing "turns a late crash … into an early `ValidationError` naming which shape is broken" is not accurate for this mode: the exception propagates from the pre-parse itself, uncaught and unannotated. Consistent with D2's stated design that "anything else propagates" as the deliberate default, but the pre-parse's claimed attribution coverage is narrower than its prose implies. | Add a precision to D2: `prepareQuery` catches syntactically invalid SPARQL (raising `ParseException`); a syntactically valid body with an undeclared namespace prefix raises bare `Exception` and propagates — this is the expected fourth-mode behaviour, not an omission in the three-type list. No code change required; the prose clarification prevents an implementer from believing the pre-parse covers semantic-validity issues as well. | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| `pytest tests/synthetic_data --durations=5` | 67 passed in 17.90 s; slowest test `test_a_stale_warehouse_file_is_replaced_not_appended` at **7.59 s** | Confirms R-02 fix: documented 7.48 s is within normal timing variance of this run's 7.59 s (≈1.5% difference). Ratio figures in traceability.json (1.2× small-world, 19.8× equal-scale) remain valid against either measurement. |
| `prepareQuery` on valid SPARQL body | Accepted without exception | Confirms D2's "accepts a valid body" claim. |
| `prepareQuery` on syntactically invalid SPARQL body | Raised `pyparsing.exceptions.ParseException` | Confirms D2's "raises `ParseException` on an invalid one" claim for syntax errors. |
| `prepareQuery` on syntactically valid SPARQL with undeclared prefix | Raised bare `Exception("Unknown namespace prefix : UNDECL")` — **not** `ParseException` | Fourth mode confirmed (R-04). This exception escapes all three named catches and propagates, consistent with D2's propagate-the-unknown policy, but inconsistent with the framing that pre-parsing makes failures attributable. |
| `grep -n "pyparsing" requirements.txt` | Line 33: `pyparsing==3.3.3` | Confirms the R-01 fix claim: `pyparsing` is pinned directly, not left as an unpinned transitive dependency. |

### Summary

Both prior findings are resolved. R-01 is substantively fixed: D2 now names three exception types, `pyparsing==3.3.3` is confirmed pinned directly in `requirements.txt`, `prepareQuery` functionally catches syntactically invalid SPARQL bodies as claimed, and the exhaustiveness claim is correctly bounded to three measured modes. R-02 is correctly resolved: `traceability.json` cites the measured 7.48 s, gives both ratios, and states the NFR9.2 dependency explicitly. Two new Minor findings remain: the defence-in-depth table and a sentence in the rejected-broad-except rationale still refer to two exception types (R-03), and a fourth failure mode exists — valid-syntax SPARQL with an undeclared prefix — that propagates as bare `Exception` from the pre-parse itself, consistent with the design's propagate-the-unknown policy but narrower than D2's attribution framing implies (R-04). Neither blocks implementation.
