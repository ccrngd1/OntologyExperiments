# Code Generation Questions — unit `foundations`

## Plan Approval

Approve this exact Code Generation plan?

Covers `code-generation-plan.md` (including its embedded Testing Contract) and
`unit-test-instructions.md`.

**What the plan does.** Implements the three components of `foundations` —
`RunRecordStore`, `ModelClient`, `OutputVocabulary` — in twelve ordered steps across four source
modules and four test modules, following the affirmed `custom` methodology: implement a layer, then
write and run its assertions before the next layer begins, three times over.

**Thirty-two test instructions**, covering the twenty-four checks from
`../infrastructure-design/cicd-pipeline.md` plus eight more for `BR1.x` rules the check list did not
enumerate. Four are negative controls. No credentials, no spend, no network.

**Two decisions taken in this plan** because nothing upstream fixed them, both recorded so they are
visible rather than buried:

- The retry ceiling is **3 attempts per iteration** with backoff from 0.5s capped at 4s. The
  `nfr-design` review was right that the earlier deferral pointed at a run-duration estimate that
  exists in no artifact.
- A hard API rule on the vocabulary: **no function other than `render_untrusted` accepts a raw `str`
  of external text**. This is what makes `D3`'s routing guarantee rest on a stated shape plus tests
  rather than on a claim about language-level prevention.

**One conflict surfaced, not resolved.** The resolved Testing Contract carries an **80% line-coverage
floor** from the `mvp` scope default. The affirmed team posture records **no numeric coverage floor**,
with stated reasoning that `VC-1`–`VC-7` are the bar and that line coverage may be reported but is not
a gate. This stage's Critical Rules forbid relaxing a defined target to make a step pass, so the plan
neither drops the floor nor adopts it: coverage will be measured and reported, and whether it **gates**
is yours to settle. Nothing in the plan is shaped to hit a percentage.

[Approval Fingerprint]: sha256:v3:be56b041fdd4e58739090102c8dc88fa48e0cfd94e47ecb412d8fbab16218fda
[Planned Source]: 9f452db672709f426c2f5048408f69554a4e54152b3bd3da50c73446fbdce87e

- "Approve Plan" — proceed to code generation
- "Request Changes" — revise the plan

[Answer]: Approve Plan
