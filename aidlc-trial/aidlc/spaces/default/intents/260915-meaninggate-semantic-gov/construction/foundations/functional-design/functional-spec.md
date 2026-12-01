# Functional Specification — unit `foundations`

The behavioural specification for `foundations`: the ordered step sequences its three components follow,
and the lifecycle transitions of the two entities that have one. This file is the **source of truth for
workflows and state machines**; its entity-relationship diagram and rules summary are **derived views**
(`entities.md` and `rules.md` carry the authoritative YAML).

`foundations` has no user-facing behaviour of its own. It is consumed in process by U6 (both harnesses),
U8 (the verifier) and U9 (the runner). So the workflows below are **call sequences across a boundary**,
not user journeys — and the one thing every sequence has in common is that this unit records or renders
what happened without deciding what it means.

---

## W1 — Opening a run

Called by U9 at the start of a `full_run` or `scoring_run`. Never called for `model_free`.

1. The caller supplies the seed, the canonical question text, and the command name.
2. The record store reads the model identifier and temperature **from the single model configuration**,
   not from the caller (`BR2.4`) — so the header cannot disagree with the iterations it will later carry.
3. It resolves `expected_model_call_count` from the command name: 23 for `full_run`, the authored set's
   size for `scoring_run` (`BR1.8`).
4. It mints a `run_record_identifier`.
5. It writes line 0 — the `RunRecord` header — carrying `schema_version`, `record_kind: run`, the
   identifier, the seed, the question verbatim, model, temperature, command name, expected call count and
   `started_at` (`BR1.12`).
6. It returns the `run_record_identifier`. The file now exists with exactly one line.

**A `model_free` run takes none of these steps and writes no file at all** (`BR1.9`). This is the branch
an earlier draft of the contract missed, and it matters because the model-free path is the first thing a
reader without credentials runs.

**Step 2 is the load-bearing one.** If the caller passed model and temperature, two runs could record
different values than the client actually used, and `TC-5` would hold only by convention.

---

## W2 — One model invocation

Called by either harness, once per logical iteration. This is the unit's most intricate sequence because
it carries the entire error policy.

1. The harness calls `invoke` with a prompt and its tool descriptors. It passes **no model and no
   temperature** — the signature does not permit them (`BR2.4`).
2. On first use, the client constructs its transport and resolves credentials from the default provider
   chain (`BR2.6`, `BR2.8`). Nothing was constructed at import.
3. The client issues the call, `retry_attempts` starting at 0.
4. **Classify the outcome:**
   - **Success** — go to step 8.
   - **Throttled or timed out** — retryable (`BR2.2`). Increment `retry_attempts`, back off, and return
     to step 3. Each additional round trip stays inside *this* iteration (`BR1.4`).
   - **Access denied or model not enabled** — fatal (`BR2.1`). Raise immediately with the model
     identifier and the region in the message. Do not retry. Go to step 7.
   - **Any other failure** — fatal, classified `other`. Go to step 7.
5. If the retry ceiling is reached while still retryable, the failure becomes terminal for this iteration.
6. *(There is no step that returns a canned, stubbed, or cached-as-live answer. `BR2.3` — the sequence has
   exactly two terminal branches, success and recorded failure.)*
7. **Failure path:** build a `ModelInvocationOutcome` with `outcome_kind: error`, the `error_class`, and
   the observed `retry_attempts`. Hand it to W3 to be appended as an error iteration (`BR1.5`). Re-raise
   if the class is fatal.
8. **Success path:** build a `ModelResponse` carrying the **provider's own** request identifier
   (`BR2.5`), the text, any tool calls, token usage, and the model and temperature actually used. Hand
   it to W3.

**Why step 6 is written as a non-step.** It is the only way to state a prohibition inside an ordered
sequence without leaving a reader to infer it from absence. A silent fallback here would make the whole
contrast theatre, and it is the easiest possible "helpful" addition for an implementer to make.

---

## W3 — Appending an iteration

Called by W2's two terminal branches, for every iteration on both harnesses.

1. Receive the outcome (successful or errored) and the `harness_kind`.
2. **Check distinctness:** if the `provider_request_identifier` already appears in this record, **refuse
   with an error** (`BR1.3`). This is the structural defence against one response being replayed as many.
3. Validate that the outcome's model and temperature match the header's. A mismatch is fatal (`BR1.13`).
4. Mint an `iteration_identifier`.
5. If `harness_kind` is `ungoverned`, attach the `authored_query_text` the model wrote (`BR1.11`);
   otherwise leave it null.
6. Serialize the iteration line — integers for counts, a decimal string for temperature, no JSON float
   (`BR1.10`) — carrying `schema_version` and `record_kind: iteration` (`BR1.2`).
7. Append it. Never rewrite an earlier line (`BR1.1`).

**Step 2 refuses rather than warns.** A cache that would reuse a recorded response is stopped here, at
the format boundary, rather than being detected later by a reader of the file.

---

## W4 — Closing a run

Called by U9 when a run ends normally.

1. Count the appended iterations.
2. Append a `RunCompletion` line carrying `record_kind: completion`, the run identifier, `completed_at`
   and `iteration_count` (`BR1.7`).
3. Do **not** update line 0. The header's immutability is what makes the append-only property hold, which
   is why `completed_at` lives here rather than there.

**If the run crashes, this workflow never runs, and that is correct.** The file ends without a completion
record, every iteration already written is preserved, and the absence itself tells a reader the run was
interrupted. A file with no completion record is **well-formed and incomplete** — different things.

---

## W5 — Reading a record back

Called by U8 to build the distribution, and by U9 to check the header's estimate against what happened.

1. Read line 0. Validate `schema_version` and `record_kind`; a mismatch is fatal and names both versions
   (`BR1.2`).
2. Read each subsequent line, dispatching on `record_kind`.
3. Assert the **format** invariants, which hold for any file, complete or not: every line versioned and
   kinded; distinct provider request identifiers equal to the iteration count; retries reported separately
   from iterations; every failed call present as an error outcome; model and temperature uniform
   (`BR1.2`–`BR1.6`, `BR1.13`).
4. **Determine completeness:** if a completion record is present, additionally assert the **completed-run**
   invariants selected by `command_name` (`BR1.9`) — a full run's iteration count equals its estimate and
   carries at least 20 ungoverned iterations; a scoring run carries 45–55 governed iterations and no
   ungoverned ones.
5. Report the successful-outcome count separately from the total, so any statistic can state the
   denominator it was computed over (`BR1.6`).
6. Group ungoverned iterations by `authored_query_text` so U8 can separate engine-order noise from
   semantic disagreement (`BR1.11`).

**Step 4's split is why `command_name` is on the header at all.** Asserting a full run's invariants
against a completed scoring run would fail on a perfectly good file.

---

## W6 — Resolving terminal capability

Called once per run, at start, before any output.

1. Read three inputs: whether output is attached to a terminal, whether `NO_COLOR` is set, and `TERM`.
2. Resolve **both** behaviours from that one decision (`BR3.5`):
   - not a terminal → no colour, **and** progress appends;
   - `NO_COLOR` set → no colour, **but** progress still updates in place if attached to a terminal;
   - `TERM` is `dumb` → no colour;
   - otherwise → colour permitted, progress updates in place.
3. An explicit flag may force colour on or off, overriding the above.
4. Build the `TerminalCapabilityProfile`: column width (80 by default), colour support, and `ascii_only`
   (always true here).

**This is four contexts from three inputs, which is why the profile is not a boolean.** `NO_COLOR`
suppressing colour without changing the progress mode is the case a boolean gets wrong, and both output
paths are tested because testing one proves nothing about the other.

---

## W7 — Rendering a status token

Called by U9's composer for every check row.

1. Receive a `CheckState` — **never a boolean** (`BR3.2`).
2. Emit its literal word, padded to exactly 8 characters, left-aligned (`BR3.1`).
3. Apply colour only if the profile permits it, and only as redundant emphasis over the word that already
   carries the meaning (`BR3.4`).
4. Assert every emitted character has an ordinal below 128 (`BR3.3`).

The vocabulary does not know which section the row belongs to, nor whether the row is the distribution
line (`BR3.8`). It renders `REPORTED` when handed `REPORTED`; that the distribution carries no verdict is
U8's determination and U9's placement.

---

## State machine — the run record

```mermaid
stateDiagram-v2
    [*] --> Opened: W1 writes the header
    Opened --> Appending: W3 appends the first iteration
    Appending --> Appending: W3 appends another iteration
    Opened --> Completed: W4 with zero iterations
    Appending --> Completed: W4 appends the completion record
    Appending --> Interrupted: process ends with no completion record
    Opened --> Interrupted: process ends with no completion record
    Completed --> [*]
    Interrupted --> [*]
```

**Text fallback.** A run record starts `Opened` when W1 writes the header. It moves to `Appending` on the
first iteration and stays there across further iterations. From either `Opened` or `Appending` it reaches
`Completed` when W4 appends the completion record. From either it reaches `Interrupted` if the process
ends without one. `Interrupted` is a **terminal, well-formed** state, not an error: the file is readable,
its format invariants hold, and only the completed-run invariants do not apply. There is no transition out
of `Completed` or `Interrupted` — the file is append-only and nothing reopens it.

A `model_free` run has **no state in this machine at all**; it never enters `Opened` because no file is
written.

---

## State machine — one model invocation

```mermaid
stateDiagram-v2
    [*] --> Requested: W2 issues the call
    Requested --> Answered: provider returns a response
    Requested --> Retrying: throttled or timed out
    Retrying --> Requested: back off and reissue
    Retrying --> Errored: retry ceiling reached
    Requested --> Errored: access denied or model not enabled
    Answered --> Recorded: W3 appends the iteration
    Errored --> Recorded: W3 appends an error iteration
    Recorded --> [*]
```

**Text fallback.** An invocation begins `Requested`. It reaches `Answered` on a provider response, or
`Retrying` if throttled or timed out — from which it either returns to `Requested` after backoff or
reaches `Errored` at the retry ceiling. A fatal class (access denied, model not enabled) goes straight
from `Requested` to `Errored` with no retry. **Both** `Answered` and `Errored` converge on `Recorded`:
every invocation ends up in the run record, which is what makes "never dropped, never silently retried
away" a property of the machine rather than a promise. `Retrying` increments `retry_attempts` on each pass
and never mints a new iteration.

**There is no state representing a substituted answer.** The machine has exactly two outcomes, and
`Recorded` is reachable only from a real provider response or a real failure.

---

## Entity-relationship view (derived from `entities.md`)

```mermaid
erDiagram
    RunRecord ||--o{ RunIteration : "carries"
    RunRecord ||--o| RunCompletion : "closed by"
    ModelInvocationConfiguration ||--o{ ModelInvocationOutcome : "produced under"
    ModelInvocationOutcome ||--|| RunIteration : "recorded as"
    ModelResponse ||--o{ ToolCall : "carries"
    OutputToken }o--|| TerminalCapabilityProfile : "rendered under"
```

**Text fallback.** One `RunRecord` carries many `RunIteration` rows and is closed by at most one
`RunCompletion`. One `ModelInvocationConfiguration` produces many `ModelInvocationOutcome` records; each
outcome is recorded as exactly one `RunIteration`, matched by the provider's request identifier. A
`ModelResponse` carries zero or more `ToolCall` entries. `OutputToken` rendering is parameterised by the
one `TerminalCapabilityProfile` resolved for the run.

---

## Rules summary (derived from `rules.md`)

| Group | Component | Rules | What they govern |
|---|---|---|---|
| `BR1.x` | `RunRecordStore` | BR1.1–BR1.14 | Append-only format, the distinct-call invariant, retries versus iterations, error outcomes, completion, the command-selected invariant sets, serialization |
| `BR2.x` | `ModelClient` | BR2.1–BR2.8 | Fatal versus retryable classification, the no-fallback prohibition, the single configuration, the provider identifier, lazy construction, credentials |
| `BR3.x` | `OutputVocabulary` | BR3.1–BR3.8 | The four word tokens, non-boolean states, ASCII-only, colour redundancy, terminal resolution, undefined rendering, degenerate histograms, no section knowledge |

Thirty rules. The authoritative statements, categories, triggers and violation behaviours are in
`rules.md`.

---

## What this unit deliberately does NOT do

Stated because each is a plausible and wrong addition, and because `foundations` sits beneath everything
else in the build order — a policy decision absorbed here would be hard to see later.

| Not here | Where it belongs | Why |
|---|---|---|
| Deciding whether the distribution is non-degenerate | U8 | A thesis expectation reported as a finding, never a verdict (`FR8.6`) |
| Computing the distribution's statistics | U8 | `C15` forbids U9 recomputing them; two implementations of the denominator could diverge |
| Section order and headings | U9 | `BR3.8`; the vocabulary holds no section meaning |
| The startup-failure message for a bare run with no credentials | U9 | `AC4.3.1` is a runner behaviour; this unit supplies the fatal error (`BR2.1`) |
| Enforcing that governed tool parameters are enumerated | U5, U6 | `ToolCall` is a transport record; `AC9.2.3` bites on the governed tool surface |
| Any SQL construction | U5's compiler, U6's ungoverned harness | Free-form SQL exists in exactly two places, neither of them here |
| Exit status | U9 | `BR3.2` supplies the token semantics that make "withheld only by a `FAIL`" expressible |

---

## Sources

- `../../../inception/contract-design/contract-summary.md` — `C1` (colour resolution), `C6` (the run
  record, its two-level structure, the completion record, the command-discriminated invariants, the
  read-failure policy), `C7` (the invocation surface, the four exception classes, the no-fallback clause),
  `C8` (`CheckState` and the vocabulary), `C15` (what U8 derives and U9 must not recompute).
- `../../../inception/domain-design/components.md` — the three components' `behaviour` blocks; `ADR-007`
  (the record store owns the format so it is verifiable independently of writer and reader), `ADR-010`.
- `../../../inception/units-generation/unit-of-work.md` § U2 — transport not policy; the intra-unit order
  (record format before the model client, because the client's error outcomes are recorded through it).
- `../../../inception/units-generation/unit-of-work-story-map.md` — U2's primary story `US4.3` and the
  `A3` note placing `AC4.3.1` with the runner rather than here.
- `../../../inception/requirements-analysis/requirements.md` — `FR4.5`, `FR7.4`, `FR7.6`, `FR7.7`,
  `FR8.3`–`FR8.6`, `FR9.3`, `FR9.6`, `FR9.9`, `NFR8`, `NFR14`, `NFR15`.
- `../../../inception/user-stories/stories.md` — `AC2.2.2`, `AC2.2.5`, `AC2.2.7`, `AC2.2.8`, `AC4.1.2`,
  `AC4.1.3`, `AC4.1.5`, `AC4.1.6`, `AC4.3.2`–`AC4.3.4`, `AC8.1.3`, `AC9.3.2`, and the accessibility
  criteria `AC2.1.3`, `AC2.1.5`, `AC2.2.6`, `AC3.4.1`, `AC3.6.4`, `AC4.1.8`.
- `../../../inception/refined-mockups/interaction-spec.md` — the colour and progress resolution, and the
  `CheckRow` rule that `REPORTED` and `SKIPPED` are not "not passed".
- `entities.md` and `rules.md` in this directory — the authoritative entity and rule blocks the two
  derived views above summarise.

## Assumptions & Open Questions

- **A1 — the retry ceiling and backoff schedule are unspecified.** `W2` step 5 depends on a ceiling that
  no upstream artifact fixes. `BR2.2` settles the classification and the visibility of retries; the
  numbers are Code Generation's. Flagged because an unbounded retry stretches a run past the duration the
  header promised, and `NFR15` expects no silent interval longer than one model call.
- **A2 — the run record's file location is not decided here.** `C6` names `run-record.jsonl`; whether it
  sits at the repository root or under a run directory interacts with `OQ3` (whether the ground-truth
  manifest is committed) and with `packaging`'s `.gitignore`, which deliberately does **not** exclude it.
  Recorded rather than chosen.
- **A3 — `token_usage` may be absent.** The field is nullable because not every provider response
  reports it. `AC2.2.2` requires it to be *recorded*, which a null satisfies honestly; a fabricated zero
  would not.
- **A4 — the progress-line rendering primitive is under-specified upstream.** `NFR15` requires progress at
  every stage boundary and per ungoverned iteration, and `BR3.5` fixes whether it updates in place or
  appends, but no artifact states the line's content. U9 owns the content; this unit owns the mechanism.
- **A5 — `W6`'s explicit colour flag is a CLI surface.** `C1` lists `colour: force on / force off / auto`
  as a flag, which is U9's to parse. This unit consumes the resolved decision; step 3 records the override
  so the resolution order is unambiguous.
