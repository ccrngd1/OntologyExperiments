**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Iteration:** 2

### Summary

All four blocking findings from iteration 1 are resolved. I confirmed each one with my own probes, and with fresh ones where a fix invited a new attack. F1, F3 and F7 are also resolved. No repair moved the problem to another place. Nothing I found breaks a guarantee.

The remaining findings are for the human at the gate. The most important is that frozen contract `C13` has been widened. There is also one narrow gap in the tokeniser, which I demonstrate below.

What I re-ran myself, with no-write flags:

- Full default suite: **367 passed, 2 deselected in 387 s**.
- `ruff check` and `ruff format --check` are clean. `mypy` reports no issues in 39 source files.
- Check 1 (`confinement-verification.py`) exits 0 with **17/17**.
- The traceability sensor passes with `findings_count: 0`. Its input file's sha256 did not change.
- The manifest lists 22 writes, and all 22 exist. The files modified since iteration 1 (`governed.py`, `question.py`, `__init__.py` and six test files) are all among them.

The withdrawn deviations are gone from the code. `_record_in_scope` no longer exists. `ROOT_CAUSE_LABEL` survives only in prompt text (`governed.py:190`, `question.py:36-41`) and in the ungoverned extractor. No check reads it.

My new probes are under `/tmp/cgrev2/`. A before/after stat walk of the workspace differs only in framework session files and the `.ruff_cache` mtime.

### Findings

**Status of the iteration-1 findings**

- **B1: resolved.**
  - With the unchanged `/tmp/cgrev/probe_mut.py`:
    - a probe that ignores `access_mode` now fails only check 5;
    - one that ignores `enable_external_access` fails only check 4;
    - one that ignores `lock_configuration` fails only check 6.
  - `_one_setting_off` (`tests/harnesses/test_confinement_probe.py:141-151`) asserts both the exact observed triple and that exactly one setting differs. The controls therefore cannot drift back to two differences.
  - Check 5 still shows that `CREATE TABLE` succeeds after the lock. Check 4 still shows that `glob('/*')` reaches the host.
- **B2: resolved for every shape I reported.**
  - `/tmp/cgrev/v1probe.py` now rejects each of these at check 1 with the exact token: `-3.3%`, `-3.3`, `[9.0%]`, `quarter:9.0%`, `.5%`, `US$4.7M`, `$$4.7M`.
  - Fresh probes also reject `€4.7M` (as `4.7`), `delta=-3.3`, `(-3.3)`, `-3.3pp`, `4.7e6`, `11.2 %` (a separated percent sign is stricter, and correct), `rate—11.2%`, and `X-11.2%` (the sign is dropped, but `11.2%` is still a figure).
  - A percentage or currency token cannot be disguised as an identifier. The residual gap is bare numbers only; see N2.
- **B3: resolved.**
  - `ceiling.py` now raises `GovernedTurnCeilingExhausted` (`governed.py:1094-1098`), and nothing is appended.
  - On the canonical question:
    - no root cause is rejected at check 4;
    - a refusal-shaped answer is rejected at check 2 (`governed.py:759-762`);
    - a wholly unmarked causal answer is rejected at check 2.
  - The label variants (`Root cause -`, `ROOT CAUSE:`, `The cause is`) are all rejected at check 4, because detection now reads the claim set (`governed.py:787-804`) and not a label.
  - `run()` passes the literal `CANONICAL_QUESTION`, so the default path is always strict. For the one routing weakness, see N3.
- **B4: resolved.**
  - `/tmp/cgrev2/scope2.py` covers three tool orders: rate-first, money-first and policy-first. In all three:
    - the root-cause claim carries `4.2` and `lin-first_pass_line_denial_rate-4.2-…`;
    - prose, claims and reference block are identical;
    - there is **one distinct digest**.
  - The original `scope_probe.py` still prints `1.0`. As the summary says, that is because it looks the claim up by the tool-order marker, which renumbering reassigns. It is not a regression.
  - `governed_metric_record` (`governed.py:509-535`) fails closed. If the governed metric was never retrieved, or was retrieved with two provenances, the claim is not emitted and check 2 fails the run.
- **F1: resolved.**
  - `SD1_CLIENT_ERROR_ROWS` and `SD1_NON_CLIENT_ERROR_ROWS` (`tests/harnesses/test_transport.py:203-225`) are literals. I cross-checked them row by row against `security-design.md:92-95`.
  - `/tmp/cgrev/t13.py`, which deletes four codes, now fails check 13.
- **F3: resolved.** `question.py` carries the reworded question.
- **F7: resolved.** `GovernedAnswerRejected.prose` is set (`governed.py:285-289`).
  - One detail: it carries the *renumbered* prose, not the model's verbatim text. That is adequate for a diagnostic.

**The renumbering repair, checked specifically**

`render_markers` (`governed.py:569-591`) is a bijection. It is built from the prose's first-appearance order, and one mapping is applied to all three places:

- the prose, in a single simultaneous `re.sub`, so there is no chained renumbering;
- the evidence keys;
- `ToolEvidence.marker`.

Claims and the reference block are then derived from the renamed evidence. So marker-to-result binding is preserved exactly.

I tried to launder a check 5 failure through it: the rate figure placed on the money marker and the money figure on the rate marker, under tool order. It is still rejected: `V1 check 5 failed: the figure '10.6%' marked [1] is not what that tool result presented ('$0.0M')`. A bracketed number that is not a marker (for example `[2025]`) becomes a dangling marker, and check 2 fails it.

**Findings for the human (none blocking)**

- **N1 (human decision): frozen contract `C13` is widened.**
  - `answer()` now returns `GovernedAnswer` or `GovernedRefusal` (`governed.py:1050`). The frozen text in `contract-summary.md:1232-1250` still says `-> "GovernedAnswer"`.
  - I judge the widening **necessary**. `C14` requires U7 to report `observed: refused / answered / error`. The only other way to do that would be to type a refusal as an answer with an empty claim set, and that is exactly the ambiguity B3 removed.
  - It is **declared honestly**, in deviation 9 and under Assumptions.
  - **Nothing built consumes it yet.** A search finds `answer(` only in this unit's own tests. U7 is unbuilt, and `run()` still returns `tuple[GovernedAnswer, ...]` for U9.
  - The contract table (`contract-summary.md:48`) lists U6 as owner. Even so, a frozen contract's text should not change by a unit's own declaration. The human should approve the widening at this gate, and the `C13` text should be amended so U7 is built against the real signature.
- **N2 (should fix later): a bare number glued to a word, or joined to it by `-` or `:`, still escapes check 1.** The exclusion is exactly as declared ("part of an identifier"), and percentage and currency tokens are unaffected. Still, `/tmp/cgrev2/tok.py` shows each of these producing **no figure token**, and `is_refusal` returns True for them:
  - `It costs USD4.7M.` (a realistic ISO currency-code form; `USD$4.7M` and `EUR 4.7M` are caught)
  - `The rate-11.2 points above baseline.`
  - `denials:11.2`
  - `Denials were v11.2 percent.`

  On the canonical path this is a cosmetic leak, not a false provenance: there is no marker, so no claim is created and the other checks still apply. On U7's path it matters more. `is_refusal` would score `It costs USD4.7M.` as a refusal. A cheap tightening would be:
  - treat a three-letter uppercase currency code as a currency prefix;
  - treat a decimal number after a joiner and a lowercase word (`rate-11.2`, `denials:11.2`) as a figure, leaving uppercase or code-shaped prefixes (`CARC-197`, `UMP0002:1.0`, `NC-2026-03`) excluded.

  `v4.2` is the hard case and would need an explicit version-prefix rule.
- **N3 (minor): `answer()` decides whether a question is canonical by exact string equality** (`governed.py:1061`).
  - `CANONICAL_QUESTION + " "` or `.lower()` routes to the relaxed evaluation path. An answer with no root cause is then returned as a `GovernedAnswer`, and a refusal to the canonical question as a `GovernedRefusal` (`/tmp/cgrev2/b3.py`).
  - Only code can reach this, not the model, and the default `run()` is strict. But U7's authored set could legitimately contain a paraphrase of the canonical question.
  - Suggestion: compare after whitespace and case normalisation, or refuse such a question in `answer()` and point the caller at `run()`.
- **N4 (minor, inherent): check 4 proves a cited root cause exists. It cannot prove it is the only causal statement.**
  - This canonical answer passes: `…Riverside is missing authorizations [2] under the policy [3]. The real root cause is a billing-vendor outage at Lakeside.`
  - The last sentence has no figure and no marker, so no check sees it. A structural check cannot close this without reading meaning, and that is the correct trade after B3.
  - It should be stated plainly in U9's rendering or the README rather than implied away.
- **N5 (minor): the run record's `answer_value` and the rendered `GovernedAnswer.prose` now differ in their marker numerals.**
  - `answer_value=final.text` (`governed.py:1125`) keeps the model's verbatim prose, whose markers are numbered in tool-call order. The in-process answer, the reference block and the digest use first-appearance numbering.
  - That is acceptable for audit: the record holds exactly what the model said, and `entities.md:131` defines the digest over the *rendered* prose. But the record alone does not let anyone resolve its markers, because the transcript is not persisted.
  - U8 must therefore assert VC-2 on `prose_rendering_digest` from `C16`, never on `answer_value`. That should be written into U8's plan.
- **N6 (minor): a `GovernedRefusal` is appended to the run record as `outcome_kind: answered`** (`governed.py:1119-1126`). The distinction exists only in the returned type. That is enough for U7's `C14` file, but a reader of the scoring run's record cannot tell refusals from answers.
- **N7 (observation): an absence-finding claim's reference entry cites the governed metric's policy, not the policy co-cited in its sentence.**
  - In the probe, claim `[3]` carries `citation:UMP0000:1.0`, while the policy marker `[4]` beside it is `citation:UMP0002:1.0`.
  - This is what `BR5.9` specifies: missing parts come from the metric record. But a reader of the reference block may expect the root-cause entry to name the policy the root cause rests on.
  - U9's rendering should make the distinction clear, or the human may prefer binding the policy part to the co-cited citation.
- **Already with the human, not re-flagged:** F2 (seed 42), F4 (`$0.0M`), L1/L2 not run.

**Deviations re-judged**

- Deviations 1–7 and 10–12 hold as I judged them in iteration 1.
- Deviation 6 is now resolved by the human's rewording.
- Deviations 8 and 9 are withdrawn in the code as well as in the summary.
- The asymmetry between the two harnesses at the turn ceiling is sound, and should stay:
  - the ungoverned ceiling records whatever prose exists as a data point in the distribution;
  - the governed ceiling fails the run loudly, as `V1` failures do.
