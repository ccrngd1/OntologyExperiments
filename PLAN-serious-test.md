# MeaningGate: combine A + B, then a serious test

Draft, 2026-11-25. Each unit below is meant to be run by a coding agent and then independently replayed.
Status: DRAFT. Nothing below runs until the decisions in section 0 are made.

Background: `COMPARISON.md` (A vs B, 2026-11-14).

---

## 0. Decisions to make before E0

| # | Decision | Recommendation |
|---|---|---|
| D1 | **Code base.** (a) B's code is the base in a new repo and A's ideas get ported in. (b) A clean-room port of B's ideas into A. | **(a) for the test.** B's verification machinery (exact-equality gate, manifest oracle, 1,020 tests) is the expensive part and the right kind. |
| D2 | **New repo** `meaninggate-eval`, local only, no remote. | Yes. Never use `aidlc-trial/` as a workspace (README rule). |
| D3 | **Venv.** B pins 29 packages with no hashes. Approve a hash-locked venv (`pip-compile --generate-hashes`, then `pip install --require-hashes`) inside the new repo. | Yes, project-local only. |
| D4 | **Bedrock for live runs.** Which AWS profile or role the eval's boto3 uses. Set it up in a terminal. Never paste it in chat. | Use a dedicated profile with a hard budget alarm, not the one the coding agent itself runs on. |
| D5 | **Budget caps.** Pilot cap and full-run cap, in USD. The orchestrator hard-stops at the cap. | A dry-run dollar estimate is reviewed at gate G2 before anything is spent. |
| D6 | **Model set.** | Opus 5.5, Sonnet 4.6, Haiku 4.5 (frontier, mid and cheap), temperature pinned and recorded. Add Sonnet 5 if the budget allows. |
| D7 | **OWL lane (E7).** Include ontocheck as a reasoning arm, or leave it out. | Include it, but as a gate-only measurement (does reasoning catch data faults that SHACL misses). It isn't an LLM arm. |

---

## 1. What "serious" has to fix

The current evidence is a PoC on invented data. These are the specific weaknesses, each mapped to a fix:

1. **The contrast is by construction.** The warehouse lacks the cohort, auth-expectation and policy facts, so the ungoverned agent *cannot* find the root cause. Fix: an **information-parity** arm in which every fact in the graph is also available as tables and documents.
2. **There's no realistic baseline.** "Ontology vs raw SQL" says nothing about whether *the ontology* helps, as opposed to merely having defined metrics. Fix: a **metrics-layer arm**, which uses the same enum tools over fixed SQL metric views and has no graph and no SHACL.
3. **There's one scenario and one question.** Fix: a scenario suite (several root-cause families, a null case with no anomaly, decoys, two overlapping causes) plus a battery of about 40 questions.
4. **Verification is prose-parsing.** A uses regexes. B's gate churned through 11 revisions on typography, and its ungoverned extractor broke run 6. Fix: **structured answers.** Every arm submits claims through one `submit_answer` tool, prose is rendered deterministically, and scoring compares data, not sentences. The same scorer applies to every arm.
5. **The headline is shaky.** A's own live governed answer was 8.0% against a truth of 12.9%. In B, the ungoverned answers on Opus 5.5 *converged* on about 17.3% rather than scattering. Fix: test the stronger thesis B surfaced, "the ungoverned agent consistently picks a wrong-but-defensible definition", rather than "a different number every time".
6. **Nothing is pre-registered.** Fix: PREREG.md is signed off before any live run, and the run exits non-zero if the pre-registered contrast is absent.
7. **The OWL vocabulary is declarative only** in both projects. Fix: either measure reasoning (E7) or say plainly that "the ontology is load-bearing" means RDF plus SHACL.

## 2. Hypotheses (finalised in PREREG.md at E1)

- **H1 Correctness:** the governed arm matches the oracle more often than U-parity, for each model.
- **H2 Reproducibility:** the governed arm's claim sets are identical across repetitions more often than U-parity's.
- **H3 The ontology adds value:** the governed arm beats S-metrics on root-cause and scope questions. S-metrics is expected to tie on pure metric questions; that is the honest null.
- **H4 Refusal:** the governed arm refuses unanswerable or false-premise questions more often, without over-refusing answerable ones.
- **H5 (E7) Reasoning:** the OWL reasoner flags injected faults that SHACL misses, or it doesn't. Either result is reported.

## 3. Arms

| Arm | Tools | Data |
|---|---|---|
| U-raw | `run_query`, `describe_schema` (B's read-only, locked DuckDB) | B's current warehouse |
| U-parity | same as U-raw | the warehouse plus every graph fact as tables, policy docs as a table with sections, and a data dictionary |
| S-metrics | B's enum tools over fixed SQL metric views | the same facts, no RDF and no SHACL |
| G-full | B's governed harness with the merged TBox | the graph, SHACL-gated |

Every arm ends with the same `submit_answer` schema. Model, temperature, tokens, latency and cost are recorded on every call.

## 4. Work units

Each unit is a separate coding-agent run in `meaninggate-eval`. Each one commits with an `eN:` prefix and writes a status file (DONE or BLOCKED, the commits, the test counts and the open items). Every unit is replayed in a clean detached worktree (tests, `pip check`, oracle untouched, tree clean after regenerating reports) before the next one starts, and any discrepancy goes back to the agent first.

- **E0 Import + baseline.** Copy in B's `meaninggate/`, `tests/`, `pyproject.toml` and `requirements.txt`. **Exclude** `.claude/`, `.mcp.json`, `.githooks/` and `aidlc/`; the workflow record stays where it is as a read-only reference. Build the hash-locked venv (D3). Acceptance: B's full suite passes at import with a recorded count, and `pip check` is clean.
- **E1 PREREG.md.** Hypotheses, arms, metrics, thresholds, scenario list, the question battery outline, failure definitions and the analysis method (bootstrap CIs, per-model tables). **STOP at G1 for sign-off.** E2 and E3 can run while it waits.
- **E2 Structured answers.** Add a `submit_answer` final tool with claims that reference markers; for ungoverned arms, claims carry the value plus the SQL that produced it. Add a deterministic renderer. Rework the V1 gate to check the structure: figure equals presented value, markers resolve, four-part provenance, and root cause linked to citation by id rather than by sentence. Retire the sentence-boundary and typography checks, keeping a record of why. Acceptance: the existing gate tests are ported or retired with a reason, and the new tests cover every fatal check.
- **E3 TBox merge from A.** Make the outcome a node with sibling classes Denial, Rejection, Paid and PatientResponsibility, with **PR ⊥ Denial** and Denial ⊥ Rejection. Add scope as enum dimensions (state, period) that count as a provenance part. Correct the owlrl claim: fix the docstrings and test 24 to assert that `cax-dw` *does* report the clash, and keep SHACL as the gate. Acceptance: the shapes fire on generated data rather than only on hand-injected nodes, and each violation is injected alone alongside a clean control.
- **E4 Scenario generator v2 + oracle.** At least 6 root-cause families (cohort omission, policy change, contract-term change, CARC mapping change, single-provider issue, two overlapping causes), plus a null scenario and a decoy-correlation scenario. Keep B's double implementation as an independent oracle. Add the information-parity export for U-parity and S-metrics. Set aside held-out seeds and question paraphrases that are never used during development. Acceptance: oracle and generator agree on every scenario, and a parity test proves that every graph fact is reachable through SQL.
- **E5 Arms + mock transport.** The 4 arms behind one interface, plus record/replay and a mock model so the full pipeline runs offline. Acceptance: a full-matrix dry run on the mock, scored end to end, with no network.
- **E6 Orchestrator + budget guard.** Resumable, one JSONL record per cell, limited concurrency, honours 429s and Retry-After, and hard-stops at the D5 cap. Add a cost estimator (mock token profile × current Bedrock prices) and an analysis script that produces `report.md`. **STOP at G2** to review the dollar estimate.
- **E7 (optional) OWL lane.** Use ontocheck as a library, read-only. Run each scenario graph through the reasoners and compare the detections with SHACL's.
- **P1 Pilot (live).** 4 arms × 1 model × 3 scenarios × 10 questions × 3 reps = 360 answers. **STOP at G3:** review the pilot, fix anything broken, and change PREREG only with a logged amendment.
- **P2 Full run (live).** 4 arms × 3 models × 8 scenarios × 20 questions × 3 reps = 5,760 answers, scaled to the budget. Held-out seeds only.
- **E8 Analysis.** `report.md` with CIs, per-model results, a failure taxonomy, cost per correct answer, every hypothesis marked supported, refuted or inconclusive, and the known limits printed in the output.

## 5. Guardrails for every unit

- Each run works only in `meaninggate-eval`. `aidlc-trial/`, `meaninggate/` and ontocheck are read-only.
- No `git push`, no remote, no hooks.
- Network: PyPI only, with hashes and only after D3. Bedrock only in P1 and P2. Nothing else.
- Never edit the oracle and the code under test in the same commit. Oracle changes go in their own `oracle:` commit and need sign-off.
- If blocked, write BLOCKED in the status file and stop. Don't work around it.
