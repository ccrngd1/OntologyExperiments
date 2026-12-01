# External Dependency Map — MeaningGate

Things outside this build that can hold a **Bolt** up, where a Bolt is one build pass over a piece of the work
that ends in something that runs.

This map is short, because the project is almost entirely self-contained: no deployment, no environments, no
service, no other team, no approval chain. But "almost" is doing real work in that sentence, and the four
entries below are the exceptions.

## Gated items

| Item | Owner | Lead time | Blocks | If it slips |
|---|---|---|---|---|
| **`OQ1`: a source for real payor column naming** | The human (cc) | Unknown; a reading task, not a procurement one | Bolt 4's register sign-off (`AC6.1.2`, `AC6.1.3`) | Bolt 4 completes its code but not its definition of done. Bolts 5 and 6 can proceed on the schema as generated; the unsigned register becomes debt carried into Bolt 7, where `VC-7`'s credibility is on the line. |
| **AWS Bedrock model access and credentials** | The human's AWS account | Minutes if already enabled; longer if model access must be requested | Bolt 7 (harnesses), Bolt 8's scoring run, Bolt 10's full run | Bolts 1–6, 9's credential-free assertions, and the model-free command all still work. The thesis cannot be observed and the demo cannot be run end to end. |
| **Model spend for at least 23 calls per full run, plus 45–55 per scoring run** | The human's budget | None | Bolt 7 onward, per run rather than once | Nothing blocks, but the ungoverned distribution needs at least twenty distinct live calls (`OC-1`) and a cache may only replay recorded distinct runs, never manufacture variance. Under-running the iteration count invalidates the measurement rather than degrading it. |
| **A publication target, if the repository is to be shared** | The human | Unknown | Nothing in the build | No remote is configured, so "merge to trunk" means a local merge and nothing is published. `LC-2`'s clone-and-run is still verifiable locally in a throwaway directory. The licence lands in Bolt 1 so that sharing is not blocked on it later. |

## Deliberately not on this list

- **The warehouse query engine.** This was an open external dependency through five stages and is now
  resolved: `duckdb` 1.5.5, verified by execution, with the evidence committed as
  `../contract-design/engine-verification.py`. It installs from a wheel with no build step, so it is an
  ordinary pinned dependency rather than a gated item.
- **`rdflib` and `pyshacl`.** Mandated by `TC-4` and confirmed at intent capture. Their exact versions are
  owed to NFR Requirements, which is a sequencing note rather than an external blocker — nobody outside this
  build has to supply anything.
- **Deployment, environments, infrastructure, containers.** All out of scope (`Q9`). Distribution is the
  repository itself and shipping means a clean clone runs.
- **Continuous integration.** None exists and nothing gates a merge today; the checks adopted here run
  locally. That is a recorded state of affairs, not a dependency on anyone.
- **Any second person.** One operator (`OC-3`). No hand-off, no cross-team review, no approval chain. This is
  why the list is four rows rather than a wall.

## The one that is easy to under-read

`OQ1` is the only entry whose owner is the human and whose slippage cannot be worked around by anything in the
build. The other three are availability or money, and each has a documented degraded path — credential-free
tests, the model-free command, a local clone check.

`OQ1` has no degraded path. `AC6.1.3` is deliberately a human sign-off rather than an automated check, because
the property it establishes — that the schema's naming is realistically ambiguous rather than deliberately
misleading — has no oracle in this workspace. `VC-7` rests on that judgement, and `VC-7` is the criterion the
whole demonstration's credibility depends on. It appears here as an external dependency rather than a task
because the source is genuinely outside the repository, and nothing the build does brings it closer.

## Sources

- `../user-stories/stories.md` — `OQ1`, `AC6.1.2`, `AC6.1.3`, `AC3.5.1`.
- `../requirements-analysis/requirements.md` — `FR4.5`, `FR9.3`, `FR9.8`.
- `../../ideation/feasibility/constraint-register.md` — `OC-1`, `OC-3`, `TC-4`, `LC-2`, `VC-7`, `DC-1`.
- `../contract-design/contract-summary.md` — the resolved engine, the pinned-versus-unpinned dependency split,
  and the credential boundaries per command.
- `aidlc/spaces/default/memory/team.md` — no deployment, no continuous integration, no remote configured, the
  licence timing, and the cache policy.
- `bolt-plan.md` — the Bolts each item blocks.

## Assumptions & Open Questions

- **A1 — Bedrock model access is assumed available but unverified.** The framework routes through it and the
  environment declares a region, but no live call has been made in this workflow. Bolt 3's model client is the
  first thing that would find out; Bolt 7 is the first that depends on it.
- **A2 — No lead time is recorded for `OQ1`** because it is a reading-and-judging task rather than a request to
  another party, and nothing upstream estimates it.
- **A3 — Spend is unbounded and unestimated.** Twenty-three calls per full run is the documented default, and
  the README carries a cost line — itself one of the ten corrections owed — but no budget ceiling is recorded
  anywhere.
