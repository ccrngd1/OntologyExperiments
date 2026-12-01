# Build and Test Summary

**Run 1 status: FAILED, so loop-back 1 to code-generation.** See `test-results.md` § Loop-Back Log.
**Source:** `main` at `3f24607`. **Test Strategy:** Standard. **Construction Autonomy Mode:** autonomous.

## Prerequisites

- CPython 3.11 or newer. A fresh venv is built from `requirements.txt`, with 29 exact pins.
- Live checks only: AWS credentials on the standard chain, plus `MEANINGGATE_MODEL_IDENTIFIER`, `MEANINGGATE_MODEL_REGION` and `MEANINGGATE_MODEL_TEMPERATURE`.

## Test Type Inventory

| Type | Source | Status on run 1 |
|---|---|---|
| Unit and integration (the default selection) | the nine units' `tests/` trees | 708 passed, both in the workspace and in a clean clone |
| Order independence | `tests/order_independence.py` | Passed on the clean clone |
| Design-stage verification scripts | seven `*-verification.py` files | All passed |
| Lint and types | `ruff`, `mypy` (3.12 and `--python-version 3.11`) | Passed |
| Clean-clone install and run | `LC-2`, runner `NFR9.1`, `NFR10.2` | 3.12 passed; 3.11 install passed, then cut off |
| Live model (the full run, `-m live_model`) | `VC-5`, `TC-5`, `OC-1`, the four `test_live.py` modules | **Failed**: the root cause is in `test-results.md` |

The integration, performance and security instruction files are produced on the passing run. Run 1 stopped at a code-generation root cause before they were written.

## Coverage Expectations per Unit

There is no numeric line-coverage floor (`team.md` § Testing Posture, `Q7`). The bar is the confirmed verification criteria `VC-1` to `VC-7`, plus each unit's per-layer assertions and negative controls. Line coverage, where it is collected, is reported as a figure and never gates.

## Target Verification Matrix

The source inventory found **456 measurable targets** across the nine units' `nfr-requirements/`, `nfr-design/`, Testing Contracts and `cicd-pipeline.md`. The per-target matrix was assembled outside the workspace under `/tmp` and lost when the host restarted. **It is rebuilt, one row per target, on the passing run.** Run 1's evidence by target class:

| Target ID | Source | Expected | Actual | Evidence | Owning Stage | Verdict |
|---|---|---|---|---|---|---|
| `TESTED-399` (399 targets) | per-unit `nfr-requirements/`, `nfr-design/`, `cicd-pipeline.md` | each named test passes | every named test was collected and passed | the default selection, 708 passed, `3f24607` | build-and-test | Met |
| `SCRIPTED-7` (seven script- or tool-backed targets) | packaging checks 4 to 6, 8 and 9; ontology `NFR16.2`; harnesses `NFR1.1` | exit 0 | exit 0 | the seven verification scripts plus `ruff`/`mypy`, `3f24607` | build-and-test | Met |
| `runner/NFR9.1` | runner `nfr-requirements` | clean clone runs on 3.12.13 and 3.11.15 | 3.12.13 passed; 3.11.15 incomplete | clean-clone runs, `3f24607` | build-and-test | Unverified |
| `runner/NFR10.2` | runner `nfr-requirements` | the suite is green on 3.11.15 | not reached | same | build-and-test | Unverified |
| `LIVE-7` (seven live-model targets) | `VC-5`, `TC-5`, `OC-1`, the `L*`/`EL*`/`VL*`/`RL*` checks | the live full run completes with at least 20 distinct ungoverned calls | exit 1 at the first call | `test-results.md` § Failure Details | build-and-test | Not Met |
| `NONE-36` (36 targets) | listed by the inventory as `NONE FOUND` | an executable check | no check exists | inventory, run 1 | build-and-test | Unverified |
| `TIMING` (runner `NFR9.4`, `NFR9.6`, `NFR9.7`, `NFR9.8`; ontology `NFR9.3`) | per-unit `nfr-requirements` | the stated budgets | the six-rate command was not timed (`bc` missing); U8's share was last measured at 133 s against 150 s | none fresh on run 1 | build-and-test | Unverified |

## Readiness Assessment

- **Build-ready:** yes on 3.12.13. 3.11.15 is not re-verified on this run.
- **Test-ready:** yes. The default selection and order independence are green.
- **Deployment-ready:** **no.** The demonstration cannot run on the human's chosen model, and `AC7.3.7` is unimplemented. Both are fixed in loop-back 1.

## Known Limitations

- **The host restarted** while the 3.11.15 clean-clone suite was running. The restart cleared `/tmp`, taking the clones, the 3.11.15 interpreter, the target inventory and the failed live run's record with it. The workspace was unaffected. The results above were captured before the restart, and every one is re-measured on the passing run.
- **Thirty traceability IDs are unresolved.** The details are in `test-results.md` § Cross-Unit Coverage. One of them, `AC7.3.7`, is a real gap. The rest are handed-off criteria that the owning unit never traced.
