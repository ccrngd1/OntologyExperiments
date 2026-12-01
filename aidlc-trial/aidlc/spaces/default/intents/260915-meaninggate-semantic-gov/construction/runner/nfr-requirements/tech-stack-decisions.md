# Technology Stack Decisions — unit `runner`

**This unit selects no new third-party package.** Everything it needs is the standard library, the
pinned pytest, the built U2–U8 packages, and the system `git` for one optional check whose absence
that check tolerates. The one change to the lock is not a selection. `requirements.txt` gains exact
pins for two packages that pip already installs on Python 3.11 without a pin (`D10`, decided `Q1`).

The decisions below are recorded because each had a real alternative, and this unit, the one a
stranger runs, is where a convenience package would be adopted most casually. A package added to the
front door is one more thing a clean clone has to resolve.

| Decision | Choice | Alternative rejected |
|---|---|---|
| `D1` | Argument parsing: a standard-library `argparse` subclass whose errors go to stdout through `render_untrusted` and exit 1 | Stock `argparse`; `click` or `typer` |
| `D2` | The pseudo-terminal test path: `pty.openpty()` with the child's stdout on the replica side | `pexpect`; `script(1)`; a patched `isatty` |
| `D3` | Exclusive creation: `mkdir(exist_ok=False)` and `open(path, "x")`, before any model call | Check, then open; lock files; unique names in place of refusal |
| `D4` | Model settings validated with anchored regular expressions, the temperature kept as the string given | `float()`; `decimal.Decimal()` |
| `D5` | Progress through callbacks into U9's own reporter, on stdout | `logging`; `rich` or `tqdm`; the other units' stderr lines |
| `D6` | The float scan: `json.loads(..., parse_float=<raise>)` over every persisted file | A regular-expression scan; relying on each writer's guard |
| `D7` | Ignore status: `git check-ignore --no-index` in a scratch repository | `pathspec`; `git status` in the workspace |
| `D8` | Timing: an external wall clock around the whole process, three runs, the maximum recorded | `pytest-benchmark` or a timing assertion; `/usr/bin/time` |
| `D9` | Clean-clone verification: `git clone` of the commit, `python -m venv`, `pip` with a cold dedicated cache, on 3.12.13 and 3.11.15 | `uv pip install`; copying the working tree; `tox` or `nox` |
| `D10` | The 3.11 lock gap: pin `importlib_metadata` 9.0.1 and `zipp` 4.1.0 unconditionally (decided `Q1`) | Environment-marked pins; raising the floor to 3.12 |
| `D11` | Non-ASCII model prose: U2's `neutralise` writes `\uXXXX` (decided `Q2`) | NFKD folding; `encode("ascii", "replace")`; escaping in U9 |

---

## `D1` — Argument parsing

**Chosen:** A subclass of `argparse.ArgumentParser`, in `meaninggate/runner/`, that overrides `error`
and `exit`.

- Usage and error text go to **stdout**, because everything goes to stdout (`BR13.3`) and stderr stays
  empty on every path (`BR4.5`, `NFR14.1`).
- Each echoed argument value passes through `render_untrusted`.
- The status is **1** (`BR1.9`), and the trailer "the demo could not run" follows.
- `--help` exits 0 (`BR1.8`).
- `--seed` and `--claim-count` are parsed as ASCII-digit integers, and `--claim-count` must be positive.
  This is checked before any preflight, although U3 would refuse a non-positive count later.

**Measured:** the stock parser given `--seed é` wrote `meaninggate: error: argument --seed: invalid int
value: 'é'` to stderr and exited 2. That breaks three properties at once:

- the closed register, where 2 means "thesis not demonstrated";
- the one-stream rule;
- ASCII output.

**Rejected: stock `argparse`.** Measured above.

**Rejected: `click` or `typer`.** Each would be a new exact pin and a lock regeneration (`TC-2`,
`TC-3`), and each exits 2 on a usage error by default. Four commands and three flags do not need a
framework.

## `D2` — The pseudo-terminal path

**Chosen:** The test opens a pair with `pty.openpty()`, starts the command with `stdout` on the replica
side and `stderr` on a pipe, and reads the primary side until end of file. The child therefore sees a
real terminal: `isatty()` is true in a fresh interpreter, so `C1`'s resolution of colour and progress
runs exactly as a person's terminal would drive it. `TERM` and `NO_COLOR` are set explicitly per case.
It runs at 300 claims (`NFR9.8`, decided `Q3`).

**Rejected: `pexpect`.** It would be a new pin for about fifteen lines of standard library.

**Rejected: `script(1)`.** It is a util-linux tool whose flags differ between Linux and macOS, and it is
not guaranteed to be installed.

**Rejected: patching `isatty` in-process.** It never exercises the terminal decision in the process
that makes it. `project.md` warns against exactly this kind of shared-process check.

## `D3` — Exclusive creation

**Chosen:**

- The run directory is created with `Path.mkdir(parents=True, exist_ok=False)`.
- The scoring record, and the warehouse claim, are each created with `open(path, "x")`.
- The results file is checked for existence after the record claim, because the claim serialises
  scoring runs.

All of this happens before any model call (`NFR4.5`, `NFR9.9`). A failure is a `PreflightRefusal`
naming the file, and it says to move the file aside, never to delete it.

**Rejected: check, then open.** It leaves a window between the check and the write. `BR11.3` says
"Exclusive create leaves no gap between the check and the open", and U7 measured what a gap costs: five
abandoned iterations plus a re-run read as one complete run.

**Rejected: `fcntl` lock files.** A lock outlives a killed run as a stale file, and a lock is not the
property wanted. The property is that the name is never reused.

**Rejected: adding the process identifier to every name.** It would avoid a collision without ever
refusing, and U7's results writer would still replace an existing results file. It would also change
`entities.md`'s recorded names.

## `D4` — Model settings

**Chosen:** `re.fullmatch` against three anchored patterns (`NFR9.4`). The identifier is printable
ASCII with no whitespace. The region matches `^[a-z]{2}(-[a-z]+)+-[0-9]+$`. The temperature matches
`^[0-9]+(\.[0-9]+)?$`. The temperature is kept as the string given, and the only float ever made from
it is U6's, on the wire.

**Rejected: `float()`.** It accepts `nan`, `inf` and `1e-1`, and it produces a float. Measured: U2's
store persists a float without complaint, as `"temperature":0.7`. The no-JSON-float rule would then
depend on nobody passing that value on.

**Rejected: `decimal.Decimal()`.** It accepts `NaN`, `Infinity` and `1E-1`, so it still needs an
anchored pattern. The pattern alone is sufficient.

## `D5` — Progress

**Chosen:** One reporter in U9 writes every progress line to stdout. Stage boundaries are written
directly. Iteration events come through the callbacks that `BR16.2` adds to both harnesses and to U7's
scoring, and every other unit's own `report_progress` is `False` (`BR4.3`, `BR4.5`, `NFR15.2`). Each
in-flight line is flushed before its call begins (`NFR15.3`).

**Rejected: `logging`.** It imposes handler configuration on the process, and its default handler
writes to stderr.

**Rejected: `rich` and `tqdm`.** They are new pins, and they emit control sequences beyond the
eight-colour SGR that `BR13.4` permits.

**Rejected: turning on the other units' stderr lines.** Functional-design `Q6` decided against it,
because a pasted stdout transcript would then have no per-iteration record.

## `D6` — The float scan

**Chosen:** Tests parse every persisted file under the output root with `json.loads` and a
`parse_float` hook that raises: each line of a `.jsonl`, and each `.json` whole (`NFR1.3`). The hook
fires only for a JSON number with a fraction or exponent. A string such as `"4.2"` or `"0.7"` never
reaches it.

**Rejected: a regular-expression scan.** Metric versions, ISO timestamps and decimal-string values
would all match `\d+\.\d+` inside JSON strings, and a scan loose enough to skip them would miss real
floats.

**Rejected: relying on each writer's guard.** Measured: U2's store has none. Only U7's writer refuses
floats.

## `D7` — Ignore status

**Chosen:** The test copies the repository's `.gitignore` into a scratch repository under `tmp_path`,
with `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_CONFIG_NOSYSTEM=1`, and runs
`git --no-optional-locks check-ignore --no-index <path>` for each output path (`NFR12.1`). It skips,
naming `git`, when `git` is absent, as U8's `D3` does. Measured: every output path is visible, and the
warehouse file and its `.wal` are ignored.

**Rejected: `pathspec`.** It is in the lock only as a transitive dependency of mypy
(`Requires-Dist: pathspec>=1.0.0`). Importing it would make it a direct dependency that the lock does
not declare as one, and it would be a second implementation of the matching git itself performs.

**Rejected: `git status` in the workspace.** U8 measured that a plain `git status` rewrites
`.git/index`.

## `D8` — Timing

**Chosen:** A small timing script, run at code generation and kept out of pytest's collection. It
starts the command with `subprocess`, reads `time.monotonic()` before the start and after the exit, and
repeats the run three times. The code summary records every figure, the maximum, the interpreter and
the machine (`NFR9.6`, `NFR9.7`). It was done the same way at this stage, with a shell clock around each
process.

**Rejected: `pytest-benchmark`, or any timing assertion.** A new pin is the smaller problem. The larger
one is that a timing assertion in the default suite fails on a slower machine that is working
correctly, and team `Testing Posture` makes the everyday run a clean clone's first impression.

**Rejected: `/usr/bin/time`.** Measured: it is not installed on this host.

## `D9` — Clean-clone verification

**Chosen:** The steps are:

1. `git clone` of the committed head into a temporary directory;
2. `python -m venv .venv` with the interpreter under test;
3. `.venv/bin/pip install -r requirements.txt`, with `PIP_CACHE_DIR` pointing at a new, empty
   directory;
4. the documented commands, run with `PYTHONDONTWRITEBYTECODE=1`.

This runs on 3.12.13, the documented environment, and on 3.11.15, the floor (`NFR9.1`). This machine
has no 3.11, so it is fetched with `UV_PYTHON_INSTALL_DIR` pointing at the temporary directory.
Measured: `uv python install` also writes a `python3.11` launcher into `~/.local/bin/`, which must be
removed afterwards.

**Rejected: `uv pip install`.** It is not the documented path. It resolves and caches differently from
pip, so it would verify an install no reader performs.

**Rejected: copying the working tree.** Uncommitted and untracked files would come along, and a clean
clone is the point.

**Rejected: `tox` or `nox`.** They are new pins for a verification run twice per release.

## `D10` — The 3.11 lock gap (decided `Q1`)

**Chosen, as the recommended option:** Add `importlib_metadata==9.0.1` and `zipp==4.1.0`, unmarked, so
the lock holds 29 exact pins, and the same 29 install on 3.11 and on 3.12 (`NFR11.2`).

- Measured: on 3.11.15, `pip freeze` equals those 29 pins exactly.
- On 3.12.13, `pip install --dry-run` resolves the two with no conflict.
- Both declare `Requires-Python >=3.10`, and pip installed both from PyPI (`TC-3`).
- The header gains one sentence: the lock is regenerated on both interpreters, because a 3.12-only
  freeze drops these two.

**Rejected: pins marked `; python_version < "3.12"`.** U1's `test_requirements_is_fully_pinned`
rejects any line containing `<`, so that test would have to change. The installed-set check would also
have to evaluate markers.

**Rejected: raising the floor to 3.12.** It contradicts the confirmed `TC-1` and `NFR10`. The default
selection passes on 3.11.15 (546 passed, measured), so there is no technical reason to raise it.

## `D11` — Non-ASCII model prose (decided `Q2`)

**Chosen, as the recommended option:** U2's `neutralise` renders every character at or above 128 as
`\uXXXX`, as it already renders C0 characters as `\xNN`. So `render_untrusted` never raises on model
text, and the reader sees exactly which character the model wrote (`NFR14.2`).

**Rejected: NFKD folding, then dropping what is not ASCII.** An em dash would vanish. The output would
then show the model writing something it did not write, which is the evidence `VC-5` protects.

**Rejected: `encode("ascii", "replace")`.** It writes `?` for every non-ASCII character. That loses
which character it was, and it collides with a real question mark. It is also what U8's own progress
line does, and a progress line is not evidence.

**Rejected: escaping in U9.** That would be a second neutraliser, which `BR13.1`'s "only through
`render_untrusted`" exists to prevent.

---

## Versions

| Component | Version | Status |
|---|---|---|
| Python | 3.11 floor; 3.12.13 in the documented environment; 3.11.15 verified at this stage | `TC-1`, unchanged. 3.11 is not installed on this machine by default |
| pytest | 9.1.1, exactly pinned | unchanged |
| ruff, mypy | 0.16.8 and 2.3.1, exactly pinned | unchanged. mypy is run once with `--python-version 3.11` at code generation (`NFR10.1`) |
| boto3, botocore | 1.42.3 and 1.42.97 | unchanged. Connect and read timeouts are the 60 s defaults (measured) |
| `importlib_metadata`, `zipp` | 9.0.1 and 4.1.0 | **added as exact pins**, decided `Q1`. Already installed, unpinned, on 3.11 today |
| Standard library | `argparse`, `pty`, `os`, `re`, `json`, `subprocess`, `time`, `datetime`, `pathlib`, `signal` | — |
| `git` | the system tool | one optional check (`D7`). Its absence skips that check |

`requirements.txt` holds 27 exact pins today, and 29 under `Q1` option A. This unit selects none of
them.

## Sources

- `aidlc/spaces/default/codekb/aidlc-trial/technology-stack.md` — the reverse-engineered baseline at
  `ace5e59`: one interpreter (3.9.25), zero third-party libraries, no test framework. It is stale,
  because there are now 27 pins, pytest 9.1.1 and 546 default tests. Because it predates any lock and
  any second interpreter, it could not have recorded `D10`'s gap.
- `./security-requirements.md` — `NFR1.3`, `NFR4.5`, `NFR9.1`, `NFR9.4`, `NFR9.6`–`NFR9.9`, `NFR10.1`,
  `NFR11`, `NFR12.1`, `NFR14`, `NFR15.2`, `NFR15.3`.
- `./nfr-requirements-questions.md` — `Q1`, `Q2` and `Q3`, all open.
- `../functional-design/rules.md` — `BR1.8`, `BR1.9`, `BR4.3`, `BR4.5`, `BR11.3`, `BR12.5`, `BR13.1`,
  `BR13.3`, `BR13.4`, `BR16.2`; `../functional-design/functional-design-questions.md` `Q6`.
- `<record>/construction/verification/nfr-requirements/tech-stack-decisions.md` — `D3`, the read-only
  git discipline, and `D9`, the progress pattern.
- **Built source read:** `requirements.txt`, `pyproject.toml`, `tests/test_packaging.py`,
  `meaninggate/foundations/model_client.py`, `run_record.py` and `output_vocabulary.py`,
  `meaninggate/harnesses/transport.py`, `meaninggate/refusal_evaluation/results.py`.
- **Executed under `/tmp/u9nfr/`:**
  - the clean-clone installs and freezes on 3.11.15 and 3.12.13;
  - the option-A dry run;
  - the stock `argparse` probe;
  - the float probe;
  - the `git check-ignore` probe;
  - the six-rate timings;
  - `mypy --python-version 3.11`, with its control.
- **Package metadata read from the installed distributions:** `pyshacl` 0.40.1 (its
  `importlib-metadata` marker), `importlib_metadata` 9.0.1 and `zipp` 4.1.0 (`Requires-Python`), and
  mypy 2.3.1 (`pathspec`).

## Assumptions & Open Questions

- **`D10` and `D11` follow the recommended options of `Q1` and `Q2`**, which the human chose on 2026-09-29.
  `D2`'s world size follows `Q3`.
- **The two pins were confirmed on PyPI by installation, not by a separate API read.** pip installed
  exactly these versions from PyPI into a clean environment, which meets `TC-3`'s "real and published".
- **3.11.15 was fetched for this stage and not kept.** Code generation fetches it again the same way,
  or uses any 3.11 build available to it, and records which one it used.
