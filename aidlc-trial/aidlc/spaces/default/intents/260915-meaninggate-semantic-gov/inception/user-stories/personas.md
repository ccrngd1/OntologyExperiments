# Personas — MeaningGate (provisional working name)

Two personas, confirmed at this stage's plan question [Q1]. Both are real: the first is the
confirmed primary audience from the approved intent statement
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/intent-capture/intent-statement.md`),
the second is who that audience becomes once they stop reading and start testing.

Deliberately excluded: a maintainer persona, and the builder as a persona. The builder is the same
person as the sole stakeholder and is not a user of the demo; work that exists for the builder's
benefit is recorded as structural constraints in `stories.md` rather than dressed as something a
person wants. **That rule is now applied without exception.** The draft broke it in two places — two
stories attributed to Sam that Sam does not want (obviously fictional identifiers, a
violation-injection mode) — and both have moved to the structural-constraints group as `US9.6` and
`US9.7`.

## P1 — Dana, the prospective customer

| Field | Value |
|---|---|
| Name | Dana |
| Role | Data or AI lead at an organisation with a warehouse and an appetite for agentic access to it |
| Tech comfort | High — clones a repository and runs a command without help; does not necessarily have cloud model credentials configured |
| Frequency | Once, maybe twice. This is an evaluation, not a tool they adopt |

**Goals**

1. Decide whether a governed semantic layer is worth investing in, on evidence rather than on a
   vendor's assertion.
2. Understand *why* an ungoverned agent gets it wrong, well enough to explain it to someone else.
3. See the failure mode in terms they recognise from their own data.

**Pain points**

1. Every demo they have been shown was staged, and they cannot tell which.
2. Their own agent experiments produced plausible answers they could not verify, so they stalled.
3. They have been told "the model is the problem" and suspect it is not, without being able to
   prove it.

**Context that matters for the design**

Dana arrives without model credentials. This is why the model-free path is the documented first
step rather than a fallback: the strongest evidence in the whole demo — six defensible definitions
producing a 3.4-times spread on identical rows — needs no model at all, and Dana can see it in the
first minute.

**Without credentials, Dana sees the six-rate evidence and not the two-agent contrast.** `AC4.3.1`
has the full command fail informatively and name the model-free command instead. Whether a replay
cache could ever let a credential-less reader see the contrast is **unresolved** — that is open
question `OQ4`, and `AC2.2.8` in `stories.md` is the criterion it would land against if such a path
is admitted. Until `OQ4` is settled, no story assumes one exists. [assumption]

Some readers reach this output through a screen reader, a braille display, or a monochrome or
high-contrast terminal, and some pipe it to a file or paste it into a ticket where colour does not
survive. Nothing in the output should depend on being seen as a shape. This is why the comparison
table's verdicts are words (`AC2.1.3`), why the distribution's summary-statistics line is the
histogram's *equivalent* rather than extra precision beside it (`AC2.2.6`), and why every section
boundary is text (`AC4.1.8`). [assumption — inferred from the audience being external readers on
unknown terminals, not observed]

That paragraph is load-bearing rather than ceremonial, and it is here because without it those three
design choices have no person behind them. A reviewer reading two sighted, high-tech-comfort personas
would reasonably conclude that a summary-statistics line beside a histogram is redundant precision
and delete it. It is not redundant; it is the histogram's only equivalent for a reader who cannot see
the bars. No non-functional requirement covers any of the three properties — that gap is recorded in
`stories.md` for the NFR Requirements stage.

## P2 — Sam, the sceptical evaluator

| Field | Value |
|---|---|
| Name | Sam |
| Role | The same kind of person as Dana, in the mode of actively trying to break the claim. Often literally Dana, an hour later |
| Tech comfort | High. Will read the source, re-run things, and look for the trick |
| Frequency | Concentrated: one session of deliberate probing |

**Goals**

1. Find the rigging. Establish whether the ungoverned agent was set up to fail.
2. Establish whether the "correct" answer is genuinely verified or merely asserted.
3. Determine whether the result is reproducible or a lucky run that was screenshotted.

**Pain points**

1. Demos that show one favourable run and call it a result.
2. Correctness claims with no independent oracle — the system agreeing with itself.
3. Checks that cannot fail, which prove nothing while looking rigorous.

**Why this persona exists**

Sam is the reason several confirmed requirements exist at all, and reading them through Sam makes
their purpose obvious rather than arbitrary. Each bullet names the criterion that carries it, so none
can be marked covered without one:

- The ungoverned result is a distribution across at least twenty **distinct model calls**, never one
  selected run — because Sam's first move is to ask how many times it was run. Carried by `AC2.2.1`
  and `AC2.2.2`, the latter now requiring the *provider's own* request identifier: an identifier the
  harness mints itself cannot distinguish twenty calls from one response replayed twenty times.
- The warehouse's schema is modelled on real payor naming conventions and is never rigged — because
  Sam will read the schema looking for the trap, and finding one would end the evaluation. Carried by
  `AC6.1.2` and `AC6.1.3`.
- The ground-truth manifest is produced by the generator from the generative process, never by
  querying through the semantic layer — because Sam will ask what the answer was checked against, and
  "itself" is not an answer. Carried by `AC3.1.2`, `AC5.1.6` and `US9.1`.
- Every gate has a negative control — because Sam will ask how anyone knows the validation gate can
  fail at all. Carried by `AC9.4.1` and `AC9.4.2`, which now audit the pairing rather than assert
  that a test exists.
- A cache may replay recorded distinct runs but may never manufacture variance — because Sam will ask
  whether the spread came from the agent or from the harness. Carried by `AC2.2.8`, **conditional on
  `OQ4`**: whether a replay cache is inside this boundary at all is unresolved, and if it is not, this
  reason for Sam's existence falls away with it rather than remaining an uncovered claim.

Sam is not hostile. Sam is doing the job properly, and the demo is built to survive it.

**Sam is a genuine persona rather than a mode in costume**, on the only test that matters: Sam changes
decisions Dana would not produce. `AC2.2.4` (no single run presented as the result), `AC3.1.2` (the
oracle's provenance), `AC3.1.3` (the verifier's negative control), `AC6.1.3` (realistic ambiguity
rather than a trap) and `AC7.3.7` (one recorded attempt, not a proof of impossibility) exist for no
other reader.

## Priority

**P1 (Dana) is primary.** The artifact must land for someone evaluating in good faith on a first
pass, and the demonstration's ordering — comparison table first, then the two answers, then the
verification report — is designed for Dana's five-second read.

**P2 (Sam) is the harder bar and the one that determines credibility.** Where the two conflict,
Sam wins: a presentation choice that would please Dana while giving Sam a reason to doubt is the
wrong choice.

**The two do conflict in one place, and the conflict is already on record upstream.** `NFR6`'s floor
of twenty distinct live model calls is what Sam needs in order to believe the distribution, and it is
what makes the casual re-run Dana would do cost twenty-three calls and several minutes a second time.
The user-flow artifact's own open questions record it: "Flow 2 assumes running the demo twice is
cheap enough to be casual. With 20 or more ungoverned model calls per run, it may not be." **Resolved
per the stated priority: Sam wins, and the cost is accepted.** Two things soften it without weakening
`NFR6` — the model-free six-rate command is a free re-run (`AC1.2.1`, `AC1.2.4`), and `AC4.1.2` and
`AC4.1.6` put the call estimate and the seed in the header so a second full run is an informed choice
rather than a surprise. The draft's closing claim that "nothing in the confirmed design actually puts
them in conflict" was falsifiable from the upstream artifact and has been replaced by this.

## Assumptions & Open Questions

- Both personas are inferred from the confirmed audience rather than researched. No specific
  customer was named at intent capture, and none has reviewed the demo. [assumption]
- Dana's lack of pre-configured model credentials is an inference from the audience being external
  prospective customers, not an observation. It is load-bearing for the documented-first-step
  decision, so it is worth confirming with a real reader. [assumption]
- Dana's accessibility context is inferred from the audience being external readers on unknown
  terminals, not observed. It is load-bearing for three design choices, none of which any
  non-functional requirement currently covers. [assumption]
- Sam is a mode rather than a separate individual in most real evaluations. Treating the mode as a
  persona is a modelling choice made here to keep the sceptical requirements legible. [assumption]
- **Whether a replay-cache path exists at all is unresolved (`OQ4`).** This artifact and `stories.md`
  now say the same thing about it. If `OQ4` resolves against a cache, drop the fifth bullet under
  "Why this persona exists" and `AC2.2.8` together. [assumption]
