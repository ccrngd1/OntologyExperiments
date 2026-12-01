# NFR Requirements Questions — unit `verification`

Almost everything at this stage is settled by the functional design (`Q1`–`Q8`, all decided), the
affirmed practices, and measurement. The shuffle mechanism, the git reading, and the way the reference
pin runs are all decided in `tech-stack-decisions.md`, each with its evidence. One point is left that
the record cannot settle. The functional design left it here explicitly: "Runtime cost is not bounded
here … NFR Requirements owns any bound." `NFR9.4` in `security-requirements.md` follows the option the
human chose.

---

## Q1 — What may this unit add to the default test run, and where is the verifier first run end to end on the default 20,000-claim world?

**Why the record cannot settle this.** No artifact sets a runtime target. The choice trades the
everyday test run's length, which is what a prospective customer waits through on a clean clone,
against where this unit's rows are first seen at the world size their shape band was calibrated for.

**What is true today (measured 2026-09-28, cache-free).**

- The default selection is 423 tests and takes **392 s**.
- Check 61 re-runs the whole default selection in a child to prove it needs no network. That child
  took **200 s**, so every second this unit adds to the default selection counts twice.
- U5's 20,000-claim fixture costs **94 s** of setup on its own.
- U4's gate takes about 2.1 s to 2.4 s per call on a small world, and each verification runs it four
  times.
- `BR4.4` (decided `Q8`) evaluates the shape row only at 20,000 claims. On any smaller world the row is
  `SKIPPED`, so a suite built entirely on small worlds never shows the shape row evaluated on a real
  world.

- **A. Small worlds in this unit, with the default-size end-to-end run owed to U9 (recommended).** This
  unit's default-path tests use small worlds and planted records only:
  - The shape row's `PASS` path is shown on planted records at the reference figures.
  - Its `FAIL` paths are shown by `BR4.5`'s controls, and its `SKIPPED` path on a small world.

  The first end-to-end verification on the default 20,000-claim world is U9's test of the model-free
  command. That command builds the world anyway for the report a reader sees, so it pays once. The
  budget is that this unit's tests add at most **120 s** to one default pass, or at most 240 s once
  check 61's re-run is included, which keeps the default run under about 10.5 minutes. The budget is
  measured and stated at code generation, and exceeding it is a finding at that gate. No timing
  assertion enters the suite, because one would fail on a slower machine that is working correctly.
- **B. This unit also runs `W2` end to end at 20,000 claims in its own default test.** The shape row is
  proved at its calibrated size before U9 exists. The cost is about 95 s more per pass, or about 190 s
  more in total with check 61, which puts the default run near 13 minutes before this unit's other
  tests are counted.
- **C. No bound.** The measured cost is recorded at code generation and nothing is targeted.
- X. Other (please specify)

[Answer]: A. Yes. Small worlds and planted records only in U8, and the full-size end-to-end run is owed to U9's model-free command test.

---

## Q2 — `C4` declares `manifest_identifier`, but U3's built manifest never writes it

**Why the record cannot settle this.** Raised at the question gate. `C4` is U3's contract, and U8
accounts for every top-level field (`BR1.6`), so it has to know which side is right.

- A. U3 writes `manifest_identifier`, in the same small U3 change as `C4`'s two identity fields, making
  14 top-level fields. The built code comes into line with the frozen contract, with no contract edit.
- B. Amend `C4` to drop the field, making 13 fields.
- X. Other (please specify)

[Answer]: A. U3 writes it.

## Sources

- `../functional-design/functional-design-questions.md` — `Q8` (the band `SKIPPED` off the default
  size) and the closing note that assigns the shuffle mechanism to this stage;
  `../functional-design/functional-spec.md` § Assumptions ("NFR Requirements owns any bound on the
  added runtime"); `../functional-design/rules.md` `BR4.4`, `BR4.5`, `BR10.1`.
- `<record>/inception/units-generation/unit-of-work.md` § U9 (the one command and the README).
- `./security-requirements.md` — `NFR9.4`, § Measured at this stage.
- `aidlc/spaces/default/codekb/aidlc-trial/technology-stack.md` — the stale baseline (no test framework
  at `ace5e59`), against which today's 423-test, 392 s selection is measured.
- `tests/harnesses/test_determinism.py` — check 61, which re-runs the default selection.
- **Executed under `/tmp/u8nfr/`:** `pytest -p no:cacheprovider --durations=30` over the default
  selection, with bytecode writing disabled.

## Assumptions & Open Questions

- **The 120 s in option A is an estimate.** It is built from U4's per-call gate time, the number of
  verifications this unit's tests run, and the register child's reruns of other units' controls. It
  becomes a measurement at code generation.
- **Option A adds an obligation to U9**, which is listed in `security-requirements.md` § Owed to other
  units. U9 is not yet built, so the obligation lands before its design.
