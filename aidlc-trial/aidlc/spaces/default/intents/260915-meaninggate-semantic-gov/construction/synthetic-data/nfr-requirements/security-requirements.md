# Security Requirements — unit `synthetic-data`

**This unit is where `DC-1` actually lives.** Every other unit inherits the no-real-data constraint as a
prohibition; `synthetic-data` is the only permitted *source* of data in the repository, so it is the only
place the constraint can be satisfied rather than merely respected.

It is also the unit that builds the one artifact **model-authored SQL is executed against**. The ungoverned
harness gets a general query tool over this warehouse, which makes the warehouse's confinement a real
security boundary rather than a theoretical one.

There is no authentication and no authorization model: nothing is deployed, nothing listens, one operator
(`Q9`, `OC-3`). Four things genuinely need requirements:

1. **The generated values themselves** — the operationalisation of `DC-1`.
2. **The warehouse as a target of model-authored SQL** — confinement.
3. **The column register as withheld knowledge** — the reverse-direction reachability rule.
4. **The manifest as published evidence** — it is the correctness oracle and it ships.

IDs inherit their inception `NFR` and append a sub-number.

---

## NFR12 — Data confidentiality (`DC-1`, forbidden rule; the unit's central requirement)

| ID | Requirement | Pass/fail criterion |
|---|---|---|
| NFR12.1 | Every dataset in this repository originates from this generator. No dataset is read from an external file, a network resource, or a hand-written fixture — including the invalid worlds. | A source scan finds no file read, no network call, and no committed data fixture on any generation path. The three invalid worlds trace to the injection mode (`AC3.3.6`, `AC9.7.1`). |
| NFR12.2 | Member and subscriber identifiers carry a recorded synthetic prefix and match no format a real issuer assigns. | Every generated identifier begins with the recorded prefix (`AC9.6.1`). |
| NFR12.3 | Every generated National Provider Identifier **FAILS** a real Luhn check-digit validation. | A Luhn validator is run over every generated NPI and rejects all of them (`AC9.6.2`). This is the one identifier class with a universal format, so it is the one that can be checked positively. |
| NFR12.4 | Payor, health-system and provider names come from a curated invented list recorded as reviewed for collisions with real organisations. | The list exists in the repository, every generated name is drawn from it, and the review is recorded (`AC9.6.3`). |
| NFR12.5 | No generated value is a real date of birth, address, or contact detail for any actual person. | Follows from `NFR12.2`–`NFR12.4`: names and identifiers are drawn from invented vocabularies, and no field sources from outside the generator. |
| NFR12.6 | The ground-truth manifest contains no JSON float; counts are integers, money is minor units, exact values are decimal strings. | A produced manifest is scanned for float-typed JSON values; none is found (`BR2.4`). |

**`NFR12.3` is the only one of these that is strongly checkable, and that asymmetry is worth stating.**
Member identifiers have no universal format, so "does not look real" has no oracle — which is why
`AC9.6.1` was rewritten to require a *recorded prefix* rather than a negative match. `NFR12.3` is
different: an NPI carries a Luhn check digit, so "fails a real validation" is decidable. `NFR12.4` rests
on a curated list plus a recorded human review, not on a registry nobody has.

**`DC-1` still holds on discipline overall.** These six requirements make the *generated* values safe. What
no requirement here can do is detect real data being introduced by hand — all three mechanical enforcement
options were declined upstream (`unit-of-work.md` A7). Stating that plainly is the honest position, and it
is unchanged by this unit doing its job well.

---

## NFR12 continued — the warehouse as a target of model-authored SQL

The ungoverned harness runs whatever SQL the model writes against this warehouse. `packaging`'s `SR-3`
established the confinement and **verified in both directions** that a read-only connection alone is *not*
confinement: `COPY TO` overwrites files, `read_csv` reads `/etc/passwd`, `glob` enumerates the filesystem,
and `INSTALL` works.

| ID | Requirement | Pass/fail criterion |
|---|---|---|
| NFR12.7 | The warehouse connection handed to the ungoverned path is opened with the five `SR-3` settings: extension autoinstall off, autoload off, unsigned extensions off, **external access disabled**, and configuration **locked last**. | Each setting is asserted on the live connection, and `lock_configuration` is applied **after** the other four — applying it first would freeze the permissive defaults in place. |
| NFR12.8 | With that connection, `COPY TO`, `read_csv` over an arbitrary path, filesystem `glob`, and `INSTALL` all **fail**. | Four independent negative assertions, one per escape route, each proving the confinement bites. |
| NFR12.9 | The confinement does not break the governed path: temporary views and compiled parameterised queries still work. | A temp view is created and queried on a confined connection (`VC-7` protection: confinement must not be bought by breaking the demo). |
| NFR12.10 | The warehouse is disposable — created per run, discarded after, and never committed. | `git check-ignore` succeeds on the warehouse path; `packaging` already asserts this. A warehouse mutated by model-authored SQL must not travel. |
| NFR12.11 | The generator's load path binds every value as a parameter. No row data is interpolated into SQL text. | A scan of the load path finds no f-string, `%`, `.format` or `+` concatenation building SQL; every `execute` passes a parameter sequence. |

**`NFR12.8` is four assertions, not one.** A single "confinement works" test would pass while three of the
four escape routes stayed open — the same reasoning that keeps the three violation shapes separate.

**`NFR12.11` may look unnecessary** because the generator's own data is synthetic and trusted. It is not:
the load path is the one place this unit constructs SQL at all, and the affirmed rule is that governed SQL
is built with parameter binding rather than interpolation. A generator that interpolated its own values
would establish the wrong pattern in the one module a later contributor copies from.

---

## NFR4 — The column register as withheld knowledge

`VC-7` requires the ungoverned agent's failure to emerge from a realistically ambiguous schema. The column
register is exactly the meaning that would dissolve that ambiguity, and `components.md` places it **inside
`ClaimWarehouse`** — whose dependent **is** the ungoverned harness.

| ID | Requirement | Pass/fail criterion |
|---|---|---|
| NFR4.1 | No module reachable from the ungoverned harness imports the column register or the metric definitions. | An import-graph assertion **mirroring `AC9.2.1` in reverse**, walking from the ungoverned harness as root. |
| NFR4.2 | No register content enters the ungoverned prompt or the schema dump. | A scan of the constructed prompt and of `WarehouseSchemaDump` for any register field value (`naming_convention_source`, `ambiguity_class`). |
| NFR4.3 | The schema dump carries names and types only — no metric definition, glossary, or descriptive metadata. | A search of the dump finds no definitional content (`AC6.1.4`, `FR2.3`, `TC-9`). |

**`NFR4.1` is the reverse direction and it has no acceptance criterion of its own.** `AC9.2.1` asserts only
that governed modules do not import the ungoverned harness. The direction that matters here is the
opposite, and without it the register is in-process reachable from precisely the component that must not
have it. `C3` had to state this because no criterion did.

---

## NFR3 — The manifest as published evidence and correctness oracle

| ID | Requirement | Pass/fail criterion |
|---|---|---|
| NFR3.1 | The manifest is produced in the same pass as the data, from the generative process, and never by querying the warehouse or the semantic layer. | Import-graph closure from the emitter reaches neither package, **and** a `sys.modules` inspection in a fresh subprocess after manifest production finds no such module key (`AC9.1.1`, `AC9.1.2`). |
| NFR3.2 | The manifest contains no credential material and nothing outside its declared field set. | Field-by-field construction from a closed set, as `foundations` established for the run record. The manifest is committed or regenerated (`OQ3`) and in either case is readable by anyone who clones. |
| NFR3.3 | The manifest is validated for internal consistency and **completeness** on read. | `unrounded_value == repr(numerator / denominator)` for every non-zero denominator, and an entry exists for every definition being verified — failing loudly when one is missing (`C4`). |

**`NFR3.3`'s completeness half is the one that catches the realistic failure.** Adding a definition is an
*additive* change, so no `schema_version` bump fires; a manifest left in a working tree across a pull then
parses cleanly with fewer definitions, and `VC-1`'s zero diff runs against a stale oracle and **passes**. A
version field cannot catch that. A completeness check can.

---

## Threat considerations

| # | What could go wrong | Severity | What stops it |
|---|---|---|---|
| T1 | Real PHI or PII enters the repository through this unit | **High** | `NFR12.1`–`NFR12.5`. Mitigated for *generated* values; **not** detected if introduced by hand — see A1 |
| T2 | Model-authored SQL escapes the warehouse and reads or writes the filesystem | **High** | `NFR12.7`, `NFR12.8` — five settings, four negative assertions, verified in both directions at `packaging` |
| T3 | The ungoverned agent is handed the column register, dissolving the ambiguity `VC-7` needs | **High** | `NFR4.1`, `NFR4.2`. In-process reachable by default, so this is enforcement rather than description |
| T4 | A stale manifest passes a zero diff, making `VC-1` vacuous | **Medium** | `NFR3.3`'s completeness check. A `schema_version` field cannot catch it |
| T5 | The synthetic world is mistaken for real data by a reader | **Medium** | `NFR12.2`–`NFR12.4`: plainly invented values. This is recorded risk `R-7` |
| T6 | A committed warehouse carries model-mutated state to another machine | **Low** | `NFR12.10`, already asserted by `packaging` |

**T2 and T3 are the two this unit adds to the project's threat surface**, and both are High. Neither exists
until the warehouse and the register exist, which is to say: they arrive with this unit.

---

## Sources

- `../functional-design/rules.md` — `BR1.7`, `BR1.8`, `BR2.1`–`BR2.4`, `BR3.1`, `BR4.2`, `BR4.3`.
- `../functional-design/entities.md` — the seventeen columns, the register's fields, the manifest's field
  set; the `OQ1` resolution and the `AC6.1.3` sign-off of 2026-09-24.
- `../functional-design/functional-spec.md` — `W1`, `W2`, `W4`, `W5`.
- `../../packaging/nfr-requirements/security-requirements.md` — **`SR-3`**, whose five confinement
  settings and both-directions verification this unit inherits rather than re-derives, and `SR-2`.
- `../../foundations/nfr-requirements/security-requirements.md` — the whitelist-serialization pattern
  `NFR3.2` reuses.
- `../../../inception/contract-design/contract-summary.md` — `C3` (the register's unreachability, the money
  column types), `C4` (the manifest and its completeness check), `C5`.
- `../../../inception/requirements-analysis/requirements.md` — `FR1.5`, `FR1.7`, `FR1.8`, `FR2.3`, `NFR3`,
  `NFR4`, `NFR12`.
- `../../../inception/user-stories/stories.md` — `AC3.3.6`, `AC6.1.4`, `AC9.1.1`, `AC9.1.2`, `AC9.2.1`,
  `AC9.2.4`, `AC9.6.1`–`AC9.6.3`, `AC9.7.1`.
- `../../../../ideation/feasibility/constraint-register.md` — `DC-1`, `DC-2`, `TC-9`, `VC-1`, `VC-7`, risk
  `R-7`.
- `aidlc/spaces/default/memory/project.md` — the `DC-1` forbidden rule and the mandated
  generator-is-the-only-source rule.

## Assumptions & Open Questions

- **A1 — `DC-1` is operationalised here but still not enforced.** `NFR12.1`–`NFR12.5` make every
  *generated* value safe and checkable. Nothing detects real data introduced by hand into a file, and all
  three mechanical enforcement options were declined upstream. This unit is where the constraint is
  honoured; it is not where it is guaranteed.
- **A2 — `SR-3`'s confinement was verified at `packaging` against `duckdb==1.5.5`**, including the
  both-directions check that a read-only connection alone is not confinement. `NFR12.7`–`NFR12.9` restate
  it as this unit's obligation rather than re-verifying it; the assertions belong to this unit's own tests
  because this unit owns the connection.
- **A3 — the curated invented-name list does not exist yet**, and `NFR12.4` requires it to be recorded as
  reviewed for collisions. Authoring it and recording that review is Code Generation's, and the review is a
  human judgement of the same kind `AC6.1.3` required — worth noting so it is not discovered late.
- **A4 — `OQ3` is open**: whether the manifest is committed or regenerated. `NFR3.2` treats it as readable
  either way, and `NFR3.3`'s completeness check is what makes the answer non-critical.
- **A5 — the warehouse file's location is undecided** (system temporary directory versus inside the
  repository). `packaging`'s `.gitignore` excludes it by path either way, which is why that exclusion was
  written before the decision.
- **A6 — one platform.** Linux, CPython 3.12.13, as for every prior unit.
