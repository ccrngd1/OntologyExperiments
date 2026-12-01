# Functional Design Questions — unit `harnesses`

This unit is where the demonstration either earns its claim or cheats. Four of its twenty-four
acceptance criteria exist specifically to stop a dishonest shortcut, and one upstream open
question (`OQ4`) has been carried unresolved since requirements-analysis with you named as its
owner. It has to be settled here, because it decides whether `AC2.2.8` is a live criterion or a
void one.

Everything else in this unit is already fixed by frozen contracts (`C12`, `C13`, `C16`), by
`components.md`'s two component declarations, and by `US8.1`/`US8.2`/`US9.2`. I am not asking
about those.

---

## Q1 — `OQ4`: is a replay cache inside this unit's boundary at all?

**Why it cannot be deferred again.** `AC2.2.8` is written as *conditional on `OQ4`*. If a cache is
admitted, `AC2.2.8` becomes a criterion this unit must satisfy (the cache holds at least as many
distinct recorded provider request identifiers as there are reported iterations, and a replay that
would reuse one recorded response for more than one iteration is refused with an error). If a cache
is not admitted, `AC2.2.8` is void and `AC4.3.1`'s "here is what is missing" message — already
built in `foundations` — is the whole story for a reader with no model access.

**What is already decided and constrains every option.** `team.md` requires that the everyday test
run needs no model access, no credentials and no spend; that is satisfied either way, because the
live runs are a separate marker-gated command. And `project.md` § Forbidden already states that a
cache may *only* replay a recorded set of distinct runs and may never manufacture variance that was
not observed. So no option here can involve replaying one response twenty times.

**What changes between the options** is whether a prospective customer who clones the repository
and has no Bedrock access can see the ungoverned distribution at all.

- **A. No cache.** `AC2.2.8` is void. Without credentials a reader sees the governed answer, the
  verification report and the six-rate evidence, and a message naming what is missing. The
  ungoverned distribution is simply absent until someone runs it live. Least machinery, least
  surface for the dishonesty the constraint register is worried about.
- **B. A replay cache, recorded from a real live run.** `AC2.2.8` is live. The cache is a recording
  of a genuine twenty-call run: distinct provider request identifiers, one recorded response per
  iteration, and a hard refusal if a replay would reuse one. A credential-less reader sees the real
  measured distribution, labelled as a replay of a specific prior run rather than as this run's
  measurement. Costs: a cache format, and `OQ4`'s second half — what scrub it gets when the
  repository is shared.
- **C. A committed archival distribution, and no cache.** The recorded run ships as a plain
  evidence artifact that the runner can display, always labelled as a prior recorded run and never
  as this run's output. Mechanically simpler than B (no replay path, nothing intercepting the model
  client) and it still shows a credential-less reader real numbers. But it is not a cache, so
  `AC2.2.8` is void as in A, and the artifact's figures go stale silently if the generator changes.

`[Answer]`: A. No cache. `AC2.2.8` is void. `OQ4` is resolved against a replay cache being inside this boundary.

---

## Q2 — Does `AC9.2.3` bar the `str` parameter on the governed harness's own entry point?

`AC9.2.3` says no parameter of any public governed tool is annotated `str`. Contract `C13` declares
`GovernedHarness.answer(self, question: str) -> GovernedAnswer` and **explicitly refuses to decide
this**, recording that "`AC9.2.3`'s scope is not defined upstream, so whoever writes the check
decides."

The question text on that path comes from `refusal-evaluation`'s authored set, not from the model,
so it is not a channel for model-authored SQL. But if the check is written to scope itself, the
scoping decision is what the check is worth.

- **A. Scope `AC9.2.3` to model-callable tools, with an explicit recorded allowlist of
  orchestration entry points.** `answer()` is on the allowlist; the check asserts the allowlist is
  exactly one entry, so a second `str`-taking entry point cannot join it silently. Honest about the
  exemption and mechanically defended against growth.
- **B. Take the `str` away.** `answer()` accepts a typed `EvaluationQuestion` value object from the
  evaluation set. No exemption, no allowlist, and `AC9.2.3` applies with no scope caveat. Costs a
  change to frozen contract `C13`'s signature and a wrapper type that carries one string.
- **C. Scope it to model-callable tools and say so in prose only.** Cheapest, and the one option
  with nothing stopping a future `str` entry point from appearing.

`[Answer]`: A. Scope `AC9.2.3` to model-callable tools, with a recorded allowlist asserted to hold exactly one entry.

---

## Q3 — A model call that succeeds but produces no parseable rate: what is it?

`OutcomeKind` — already frozen in `foundations` — has exactly two members, `ANSWERED` and `ERROR`.
The ungoverned harness must extract a rate from free-form model prose to build `AC2.2.3`'s
histogram. Some fraction of genuine answers will not yield one: the model may refuse, hedge, answer
in dollars only, or give a range.

That run is not an `ERROR` — the call succeeded and the model answered. It is also not a number, so
it cannot go in a numeric bucket. `AC2.2.7` only tells me where *error* outcomes render.

- **A. `ANSWERED` with a null rate, rendered as its own labelled non-numeric row beside the error
  row, and excluded from the statistics with the excluded count stated.** Keeps `OutcomeKind`
  frozen, keeps the run visible, and keeps the median honest about what it was computed over.
  Requires the summary line to state two exclusion counts rather than one.
- **B. Count it as an `ERROR` outcome.** No new rendering concept. But it misreports a working model
  as a failing one, and inflates the error count that `AC2.2.7`'s summary line reports.
- **C. Extract harder — re-prompt the same iteration until a rate appears.** Produces a clean
  distribution and is the dishonest option: it discards answers the agent actually gave, which is
  the selection bias `VC-5` exists to prevent. Listed because it is the tempting one.

`[Answer]`: A. `ANSWERED` with a null rate, its own labelled non-numeric row, excluded from the statistics with the excluded count stated.

---

## Q4 — How prescriptive is the canonical question text?

`FR7.5` and `AC8.1.4` require both harnesses to receive the *same* question text, and fix nothing
about what it says. This is the single wording decision with the most leverage over `VC-7`, which
makes it a success criterion that the ungoverned failure emerge from realistic schema ambiguity
rather than from a rigged trap.

A question naming the exact column the ungoverned agent should use destroys the demonstration. A
question so vague that any answer is defensible destroys it differently — there is then nothing for
the governed side to be *right* about.

- **A. Business-language, as a payor analyst would ask it, naming the metric in domain terms and
  the cohort and period, and naming no column.** The ambiguity then lives entirely in the schema,
  which is where `VC-7` requires it. This matches the mockup's governed answer, which reads as an
  answer to a business question.
- **B. Business-language, plus an explicit instruction to state the metric definition it used.**
  Same as A, and it makes the ungoverned agent's definitional drift legible in its own words rather
  than only inferable from the spread. Slightly kinder to the ungoverned side, which strengthens
  rather than weakens the finding.
- **C. Include the schema dump's column list in the question.** Both harnesses still get identical
  text. Rejected on `VC-7` grounds unless you say otherwise: it converts realistic ambiguity into a
  pointed multiple-choice, and the failure would then be manufactured by the prompt.

`[Answer]`: A. Business-language, naming the metric in domain terms plus the cohort and period, and naming no column.

---

## Not asked, because it is already decided

- **The number of ungoverned iterations is 20, and every one is a distinct live model call**
  (`AC2.2.1`, `OC-1`, `FR9.3`'s 23-call default = 20 ungoverned + 3 governed).
- **Both harnesses share one `ModelClient` at one model and one temperature** (`TC-5`,
  `AC8.1.3`), already built in `foundations`.
- **The two components share no parent and no import** (`US8.1`, `ADR-011`: the runner is the only
  permitted importer of the ungoverned harness).
- **`RunRecordStore` owns the record format**, not either harness (`ADR-007`).
- **The entity shapes** are frozen by `C16` — `UngovernedAnswer`, `GovernedAnswer`,
  `GovernedClaim`, `GovernedToolDescriptor`.

## Assumption I am making rather than asking about

**The governed tool names follow the approved mockup.** `refined-mockups/mockups.md` § 7 renders
`query_metric`, `traverse_graph` and `search_policy` on the reader-visible tool line that `AC8.1.5`
requires, while frozen contract `C12` illustrates the same surface as `list_metrics` and
`compute_metric`. `components.md` is the authority on the *set* — registry, executor, traversal,
policy — and neither upstream artifact contradicts the other on typing. I will use the mockup's
names, because `AC8.1.5` makes them reader-visible and the mockup is the artifact a reader compares
the output against, and add `list_metrics` from `C12`. Say so if you would rather the contract's
names win.
