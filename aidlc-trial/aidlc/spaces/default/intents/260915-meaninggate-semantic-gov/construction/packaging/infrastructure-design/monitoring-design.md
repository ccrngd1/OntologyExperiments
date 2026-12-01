# Monitoring Design — unit `packaging`

**There is nothing to monitor, because nothing runs.** No service, no uptime, no request rate, no latency
percentile, no alert, no dashboard, no on-call rotation. Every Operation-phase stage is out of scope (`Q9`),
and the framework's observability defaults — service-level objectives quantified over rolling windows, alerting
thresholds set below breach — presume a running system with users.

What this project has instead is **one operator reading one command's output**. That output is the entire
observability surface, and it is designed rather than incidental. This document records what that means for
`packaging` and what it means for the units that own the surface.

## The observability surface is the terminal output

| Conventional signal | Its equivalent here | Owned by |
|---|---|---|
| Health check | The run either completes or fails informatively | `runner` (Bolt 10) |
| Error rate | The error-outcome count in the distribution observation | `verification` (Bolt 9) |
| Structured logs | The run record — one JSON Lines entry per iteration | `foundations` (Bolt 3) |
| Traces | The lineage identifier and graph path on every governed claim | `semantic-layer` (Bolt 6) |
| Alerting | Exit status: `0` all good, `1` broken, `2` thesis not demonstrated | `runner` (Bolt 10) |
| Dashboard | The seven output sections | `runner` (Bolt 10) |
| Audit trail | The pinned digest, the ground-truth manifest, the run record | `verification`, `synthetic-data` |

**The exit status is the alerting design.** Three values, a stated precedence (broken outranks
not-demonstrated), a closed set, and a final line naming the outcome in words for a reader who does not check
`$?`. That is the whole notification mechanism, and for a command-line artifact it is the right one — a reader
who runs it learns the result immediately, and a script that runs it can branch.

## What is genuinely unusual here, and worth designing rather than assuming

**Provenance is the observability requirement.** `VC-6` requires every governed claim to resolve to a metric
version, a graph path, a policy citation and a lineage identifier. That is stronger than most production
logging: it is not "what happened" but "why this number is this number, traceable to its definition". No
conventional monitoring stack provides it, and it is the project's actual observability thesis.

**The run record is append-only and survives a crash.** One header line, one line per iteration, a terminal
completion record. The *absence* of the completion record is itself a signal: it marks a run that crashed or was
interrupted. That is a deliberate design property, not an accident of the format.

**Reproducibility replaces retention — for the generated data and the governed answer, but NOT for the
ungoverned run record.** `TC-7` makes *generation* byte-identical from a fixed seed, so the world, the manifest
and the governed answer can be recreated exactly rather than remembered; there is no retention policy for those
because there is nothing to retain that cannot be regenerated.

The ungoverned run record is the exception, and it is a real one. It is at least twenty **distinct live model
calls** (`OC-1`), and the affirmed practice forbids a cache standing in for a live measurement — so a
distribution over those calls is by construction *not* reproducible: recreating it would require the very cache
the project bans. That record is therefore **irreproducible evidence that must be retained**, which is exactly
why `packaging`'s single contribution below is to keep it out of `.gitignore`. An earlier version of this
section claimed nothing needed retaining and simultaneously spent its whole contribution protecting the record
— the two could not both be true. The record is retained; the generated data is regenerated. Different
artifacts, different rule.

## What `packaging` contributes

Almost nothing, honestly, and the two things it does are both negative constraints:

1. **`.gitignore` must not exclude the run record.** It is the project's structured-log equivalent and a reader
   should be able to see it. Excluding it would remove the only per-iteration evidence the demo produces.
2. **`.gitignore` must exclude the disposable warehouse.** The opposite judgement for the opposite reason: it is
   transient state, it may have been mutated by model-authored SQL, and a committed copy would be misleading
   rather than informative.

That is the entire monitoring contribution of this unit. It is small because `packaging` ships a manifest and a
README, and pretending otherwise would pad this document.

## Considered and not applicable

| Area | Why not applicable |
|---|---|
| Service-level objectives | No service, no availability to measure, no users to have expectations |
| Alerting thresholds | Nothing runs unattended, so nobody is asleep when it fails |
| Metrics backend, time-series storage | One run at a time, read immediately by the person who started it |
| Distributed tracing | One process, no network hops between components |
| Log aggregation and retention | One machine, and any run is exactly reproducible from its seed |
| Incident response, runbooks, escalation | Out of scope (`Q9`); there is no production to have an incident in |
| Synthetic monitoring, canaries | Nothing deployed to probe |
| Performance monitoring | No performance requirement applies to a `packaging` unit; the run's duration estimate is a courtesy in the header, not a target |

## Sources

- `aidlc/spaces/default/memory/team.md` § Deployment — `Q9`, every Operation stage out of scope.
- `aidlc/spaces/default/memory/phases/operation.md` — the observability defaults this project cannot use, read
  to confirm they presume a running service.
- `../../../inception/contract-design/contract-summary.md` — `C1`'s exit statuses and section order, `C6`'s
  run-record format and its terminal completion record, `C11`'s four-part provenance, `C15`'s distribution
  observation.
- `../../../inception/refined-mockups/interaction-spec.md` — the output surface as designed.
- `../../../../ideation/feasibility/constraint-register.md` — `TC-7`, `VC-6`.

## Assumptions & Open Questions

- **A1 — The three accessibility properties are the closest thing to an observability quality bar**, and they
  have no non-functional requirement covering them. That is item 3 of the corrections register, owned by
  `foundations` and `runner`. Recorded here because the output surface *is* the observability surface, so a gap
  in its accessibility is a gap in whether the signal can actually be read.
- **A2 — Nothing records how long a run should take.** The run header states an expected duration, and no
  artifact says what value it should carry or what happens if the run exceeds it. `runner` owns that at Bolt 10.
- **A3 — There is no observability of the workflow's own failure modes.** If the generator silently produced a
  different world, the verification suite would catch it; if the verification suite silently passed when it
  should not, nothing would. That is what the negative controls exist for, and they are `verification`'s at
  Bolt 9 — the residual risk is a negative control that is itself wrong.
