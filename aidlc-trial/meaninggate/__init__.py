"""MeaningGate - a demonstration that governed semantics drive answers.

One business question, two agents, the same model and the same synthetic
payor-claims warehouse, divergent answers. The ungoverned agent gets one general
SQL tool over a deliberately cryptic schema; the governed agent gets typed tools
over a semantic layer and an ontology.

This file carries only the package's public surface - which is currently empty,
because `packaging` (Bolt 1) ships configuration and documentation rather than
behaviour. Internal wiring never belongs here (affirmed practice).

The layer packages arrive in later Bolts, in dependency order:
    foundations, synthetic_data, ontology, semantic_layer, harnesses,
    refusal_evaluation, verification, runner
"""

__all__: list[str] = []
