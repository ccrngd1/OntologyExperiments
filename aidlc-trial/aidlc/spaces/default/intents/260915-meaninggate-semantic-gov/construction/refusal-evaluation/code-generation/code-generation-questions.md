# Code Generation Questions — unit `refusal-evaluation`

## Plan Approval

The plan is in `./code-generation-plan.md`, with its embedded Testing Contract. The test
instructions are in `./unit-test-instructions.md`. Together they implement checks `E1`–`E41` of
`../infrastructure-design/cicd-pipeline.md`.

**What gets built.**
- Four modules under a new package, `meaninggate/refusal_evaluation/`:
  - the authored question set, 45 to 55 entries, pinned by a committed digest;
  - its validator;
  - the `C14` results writer;
  - the scoring entry point.
- Five test modules, a committed `C14` fixture, and the opt-in live check `EL1`.

**What changes in U6.** These are the five `BR3.10` obligations you settled at design (`Q3`, `Q9`),
made **first**, one at a time. Each gets a control that is seen failing before its change, and a
green U6 suite after it.
1. `GovernedRunFailed` carries its error class.
2. The harness appends its own error iteration on a gate rejection, a turn ceiling, or a tool error.
3. A refusal needs the `CANNOT ANSWER:` token.
4. Evaluation questions get the conditioned format line.
5. Two glued-figure forms become figures.

The canonical and ungoverned prompts are pinned by digest **before** any edit, so the full run's
prompts provably don't change. The whole default selection must be green before U7's own code
begins. The plan stops there if it isn't.

**Coverage:** there is no numeric gate, per `team.md`, as in the earlier units' plans. The figure is
reported.

**The question sentences are authored during generation**, from the governed tools' own vocabulary,
and they are reviewed at this stage's code review.

[Approval Fingerprint]: sha256:v3:75f3acfebccf68e5d53d9d64d7b720def0fd760047b69e9ec2b4fdaa25ea3ed8
[Planned Source]: 8e882ff2a5ed973b18e89b843ea98345424114b207c6cd9b2a7e98972748d4e8

- "Approve Plan" — proceed to code generation
- "Request Changes" — revise the plan

[Answer]: Approve Plan
