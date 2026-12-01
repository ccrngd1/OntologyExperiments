# CI/CD Pipeline — unit `synthetic-data`

**There is no CD and no CI service**, unchanged from `packaging` and `foundations`. Distribution is the
repository (`Q9`); the affirmed practice records that "there is no continuous integration and nothing gates
a merge today — the checks we adopt run locally." Whether CI is adopted at all remains stage 23's call.

So this is the **set of checks `synthetic-data` contributes**, runnable by one operator today and adoptable
by a runner later without reinterpretation.

This unit's list is the largest in the project, and the reason is structural rather than a matter of size:
`synthetic-data` is the only permitted data source (`DC-1`), it builds `VC-1`'s correctness oracle, it builds
the table model-authored SQL executes against, and it is where `TC-7`'s determinism either holds or does not.
Four of the five confirmed success criteria route through it.

**None of these checks needs a credential, makes a network call, or spends anything.** Three of the four
components are pure computation; the fourth touches only a local file.

---

## The checks this unit contributes

| # | Check | Mechanism | In `pytest`? | Requirement |
|---|---|---|---|---|
| **Determinism** | | | | |
| 1 | The sub-seed primitive's properties still hold | `python .../nfr-requirements/seed-stability-verification.py` | **No — a script** | `NFR1.4` |
| 2 | Two generations at one seed are byte-identical, world and manifest | two full runs compared byte for byte | Yes | `NFR1.5`, `AC5.1.5` |
| 3 | Byte-identical **after 1,000 draws have been consumed from the global stream** | prior draws, then generate, then compare against a fresh process | Yes | `AC9.3.5` |
| 4 | No `hash(` on any generation path | AST scan | Yes | `NFR1.4` |
| 5 | **NEGATIVE CONTROL for 2**: a deliberately altered seed produces a *different* world | generate at seed+1, assert the bytes differ | Yes | `NFR1.5` |
| 6 | No module-level mutation of process-global random state at import | subprocess import, compare global RNG state before and after | Yes | `AC9.3.2` |
| **The oracle's independence** | | | | |
| 7 | The emitter's import closure reaches neither warehouse nor semantic layer | AST import-graph walk from the emitter as root | Yes | `AC9.1.1` |
| 8 | After manifest production in a **fresh subprocess**, no such module key is in `sys.modules` | subprocess plus `sys.modules` inspection | Yes | `AC9.1.2` |
| 9 | **The generator imports nothing from U5** | import-graph walk from the generator as a **second root** | Yes | `NFR3.1` via `D2` |
| 10 | **NEGATIVE CONTROL for the whole of `VC-1`**: changing one definition's rule in **U5 only** produces a **non-zero** diff | mutate a U5 definition in a scratch copy, run the diff, assert it fails | Yes | `D2` |
| **Manifest integrity** | | | | |
| 11 | No JSON float in a produced manifest | scan for float-typed values | Yes | `NFR12.6` |
| 12 | `unrounded_value == repr(numerator / denominator)` for every non-zero denominator | recompute and compare, exactly | Yes | `NFR3.3` |
| 13 | A definition with a zero denominator has `unrounded_value` null and `undefined_reason` set | fixture with an empty population | Yes | `NFR3.3`, `C4` |
| 14 | A manifest **missing a definition** fails loudly on read | remove one entry, assert the reader raises naming it | Yes | `NFR3.3` |
| 15 | **NEGATIVE CONTROL for 14**: a complete manifest reads cleanly | the unmodified manifest | Yes | `NFR3.3` |
| 16 | All four `FR1.4` values present | assert rate, dollar figure, root cause, accountable party | Yes | `AC5.1.4` |
| 17 | `field_count` equals the manifest's actual field count | count and compare | Yes | `AC3.1.1` |
| **The generated world** | | | | |
| 18 | Every entity type present at or above its minimum, and **all six denominators non-empty** | assert per type and per definition | Yes | `AC5.1.1` |
| 19 | **NEGATIVE CONTROL for 18**: a parameter set that would empty a denominator fails the run | deliberately degenerate parameters, assert the `Degenerate` path | Yes | `BR1.4` |
| 20 | Exactly one cohort member absent, **and its contract terms require notice** | assert both halves | Yes | `AC5.1.2` |
| 21 | Several provider tax identifiers roll up to one parent | assert a parent with >1 child | Yes | `AC5.1.3` |
| 22 | Every NPI **FAILS** a real Luhn validation | run a Luhn validator over all of them | Yes | `NFR12.3` |
| 23 | **NEGATIVE CONTROL for 22**: the Luhn validator **accepts** a known-valid NPI | a published valid check-digit example | Yes | `NFR12.3` |
| 24 | Every member and subscriber identifier carries the recorded synthetic prefix | assert the prefix | Yes | `NFR12.2` |
| 25 | Every payor, health-system and provider name is a member of the curated list | set membership | Yes | `NFR12.4` |
| 26 | No generation path reads a file, opens a socket, or imports a data fixture | AST scan plus a guarded run | Yes | `NFR12.1` |
| **The warehouse** | | | | |
| 27 | One wide table, both grains present, at least one value-determined column | inspect the created schema | Yes | `AC6.1.1` |
| 28 | Money columns are `BIGINT`; a `SUM` over one returns an exact integer | inspect types, then sum | Yes | `NFR1.1` |
| 29 | **No column** for the authorization request, the contract notice term, or the tax-identifier-to-parent relation | assert the column set excludes all three | Yes | `AC7.3.5`, `BR4.7` |
| 30 | Every column has exactly one register row; no column absent; every `ambiguity_class` in the enumerated set | compare register against schema | Yes | `AC6.1.2` |
| 31 | The schema dump carries names and types only — no definitional content | search the dump | Yes | `AC6.1.4` |
| 32 | The load path binds every value; no interpolated SQL | AST scan for f-string/`%`/`.format`/`+` in SQL construction | Yes | `NFR12.11`, `AC9.2.4` |
| **Confinement** | | | | |
| 33 | The five settings are **resolved** on the live connection | assert the resolved state, not the calls made | Yes | `NFR12.7` |
| 34 | **NEGATIVE CONTROL for 33**: `lock_configuration` is applied **last** — a subsequent setting is refused | attempt a sixth setting after locking, assert refusal | Yes | `NFR12.7` |
| 35 | `COPY TO` fails on the confined connection | negative assertion | Yes | `NFR12.8` |
| 36 | `read_csv` over an arbitrary path fails | negative assertion | Yes | `NFR12.8` |
| 37 | Filesystem `glob` fails | negative assertion | Yes | `NFR12.8` |
| 38 | `INSTALL` fails | negative assertion | Yes | `NFR12.8` |
| 39 | **A temp view still works on a confined connection** | create and query one | Yes | `NFR12.9` |
| 40 | The register is unreachable from the ungoverned path | import-graph walk, `AC9.2.1` in reverse | Yes | `NFR4.1` |
| **Violation fixtures** | | | | |
| 41 | Each of the three shapes is produced **independently**, one per world | three separate tests | Yes | `AC9.7.1`, `AC9.7.3` |
| 42 | The injector's record has **exactly one** member and matches the shape requested | assert the record, not the gate's view | Yes | `AC9.7.2` |
| 43 | **NEGATIVE CONTROL / clean control**: the clean world carries an **empty** injected set | assert no violation recorded | Yes | `BR3.2` |

**Forty-three checks, seven of them negative controls** (5, 10, 15, 19, 23, 34, 43). The affirmed practice
requires a control for any check whose value lies in failing, and this unit has more such checks than any
other because almost everything it produces is evidence rather than behaviour.

---

## The three checks that matter most, and why

**Check 10 is the most important check in the project.** It is the negative control for `VC-1` itself:
mutate one of the six definitions **in U5 only**, and the manifest-versus-semantic-layer diff must go
non-zero. If it stays zero, the two sides are the same code and the zero diff was proving that code equals
itself — the exact tautology `D2` exists to prevent. **This check was unwritable before `D2`**, because
without the no-U5-import constraint there would be no second implementation to diverge from.

It is also the check most likely to be quietly deleted as "a test that breaks when you edit a definition".
Recorded here so that nobody does.

**Check 34 is a guard on a guard, and it tests ordering rather than presence.** Asserting the five settings
are *configured* would pass against an implementation that applied `lock_configuration` first and had every
subsequent setting silently refused. The only way to test the ordering is to attempt a sixth setting *after*
locking and assert it is refused — which proves the lock is live and therefore that it ran last.

**Check 3 is the real content of `AC9.3.5`**, and it is stronger than it looks. Asserting determinism in a
fresh process would pass against a generator that consumed from the global stream, because a fresh process
has a fresh stream. Consuming 1,000 global draws *first* is what makes the check bite — and it is the same
across-a-process-boundary discipline that caught the `hash()` defect.

---

## What must never be in this unit's checks

| Never | Why |
|---|---|
| A live model call, or any network access | `NFR8`, `LC-2`. This unit makes no model call at all; three of four components are pure computation |
| A credential | Nothing here reads one |
| A hand-written data fixture standing in for generated data | `BR1.8`, `DC-1`. The invalid worlds come from the injector, not from files |
| Assertions against a committed warehouse | It is deliberately disposable (`NFR12.10`); tests use a temporary path |
| A coverage threshold | **Settled by the human on 2026-09-24**: no numeric floor; `VC-1`–`VC-7` are the bar and line coverage may be reported but never gates |
| Renaming, clarifying or linting a warehouse column to make a check pass | `BR4.4`. If a naming check flags the wide table, the check is wrong and the table is right |

**The last row is the one with teeth.** A future contributor adding a naming lint that flags `DNL_FLG` or
`PROV_TIN` would be "fixing" the demonstration's premise. `packaging` already excludes the reference
implementation from lint for a related reason; the warehouse columns need the same protection and it is a
rule rather than a configuration, because they live in generated DDL rather than in a file.

---

## What `synthetic-data` must ship for these to be runnable

1. The four components, with **the generator holding its own inline eligibility logic** (`D2`) — check 10
   is unwritable otherwise.
2. The curated invented-name list, with its collision review recorded — check 25 has nothing to assert
   against until it exists.
3. `tests/synthetic_data/` mirroring the package tree.
4. Nothing else. No new dependency (`NFR11.1`).

---

## Sources

- `../nfr-design/security-design.md` — `D1`–`D6`; checks 9, 10, 33–39 are the assertions those designs claim
  to be checkable, made explicit.
- `../nfr-design/logical-components.md` — the four isolation assertions that become checks 7, 9, 26, 40.
- `../nfr-requirements/security-requirements.md` — the twenty-three requirements cited in the last column.
- `../nfr-requirements/tech-stack-decisions.md` — `D1`–`D4`, and `D3` which check 1 and check 4 enforce.
- `../nfr-requirements/seed-stability-verification.py` — check 1.
- `../functional-design/rules.md` — `BR1.1`–`BR4.8`.
- `../functional-design/functional-spec.md` — `W1`–`W5`, and the `Degenerate` state check 19 exercises.
- `../../packaging/infrastructure-design/cicd-pipeline.md` and
  `../../foundations/infrastructure-design/cicd-pipeline.md` — the stage-23 framing and the
  script-versus-collected-test distinction, both inherited.
- `../../../inception/contract-design/contract-summary.md` — `C3`, `C4`, `C5`, and `AC9.2.4`'s binding rule.
- `aidlc/spaces/default/memory/team.md` — the every-gate-gets-a-negative-control rule, the three-shapes
  rule, and the no-credentials-in-the-default-run rule.
- **the human's decisions of 2026-09-24** — the `OQ1` sign-off (check 30's cited sources) and the
  coverage-floor resolution (the "never" table).

## Assumptions & Open Questions

- **A1 — check 10 needs a scratch copy of U5's definitions to mutate**, and U5 does not exist yet. The check
  is specified now because `D2` is what makes it possible and because specifying it later risks it never
  being written. It becomes runnable when U5 lands, and until then it is a **recorded obligation on Bolt 6**
  rather than a check that silently does not exist.
- **A2 — check 25 has nothing to assert against yet**: the curated invented-name list is Code Generation's
  to author, with a recorded collision review that carries a human-judgement element like `AC6.1.3` did.
- **A3 — checks 35–38 assert DuckDB-specific failure modes.** `packaging` verified all four against
  `duckdb==1.5.5`; if the engine is ever revisited, these four are the checks that must be re-run rather
  than assumed, because they are the only ones in this list that depend on engine behaviour rather than on
  the relational model.
- **A4 — check 2's byte-identity is asserted over the manifest and the generated world, not the DuckDB
  file.** A database file may legitimately differ byte-wise between runs (page layout, internal ordering)
  while containing identical data. `TC-7` binds *generation*, so the manifest and the world are the right
  subjects; asserting over the file would be a flaky check dressed as a strict one.
- **A5 — whether any of these joins a `pytest` default run is stage 23's call**, as for the two prior units.
  Checks 2–43 are ordinary collected tests; check 1 is a script, consistent with the project's four existing
  evidence scripts.
