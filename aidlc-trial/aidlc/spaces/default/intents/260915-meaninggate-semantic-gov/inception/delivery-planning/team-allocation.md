# Team Allocation — MeaningGate

Which **mob** — the group that owns a piece of the build and approves its own work — takes each **Bolt**, where
a Bolt is one build pass over a piece of the work that ends in something that runs.

## There is one operator, so there is one allocation

Every Bolt is executed by the AI developer agent in this session, with the human approving at each gate.

| Bolt | Unit(s) | Owner |
|---|---|---|
| 1 `packaging-and-corrections` | U1 `packaging` | `aidlc-developer-agent` |
| 2 `reference-pin` | part of U8 `verification` | `aidlc-developer-agent` |
| 3 `foundations` | U2 `foundations` | `aidlc-developer-agent` |
| 4 `synthetic-data` | U3 `synthetic-data` | `aidlc-developer-agent` |
| 5 `ontology` | U4 `ontology` | `aidlc-developer-agent` |
| 6 `semantic-layer` | U5 `semantic-layer` | `aidlc-developer-agent` |
| 7 `harnesses` | U6 `harnesses` | `aidlc-developer-agent` |
| 8 `refusal-evaluation` | U7 `refusal-evaluation` | `aidlc-developer-agent` |
| 9 `verification` | U8 `verification` (remainder) | `aidlc-developer-agent` |
| 10 `runner` | U9 `runner` | `aidlc-developer-agent` |

**No Program Board.** That artefact — the cross-team dependency wall that shows which team blocks which, and
when — exists to coordinate more than one mob. With one mob there is nothing to coordinate, so producing one
would be theatre.

**Team Formation did not run.** It is out of scope for this workflow, which is correct: constraint `OC-3`
records that decision authority rests with the single person running this workflow, so there was no team to
form.

## What this means in practice, and what it costs

**Decision authority.** `OC-3` again: one person decides. The affirmed practice is explicit that a practice
requiring a second person's pull-request review cannot be honoured here and is not claimed. **The workflow's
own approval gates are the review gate** — there is no second pair of human eyes anywhere in this project.

**The review substitute is real but partial.** Each stage's advisory reviewer pass is an independent read, and
in this workflow those passes have found substantive defects rather than nits. But a reviewer agent reads the
artifact, not the running system, and it cannot judge whether the generated schema is *realistically*
ambiguous — `AC6.1.3` is deliberately a human sign-off for exactly that reason. That judgement has no
substitute and no second opinion.

**Parallelism is forgone, not absent.** The dependency topology permits `foundations` and `synthetic-data` to
be built at the same time — they share no edge. With one operator there is nobody to build them in parallel,
so Bolts 3 and 4 run in sequence. This is recorded as a forgone opportunity rather than pretended away: if a
second person ever joins, that is the one place the graph already allows them to start.

**Check-in rhythm.** Not applicable. A check-in rhythm governs how often the orchestrator interrupts a *team*
building a unit it owns. With one session and one operator, every stage gate is a check-in and the human sees
each one.

## Sources

- `../../ideation/feasibility/constraint-register.md` — `OC-3`, the single-operator constraint.
- `aidlc/spaces/default/memory/team.md` § Way of Working — "We are one operator, not a team", and that the
  workflow's approval gates are the review gate.
- `bolt-plan.md` — the ten Bolts allocated above.
- `../units-generation/unit-of-work-dependency.md` — the parallel opportunity between `foundations` and
  `synthetic-data` recorded as forgone.
- `../user-stories/stories.md` — `AC6.1.3`, the human sign-off with no substitute.

## Assumptions & Open Questions

- **A1 — One human sign-off has no reviewer substitute.** `AC6.1.3` requires a person to judge that the
  warehouse's column naming is realistically ambiguous rather than deliberately misleading, naming the source
  consulted. `VC-7`'s credibility rests on it, and with one operator that judgement is unreviewed by anyone
  else. This is the sharpest cost of the single-operator constraint and it is not mitigable within this
  workflow.
- **A2 — No time estimates and no capacity model.** A single operator with no recorded deadline makes both
  meaningless here; Bolt complexity is relative, from Units Generation.
