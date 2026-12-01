# Functional Specification — unit `verification`

This file is the source of truth for this unit's workflows and state machines. The data shape is in
`entities.md`, and the decision logic is in `rules.md`.

The unit does two kinds of work. At runtime it builds `C15`'s report for U9 (workflows W1 to W4). In the
default test run it holds the suite checks that no other unit's tree covers: the reference pin (W5),
the package-wide structural checks, and the negative-control register (W6). The everyday test run makes
no model call. The one live check is opt-in and marker-gated.

---

## Workflow W1 — Verify a full run (runtime)

U9 calls this after the run's work is done and **after it has appended the completion record** (`BR5.3`;
U9 owes this ordering).

1. **Read the oracle.** Read the manifest through U3's reader with this unit's complete list of
   definitions. Any read error is fatal and propagates to U9, which renders an `ErrorBlock` (`BR1.1`).
2. **Evaluate the governed claim path once, with no model.** Compute the governed rate, dollars at risk
   and the six definitions through U5's executor. Conclude from absence and resolve the governed policy
   citation through U4's traversal. Build the verified provenances (`BR1.3`).
3. **Governed answer against the manifest.** Compare the four answer fields by value and identity
   (`BR1.4`, decided `Q2`). Bind every claim of each of the three answers to a verified provenance, and
   count a field as compared only where a bound claim states it (`BR1.5`). Account for every manifest
   field (`BR1.6`, decided `Q3`). Emit the row with one line per field (`BR1.7`).
4. **Claim-set identity.** Require three answers (`BR2.2`), compare their signatures (`BR2.1`, `BR2.3`),
   and check four-part provenance on every claim (`BR2.8`).
5. **The gate.** Build three small single-shape worlds and one small clean world through U3's injector,
   materialise each, and run U4's gate four times. Branch on `outcome_kind` only (`BR3.1`–`BR3.3`).
6. **Six definitions.** Run the exact diff (`BR1.8`), then the shape check, when the world size
   applies (`BR4.1`–`BR4.4`).
7. **The run record.** Read it through U2's store (`BR5.1`), then check line ownership, completion,
   and U2's completed-run invariants (`BR5.2`–`BR5.4`).
8. **The results file.** If it is absent, report `SKIPPED` (`BR7.1`). If present, read it with this
   unit's reader (`BR7.2`), check `C14`'s invariants (`BR7.3`), match the identifier (`BR7.4`, decided
   `Q4`), and check the scoring record (`BR7.5`).
9. **The distribution.** Compute it with W3, then emit the `REPORTED` row (`BR6.8`) and the thesis
   outcome (`BR6.9`).
10. **Prose identity.** Count distinct `prose_rendering_digest` values and emit the `REPORTED` row
    (`BR2.4`).
11. **Assemble** the report in catalogue order (`BR11.4`). Validate every row (`BR11.1`, `BR11.2`),
    derive `failed_count` from `FAIL` rows only (`BR11.3`), and hand it to U9. Nothing is written to
    disk (`BR11.5`).

The order of steps 3 to 10 is the report order, not a dependency order. Only steps 1 and 2 must come
first, because steps 3 and 6 read their results. A row that fails never stops a later row from running:
the full account is always produced (`AC3.4.2` is U9's rendering of it).

## Workflow W2 — Verify a model-free run (runtime)

Identical to W1 except for the following:

- **Step 3** compares the governed **claim path** itself, as
  `governed_claim_path_matches_ground_truth_manifest`, since there are no answers to bind (`BR1.4`,
  `BR1.6`).
- **Step 4** runs the claim path three times and compares the evaluations field by field, as
  `governed_claim_path_reproducible_across_evaluations` (`BR2.5`). Four-part provenance is `SKIPPED`.
- **Step 7** reads no record and reports `SKIPPED`. A model-free run writes none (`BR5.1`).
- **Steps 9 and 10** report `SKIPPED`. The distribution is null and the thesis outcome is
  `not_evaluated` (`BR6.9`).

No model client is constructed anywhere on this path (`BR1.3`, `BR9.3`).

## Workflow W3 — Compute the distribution observation (runtime, full run)

1. Select the ungoverned iterations. Governed ones, including the governed harness's self-appended
   error iterations, are excluded (`BR6.1`).
2. Classify each iteration as error, answered with one rate, or answered with no single rate.
   Extraction goes through U2's `extract_rate`, and nothing else (`BR6.2`, `BR6.3`).
3. Count all three classes, the retries, and the distinct provider-request identifiers (`BR6.2`).
4. Over the rated runs only, compute the distinct count, range, median and spread as exact decimals.
   With no rated runs these are undefined, with a reason (`BR6.4`).
5. Build the numeric buckets (`BR6.5`) and the query-attribution counts (`BR6.6`).
6. Attach NFR7's literal expectation (`BR6.7`), and decide the thesis outcome (`BR6.9`).

The observation is handed to U9 inside the report. U9 renders the histogram, the error and no-rate rows
(always, even at zero), and the summary line from it, and computes nothing from `C6` (`C15`).

## Workflow W4 — Check the scored evaluation results (runtime)

1. If the results file is absent: `SKIPPED`, naming the opt-in scoring command. Stop (`BR7.1`).
2. Read the file with this unit's reader. A structural defect is fatal (`BR7.2`).
3. Check `C14`'s invariants (`BR7.3`).
4. Read the scoring record. If it is absent, or its header identifier differs from the file's, the row
   is `FAIL` (`BR7.4`, decided `Q4`).
5. Check the scoring record's integrity and its agreement with the file (`BR7.5`, which applies `BR5.2`
   and `BR5.3`).
6. `PASS` only if steps 3 to 5 raised nothing. Every detail line names what it checked.

## Workflow W5 — Land the reference pin (the order of changes)

This is a sequence of repository changes, not code that runs. Every step keeps the digest check green.
Recommended option of `Q1`:

1. **Pin commit.** Add the digest check (`BR8.1`), the pinned constants and their stdout proof
   (`BR8.3`), the never-imported scan (`BR8.2`), the perturbation control (`BR8.8`) and the ancestry
   check (`BR8.5`). The spike stays at `six-denial-rates.py`, byte-identical to blob `38a09ac9…`. U1's
   exclusions and its two guard tests are untouched (`BR8.7`). The orchestrator or the human commits
   this to `main` before step 2 begins.
2. **Rename change.** Move the file to an importable name inside `meaninggate/verification/` that
   matches U1's glob. Add the load-bearing comment on the drawing statement (`BR8.6`). Remove U1's four
   exclusion entries and delete its two expiring guard tests (`BR8.7`). Lint and format fixes to the
   file may follow, in this change or a later one, only with the digest check green.
3. From then on, `BR8.5` holds for every later commit, because each descends from the pin commit.

Measured today: the stdout digest reproduces under Python 3.12.13 and 3.9.25. No commit touches the
file, and it is staged but not committed.

## Workflow W6 — The suite checks this unit owns (default test run)

These run in the default `pytest` selection. None of them needs a model (`BR9.6`).

1. **Correctness controls.** Substitute a wrong definition, and this unit's correctness rows must fail
   (`BR1.9`). Use stub gates, and this unit's gate rows must fail (`BR3.4`). Use planted shape
   records, and each shape sub-result must fail (`BR4.5`). Rebuild the E41 record, and the record row
   must fail (`BR5.5`).
2. **Identity.** Run the model-free claim path three times in one process (`BR2.5`), and run it in two
   fresh interpreters at one seed, with a different-seed control (`BR2.6`).
3. **Reference.** Digest, never-imported, the constants proved from stdout, the comment, and the
   perturbation control (`BR8.1`–`BR8.3`, `BR8.6`, `BR8.8`). Ancestry follows (`BR8.5`), and is
   skipped with a stated reason where there is no git history.
4. **Structure.** The package-wide import graph (`BR9.1`), the SQL-role scan (`BR9.2`, decided `Q5`),
   this unit's own purity (`BR9.3`), package-wide import purity (`BR9.4`), and a check that the shuffle
   actually reorders (`BR9.5`). Each has a planted-violation control. Also in this group are the
   read-only-oracle scan (`BR1.2`), the one-extractor scan (`BR6.3`), the NFR7-literal scan (`BR6.7`),
   and the `C14` field-list drift guard (`BR7.6`).
5. **Register.** Run the registered controls in one child (`BR10.1`), and check completeness over the
   enumerated universe (`BR10.2`).

The order-independence command (`BR9.5`) and the live three-answer check (`BR2.7`, decided `Q6`) are
separate, explicit invocations, never members of the default selection.

---

## State machine S1 — one row's state

Every row starts `NOT_EVALUATED` and ends in exactly one of the four token states. The transition is
chosen from what is known, never by reducing a boolean (`BR11.1`).

| From | Event | To | Notes |
|---|---|---|---|
| `NOT_EVALUATED` | its input is absent by design (model-free, no results file, gate could not run, world size outside the band's calibration) | `SKIPPED` | the detail states why (`BR11.2`) |
| `NOT_EVALUATED` | the row carries no verdict and its input exists | `MEASURED` | only the distribution row and the prose-identity row |
| `MEASURED` | observation recorded | `REPORTED` | never counted in `failed_count` (`BR11.3`) |
| `NOT_EVALUATED` | the row carries a verdict and its input exists | `EVALUATING` | |
| `EVALUATING` | every sub-comparison holds | `PASS` | |
| `EVALUATING` | any sub-comparison differs, or a field was not compared | `FAIL` | counted in `failed_count` |
| `EVALUATING` | a typed read error from U2, U3 or this unit's `C14` reader | *(none)* | fatal: no row; the error reaches U9 |

`validation_gate_could_not_run` is special. It is emitted only when a gate run returns
`VALIDATION_ERROR`, it goes straight to `FAIL`, and it drives the two gate rows to `SKIPPED` (`BR3.3`).

## State machine S2 — the reference implementation's lifecycle

| From | Event | To | Guard |
|---|---|---|---|
| `FROZEN_UNPINNED` | pin commit lands | `PINNED_PRISTINE` | the digest check passes; file byte-identical to blob `38a09ac9…` at `six-denial-rates.py` |
| `FROZEN_UNPINNED` | any modification | *(refused)* | the ancestry check fails: modified before the pin (`BR8.5`) |
| `PINNED_PRISTINE` | rename change lands | `RENAMED_COMMENTED` | the digest check passes; U1's exclusions and guard tests removed (`BR8.7`) |
| `RENAMED_COMMENTED` | lint or format fix | `RENAMED_COMMENTED` | the digest check passes in the same change |
| any pinned state | a change alters stdout | *(refused)* | the digest check fails |

`FROZEN_UNPINNED` is today's state. The file is untouched, staged, and in no commit.

## State machine S3 — the thesis outcome

| Mode | Condition | Outcome |
|---|---|---|
| `model_free` | always | `not_evaluated` |
| `full_run` | observed distinct at least 5 **and** observed spread at least 5 points | `demonstrated` |
| `full_run` | otherwise, including no rated runs | `not_demonstrated` |

It is decided independently of every row. U9 applies the precedence (`AC3.4.5`), under which a `FAIL`
outranks `not_demonstrated`.

---

## Derived view — entity relationships

Derived from `entities.md`, whose YAML is the source of truth. U2, U3 and U4 entities appear only
where a relationship names them.

```mermaid
erDiagram
    VerificationRequest ||--|| GovernedClaimPathHandles : "carries"
    VerificationReport ||--|{ CheckResult : "holds in catalogue order"
    CheckResult }o--|| CheckIdentifier : "names"
    VerificationReport ||--o| DistributionObservation : "absent on model_free"
    VerificationReport }o--|| ThesisOutcome : "states"
    DistributionObservation ||--|| RunRecord : "summarises"
    ClaimSetSignature ||--|{ ClaimProvenance : "sorted multiset of"
    GovernedClaimPathEvaluation ||--|{ ClaimProvenance : "yields verified"
    ManifestFieldAccounting ||--|| GroundTruthManifest : "accounts for"
    EvaluationResultsReading ||--o| RunRecord : "scoring run"
    NegativeControlRegisterEntry }o--o| CheckIdentifier : "verification_row entries name"
    PinnedReferenceOutput ||--|{ CheckResult : "supplies reference figures"
```

**Text fallback.** A verification request carries the three claim-path handles. The report holds one
or more rows in catalogue order, each naming one catalogue identifier. It holds an optional
distribution observation (absent on a model-free run) and one thesis outcome. The observation
summarises one U2 run record. A claim-set signature is a sorted multiset of claim provenances. The
model-free claim-path evaluation yields the verified provenances. The field accounting covers one U3
manifest. The results reading references at most one scoring run record. A register entry of kind
`verification_row` names one catalogue identifier. The pinned reference output supplies the figures
that the shape row compares against.

## Derived view — state machines

```mermaid
stateDiagram-v2
    [*] --> NOT_EVALUATED
    NOT_EVALUATED --> SKIPPED : input absent by design
    NOT_EVALUATED --> MEASURED : no verdict, input present
    MEASURED --> REPORTED : observation recorded
    NOT_EVALUATED --> EVALUATING : verdict, input present
    EVALUATING --> PASS : every comparison holds
    EVALUATING --> FAIL : any difference or field not compared
    SKIPPED --> [*]
    REPORTED --> [*]
    PASS --> [*]
    FAIL --> [*]
```

**Text fallback.** A row starts not evaluated. If its input is absent by design, it becomes `SKIPPED`.
If it carries no verdict and its input exists, it is measured and becomes `REPORTED`. Otherwise it is
evaluated and becomes `PASS` when every comparison holds, or `FAIL` on any difference, including a
field that was not compared. A typed read error produces no row at all and stops the verification.

```mermaid
stateDiagram-v2
    [*] --> FROZEN_UNPINNED
    FROZEN_UNPINNED --> PINNED_PRISTINE : pin commit, digest green, file pristine
    PINNED_PRISTINE --> RENAMED_COMMENTED : rename, comment, exclusions lifted, digest green
    RENAMED_COMMENTED --> RENAMED_COMMENTED : lint or format fix, digest green
```

**Text fallback.** The reference implementation is frozen and unpinned today. The pin commit, with the
digest green and the file pristine, moves it to pinned-and-pristine. The rename change, with the
comment added, the exclusions lifted and the digest green, moves it to renamed-and-commented. Later lint
or format fixes keep it there only while the digest stays green. Any modification before the pin, and
any change that alters stdout, is refused.

## Derived view — rules summary

Derived from `rules.md`.

| Group | Rules | Concern |
|---|---|---|
| `BR1` | 9 | Correctness against the manifest (`VC-1`) |
| `BR2` | 8 | Run-to-run identity (`VC-2`) and four-part provenance (`VC-6`) |
| `BR3` | 4 | The validation gate as a check (`VC-4`) |
| `BR4` | 5 | The six-rate shape check (`VC-3`) |
| `BR5` | 5 | The run record's integrity (`C6`) |
| `BR6` | 9 | The ungoverned distribution (`VC-5`, `NFR7`) |
| `BR7` | 6 | The scored evaluation results (`C14`) |
| `BR8` | 8 | The reference implementation and its pin (`US9.5`) |
| `BR9` | 6 | Package-wide structure (`US9.2`, `US9.3`) |
| `BR10` | 2 | The negative-control register (`US9.4`) |
| `BR11` | 6 | The report handed to U9 (`C15`) |

Sixty-eight rules. Six rest on this stage's human decisions: `BR1.4`, `BR1.6`, `BR2.7`, `BR7.4`, `BR8.5`
and `BR9.2`.

## Sources

- `./entities.md`, `./rules.md`, `./functional-design-questions.md`.
- `<record>/inception/units-generation/unit-of-work.md` § U8 and § U9; `unit-of-work-story-map.md`
  (U8's intra-unit order: pin first, then zero diff, identity, controls, distribution, results check).
- `<record>/inception/contract-design/contract-summary.md` — `C4`, `C6`, `C10`, `C11`, `C14`, `C15`,
  `C16`, and the read-failure policy.
- `<record>/inception/refined-mockups/mockups.md` § 6 and § 8; `interaction-spec.md` § CheckRow,
  § Histogram, § Composition.
- `<record>/inception/delivery-planning/bolt-plan.md` — Bolts 2 and 9.
- `<record>/construction/harnesses/`, `<record>/construction/refusal-evaluation/` — the obligations
  they place on this unit.
- **Built source read:** as listed in `rules.md`.
- **Executed under `/tmp/u8fd/`:** the spike's digest under two interpreters, and `git ls-files -s`
  for its blob.

## Assumptions & Open Questions

- **W5 needs a commit in the middle of this unit's code generation** under `Q1` option A. The
  orchestrator or the human makes it. Code generation alone cannot satisfy `AC9.5.1`.
- **W1 assumes U9 closes the run before verifying.** If U9 verifies first, `BR5.3` fails every full run.
  The ordering is recorded as owed by U9.
- **W1 and W2 run the gate four times, and the claim path once (W1) or three times (W2).** On small
  worlds, U4 measured the gate at 8.83 s for 1,200 claims. NFR Requirements owns any bound on the
  added runtime.
- **The row list extends the mockup's illustrative one** with the run-record and results rows, and
  splits the governed rows by mode, as `mockups.md` § 8.5 already does. No criterion enumerates the
  rows.
