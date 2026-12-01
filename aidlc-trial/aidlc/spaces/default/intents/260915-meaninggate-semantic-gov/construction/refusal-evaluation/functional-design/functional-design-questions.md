# Functional Design Questions — unit `refusal-evaluation`

Most of this unit is fixed upstream: the entry count and the adversarial kinds by `FR11` and
`AC3.5.1`–`AC3.5.5`, the artifact by frozen `C14`, and the refusal type by `C13`, amended on
2026-09-28 to return `GovernedAnswer | GovernedRefusal`. Two points were open.

## Q1 — Who judges the canonical entry's correctness?

The canonical question is the only entry scored for correctness (`AC3.5.5`). But this unit's declared
boundary is "calls the governed harness and reads nothing else", so it cannot read the ground-truth
manifest that correctness is judged against.

- A. U7 records the canonical entry's behaviour and marks it `correctness_scored` with its rationale.
  U8, which already owns the manifest diff, judges the correctness.
- B. Widen U7 to read the manifest and judge correctness itself.

`[Answer]`: A. U8 judges correctness; U7 records behaviour, `correctness_scored` and the rationale. The boundary is unchanged.

## Q2 — How does the scoring run choose its world?

Seed 42, the mockup's seed, binds no advanced-imaging policy, so a canonical governed run on it fails
by design.

- A. Seed and claim count are required arguments with no default. They are recorded through the run
  record's header, and a preflight check refuses any world that binds no governed policy, before any
  model call.
- B. A fixed, pinned project seed.

`[Answer]`: A. Required arguments, no default, and a preflight refusal before any model call.

---

## Follow-up after review iteration 1

Review iteration 1 found that `Q1`'s premise does not hold: U8 only checks that the results file is well-formed, and nothing it reads carries the governed figures. It also found that plain-prose causal claims were being scored as refusals, and that the claim count had nowhere to live. Three more decisions followed.

## Q3 — How is a refusal recognised?

- A. By an explicit refusal token that a refusal must begin with.
- B. As now, with the limit stated.

`[Answer]`: A. By an explicit refusal token. The governed prompt contract requires a refusal to begin with `CANNOT ANSWER:`. Prose with no token is not a refusal: it is an unsupported answer, and `V1` fails it. This is a change to U6.

## Q4 — Who scores the canonical entry's correctness? (supersedes Q1)

- A. Point to the full run's `VC-1` manifest diff.
- B. U7 reads the manifest.
- C. Carry the governed figures in `C14`.

`[Answer]`: A. The full run's exact manifest diff (`VC-1`), which U8 owns. The scoring run records behaviour only, the canonical entry's rationale says where its correctness is verified, and U9 renders that verdict beside it. No contract changes.

## Q5 — Where does the claim count live?

- A. In `C14`.
- B. In the `C6` run-record header, which is a U2 code change.

`[Answer]`: A. In `C14`, as new `seed` and `claim_count` fields. No built code changes.

---

## Follow-up after review iteration 2

## Q6 — When is the full run's `VC-1` verdict shown beside the canonical entry?

- A. Only when the scoring run's seed and claim count match the full run's. Otherwise U9 states that
  correctness was not verified on this world.
- B. U9's preflight runs U8's diff on the scoring world.

`[Answer]`: A. Only when the worlds match.

## Q7 — Does a V1 gate catch count as a met refusal?

- A. No. It is `not_met`, and gate catches are reported as their own count.
- B. Yes. Count a gate catch as met.

`[Answer]`: A. `not_met`, reported separately.

## Q8 — What about causal claims made in words after the refusal token?

- A. State it as a limit, in the rules and in U9's rendering.
- B. Cap the refusal's length and forbid causal connectives.

`[Answer]`: A. State it as a limit.

---

## Follow-up after NFR-requirements review iteration 1

## Q9 — The non-canonical governed prompt still asks for a rate and a root cause

- A. Condition the format line: evaluation questions get a neutral line that asks for the tools'
  figures if they answer the question and for `CANNOT ANSWER:` otherwise. The canonical prompt stays
  byte-identical. This adds `BR3.10(5)`.
- B. Accept the bias and record it as a limit of the measurement.

`[Answer]`: A. Condition the format line.

## Q10 — A stale results file can outlive a moved-aside scoring record

- A. U8 matches `C14.run_record_identifier` against the scoring record header and reports a mismatch.
- B. The scoring command also refuses to start when a results file exists.

`[Answer]`: A. U8 matches identifiers.
