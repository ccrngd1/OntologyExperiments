# Code Generation Questions — unit `harnesses`

## Plan Approval

The plan is in `./code-generation-plan.md`, with its embedded Testing Contract, and the test
instructions are in `./unit-test-instructions.md`. They implement checks 1–63 of
`../infrastructure-design/cicd-pipeline.md`.

**What gets built.** Seven modules under `meaninggate/harnesses/`: the transport adapter, the
ungoverned harness, the governed harness and its enumerations, `present`, and the canonical question.
Also eight test modules, plus the opt-in `live_model` observations `L1` and `L2`.

**What changes outside this unit.** You accepted each of these at a design review:

- **U2 (built code):** `retry_attempts` is attached to the original exception on both of `invoke`'s
  raise paths, with the exception type unchanged. It must be that form, or U2's own tests break.
- **U2 (addition):** a shared, pure rate and dollar extractor.
- **U1:** the `live_model` marker is registered in `pyproject.toml` and excluded by default.

U2's whole suite must stay green before this unit depends on it. The plan stops there if it doesn't.

**Two points the plan settles from the built source rather than leaving to the developer:**

- **Tool schemas travel inside U2's `tools: tuple[str, ...]` as JSON specifications.** Each one
  carries the legal enum values, so the model sees them and U2's protocol does not change. Each
  harness renders its conversation into the single prompt string on every round trip. The loop
  ceiling is eight round trips per iteration.
- **The governed traversal and policy tools take this unit's own enums**, mapped inside the coercion
  site to U4's identifiers. U4's identifiers are `str` NewTypes, which would fail `AC9.2.3` if exposed
  to the model.

**Coverage:** no numeric gate, per `team.md`. The contract still lists the `mvp` scope's 80% floor,
and the plan states why it is set aside, as the semantic-layer plan did. The figure is reported.

**The governed answer is shorter than the mockup** by the two derived figures you withdrew.

[Approval Fingerprint]: sha256:v3:21bb1e1340df831036d3717112eb68806bc87de94ebe0fa3e53a82a3ec120c36
[Planned Source]: 4e82f17f36acabea63ad2ea199a594471481543721b31f045fb3a96b0c8bd19d

- "Approve Plan" — proceed to code generation
- "Request Changes" — revise the plan

[Answer]: Approve Plan
