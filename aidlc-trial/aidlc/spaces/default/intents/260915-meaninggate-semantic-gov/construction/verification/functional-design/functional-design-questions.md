# Functional Design Questions — unit `verification`

Most of this unit is already fixed. `C15` settles the output shape, the interaction specification
settles the four tokens, and `US3.1`, `US3.2`, `US3.6`, `US9.4` and `US9.5` settle what each check must
prove. The built code of U2–U7 settles the inputs. Earlier human decisions settle four more points:
answers with no rate get their own row (harnesses `Q3`); there is no replay cache (harnesses `Q1`); U8
judges the canonical entry's correctness (refusal-evaluation `Q4`); and a C14 identifier mismatch is
reported (refusal-evaluation `Q10`).

Six points are still open. I found each one by executing or reading the built code, not by reading
prose. Every rule that depends on one of them is drafted with the recommended option and marked
`pending Q<n>` in `rules.md`.

---

## Q1 — How does the reference pin land in history, so that `AC9.5.1` means something?

**Why the record cannot settle this.** `AC9.5.1` is a property of commits. Today the repository has
exactly one commit, the scaffold. Nothing under `meaninggate/` or `tests/` is committed, and
`six-denial-rates.py` is staged but in no commit. The planned `reference-pin` Bolt (Bolt 2) never ran,
because Construction went unit-major. The team rule of one squash commit per Bolt would put the pin,
the rename and the comment into one commit.

**What is true today (verified).** The file is untouched. Its stdout still hashes to `096eb20d…ee7`
under both Python 3.12.13 and 3.9.25, and its git blob is `38a09ac9…6feb`. No commit modifies the file,
so `AC9.5.1` is vacuously true now. Code generation alone cannot make it meaningful: that needs a
commit holding the pin to exist before any commit that changes the file. The check also needs git
history, so on a shallow clone or a source archive it cannot run. There it reports a pytest skip that
names the reason.

- **A. Two ordered trunk commits (recommended).** Commit 1 is the pin. It holds the digest test, the
  pinned constants and the spike at its root path, byte-identical to blob `38a09ac9…`, with U1's
  exclusions and freeze guard still in place. Commit 2 holds the rename, the load-bearing comment, the
  lifted exclusions and the deletion of U1's expiring guard. The check is strict: at the pin commit
  the file is pristine, and every commit whose copy of the file differs from the pristine blob, at
  either path, descends from the pin commit. U8 therefore lands as at least two trunk commits, which
  restores the `reference-pin` Bolt the plan intended. The orchestrator or the human makes commit 1
  partway through this unit's code generation, before the rename is applied.
- **B. One squash commit for the whole unit.** Git ancestry is reflexive, so the pin commit counts as
  an ancestor of itself and the check passes. `AC9.5.1` is met in letter only, because history cannot
  show the pin preceding the change.
- X. Other (please specify)

[Answer]: A. Two ordered trunk commits.

---

## Q2 — How are the root cause and the accountable party compared with the manifest?

**Why the record cannot settle this.** `AC3.1.1` requires both to be compared. I ran the built code,
and the two sides do not share a comparable form. At seeds 3, 7 and 42 the manifest records the root
cause as one sentence, `prior-notification requirement not met for the cohort member absent from the
notification list`. The traversal's `AbsenceFinding.conclusion` is a different sentence,
`the prior-notification requirement was not met: this health system's contract requires notice and no
authorization request was submitted for the governed cohort`. The manifest records the accountable
party as a name (for example `Ashcombe Vale Medical Centers`), and the traversal records it as an
identifier (`HS0007`). They are the same health system in all three worlds, but string equality fails
on both fields. `C4` does not say how the comparison is made.

- **A. Compare by identity, with an additive `C4` amendment (recommended).** U3 also writes
  `root_cause_relation` (its own literal, `authorization_request_for_cohort_member`) and
  `accountable_party_identifier` (`HS0007`) beside the existing sentence and name. U8 compares the
  identity fields exactly: the finding's `expected_relation` value and `accountable_party` against
  them. A drift guard asserts that U3's literal equals U4's `ExpectedRelation` member, as U5 already
  does for definition names. This is a small U3 code change at U8's code generation, with no
  `schema_version` bump, under `C4`'s additive-change rule.
- **B. No U3 change.** U8 compares the accountable party by resolving the finding's identifier to a
  name through the generated world's health-system records. U8 holds its own correspondence from the
  manifest's root-cause sentence to the traversal relation. This is weaker: U8 would author the
  equivalence it then checks, and the sentence comparison becomes manifest against a literal.
- X. Other (please specify)

[Answer]: A. Compare by identity, with an additive `C4` amendment.

---

## Q3 — What does "the count of fields the manifest carries" count?

**Why the record cannot settle this.** Three sources disagree. `AC3.1.1` fails the run when fewer
fields are compared than the manifest carries. U3 built `field_count` as the number of top-level
manifest fields, which is 11 today (13 under `Q2` option A). The refined mockup prints
`4 of 4 manifest fields compared`. On a literal reading, a verifier comparing the four answer fields
fails every run. If U8 ignores `field_count`, the guard U3 built for `AC3.1.1` never bites.

- **A. Account for every top-level field (recommended).** Each manifest field is either compared by a
  named check or listed in U8's recorded envelope set with a reason. Compared fields are the four
  answer fields, compared on the governed-answer row; `definitions`, compared on the six-definition
  row; and `seed` and `generator_parameters` (its claim count), compared against the run's generation
  request so a manifest from another world is named as such. Envelope fields are `schema_version`
  (checked on read), `field_count` (must equal the key count), `counts` and
  `generated_at_logical_time`. The row prints
  `4 of 4 answer fields compared` and `N of N manifest fields accounted for`. It fails when any field is
  neither compared nor listed, or when the accounted count differs from `field_count`, so a field U3
  adds later cannot pass silently. One consequence follows from `AC3.1.1`'s own wording: in a live full
  run, an answer that states no dollar figure compares 3 of 4 fields and fails.
- **B. The four `FR1.4` fields only.** U8 compares four fields and treats 4 as the count. `field_count`
  goes unused.
- **C. Change `field_count` to mean the four truth fields.** This is a `C4` change in U3.
- X. Other (please specify)

[Answer]: A. Account for every top-level field.

*Note (2026-09-28, after `Q2`): with `C4`'s two identity fields added, the manifest carries 13
top-level fields and the envelope list in option A above is superseded. `rules.md` `BR1.6` is
authoritative for which fields are compared and which are envelope.*

---

## Q4 — A present results file whose identifier matches no scoring record: `FAIL` or `SKIPPED`?

**Why the record cannot settle this.** `Q10` decided that U8 reports the mismatch, but not the token
it reports with. The two tokens differ on the default path: `FAIL` makes a leftover opt-in file turn a
correct clean run into exit `1` ("the demo is broken"). The same question covers a results file whose
scoring record is absent, and the committed `fixture-` file copied to the runner's path.

- **A. `FAIL` (recommended).** The detail names both identifiers and the remedy: move the stale file
  aside, or re-run scoring. U9 renders the scored set inside `VERIFICATION` with its identifier and
  date. Showing a set that cannot be traced to its run under a token that is not a failure would
  present unverifiable evidence as verified, which is the provenance failure `VC-5` exists to stop.
- **B. `SKIPPED`.** The detail states that the results are not traceable to a scoring record and are
  not shown, and the exit status is unaffected. The evaluation is visibly absent rather than wrong, at
  the cost of stretching `SKIPPED` from "could not run" to "ran against an untraceable artifact".
- X. Other (please specify)

[Answer]: A. `FAIL`.

---

## Q5 — The package-wide SQL scan finds a site `AC9.2.2` does not permit

**Why the record cannot settle this.** `AC9.2.2` says every cursor `execute` lies "in the semantic
compiler or the ungoverned harness", and that no other module imports the database driver. `ADR-011`
already records one amendment, which adds the executor. Every unit so far scanned only its own tree,
so nobody has run the whole-package scan the story map assigns to U8. I read the built source and
found a fourth site. `synthetic_data/warehouse.py` imports `duckdb` inside three functions. It
executes DDL, a parameterised `executemany` load, a `SELECT count(*)` over a fixed table name, and the
confinement `SET` statements. All of that is fixed text from module literals.

- **A. Record the loader as a named third role, and constrain it (recommended).** The recorded
  allowlist is by role. Construction is allowed in the compiler and the ungoverned harness.
  Execution is allowed in the executor and the ungoverned harness. Fixed-text load and confinement is
  allowed in the warehouse only. For that third role, an extra assertion requires every
  execute-family call's first argument to be built only from module-level literals, never from a
  function parameter. The wording amendment to `AC9.2.2` is owed to User Stories, alongside
  `ADR-011`'s.
- **B. Scope the package scan so it skips `synthetic_data/`.** `AC9.2.2`'s wording stays intact, but
  the scan carries a carve-out, which is the silent growth the allowlist exists to prevent.
- X. Other (please specify)

[Answer]: A. Record the loader as a named third role, and constrain it.

---

## Q6 — `AC3.2.5` asks the suite to read "the recorded transcript" of a live run. None is persisted.

**Why the record cannot settle this.** The run record holds each governed run's prose as
`answer_value`, with markers numbered in tool-call order. Harnesses review finding `N5` confirmed that
the transcript is not persisted, so those markers cannot be resolved offline and no claim set can be
extracted from any file. As written, `AC3.2.5` cannot be satisfied against built code.

- **A. Satisfy it in U8's live, marker-gated test (recommended).** The test runs the three live
  governed answers. In the same process it asserts that their `C6` record is well-formed and complete,
  and that the three `C16` claim sets agree under this unit's claim-set rule. The wording amendment,
  from "the recorded transcript" to "a live run's three governed answers", is owed to User Stories.
  No new file contract is needed.
- **B. Persist governed claim sets.** U9 writes a new file beside the run record, and the suite reads
  it offline. This adds a new file contract whose only consumer is this test.
- X. Other (please specify)

[Answer]: A. Satisfy it in U8's live, marker-gated test.

---

## Follow-up raised at the question gate

## Q7 — Amend `C15`, the verification report this unit owns?

**Why the record cannot settle this.** `C15` is frozen, and changing it is a contract change by its
owner. The four amendments are listed in `entities.md`: a row identifier, a three-valued thesis
outcome, six distribution counts with statistics that can be undefined, and an optional
distribution. Without them a model-free run and a no-rate answer can't be represented honestly.

- A. Approve, and amend `C15`'s text with a dated note, as was done for `C13` and `C14`.
- B. Keep `C15` as it is.
- X. Other (please specify)

[Answer]: A. Approve and amend `C15`.

## Q8 — Should the ±1-point band row be SKIPPED on worlds that are not the default size?

**Why the record cannot settle this.** `BR4.4` is this design's own call. U3 measured the band failing
12 of 40 seeds at 4,000 claims on sampling noise alone, and 0 of 60 at the default 20,000. The exact
manifest diff runs at every size.

- A. SKIPPED, with the reason, on any world other than 20,000 claims.
- B. Always evaluate the band.
- X. Other (please specify)

[Answer]: A. SKIPPED off the default size.

## Sources

- `<record>/inception/units-generation/unit-of-work.md` § U8; `unit-of-work-story-map.md` (U8's spans
  and its intra-unit order); `<record>/inception/delivery-planning/bolt-plan.md` (Bolt 2).
- `<record>/inception/user-stories/stories.md` — `AC3.1.1`, `AC3.2.5`, `AC9.2.2`, `AC9.5.1`–`AC9.5.5`.
- `<record>/inception/contract-design/contract-summary.md` — `C4`, `C6`, `C14` (amended 2026-09-28),
  `C15`, and the contract ownership rules.
- `<record>/inception/refined-mockups/mockups.md` § 8.
- `<record>/construction/refusal-evaluation/functional-design/functional-design-questions.md` — `Q4`, `Q10`.
- `<record>/construction/harnesses/functional-design/functional-design-questions.md` — `Q1`, `Q3`;
  `<record>/construction/harnesses/code-generation/reviews/review-02.md` — `N5`.
- **Executed, under `/tmp/u8fd/`:** the reference spike under Python 3.12.13 and 3.9.25 (stdout
  sha256 `096eb20d63602fb9afe416947cd953906ab2313a237b26192231164d71783ee7` on both); world
  generation plus traversal at seeds 3, 7 and 42 (manifest versus `AbsenceFinding`, `field_count` 11).
- **Read:** `git log`, `git ls-files -s six-denial-rates.py`; `meaninggate/synthetic_data/manifest.py`,
  `generator.py`, `warehouse.py`; `meaninggate/ontology/traversal.py`;
  `meaninggate/harnesses/governed.py`; `pyproject.toml`; `tests/test_packaging.py`.

## Assumptions & Open Questions

- All eight questions are answered (2026-09-28), each with the recommended option. The rules that depended on `Q1`–`Q6` are no longer pending.
- **Settled elsewhere, and so not asked here.** The pinning tool for `AC9.3.3`'s order-independence
  command is an NFR Requirements tech-stack decision. This design fixes only the behaviour: a separate
  command, two recorded shuffle seeds, and no per-test reseeding. The model-free mode's exit status
  is U9's to decide. This design only makes the mode representable in `C15`.
