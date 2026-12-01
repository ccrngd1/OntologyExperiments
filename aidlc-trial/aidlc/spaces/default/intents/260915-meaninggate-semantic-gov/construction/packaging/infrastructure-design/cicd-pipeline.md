# CI/CD Pipeline — unit `packaging`

**There is no CD, and there is no CI service.** Distribution is the repository (`Q9`), so there is nothing to
deploy; and the affirmed practice records plainly that "there is no continuous integration and nothing gates a
merge today — the checks we adopt run locally."

So this document is not a pipeline definition. It is **the set of checks `packaging` contributes to whatever
pipeline stage 23 decides to build**, expressed so they are runnable today by one operator and adoptable later
by a runner without rewriting.

## A tension worth surfacing rather than resolving here

The affirmed practice says there is no continuous integration. The `mvp` scope grid nonetheless runs a
**CI Pipeline stage (23)**, once, at the end of Construction.

Those are not contradictory — the practice describes what exists *today*, and stage 23 is where adopting CI
would be decided. But they are in tension, and this unit is the first place it becomes visible. Two things
follow:

- The checks below are written to run **locally, by hand, today**, because that is what the affirmed practice
  supports and what one operator can actually use.
- They are written as **discrete commands with exit statuses**, not as prose, so stage 23 can adopt them into a
  runner without reinterpretation if that is what it decides.

Deciding whether CI exists is stage 23's call, and there is a real argument against it that stage will have to
weigh: no remote is configured, so there is nowhere for a hosted runner to observe.

## The checks this unit contributes

Ordered as they would run. Each is a command with a meaningful exit status.

| # | Check | Command | In `pytest`? | Gate? |
|---|---|---|---|---|
| 1 | Interpreter floor | asserted as `sys.version_info >= (3, 11)` inside the venv (NOT `python --version`, which exits 0 on 3.9) | Yes — `test_interpreter_floor` | Yes |
| 2 | Clean install | `pip install -r requirements.txt` in a fresh virtual environment | No — environment step | Yes — `LC-2`, `NFR9` |
| 3 | Lock is exact and complete | `pip freeze` in that environment equals `requirements.txt` | **No — see the note below** | Yes — `TC-2`, `NFR11` |
| 4 | Lint | `ruff check meaninggate/ tests/` | run separately | Yes |
| 5 | Format | `ruff format --check meaninggate/ tests/` | run separately | Yes |
| 6 | Types | `mypy` (scoped to `meaninggate/` by config) | run separately | Yes |
| 7 | Tests | `pytest` — 9 tests, all in `tests/test_packaging.py` | this IS the pytest run | Yes |
| 8 | Stack claims still reproduce | `python .../nfr-requirements/stack-verification.py` | **No — a script, not a collected test** | Yes |
| 9 | Engine claims still reproduce | `python .../inception/contract-design/engine-verification.py` | **No — a script, not a collected test** | Yes |
| 10 | No credential-shaped strings | `test_no_credential_shaped_strings` | Yes | Yes — `SR-2` |
| 11 | Frozen file excluded, including `force-exclude` and an explicit-path negative control | `test_reference_implementation_is_excluded_from_tooling` + `test_force_exclude_actually_refuses_an_explicit_path` | Yes | Yes until Bolt 2's pin lands |

**What is inside `pytest` and what is not — stated because it is exactly what a stage-23 runner author needs.**
Checks 1, 7, 10 and 11 are collected pytest tests. Checks 2 through 6 are separate invocations. Checks 8 and 9
are **scripts run by hand or by a runner, NOT collected by `pytest`** — they expose `main()` behind `__main__`
and define no `test_*` callable, so `pytest` does not see them. An earlier `pyproject.toml` claimed it collected
them; that claim was inert and has been corrected. Whether to wire them into the default `pytest` run is
stage 23's call.

**Check 3 has no automated counterpart today.** The `pip freeze == requirements.txt` comparison is verified by
hand in a clean environment; `test_requirements_is_fully_pinned` asserts the manifest's *shape* (every line an
exact pin, no ranges) but does not run `pip freeze`. Making the set-equality a collected test — freeze into a
committed fixture, compare sets, no network — is a reasonable stage-23 addition.

**Checks 8 and 9 are unusual and deliberate.** They assert that recorded evidence still reproduces, rather than
that the code works. They exist because two earlier passes asserted verifications that nobody could re-run, and
the project's own standard now says a verification claim is unproven until reproduced. They are cheap, need no
credentials, and they will fail if a dependency's behaviour changes underneath the project — which is precisely
the `wcwidth` drift class of event.

**Check 11 is a guard on a guard**, and it expires. Until Bolt 2 pins the reference implementation's digest, the
lint and type exclusions protecting that file are load-bearing, and an exclusion that silently stops matching is
the failure mode. After the pin lands, check 11 is removed in the same change that removes the exclusion.

## What must never be in this pipeline

| Never | Why |
|---|---|
| A live model call | `LC-2` and `NFR8`: the everyday check needs no credentials and no spend. A prospective customer must get a green result without their own model access. |
| The opt-in scoring run | Forty-five to fifty-five model calls. It is marker-gated for exactly this reason. |
| The at-least-twenty ungoverned iterations | Same reason, and `OC-1` requires them to be distinct live calls — a pipeline replaying a cache would manufacture variance that was not observed. |
| A coverage threshold | No numeric floor was affirmed; `VC-1` through `VC-7` are the bar. A percentage gate would misrepresent the project's own standard. |
| A deployment step | There is nothing to deploy. |

**The credential-free property is the load-bearing one.** If the default check ever needed credentials, the
project would have quietly broken its own clone-and-run success criterion, and it would break it for the exact
audience the demo exists to convince.

## What `packaging` must ship for these to be runnable

1. `requirements.txt` — the twenty exact pins.
2. `pyproject.toml` — `ruff` at 88 columns, `mypy` scoped to `meaninggate/`, `pytest` configuration, and the
   exclusions for the reference implementation at both its paths.
3. `.gitignore` — the virtual environment and the disposable warehouse, by path.

Checks 4 through 7 cannot run before item 2 exists. That is the affirmed observation that "a dependency
manifest has to exist before any runner, linter or type checker can, and that manifest is Construction's first
act" — and it is why `packaging` is Bolt 1.

## Sources

- `aidlc/spaces/default/memory/team.md` — § Deployment (no CI, no remote, checks run locally, rollback is
  `git revert`), § Testing Posture (no coverage floor, the everyday run needs no credentials), § Code Style
  (the tool trio, 88 columns, the reference-implementation freeze).
- `../nfr-requirements/tech-stack-decisions.md` — the lock, the tools, the configuration placement.
- `../nfr-requirements/security-requirements.md` — `SR-2`, and the `A2` gap on vulnerability scanning.
- `../nfr-requirements/stack-verification.py` and
  `../../../inception/contract-design/engine-verification.py` — checks 8 and 9.
- `../../../inception/delivery-planning/bolt-plan.md` — Bolt 1's and Bolt 2's definitions of done.
- `../../../../ideation/feasibility/constraint-register.md` — `TC-2`, `LC-2`, `OC-1`.
- `.claude/aidlc-common/stages/construction/ci-pipeline.md` — confirming stage 23 runs once rather than per unit.

## Assumptions & Open Questions

- **A1 — Whether continuous integration is adopted at all is stage 23's decision**, and the affirmed practice
  currently says none exists. The checks above are runnable by hand regardless, which is the point: this unit
  does not need that question answered to do its job.
- **A2 — No remote is configured**, so even if stage 23 adopts a hosted runner there is nowhere for it to
  observe. Choosing a publication target is a separate, later step, recorded as deliberate.
- **A3 — Check 10's pattern list is undefined.** "Credential-shaped string" needs a definition before the grep
  is written; Code Generation settles it for this unit.
- **A4 — No dependency vulnerability scan is in this list**, consistent with the upstream gap in `A2` of the
  security requirements. If stage 23 adopts CI, that is the natural place to close it, and it would be the one
  check here that needs network access.
