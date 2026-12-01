**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Iteration:** 1
**Date:** 2026-09-29T04:37:56Z

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-1 | Minor | `construction/runner/infrastructure-design/cicd-pipeline.md` > R86 / R94 > V12 literal updates | V12 at `test_structure.py:112` was `44 + 14`, a two-component expression documenting two distinct module-set sizes. Step 5 (R86) replaces it with the flat integer `59`, and R94 replaces it again with the post-runner measured count. The semantic meaning of the two-component form is lost after step 5; a developer inheriting the test later cannot tell whether the two addends still correspond to distinguishable categories. The check is mechanically sound in both phases: it tests the right total. This is an advisory documentation concern only. | No change required. Optionally, add a comment on the updated V12 literal noting that the `44 + 14` decomposition no longer applies after step 5. | New |
| R-2 | Minor | `construction/runner/infrastructure-design/cicd-pipeline.md` > CG7 > "The measured margin" | The design states the six-rate command had a margin of 0.5–1.3 s before U9's composition, and that the batched load (SD1 step 11) frees about 31.5 s. The import discipline on the six-rate path (R65) is named as the one remaining lever. The design correctly stops at the human if the maximum exceeds 60.0 s. However, the margin's size is acknowledged as "one machine's", and if CG7 returns a value over 60.0 s the code-generation gate stops — no automatic mitigation exists, and the human must decide without a pre-analysed option set. The accommodation is correct (stop-and-ask), but the reviewer notes it: a clean-room host slower than the measurement host by more than the margin will hit the stop. | No change required; stop-and-ask is the correct architectural response for an unmitигatable timing constraint. Optionally, add a sentence in SD12's CG7 section naming the known levers the human would consider (import discipline already pinned by R65; world-size off-limits per AC1.2.3) so the gate conversation is shorter. | New |

### Evidence

**NFR-design review R-1 carry-forward (R17) — verified:**

`cicd-pipeline.md` § R17 carries the "**R-1.**" label and asserts: the pre-existing warehouse file is refused; the scoring record that S1' claimed is present, is 0 bytes (no header yet, per S3's order), and is named on stdout; a second scoring invocation with a later clock is refused as `scoring_record_exists` with 0 invocations; the zero-byte record is unchanged; and U9 never removes it. Full and model-free runs have a listing that holds exactly the run directory and its manifest. The negative control (no pre-existing warehouse file) proceeds and passes S2. The Assumptions section states: "This is NFR-design review R-1's point, and the reviewer required no design change." Correctly resolved.

**NFR-design review R-2 carry-forward (R26) — verified:**

`cicd-pipeline.md` § R26 carries the "**(R-2)**" label and says: "**The `BR8.3` row is labelled a drift guard in the test's name and docstring.**" The design explanation ("cannot fail against U8's built report, because U8 defines `failed_count` as that tally") is identical to what NFR-design review R-2 found and accepted. The planted control (a fake report view that disagrees) proves the assertion code runs. The label and docstring requirement is explicitly stated and implementable. Correctly resolved.

**Negative controls — spot-probe, highest-risk groups:**

- **Group D, R25 (exit register)**: Planted reports in each direction. Every reason has its neighbour as control: removing the planted input moves the status back. The six-rate `spread_outside_band` case is explicit. The scoring `scoring_complete` zero case is explicit. The `not_demonstrated` note at exit 2 is R28. Each direction is a separate planted case. No tautology path found.
- **Group D, R26 (drift guard)**: Cannot be an independent proof (by design and by design's own admission). Labeled as guard in name and docstring. Planted disagreeing report shows the code runs. This is the honest maximum provable.
- **Group D, R21 (answers reach request in order)**: Swapping the stub's order swaps what GOVERNED shows — the ordering is by position, and the control demonstrates the assertion is sensitive to that.
- **Group B, R10/R11 (credential guard)**: R10 asserts no `connect` recorded. R11 is the metadata-enabled control that records at least one connect to `169.254.169.254` through the same guard, proving the recorder sees botocore's swallowed attempts when metadata is enabled. The disabling variable is what keeps R10's report empty, not a silent guard. Two-sided and non-vacuous.
- **Group C, R17 (exclusive create after claims)**: Discussed above. Controls in both directions. Handles the `CREATED_EMPTY` / `ABANDONED` state distinction correctly.
- **Group H, R53–R66 (structural scans)**: Every control is planted three times: at module level, inside a function body, and inside an `if TYPE_CHECKING: ... else:` branch. Reuses U8's walker so there is no second walker to drift.
- **Group L (R82–R96), failing-first coverage**: All twelve steps have a stated failing-first test with a specific failure mode (`ImportError`, `TypeError`, `AttributeError`, `ValueError`), a stated change at one site, and a stated "green after" suite set. The two bookkeeping rules (V82, V71, E31) are captured explicitly in the group L header and stated to be enforced by the "green after" run itself.

**Budget calculation — verified sound:**

- T0 = 663 s (existing suite at `1b68411`), which includes check 61's 333 s child.
- U9's parent additions ≈ 331 s (default-world fixture, six-rate child, and stubbed tests deselected from check 61's child).
- U9's check-61-child additions ≈ 59 s (R51, group L's stubbed additions, register controls).
- New total ≈ 663 + 331 + 59 = 1,053 s. Arithmetic correct.
- Check 61's child grows from 333 to about 392 s, which is well inside the 1,500 s timeout (35% headroom).
- CG3 uses T1 − T0, never `--ignore=tests/runner`, because check 61 builds its own child arguments and the child would still run `tests/runner/` regardless of the parent's ignore flag. This avoids the mismatch U8's review-01 R-2 found in the analogous budget. Sound.

**CG1–CG8 procedures — verified against team.md:**

- Commit A is on the Bolt branch and must be green across CG1, CG2, CG4, CG5 before it is taken.
- Commit B (README-only) is verified by `git diff --name-only A B` printing exactly `README.md`.
- After squash-merge to `main`, tree equality (`git rev-parse <merge>^{tree}`) is checked and recorded; if trees differ CG6 re-runs on `main`. A squash-merge in Git preserves the working tree, so equal trees are the normal case. This is consistent with team.md's squash-merge rule and trunk-based model.
- Python 3.11.15 is fetched with `UV_PYTHON_INSTALL_DIR=/tmp/u9cg/uv-python UV_CACHE_DIR=/tmp/u9cg/uv-cache UV_NO_CONFIG=1 uv python install --no-bin 3.11.15`. The `--no-bin` flag prevents any write to `~/.local/bin`. The Assumptions section confirms: executed at this stage; listings of four home directories were identical before and after. This supersedes security-design.md's earlier instruction to remove the launcher afterwards, which the Assumptions section explicitly notes.

**Designer's five contradictions in Assumptions — all resolved soundly:**

1. `NFR9.5` "refused start writes nothing" cannot hold for `warehouse_file_exists` — resolved by R17 asserting the exact residue. NFR-design review R-1 required no design change. Sound.
2. R-1's "ABANDONED" is `CREATED_EMPTY` at the point of the refusal (header appended at S3) — later runs treat both identically; R17 asserts both the zero-byte state and the subsequent refusal. Sound.
3. `SD12` and `D9` say to remove the launcher; this stage replaces that with `--no-bin` and `/tmp` directories, verified by execution — nothing is ever written to `~/.local`. Sound.
4. `components.md` has `DemonstrationRunner` reading back facts through `RunRecordStore`; later binding rules (`BR2.8`, `NFR4.3`, `NFR6.4`) forbid file reads in the runner — R23 and R53 follow the stricter later rules, and this is a recognised design evolution, not an unresolved contradiction. Sound.
5. Steps 1–3 and 7 carry bookkeeping that SD1 did not enumerate (V82, V71, E31 entries) — the two bookkeeping rules in the group L header make these part of the step, and the "green after" run enforces them. Sound.

None of the five require a human decision.

**Traceability — verified complete:**

`traceability.json` lists 53 upstream IDs, NFR1.1–NFR15.4. Count: NFR1 (3) + NFR2 (2) + NFR3 (3) + NFR4 (5) + NFR5 (2) + NFR6 (4) + NFR7 (2) + NFR8 (4) + NFR9 (9) + NFR10 (2) + NFR11 (2) + NFR12 (4) + NFR13 (4) + NFR14 (3) + NFR15 (4) = 53. Every ID maps to at least one check or CG procedure. Seven are discharged only by CG procedures (NFR9.1, NFR9.6, NFR10.1, NFR10.2, NFR9.7 partial, NFR13.1 partial, NFR13.2 partial), all for properties that require a specific interpreter, a specific commit, or a time measurement — none of these can be in the suite, and the design justifies each.

**SD1–SD12 consistency:**

Every SD item in the design table maps to at least one check or CG procedure in the coverage summary. The check counts by group (A 6, B 8, C 6, D 18, E 4, F 4, G 6, H 14, I 3, J 7, K 5, L 15 = 96) match the document's own total. RL1 and RL2 are live-only and correctly excluded from the 96.

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| Manual cross-reference: traceability.json 53 IDs vs check/procedure coverage | All 53 IDs covered; count verified as 53 | Complete coverage |
| Manual check: R17 vs NFR-design review R-1 | R17 explicitly labels R-1 and asserts exact claims residue in both directions | Correctly carried forward |
| Manual check: R26 vs NFR-design review R-2 | R26 labels drift guard, requires test name and docstring label | Correctly carried forward |
| Manual check: V82/E31/V71 bookkeeping vs group L steps | Two bookkeeping rules stated explicitly; enforced by "green after" | Captured |
| Manual budget arithmetic: 663 + 331 + 59 | 1,053 s; check 61 child 392 s vs 1,500 s timeout | Sound |
| Manual check: CG1–CG8 vs team.md squash-merge and trunk rules | Consistent; tree equality check handles the squash correctly | Consistent |
| Manual check: five designer contradictions | All five resolved within decided scope; none require human | Sound |

### Summary

The infrastructure-design is thorough, internally consistent, and implementable without architectural guidance beyond the document. Every negative control is designed through an independent route or a non-vacuous planted case, the NFR-design review carry-forwards (R17 for R-1, R26 for R-2) are correctly honoured, the budget calculation is arithmetically sound, the CG procedures are consistent with the team's squash-merge and trunk rules, and all five designer-noted contradictions in the Assumptions section are soundly resolved within already-decided scope. Two advisory Minor findings are noted: a documentation clarity issue on the V12 multi-phase literal update, and an acknowledgement of the tight CG7 margin (already architecturally accommodated by the stop-and-ask gate).
