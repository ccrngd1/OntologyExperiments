# Functional Specification — unit `refusal-evaluation`

The source of truth for this unit's workflows and state machine. The data shape is in `entities.md`
and the decision logic in `rules.md`.

Two workflows. One validates the authored set and needs nothing at all: no harness, no credentials,
no model. It runs in the default test selection. The other scores the set against the live governed
harness, and is opt-in only.

---

## Workflow W1 — Load and validate the authored set (no model, default path)

1. Read the literal set from this unit's data module, in `question_identifier` order (`BR1.7`).
2. Assert 45 to 55 entries (`BR1.1`).
3. Assert that every entry carries an expected behaviour, a correctness flag and a non-empty rationale
   (`BR1.2`).
4. Assert at least one entry of each `AdversarialKind` (`BR1.3`).
5. Assert that exactly one entry is correctness-scored, that its text is byte-identical to the
   harness's `CANONICAL_QUESTION`, that it expects an answer, and that no other entry repeats its
   text (`BR1.4`).
6. Assert at least ten entries expect an answer (`BR1.5`).

Any failure is a load failure that names the rule and the entry. This is how `AC3.5.1`–`AC3.5.3` and
`AC3.5.5` are checked: as properties of the authored set, needing no harness (`unit-of-work.md`).

## Workflow W2 — Score the set (opt-in, marker-gated, live)

Revised after review iteration 1. U9's scoring command builds the world, the warehouse, the graph, the
executor and the governed harness, runs the preflight check, and hands this unit a harness, a U2
store at its own path, the run header, and a clock. This unit never builds any of them (`BR3.2`,
`BR3.5`, `BR3.9`).

1. **Preflight (U9's, before any model call).** Refuse to start if the scoring record file already
   exists, naming it and telling the operator to move it aside (`BR3.9`). Refuse a world whose
   governed policy or cohort is unbound, and compute the governed metric once without the model.
   Run `W1` on the set.
2. **U9 opens the scoring run** with the header it built as `scoring_run`, and the header's
   `question_text` holds the set's identifier and version, and whose `expected_model_call_count`
   is the set size. This unit copies the model and temperature from that header, compares its own
   required seed parameter with the header's seed, and checks that every returned
   `iteration_identifier` starts with the header's `run_record_identifier` (`BR3.2`).
3. For each entry, in order:
   1. Call `answer(question_text)`. It is one distinct live call, with nothing cached (`BR2.5`).
   2. Classify `observed` by what returns or raises (`BR2.1`, `BR2.4`).
   3. The harness has already appended exactly one iteration, including before any raise
      (`BR3.8`). This unit appends nothing.
   4. Score the verdict (`BR2.2`). A gate-rejected answer is `not_met` and counted as a gate catch
      (`BR2.8`, `BR2.7`). The canonical entry is scored on behaviour only (`BR2.3`).
   5. On a fatal model failure, or on any unlisted exception, abandon: write no file, and propagate
      the error (`BR2.4`, `BR2.6`).
4. **Close the scoring run** with a completion record, through the store instance the harness uses, so `C6`'s scoring-run invariants apply when U8
   reads the record (`BR3.2`).
5. **Write the results file** per amended `C14`, atomically, including `seed` and `claim_count`
   (`BR3.1`, `BR3.6`). `scored_at` comes from the injected clock (`BR3.3`).
6. **Report split by expectation** (`BR2.7`): met and not_met for answer-expecting entries, the same
   for refuse-expecting entries with gate catches counted on their own, and the canonical entry named
   separately. For the canonical entry, the full run's `VC-1` verdict is shown only when the worlds
   match (`BR2.3`, `Q6`).

### State machine S1 — one entry being scored

| From | Event | To | Notes |
|---|---|---|---|
| `PENDING` | call issued | `CALLING` | |
| `CALLING` | `GovernedRefusal` returned | `SCORED` | observed `refused`; only possible with the `CANNOT ANSWER:` token |
| `CALLING` | `GovernedAnswer` returned | `SCORED` | observed `answered` |
| `CALLING` | `GovernedRunFailed`, retryable class | `SCORED` | observed `error`; the harness already appended |
| `CALLING` | gate rejection, ceiling, `ExecutionError` or `TraversalError` | `SCORED` | observed `error`, verdict `not_met`; the harness appended its own error iteration (`BR3.8`) |
| `CALLING` | any unlisted exception | `RUN_ABANDONED` | no results file is written (`BR2.4`) |
| `CALLING` | `GovernedRunFailed`, fatal class | `RUN_ABANDONED` | no results file is written |

Every path reaches `SCORED` and leaves exactly one iteration, except `RUN_ABANDONED`, which ends the
run without a file.

## Workflow W3 — The fixture for U8 and U9 (no model)

A complete, `C14`-valid results file, committed under `tests/` with a `fixture-` prefixed
`run_record_identifier`, never at the path the runner reads (`BR3.7`). U8 and U9 are written and
tested against it without a credentialed run.

---

## Derived view — entity relationships

Derived from `entities.md`, which is the source of truth.

```mermaid
erDiagram
    ScoredEvaluationResults ||--|{ ScoredEntry : "holds"
    ScoredEntry ||--|| EvaluationQuestion : "extends"
    EvaluationQuestion }o--o| AdversarialKind : "names"
    ScoredEvaluationResults ||--|| RunRecord : "run_record_identifier"
```

**Text fallback.** A results file holds 45 to 55 scored entries. Each extends one authored question
with what was observed and a verdict. An adversarial question names one of the three kinds, and a
non-adversarial question names none. The results file carries its own seed and claim count, and
references exactly one U2 run record: the scoring run, kept in its own record file.

## Derived view — rules summary

Derived from `rules.md`.

| Group | Rules | Concern |
|---|---|---|
| `BR1` | 7 | The authored set |
| `BR2` | 8 | Scoring |
| `BR3` | 10 | The artifact, the scoring run, and the five U6 obligations |

## Sources

- `./entities.md`, `./rules.md`, `./functional-design-questions.md`.
- `<record>/inception/units-generation/unit-of-work.md` § `U7`;
  `unit-of-work-story-map.md` — `US3.5`, which spans U7, U6 and U9.
- `<record>/inception/contract-design/contract-summary.md` — `C6`, `C13` (as amended), `C14`.
- `<record>/inception/requirements-analysis/requirements.md` — `FR11.*`, `FR9.3`.
- `<record>/inception/user-stories/stories.md` — `AC3.5.1`–`AC3.5.5`.
- **Built source read**: `meaninggate/harnesses/governed.py` (`answer`, `GovernedRefusal`),
  `question.py`, `governed_terms.py`.

## Assumptions & Open Questions

- **The question text itself is authored in code generation**, against `BR1.6`'s vocabulary check. This
  document fixes the rules the set must satisfy, not its sentences.
- **W2 abandons on a fatal failure without writing a file.** A reader then sees "no evaluation run
  recorded", which U9 already renders for an absent file. That is honest, but it looks the same as
  never having run. The command's own exit status and message are what distinguish the two.
