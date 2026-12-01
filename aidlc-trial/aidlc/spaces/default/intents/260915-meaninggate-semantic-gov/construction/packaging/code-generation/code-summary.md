# Code Summary — unit `packaging` (Bolt 1)

The first code in the project. Seven files at the workspace root, two repository operations, and one defect
found by testing rather than by reading.

## What was built

| Path | Lines | What it carries |
|---|---|---|
| `requirements.txt` | 27 pins | 7 direct, 20 transitive, exact versions, `pip freeze` order verbatim |
| `pyproject.toml` | — | `ruff` at 88 columns, `mypy` over `meaninggate/`, `pytest`, and the reference-implementation exclusions with `force-exclude` |
| `.gitignore` | +29 | Appended **after** the framework's `END AI-DLC:gitignore` marker |
| `LICENSE` | 202 | Apache-2.0, verbatim |
| `README.md` | — | Pitch, prerequisites, cost table, exit statuses, the synthetic-data statement |
| `meaninggate/__init__.py` | — | Empty public surface; the layer packages arrive in Bolts 3–10 |
| `tests/test_packaging.py` | 8 tests | This unit's assertions |

## Verified, not asserted

Every claim below was executed. Nothing here is a reading of documentation.

| Check | Result |
|---|---|
| `pip install -r requirements.txt` in a clean environment | Succeeds |
| `pip freeze` equals the declared 27 pins | **Identical**, line for line |
| `ruff check meaninggate/ tests/` | All checks passed |
| `ruff format --check` | Both files formatted |
| `mypy` | Success, no issues |
| `pytest tests/` | **8 passed** |
| `stack-verification.py` | 21 assertions, every recorded claim reproduced |
| `engine-verification.py` | Every recorded claim reproduced |
| `boto3` 1.42.3 | `bedrock-runtime` client constructs **offline**, with `invoke_model` and `converse` present |
| Reference implementation stdout | `096eb20d63602fb9afe416947cd953906ab2313a237b26192231164d71783ee7` — unchanged |

## The defect testing found that reading did not

**`ruff`'s `extend-exclude` is bypassed when a file is named explicitly on the command line.**

The exclusion protecting `six-denial-rates.py` was written, and it worked during a directory scan. Then it was
tested the other way: `ruff check six-denial-rates.py` inspected the frozen file and reported 17 issues, and
`ruff format six-denial-rates.py` would have **rewritten** it. That is precisely what `FR12.2` forbids before
Bolt 2's digest pin, and a rewrite would have shifted all six published rates by 1.3 to 2.2 percentage points
and the spread from 3.4× to 3.0×.

`force-exclude = true` closes both cases. Verified after: an explicit path now yields "No Python files found
under the given path(s)", and the file's stdout still hashes to the pinned digest.

**Until that was tested, the guard was half a guard** — and the half that was missing is the one a person would
reach for, because naming the file is what you do when you want to check that one file.

## The gap an adversarial review found

**`boto3` was absent from the lock.** `TC-6` and the component catalogue route model access through it and
`ModelClient` declares it a dependency, but the lock had twenty pins and none was `boto3`. A clean clone would
have installed the whole stack and still been unable to reach `FR7` — both harnesses unreachable, `LC-2`'s
clone-and-run unable to exercise the demo's central comparison, and `TC-2`'s absolute pin requirement unmet for
the one dependency that touches credentials.

Re-frozen in a clean environment: 27 pins. `test_the_model_sdk_is_pinned` now asserts `boto3` and `botocore` are
present, so it cannot reopen quietly. Without the review this would have surfaced at Bolt 7 as "the demo cannot
call a model".

## The tests, and why these eight

| Test | Covers | Written |
|---|---|---|
| `test_interpreter_floor` | `NFR10`, `TC-1` | Before — the floor was known |
| `test_requirements_is_fully_pinned` | `TC-2`, `NFR11` | Before — the pins were known |
| `test_the_model_sdk_is_pinned` | `TC-6` | Before — added from the review finding |
| `test_reference_implementation_is_excluded_from_tooling` | `FR12.2` | Before — the paths were known |
| `test_no_credential_shaped_strings` | `SR-2` | After |
| `test_gitignore_excludes_the_environment_and_the_warehouse` | `C2`'s `must_exclude` | After |
| `test_gitignore_does_not_hide_the_evidence` | `SR-4`, `OQ3`, `FR12.4` | After — the negative control |
| `test_licence_exists_and_grants_use` | The affirmed licence practice | After |

Four written before the files they check, because their expected values already existed — the `custom`
methodology's ordering clause. **No coverage threshold**, per the affirmed practice: `VC-1` through `VC-7` are
the bar.

**The last two are a pair, and the pairing is the point.** Asserting only the exclusions would pass against a
`.gitignore` that also hid the run record — removing the project's only per-iteration evidence — and would
silently resolve `OQ3`, which is open and owned by another unit. The affirmed rule is that every gate gets a
negative control.

`test_reference_implementation_is_excluded_from_tooling` **expires.** It is a guard on a guard, valid only until
Bolt 2's pin lands, and it says so in its own docstring. Delete it in the same change that removes the
exclusions.

## Repository operations, both authorised by the human

1. **Trunk renamed `master` → `main`.** The affirmed practice mandated it before the first Construction Bolt:
   branching defaults and the worktree tooling all resolve to `main`, and `master` is a term we avoid.
2. **`six-denial-rates.py` is now tracked**, satisfying `FR12.4`. Safe before Bolt 2's pin: adding an unmodified
   file is not a modification, so `FR12.2` and `AC9.5.1` are untouched — and an untracked file has no history
   protecting it at all.

Neither was performed until the human authorised it.

## Bolt 1's definition of done

| Clause | Status |
|---|---|
| Clean clone installs and `pytest` runs | Verified in a fresh environment |
| Every dependency pinned exactly | 27 pins, freeze matches |
| Every package confirmed real and published | Installed from the public index |
| `ruff`, `mypy`, `pytest` configured | In `pyproject.toml` |
| Exclusion covers both reference paths, not lifted | Present, plus `force-exclude` |
| `.gitignore` excludes the virtual environment | Verified with `git check-ignore` |
| A licence file exists | Apache-2.0 |
| Trunk renamed to `main` | Done |
| Ten corrections applied | Registered; `packaging`'s resolved, the rest carried with owners |
| **Cross-platform verification** | **NOT met — see below** |

## Not done, and stated rather than glossed

- **The cross-platform clause is unmet.** Bolt 1's amended definition of done requires the clean clone verified
  on a platform other than the authoring machine, or the limitation stated in the README. **The README states
  the limitation** — Linux, CPython 3.12.13, not exercised elsewhere — which satisfies the clause's second
  branch, not its first. `LC-2` and `NFR9` remain verified on one platform only.
- **No `NOTICE` file.** Apache-2.0 pairs one with a copyright holder, and choosing the copyright holder is a legal attribution left to the human. `LICENSE` is complete and valid without it.
- **Nothing is committed.** Files are written and `six-denial-rates.py` is staged; no commit was made, because
  none was asked for.
- **AWS Bedrock access is still unverified.** No live call has been made anywhere in this workflow. Bolt 3's
  model client is the first thing that would find out.

## Sources

- `code-generation-plan.md` — the twelve approved steps, and the embedded Testing Contract.
- `unit-test-instructions.md` — the methodology resolution and the six planned tests.
- `../nfr-requirements/tech-stack-decisions.md`, `security-requirements.md`, `corrections-register.md`.
- `../nfr-design/security-design.md`, and its review at `../nfr-design/reviews/review-01.md`.
- `../infrastructure-design/cicd-pipeline.md` — the eleven checks this unit implements what it can of.
- `../../../inception/delivery-planning/bolt-plan.md` — Bolt 1's definition of done.
- `aidlc/spaces/default/memory/team.md` — the methodology, the freeze, the licence timing, the no-coverage-floor
  position.

## Assumptions & Open Questions

- **A1 — The warehouse exclusion is defensive.** `*.duckdb` and `meaninggate-warehouse/` are excluded although
  no artifact names the warehouse's path. If Bolt 4 places it in the system temporary directory the entries are
  harmless; if inside the repository they are already correct.
- **A2 — The lock is a point-in-time snapshot.** `wcwidth` moved three times in one day during this Bolt. The
  file is correct today and is not self-maintaining; regeneration must happen in a clean environment.
- **A3 — `test_requirements_is_fully_pinned` asserts a floor of twenty, not exactly twenty-seven.** An exact
  count would break every time a dependency is legitimately added. The shape is what matters: every line an
  exact pin, no ranges.
- **A4 — No test asserts the lock still *installs*.** The file's shape is checked, not that all 27 versions
  remain available on the index. A yanked release would break a clean clone and nothing here would notice.
- **A5 — `DC-1` has no test and cannot have one.** `git status` remains the only detection, which is why the
  `.gitignore` carries no broad data wildcard.
