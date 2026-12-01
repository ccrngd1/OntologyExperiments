---
title: "MeaningGate — Semantic-Layer + Ontology Demo Build Plan"
type: project
tags: [semantic-layer, ontology, knowledge-graph, agentic-rag, verification, healthcare, payor, protogen, build-plan, demo]
status: Approved — Stage 4 requirements written, handed to Builder (Stage 5)
confidence: High
created: 2026-09-13
updated: 2026-09-14
sources:
  - meaning-before-models
  - semantic-layer-and-ontology
---

# MeaningGate — Semantic-Layer + Ontology Demo Build Plan

> **Status (2026-09-14):** CC reviewed and answered the §11 open questions. Stage-4 requirements written (`requirements.md`) and handed to [[builder|Builder]] for the Stage-5 build. Working name `MeaningGate` — provisional, expected to graduate through use (not to be branded yet).
>
> **CC decisions (locked):** (1) honest-failure design — model real payor column conventions, don't invent traps; (2) ontology rigor — use `rdflib`+`pyshacl`, SHACL-fails-CI is required; (3) naming — let it graduate, provisional handle only; (4) cost — don't cap ungoverned N runs, cost isn't a concern at this stage; (5) execution — hand to Builder (CC delegated the call to Planner).

## 1. One-Line Pitch

A runnable repo where you ask **one** business question and watch two agents — *same model, same synthetic warehouse* — diverge completely: the **ungoverned** agent confidently returns a wrong-but-plausible answer; the **governed** agent (semantic layer + ontology) returns the right, reproducible, **self-verifying, cited** answer. The demo *proves* "meaning before models" instead of asserting it.

## 2. Why This Is Worth Building

- **Concept made runnable.** Turns [[semantic-layer-and-ontology]] from an explainer ([[meaning-before-models]]) into executable proof.
- **Self-verifying, not staged.** Because we *generate* the world, ground truth is known — the demo checks its own governed answer against it. This is the honesty bar that makes it publishable (same principle that gated [[matrix-sim-studio]]: causally real, never post-hoc reconstructed).
- **Dual-purpose artifact.** Serves the ProtoGen build-and-blog pipeline *and* becomes the flagship runnable demo for a healthcare AI/ML cookbook. One build, two homes.
- **Portfolio fit.** Sits on the [[correctness-vs-completeness-verification]] frontier and the [[tools-not-transformation]] governance bridge — the same lane as HarnessGuard/EntityBind.

## 3. The Central Claim (and how we keep it honest)

| Claim | How the demo proves it | Failure-to-honesty guard |
|-------|------------------------|--------------------------|
| Semantics, not the model, drive the answer | Six defensible denial-rate definitions over **identical** rows → large spread | Spike already shows 3.4× (7.6→25.7%), zero LLM, deterministic (§10) |
| Governed = correct | Governed answer diffed against **generated** ground truth | If diff ≠ 0, demo fails loudly — no green-washing |
| Ungoverned = plausibly wrong | Real LLM authors real SQL against a real ugly schema | Show the **distribution across N runs**, never a cherry-picked screenshot |
| Governed = reproducible | Deterministic metric compilation | Assert identical output across repeated runs |
| Governed = auditable | Answer carries metric version + graph path + citations + lineage id | Every prose claim must resolve to a metric/graph/doc; enforced in system constraints |

**Non-negotiable:** if the ungoverned path can't be made to fail *honestly* (without a gratuitously rigged schema), we do not ship. The proof is the divergence being *earned*.

## 4. Architecture — Four Real Layers, Two Harnesses

```
                 ┌─────────────────────────────────────────────┐
   one question  │  Harness A: UNGOVERNED                       │
   ───────────►  │   tool: execute_sql(query)  + 80-col schema  │──► wrong-but-plausible
                 │  Harness B: GOVERNED                          │      (varies per run)
                 │   tools: query_metric / traverse_graph /     │──► correct + cited
                 │          search_policy  (typed, enumerated)   │      (reproducible)
                 └───────────────┬──────────────┬───────────────┘
                                 │              │
         ┌───────────────────────▼──┐   ┌───────▼────────────────────────┐
         │ 4. Semantic layer         │   │ 3. Ontology + KG                │
         │  metrics/*.yml + compiler │   │  payor.ttl (OWL) + SHACL shapes │
         │  → deterministic SQL      │   │  + graph traversal + absence    │
         └───────────────┬──────────┘   └───────┬─────────────────────────┘
                         ┌▼──────────────────────▼┐
                         │ 2. Warehouse (DuckDB)   │  wide, ugly, code-values-not-labels
                         └───────────┬─────────────┘
                         ┌───────────▼─────────────┐
                         │ 1. Synthetic payor world │  deterministic generator (seed)
                         │  = KNOWN GROUND TRUTH     │  claims/lines/835/UM/278-with-gap
                         └──────────────────────────┘
```

### Layer 1 — Synthetic payor world (`generate/`)
Deterministic (seeded) generator. Emits:
- Members → Coverage (effective-dated spans) → Plans (ACME Commercial PPO – Ohio)
- Claims → ClaimLines with 837-style fields; 835 remittance with CARC + group codes
- Providers → HealthSystems (9 TINs roll up to HS-14)
- UM policies with effective dates (`UM-RAD-2026`, eff 2026-04-01) + medical policy docs (`MP-RAD-114 §4.2`)
- X12 278 auth requests **with a deliberate gap**: HS-14 omitted from notification cohort `NC-2026-03`; contract `§7.3` requires 120-day notice
- **A ground-truth manifest** (`truth.json`): the correct denial rate, dollar figure, root cause, accountable party — computed from the generator's own knowledge, used by the self-verifier.

### Layer 2 — Warehouse (`warehouse/`)
Flatten into a wide DuckDB table (~60–80 columns, cryptic names, mixed header/line grain, values-carry-meaning). This is *all the ungoverned agent gets* (plus a schema dump). No definitions anywhere.

### Layer 3 — Ontology + KG (`ontology/`)
- `payor.ttl` — OWL classes + the CARC taxonomy (families) + `Denial`/`Rejection` disjointness + terminology mappings (CPT→ProcedureGroup).
- `shapes/*.shacl.ttl` — SHACL that **fails CI** on: denied line w/o CARC, PR typed as denial, service-date outside coverage span. Run via `pyshacl` in the test suite (`--fail-on Violation`).
- Instances loaded into an in-process property graph (`rdflib` or `networkx`); traversal + the load-bearing `WHERE NOT EXISTS` / `¬∃ AuthRequest` inference-from-absence.

### Layer 4 — Semantic layer (`semantic/`)
- `metrics/denials.yml` — the six named denial rates + `denied_allowed_dollars_at_risk`, each with grain, numerator, exclusions, time anchor, access policy, owner, version, `not_to_be_confused_with`.
- `compiler.py` — turns a `query_metric(...)` request into deterministic SQL over DuckDB. The model never authors SQL here.

### Harnesses (`agents/`)
- `ungoverned.py` — one tool `execute_sql(query:str)` + schema dump in context.
- `governed.py` — three typed MCP-style tools with enumerated legal values (`query_metric`, `traverse_graph`, `search_policy`); system constraints forbid stating unretrieved figures and require citations for causal claims.
- Model access via existing provider routing; both harnesses use the **same** model + temperature.

## 5. The Canonical Demo Question

> *"Our outpatient imaging denials spiked in Ohio last quarter. Why, and what is it costing us?"*

- **Ungoverned (expected):** grain error + rejections unioned + reversals/dupes/PR counted + billed-not-allowed dollars → **~34.5%, ~$53.9M, blames providers.** Every step a reasonable inference; the aggregate is wrong and the recommendation backwards.
- **Governed (verified):** `first_pass_line_denial_rate` v4.2 → **11.2% (+3.3pts)**, CARC-197 = 71% of excess, traverse to `UM-RAD-2026`, absence of 278, roll up to HS-14, cite `MP-RAD-114 §4.2` + contract `§7.3` → **$4.7M allowed, root cause = the plan's own notification gap.**

## 6. MVP Scope (de-risked)

**In:**
1. Deterministic generator + `truth.json` (spine prototyped — §10).
2. Six-denial-rate divergence report (LLM-free — the thesis proof).
3. Semantic layer + compiler for the metrics the canonical question needs.
4. Ontology + SHACL gate + graph traversal with inference-from-absence.
5. Both harnesses answering the **one** canonical question.
6. **Self-verifier**: governed answer diffed vs `truth.json`; ungoverned run N× to show variance.
7. CLI: `python demo.py --question "..."` → side-by-side + verification report.

**Out (fast-follow, not MVP):**
- Two-chat-window web UI (the provided HTML is already the explainer; MVP is its true backend).
- Neptune/Neo4j (use in-process graph).
- Use cases 2–9 from the portfolio table (appeals, UM, risk adjustment…).
- Live MCP server exposure (typed Python tools suffice for the demo).

## 7. Tech Stack

- **Python 3.11**, `duckdb` (warehouse + semantic compile), `rdflib` + `pyshacl` (ontology + SHACL-fails-CI beat), `networkx` optional for traversal ergonomics.
- **No fabricated PyPI package** (honesty gate — clone-and-run, `pip install -r requirements.txt`).
- LLM via existing provider routing; deterministic seed for data, low temp for governed selection.
- `pytest` for the SHACL gate + self-verification assertions.

## 8. Proposed Repo Layout

```
meaninggate/
  README.md                 # the pitch + run instructions
  requirements.txt
  generate/                 # Layer 1 — synthetic world + truth.json
  warehouse/                # Layer 2 — DuckDB build + ugly schema
  ontology/
    payor.ttl               # Layer 3 — OWL classes + CARC taxonomy
    shapes/                  # SHACL (fails CI)
    graph.py                # load + traverse + absence inference
  semantic/
    metrics/denials.yml     # Layer 4 — six metrics + dollars
    compiler.py             # request -> deterministic SQL
  agents/
    ungoverned.py           # execute_sql + schema dump
    governed.py             # query_metric / traverse_graph / search_policy
    tools.json              # MCP-style typed tool schema
  eval/
    questions.yml           # 50-question eval set (incl. adversarial)
    verify.py               # diff governed answer vs truth.json
  demo.py                   # CLI side-by-side runner
  tests/                    # pyshacl gate + verifier assertions
```

## 9. Build Phases

| Phase | Deliverable | Gate |
|-------|-------------|------|
| P0 (done) | Six-rate divergence spike | ✅ 3.4× spread, deterministic |
| P1 | Generator + `truth.json` + DuckDB warehouse | rerun-stable; truth manifest complete |
| P2 | Semantic layer + compiler; reproduce six rates via `query_metric` | numbers match P0 spike within tolerance |
| P3 | Ontology + SHACL gate + traversal + absence inference | `pyshacl` fails on seeded violations; traversal finds HS-14 gap |
| P4 | Both harnesses on canonical question + self-verifier | governed diff vs truth = 0; ungoverned variance shown |
| P5 | CLI polish + README + eval set (50 Q) | `python demo.py` reproduces the artifact's contrast |
| P6 (fast-follow) | Web UI / BLOG.md / Cookbook embed | — |

## 10. De-Risking Spike (already run)

`spikes/six-denial-rates.py` — 4,000 synthetic claims → six defensible denial-rate definitions:

```
1. Naive header + rejections unioned          25.7%
2. Header grain, +dupes +reversals            22.8%
3. Line grain, PR+dupes+reversals counted     20.3%
4. Line grain, excl reversals+dupes, keep PR  15.8%
5. GOVERNED first_pass_line_denial_rate v4.2  12.8%
6. Auth-defect-only slice (CARC 197 family)    7.6%
   SPREAD: 7.6% -> 25.7%  (3.4x)  identical data, deterministic
```

**Verdict:** the load-bearing claim is real and needs no LLM. The build is feasible; the LLM harness is the topping, not the foundation.

## 11. Open Questions — RESOLVED by CC (2026-09-14)

1. **Honest failure design.** ✅ CC: *agree with the stance.* Model real payor column-naming conventions; don't invent traps. If the ungoverned path can only fail on a rigged schema, don't ship.
2. **LLM cost / flakiness.** ✅ CC: *don't cap yet, cost isn't a concern at this stage.* Run enough ungoverned iterations to show honest variance (no artificial N cap); caching allowed for reproducibility only.
3. **How real should the ontology be?** ✅ CC: *agree* — use `rdflib`+`pyshacl`; SHACL-fails-CI is a required beat, not optional.
4. **Naming.** ✅ CC: *let it graduate before we name it.* `MeaningGate` stays a provisional working handle; no branding.
5. **Execution path.** ✅ CC: *lean toward Builder, but left to Planner.* Planner's call: full ProtoGen Stage-5 build. Requirements written 2026-09-14; handed to Builder.

## 12. Provenance

- Source artifact: [[meaning-before-models.md]]
- Concept: [[semantic-layer-and-ontology.md]]
- Spike: `..\..\..\six-denial-rates.py`
