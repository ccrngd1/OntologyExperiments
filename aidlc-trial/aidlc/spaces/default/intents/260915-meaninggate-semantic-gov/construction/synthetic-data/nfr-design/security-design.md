# Security Design — unit `synthetic-data`

How the twenty-three `NFRx.y` of `../nfr-requirements/security-requirements.md` are achieved. Same
governing principle as every other unit: **make the safe behaviour structural, not remembered.**

Six designs carry this unit. One of them — `D2` — exists because the `functional-design` adversarial review
showed that the manifest's independence, the property `VC-1` rests on, was **sound as designed but not
tight enough to survive implementation**. That finding is the most valuable thing this unit's review
produced and it is addressed here rather than deferred.

---

## D1 — The manifest is pushed, never pulled

**Satisfies `NFR3.1`, `NFR3.3`.**

**Design.** The manifest accumulator is opened *before* generation begins and receives facts as the
generator decides them. It exposes only `record_*` methods. **It has no reader, no query method, and no
reference to the world.**

```text
accumulator = ManifestAccumulator(seed)        # opened at W1 step 4
...
accumulator.record_definition_membership(      # called at W1 step 7, per line
    definition_name, in_numerator, in_denominator
)
...
manifest = accumulator.close()                 # W2; no further writes accepted
```

**Why push rather than pull is structural.** A pull design — walk the finished world and count — would be
one implementation measuring another, and `VC-1`'s zero diff would read identically while proving far less.
Push makes the manifest's numbers come from the *decisions*; the semantic layer's come from *SQL over the
flattened table*. `BR2.2`'s import-graph and `sys.modules` assertions then make the separation checkable
rather than narrated.

---

## D2 — Eligibility is evaluated by inline logic, never by importing U5's definitions

**Satisfies `NFR3.1`. This is the design that answers `functional-design` review finding R-02 (Major),
and it is the single most important decision in this unit.**

**The problem the review found.** `functional-spec.md` `A3` admitted that `W1` step 7 must know the six
definitions' membership rules, and that those definitions are authored as data in U5. `BR2.2` constrains
the **emitter's** imports — it says nothing about the **generator's**. So a Code Generation agent could
satisfy every stated rule by importing U5's metric registry and evaluating its definition objects. `VC-1`'s
"two genuinely independent routes" would then collapse to *"Python evaluation of U5's definition data agrees
with SQL compilation of U5's definition data"* — a useful cross-check, but **not an independent oracle**,
and not what the affirmed correctness posture requires.

**Design — a hard constraint on the generator, with three parts:**

1. **The generator evaluates each definition's eligibility with its own inline Python logic**, operating on
   the domain record objects it has just created — the `ClaimLineRecord` and its parent `ClaimRecord` in
   hand, with their `carc`, `adjustment_group_code`, `clp02_claim_status_code`, `is_reversal`,
   `is_duplicate` and amounts.
2. **The generator imports nothing from U5.** No metric registry, no definition object, no compiler, no
   executor. Asserted by the same import-graph walk that protects the emitter, extended to the generator as
   a second root node.
3. **The duplication is deliberate and is recorded as such.** The six membership rules exist twice: once as
   inline Python here, once as definition data in U5. That is normally a defect — the affirmed practice
   says each eligibility rule has *exactly one implementation* — and this is the one place it is
   **required**, because a single implementation would make the oracle and the system under test the same
   thing.

**The tension with the affirmed one-implementation rule is real and is resolved in favour of independence.**
`team.md` states that each eligibility rule has exactly one implementation, authored as data and executed by
the compiler, "never additionally re-implemented as a Python filter" — and the stated reason is that two
divergent versions would let `VC-3`'s tolerance quietly absorb the difference. That reasoning holds for the
*governed path*, where the compiler is the only executor. It inverts for the *oracle*: there, a second
independent implementation is precisely the point, and `VC-1`'s **exact** diff (no tolerance at all) is what
makes divergence loud rather than absorbed. `VC-3`'s band is explicitly subordinate to that exact diff
(`ADR-017`).

So the two rules do not actually conflict — they apply to different sides of the comparison — but reading
`team.md` alone would suggest they do, which is why it is written down here.

**Checkable:** an import-graph assertion rooted at the generator finds no `meaninggate` semantic-layer
module; and a test that deliberately changes one definition's rule **in U5 only** produces a **non-zero**
diff, proving the two sides are not the same code. That second assertion is the negative control for the
whole of `VC-1`, and without `D2` it could never be written.

---

## D3 — Sub-seeds from `hashlib`, never from `hash()`

**Satisfies `NFR1.3`, `NFR1.4`, `NFR1.5`.**

**Design.** `random.Random(blake2b(f"{root_seed}:{entity_identity}").digest())` per entity. Never Python's
built-in `hash()`.

**Verified by execution** (`../nfr-requirements/seed-stability-verification.py`, exit 0): under two
different `PYTHONHASHSEED` values, `hash('claim-0001')` returned `-3172991151209873675` and
`-794970058434345834`; `blake2b` returned `11635067130330302063` both times; `random.Random(42)` was stable
in both. So the RNG is not the risk — the derivation is.

**Why this needed designing rather than deferring.** The obvious implementation,
`random.Random(hash((seed, identity)))`, would produce a **different world on every run of the same seed**,
breaking `TC-7` and `NFR1` intermittently and *only across process boundaries*. A determinism check inside
one process passes straight over it. This is the project's own recorded learning — a stability property must
be compared across a fresh interpreter, not within one — and it is the second defect this project has caught
by verifying a claim instead of asserting it.

---

## D4 — Confinement applied in a fixed order, with `lock_configuration` last

**Satisfies `NFR12.7`, `NFR12.8`, `NFR12.9`.**

**Design.** The connection handed to the ungoverned path is configured in exactly this order:

```text
1. autoinstall_known_extensions = false
2. autoload_known_extensions    = false
3. allow_unsigned_extensions    = false
4. enable_external_access       = false
5. lock_configuration           = true     # LAST, and this ordering is load-bearing
```

**The ordering is the design.** `lock_configuration` freezes whatever settings are in force when it runs.
Applied first, it would lock the **permissive defaults** in place and every subsequent setting would be
silently refused — a confinement that looks configured and is not. That is the "guard present but inert"
shape this project keeps finding, and the only defence is to assert the *resolved* state on the live
connection rather than the sequence of calls made.

**`packaging` verified in both directions** that a read-only connection alone is *not* confinement: `COPY
TO` overwrites files, `read_csv` reads `/etc/passwd`, `glob` enumerates, `INSTALL` works. `NFR12.8`
therefore requires **four independent negative assertions**, one per escape route — a single "confinement
works" test would pass while three routes stayed open.

**`NFR12.9` is the counterweight**: confinement must not be bought by breaking the demo. A temp view is
created and queried on a confined connection, because `VC-7` needs the ungoverned agent to actually be able
to work.

---

## D5 — The register is withheld by construction

**Satisfies `NFR4.1`, `NFR4.2`, `NFR4.3`.**

**Design.** The column register lives in a module that **nothing on the ungoverned path imports**, and the
`WarehouseSchemaDump` handed to the harness is built from a **closed field set** — table name, column
names, column types, row count — by explicit construction, the same whitelist pattern `foundations` used for
the run record.

**Why a whitelist and not a filter.** The dump is what the ungoverned agent sees. A filter ("include
everything except the register fields") fails open the moment a field is added; explicit construction fails
closed. Given `VC-7` depends on the agent *not* having the meaning, failing closed is the only acceptable
direction.

`components.md` places `ColumnRegisterEntry` **inside** `ClaimWarehouse`, whose dependent **is** the
ungoverned harness — so the register is in-process reachable by default. `NFR4.1` is enforcement, not
description, and its import-graph assertion mirrors `AC9.2.1` in reverse because no criterion covers that
direction.

---

## D6 — Plainly-invented value vocabularies

**Satisfies `NFR12.2`, `NFR12.3`, `NFR12.4`, `NFR12.5`.**

**Design.** Three separate vocabularies, each failing a realism check by construction:

| Value class | Design | Why it is checkable |
|---|---|---|
| Member and subscriber identifiers | a recorded synthetic prefix plus a seeded suffix | the prefix is asserted present on every identifier |
| National Provider Identifiers | generated so the Luhn check digit is **deliberately wrong** | a real Luhn validator rejects all of them — the one identifier class with a universal format, so the one that can be checked positively |
| Payor, health-system, provider names | drawn from a curated invented list recorded as reviewed for collisions | every name is a member of the list |

**The asymmetry is deliberate and worth stating.** Only the NPI can be checked *positively* against a real
standard. Member identifiers have no universal format, which is exactly why `AC9.6.1` was rewritten to
require a *recorded prefix* rather than a negative match — "does not look real" has no oracle. Names rest on
a curated list plus a human review, not on a registry nobody has.

**This is `faker`'s rejection made concrete.** `faker` generates values that look *plausibly real*; every
row above needs the opposite. Using it would fight `NFR12.2`–`NFR12.4` and raise the recorded risk (`R-7`)
that the synthetic world is mistaken for real data.

---

## Defence in depth

| Threat | Layer 1 | Layer 2 | Layer 3 |
|---|---|---|---|
| **T1** real PHI/PII enters via this unit | `D6`'s three vocabularies | `NFR12.1`'s no-external-source scan | — **and see below** |
| **T2** model SQL escapes the warehouse | `D4`'s five settings in order | four independent negative assertions | `NFR12.10`'s disposable file |
| **T3** the register reaches the ungoverned agent | `D5`'s import-graph assertion | `D5`'s whitelist dump | prompt scan |
| **T4** a stale manifest passes a zero diff | `NFR3.3`'s completeness check | — **one layer** |
| **T5** the oracle and the system under test are the same code | `D2`'s inline-logic constraint | `D2`'s import-graph assertion | the deliberate-divergence negative control |

**T1's third layer does not exist, and T1 is High.** `D6` makes every *generated* value safe and mostly
checkable. Nothing detects real data introduced by hand into a file — all three mechanical enforcement
options were declined upstream (`unit-of-work.md` A7). `DC-1` is honoured here and guaranteed nowhere.

**T4 has one layer and that is correct rather than thin.** A `schema_version` bump cannot catch a stale
manifest, because adding a definition is an *additive* change. Only a completeness check can, and there is
exactly one place to put it.

**T5 is the threat this unit's review surfaced**, and it now has three layers where before it had a
narrative. Listing it as a *security* threat is deliberate: a tautological oracle is an integrity failure of
the evidence, which is the asset this project actually ships.

---

## Considered and rejected

| Option | Why rejected |
|---|---|
| Computing the manifest by querying the finished world | The tautology `D1` and `D2` exist to prevent. It would be simpler, shorter, and worthless. |
| A single shared implementation of the six eligibility rules | Would satisfy the affirmed one-implementation rule and destroy `VC-1`. See `D2`: the rule governs the governed path, not the oracle. |
| Read-only connection as the whole of confinement | Verified insufficient at `packaging`: four escape routes remain open. |
| A blacklist filter over the schema dump | Fails open on a new field. `D5`'s whitelist fails closed. |
| `faker` for generated values | Generates plausibly-real values; this unit requires plainly-invented ones. |
| Encrypting the manifest | It is synthetic by construction and is the published oracle a reader must be able to inspect. |

---

## Sources

- `../nfr-requirements/security-requirements.md` — the twenty-three requirements, threats T1–T6.
- `../nfr-requirements/tech-stack-decisions.md` — `D1`–`D4` there; `D3`'s verified `hashlib` decision.
- `../nfr-requirements/seed-stability-verification.py` — the committed evidence `D3` rests on.
- `../functional-design/rules.md` — `BR1.2`, `BR1.3`, `BR1.7`, `BR2.1`, `BR2.2`, `BR4.2`, `BR4.3`.
- `../functional-design/functional-spec.md` — `W1`, `W2`, `W4`, `W5`; assumption `A3`, which `D2` closes.
- **the `functional-design` adversarial review of this unit** — findings R-01 and R-02, both Major; `D2`
  answers R-02 directly.
- `../../packaging/nfr-requirements/security-requirements.md` — `SR-3`'s five settings and its
  both-directions verification.
- `../../foundations/nfr-design/security-design.md` — the whitelist-serialization pattern `D5` reuses.
- `../../../inception/contract-design/contract-summary.md` — `C3`, `C4`, `C5`, `C17`.
- `../../../../ideation/feasibility/constraint-register.md` — `DC-1`, `TC-7`, `TC-9`, `VC-1`, `VC-3`,
  `VC-7`, risk `R-7`.
- `aidlc/spaces/default/memory/team.md` — the one-implementation rule that `D2` reconciles rather than
  contradicts.

## Assumptions & Open Questions

- **A1 — `D2` resolves `functional-spec.md`'s `A3`** and review finding R-02. It also creates a deliberate
  duplication of the six eligibility rules, which is an exception to an affirmed practice. The exception is
  argued rather than asserted: the one-implementation rule protects the governed path from divergence
  absorbed by a tolerance, while `VC-1`'s diff has **no** tolerance, so divergence is loud. If a reviewer
  disagrees with that reading, the right resolution is a `team.md` clarification through the learnings
  ritual — not a silent removal of the second implementation.
- **A2 — review finding R-01 (Major) is a CONTRACT gap this unit cannot fix.** `C5`'s
  `ViolationFixtureSource.world_with()` is typed to return `GeneratedWorld` only, so `InjectedViolation` —
  which `BR3.3` designates as the non-circular oracle — is structurally unreachable by U4's gate tests.
  `contract-summary.md` is review-frozen, so the amendment is recorded in this unit's corrections register:
  `world_with()` must return `(GeneratedWorld, InjectedViolation)`, or the Protocol must gain a
  `last_injected_violation()` accessor. **U4 is blocked on this**, so it needs settling before Bolt 5 rather
  than at the end.
- **A3 — review finding R-04: `PAT_RESP_AMT`'s `ambiguity_class` is arguably wrong.** It is classified
  `meaning-carried-in-values`, but its ambiguity is that its `CLP05` antecedent is claim-level while the
  column sits at line grain — which is `grain-underspecified`, the class the other three amount columns
  carry. The reviewer is right on the substance. It is **not** changed here, because the human signed off
  the register as it stands on 2026-09-24 and amending a signed-off register needs a fresh sign-off. Flagged
  for the human rather than quietly corrected.
- **A4 — review finding R-03: `contract-summary.md` still records `OQ1` as OPEN.** The
  `functional-design` artifacts correctly record the 2026-09-24 resolution, so a reader of the contract
  alone sees a contradiction. Frozen upstream; recorded as a correction owed.
- **A5 — the curated invented-name list does not exist yet** and needs its collision review recorded
  (`NFR12.4`). Code Generation's, and it carries a human-judgement element like `AC6.1.3` did.
- **A6 — one platform.** Linux, CPython 3.12.13.
