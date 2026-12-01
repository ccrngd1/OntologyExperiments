# Tech Stack Decisions — unit `synthetic-data`

**This unit adds zero new dependencies.** Everything it needs is already in the 27-pin lock: `duckdb`
for the warehouse, and the standard library for generation and serialization.

Inherited unchanged from `packaging` (Bolt 1):

| Concern | Decision |
|---|---|
| Interpreter | CPython **3.12.13**, floor **3.11** (`TC-1`) |
| Environment | dedicated virtual environment, excluded from version control |
| Lock | **27 exact pins**, full transitive closure (`TC-2`, `TC-3`) |
| Warehouse engine | **`duckdb==1.5.5`**, embedded and file-backed, over DB-API 2.0 (`paramstyle` `qmark`) |
| Tooling | `ruff` at 88 columns, `mypy` over `meaninggate/`, `pytest` |

**The consumed code knowledge base is a stale snapshot.**
`aidlc/spaces/default/codekb/aidlc-trial/technology-stack.md` was reverse-engineered from commit `ace5e59`
and records `duckdb` as **NOT INSTALLED** along with no manifest, no virtual environment, and Python 3.9.25
as the only interpreter. Bolt 1 discharged all four. Restated here for the same reason it was restated for
`foundations`: this stage consumes that file, and a reader taking it at face value would conclude this unit
must still introduce `duckdb`.

---

## D1 — `duckdb` is already settled, verified, and carries two engine-independent rules

**Not a decision this unit makes** — `duckdb==1.5.5` was chosen and verified by execution at Contract
Design, against `ADR-014`'s routing, because three consumer contracts could not be written without naming
what was on the other side. This unit *consumes* that decision.

What it inherits, and must honour, are the **two rules that execution produced** and that are explicitly
**engine-independent** — properties of the relational model and IEEE 754, not DuckDB trivia:

| ID | Requirement | Pass/fail criterion |
|---|---|---|
| NFR1.1 | Money columns are `BIGINT` holding minor units. Never `DOUBLE`, `DECIMAL`, or any float type. | The created table's money column types are `BIGINT`; a `SUM` over one returns an exact integer. |
| NFR1.2 | The generator's load path constructs no free-form SQL and binds every value as a parameter. | A source scan finds no interpolated SQL on the load path; every `execute` passes a parameter sequence (`AC9.2.4`). |

**`NFR1.1` protects a determinism property, not a formatting preference.** Floating-point addition is not
associative, so `SUM` over a float column is **order-dependent** — and the measured row-ordering
instability (21 to 24 distinct orderings in 30 runs at this project's own scale of 5,904 rows over 6 groups)
is exactly the condition that varies the order. The dollars-at-risk metric needs `SUM`, so a float money
column would be a `TC-7` and `VC-2` exposure on the dollar figure specifically. `C3` pins the type here
rather than deferring it with the other column types because deferring it would defer a determinism
property.

**The mandatory `ORDER BY` rule is U5's, not this unit's.** It binds every *compiled query*; this unit
issues DDL and a parameterised load, not analytic queries. Recorded so the omission is visibly deliberate.

---

## D2 — Generation uses the standard library only; `numpy` and `faker` are declined

**Decision.** `random.Random` instances, `dataclasses`, `datetime` and `json` from the standard library.
No generation or fixture library.

| Option | Why declined |
|---|---|
| `numpy` | Its RNG is faster and statistically better, and neither matters here: 4,000 claims is trivially small, and the requirement is **reproducibility**, not statistical quality. It would also make `BR1.3`'s per-entity sub-seed derivation harder to keep stable across versions, since `numpy`'s generator guarantees differ by release. A new pin under `TC-2`/`TC-3` needs a real justification and speed is not one at this scale. |
| `faker` | Exactly the wrong tool. `faker` generates values that look **plausibly real** — which is the opposite of `FR1.8` and `US9.6`, where every value must be **plainly invented**: NPIs that fail a Luhn check, names from a curated invented list, identifiers carrying a recorded synthetic prefix. Using `faker` would actively fight `NFR12.2`–`NFR12.4` and would raise exactly the risk (`R-7`) that the synthetic world is mistaken for real data. |
| stdlib only | **Chosen.** `random.Random` is seedable per instance, which is precisely what `BR1.2` requires, and its sequence is stable across CPython versions for a given seed. |

| ID | Requirement | Pass/fail criterion |
|---|---|---|
| NFR11.1 | This unit declares **no new dependency**; `requirements.txt` is unchanged by it. | The 27-pin lock is byte-identical before and after this unit lands. |
| NFR1.3 | Generation draws only from `random.Random` instances constructed from an explicit seed. | No module-level `random.*` call anywhere in the unit; a source scan plus `AC9.3.5`'s 1,000-prior-draws test. |

**`faker`'s rejection is the substantive one here**, and it is worth stating at length because reaching for
it is the obvious move for anyone asked to build synthetic data. This project needs synthetic data whose
*schema* is realistic and whose *values* are obviously not — a combination `faker` is built to invert.

---

## D3 — Sub-seed derivation must be stable across interpreter runs

**Decision.** Per-entity sub-seeds derive from a **`hashlib`-based** function of the root seed and the
entity's own identity string. **Never Python's built-in `hash()`.**

**Why this needed deciding rather than deferring.** `BR1.3` requires per-entity randomness stable in
`(root_seed, entity_identity)` and independent of generation order. The obvious implementation is
`random.Random(hash((seed, identity)))` — and it is **wrong**: `hash()` over a `str` is randomised per
process by PYTHONHASHSEED, so two runs of the same seed would produce different worlds. That would break
`TC-7` and `NFR1` silently and intermittently, which is the worst failure shape this project has.

`hashlib.blake2b` (or `sha256`) over a canonical `f"{seed}:{identity}"` encoding is deterministic across
processes, platforms and interpreter versions.

| ID | Requirement | Pass/fail criterion |
|---|---|---|
| NFR1.4 | Sub-seed derivation is deterministic across processes and never uses Python's built-in `hash()`. | A source scan finds no `hash(` on any generation path; **and** two subprocess runs at the same seed with **different** `PYTHONHASHSEED` values produce byte-identical output. |

**That second half is the real test.** Asserting determinism within one process would pass against a
`hash()`-based implementation, because the randomisation is per-process. The check must cross a process
boundary *with a deliberately different hash seed* — which is the project's own recorded learning that a
stability property must be compared across a fresh interpreter rather than within one.

---

## D4 — Serialization is stdlib `json` with the pinned settings

**Decision.** `json` from the standard library, with `ensure_ascii=True`, `sort_keys=True`, separators
pinned to `(",", ":")`, `"\n"` newlines, trailing newline — exactly as `C6` fixed for the run record and
`C4` fixes for the manifest.

**Why no schema library.** `pydantic` or `attrs` would validate field-level shapes, and the manifest's
load-bearing invariants are *relationships* — `unrounded_value == repr(numerator / denominator)`, and
completeness against the set of definitions being verified. Neither is a field-level constraint, so a schema
library would add a pin and check the easy half.

| ID | Requirement | Pass/fail criterion |
|---|---|---|
| NFR1.5 | Byte-identical reruns: two runs at the same seed produce identical manifest bytes and identical warehouse contents. | Two full generations at one seed, compared byte for byte (`TC-7`, `NFR1`, `AC5.1.5`). |
| NFR12.6 | No JSON float in the manifest. | A produced manifest is scanned for float-typed values. |

**`NFR1.5` is why `repr()` is the recorded form for an exact value.** `repr()` of a float is the shortest
string that round-trips to the same IEEE 754 double and is deterministic for a given value, so it is
simultaneously byte-stable (what `TC-7` needs) and exactly comparable (what the zero diff needs). A
truncated decimal expansion would satisfy neither.

---

## What this unit does NOT decide

| Not here | Owner |
|---|---|
| `rdflib` / `pyshacl` versions — still unpinned in the lock's declared-but-not-pinned list | U4's NFR Requirements |
| The mandatory `ORDER BY` rule and the no-arithmetic-in-SQL rule | U5's compiler; this unit issues no analytic query |
| The six definitions' eligibility logic | U5's registry — though `W1` must *consume* it, see `functional-spec.md` A3 |
| The warehouse file's location | Code Generation for this unit; `packaging`'s `.gitignore` covers both options |
| Any CI runner | stage 23 |

---

## Sources

- `../functional-design/rules.md` — `BR1.1`–`BR1.3`, `BR1.10`, `BR2.4`, `BR4.6`.
- `../functional-design/functional-spec.md` — `W1`, `W2`, `W4`; assumption `A1` on the sub-seed function,
  which `D3` resolves.
- `../../../inception/contract-design/contract-summary.md` — `C3`'s money column types and the two
  engine-independent rules, `C4`'s serialization settings and completeness check; the recorded DuckDB
  verification.
- `../../../inception/contract-design/engine-verification.py` — the committed evidence for the ordering
  instability and the `inf`/`nan` division behaviour.
- `../../packaging/nfr-requirements/tech-stack-decisions.md` and `requirements.txt` — the inherited
  interpreter, environment and 27-pin lock including `duckdb==1.5.5`.
- `../../foundations/nfr-requirements/tech-stack-decisions.md` — the stdlib-only precedent and the
  no-new-pins discipline.
- `../../../inception/requirements-analysis/requirements.md` — `FR1.6`, `FR1.8`, `NFR1`, `NFR11`, `NFR12`.
- `../../../inception/user-stories/stories.md` — `AC5.1.5`, `AC9.2.4`, `AC9.3.1`–`AC9.3.5`, `AC9.6.*`.
- `aidlc/spaces/default/codekb/aidlc-trial/technology-stack.md` — consumed as this stage requires, and
  recorded above as a **stale snapshot** superseded by Bolt 1.
- `aidlc/spaces/default/memory/team.md` and `project.md` — the owned-randomness rule, the no-JSON-float
  learning, the mandatory-`ORDER BY` learning (U5's), `TC-2`, `TC-3`.

## Assumptions & Open Questions

- **A1 — `D3` resolves `functional-spec.md`'s `A1`** (the sub-seed derivation function) by naming
  `hashlib` and forbidding `hash()`. This is a real defect avoided rather than a style preference:
  `hash()` over a `str` is per-process randomised, so the obvious implementation would break `TC-7`
  intermittently and only across process boundaries — the hardest failure shape to notice.
- **A2 — RESOLVED by execution.** The claim is now evidence, committed as
  `seed-stability-verification.py` in this directory, which exits non-zero if any of it stops reproducing.
  Measured under Python 3.12.13 with `PYTHONHASHSEED` set to `1` and `2`:
  built-in `hash('claim-0001')` returned **-3172991151209873675** and **-794970058434345834** — different
  values, as `D3` warns; `blake2b` over the same input returned **11635067130330302063** in both; and
  `random.Random(42)` produced an identical sequence in both. So the RNG is not the risk and the sub-seed
  derivation is, exactly as `D3` states. No credentials, no network, no spend.
- **A3 — `random.Random`'s sequence stability across CPython versions is assumed, not verified.** The
  Mersenne Twister implementation has been stable for many releases and the standard library documents the
  guarantee, but `NFR1.5` is only exercised on 3.12.13 here. A future interpreter bump should re-run the
  byte-identity check rather than assume it.
- **A4 — the curated invented-name list does not exist yet** and needs a recorded collision review
  (`NFR12.4`). Code Generation's, and it carries a human-judgement element.
- **A5 — one platform.** Linux, CPython 3.12.13.
