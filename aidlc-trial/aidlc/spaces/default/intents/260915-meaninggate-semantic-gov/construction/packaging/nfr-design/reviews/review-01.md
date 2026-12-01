**Reviewer:** aidlc-architecture-reviewer-agent

**Iteration:** 1

**Verdict:** NOT-READY

Adversarial review of `security-design` for stage 3.3 NFR Design, unit `packaging`. The reviewer states plainly
that the unit is genuinely thin and that the artifact is right to be short rather than padded. Four Major, five
Minor. All were acted on during Bolt 1's code generation, and two of the repairs uncovered defects the review
itself had not found.

### The finding that reached outside this unit

`M-4` — **`boto3` was absent from the dependency lock.** `TC-6` and the component catalogue route model access
through `boto3` on the default credential chain, and `ModelClient` declares it an external dependency. But the
tech-stack decision stated `requirements.txt` holds "the twenty exact pins and nothing else", and no pin was
`boto3`. A clean clone would have installed the whole stack and still been unable to reach `FR7` — `LC-2`'s
clone-and-run could not have exercised either harness, and `TC-2`'s absolute pin requirement was unmet for the
one dependency that touches credentials. Nothing upstream had flagged it, including this unit's own NFR
Requirements review.

**RESOLVED in Bolt 1.** The lock was re-frozen in a clean environment and is now 27 pins — 7 direct, 20
transitive. `boto3` 1.42.3 verified by execution: the `bedrock-runtime` client constructs offline with
`invoke_model` and `converse` present, which separates "the SDK is installed" (this unit's job) from "the SDK
can reach the service" (not this unit's job). `test_the_model_sdk_is_pinned` asserts it so the gap cannot
reopen silently.

### Major

`M-1` — `packaging`'s sole stated obligation under `SR-3` could not be written: no upstream artifact names the
disposable warehouse's path, directory, extension or lifecycle. Both verification scripts place it under the
system temporary directory, where the obligation is vacuous.

**Resolved pragmatically.** `.gitignore` now excludes `*.duckdb` and a `meaninggate-warehouse/` directory, so
the exclusion is in place whichever way `synthetic-data` decides at Bolt 4. Recorded as defensive rather than
authoritative — Bolt 4 still owns the decision, and the entry costs nothing if the file lands outside the tree.

`M-2` — the claim that the credential grep was "the only one of the four that `packaging` can actually falsify"
was false. `git check-ignore` verifies every `.gitignore` obligation in-unit, and `C2`'s only `must_exclude` —
the virtual environment, an explicit Bolt 1 definition-of-done clause — **was failing at the time of review**.

**Resolved.** Two tests now assert all six cases in both directions: the environment, bytecode and warehouse are
excluded; the run record, the ground-truth manifest and the reference implementation are not. The negative half
is the point, per the affirmed every-gate-gets-a-negative-control rule — asserting only the exclusions would
pass against a `.gitignore` that also hid the project's only per-iteration evidence.

`M-3` — `FR12.2` and `AC9.5.1` were marked `OK` against a historical mention rather than against `C2`'s
`protected_paths` exclusion, which the design never designed or verified.

**Resolved, and the repair exposed a defect this review had not found.** The exclusion is now in
`pyproject.toml` for both `ruff` and `mypy`, at the current root path and a post-rename glob. Testing it then
showed `extend-exclude` is **bypassed when the file is named explicitly**: `ruff check six-denial-rates.py`
inspected the frozen file and reported 17 issues, and `ruff format six-denial-rates.py` would have **rewritten
the very file `FR12.2` exists to protect**. A directory scan honoured the exclusion; an explicit path did not.
`force-exclude = true` closes both cases, and the pinned stdout digest still matches `096eb20d…`, so nothing was
lost. Until this was tested the guard was only half a guard.

### Minor

`m-5` — the shipped `.gitignore` is 86 lines inside a framework-managed block already carrying broad patterns,
and the design did not say where this unit's entries go. **Resolved:** appended after the `END AI-DLC:gitignore`
marker so regeneration cannot clobber them, with the no-wildcard rule scoped to this unit's own additions.

`m-6` — the ground-truth manifest was never named, silently resolving the open `OQ3` in the committable
direction. **Resolved:** named explicitly as deliberately not ignored, with `OQ3` recorded as still open and
owned elsewhere.

`m-7` — the no-wildcard rule has a human decision behind it (practices-discovery `Q5` answered `D`, declining
all three enforcement mechanisms) and describing it as an unbacked judgement understated it. **Resolved:**
`Q5 -> D` is now cited in `.gitignore` itself, where a later tidy-up would encounter it.

`m-8` — `SR-3` is largely correction history around one line of design, and the history is already recorded
upstream. **Accepted rather than trimmed:** the history is what stops the superseded claim being reinstated by
someone who reads only the current text.

`m-9` — three `Deferred` rows exist, not four, and `DC-1`'s `OK` should be qualified so it is not read as
"controlled". **Accepted.**

### Checked and clean

`stack-verification.py` ran green — 21 assertions, exit 0 — and the reviewer reproduced both directions of
`SR-3` independently, including the sentinel file being overwritten under a plain read-only connection and
surviving under the five-setting lockdown. Every `SR-3` claim and the `A1` RESOLVED verdict, including the
`VC-7` temp-object point, is backed by executed evidence.

The `C-1` propagation into `SR-3` is accurate: `.gitignore` correctly demoted ("a `COPY TO` does not care what
is ignored"), protection correctly attributed to the connection configuration in `harnesses`, and the residual
claim the right size. No other section still reasons from the superseded requirement — `SR-1` rests on `DC-1`'s
lack of a mechanical guard and `SR-4` on `C6`'s closed field list, neither on connection behaviour. `SR-1`'s
no-wildcard rule and `SR-4`'s do-not-exclude-the-run-record rule are mutually consistent. Bolt numbering is
right. No contradiction with `C2`, whose single `must_exclude` this design's list is a superset of.
`traceability.json` is well-formed — ten upstream identifiers, ten matching rows, no duplicates, no orphans —
though the `SR-*` labels are prose section names rather than registry identifiers, so an automated cross-artifact
resolver will not resolve them.
