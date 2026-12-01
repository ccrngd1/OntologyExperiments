# Build and Test Results

**Run:** 4. **Outcome: PARTIAL — the clean-clone verification PASSED, the live run FAILED.** The
Build-and-Test loop-back ladder is **exhausted at 3 of 3**, so this run does not exit into a fourth
loop-back. The decision returns to the human.
**Source under test:** `main` at `8050940` (`gate-revision-5-case-sensitive-label`), clean working tree.

Runs 1, 2 and 3 are kept below, unchanged. The `## Loop-Back Log` is append-only.

## Run 4 (2026-10-07)

### What passed

Two clean clones of `8050940`, each a fresh `git clone` into `/tmp`, a fresh virtual environment, and only
the commands `README.md` documents:

| Check | Python 3.12.13 | Python 3.11.15 (the floor) |
|---|---|---|
| `python3 -m venv .venv` then `pip install -r requirements.txt` | exit 0 | exit 0 |
| `pip check` | No broken requirements found | No broken requirements found |
| `python -m meaninggate --model-free` | exit 0, 162 s | exit 0, 176 s |
| `python -m meaninggate.six_definitions` | exit 0, 10 s | exit 0, 11 s |
| `python -m pytest -q` | **781 passed, 6 deselected**, 936 s | **781 passed, 6 deselected**, 960 s |

`LC-2` holds on both interpreters: a clean clone, the documented install, and the documented commands work
with no undocumented manual step. The six deselections are the `live_model` markers, so the everyday run
needs no model access, no credentials and no spend.

The live run's three model-free stages also passed: the world generated at 39,903 lines, the warehouse built
at 39,903 rows, and the ontology validated with **0 violations**.

### What failed, and why it is the fifth instance of one defect class

The live run reached stage 4, the governed harness, and was refused on its first governed run:

```
ERROR: the governed answer was rejected at stage 4, the governed harness by
output check 1: the figure '4.2' has no marker
```

The prose the model wrote:

> **Rate:** The first-pass line denial rate is 12.6% [1]. This is the governed definition
> (first_pass_line_denial_rate version 4.2). It leaves out reversals and duplicates and doesn't count
> patient responsibility as a denial.

**The refused figure is the metric version number.** Measured at the tokeniser's own matched position rather
than by re-searching the text — the discipline this project adopted after the loop-back-2 misdiagnosis:

```
pos=115  figure='4.2'  context='ss_line_denial_rate version 4.2). It leav'
```

This is a fifth instance of the class behind all four previous live failures: **the check enforces something
the prompt never asks the model for.** A version identifier is not a quantity claim, and nothing in
`GOVERNED_CONSTRAINTS` asks for one to be cited.

**What makes this instance different, and worse:** the project's own requirements invite the behaviour the
check refuses. `VC-6` requires every governed claim to resolve to a metric version, a graph path, a policy
citation and a lineage identifier. Naming `first_pass_line_denial_rate version 4.2` is the model satisfying
that requirement in prose — and check 1 refuses the answer for it. The five gate revisions all worked on
check 4's labelled-sentence reader and on check 1's *marker adjacency*; none examined what check 1's figure
**tokeniser** admits as a figure in the first place.

### Honest limits of this diagnosis

- An isolated probe of `_FIGURE` plus `_FOLLOWING_MARKERS` also reported `12.6` as uncited, which the live
  run accepted. So that probe does not faithfully reproduce check 1's marker matching, and it is not evidence
  about anything except the position of `4.2`. The authoritative facts are the harness's own refusal message
  and that position.
- The answer was recorded as an error iteration **without its prose**, by design. The prose above is from the
  run's diagnostic display, preserved at `evidence/live-run-4-raw.txt` rather than left in `/tmp`, because
  run 2's equivalent was lost to a host restart.
- The governed harness also surfaced a genuine finding of its own in that answer, unrelated to the refusal:
  it flagged that the rate and dollar results cite `citation:UMP0000:2.1` while the policy search returned
  `citation:UMP0002:2.1`, and asked for confirmation that these are the same policy. That is the governed
  agent behaving as intended.

### Targets still Unverified

Unchanged by this run, and never weakened or marked met: `VC-1` (zero diff), `VC-2` (run-to-run identity),
`VC-5`/`OC-1` (at least 20 distinct ungoverned calls), `NFR7.2` (the thesis outcome), `TC-5` (identical model
and temperature on both harnesses). The live run did not reach the ungoverned harness, so no distribution was
produced and no contrast exists.

### Ladder status

**Exhausted: 3 of 3 loop-backs used** (2026-10-01, 2026-10-02, 2026-10-05). The five gate revisions of
2026-10-06 and 2026-10-07 were Request Changes inside code-generation and consumed none of the bound. Per the
standard this stage set for itself, there is no fourth automatic repair: the finding is recorded and the
decision returns to the human.

## Run 3 (2026-10-05)

### What this stage fixed first

Both items carried from the code-generation gate by human decision on 2026-10-05.

| Item | Result |
|---|---|
| A note I wrote in run 2 said the suite was 720; loop-back 2 made it 724. | **Closed.** The note now reads 724, and says 720 was the figure when it was written. |
| The section-reference rule is syntactic, which the harnesses reviewer raised as R-4 and the human accepted. | **Closed.** A comment at the branch records that the bound is syntactic, gives `section 15.2` as the escaping shape, and warns that narrowing the immune types (percentage, currency) would widen this hole. |

### Build, tests and clean clones

| Step | Environment | Result |
|---|---|---|
| Whole default selection | workspace, CPython 3.12.13 | **724 passed, 6 deselected**, 0 failed |
| `ruff check`, `ruff format --check`, `mypy`, `mypy --python-version 3.11` | workspace | **All clean** |
| Clean clone of `0fbc483`, new venv, documented install | `/tmp`, CPython **3.12.13** | **Passed.** `pip check` clean; model-free exit 0 in 161 s; six-rate exit 0 in 11 s; **724 passed, 6 deselected** in 954 s |
| Clean clone of `0fbc483`, new venv, documented install | `/tmp`, CPython **3.11.15** | **Passed.** `pip check` clean; model-free exit 0 in 173 s; six-rate exit 0 in 11 s; **724 passed, 6 deselected** in 976 s |

`LC-2`, `runner/NFR9.1` and `NFR10.2` are met by execution on both interpreters, for the third run in a
row. The six-rate command is 11 s against its 60 s bound.

### The live run: FAILED at check 4, having passed check 1

**Both earlier repairs are confirmed against the real provider.** The run reached stage 4, made real calls
to Opus 5.5 with no temperature, and the governed agent's answer passed output check 1 — the check that
stopped run 2. The header reads `Temperature: unset`.

**It then failed at output check 4, and the fault is this repository's, not the model's.**

- The run printed: `ERROR: the governed answer was rejected at stage 4, the governed harness by output
  check 4: the root-cause claim [3] cites no policy citation in its sentence`.
- **What the prompt tells the model** (`CAUSAL_CLAIM_CITATION_CLAUSE`, `governed.py:221-225`): "Cite every
  causal claim: state the cause in one sentence beginning 'Root cause:' and follow it with the marker of a
  graph finding and the marker of a policy citation."
- **What the model wrote:** `Root cause: Health system HS0007 didn't submit the prior-notification requests
  its contract requires for the advanced imaging cohort, so those lines were denied under CARC-197 [3]
  [4].` One sentence, the required opening, a graph-finding marker and a policy-citation marker. It obeyed
  the instruction exactly.
- **What check 4 actually enforces** (`governed.py:941-951`): for each claim whose evidence carries an
  absence finding, some OTHER claim with a byte-identical `claim_text` must carry a policy citation. It
  never reads the prose sentence at all. A model that registers one claim per marker — each with its own
  text — can never satisfy it, however perfectly it follows the prompt.
- **Why no test caught this.** `tests/harnesses/test_governed_surface.py:705-726` builds every planted
  claim with `claim_text=prose`, so all claims share identical text, which is exactly the shape check 4
  demands; and it passes `require_root_cause=False`, so check 4's positive path is not exercised there at
  all. The fixture encodes a shape no real model produces.

**This is the third live failure and all three are one class of defect:** an output check whose
implementation is stricter than, or different from, the English contract the prompt states, verified
against synthetic fixtures rather than real model output. Run 2's was a bare section number read as a
claim quantity; run 3's is a sentence-level rule implemented as claim-text equality.

### Target verification matrix, run 3

| Target ID | Source | Expected | Actual | Evidence | Owning Stage | Verdict |
|---|---|---|---|---|---|---|
| `TESTED-404` | the nine units' NFR artifacts, Testing Contracts and `cicd-pipeline.md` | every named test passes | 724 passed, 0 failed, in the workspace and in both clones | three full runs at `0fbc483` | build-and-test | Met |
| `LC-2`, `runner/NFR9.1` | runner `nfr-requirements` | a clean clone installs and runs on 3.12 and 3.11 | both passed | the two clean clones | build-and-test | **Met** |
| `runner/NFR10.2` | runner `nfr-requirements` | the suite is green on 3.11.15 | 724 passed | the 3.11.15 clone | build-and-test | **Met** |
| `runner/NFR9.6`, `AC1.2.4` | runner `nfr-requirements` | the six-rate command within 60.0 s | 11 s on both interpreters | the two clean clones | build-and-test | **Met** |
| `TC-5` | constraint register | the same model and temperature on both harnesses | the header shows `unset`, and the governed harness made real calls under it; the ungoverned harness was never reached | the live run record | build-and-test | Unverified |
| `VC-1` | constraint register | the governed answer diffs to zero against the manifest | not reached: no verification ran | the live run record | build-and-test | Unverified |
| `VC-2` | constraint register | the governed answer is identical across three runs | not reached: run 1 of 3 was rejected | the live run record | build-and-test | Unverified |
| `VC-5`, `OC-1` | constraint register | at least 20 distinct ungoverned calls, as a distribution | not reached | the live run record | build-and-test | Unverified |
| `NFR7.2` | runner `nfr-requirements` | the thesis outcome is decided and reported | not reached | the live run record | build-and-test | Unverified |
| `NONE-36` | the run-1 inventory | an executable check exists | no check exists for these 36 | run 1's inventory | build-and-test | Unverified |
| `TIMING` (`NFR9.4`, `NFR9.7`, `NFR9.8`; ontology `NFR9.3`) | per-unit `nfr-requirements` | the stated budgets | not re-measured on this run | — | build-and-test | Unverified |

Five live-dependent targets stay `Unverified` for the third run. None has been weakened, and none is
recorded as met on a partial run.

## Run 2 (2026-10-02)

**Outcome: FAILED into loop-back 2.**
**Source under test:** `main` at `9f29370` (`loopback-temperature-unset`), plus one uncommitted test
added in that stage run.

### What this stage fixed first

Two items were carried in from the code-generation gate by human decision on 2026-10-01.

| Item | Result |
|---|---|
| The surviving mutation in the scoring command's header. Loop-back 1 changed that line, and "always show the default temperature" passed the whole suite because only the full run's header was asserted. | **Closed.** `tests/runner/test_scoring.py::test_the_scoring_header_shows_the_temperature_that_was_configured` asserts `Temperature: unset` on the scoring path, with a negative control that the default must not appear. Proved against the mutation: the test FAILS on a rebuilt copy carrying it, and passes on the real code. |
| The verification unit's code summary quoted pre-loop-back counts in its body. | **Closed.** A note at the top of that body states the figures are this unit's own delivery, points to the runner summary for the current totals (720 passed, 123 unit tests), and records the budget raised to 150 s and measured at 133.1 s. Per-check results in that body still hold. |

### Build and tests

| Step | Environment | Result |
|---|---|---|
| Whole default selection | workspace, CPython 3.12.13 | **720 passed, 6 deselected**, 0 failed, 952.5 s |
| `ruff check`, `ruff format --check` | workspace | **Passed.** 370 files formatted |
| `mypy`, and `mypy --python-version 3.11` | workspace | **Passed.** No issues in 93 source files, both passes |
| Clean clone of `9f29370`, new venv, documented install | `/tmp`, CPython **3.12.13** | **Passed.** `pip check` clean; model-free exit 0 in 163 s; six-rate exit 0 in 11 s; **719 passed, 6 deselected** in 952.4 s; packaging 8 passed |
| Clean clone of `9f29370`, new venv, documented install | `/tmp`, CPython **3.11.15** | **Passed.** `pip check` clean; model-free exit 0 in 172 s; six-rate exit 0 in 11 s; **719 passed, 6 deselected** in 967.8 s; packaging 8 passed |

The clones report 719 where the workspace reports 720, because a clone tests the committed tree and the
new scoring test is not yet committed. That is the whole difference.

### The live run: FAILED at stage 4

Command, from the 3.12.13 clean clone:
`MEANINGGATE_MODEL_IDENTIFIER=global.anthropic.claude-opus-5-5 MEANINGGATE_MODEL_REGION=us-east-1
MEANINGGATE_MODEL_TEMPERATURE=unset python -m meaninggate`

**Loop-back 1's repair is confirmed by the real provider.** The run got past the failure that caused
loop-back 1: it generated the world, built the warehouse, validated the ontology with 0 violations, and
reached the governed harness, which made real calls to Opus 5.5 with no temperature. Separately, one
minimal probe through the fixed transport returned `OK` from that model. The temperature defect is fixed.

**It then stopped for a different reason, and the reason is a defect in this repository, not the model.**

- The run printed: `ERROR: the governed answer was rejected at stage 4, the governed harness by output
  check 1: the figure '2.1' has no marker`.

> **CORRECTION, 2026-10-02.** The first version of this section named the wrong cause. It said the
> rejected figure was the `2.1` in `$2.1M [2]`, a money amount whose magnitude suffix separated it from
> its marker. **That was wrong**, and the error was mine: I printed the context around
> `prose.index('2.1')`, the FIRST occurrence of that substring, rather than around the position the
> tokeniser actually matched. The loop-back-2 developer independently showed the quoted sentence passes
> check 1 (with the `$` adjacent, the tokeniser absorbs the `M`, so the token is `$2.1M` and `[2]` follows
> it), and reconstructed four other candidate forms. Those were also wrong. The saved live output, which
> the developer believed was gone, was still on disk, and re-measuring it against the matched positions
> gives the real cause below.

**The real cause, measured from the saved live output.** The agent wrote:

> The utilization-management policy, citation:UMP0002:2.1, section 2.1 of MPD0002, says prior
> notification is required for advanced imaging.

- The `citation:UMP0002:2.1` is correctly NOT treated as a figure: the tokeniser already excludes a number
  joined to a word by `:` (`governed.py:276-297`).
- The rejected figure is the bare **`2.1` in "section 2.1 of MPD0002"** — a document section number
  written as prose, preceded by a space and followed by no marker. Check 1 reads it as an uncited
  quantity.
- No money figure was involved. `12.6% [1]` and `$2.1M [2]` are both correctly marked.
- **Confirmed against the fix:** with loop-back 2's magnitude-suffix change applied, the recorded prose
  still fails at the same figure. That change therefore does not unblock the live run; it closes a
  separate latent gap, which is why it was kept.
- The human decided on 2026-10-02 to treat a document-section reference as provenance rather than a claim
  quantity, scoped so that a real claim figure following a reference still needs its own marker.
- Cost: one governed iteration, 17,432 tokens, recorded as a single error outcome with `retry_attempts: 0`.
  The run record ends without a completion, which is the designed record of a stopped run.
- No verification ran, so `VC-1`'s zero diff, `VC-2`'s run-to-run identity and the ungoverned
  distribution are all still unmeasured.

### A finding the live run surfaced, which is NOT a defect

The governed agent did something better than answer: it named the limits of what it could answer.

- The question asks for "the allowed-dollar exposure". The warehouse carries `CHG_AMT`, `PD_AMT` and
  `PAT_RESP_AMT`, and no allowed amount; no metric measures allowed dollars.
- The agent said so, gave the charged figure instead, and labelled it: "This is the charged amount on
  first-pass denied lines, not the allowed amount. None of the available metrics measures allowed
  dollars, so I can't give you an allowed figure."
- It also flagged that no tool restricts a metric to outpatient imaging, so the rate it returned may be
  plan-wide rather than imaging-only, and it warned that two citations pointed at possibly different
  documents.
- The ground-truth manifest also uses charged dollars, so the answer and the oracle agree. Only the
  question's wording asks for something the data does not carry.
- **Human decision, 2026-10-02: keep it as designed behaviour and change nothing.** A governed agent that
  names a limit instead of inventing a number is the thesis in action. Recorded here rather than fixed.

### Target verification matrix, run 2

| Target ID | Source | Expected | Actual | Evidence | Owning Stage | Verdict |
|---|---|---|---|---|---|---|
| `TESTED-400` | the nine units' `nfr-requirements/`, `nfr-design/`, Testing Contracts and `cicd-pipeline.md` | every named test passes | 720 passed, 0 failed | the whole default selection at `9f29370` plus the new scoring test | build-and-test | Met |
| `SCRIPTED-7` | packaging checks 4–6, 8, 9; ontology `NFR16.2`; harnesses `NFR1.1` | exit 0 | exit 0 for all seven, re-run in run 1 | run 1's record, source unchanged since | build-and-test | Met |
| `runner/NFR9.1`, `LC-2` | runner `nfr-requirements` | a clean clone installs and runs on 3.12 and 3.11 | both passed | the two clean clones above | build-and-test | **Met** |
| `runner/NFR10.2` | runner `nfr-requirements` | the suite is green on 3.11.15 | 719 passed | the 3.11.15 clean clone | build-and-test | **Met** |
| `TC-5` | constraint register | the same model and temperature on both harnesses | not reached: the run stopped in the governed harness before the ungoverned one ran | the live run record | build-and-test | Unverified |
| `VC-1` | constraint register | the governed answer diffs to zero against the manifest | not reached: no verification ran | the live run record | build-and-test | Unverified |
| `VC-2` | constraint register | the governed answer is identical across three runs | not reached: run 1 of 3 was rejected | the live run record | build-and-test | Unverified |
| `VC-5`, `OC-1` | constraint register | at least 20 distinct ungoverned model calls, reported as a distribution | not reached | the live run record | build-and-test | Unverified |
| `NFR7.2` | runner `nfr-requirements` | the thesis outcome is decided and reported | not reached | the live run record | build-and-test | Unverified |
| `NONE-36` | the run-1 inventory | an executable check exists | no check exists for these 36 | run 1's inventory | build-and-test | Unverified |
| `TIMING` (`NFR9.4`, `NFR9.6`, `NFR9.7`, `NFR9.8`; ontology `NFR9.3`) | per-unit `nfr-requirements` | the stated budgets | the six-rate command measured **11 s** on both interpreters, against its 60 s bound | the two clean clones | build-and-test | `NFR9.6` **Met**; the rest Unverified |

Five live-dependent targets are `Unverified` because the run stopped before they could be measured. None
was weakened, and none is recorded as met on the strength of a partial run.

## Run 1 (2026-10-01)

**Outcome: FAILED into loop-back 1.**
**Source under test:** `main` at `3f24607` (`review-fixes`).

This file records every result the run produced before it stopped. Re-runs choose **Modify**, never Redo, so the `## Loop-Back Log` below survives them.

## Build

| Step | Environment | Result |
|---|---|---|
| Fresh clone of `3f24607`, new venv, `pip install -r requirements.txt` | CPython 3.12.13 under `/tmp` | **Passed**. `pip check` reported no broken requirements. |
| The same | CPython 3.11.15 under `/tmp` | **Install passed**, and `pip check` was clean. Every later step was cut off when the host restarted (see the summary's Known Limitations). |
| `ruff check .`, `ruff format --check .` | workspace, 3.12.13 | **Passed** at `3f24607`. 370 files are formatted. |
| `mypy` and `mypy --python-version 3.11` | workspace | **Passed** at `3f24607`. No issues in 93 source files. |

## Tests

| Command | Environment | Result |
|---|---|---|
| `python -m pytest`, the default selection | workspace, 3.12.13 | **708 passed, 6 deselected**, 0 failed, in 946 s |
| `python -m pytest`, the default selection | clean clone, 3.12.13 | **708 passed, 6 deselected**, 0 failed, in 939 s |
| `python -B tests/order_independence.py` | clean clone, 3.12.13 | **Passed.** The default selection is green under the recorded shuffle seeds. |
| `python -m meaninggate --model-free` | clean clone, 3.12.13 | **Exit 0** |
| `python -m meaninggate.six_definitions` | clean clone, 3.12.13 | **Exit 0**. The timing was lost: the timer used `bc`, which is not installed. |
| The seven design-stage `*-verification.py` scripts | clean clone, 3.12.13 | **All 7 exit 0**: transport, confinement, SHACL formulation, stack, compiler semantics, seed stability, engine |
| `python -m meaninggate`, the full live run | clean clone, 3.12.13, `global.anthropic.claude-opus-5-5`, temperature `0.7`, `us-east-1` | **Exit 1.** Stage 4 stopped on the first governed call. See the failure below. |
| `pytest -m live_model` | not run | Not reached. It was held until the full run passed. |

Coverage is reported, not gated (`team.md` § Testing Posture). No coverage figure was collected on this run.

## Failure Details

### The live full run stops at the first model call

- **Observed.**
  - The run printed `[4/6] Governed harness, run 1 of 3   error: other`, then `model call failed: other ... Configure model access for that model in that region`, and exited `1`.
  - The run record holds one iteration, `outcome_kind: error`, `error_class: other`, `retry_attempts: 0`, with no completion. That is the designed record of a stopped run.
  - Exactly one model call was spent.
- **Root cause, reproduced with one minimal `converse` call.** Bedrock answers `ValidationException: The model returned the following errors: temperature is deprecated for this model.` The same call with no `temperature` succeeds.
  - Probed with temperature `0.7`, one call each:
    - `global.anthropic.claude-sonnet-5`: **rejects** it.
    - `global.anthropic.claude-sonnet-4-6`: accepts it.
    - `global.anthropic.claude-haiku-4-5-20251001-v1:0`: accepts it.
- **Why the code cannot run on these models.**
  - `BedrockConverseTransport.build_request` (`meaninggate/harnesses/transport.py`) always sends `inferenceConfig.temperature`.
  - `ModelInvocationConfiguration.temperature` (`meaninggate/foundations/model_client.py`) is a required decimal string, so there is no way to express "send no temperature".
  - The newest Claude models therefore cannot run MeaningGate at all.
- **A second, smaller defect.**
  - `ValidationException` is absent from the transport's translation table, so it falls through to `other`.
  - The runner then tells the reader to "configure model access", which is wrong: access was granted, and the request was rejected.
  - The fixed text sent the diagnosis in the wrong direction.

## Cross-Unit Coverage

This is a preliminary result. The full verdict is written to `cross-unit-traceability.md` on the passing run.

A mechanical resolution over every unit's traceability chain covered 81 requirement IDs (66 `FR`, 15 `NFR`) and 144 acceptance criteria. It follows three routes: a unit's code-generation trace directly, the unit's design-stage trace and then its code trace, and an `FR` through its stories' acceptance criteria. **30 IDs remain uncovered.** 7 are acceptance criteria, and the 23 `FR`s depend on those criteria through their stories:

- **`AC7.3.7` is not implemented.**
  - U4 recorded it as `Deferred`, "OWED; the warehouse-only best-effort query belongs to the harnesses unit (U6)".
  - No U6 design artifact mentions it, and no module or test implements it.
  - The human decided on 2026-10-01 that loop-back 1 fixes it.
- **`AC1.2.1`, `AC1.2.2`, `AC1.2.4`, `AC3.2.3` and `AC7.1.12` were handed off and never traced by their owner.**
  - U5, U8 and U4 deferred them to U9, U8 or U6, and the owning unit's trace never lists them.
  - Evidence exists for `AC1.2.1` and `AC1.2.4`: `tests/runner/test_default_world.py::test_the_six_rate_command_prints_nothing_run_specific_and_fits_one_screen`.
  - Evidence exists for `AC7.1.12`: `tests/verification/test_reference_pin.py::test_reference_stdout_digest_equals_the_pin`.
  - Evidence exists for `AC3.2.3`: `RunRecord.expected_model_call_count` and the header's planned calls.
  - The traces need to record them.
- **`AC5.1.6` resolves to U3's `BR2.1` and `BR2.3`.** `BR2.1`'s code-trace target names no test.

## Loop-Back Log

### Loop-back 3 — 2026-10-05

**This is the third and last loop-back the bound allows.**

- **Diagnosis.** Output check 4 refuses an answer that obeys the prompt. The prompt asks for one sentence
  beginning `Root cause:` followed by a graph-finding marker and a policy-citation marker; the model wrote
  exactly that; check 4 instead requires two claims with byte-identical `claim_text`, one per evidence
  kind, and never reads the sentence. Its test fixture gives every claim the whole prose as its text, so
  the check only passes on a shape no real model produces.
- **The pattern, which is the real finding.** All three live failures are one class: an output check
  whose implementation diverges from the English contract the prompt states, verified against synthetic
  fixtures rather than real model output. Run 2: a bare section number read as a claim quantity. Run 3: a
  sentence-level rule implemented as claim-text equality. Fixing one check at a time has cost two
  loop-backs and discovered the next defect each time.
- **Root-cause stage.** `code-generation`, unit `harnesses` (U6): `validate_governed_answer` and the
  fixtures in `tests/harnesses/test_governed_surface.py` and `tests/harnesses/test_validation.py`.
- **Planned fix**, human decision 2026-10-05: **reconcile all five checks against the prompt in one pass**,
  rather than repairing check 4 alone.
  - Replay **both recorded real governed answers** — run 2's and run 3's, quoted in this file — through the
    whole gate as fixtures, with a claim ledger shaped the way a real model registers one: one claim per
    marker, each with its own text.
  - For each of the five checks, state what the prompt asks and what the check enforces, and where they
    differ either fix the check or fix the prompt. A prompt change moves both pinned digests and must be
    deliberate and recorded.
  - Every relaxation keeps a negative control. Check 4's own control: an answer with a root-cause sentence
    that cites a graph finding but NO policy citation must still be refused, and one that cites a policy
    citation but no graph finding must still be refused.
  - Check 5 is in scope by name: it compares a marked figure against the presented string, so a model that
    reformats a presented figure is refused. Decide deliberately whether that is correct or too strict,
    rather than discovering it on a fourth run.
- **Estimated impact.**
  - **Effort.** One unit's validation function and its fixtures, plus a systematic five-check audit. Larger
    than either previous loop-back, and it is the last, so it should leave no check unexamined.
  - **Financial cost.** The replayed live verification spends about 23 calls on Opus 5.5. Run 3 spent one
    governed iteration before stopping, as run 2 did.
  - **Risk.** Five checks are the demonstration's provenance guarantee. Loosening any of them without a
    control would hollow out the thing the project exists to show, so each change carries one. The
    alternative — instructing the model more precisely — was rejected twice already: it depends on the
    model obeying, and a correct answer is still refused when it does not.
  - **Bound.** Loop-back 3 of 3. If the live run fails a fourth time, the ladder is exhausted and the
    decision returns to the human with no further automatic repair.

### Loop-back 2 — 2026-10-02T16:20:29Z

- **Diagnosis.** The governed harness rejects a correctly cited answer at output check 1. The run cannot
  complete, and five live-dependent targets stay unverified.
  - **As first recorded, and wrong:** a magnitude suffix separating a money figure from its marker
    (`$2.1M [2]`).
  - **As measured, 2026-10-02:** the agent wrote "section 2.1 of MPD0002", and check 1 read that
    document-section number as an uncited quantity. See the correction under § Run 2.
  - Both fixes are in this attempt: the suffix relaxation (a real latent gap, kept on human decision) and
    the section-reference rule (the actual cause).
- **Root-cause stage.** `code-generation`, unit `harnesses` (U6), at
  `meaninggate/harnesses/governed.py:809-845` (`_figures_with_markers`, `_FOLLOWING_MARKERS`, check 1).
  This is a rule chosen at code-generation, not this stage's scaffolding.
- **Planned fix**, human-approved 2026-10-02.
  - Allow an optional magnitude suffix (`K`, `M`, `B`) and ordinary trailing punctuation between a figure
    and its marker. Everything else about check 1 is unchanged.
  - **A negative control is mandatory**: a genuinely uncited figure must still be rejected, and a suffix
    must not become a way to smuggle one past the check. The point of check 1 is that no number appears
    without provenance, and loosening it is only safe if that property is still proved.
  - The failing-first test is the recorded live prose itself, which is real model output rather than a
    fixture written to pass.
  - The two prompt digests are expected to move only if the prompt changes, and it does not. If one moves,
    stop and report the difference rather than re-pinning.
- **Estimated impact.**
  - **Effort.** One function and its test in U6, plus the usual green-after suites. Smaller than
    loop-back 1. Then fresh code-generation reviews for every applicable unit, which the backward jump
    requires, and a re-run of this stage.
  - **Financial cost.** The replayed live verification spends about 23 model calls on Opus 5.5 for the
    full run, plus the four live tests. Run 2 spent one governed iteration (17,432 tokens) before it
    stopped.
  - **Risk.** Loosening an output check is exactly the kind of change that can quietly weaken a
    guarantee, which is why the negative control is part of the fix rather than an afterthought. The
    alternative considered and rejected was instructing the model never to write a magnitude suffix: that
    depends on the model obeying, and a correct answer would still be rejected when it does not.
  - **Bound.** This is loop-back 2 of 3.

### Loop-back 1 — 2026-10-01T17:32:21Z

- **Diagnosis.** The live full run cannot start on the model the human chose, Opus 5.5, because the code always sends a `temperature` and the newest Claude models reject that parameter. The resulting `ValidationException` is misclassified as `other` and misreported as a model-access problem. Separately, `AC7.3.7` was dropped between units and is unimplemented.
- **Root-cause stage.** `code-generation`, for units `foundations` (U2), `harnesses` (U6) and `runner` (U9), with knock-on checks in `verification` (U8) and `refusal-evaluation` (U7), which read the recorded temperature. These are approaches chosen at code-generation, not this stage's scaffolding.
- **Planned fix.** The human chose all three parts on 2026-10-01:
  1. **An explicit "no temperature" setting.**
     - `MEANINGGATE_MODEL_TEMPERATURE=unset` makes both harnesses send no temperature. The default stays `0.7`.
     - The configuration, the run header and every record carry `unset`, so `TC-5`'s identical-temperature property still holds structurally: both sides are the same.
     - A model that rejects temperature then fails fast with a fixed message naming this setting.
  2. **A rejected-request error class.**
     - `ValidationException` is translated to its own class, with fixed text that names the model and says the request was rejected and to check the model's parameters.
     - No provider text reaches the output (`NFR12`).
  3. **`AC7.3.7`.**
     - U6 records one fixed, best-effort, warehouse-only query for the absence question. It returns no row identifying the missing notification as the cause.
     - The report shows it beside the governed traversal's finding and states that it is one recorded attempt, not a proof of impossibility.
     - The query lives where free-form SQL is permitted. The confinement rule in `team.md` stands.
- **Estimated impact.**
  - **Effort.** Source and tests in U2, U6 and U9, with checks in U7 and U8 adjusted where they read the temperature or the closed set of error classes. Then the README and the traceability for the handed-off criteria. About one development pass, plus fresh code-generation plan approvals and reviews for every applicable unit, which the backward jump requires.
  - **Financial cost.** No infrastructure. The replayed live verification spends about 23 model calls for the full run plus the four live tests, on Opus 5.5.
  - **Risk.**
    - A new error class changes a closed enumeration that U8 counts by class.
    - A header change could move a pinned digest, as the governed-prompt pin moved once already.
    - Both risks are caught by the existing suite, and neither weakens a target.
