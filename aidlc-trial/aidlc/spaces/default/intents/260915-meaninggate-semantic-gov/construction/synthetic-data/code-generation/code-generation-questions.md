# Code Generation Questions — unit `synthetic-data`

## Plan Approval

Approve this exact Code Generation plan?

Covers `code-generation-plan.md` (including its embedded Testing Contract) and
`unit-test-instructions.md`.

**What the plan does.** Implements the four components of `synthetic-data` — the seeded world, the
ground-truth manifest that is `VC-1`'s correctness oracle, the three violation fixtures plus a clean
control, and the deliberately cryptic wide table with its column register — across ten source modules and
six test modules, in fourteen ordered steps following the affirmed `custom` methodology.

**Fifty-one test instructions** — the 43 checks of the infrastructure design, minus check 1 (a committed
script) and check 10 (deferred to Bolt 6), plus ten added during this planning pass. **Six negative
controls** ship here; the seventh is check 10. No credentials, no network, no spend.

**A gap the nfr-design review found by execution, and the plan now closes.** The five confinement settings
block filesystem escape but were verified to still **accept `DROP TABLE` and `DELETE FROM`** on the
warehouse's own tables. The ungoverned harness runs at least twenty iterations against that table, so one
model-authored `DROP` would break the rest of the run — a demonstration failing for the wrong reason. The
ungoverned connection is therefore opened `read_only=True` **as well as** with the five settings; the two
mechanisms are complementary and `packaging` already verified that neither suffices alone.

**Two modules exist for import-graph reasons rather than cohesion**, and that is deliberate:
`eligibility.py` holds the six definitions' membership rules as inline logic so the assertion that it
reaches no U5 module is precise; `column_register.py` is separate so the assertion that nothing on the
ungoverned path imports it is equally precise.

**One deliberate divergence from a frozen contract, and it needs your attention.** `C5`'s `world_with()`
is typed to return `GeneratedWorld` only — but `InjectedViolation`, which `BR3.3` makes the non-circular
oracle for gate attribution, is not in `GeneratedWorld`. U4's gate tests written against the contract
could then only satisfy `AC9.7.2` by inspecting the world **with** the gate, which is exactly the
circularity the rule forbids. This plan implements `world_with()` returning
**`(GeneratedWorld, InjectedViolation)`** — the amendment the reviewer recommended. Until
`contract-summary.md` is amended, this unit's code and the contract disagree, and **this plan is the
record of which one is right.**

**One review finding deliberately not applied.** `PAT_RESP_AMT`'s `ambiguity_class` ships as you signed it
off (`meaning-carried-in-values`), not as the reviewer suggests (`grain-underspecified`). Amending a
register you signed off needs a fresh sign-off, so the signed-off value ships and the correction stays
owed.

**Coverage.** Reported, never gated — your decision of 2026-09-24. Nothing in the plan is shaped to hit a
percentage.

[Approval Fingerprint]: sha256:v3:b29f1921e33984b4f55e0b4e49d7ee0965c984ee8fd97e1a86be0dea4d4ecad0
[Planned Source]: 89ba5d10846ec52944c53da85a6fd5534efe0c183a0cb1f45cf5d76bd3ad482c

- "Approve Plan" — proceed to code generation
- "Request Changes" — revise the plan

[Answer]: Approve Plan
