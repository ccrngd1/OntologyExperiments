# Unit Test Instructions — unit `packaging`

## The exact command

```
.venv/bin/python -m pytest tests/test_packaging.py -v
```

Run from the repository root. The whole-project command is `.venv/bin/python -m pytest`, which after Step 9
also collects the two evidence scripts.

**This command is not runnable until Step 2 of the plan completes.** `pytest` is not installed and
`requirements.txt` does not exist yet. The runner is bootstrapped in Step 2, before the first executable test
step in Step 3 — a Red/Green step is invalid if no runnable command exists.

## Methodology for this unit

Affirmed methodology is `custom`. Its ordering clause: implement the layer, then write and run its assertions
before the next layer begins — **except where the expected answer already exists, in which case write that
check first.**

Three expected answers already exist for `packaging`, so those three checks are written **before** the files
they check are final:

| Check | Expected value known in advance because |
|---|---|
| Interpreter floor | `TC-1` fixes it at 3.11; the verified interpreter is 3.12.13 |
| Twenty exact pins | The lock was frozen and recorded at NFR Requirements |
| Exclusions cover both reference-implementation paths | Both paths are known; only the post-rename module name is a glob |

Everything else is test-after. **No numeric coverage floor** — `VC-1` through `VC-7` are the bar, and a
percentage gate would misrepresent the project's own standard.

## The tests

### `test_interpreter_floor`
Asserts the running interpreter is 3.11 or newer. Covers `NFR10` and `TC-1`.
Expected: Green immediately (3.12.13).

### `test_requirements_is_fully_pinned`
Parses `requirements.txt` and asserts: exactly twenty requirement lines; every one uses `==`; none carries a
range, a wildcard, an inequality or a bare package name. Covers `TC-2` and `NFR11`.
Expected: Red until Step 2 writes the file.

**Why twenty and not six.** The confirmed decision is a full transitive lock. A test asserting only that the
six direct dependencies are pinned would pass against a manifest that had lost its transitive pins, which is
the exact regression this project has already observed once — `wcwidth` moved `0.8.4` → `0.8.5` between two
clean freezes hours apart.

### `test_reference_implementation_is_excluded_from_tooling`
Asserts `pyproject.toml`'s `ruff` and `mypy` exclusions match the reference implementation at **both** its
current root path and a glob covering its post-rename location inside the package. Covers `FR12.2` and check 11
of this unit's CI contribution.
Expected: Red until Step 1's file is complete.

**This test expires.** It is a guard on a guard, valid only until Bolt 2's pinned digest lands. It is removed in
the same change that removes the exclusion, and the test carries a comment saying so — otherwise it will be
maintained forever by someone who does not know why it exists.

### `test_no_credential_shaped_strings`
Greps `requirements.txt`, `pyproject.toml` and `README.md` for index URLs carrying credentials and for
key-shaped strings. Covers `SR-2`.
Expected: Green — the finding would be a mistake, not a missing feature.

**Pattern list is undefined upstream** and is settled here: an `--index-url` or `--extra-index-url` containing
`@`; a string matching `AKIA` followed by sixteen uppercase alphanumerics; `aws_secret_access_key` with a value.
Recorded rather than left to the implementer.

### `test_gitignore_excludes_environment_and_warehouse_but_not_run_record`
Asserts `.gitignore` excludes the virtual environment and the disposable warehouse path, and does **not**
exclude the run record. Covers `SR-1`'s supporting measure and `SR-4`'s.

**The negative half is the point.** Per the affirmed rule that every gate gets a negative control, asserting
only the exclusions would pass against a `.gitignore` that also hid the run record — which would remove the
project's only per-iteration evidence. The test asserts both directions.

## What is deliberately not tested here

| Not tested | Why, and where it is verified |
|---|---|
| Clone-and-run end to end | Needs a fresh virtual environment and a real clone; too slow for the default run. It is Bolt 1's manual confidence check and `NFR9`'s real verification, recorded `Deferred` in this unit's NFR traceability. |
| `DC-1`, no real data | Nothing mechanical can check it. Recorded in `SR-1` as resting on discipline, with all three enforcement mechanisms declined. |
| The licence's content | A licence file's correctness is a legal judgement, not an assertion. The test suite can confirm the file exists and is non-empty; it cannot confirm it grants what is intended. |
| Anything needing model access | `LC-2` and `NFR8`: the everyday run needs no credentials and no spend. |

## Sources

- `aidlc/spaces/default/memory/team.md` § Testing Posture — the `custom` methodology and its ordering clause,
  the absence of a coverage floor, the every-gate-gets-a-negative-control rule, the credential-free everyday run.
- `code-generation-plan.md` — the ten steps these tests attach to.
- `../nfr-requirements/security-requirements.md` — `SR-1`, `SR-2`, `SR-4`.
- `../nfr-design/security-design.md` — the `.gitignore` design decisions and the `SR-2` grep's scope.
- `../infrastructure-design/cicd-pipeline.md` — the eleven checks and which of them this unit implements.
- `../nfr-requirements/tech-stack-decisions.md` — the twenty pins and the `wcwidth` drift that justifies
  asserting all twenty.

## Assumptions & Open Questions

- **A1 — The credential pattern list is settled here**, not upstream. It is deliberately narrow: it will catch a
  pasted AWS key and a credentialed index URL, and it will not catch an arbitrary secret in an arbitrary format.
  A broader pattern set would produce false positives on a file that legitimately contains base64-looking
  content.
- **A2 — `test_reference_implementation_is_excluded_from_tooling` asserts against a glob**, because the
  post-rename module name does not exist yet. If the glob is wrong the test passes while the guard fails, which
  is the failure mode the review identified for the exclusion itself. The mitigation is that the glob is broad.
- **A3 — No test asserts the lock still installs.** `test_requirements_is_fully_pinned` checks the file's shape,
  not that the twenty versions remain available on the index. A yanked release would break a clean clone and no
  assertion here would notice; `stack-verification.py` catches the installed-version case but not availability.
