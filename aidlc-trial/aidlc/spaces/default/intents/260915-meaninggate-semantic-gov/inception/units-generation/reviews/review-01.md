**Reviewer:** aidlc-architecture-reviewer-agent

**Iteration:** 1

**Verdict:** NOT-READY

Advisory review of `unit-of-work` for stage units-generation. Two reviewer passes are recorded here. The
stage's declared budget is one pass and the conductor dispatched a second before checking that budget — a
conductor error, recorded rather than hidden. Both passes appear below because the second found three
Major defects the first did not, and suppressing it would discard real findings.

The verdict is what the reviewer returned on its last pass. Every finding from both passes was
subsequently resolved and the resolutions are recorded below, but no third pass was available to confirm
them, so the verdict is not upgraded on the conductor's own say-so. Being advisory, it informs the
human's approval decision rather than blocking it.

### Pass 1 — eleven findings, all resolved

| ID | Severity | Subject | Resolution |
|---|---|---|---|
| F-01 | Critical | Evaluation-set run cost undefined; roughly 50 extra model calls against `FR9.3`'s twenty-three | Human decision: separate opt-in, marker-gated scoring command. Default stays at twenty-three. |
| F-02 | Critical | U8's definition of done needed a credentialed artifact, unreachable in a clean clone | Check reports `SKIPPED` when the artifact is absent; U9 prints a no-run-recorded line. |
| F-03 | Major | Freeze mitigation keyed to a path `FR12.1`'s rename destroys | Exclusion covers both paths and `mypy`; pin ordered before the rename per `AC9.5.1`. |
| F-04 | Major | The tolerance rationale was unsound: ordering is asserted separately, so a wider band cannot permit a swap | Replaced with `ADR-017`'s recorded reason; band restated as a shape check; `VC-3` and `team.md` added to corrections owed. |
| F-05 | Major | U2's stated reason for existing false for two of its three members | Rewritten: one genuinely shared component plus two placed for cohesion. |
| F-06 | Major | The cross-cutting question's avoided cost was incurred anyway once R-01 was fixed | Recorded in assumption A4. |
| F-07 | Major | An eighth report section fails `AC4.1.7`, `FR9.2` and the seven-literal header type | Human decision: fold into the existing `VERIFICATION` section. |
| F-08 | Minor | The `packaging` consumer row said "all" while the block declared two dependents | Six edges added; block now 27 edges, mermaid extended to match. |
| F-09 | Minor | One unit edge has no component-level edge behind it | Derivation rule restated in three parts; that edge called out as a schema-and-engine contract. |
| F-10 | Minor | An assumption cited an INVEST note that names the harnesses, not the foundations unit | Reason restated accurately. |
| F-11 | Minor | Two sentences crossed into sequencing advice | Reframed as a constraint citing `AC9.5.1`. |

Verified clean in pass 1: edge-block arithmetic, the component-to-unit projection (16 cross-unit pairs,
all present), traceability (28 of 28), the reference-spike figures and digest, and the constraint-ID
spot-check except `VC-3`.

### Pass 2 — seven findings, all resolved

| ID | Severity | Subject | Resolution |
|---|---|---|---|
| N-01 | Major | The post-rename path the F-03 fix excludes is named nowhere, so the entry could be a silent no-op | Exclusion written as a glob or directory; `FR12.2` cited as the plainer authority; the editor and pre-commit gap recorded as unenforced. |
| N-02 | Major | A routinely skipped check on the default path with no stated effect on exit status; read literally, `AC3.4.4` makes a clean clone exit 1 | Failed-check count counts failures only; exit 0 withheld only by a failure; the `AC3.4.4` wording correction recorded as owed to User Stories. |
| N-03 | Major | A claim that clone-and-run needs no credentials is false and could license stubbing a live call | Replaced: the test suite and the model-free command need none; the full run needs them and fails informatively per `FR9.8` and `AC4.3.1`. |
| N-04 | Minor | An assumption called one edge the only non-catalogue edge; there are three plus eight packaging edges | Corrected to "one of the three declared edges". |
| N-05 | Minor | An assumption said the two available merges were taken, while U2 documents two more | Corrected to name them and why they were declined. |
| N-06 | Minor | Two pre-rewrite sentences in U2 and U9 contradicted the F-05 rewrite | Both now point at U2's corrected paragraph. |
| N-07 | Minor | Stale one-liners in Sources and the `US9.5` cross-cutting bullet | Both corrected. |

Verified clean in pass 2: no fix introduced a structural error (27 YAML entries, 27 mermaid arrows,
identical sets, still acyclic, transitive reduction still exactly nine); the F-05 rewrite is accurate and
does not overcorrect; the F-07 fold collides with no criterion governing the verification section's
content, and the interaction specification already specifies a skipped state for a check row; and nothing
in the F-01 resolution contradicts `FR11.1` through `FR11.4`, `FR9.3`, `FR4.4` or `US3.5`'s INVEST note.

### Carried to the human, not resolved here

1. `AC3.4.4`'s exit-zero wording is now satisfied by interpretation rather than by its text. Grounded in
   the interaction specification's rule that the reported and skipped tokens are not "not passed", and in
   `AC3.6.2`'s precedent. Tightening the criterion instead is an amendment owed to User Stories.
2. The post-rename module name does not exist. U1's guard is a glob because no artifact fixes that name;
   whoever chooses it owes U1 the name.
3. The lint exclusion binds `ruff` and `mypy` only — not an editor's format-on-save, not a pre-commit
   hook. Recorded in the same spirit as `DC-1`'s unenforced status.
4. Ten corrections are now owed downstream, up from seven: `VC-3` and the affirmed testing posture both
   still carry the wider band where the artifacts carry the narrower one, and `AC3.4.4`'s wording is the
   third addition.
