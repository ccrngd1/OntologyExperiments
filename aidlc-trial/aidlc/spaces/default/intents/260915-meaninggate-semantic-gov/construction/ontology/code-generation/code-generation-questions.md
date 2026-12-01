# Code Generation Questions — unit `ontology`

## Plan Approval

The plan is in `./code-generation-plan.md` and the test instructions in
`./unit-test-instructions.md`. Both are derived from four design stages that are all
`READY`.

**What gets built.** Seven source modules plus `shapes.ttl` under
`meaninggate/ontology/`, and six test modules plus `_support.py` under `tests/ontology/`,
implementing 47 of the 48 checks in `../infrastructure-design/cicd-pipeline.md` — check 1
is a script that already passes.

**The unifying obligation is that this unit must be a gate that cannot pass while being
broken.** Five properties were established by executing `rdflib`, `pyshacl` and `owlrl`
rather than reading their documentation, and three contradict the formulation a
reasonable author would reach for first:

- `pyshacl` reports `sh:sourceShape` as a **blank node** under the ordinary
  `sh:property` idiom, so the gate could not name what it rejected — `C10` unsatisfiable.
- `owlrl` does **not** flag the `owl:disjointWith` violation despite expanding the graph
  by 121 triples. It is pinned, so it is the obvious thing to reach for.
- An inverted `sh:not` flagged **2,000 of 2,000 clean claims** and would have passed all
  three `VC-4` rejection tests. Only the clean control caught it.
- The two named exception types were **not** exhaustive; a third propagated and broke the
  three-outcome contract.
- SHACL cost tracks focus nodes, not triples — a 15.5× speedup from reformulating.

**What the plan deliberately does not do:** no line-coverage gate (you settled that on
2026-09-24), no `VC-1` zero diff or `AC9.2.3` sweep or ungoverned-path walk (all need
`U5`/`U7`, recorded as obligations), and no fourth member added to `ViolationShapeName`.

**One thing worth your attention.** Step 1 resolves an open mechanism by execution before
anything depends on it: whether `shapes.ttl` loads from the package via
`importlib.resources`. Sixteen checks load that file, so if the mechanism does not work
they fail at collection rather than on their merits.

**Two carried corrections the code resolves.** `../nfr-design/security-design.md` is
frozen with a stale "two exception types" count and an overclaim that pre-parsing always
names the broken shape. The code follows the corrected statement recorded on the
`NFR16.3` row of `../nfr-design/traceability.json` — three named types, attribution for
syntax-invalid bodies only. This plan is the operative instruction where the frozen
document and the live record disagree.

[Approval Fingerprint]: sha256:v3:43c317fa624086b94a7283d350a81276584ff21d2e4bf312bf424630a2f02846
[Planned Source]: d56a52a3a80324d5230490dcc0738a0f0a147844524789205febc6d91706da9d

- "Approve Plan" — proceed to code generation
- "Request Changes" — say what should change and the plan is revised first

[Answer]: Approve Plan
