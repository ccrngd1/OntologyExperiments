# Code Generation Plan — unit `packaging` (Bolt 1)

The first code in the project. Six files at the workspace root plus a package directory, and **two repository
operations I will not perform without your explicit say-so** (see the end).

`packaging` ships no application logic — no functions, no classes, no algorithms. Every file below is
configuration, documentation or a licence. That is why Functional Design was correctly skipped for this unit.

## Testing methodology, resolved

The affirmed methodology is **`custom`**, with this ordering: *"For each layer in the confirmed build order we
implement the layer and then write and run its own assertions before the next layer begins, except where the
expected answer already exists ... in which case we write that check first."*

For this unit the expected answers **do** already exist — the twenty pins are known, the interpreter floor is
known, the exclusion paths are known. So the checks come **first** for those three, and after for the rest.
No numeric coverage floor applies (`VC-1`–`VC-7` are the bar instead).

The test runner does not exist yet. Step 2 bootstraps it, because the contract always puts runner readiness
before the first executable test step, and a Red/Green step is invalid without a runnable command.

## Steps

- [ ] **Step 1 — `pyproject.toml`.** `ruff` at 88 columns for lint and format; `mypy` scoped to
      `meaninggate/`; `pytest` configuration with `testpaths`. **Exclusions for the reference implementation at
      BOTH paths** — the current root `six-denial-rates.py` and a glob covering wherever it lands inside
      `meaninggate/` after the rename, since no artifact fixes that name yet. This is first because nothing
      else can be linted, typed or tested until it exists.

- [ ] **Step 2 — `requirements.txt`, and the runner becomes runnable.** The pins in verbatim `pip freeze`
      order, with a comment recording the platform the lock was frozen on (Linux / CPython 3.12.13). Then
      install into the project virtual environment and confirm `python -m pytest --version` runs.
      **Runner readiness before the first executable test step.**

      **`boto3` must be added, and this is a gap the adversarial review found rather than a plan detail.**
      `TC-6` and the component catalogue route model access through `boto3` on the default credential chain, and
      `ModelClient` declares it an external dependency. It is **absent from the twenty-package lock**, and the
      tech-stack decision says `requirements.txt` holds "the twenty exact pins and nothing else". So as
      specified, a clean clone installs twenty packages, none of which is the SDK the demo's model calls need:
      `LC-2`'s clone-and-run cannot reach `FR7` at all, and `TC-2`'s absolute pin requirement is unmet for the
      one dependency that touches credentials. `boto3` pulls in `botocore`, `jmespath`, `s3transfer`,
      `urllib3` and `python-dateutil`, so the lock grows by roughly six entries and must be **re-frozen in a
      clean environment**, not hand-edited. The exact count is whatever the clean freeze produces.

- [ ] **Step 2a — Verify the re-frozen lock.** Install the new direct set in a throwaway environment, confirm
      `import boto3` works, and confirm `boto3` can construct a Bedrock runtime client **without credentials**
      (client construction is offline; only the call needs them). This distinguishes "the SDK is installed" from
      "the SDK can reach the service", and only the first is `packaging`'s to deliver.

- [ ] **Step 3 — Write the three checks whose expected values already exist (test-first).**
      `tests/test_packaging.py`:
      - the running interpreter is 3.11 or newer (`NFR10`, `TC-1`)
      - `requirements.txt` parses to exactly twenty exact-version pins, no ranges, no unpinned entries
        (`TC-2`, `NFR11`)
      - `pyproject.toml`'s exclusions match the reference implementation at both its paths (`FR12.2`, and
        check 11 of this unit's CI contribution — the guard that expires when Bolt 2's pin lands)
      Expect Red for the third until Step 1's file is complete.

- [ ] **Step 4 — `.gitignore`.** By specific path, never by data-file wildcard: the virtual environment,
      `__pycache__`, the disposable warehouse file. **It must not exclude the run record** — that is the
      project's structured-log equivalent and a reader should see it. The no-wildcard rule is a design
      decision from `../nfr-design/security-design.md`: `git status` is the only detection `DC-1` has, and a
      blanket `*.json` would remove it.

- [ ] **Step 5 — `meaninggate/__init__.py`.** The package directory at the repository root (`LC-1`), with an
      `__init__.py` carrying only the package's public surface — which is currently empty. No internal wiring.

- [ ] **Step 6 — `LICENSE`.** **Needs your decision — see the open question below.** Blocked until then; every
      other step can complete without it.

- [ ] **Step 7 — `README.md`.** The pitch, the prerequisites including model access, and the run instructions
      (`FR10.1`); the model-free command as the documented first step (`FR10.2`); the model-call cost per
      command — twenty-three for the full run, zero for model-free, forty-five to fifty-five for the opt-in
      scoring run (the resolved correction, item 1 of the register); the three exit statuses and their
      precedence (`AC3.4.5`); and the platform the lock was verified on, per Bolt 1's amended definition of
      done. **No placeholder credential example, not even a fake one** (`SR-2`).

- [ ] **Step 8 — The credential-shaped-string check.** A test asserting no index credential or key-shaped
      string appears in `requirements.txt`, `pyproject.toml` or `README.md` (`SR-2`).

- [ ] **Step 8a — Three `git check-ignore` assertions, which the design wrongly called unverifiable.** The
      NFR Design pass claimed the credential grep was "the only one of the four that `packaging` can actually
      falsify". That is false: `git check-ignore` verifies every `.gitignore` obligation in this unit, with no
      dependency on `harnesses` or `foundations`.
      - the virtual environment is excluded — exit 0. **This is `C2`'s only `must_exclude` and an explicit
        Bolt 1 definition-of-done clause, and it is unmet today**: `.venv/` currently shows as untracked.
      - the disposable warehouse path is excluded — exit 0, subject to the open question below.
      - the run record is **not** excluded — exit 1. The negative half is the point: asserting only the
        exclusions would pass against a `.gitignore` that also hid the run record, removing the project's only
        per-iteration evidence.

- [ ] **Step 9 — Adopt the two evidence scripts as collected tests.** `stack-verification.py` and
      `inception/contract-design/engine-verification.py` become part of the default `pytest` run rather than
      manual invocations. Both need no credentials and no spend. The affirmed practice is that a check nobody
      runs is not a gate, and this closes the `p-d` finding from Contract Design's review.

- [ ] **Step 10 — Run everything.** `ruff check`, `ruff format --check`, `mypy meaninggate/`, `pytest`. All
      green, with the reference implementation untouched by any of the first three.

## Files this plan creates

| Path | Kind |
|---|---|
| `pyproject.toml` | Tool configuration |
| `requirements.txt` | Twenty exact pins |
| `.gitignore` | Exclusions by path |
| `LICENSE` | Blocked on your choice |
| `README.md` | Documentation |
| `meaninggate/__init__.py` | Empty package surface |
| `tests/test_packaging.py` | This unit's assertions |

Nothing else. No application code — `packaging` has none to write.

## What this plan will NOT do without your explicit instruction

Both are repository operations rather than file authorship, both are in Bolt 1's definition of done, and both
are yours to authorise rather than mine to assume.

1. **Rename the trunk `master` → `main`.** The affirmed practice mandates it before the first Construction
   Bolt, because every branching default and the worktree tooling resolve to `main`, and because `master` is a
   term we avoid. It is one command, there is one branch, and no remote exists — so
   it is trivially reversible. I have still not done it.

2. **Bring `six-denial-rates.py` under version control.** `FR12.4` requires the file tracked, and
   `git ls-files` confirms it is not. The affirmed practice says the application source is version-controlled
   "starting now" and that the gap "closes with a commit". I will not commit unasked.

**A sequencing point on the second one:** `FR12.2` and `AC9.5.1` require the pinned-digest commit to be an
ancestor of every commit that *modifies* the reference implementation. Adding an unmodified file to version
control is not a modification, so tracking it now does not violate either — and tracking it *before* Bolt 2
is strictly safer, because an untracked file has no history to protect it at all.

## Open question — the disposable warehouse's path

`Step 4` requires the disposable warehouse file excluded from version control, and the adversarial review found
that **no upstream artifact names that path.** `C3` specifies the table and its columns, never a file location.
Both existing verification scripts create it under the system temporary directory, which is outside the
repository — where the exclusion would be vacuous.

Two readings, and `synthetic-data` (Bolt 4) genuinely owns the decision:

- **Outside the repository** (system temporary directory). Then `packaging` has nothing to exclude, and the
  obligation this design claimed is simply void. Cleanest, and it means a mutated warehouse can never be
  committed because it was never in the tree.
- **Inside the repository**, at a fixed path. Then `packaging` must exclude it — and if the name varies per run,
  only a glob can express it, which collides with `SR-1`'s no-broad-wildcard rule and with the affirmed learning
  that a protective exclusion must be keyed to a directory or glob rather than a filename another requirement
  will change.

**This plan assumes the first** and excludes a conventional path defensively, so that if Bolt 4 chooses the
second the exclusion is already present. That is recorded as an assumption rather than a decision, because it
is not `packaging`'s to make.

## The licence — RESOLVED: Apache-2.0

Nothing upstream named a licence. The affirmed practice requires one "granting the recipient the right to use
the repository" before it is shared outside the team, and records that a repository shared under no licence
conveys no usage grant and so defeats the value `LC-2` exists to deliver — but which licence is a legal posture
no artifact chose, so it was put to the human rather than invented.

**Answered 2026-09-23: Apache-2.0.** Permissive, with an explicit patent grant and a `NOTICE` convention — the
common default for Amazon-originated open source and the more reassuring choice for something a prospective
customer's legal review may read. Step 6 is unblocked: `LICENSE` carries the full Apache-2.0 text verbatim, with
the copyright line naming the holder.

## Plan Approval

Ten steps plus 2a and 8a, seven files, eight tests, the lock re-frozen to include `boto3`.

- Approve Plan
- Revise Plan

[Answer]: Approve Plan

## Repository operations — both authorised 2026-09-23

Both were presented rather than assumed, and both are now approved:

1. **Rename the trunk `master` → `main`.** Authorised.
2. **Bring `six-denial-rates.py` under version control.** Authorised. Safe before Bolt 2's pin: adding an
   unmodified file is not a modification, so `FR12.2` and `AC9.5.1` are untouched, and an untracked file has no
   history protecting it at all.

## Sources

- `../nfr-requirements/tech-stack-decisions.md` — the twenty pins, the interpreter, the configuration placement.
- `../nfr-requirements/security-requirements.md` — `SR-1` through `SR-4`.
- `../nfr-requirements/corrections-register.md` — item 1's resolved cost line, and what is carried.
- `../nfr-design/security-design.md` — the `.gitignore` design decisions and the `SR-2` grep.
- `../infrastructure-design/cicd-pipeline.md` — the eleven checks, of which this plan implements those a
  `packaging` unit can.
- `../../../inception/delivery-planning/bolt-plan.md` — Bolt 1's definition of done, including the amended
  cross-platform clause.
- `../../../inception/units-generation/unit-of-work.md` — U1's implementation notes.
- `aidlc/spaces/default/memory/team.md` — the methodology, the trunk rename, the licence timing, the
  no-coverage-floor position, and the reference-implementation freeze.

## Assumptions & Open Questions

- **A1 — The licence is undecided and blocks Step 6.** See above.
- **A2 — The post-rename module name for the reference implementation is still unknown**, so Step 1's second
  exclusion is a glob. Whoever names that module owes this configuration the name.
- **A3 — Step 3's lock-completeness check reads `requirements.txt` rather than running a clean install.** A
  true clone-and-run check needs a fresh virtual environment and is too slow for the default test run; it is
  Bolt 1's manual confidence check and `NFR9`'s real verification, recorded as `Deferred` in this unit's NFR
  traceability.
- **A4 — No test asserts `DC-1`.** Nothing mechanical can, which is why `SR-1` records it as resting on
  discipline. The `.gitignore` no-wildcard decision is the only measure that helps, and it helps by preserving
  `git status` as a signal rather than by detecting anything itself.
## Testing Contract

```json
{
  "version": 1,
  "methodology": "custom",
  "source": "team",
  "ordering": "For each layer in the confirmed build order we implement the layer and then write and run its own assertions before the next layer begins, except where the expected answer already exists — the reference spike's pinned output, the ground-truth manifest that is the oracle for the governed answer, and the six already-measured reference rates — in which case we write that check first, and the cross-cutting self-verification suite is written last as scope item 6.",
  "scope": "mvp",
  "test_strategy": "standard",
  "project_type": "brownfield",
  "applicable_notes": [
    {
      "layer": "org",
      "text": "We treat tests as a first-class deliverable in every Bolt. The specific\nmethodology (TDD, BDD, ATDD, or classic test-after) is affirmed at\npractices-discovery and recorded in `team.md` under this heading with explicit\n`Methodology` and `Ordering` fields; Code Generation resolves those fields\nindependently from coverage, tooling, and scope notes.\n\nWhen no posture has been affirmed, our default per scope is:\n- **Methodology**: test-after\n- **Ordering**: implement each applicable testable layer, then write and run\n  that layer's tests.\n- `mvp`, `enterprise`, `feature`, `infra`, `classic` add an 80% line-coverage\n  floor and CI execution before merge.\n- `bugfix`, `security-patch` add a targeted regression for the specific\n  bug/vulnerability and require the existing suite to remain green.\n- `express` uses the Minimal strategy: requirement-driven unit tests (one per\n  requirement, with a happy-path floor per component); existing tests remain\n  green.\n- `poc`, `refactor`, `workshop` add no extra new-test floor and require the\n  existing suite to remain green.\n\nThe active `Test Strategy` still applies in every scope and determines test\nvolume/types. Scope floors are additive; they never reduce or replace the\nselected strategy.\n\nBuild and Test verifies defined coverage floors and affirmed quality targets;\nthey may not be weakened to make a step pass.\n\nAffirm a stricter posture in `team.md` if the team commits to one."
    },
    {
      "layer": "team",
      "text": "- **Methodology**: custom\n- **Ordering**: For each layer in the confirmed build order we implement the layer and then write and run its own assertions before the next layer begins, except where the expected answer already exists — the reference spike's pinned output, the ground-truth manifest that is the oracle for the governed answer, and the six already-measured reference rates — in which case we write that check first, and the cross-cutting self-verification suite is written last as scope item 6.\n\n`custom` is the honest value, and it is what the human affirmed (`Q3`): the\ncadence genuinely differs by layer. Most layers are test-after. Some are\ntest-first at no extra cost because their expected values exist before the code\nthat produces them — `VC-1`'s ground-truth manifest is delivered in layer 1, long\nbefore the governed path in layers 3 and 5, and `VC-3`'s tolerance is set against\nfigures the reference implementation produces today. `VC-4` specifies the\nvalidation gate's behaviour in both directions before the gate exists, which is\nspecification-first in shape. Recording `test-after` would misdescribe all three.\n\n- **No numeric coverage floor** (`Q7`). The confirmed verification criteria\n  (`VC-1` through `VC-7`) are our bar instead: they are stronger and far more\n  specific than a percentage. This project's verification risk is not concentrated\n  in unexecuted lines but in four properties — byte-identical reruns, a gate that\n  bites in both directions, a zero diff that is not a tautology, and run-to-run\n  identity of the governed answer. A suite could reach 90% line coverage while\n  getting every one of those wrong. Line coverage may be reported as a number; it\n  is not a gate.\n- **Per-layer assertions are the definition of done.** No layer counts as\n  delivered until its own assertions pass. The validation gate's two-direction\n  behaviour belongs to layer 4's definition of done specifically.\n- **Every gate gets a negative control.** Any check whose value lies in failing\n  when something is wrong is paired with a test proving that it does fail: the\n  validation gate is asserted to reject each seeded violation shape and to accept\n  clean data; the self-verifier is asserted to produce a non-zero diff when fed a\n  deliberately wrong metric definition. A gate with no negative control is\n  unproven however green the suite looks.\n- **A test that asserts a failure is itself a passing test.** We satisfy\n  `VC-4` with a green test whose subject under test is the gate: the gate exits\n  non-zero on a violation fixture and the report names the expected violated\n  shape; it exits zero on a clean fixture. We never satisfy a fail-on-violation\n  requirement by leaving the suite red.\n- **Three violation shapes, asserted independently, plus one clean control.** The\n  register names a denied line with no reason code, patient responsibility typed\n  as a denial, and a service date outside the coverage span. One combined dirty\n  fixture would pass even if two of the three were never detected.\n- **Correctness is verified, never asserted** (`VC-1`), and the diff compares two\n  independent paths. The ground-truth manifest is emitted by the generator from\n  the generative process — it knows what it created as it created it — and never\n  by querying the warehouse through the semantic layer. A manifest produced by the\n  path under test would make the zero diff prove that code equals itself.\n- **Determinism is checked, not described.** Reruns are byte-identical (`TC-7`);\n  the governed answer is identical across repeated runs, asserted in tests\n  (`VC-2`). The reference spike's stdout is pinned by digest, which is what makes\n  it safe to touch that file at all.\n- **Tests are independent and order-free.** No test may depend on being the first\n  to draw from a shared random stream. Until the generator takes its seed\n  per-call, a check over the reference spike runs it as a subprocess rather than\n  importing it, because a fresh interpreter gets a fresh stream.\n- **Tolerance for the six-rate reproduction** (`VC-3`): each rate within plus or\n  minus 2 percentage points of the reference implementation's committed figures,\n  with the descending ordering of the six definitions holding and the spread ratio\n  inside its confirmed band, each asserted separately rather than as one combined\n  check.\n- **Every one of the at least 20 ungoverned iterations is a distinct model call**\n  (`Q4`, `OC-1`). A cache may replay a recorded set of distinct runs for someone\n  who cannot make live calls; it may never manufacture variance that was not\n  observed. Replaying one cached response twenty times is a distribution produced\n  by the cache, not a finding about the agent.\n- **The ungoverned result is a measurement, not an assertion** (`VC-5`, `OC-1`).\n  Each run's answer, run identifier, model, and temperature are recorded to an\n  artifact, and the suite asserts that artifact is well-formed and covers at least\n  the required number of runs. Whether the distribution is non-degenerate is a\n  separately labelled thesis expectation, reported as a finding rather than\n  triaged as a defect — so a well-behaved ungoverned agent yields an honest\n  negative result instead of a red build, and instead of pressure to rig the\n  schema (`VC-7`).\n- **A failed model call is recorded as an error outcome in the distribution, never\n  silently retried away and never dropped.** Discarding failed iterations biases\n  the distribution in the demo's favour, which is exactly the dishonesty `VC-5`\n  and `VC-7` exist to prevent. Retries, where used, are visible in the record.\n- **The everyday test run needs no model access, no credentials, and no\n  spend.** That follows from `LC-2` together with `Q4`: clone-and-run is a\n  confirmed success criterion, and if the default test command made live calls a\n  prospective customer would need their own model access and their own budget to\n  see a green result. The live runs that produce the ungoverned distribution are a\n  separate opt-in, marker-gated command.\n- **Every governed claim resolves to a metric version, a graph path, a policy\n  citation, and a lineage identifier** (`VC-6`) — auditability is a test target,\n  not a narrative.\n- **The ungoverned failure must emerge from a realistically ambiguous schema\n  modelled on real payor naming, never from a rigged trap** (`VC-7`). This is the\n  constraint most easily satisfied dishonestly, and it is deliberately the harder\n  road.\n- **Tooling: `pytest`, pinned exactly** (`Q7`, `TC-2`), configured in\n  `pyproject.toml`. Nothing exists yet: `pytest` is importable only under the\n  ambient Python 3.9.25 and is absent under the Python 3.12.13 interpreter this\n  project targets, and no virtual environment exists. Runner and environment are\n  both created from zero before any test runs.\n- **The active `Test Strategy` is `Standard`** and governs volume and types\n  independently of the methodology above. The pyramid is deliberately flatter here\n  than usual: most of the confirmed success criteria are cross-layer\n  verifications, so the load-bearing tests are integration-shaped by nature.\n  Nobody should later \"correct\" that shape, and Standard volume is not licence to\n  pad with shallow unit tests while the hard assertions go unwritten.\n- **There is no test baseline to protect.** Nothing imports, tests, or references\n  the existing spike, so the brownfield Test Baseline safeguard has no suite to run\n  before changes — which is precisely why the digest pin over that file comes\n  early.\n\n- The six-rate reproduction band is plus or minus 1 percentage point per rate, narrowing the plus-or-minus-2 figure recorded earlier under this heading and in constraint VC-3. The band is a shape sanity check subordinate to the exact diff against the ground-truth manifest, not the correctness oracle: it compares the generated world's rates against the reference world's committed figures, and those two worlds are deliberately different, so the band's centre is not the generated world's true value. (learned 2026-09-22)"
    },
    {
      "layer": "project",
      "text": "- Before trusting an assertion, ask what would make it fail. Comparing one expression against itself in a single process is a tautology however important the property it names. Derive the two sides by independent routes, and where the property is about stability across runs, compare across a fresh interpreter rather than within one. (learned 2026-09-22)"
    }
  ],
  "obligations": {
    "strategy": "standard",
    "strategy_volume": [
      "Five to eight tests per component.",
      "Unit tests plus integration tests for key boundaries.",
      "Add E2E, performance, or security tests when requirements demand them."
    ],
    "scope_floor": [
      "Meet an 80% line-coverage floor.",
      "Run the selected tests in CI before merge."
    ],
    "combination_rule": "Apply every selected-strategy obligation and every scope-floor obligation; neither replaces the other, and a targeted scope regression may add the narrowest necessary test type beyond the strategy default."
  },
  "plan_profile": {
    "methodology": "custom",
    "runner_step": "Verify the existing test runner/configuration and record the exact unit-scoped command.",
    "runner_ready_before_first_test": true,
    "testable_layers": [
      "Data model / database behavior",
      "Repository / data access",
      "Business logic",
      "API / endpoint",
      "Frontend behavior"
    ],
    "steps": [
      "Project structure and production configuration skeleton.",
      "Verify the existing test runner/configuration and record the exact unit-scoped command.",
      "Custom ordering - For each layer in the confirmed build order we implement the layer and then write and run its own assertions before the next layer begins, except where the expected answer already exists — the reference spike's pinned output, the ground-truth manifest that is the oracle for the governed answer, and the six already-measured reference rates — in which case we write that check first, and the cross-cutting self-verification suite is written last as scope item 6.",
      "Implementation and tests - preserve that exact ordering; do not convert it to layer-local TDD.",
      "Environment/build configuration.",
      "Documentation and traceability."
    ]
  },
  "input_sha256": "sha256:3a0af0b1dfe371cb282db81ba92504628a9ab7bd1b03c2d26a227e4642aaa597",
  "contract_sha256": "sha256:f644255a8d1bf18a3e3865d17ca60ffbe6f0cd73dbdddf1ec8265e123e5bb9d9"
}
```
