# Logical Components — unit `verification`

This unit has two domain components (`components.md`):

- `SelfVerificationSuite`, which checks the other units' outputs and assembles `C15`;
- `ReferenceDenialRateSpike`, the frozen reference script, absorbed and pinned.

Both land under a new package, `meaninggate/verification/`. The functional design names that package
(`BR1.2`, `BR9.3`, and `entities.md`'s `post_rename_path`). `tests/verification/` holds the suite side,
and `tests/` mirrors the package, per the team's code style. Nothing here is a service or a process. It
is a library that U9 calls once per run, plus the test-suite checks that no other unit's tree covers.

## Component inventory

### `meaninggate/verification/` — runtime (what U9 calls)

| Module | One concept | Design item | Commit |
|---|---|---|---|
| `__init__.py` | The lazy public surface (PEP 562), with a literal `__all__` and a drift guard against the export mapping. It never imports a submodule eagerly, and never names the reference module | `SD4` | 1, then grown in 2 |
| `reference_output.py` | `PinnedReferenceOutput` and its one literal value: digest, rates as decimal strings, denominators, ordering, spread, band, interpreters, pristine blob, both paths | `SD1`, `SD11` | 1 |
| `catalogue.py` | `CheckIdentifier` (declaration order is catalogue order), `ThesisOutcome`, `CARRIES_A_VERDICT`, `ALLOWED_STATES`, and the two row tuples by mode | `SD7` | 2 |
| `report.py` | `CheckResult`, `VerificationReport`, `CheckResultRefused`, `Finding`, `refuse_malformed_row`, and `settle`, the unit's one `derive_check_state` site | `SD7` | 2 |
| `request.py` | `VerificationRequest`, `GovernedClaimPathHandles`, and the `GovernedAnswerView` and `GovernedClaimView` protocols, declared here so that nothing imports `meaninggate.harnesses` | `SD4`, `SD7` | 2 |
| `provenance.py` | `ClaimProvenance`, `ClaimSetSignature` and `canonical_text` | `SD10` | 2 |
| `claim_path.py` | `GovernedClaimPathEvaluation`: one model-free evaluation through U5 and U4, and its verified provenances | `SD9`, `SD10` | 2 |
| `manifest_comparison.py` | `ENVELOPE_FIELDS`, `ManifestFieldAccounting`, and the answer-field and six-definition comparisons | `SD9` | 2 |
| `gate_checks.py` | The three gate rows: four small worlds through U3's injector, and a branch on `outcome_kind` only | `SD7` | 2 |
| `reference_shape.py` | The shape row in `Fraction` arithmetic, and `CALIBRATED_CLAIM_COUNT` | `SD11` | 2 |
| `record_integrity.py` | `record_integrity_findings`, used for both the full-run record and the scoring record | `SD12` | 2 |
| `evaluation_results.py` | This unit's `C14` reader (its own literal field lists), `EvaluationResultsMalformed`, and the results row | `SD12` | 2 |
| `distribution.py` | `DistributionObservation`, the `W3` computation, the two expectation literals, and the thesis outcome | `SD8` | 2 |
| `verifier.py` | `verify_full_run` and `verify_model_free`: the `W1` and `W2` sequences, assembly in catalogue order, and progress | `SD7`, `SD14` | 2 |
| `reference_six_denial_rates.py` | The reference script, renamed with a byte-identical move. It is excluded from every scan and import **by its recorded path**, and it is never imported | `SD1` | 2 |

### `tests/verification/` and `tests/` — suite side

| Module | One concept | Design item | Commit |
|---|---|---|---|
| `tests/verification/__init__.py` | Empty package marker | — | 1 |
| `tests/verification/_static_scan.py` | The one shared AST scanner (`D6`). Not collected | `SD3` | 1 |
| `tests/verification/_git.py` | The one read-only git helper (`D3`), and the scratch-repository builder with its throwaway identity | `SD1` | 1 |
| `tests/verification/test_reference_pin.py` | Digest, one path, constants from stdout, drift guards, perturbation, never-imported, ancestry. The comment check is added in 2 | `SD1` | 1, then 2 |
| `tests/verification/_children.py` | The one child-interpreter helper (`D8`): inherited environment, `-B`, and the pytest flags | `SD13` | 2 |
| `tests/verification/negative_control_register.py` | The register table, `SUITE_SPAWNING_NODE_IDS`, and the loader. Not collected | `SD6` | 2 |
| `tests/verification/test_*.py` | One module per concern: structure, register, manifest identity, correctness, identity, gate, shape, records, results, distribution, report, progress, independence | `SD2`–`SD14` | 2 |
| `tests/conftest.py` | The `--shuffle-seed` hook (`D1`), inactive without the option | `SD13` | 2 |
| `tests/order_independence.py` | The order command (`D2`), with two seed literals. Not collected | `SD13` | 2 |

### Outside this unit, changed by this unit

| Site | Change | Design item |
|---|---|---|
| `meaninggate/synthetic_data/generator.py` | The one `record_root_cause` call gains two identity arguments, plus the `ROOT_CAUSE_RELATION` literal. Decided `Q2`: one line records the resolved claim count | `SD2` |
| `meaninggate/synthetic_data/manifest.py` | Three fields in `MANIFEST_TOP_LEVEL_FIELDS`, the dataclass, the payload and the reader, plus `manifest_identifier` in `close()` | `SD2` |
| `tests/synthetic_data/test_manifest.py` | One edited call, plus the new identity tests | `SD2` |
| `pyproject.toml` | The four reference exclusions removed. `force-exclude` and `aidlc/**` kept | `SD1` |
| `tests/test_packaging.py` | Two expiring guards deleted, and one path re-keyed to the post-rename location | `SD1` |

That is 15 runtime modules, including `__init__.py` and the renamed reference, 9 suite-side entries,
and 5 external sites.

## Boundaries

```mermaid
flowchart LR
    U9["U9 runner"] -->|"VerificationRequest"| V["verifier.py"]
    V --> MC["manifest_comparison.py"]
    MC -->|"read, expected_definitions"| M[("U3 ground-truth manifest")]
    V --> CP["claim_path.py"]
    CP -->|"compute"| X["U5 executor"]
    CP -->|"conclude, cite"| T["U4 traversal"]
    V --> GC["gate_checks.py"]
    GC -->|"clean and single-shape worlds"| INJ["U3 injector"]
    GC -->|"validate"| G["U4 gate"]
    V --> RI["record_integrity.py"]
    RI -->|"read"| S[("U2 store: run records")]
    V --> ER["evaluation_results.py"]
    ER -->|"own reader"| F[("C14 results file")]
    V --> D["distribution.py"]
    D -->|"extract_rate"| AE["U2 answer_extraction"]
    V --> RP["report.py"]
    RP -->|"derive_check_state"| OV["U2 output_vocabulary"]
    V -->|"VerificationReport C15"| U9
    SH["reference_shape.py"] --> RO["reference_output.py"]
    TP["test_reference_pin.py"] -->|"subprocess by path"| REF["reference_six_denial_rates.py"]
    TP --> RO
```

**Text fallback.**

- U9 hands `verifier.py` one `VerificationRequest`, and gets back one `C15` `VerificationReport`.
- `manifest_comparison.py` reads U3's manifest through U3's reader.
- `claim_path.py` computes through U5's executor, and concludes and cites through U4's traversal.
- `gate_checks.py` builds small worlds with U3's injector and runs U4's gate on them.
- `record_integrity.py` reads run records through U2's store.
- `evaluation_results.py` reads the `C14` file with this unit's own reader.
- `distribution.py` extracts rates only through U2's `extract_rate`.
- `report.py` takes every state from U2's `derive_check_state`.
- The shape row reads its figures from `reference_output.py`.
- Only the pin test touches the reference script, and only as a subprocess by path.

| Boundary | What crosses it | What never crosses it |
|---|---|---|
| U9 → this unit | Paths, the generation request, U5 and U4 handles, zero to three `C16` answers read through this unit's protocols, `report_progress` | A model client, a harness object, a credential |
| This unit → U3 | A read of the manifest, and an injector request at `gate_fixture_seed` | Any call that produces a manifest (`BR1.2`) |
| This unit → U4 and U5 | Typed calls: `compute`, `conclude_from_absence`, `resolve_policy_citation`, `validate` | A query string, an SQL fragment, a predicate |
| This unit → U2 | A store read, `extract_rate`, `completed_run_invariant_errors`, `derive_check_state` | An append or a close: this unit writes no record |
| This unit → disk | Nothing. The runtime writes no file (`NFR9.1`) | — |
| This unit → U9 | One `C15` report: printable-ASCII rows, formatted figures, the distribution, and the thesis outcome | Model prose, provider messages, a single ungoverned run offered as the result |
| Suite → git | Read-only plumbing through one helper | A command that writes the index or the object store |
| Suite → child interpreters | `-B`, `-p no:cacheprovider`, `--basetemp` under `tmp_path`, and the inherited environment | A rebuilt environment that would disarm check 61's guard |

## Failure domains

| Failure | Contained where | What survives |
|---|---|---|
| A manifest that is absent, malformed, version-mismatched, incomplete or inconsistent | U3's reader raises, and the error propagates to U9 (`SD9`) | Nothing is reported. A partial report without its oracle would be worse than none |
| A run record that is absent, malformed or version-mismatched on a full run, or a present but malformed scoring record | U2's store raises, and the error propagates | Nothing is reported |
| An absent scoring record while a results file is present | Tested with `Path.exists()` first, and the results row is `FAIL` (`SD12`) | Every other row |
| A structural defect in the results file | `EvaluationResultsMalformed`, which propagates | Nothing is reported, by `C14`'s policy |
| `ExecutionError` or `TraversalError` on the claim path | Propagates as fatal (`BR1.3`) | Nothing is reported |
| A gate `VALIDATION_ERROR` | `validation_gate_could_not_run` is `FAIL`, and the two gate rows are `SKIPPED` | Every other row |
| A gate exception | Propagates as fatal. It is never caught | Nothing is reported |
| Any row's comparison differs | That row is `FAIL` | Every later row still runs (`W1`) |
| A malformed row, meaning a code defect in this unit | `CheckResultRefused` at construction | Nothing is reported. It is a programmer error, and the register classifies it |
| A missing or shallow git history, or git not on `PATH` | The ancestry test skips, naming the cause (`SD1`) | Every other suite check |
| A register child that hangs or recurses | Refused before start by `SUITE_SPAWNING_NODE_IDS`, and otherwise bounded by the child timeout | The parent's other tests |

## Blast radius

- **Changing `reference_output.py`** changes the shape row's figures. The digest test's stdout parse
  and the drift guards against U3 fail first. They are two independent routes, so an edit to one copy
  cannot pass.
- **Editing the renamed reference script** in any way that moves stdout fails the digest. Editing it
  before commit 1 fails the ancestry check. After commit 2, only a digest-green edit survives.
- **Changing `catalogue.py`** changes the report's row set for U9. The register's enumerated universe
  changes with it, so a new row fails `BR10.2` until it has an entry and a control.
- **Adding an exception class anywhere in `meaninggate/`** fails the register until it is classified.
  That is intended: `AC9.4.2`'s point is that a new gate cannot ship unclassified.
- **Changing `_static_scan.py`** affects about ten scans at once. Every scan has a planted control, so a
  weakened walker turns at least one control red. The function-local and `else`-branch controls cover
  the two cheapest mistakes.
- **The U3 change (`SD2`)** changes the manifest's bytes. Byte-identity across reruns still holds,
  because every new field is deterministic. U3's determinism tests compare two fresh generations, not a
  pinned digest, so they stay green. `SD9`'s accounting fails loudly if the count and the list
  disagree.
- **`tests/conftest.py`** runs for every pytest invocation in the repository. It does nothing without
  `--shuffle-seed`, which is why the default selection and check 61 are unaffected.

## Shared resources

| Resource | Shared with | Why |
|---|---|---|
| `PINNED_REFERENCE_OUTPUT` | The shape row, the pin test, and the drift guards against U3 | One literal source for the figures (`BR8.3`) |
| `derive_check_state` and `CheckState` | U9, and U2's output vocabulary | One token vocabulary for every row (`C8`) |
| `extract_rate` | U6's harnesses | One extractor, so the verifier and the harness recover the same figure (`BR6.3`) |
| U3's `read()` and the injector | U5's correctness tests, and U4's gate tests | The oracle and the fixture worlds have one producer |
| `completed_run_invariant_errors` | U2 and U7 | One statement of `C6`'s completed-run invariants |
| `_static_scan.py` | Every structural check in `tests/verification/` | One walker, so a scan's scope cannot differ from its sibling's (`D6`) |
| `SUITE_SPAWNING_NODE_IDS` | Check 61 (U6) and U8's two spawning tests | The one list that keeps the register child from recursing (`NFR13.6`) |
| The inherited child environment | Check 61's `sitecustomize` guard | A guard armed in the child stays armed in the grandchild (`D8`) |

## Isolation strategy

- **No path to the thing measured.** No module in this unit imports `meaninggate.harnesses`, a model
  client, `boto3` or `duckdb`, or reads a clock. `C16` is read through protocols this unit declares
  (`SD3`, `SD4`). The static half is scoped to this unit's own trees, and the fresh-interpreter half
  proves that nothing is constructed.
- **The reference implementation is quarantined by path.** It is excluded from every scan and every
  import walk by its two recorded paths, never by a filename pattern, and it only ever runs as a
  subprocess.
- **No file is written at runtime.** Suite children write only under `tmp_path`, and leave no cache.
- **No global state.** No module-level mutable object and no import-time side effect. The shuffle owns
  its `random.Random`.
- **The live path is marker-gated.** The default selection makes no model call, and check 61 proves it
  with sockets refused.

## Sources

- `./security-design.md`: `SD1`–`SD14`.
- `./../nfr-requirements/security-requirements.md`, `./../nfr-requirements/tech-stack-decisions.md`.
- `./../functional-design/functional-spec.md`, `./../functional-design/rules.md`,
  `./../functional-design/entities.md`.
- `<record>/inception/domain-design/components.md`: `SelfVerificationSuite`, `ReferenceDenialRateSpike`.
- `<record>/inception/units-generation/unit-of-work.md`: U8 and U9 (`runner`).
- `<record>/inception/contract-design/contract-summary.md`: `C4`, `C6`, `C8`, `C14`, `C15`, `C16`.
- `<record>/construction/refusal-evaluation/nfr-design/logical-components.md`: the shape this document
  follows.
- **Built source read:** `meaninggate/*/__init__.py` (the lazy-surface pattern),
  `meaninggate/synthetic_data/manifest.py`, `generator.py`, `meaninggate/ontology/gate.py`,
  `meaninggate/semantic_layer/executor.py`, `meaninggate/foundations/run_record.py`,
  `tests/test_packaging.py`, `pyproject.toml`.

## Assumptions & Open Questions

- **`Q1` and `Q2` were decided** (option A, 2026-09-28): `generator.py`'s claim-count line and
  `SD5`'s construction list follow it.
- **Module boundaries inside `meaninggate/verification/` are this stage's proposal.** Code generation
  may merge two modules whose concept turns out to be one. It may not merge `report.py`'s `settle` into
  a check module, because the single-site scan depends on it.
- **`meaninggate/runner/` is U9's expected package name**, taken from the unit name `runner`. `SD4`'s
  reverse import rule uses it, and U9's design confirms it.
