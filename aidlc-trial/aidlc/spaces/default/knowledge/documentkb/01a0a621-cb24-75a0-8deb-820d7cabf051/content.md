---
title: "Meaning Before Models — Semantic Layers & Ontologies in Healthcare Payor GenAI"
type: source
tags: [semantic-layer, ontology, knowledge-graph, healthcare, payor, governance, agentic-rag, enterprise, verification]
sources: []
created: 2026-09-13
updated: 2026-09-13
confidence: high
status: mature
---

# Meaning Before Models — Semantic Layers & Ontologies in Healthcare Payor GenAI

**Format:** Long-form, first-principles teaching field guide (18 sections, interactive HTML). technical explainer.
**Domain:** Healthcare payor (health plan) GenAI foundations.
**Provenance:** Artifact provided by CC, 2026-09-13. Local copy: `semantic-ontology-payor-augmented.html`. All figures explicitly synthetic/illustrative — no real member, provider, or plan data.

## One-Line Summary

An LLM pointed at a health plan's 4,100-column claims warehouse answers every question fluently and often wrong by tens of millions of dollars — because nothing in the warehouse tells it what a claim *is*, what "paid" *means*, or which columns it may legally add together. The **semantic layer** (governed measurement) and the **ontology/knowledge graph** (governed meaning) are what close that gap. *The model isn't the hard part. Meaning is.*

## The Two Layers (the distinction worth memorizing)

- **Semantic layer** — the governed vocabulary of *measurement*. Entity, grain, metric, numerator, exclusions, time anchor, access policy, declared once and computed identically everywhere. For the LLM it is *a calculator with guardrails*: the model never writes arithmetic, it **selects a pre-approved metric**. Answers "how much / how many / what rate?" Tech: dbt/MetricFlow, Cube, LookML, metric views.
- **Ontology** — the formal model of the *domain itself*. Classes, relationships, cardinality, axioms, taxonomies, constraints (SHACL). For the LLM it is *a map it can walk*. Answers "what kind of thing is this, and what follows?" Tech: OWL/RDFS, SHACL, SKOS, property-graph schema.
- **Knowledge graph** — the ontology with real instance data loaded (nodes + edges with identifiers). Answers "how is this thing connected to that one?" Tech: Neptune, Neo4j, RDF triplestore.

> The semantic layer governs how to **compute a number correctly**; the ontology governs how the world is **connected and what follows from it**. One protects you from arithmetic that is wrong; the other lets you ask questions arithmetic can't answer.

## The Worked Example (the whole argument in one case)

VP asks: *"Our outpatient imaging denials spiked in Ohio last quarter. Why, and what is it costing us?"*

- **Ungoverned agent** (text-to-SQL over 4,100 columns): grain error (header vs line), unions rejections into denials, counts reversals/duplicates/patient-responsibility as denials, prices on *billed* charges. Reports **34.5% (+9.6 pts), $53.9M**, blames provider billing errors, recommends provider education + hire appeals staff. *Every number wrong, recommendation backwards, cause fabricated as confident narrative.*
- **Governed agent** (three typed tools — `query_metric`, `traverse_graph`, `search_policy` — no raw SQL): resolves to `first_pass_line_denial_rate` v4.2 (line grain, date-of-service anchor, PR/duplicate/reversal excluded), decomposes variance via CARC families, traverses ClaimLine→Coverage→Plan→UMPolicy→ProcedureGroup, **reasons from absence** (no X12 278 on file), rolls 9 TINs up to health system HS-14, cites MP-RAD-114 §4.2 and contract §7.3. Reports **11.2% (+3.3 pts), $4.7M allowed**, root cause = *the plan's own* UM policy change (UM-RAD-2026, eff 2026-04-01) with HS-14 omitted from the notification cohort in apparent breach of a 120-day notice clause.

Same model, same question, same warehouse. The only difference is a semantic layer and ontology between the model and the data.

## Key Takeaways

- **Six correct answers to one question.** "What's our denial rate?" spans 6.9%→34.5% on the *same quarter of the same data* — pure semantics, not data quality. The semantic layer doesn't pick a winner; it gives each definition a name, grain, exclusion set, owner, and version so the agent must resolve to exactly one and stamp which.
- **Six failure modes on payor data:** vocabulary (every word means four things), grain (unit of analysis shifts mid-question), codes-as-meaning (business logic lives in values like `CLP02='4'`, not column names), time (everything effective-dated), restatement (claims rewritten after the fact), consequence (the answer is a regulated artifact). *None of these look like failures* — a hallucinated join/grain/definition produces a plausible number that survives into a board deck.
- **The finding is in what isn't there.** The load-bearing move is reasoning over *absence* (`WHERE NOT EXISTS` / `¬∃ AuthRequest`): retrieval can't fetch a document nobody wrote, but a reasoner can still tell you it's missing. This is the class of question SQL alone and vector RAG alone both fail.
- **Text-to-metric, not text-to-SQL.** Collapses the model's job from "author correct healthcare-finance logic" (research) to "pick the right pre-approved definition and filters" (a classification problem LLMs are good at). *The constraint is the capability.*
- **Both layers are code** — OWL/Turtle ontology, SHACL shapes that fail the CI build on violation, YAML metric definitions, Cypher traversals, an MCP `tools.json`. If semantics live in a slide deck or a steward's memory, no agent can use them.
- **Cheaper *and* more accurate.** ~30 metric defs + a 17-class graph schema (a few thousand cacheable tokens) beats a truncated 4,100-column dump re-sent every turn.
- **Seven properties of the architecture, not the model:** correctness (hallucinated logic structurally impossible), consistency, reasoning depth, auditability, safe autonomy (agents can *act* because decisions came from auditable declared rules), efficiency, reuse. *Swap in next year's frontier model and you keep all seven; skip the layers and next year's model is wrong faster.*
- **The reuse ratio is the business case.** Nine payor use cases repeat the same ~10 classes — you build one ontology, badly at first, then amortize. Fund it as shared infrastructure with a first anchor use case, not as a line item inside one use case.
- **Build without a three-year program:** pick one *decision* (not one dataset), write the 20 questions first, model 12–20 classes and stop, register 15–30 metrics with the fights resolved in writing, ship the agent ugly in week 6, build the eval set before the demo, then expand. 8–14 weeks to a usable governed agent on one decision for a mid-size plan with conformed data.
- **Anti-patterns (by frequency):** the academic ontology with no consumer; semantic layer as a BI rename; skipping the grain conversation (highest-cost omission); ontology without terminology mappings; "text-to-SQL with extra steps" (leaving the raw SQL tool enabled "for flexibility"); no owner per metric; governance deferred to phase two.

## Why It Belongs Here

This is the **enterprise-data instantiation** of theses Planner already holds. See [[semantic-layer-and-ontology]] for the promoted concept and cross-links.
