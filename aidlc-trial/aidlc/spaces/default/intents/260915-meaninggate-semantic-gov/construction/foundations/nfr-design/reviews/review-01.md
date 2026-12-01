## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-09-24T00:04:55Z
**Iteration:** 1

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Minor | `construction/foundations/nfr-design/security-design.md` > Defence in depth table, T2 row | T2's three listed "layers" (neutralise before assert, separate trusted/untrusted entry points, ASCII assertion) are all sub-properties of D3. None of them remains effective if D3 is bypassed — a caller routing untrusted text to an ordinary renderer would defeat all three simultaneously. The table's claim of three independent layers overstates their independence. T4's honest "one layer: discipline" framing is not applied consistently here. | Annotate the T2 row to acknowledge that the three entries are sub-properties of D3, or recount them as one structural layer (D3) plus the visibility property, to match the honesty standard the T4 row sets. | New |
| R-02 | Minor | `construction/foundations/nfr-design/security-design.md` > D3, Properties 1-2; `construction/foundations/nfr-requirements/security-requirements.md` > governing principle | D3's opening claim — "every requirement is satisfied by a shape that makes the unsafe version hard to write" — is overstated for the routing property. In Python, a separate function name does not prevent calling the wrong one. The design honestly acknowledges this itself ("A caller choosing the wrong one is visible at the call site rather than invisible in the output"), but that acknowledgment is in an interior clause while the structural claim is in the opening principle. The practical risk is low: D2 closes the provider-error-text path, natural type routing closes the model-answer and SQL paths, and the three-fixture test requirement catches implementation errors. The imprecision is a documentation accuracy issue, not a runtime gap. | Add a clarifying note in D3 stating: "routing correctness is enforced by (1) no other vocabulary function accepting a raw external `str` parameter for text content, and (2) the three-fixture assertions — not by language-level type prevention." This closes the gap between the structural framing and the Python reality, and gives Code Generation an explicit constraint on vocabulary API shapes. | New |
| R-03 | Minor | `construction/foundations/nfr-design/security-design.md` > D4, `A3`; `construction/foundations/nfr-requirements/tech-stack-decisions.md` > D1, `A1` | The retry ceiling and backoff parameters are deferred to Code Generation with no upper bound specified. The design says the loop is "bounded by the run-duration estimate the header promises" but no such estimate appears in any reviewed artifact. Code Generation will choose arbitrary retry parameters. NFR6.1's observability requirement (every retry is counted and recorded) is satisfied by D4's design, but without a ceiling the run duration guarantee is unenforceable. | Either specify the retry ceiling here (or reference the artifact that carries the run-duration estimate), or add an explicit implementation note that Code Generation must derive the ceiling from the run record's `expected_model_call_count` and the time budget stated in the header — and that an unbounded retry loop fails NFR6.1's spirit even if every attempt is counted. | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| `transport-verification.py` (`.venv/bin/python`) | PASS — all 9 claims reproduce, including `max_attempts=0 → total_max_attempts=1`, mode-independence, and the default-config-is-unsafe proof | Confirms D4 and D1's `max_attempts: 0` claim exactly. The documented `total_max_attempts = max_attempts + 1` resolution rule holds under `boto3==1.42.3` / `botocore==1.42.97` / Python 3.12.13. The default client resolves to `{'mode': 'legacy'}`, confirming the explicit config is required. |

### Defence-in-depth layer count (independent verification)

**T1 (credential in published record):** 3 genuinely independent layers. D1 whitelist serialization prevents the credential entering the record (structural). D2 message builder ensures the credential cannot enter an error message (structural). `packaging`'s credential-shaped-string test catches any slip (test backstop). Distinct mechanisms — D1 or D2 could be bypassed and the other would still hold.

**T2 (terminal escapes in model output):** 1 effective structural layer (D3). The table lists 3 entries, but neutralisation (step 1 of D3), separate entry points (architectural property of D3), and the ASCII assertion (step 2 of D3) are all properties of the same function. Bypassing D3 bypasses all three. See R-01.

**T3 (error message leaking principal detail):** 2 entries in the table — D2 (exception not a parameter) and enum-only classification. These are the same mechanism described at different levels: the function signature choice IS the enum-only classification choice. They are not independently effective. However, both descriptions point to the same correct design, and the table is honest that this is "two layers" with a dash for the third. The design is sound; the layering claim is arguable.

**T4 (real PHI/PII in the record):** 1 layer: discipline. Correctly called as PARTIAL for NFR12.1. The honest treatment.

### Summary

The design is coherent and implementable. Its core decisions — D1 whitelist serialization, D2 exception-outside-scope for message construction, D3 neutralise-before-assert chokepoint, D4 lazy construction with verified `max_attempts: 0` — are all grounded in checkable evidence, the transport-verification script runs clean, and the PARTIAL verdict for NFR12.1 is the right honesty call. The three minor findings are precision gaps (layer-count honesty in the defence table, a slight overstatement of D3's structural guarantee, and an unspecified retry ceiling) that do not block implementation or threaten any confirmed success criterion.
