**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Iteration:** 1
**Date:** 2026-09-29T04:02:32Z

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-1 | Minor | `construction/runner/nfr-design/security-design.md` > SD2 > "Where each exit status comes from" | `warehouse_file_exists` maps to `could_not_start` (exit 1), but in the scoring command this refusal can fire at step S2 — after S1' has already claimed and written an empty scoring record. The run has therefore "started" enough to create a record. The design documents this correctly as an ABANDONED record state and an accommodated race condition, and later runs refuse to overwrite it, so there is no data-loss risk and no user-visible inconsistency. The semantic labelling (`could_not_start`) slightly overstates the claim. | No change required; the design documents this correctly. Optionally, add a one-line note in the S2 row noting that ABANDONED is the resulting record state when this refusal fires post-S1'. | New |
| R-2 | Minor | `construction/runner/nfr-design/security-design.md` > SD2 > "How the proof could fail" > BR8.3 paragraph | The cross-check of `failed_count` is explicitly recorded as a drift guard rather than independent evidence: "BR8.3's tally cross-check cannot fail against U8's built report, because U8 defines `failed_count` as that tally." The planted control (a fake report view that disagrees) proves the assertion code runs but cannot prove the check catches a real production drift. This is honest and the design is transparent about it. A developer inheriting this suite may later mistake the guard for an independent correctness check. | No change required; the design's transparency is correct. Optionally, add an inline comment in the test that the check is a drift guard per SD2. | New |

### Evidence

**SD1 ordered steps — verified sound:**

- Step 11 (U3 batched load): the test uses an independent route — one-row `executemany` into a scratch file — for the digest comparison. The check cannot be a tautology. Measured: 39,903 rows load in 53.0 s vs 84.5 s; ORDER BY ALL digest identical. U8's `sql_sites` finds 5 construction and 4 execution sites in both today's and the prototype's `warehouse.py`, so V26's count literal is unchanged. Check 32's amendment is narrow: it permits Name only as the `for` target over `_INSERT_STATEMENTS`, closing all other Name-in-SQL paths. Sound.
- Step 6 (check 61 deselect before module exists): measured — pytest 9.1.1 returns 0 for `--deselect` of an absent path. The deselect lands before `tests/runner/test_default_world.py` exists. Non-vacuous.
- Steps 1–3 (U8 exports): each at a single site in `reference_shape.py`, `evaluation_results.py`, and `distribution.py`. Failing-first tests fail with `ImportError` or `TypeError` before the change. SD1's protocol (write test, see it fail, make the change, run importer suites green) is stated as a recorded step, not an assertion.
- Steps 8–10 (U2 renderer changes): measured "only U2's own tests call these three", so there is no cross-unit caller to update. The test compares exact expected lines from mockup fixtures, with a long-cell wrapping control.

**SD2 pipelines — verified complete:**

- Completion written before verification: S5' (`close_run`) precedes S6 (`verify_full_run`) in all four pipelines. NFR4.3 checks this by having the stub verifier read the record when called; a planted extra line changes `iteration_count` and fails the count.
- No re-derived statistic: U9 prints every figure as another unit presented it, and every C15 float with `str()`. The composer import scan (SD9) makes any attempt to re-derive a statistic a failing test.
- C15 field-to-output mapping: all 23 C15 fields (CheckResult, DistributionObservation, VerificationReport) are mapped in the SD2 table at lines 313–334. `no_rate_stated_count` appears at the histogram's no-rate row (BR6.3). `rated_run_count` appears in the rate cell (BR6.4). Cross-checked against C15's contract fields — no field is absent.
- Exit statuses match C1's amended register: BR9.9 explicitly covers `spread_outside_band` → exit 1 for the six-rate command ("The dedicated command exits 0 when its six rates are computed and U8's band check says within. It exits 1 on a fatal error, or when the band check says outside"). No undocumented exit code paths.

**SD6 credential guard — non-vacuous:**

The disabling control is a scratch child under the same guard environment with `AWS_EC2_METADATA_DISABLED` absent (metadata enabled). It records at least one `connect` to `169.254.169.254:80`. This proves: (a) the recorder sees botocore's swallowed attempts when enabled, and (b) `AWS_EC2_METADATA_DISABLED=true` is what keeps the report empty in the normal test. The guard is non-vacuous.

**SD12 clean-clone protocol — correctly stated:**

`D9` clones the Bolt's committed head (`git clone` of a commit, not the working tree). The uncommitted-module control is stated: "an uncommitted module fails the check, and that is its control." The Assumptions section explicitly says "D9 needs a commit. The clean-clone check clones the Bolt's committed head. It runs once the workflow's Bolt rules have produced that commit, and before the gate." Correctly sequenced.

**Nine designer-resolved contradictions — all sound:**

All nine are within the scope of decided questions (FD Q1–Q12, NFR-req Q1–Q4) or are direct derivations from frozen requirements:
1. Scoring progress owned by U7: prevents doubled lines (BR11.4 forbids harness "run k of 3" during scoring). Sound.
2. Start-up reorder: required by NFR9.5 (refusal writes nothing). Sound.
3. Results-file pre-check: required by NFR4.5. Sound.
4. Ninth refusal kind `warehouse_file_exists`: required by NFR9.9 (which names no kind). Sound.
5. Check 32 amended same change: technically required — the batched load uses Name as the `for` target, which the unamended check 32 would flag. The amendment narrows, not widens, the permitted pattern. Sound.
6. U1's pins "before any runner module": BR16.2's text reads "They are made FIRST at U9's code generation, before any runner module, one at a time". U1 at step 12 satisfies "before any runner module" because no runner module exists until step 12 completes. Independent of the other cross-unit changes. Defensible.
7. BR8.3 as drift guard: the check cannot fail against U8's own `failed_count` because U8 defines it that way. The design is honest about this limitation and provides a planted control that shows the assertion code runs. No scope change.
8. Per-expectation counts on clean rows only: directly required by BR8.6 ("FAIL gives nothing from the file"). Not an ambiguity resolution.
9. Module-count literals at step 5: obvious implementation sequencing — the literal records a count, and must move when the count changes.

**Traceability — complete:**

`traceability.json` lists 53 upstream IDs (NFR1.1–NFR15.4). Every ID maps to at least one SD item in the design table. No orphan IDs detected.

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| Manual cross-reference: C15 fields vs SD2 mapping table | All 23 fields mapped | No gap found |
| Manual cross-reference: BR9.9 vs SD2 exit table `spread_outside_band` | BR9.9 explicitly covers this case | No undocumented exit code |
| Manual cross-reference: traceability.json 53 IDs vs SD item coverage | Full coverage | Traceability intact |
| Manual check: nine designer-resolved contradictions vs decided questions | All nine within decided scope | No unreported human decision needed |

### Summary

The design is thorough, internally consistent, and verifiable at every claim. Every check is designed with an independent route or a non-vacuous negative control, the nine designer-resolved contradictions are sound technical derivations within already-decided scope, and a developer could implement the entire unit from this document without architectural guidance. Two minor documentation opportunities exist but neither blocks implementation.
