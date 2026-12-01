# Stage 4 Requirements: MeaningGate (working name)

**Project:** MeaningGate — Semantic-Layer + Ontology "Meaning Before Models" Demo
**Date:** 2026-09-14
**Slug:** `meaninggate`
**Build target:** `meaninggate/`
**Requirements author:** Planner
**Origin:** CC-shared artifact (not the standard PreCog pick path)
**Source artifact:** wiki `sources/meaning-before-models.md`
**Concept:** wiki `concepts/semantic-layer-and-ontology.md`
**Build plan (authoritative design):** wiki `projects/meaninggate.md`
**De-risking spike (already run, LLM-free):** `spikes/six-denial-rates.py`
**Stage:** 4 (Requirements → Stage 5 Builder build)

---

## ⚠️ CC Decisions That Bind This Build (2026-09-14)

CC reviewed the plan (§11 open questions) and answered. These are locked:

1. **Honest-failure design — AGREED.** Model **real payor column-naming conventions**; do
   **not** invent gratuitous traps. The ungoverned path must fail *honestly* on a realistically
   ambiguous schema, never a rigged one. If the ungoverned path can only fail via a contrived
   schema, **do not ship** — the divergence must be *earned*.
2. **Ontology rigor — AGREED (use the rigorous path).** Use `rdflib` + `pyshacl`. "SHACL that
   **fails CI** on seeded semantic violations" is a **required** beat, not optional. No lighter
   hand-rolled substitute.
3. **Naming — LET IT GRADUATE.** `MeaningGate` is a **working handle only**. Do **not** brand or
   finalize a name. README/CLI may use `meaninggate` as the package/dir handle with a one-line
   note that the name is provisional. No logo/marketing-name work.
4. **Cost — DO NOT CAP.** "Cost isn't a concern at this stage." Do **not** impose an artificial
   `N`-run cap on the ungoverned LLM harness to save money. You **may** cache runs for
   reproducibility, but run enough ungoverned iterations to show an honest variance distribution
   (recommend ≥ 20). Governed path stays near-deterministic.
5. **Execution path — Builder (Planner's call, CC delegated).** Full ProtoGen Stage-5 build.

---

## Executive Summary

Enterprise/agentic GenAI on structured data fails not on model quality but on **meaning**: without
a governed semantic layer and ontology, a capable model confidently returns a wrong-but-plausible
answer because the *definitions* live in tribal knowledge, not in the system. MeaningGate makes
that claim **runnable and self-verifying**.

One business question is posed to two agents using the **same model, same synthetic warehouse**:

- **Ungoverned** (one `execute_sql` tool + an ugly wide schema) → confidently wrong, varies per run.
- **Governed** (typed `query_metric` / `traverse_graph` / `search_policy` tools over a semantic
  layer + SHACL-checked ontology) → correct, reproducible, **cited**, and **diffed against known
  ground truth** because we generated the world.

The load-bearing claim ("semantics, not the model, drive the answer") is **already proven LLM-free**
by the spike: six defensible denial-rate definitions over identical synthetic rows produce a 3.4×
spread (7.6% → 25.7%), deterministic on rerun. The LLM harness is the topping; the semantic
divergence is the foundation.

**Dual-purpose artifact:** ProtoGen build-and-blog *and* the flagship runnable demo for the
a healthcare AI/ML cookbook.

---

## Acceptance Criteria (must pass for Planner review approval)

1. **Deterministic data + ground truth.** Seeded generator emits the full synthetic payor world
   **plus** `truth.json` (correct denial rate, dollar figure, root cause, accountable party),
   computed from the generator's own knowledge. Rerun with same seed = byte-identical.
2. **Six-rate divergence reproduced through the real semantic layer.** The six denial-rate
   definitions from the spike are reproduced via `query_metric` (not a standalone script) and
   match the spike numbers within a documented tolerance. This is the thesis proof and must be
   LLM-free.
3. **SHACL gate fails CI on seeded violations (required).** `pyshacl --fail-on Violation` in the
   test suite flags: denied line without CARC, PR (patient-responsibility) typed as a denial,
   service-date outside the coverage span. Seeded violations must make the gate fail; clean data
   must pass.
4. **Governed = correct, enforced.** The governed answer to the canonical question is diffed
   against `truth.json`; **diff must be 0** or the demo fails loudly. No green-washing.
5. **Ungoverned = plausibly wrong, honestly.** Ungoverned agent authors real SQL against the real
   ugly schema; failure emerges from realistic ambiguity (see CC decision #1), not a rigged trap.
   Show a **distribution across N runs** (no N cap — CC decision #4), never a single cherry-picked
   screenshot.
6. **Inference-from-absence works.** Graph traversal surfaces the root cause via the
   `WHERE NOT EXISTS` / `¬∃ AuthRequest` path (HS-14 omitted from the notification cohort) and
   rolls the 9 TINs up to HS-14.
7. **Every governed claim is auditable.** The governed answer carries metric version + graph path
   + policy citations (`MP-RAD-114 §4.2`, contract `§7.3`) + a lineage id; every prose claim must
   resolve to a metric/graph/doc. Enforced in the governed system constraints.
8. **Reproducibility.** Governed answer is identical across repeated runs (assert in tests).
9. **CLI runs the contrast.** `python demo.py --question "..."` produces the side-by-side
   (ungoverned vs governed) plus the self-verification report.
10. **Clone-and-run honesty.** Real PyPI packages only; `pip install -r requirements.txt` then
    `python demo.py` works from a clean clone. No fabricated package names. Clone URL points to
    the real `github.com/cc/ProtoGensis` monorepo path (`meaninggate/` subdir).
11. **Naming discipline.** Provisional working name only (CC decision #3). No branded name in
    headlines/marketing copy.

---

## The Canonical Demo Question

> *"Our outpatient imaging denials spiked in Ohio last quarter. Why, and what is it costing us?"*

- **Ungoverned (expected):** grain error + rejections unioned + reversals/dupes/PR counted +
  billed-not-allowed dollars → **~34.5%, ~$53.9M, blames providers.** Every step a reasonable
  inference; the aggregate is wrong and the recommendation backwards.
- **Governed (verified):** `first_pass_line_denial_rate` v4.2 → **11.2% (+3.3pts)**, CARC-197 =
  71% of excess, traverse to `UM-RAD-2026`, absence of 278, roll up to HS-14, cite
  `MP-RAD-114 §4.2` + contract `§7.3` → **$4.7M allowed, root cause = the plan's own notification
  gap.**

(Exact numbers are whatever the generator produces; `truth.json` is authoritative. The point is
the *shape* of the divergence, not these literals.)

---

## Architecture — Four Real Layers, Two Harnesses

```
   one question ─► Harness A: UNGOVERNED  (execute_sql + 80-col schema)  ─► wrong-but-plausible
                └► Harness B: GOVERNED    (query_metric/traverse_graph/  ─► correct + cited
                                            search_policy, typed+enumerated)   (reproducible)

   Layer 4  semantic/  metrics/*.yml + compiler.py  → deterministic SQL
   Layer 3  ontology/  payor.ttl (OWL) + shapes/*.shacl.ttl + graph.py (traverse + absence)
   Layer 2  warehouse/ DuckDB, wide/ugly, code-values-not-labels
   Layer 1  generate/  seeded synthetic world  = KNOWN GROUND TRUTH (+ truth.json)
```

### Layer 1 — Synthetic payor world (`generate/`)
Deterministic (seeded) generator emitting: Members → Coverage (effective-dated spans) → Plans;
Claims → ClaimLines (837-style) + 835 remittance with CARC + group codes; Providers →
HealthSystems (9 TINs roll up to HS-14); UM policies with effective dates (`UM-RAD-2026`, eff
2026-04-01) + medical-policy docs (`MP-RAD-114 §4.2`); X12 278 auth requests **with a deliberate
gap** (HS-14 omitted from cohort `NC-2026-03`; contract `§7.3` requires 120-day notice); and
`truth.json`.

### Layer 2 — Warehouse (`warehouse/`)
Flatten into a wide DuckDB table (~60–80 columns, realistic cryptic names, mixed header/line grain,
values-carry-meaning). This is **all** the ungoverned agent gets (plus a schema dump). No
definitions anywhere. **Column naming models real payor conventions (CC decision #1) — do not
invent traps.**

### Layer 3 — Ontology + KG (`ontology/`) — rdflib + pyshacl (CC decision #2)
- `payor.ttl` — OWL classes + CARC taxonomy (families) + `Denial`/`Rejection` disjointness +
  terminology mappings (CPT→ProcedureGroup).
- `shapes/*.shacl.ttl` — SHACL that **fails CI** (see AC #3), run via `pyshacl` in `tests/`.
- `graph.py` — load instances into an in-process graph (`rdflib`; `networkx` optional for
  traversal ergonomics); traversal + the load-bearing `WHERE NOT EXISTS` inference-from-absence.

### Layer 4 — Semantic layer (`semantic/`)
- `metrics/denials.yml` — the six named denial rates + `denied_allowed_dollars_at_risk`, each with
  grain, numerator, exclusions, time anchor, access policy, owner, version, `not_to_be_confused_with`.
- `compiler.py` — turns a `query_metric(...)` request into deterministic SQL over DuckDB. The model
  never authors SQL on the governed path.

### Harnesses (`agents/`)
- `ungoverned.py` — one tool `execute_sql(query:str)` + schema dump in context.
- `governed.py` — three typed tools with enumerated legal values (`query_metric`, `traverse_graph`,
  `search_policy`); system constraints forbid stating unretrieved figures and require citations for
  causal claims.
- Model access via **existing provider routing**; both harnesses use the **same** model +
  temperature. Governed uses low temp for near-determinism.

---

## MVP Scope

**In:**
1. Deterministic generator + `truth.json` (spine prototyped in spike §10 of plan).
2. Six-denial-rate divergence reproduced **through the semantic layer** (LLM-free thesis proof).
3. Semantic layer + compiler for the metrics the canonical question needs.
4. Ontology + SHACL gate + graph traversal with inference-from-absence.
5. Both harnesses answering the **one** canonical question.
6. Self-verifier: governed answer diffed vs `truth.json`; ungoverned run N× (no cap) to show variance.
7. CLI: `python demo.py --question "..."` → side-by-side + verification report.

**Out (fast-follow, NOT MVP):**
- Two-chat-window web UI (the provided HTML is the explainer; MVP is its true backend).
- Neptune/Neo4j (use in-process graph).
- Use cases 2–9 (appeals, UM, risk adjustment…).
- Live MCP server exposure (typed Python tools suffice for the demo).

---

## Tech Stack

- **Python 3.11+**
- `duckdb` (warehouse + semantic compile)
- `rdflib` + `pyshacl` (ontology + the SHACL-fails-CI beat — **required**, CC decision #2)
- `networkx` optional (traversal ergonomics)
- LLM via **existing provider routing** (litellm/Bedrock as already wired); deterministic seed for
  data, low temp for governed selection
- `pytest` (SHACL gate + self-verification assertions)
- **No fabricated PyPI package** (honesty gate)

---

## Proposed Repo Layout

```
meaninggate/
  README.md                 # pitch + run instructions (+ "name is provisional" note)
  requirements.txt
  generate/                 # Layer 1 — synthetic world + truth.json
  warehouse/                # Layer 2 — DuckDB build + ugly schema
  ontology/
    payor.ttl               # Layer 3 — OWL classes + CARC taxonomy
    shapes/                 # SHACL (fails CI)
    graph.py                # load + traverse + absence inference
  semantic/
    metrics/denials.yml     # Layer 4 — six metrics + dollars
    compiler.py             # request -> deterministic SQL
  agents/
    ungoverned.py           # execute_sql + schema dump
    governed.py             # query_metric / traverse_graph / search_policy
    tools.json              # typed tool schema
  eval/
    questions.yml           # eval set (incl. adversarial)
    verify.py               # diff governed answer vs truth.json
  demo.py                   # CLI side-by-side runner
  tests/                    # pyshacl gate + verifier assertions
```

---

## Build Phases

| Phase | Deliverable | Gate |
|-------|-------------|------|
| P0 (done) | Six-rate divergence spike | ✅ 3.4× spread, deterministic |
| P1 | Generator + `truth.json` + DuckDB warehouse | rerun-stable; truth manifest complete |
| P2 | Semantic layer + compiler; reproduce six rates via `query_metric` | numbers match P0 within tolerance |
| P3 | Ontology + SHACL gate + traversal + absence inference | `pyshacl` fails on seeded violations; traversal finds HS-14 gap |
| P4 | Both harnesses on canonical question + self-verifier | governed diff vs truth = 0; ungoverned variance shown (N uncapped) |
| P5 | CLI polish + README + eval set | `python demo.py` reproduces the artifact's contrast |
| P6 (fast-follow) | Web UI / BLOG.md / Cookbook embed | — |

---

## Tests

- Six-rate reproduction test: `query_metric` numbers match the spike within tolerance.
- SHACL gate tests: seeded violations (denied-line-no-CARC, PR-as-denial, service-date-outside-span)
  make `pyshacl` fail; clean data passes.
- Self-verification test: governed answer diff vs `truth.json` == 0.
- Reproducibility test: governed answer identical across repeated runs.
- Absence-inference test: traversal finds the missing 278 / HS-14 notification gap.
- Ungoverned variance test: N runs (uncapped) produce a non-degenerate distribution (documents that
  ungoverned is unstable — the point).

---

## Demo Story (blog companion — Stage 6, techwriter)

**Angle:** "Same model. Same data. Six different 'right' answers — and only one is correct." Lead
with the LLM-free 3.4× denial-rate spread (the thesis needs no model), then show the two harnesses
diverge on the canonical Ohio-imaging question, then show the governed answer **verifying itself**
against known ground truth and citing its lineage. Strongest beat: **SHACL failing the build** on a
semantic violation — "meaning as code that fails CI."

**Honesty guards:** governed correctness is diffed against generated truth (not asserted);
ungoverned failure shown as an honest distribution across N runs; the ungoverned schema is
realistically ambiguous, not rigged (CC decision #1).

---

## Safety / Honesty Constraints (non-negotiable)

1. **Earned divergence.** If the ungoverned path can't fail on a *realistic* schema, do not ship.
2. **No green-washing.** Governed correctness must be verified against `truth.json`, diff == 0.
3. **No cherry-picking.** Ungoverned result shown as a distribution, never a single screenshot.
4. **Real packages / real clone URL** (honesty gates apply).
5. **Provisional name only** — no branding (CC decision #3).
6. **Synthetic data only** — no real PHI/PII; generated world is entirely fictional.

---

## License

**Apache-2.0** — safety/education tooling; dual-homed as the Cookbook flagship demo, so permissive
open licensing maximizes adoption and reuse. (If Planner review prefers MIT for consistency with
SWE-Gate, that's an acceptable swap — flag at review.)

---

## Provenance

- Source artifact: `meaning-before-models.md`
- Concept: `semantic-layer-and-ontology.md`
- Build plan (authoritative design + spike results): `buildPlan.md`
- Spike: `..\..\..\six-denial-rates.py`
