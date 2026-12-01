# NFR Requirements Questions — unit `runner`

Almost everything at this stage is already settled. The functional design settles most of it
(`Q1`–`Q12`, all decided on 2026-09-28, none reopened here). The affirmed practices settle more, and
measurement settles the rest. Three points remain that the record cannot settle. I found each one by
running something at this stage, under `/tmp/u9nfr/`, against clean clones of `1b68411`:

- the clean-clone install on Python 3.11 left two packages unpinned;
- U2's untrusted-text renderer raised on ordinary model punctuation;
- U9's default-suite cost has one open choice.

`security-requirements.md` is written to the recommended option of each question. Its text says what
changes if the human chooses otherwise.

---

## Q1 — On Python 3.11, a clean clone installs two packages that `requirements.txt` does not pin

**Why the record cannot settle this.** `TC-2` and `NFR11` require every dependency to be pinned
exactly. `TC-1` and `NFR10` put the floor at Python 3.11. `requirements.txt` was frozen on CPython
3.12.13, and no artifact records an install on 3.11.

**What is true today (measured 2026-09-28):**

- A fresh 3.11.15 virtual environment was built from a clean clone, and `pip install -r
  requirements.txt` succeeded. `pip freeze` then listed 29 packages against 27 pins.
- The two extras are `importlib_metadata` 9.0.1 and `zipp` 4.1.0. `pyshacl` 0.40.1 declares
  `importlib-metadata (>6) ; python_version < "3.12"`, so pip resolves both freely, at install time,
  on 3.11 only.
- On 3.12.13 the installed set equals the 27 pins exactly.
- `tests/test_packaging.py::test_requirements_is_fully_pinned` stays green on 3.11. It reads the file,
  not the environment.
- The whole default selection passed on 3.11.15: 546 passed and 4 deselected, in 655.65 s.
- Both packages exist on PyPI: pip installed these exact versions from it. Both declare
  `Requires-Python >=3.10`.

**The options:**

- **A. Pin both exactly and unconditionally (recommended).** Add `importlib_metadata==9.0.1` and
  `zipp==4.1.0` to `requirements.txt`, which then holds 29 pins on every interpreter.
  - The two are inert on 3.12. A `pip install --dry-run` on 3.12.13 resolved them with no conflict.
  - The installed set becomes identical on 3.11 and 3.12. So one check, "the installed set equals the
    pins", holds everywhere with no per-interpreter logic (`NFR11.2`).
  - U1's pin test needs no change. `requirements.txt`'s header gains one sentence: regenerating on 3.12
    alone would drop these two pins, so the lock is regenerated on both interpreters.
  - This is a recorded change to U1's artifact, made first at U9's code generation, under the same rule
    as `BR16.2`: its failing check first, then the change, then every suite green.
- B. Pin both behind the marker `; python_version < "3.12"`. The 3.12 install is then unchanged. But
  U1's `test_requirements_is_fully_pinned` rejects any line containing `<`, so that test must be
  amended. The installed-set check must also evaluate markers.
- C. Raise the documented floor to Python 3.12. This contradicts `TC-1` and `NFR10`, which are
  confirmed constraints. It is listed only to be rejected.
- X. Other (please specify)

[Answer]: A. Pin both unconditionally (29 pins).

---

## Q2 — U2's `render_untrusted` raises on ordinary non-ASCII model punctuation

**Why the record cannot settle this.** `BR13.1` routes all model prose through `render_untrusted`.
`NFR14` and `FR9.9` require plain ASCII output. Neither says what happens to a non-ASCII character in
model prose.

**What is true today (measured 2026-09-28, against the built `output_vocabulary.py`):**

- `render_untrusted` neutralises C0 control characters. ESC becomes the four visible characters
  `\x1b`, which is correct.
- It then calls `assert_ascii`. That raises `ValueError` on any character at or above 128. Measured,
  it raises on `"23.1% — ok"` (an em dash), and on `"x ≈ 3×"`.
- Model prose routinely contains such punctuation. The run record keeps it safely, because
  `ensure_ascii` escapes it.
- Three places render model prose: the one ungoverned run shown (`BR6.2`), governed run 1's prose
  (`BR7.2`), and the rejected-prose diagnostic (`BR10.5`). A single em dash in any of them stops a
  full run at composition, after all 23 model calls have been made and paid for. The run exits 1 as
  "could not complete", and a cause that is the output layer's reads as though the demo were broken.
- No `V1` check in U6 rejects non-ASCII governed prose.

**The options:**

- **A. U2's `neutralise` also renders every non-ASCII character visibly and inertly, as `\uXXXX`
  (recommended).** It already does this for C0 characters.
  - `render_untrusted` then never raises on model text, and output stays plain ASCII.
  - The reader sees exactly which character the model emitted, which keeps the evidence (`VC-5`).
  - `assert_ascii` stays unchanged for project-authored text, where a non-ASCII character is still a
    defect that must fail loudly.
  - This is an additional recorded change to U2, made first at U9's code generation under `BR16.2`'s
    one-at-a-time rule, with U2's tests updated in the same change.
- B. U9 escapes model text itself before it calls `render_untrusted`. That puts a second neutraliser in
  U9, which `BR13.1`'s "only through `render_untrusted`" is written to prevent.
- C. Keep the current behaviour. Non-ASCII model prose stays fatal at composition, and the README
  states it as a known limit.
- X. Other (please specify)

[Answer]: A. U2's neutraliser writes non-ASCII as `\uXXXX`.

---

## Q3 — How does U9's suite exercise the pseudo-terminal path (`BR15.2`)?

**Why the record cannot settle this.** `BR15.1` (decided `Q10`) fixes one default-world model-free run
in the default selection, as a shared module fixture. `BR15.2` requires both output paths to be
exercised end to end, piped and pseudo-terminal, with seven headings, ASCII, 80 columns and the three
accessibility properties on each. It does not say at what world size the second path runs.

**What is true today:**

- The model-free run with the gate costs about 212 s on the default world. That is 70 s for the path
  with U3's batched load, derived from the measured row-by-row path of 100.0 s less the load saving,
  plus 142.8 s for the gate, measured at functional design.
- The dedicated six-rate command measured 58.7 s and 59.5 s end to end on 3.12.13 at this stage. It must
  run once in the default selection, in its own interpreter (`NFR1.2`, `NFR9.6`).
- The default selection took 652.37 s on 3.12.13 and 655.65 s on 3.11.15 before U9. Check 61's child deselects U9's
  default-world module (decided `Q10`), so these costs are paid once, not twice.
- Seed 7 binds its governed terms at 300 claims as well as at 20,000 (functional-design survey).

**The options:**

- **A. The pseudo-terminal path runs the model-free command at 300 claims (recommended).** It uses an
  internal parameter of the runner's entry function that only tests pass. The parameter is never a
  command-line option, so `BR1.3` holds. Terminal resolution, in-place rewriting and colour do not
  depend on world size. `BR13.4` makes the two paths byte-identical apart from colour and rewriting, so
  the test strips both and compares the pseudo-terminal run against a piped run of the same small world.
  U9 then adds about 212 s, 59 s and a few seconds of small-world runs to one default pass, about
  5 minutes, stated in the README as measured at code generation.
- B. Both paths run the default world. This adds about another 212 s, so U9 adds about 8.5 minutes to
  every default run. It gains nothing about the terminal path that option A does not already show.
- C. The pseudo-terminal path is exercised from composed values only, in-process, with no process
  running under a pseudo-terminal. It is cheapest, but it never runs `C1`'s colour and progress
  resolution in a fresh interpreter attached to a real terminal.
- X. Other (please specify)

[Answer]: A. The model-free command at 300 claims, through an internal parameter.

## Q4 — Raised at the question gate: the six-rate command's margin under AC1.2.4's 60 s

**Why the record cannot settle this.** This stage measured 58.7 s and 59.5 s on the batched load on
this machine, a margin of only 0.5–1.3 s, before U9's own output code. That margin is thinner than
functional design assumed when the human chose option B there.

- A. Keep functional-design `Q3` option B. Code generation measures three runs with an external clock
  and records them. If the command goes over 60 s, it stops and asks the human. No timing assertion
  enters the suite.
- B. Revisit now and amend AC1.2.4 to a measured figure with headroom.
- C. Revisit now and run the six-rate command on a smaller world.
- X. Other (please specify)

[Answer]: A. Keep option B; measure, record, and stop to ask if it goes over.

## Sources

- `aidlc/spaces/default/codekb/aidlc-trial/technology-stack.md`, the reverse-engineered baseline at
  `ace5e59`. It records one interpreter, 3.9.25, and no lock, so it could not have shown `Q1`.
- `../functional-design/rules.md` `BR1.3`, `BR6.2`, `BR7.2`, `BR10.5`, `BR13.1`, `BR13.4`, `BR15.1`,
  `BR15.2`, `BR16.2`; `../functional-design/functional-design-questions.md` `Q10`, `Q12`.
- `<record>/inception/requirements-analysis/requirements.md` `NFR10`, `NFR11`, `NFR14`, `FR9.9`, `TC-1`,
  `TC-2`.
- **Built source read:** `requirements.txt`, `tests/test_packaging.py`,
  `meaninggate/foundations/output_vocabulary.py`, `meaninggate/harnesses/governed.py`.
- **Executed under `/tmp/u9nfr/`:** clean clones of `1b68411` installed on 3.11.15 and 3.12.13; the
  default selection on 3.11.15; `pip install --dry-run` of option A on 3.12.13; `render_untrusted` on
  four strings; the six-rate command's parts, timed twice on each interpreter.

## Assumptions & Open Questions

- `Q1` to `Q4` were answered on 2026-09-29, each with the recommended option, as the requirements are
  written.
- **The 212 s figure in `Q3` is derived, not measured end to end.** It is built from functional
  design's measured parts. The model-free command does not exist yet, so it is measured at code
  generation.
- **Python 3.11 is not installed on this machine by default.** 3.11.15 was fetched into `/tmp/u9nfr/` for
  this stage only, and the stray launcher the fetch placed in `~/.local/bin/` was removed.
