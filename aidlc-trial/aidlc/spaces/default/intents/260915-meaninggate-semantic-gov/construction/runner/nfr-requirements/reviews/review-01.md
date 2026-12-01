**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Iteration:** 1

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-1 | Minor | aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/construction/runner/nfr-requirements/security-requirements.md > NFR9.6 | AC1.2.4's 60 s bound has a measured margin of only 0.5–1.3 s on the documented environment before U9's own output code is added. The six-rate command timed at 58.7 s and 59.5 s at this stage; any added I/O or a slower machine could push the maximum over 60.0 s. The design's response (measure three runs at code generation with an external clock, stop to ask the human if any exceeds 60.0 s) is sound but leaves no structural headroom. | At code generation, record all three wall-clock figures and the maximum in the code summary before marking the Bolt done. If the maximum exceeds 60.0 s, surface the finding to the human before closing the Bolt rather than after. No change to AC1.2.4 is needed — this is the escalation path Q4 option A established. | New |
| R-2 | Minor | aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/construction/runner/nfr-requirements/tech-stack-decisions.md > Sources section | The Sources list for tech-stack-decisions.md states "nfr-requirements-questions.md — Q1, Q2 and Q3, all open." Q1–Q3 (and Q4) were all decided on 2026-09-29 before the document was finalised. The "Assumptions & Open Questions" section at the bottom of the same file correctly records the answers; only the Sources section carries stale language. | Correct the Sources entry to read "Q1–Q4, all decided 2026-09-29 with option A" to avoid a reader inferring these questions are still open. | New |
| R-3 | Minor | aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/construction/runner/nfr-requirements/security-requirements.md > Assumptions & Open Questions section | Two new PreflightRefusal kinds — `model_setting_invalid` (NFR9.4) and `scoring_results_exist` (NFR4.5) — are described inline in those requirements and in the Assumptions section but do not appear in the "Owed to other units" table. The changes are to U9's own frozen entities.md (construction/runner/functional-design/entities.md). A code generation agent reading only the owed table would not see them. | Add a row to the "Owed to other units" table for these two entity additions, listing U9's functional design as the owner, so the obligation is visible alongside the other pre-code-generation changes. | New |

### Evidence

**Priority 1 — verification negative controls**

D3 exclusive create: `Path.mkdir(exist_ok=False)` and `open(path, "x")` are specified, with three controls (existing scoring record, existing results file, existing run directory) each asserting zero transport invocations and unchanged bytes/mtime. Sound.

D6 JSON float scan: `json.loads(..., parse_float=<raise>)` fires only on unquoted JSON decimal numbers. The control is a planted file containing `0.7` (an unquoted JSON float), which the scan must reject. Quoted strings like `"4.2"` do not reach the hook. Sound.

D1 argparse errors to stdout / exit 1: The stock parser's measured behaviour (stderr, exit 2, non-ASCII echoed) is recorded. The subclass overrides `error` and `exit`. The control is a scratch child using the stock parser, which must write to stderr and exit 2, so the test is shown to bite. Sound.

NFR15.2 callback control: The negative control drives the same scoring path without the callback, via a test-only call, and asserts zero per-question lines on stdout. This is the check that would have caught functional-design R-1 as written. Sound.

NFR8.3 IMDS: The measurement at line 49 of security-requirements.md confirms that on this host an IAM role resolves through IMDS in 0.01 s with no `AWS_*` variable. The test environment uses `AWS_EC2_METADATA_DISABLED=true` plus empty `AWS_CONFIG_FILE` and `AWS_SHARED_CREDENTIALS_FILE`. The control adds sentinel `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` to confirm the check discriminates. Sound.

**Priority 2 — new pin verification**

requirements.txt at HEAD 1b68411 holds 27 exact pins (grep count confirmed). Both `importlib_metadata==9.0.1` and `zipp==4.1.0` are absent today, consistent with the document's "27 today, 29 after Q1" claim. The document records that both were installed from PyPI into a clean 3.11.15 environment and that `pip install --dry-run` on 3.12.13 resolved them with no conflict. TC-3's "real and published" requirement is met by installation from PyPI.

**Priority 3 — AC1.2.4 60 s timing**

Measured 58.7 s and 59.5 s on CPython 3.12.13, and 57.2 s and 56.4 s on 3.11.15, both at this stage before U9's output code. The margin of 0.5–1.3 s is thin. The human accepted option A under Q4: measure at code generation, record three runs, stop to ask if over 60.0 s. No timing assertion enters the default suite. No change to AC1.2.4. This is accommodated, not mitigated, and the NFR document says so plainly. The measurement method (external wall clock via `subprocess.monotonic`, three runs, maximum recorded) is correct for a non-deterministic timing bound.

**Priority 4 — owed items completeness**

The owed table lists 8 rows. BR16.2 (functional design, locked) already captures: U3's batched load (Q3), U2's layout changes (Q5), U6's progress callback (Q6), U7's scoring progress callback (Q6), and U8's spread/band/reader exports (Q8). The owed table adds only the NFR-stage-new obligations: Q1 pins, Q2 neutralise, the mypy floor note, the U6 timeout note, U7's results-writer behaviour, and U8's C15 amendments from Q7/Q8/Q12. U7's `score_evaluation_set` gaining `progress_callback=` is in BR16.2 and is accessible to code generation. The two new PreflightRefusal kinds are described in NFR4.5 and NFR9.4 but are absent from the owed table — this is R-3 above.

**Priority 5 — counts and cross-references**

53 sub-requirements (counted: 3+2+3+5+2+4+2+4+9+2+2+4+4+3+4 = 53). All 15 upstream NFR IDs confirmed in requirements-analysis/requirements.md. traceability.json covers all 15 with status OK. 111 functional design rules confirmed. C15 read in contract-summary.md confirms the five amendments (check_identifier, thesis_outcome, six counts, distribution nullable, four dollar/error fields) match what NFR2.2, NFR4.3, NFR4.4, NFR5.1 and NFR6.2 cite. C1 is the command-line surface owned by U9.

**Functional-design carry-forwards**

R-1 (Major): NFR15.2 carries it forward correctly. The scoring run is specified to pass `progress_callback=` to U7's `score_evaluation_set`; the negative control proves the assertion would have caught W4 step 7 as written.

R-2 (Minor): The NFR traceability.json cites no other unit's rule IDs as its own. The functional-design traceability.json's empty reverse_list is confirmed (verified by inspection). The finding correctly stands for the gate as stated.

### Summary

All fifteen NFRs are covered with 53 grounded sub-requirements. Every check states its negative control, cross-unit obligations are tracked between the owed table and the pre-committed BR16.2 list, and the two critical runtime risks (thin 60 s margin, IMDS credential resolution) are explicitly measured and accommodated. Three minor findings: the 60 s margin needs its code-generation escalation trigger confirmed in practice; one stale "all open" label in the tech-stack Sources section; and two new PreflightRefusal kinds that should appear in the owed table. None blocks implementation.
