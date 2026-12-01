# Corrections Register — owed to NFR Requirements

Delivery Planning front-loaded ten outstanding corrections into Bolt 1. Seven are owed specifically to NFR
Requirements. But this stage runs **once per Unit of Work**, so an item belonging to a unit that has not been
reached cannot be resolved here without deciding that unit's design many Bolts early.

This register exists so those items travel with the workflow rather than living in a superseded note. Each row
names the unit that owns it and why. **Nine rows**: two of the original seven are resolved in this pass, five
are carried, and two more were added after the adversarial review found that `SR-3` and `SR-4` — security
requirements authored in this unit but binding three others — were in no register at all.

## Status

| # | Correction | Owning unit | Bolt | Status |
|---|---|---|---|---|
| 1 | The README's model-call cost line | `packaging` | 1 | **RESOLVED here** — see below |
| 2 | The model-free mode's undefined scope | `runner` | 10 | Carried |
| 3 | The three accessibility properties have no non-functional requirement | `foundations`, then `runner` | 3, 10 | Carried |
| 4 | The executor's allowlist under `AC9.2.2` | `semantic-layer` | 6 | Carried |
| 5 | The narrowed reproducibility claim | `synthetic-data` | 4 | Carried |
| 6 | The stretched exit-status register | `runner` | 10 | Carried |
| 7 | `NFR10`, `NFR11`, `NFR12` — recorded `Deferred` to this stage | `packaging` | 1 | **RESOLVED here** — see below |
| 8 | `SR-3` — the untrusted-SQL confinement, authored in this unit's security requirements | `harnesses` + `synthetic-data` | 7, 4 | Carried — **new** |
| 9 | `SR-4` — the run record carries no credential material | `foundations` | 3 | Carried — **new** |

Three further corrections from the ten are owed to stages other than this one and are not in this register:
the `±1` tolerance narrowing (**already applied** to `VC-3`, `FR4.2`, `NFR5` and `team.md`), `AC3.4.4`'s
exit-`0` wording (**already amended**), and the `TC-5` wording amendment, which is owed to the constraint
register rather than to a unit.

## 1 — The README's cost line: RESOLVED

**The gap.** `FR10.1` requires the README to carry the run instructions, but omits cost. `AC4.1.2` puts the
model-call estimate in the *run header*, and a reader deciding whether to run the demo at all reads the README
first — so the cost appeared nowhere they would look before spending.

**Resolved as a requirement on `packaging`'s README:**

- The README states the expected model-call count for each of the three commands: **twenty-three** for the full
  run (`FR9.3`), **zero** for the model-free command, and **forty-five to fifty-five** for the opt-in scoring
  run.
- It states that the model-free command needs no credentials and no spend (`FR4.5`), and that the everyday test
  run needs none either.
- It states the three exit statuses and their meanings (`AC3.4.5` already requires this of both the README and
  `--help`).
- It does **not** state a currency figure. Per-token pricing is not recorded anywhere upstream, varies by model
  and region, and a number invented here would be worse than the call count, which is exact.

## 2 — The model-free mode's undefined scope: carried to `runner`

**The gap.** `FR4.5` says the model-free command "completes successfully with no credentials configured" and
`NFR8` makes it the default test path, but no artifact states which checks report `SKIPPED` in that mode, nor
what the output omits.

**Sharpened since it was first recorded.** Contract Design's fourth review found this is not merely undefined
but **contradictory** in three contracts: `C6`'s model-free invariant says no run record is written at all
while `read_failure_policy` makes an absent run record fatal; `C15.VerificationReport.distribution` is
non-Optional though the interaction specification says statistics are absent on a model-free run; and `C16` has
no absent case though the same specification says the governed prose is absent.

**Why `runner` and not here.** The model-free command is `runner`'s surface, and the three contradictions are in
contracts consumed by `foundations`, `verification` and `harnesses` — all of which `runner` orchestrates. The
fix is a shape decision about `runner`'s output, and `C14`'s `SKIPPED` idiom is the model.

**This is the highest-priority carried item.** `FR10.2` makes the model-free command the README's documented
first step and `NFR8` makes it the default test path, so it is the first thing a new reader runs.

## 3 — The accessibility properties have no requirement: carried to `foundations`, then `runner`

**The gap.** Three properties were designed at Rough Mockups and lost before Requirements Analysis: no meaning
carried by colour or position alone; the summary-statistics line as the histogram's spoken equivalent; section
boundaries as text a screen reader announces. Refined Mockups confirmed them as this project's accessibility
bar, but no non-functional requirement covers them.

**Why split across two units.** `foundations` owns the output vocabulary and the terminal capability profile —
where "no meaning by colour alone" is enforceable. `runner` owns the section headers and the histogram's
summary line. Neither unit can carry both halves.

## 4 — The executor's allowlist under `AC9.2.2`: carried to `semantic-layer`

`AC9.2.2` requires a scan proving SQL construction happens only in permitted modules, and the permitted set was
never enumerated as a checkable list. The executor is `semantic-layer`'s component and the scan is that unit's
to define. Related: Contract Design recorded that `AC9.2.3`'s scope — which signatures count as a "public
governed tool" — is also undefined, and that question lands in the same unit.

## 5 — The narrowed reproducibility claim: carried to `synthetic-data`

The reproducibility claim was narrowed during Units Generation without the narrowing reaching the requirement
text. `synthetic-data` owns `TC-7`'s byte-identical guarantee and is where the claim is tested, so the wording
lands with the unit that has to satisfy it. `ADR-017`'s deliberate difference between the generated and
reference worlds is the substance.

## 6 — The stretched exit-status register: carried to `runner`

Three statuses were stretched across more outcomes than `[Q9]` originally contemplated. Partly closed already:
`AC3.4.4` was amended so exit `0` is withheld only by a `FAIL`, and Contract Design mapped startup failure to
`1` with its reasoning. What remains is confirming the register is closed against every outcome `runner` can
actually produce — including the model-free path, which is item 2.

## 7 — `NFR10`, `NFR11`, `NFR12`: RESOLVED here, all three

**An earlier version of this register got this wrong**, and the error was the opposite of cautious: it called
these three "output-surface requirements", assigned them to `foundations` and `runner` at Bolts 3 and 10, and
warned that skipping either pass would make them "genuine gaps". None of that is true. Checked against the
requirement text:

| ID | What it actually says | Resolved by |
|---|---|---|
| `NFR10` | Interpreter floor — the package runs on Python 3.11 or newer | `tech-stack-decisions.md` § The interpreter |
| `NFR11` | Dependency reproducibility — every dependency pinned exactly, every package real and published | `tech-stack-decisions.md` § The full lock and § Verification performed |
| `NFR12` | Data confidentiality — zero real PHI or PII in the repository at any point | `security-requirements.md` `SR-1` |

All three are `packaging` concerns and all three are discharged by this pass. The register had deferred
completed work to Bolt 10 and then manufactured a risk warning about the deferral. The one genuinely
output-surface item is number 3, the accessibility properties.

**This makes the Inception phase check's `PASS` better founded, not worse.**
`../../../verification/phase-check-inception.md` accepted these three as routed deferrals on the strength of
NFR Requirements being in scope. They are not merely routed — they are closed, at the first Construction unit.

## 8 — `SR-3`: carried to `harnesses` and `synthetic-data` (new)

**Why it is in this register at all.** `SR-3` was authored in `packaging`'s security requirements, but it binds
two other units: the ungoverned harness's connection configuration (`harnesses`, Bolt 7) and the disposable
per-run warehouse file (`synthetic-data`, Bolt 4). The adversarial review made the point that a security
requirement living in U1's document is the one artifact a U6 pass has no reason to open — which is exactly the
argument this register was created to answer, applied to the register's own omission.

**What the owning units must implement**, verbatim from the corrected `SR-3`: a read-only connection with
`enable_external_access=false`, extension autoload and autoinstall disabled, and `lock_configuration=true`
applied **last**; plus a warehouse file created fresh per run. `stack-verification.py` in this directory proves
both that a plain read-only connection is insufficient and that this configuration is sufficient, so the owning
unit inherits evidence rather than an instruction.

**This is the highest-severity carried item in the register.** Left unimplemented, model-authored SQL can read
`~/.aws/credentials` and overwrite `six-denial-rates.py` — the file the entire Bolt-2 freeze exists to protect.

## 9 — `SR-4`: carried to `foundations` (new)

The run record must carry no credential material. `foundations` owns the run-record store and contract `C6`
closes its field list, so the requirement is satisfied by `C6` being implemented as written. Carried rather than
resolved because `packaging` ships no run record.

## Sources

- `../../../inception/units-generation/unit-of-work.md` — assumption `A2`, the original seven-item list and its
  two later additions.
- `../../../inception/contract-design/contract-summary.md` and `reviews/review-03.md` — the sharpened form of
  item 2, and the `AC9.2.3` scope question attached to item 4.
- `../../../inception/delivery-planning/bolt-plan.md` — Bolt 1's correction pass, and the Bolt numbers above.
- `../../../inception/user-stories/traceability.json` — the three `Deferred` rows.
- `../../../verification/phase-check-inception.md` — the `PASS` that rests on those deferrals having a real
  destination.
- `../../../inception/requirements-analysis/requirements.md` — `FR4.5`, `FR9.3`, `FR10.1`, `FR10.2`, `NFR8`.

## Assumptions & Open Questions

- **A1 — This register must be read by the later NFR Requirements passes.** It is the only place the carried
  items are enumerated against their owning unit, and it now carries eight of them rather than six. Nothing
  enforces that it is read; the delivery plan's Bolt 1 correction pass is the pointer. The adversarial review
  identified this as a real weakness of the mechanism rather than a note — two cross-unit security requirements
  had been authored in this unit and were in no register at all until it said so.
- **A2 — Item 2 is the one that can block.** The model-free path is the README's documented first step and the
  default test path, and it is currently unrepresentable in three contracts. It resolves at Bolt 10, which is
  last. If the model-free command is needed as a demo earlier than that, this item has to move.
