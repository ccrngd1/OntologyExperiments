# Logical Components — unit `refusal-evaluation`

This unit has one domain component, `RefusalEvaluationSet` (`components.md`). It is split into four
modules, one concept each, under a new package, `meaninggate/refusal_evaluation/`. `tests/` mirrors
the package (team code style). Nothing here is a service or a process: it is a library that U9's
scoring command calls once.

## Component inventory

| Module | Holds | Design item |
|---|---|---|
| `questions.py` | The literal `EVALUATION_SET` tuple, `EVALUATION_SET_VERSION` and `EVALUATION_SET_DIGEST`. Pure data | `SD5` |
| `evaluation_set.py` | `EvaluationQuestion`, `AdversarialKind`, `ExpectedBehaviour`, the canonical digest function, `evaluation_set_identifier()` and `validate_evaluation_set()` (`W1`) | `SD5` |
| `scoring.py` | `GovernedAnswering` (protocol), `ScoringRefused`, `ScoredEntry`, `ScoringSummary`, `ScoringOutcome`, the classifier, `score_evaluation_set()` (`W2`) and `render_scoring_summary()` | `SD1`–`SD3`, `SD7` |
| `results.py` | The `C14` writer: the hand-built payload, the float guard, and the atomic write | `SD4` |

`__init__.py` carries only the public names: `score_evaluation_set`, `validate_evaluation_set`,
`evaluation_set_identifier`, `render_scoring_summary`, `ScoringRefused`, `ScoringOutcome`,
`EVALUATION_SET`. It uses the same lazy pattern as the other packages, so importing one name never
loads the others' dependencies.

Changes to U6 (`SD8`) are confined to `meaninggate/harnesses/governed.py` and
`tests/harnesses/`. No new U6 module is added.

## Boundaries

```mermaid
flowchart LR
    U9[U9 scoring command] -->|harness, store, header, seed, claim_count, clock, path| S[scoring.py]
    S -->|answer question| H[U6 governed harness]
    H -->|append_iteration| ST[(U2 store: scoring record)]
    S -->|close_run, same instance| ST
    S --> R[results.py]
    R -->|atomic write| F[(refusal-evaluation-results.json)]
    S --> E[evaluation_set.py]
    E --> Q[questions.py]
    Q -->|CANONICAL_QUESTION| QU[U6 question.py]
```

**Text fallback.**
- U9 calls `scoring.py` with everything already built.
- `scoring.py` poses each question to U6's governed harness, which appends to U2's store for the
  scoring record. `scoring.py` then closes the run on that same store instance.
- `results.py` writes the results file atomically.
- `scoring.py` validates the set through `evaluation_set.py`, which reads the data in
  `questions.py`. `questions.py` takes the canonical question text from U6's `question.py`.

| Boundary | What crosses it | What never crosses it |
|---|---|---|
| U9 → this unit | Built objects and two integers | A model client, a world, a warehouse, an environment read |
| This unit → U6 | One `str` per call, through `C13` | A prompt fragment, a flag, a tool choice |
| U6 → this unit | A `GovernedAnswer`, a `GovernedRefusal`, or one of the named exceptions | A figure this unit parses. Prose is never read |
| This unit → U2 | One `close_run` | An iteration: the harness appends every one |
| This unit → disk | One results file, `C14`'s fields only | Prose, reason codes, gate-catch flags |

## Failure domains

| Failure | Contained where | What survives |
|---|---|---|
| Set invalid or digest stale | `W1`, before any call | Everything. Nothing was written |
| Precondition mismatch (seed, header, paths, identity) | `SD1` and `SD3` | The header U9 wrote. No iteration, no results file |
| Retryable model failure, gate catch, ceiling, tool error | Scored as `error`, and the run continues | Each has its own error iteration in the record |
| Fatal model failure, or an unlisted exception | Propagates. The run is abandoned | A crash-shaped record holding every iteration so far. No results file |
| The results write fails after the close | Propagates | A complete record. No results file, so U8 reports it absent |

## Blast radius

- **Changing `questions.py`** changes the set digest, and so the identifier of every later result.
  It can't change any U6, U8 or U9 behaviour beyond that.
- **Changing `SD8`'s U6 sites** can break U6's 63 checks and the full run. That's why `NFR8.5`
  requires U6's suite, with the new controls, to pass before this unit is done. The canonical and
  ungoverned prompt digests make an accidental change to the full run's prompts loud.
- **Changing `results.py`** changes `C14`'s bytes. U8's well-formedness check, U9's renderer and the
  committed fixture all read `C14`, and the fixture-regeneration test fails first.

## Shared resources

| Resource | Shared with | Why |
|---|---|---|
| The scoring `RunRecordStore` instance | U6's harness | U2's duplicate-provider-identifier check is per instance. One instance also means one writer for the file |
| `CANONICAL_QUESTION` | U6, U9 | An exact-string match routes the canonical question (harnesses `N3`). There's one definition, imported |
| The injected clock | U6's harness | Both read time only through the injected clock, so a scripted run is deterministic |
| `C14`'s serialisation settings | U3's manifest, U2's record | The three file contracts share one cross-cutting rule set |

## Isolation strategy

- **No import of the ungoverned harness or the transport adapter** is asserted by an import-graph
  walk (`SD6`). U6's lazy `__init__` makes that walk meaningful.
- **No global state.** No module-level mutable object, and no import-time side effect.
- **The live path is marker-gated**, and the default selection never makes a model call.

## Sources

- `./security-design.md`: `SD1`–`SD8`.
- `./../nfr-requirements/security-requirements.md`, `./../nfr-requirements/tech-stack-decisions.md`.
- `./../functional-design/functional-spec.md`, `./../functional-design/rules.md`.
- `<record>/inception/domain-design/components.md`: `RefusalEvaluationSet`.
- `<record>/inception/contract-design/contract-summary.md`: `C6`, `C13`, `C14`.
- **Built source read:** `meaninggate/harnesses/__init__.py`, `governed.py`,
  `meaninggate/foundations/run_record.py`.

## Assumptions & Open Questions

- **The package name `refusal_evaluation`** follows the unit slug and the team's module-naming rule.
  The unit's other design documents don't fix it anywhere else.
- **`GovernedAnswering` is structural typing over `C13`.** If `C13` gains a method, this protocol
  doesn't need to change.
