**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Iteration:** 1

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-1 | Major | aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/construction/refusal-evaluation/nfr-design/security-design.md > SD4; construction/refusal-evaluation/nfr-requirements/tech-stack-decisions.md > D2 | SD4 says "exactly C14's seven top-level keys" and D2's justification says "fifteen fields: seven top-level fields and eight per entry." C14 (contract-summary.md, amended 2026-09-28) has eight top-level fields: schema_version, run_record_identifier, scored_at, model_identifier, temperature, seed, claim_count, entries. The amendment added both seed and claim_count; neither document's count was updated. An implementer or test author who trusts "seven" produces a C14 file missing one field. The "Key sets are compared as exact sets" check in SD4 catches this only if the test is written from C14's authoritative list rather than from the design's count. | Correct the count to "eight top-level keys" in SD4 and to "sixteen fields: eight top-level fields and eight per entry" in D2's prose. | New |
| R-2 | Minor | aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/construction/refusal-evaluation/nfr-design/security-design.md > SD8 obligation (4) | SD8 obligation (4) says to add a narrow `except (ExecutionError, TraversalError)` inside `governed.py`, but neither `ExecutionError` nor `TraversalError` is currently imported there. The existing import from `meaninggate.semantic_layer.executor` imports only `MetricQueryExecutor`; the import from `meaninggate.ontology.traversal` imports `AbsenceFinding`, `AbsenceQuery`, `PolicyCitation`, `PolicySubject`, `SemanticGraphTraversal`. Both error classes exist in those modules (confirmed: executor.py:56, traversal.py:56) but the design does not mention adding them to the import lines. | Add a note to SD8 obligation (4) that `ExecutionError` must be added to the executor import and `TraversalError` to the traversal import in `governed.py`. | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| Manual source check: `_figure_tokens` against `rate=11.2` | CONFIRMED: `=` is not in `_IDENTIFIER_JOINERS` and `_is_identifier_character('=')` is False, so `11.2` in `rate=11.2` is already a figure | Confirms NFR8.5's exemption of `rate=11.2` from the fails-before-change requirement. The advisory R6 from NFR-requirements review 2 is correctly resolved: only the `:` join needs the SD8 obligation (2) code change. |
| Manual source check: `GovernedRunFailed` class signature (governed.py:274) | No `__init__`; single-arg today | SD8 obligation (3) correctly identifies the needed change. The two-arg `__init__(message, error_class)` is implementable without side effects; obligation (3) lists no check changes (the error_class attribute is consumed by U7's SD2 classifier, not by U6's own tests). |
| Manual source check: `RunRecordStore.path`, `CommandName.SCORING_RUN`, `RETRYABLE_ERROR_CLASSES` | All present in run_record.py (lines 296, 80, 98) | SD1 preconditions 2 and 5 and SD2's retryable-class branch are verifiable against the live code. No gap. |
| Manual source check: C14 top-level field count | C14 has 8 top-level fields after the 2026-09-28 amendment; SD4 says 7 | Confirms finding R-1. |

### Evidence

**R-1 evidence.** C14 in contract-summary.md:

```yaml
fields:
    schema_version: int
    run_record_identifier: string
    scored_at: string
    model_identifier: string
    temperature: decimal string
    seed: int           # AMENDED 2026-09-28
    claim_count: int    # AMENDED 2026-09-28
    entries: [...]
```

That is 8 top-level keys. SD4 says "seven top-level keys"; D2's prose says "fifteen fields: seven top-level fields and eight per entry." Both are off by one. A test that expects 7 keys, or 15 total fields, would pass against an implementation that writes a 7-key file and fail U8's well-formedness check in the next stage.

**R-2 evidence.** Current imports in governed.py:

```python
from meaninggate.semantic_layer.executor import MetricQueryExecutor
from meaninggate.ontology.traversal import (
    AbsenceFinding, AbsenceQuery, PolicyCitation, PolicySubject, SemanticGraphTraversal,
)
```

`ExecutionError` (executor.py:56) and `TraversalError` (traversal.py:56) exist but are absent from these lines. The `except (ExecutionError, TraversalError)` clause in obligation (4) cannot compile without importing them.

**Advisory check (post-verdict R6 from NFR-requirements review 2).** `_figure_tokens` (governed.py:666–715) uses `_IDENTIFIER_JOINERS = frozenset("-.:/_")`. The character `=` is absent. For `rate=11.2`, `before = '='`, `_is_identifier_character('=')` is False, and `'=' not in _IDENTIFIER_JOINERS`, so the identifier-skip condition is not triggered and `11.2` is returned as a figure span. The function needs no change for `=`. For `rate:11.2`, `before = ':'`, `':' in _IDENTIFIER_JOINERS` is True, and `_is_identifier_character('e')` (the preceding character) is True, so the skip fires and `11.2` is currently NOT a figure. SD8 obligation (2)'s `:` join branch closes this gap. NFR8.5 correctly exempts `rate=11.2` from the "fails against pre-change code" requirement.

### Summary

The design is architecturally sound. SD8's five obligations are internally consistent, implementable in single sites, and leave no duplicate provider-identifier risk. The one actionable gap is a stale field count in SD4 and D2 — both say "seven top-level keys" but C14's 2026-09-28 amendment raised the count to eight by adding seed and claim_count. A developer following the stated count would produce a non-conformant file; correcting the prose to "eight" is the only required change before code generation.
