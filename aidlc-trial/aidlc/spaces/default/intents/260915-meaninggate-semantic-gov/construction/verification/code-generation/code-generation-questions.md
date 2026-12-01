# Code Generation Questions — unit `verification`

## Plan Approval

The plan is in `./code-generation-plan.md`, with its embedded Testing Contract, and the test
instructions are in `./unit-test-instructions.md`. Together they implement checks `V1`–`V91` and the
opt-in `VL1` of `../infrastructure-design/cicd-pipeline.md`.

**Two phases, each ending in a commit that you make.** The developer never commits.

- **Phase 1 (steps 1–10):**
  - U8 writes the reference-spike pin: six files, with the spike byte-untouched at its root path and
    U1's exclusions still in place.
  - The six stop-point checks run. The ancestry check reports `SKIPPED` until commit 1 exists.
  - Then **STOP for COMMIT 1**. Everything U1–U7 built is untracked today, so commit 1 includes it.
    The plan lists the paths to commit and the paths never to stage.
- **Phase 2 (steps 11–39):**
  - It starts only after commit 1 exists and the ancestry check reports `PASS`.
  - The spike is renamed, gets the comment on its load-bearing draw, and has its 17 lint fixes
    applied. U1's exclusions and guard tests are lifted.
  - U3's manifest change: three new fields and the actual claim count.
  - U8's remaining modules and checks, the order-independence script, and the live check.
  - The whole suite, lint, types, and the 120 s budget.
  - Then **STOP for COMMIT 2**.

**Carried from the frozen infrastructure-design review:** `components.md` is cited, and the budget
compares U8's share against 120 s.

**Nine points the plan resolved from the built source.** They are listed under its Assumptions. For
example: some checks share one module fixture, which merges three test modules, and the `-B` rule
applies to Python subprocesses only.

**Coverage:** there is no numeric gate, per `team.md`. The figure is reported.

[Approval Fingerprint]: sha256:v3:215941150ba6ccab91174d3866ba09d537758b12232b1e4fd554c61a38ae6088
[Planned Source]: aecff2bdacf522543dfbf7f289805f2ffc1e40962b00d3263f31bdecbcd072c6

- "Approve Plan" — proceed to code generation
- "Request Changes" — revise the plan

[Answer]: Approve Plan
