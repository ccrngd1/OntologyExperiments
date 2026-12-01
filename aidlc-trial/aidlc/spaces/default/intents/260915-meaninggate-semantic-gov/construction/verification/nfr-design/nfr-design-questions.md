# NFR Design Questions — unit `verification`

Almost everything at this stage is fixed already. The functional design settles it through `Q1`–`Q8`,
NFR Requirements through `Q1` and `Q2` and `D1`–`D9`, and the affirmed practices settle the rest.
Two points are left. I found both by running the built code against a rule, not by reading prose. In
each, a recorded rule, applied as written, fails on today's correct tree, and there are two honest ways
to repair it. `security-design.md` drafts both with the recommended option, which the human chose on 2026-09-28.

---

## Q1 — `BR9.2`'s construction list does not match where SQL is built

**Why the record cannot settle this.** `BR9.2` (decided at functional-design `Q5`) records the
construction role as three modules: `semantic_layer/compiler.py`, `harnesses/ungoverned.py` and
`synthetic_data/warehouse.py`. It asserts that list by set equality, and it requires every listed
module to hold at least one site. Both conditions fail on today's tree, so the scan cannot pass as
written.

**What is true today (measured 2026-09-28, prototype scan, ontology and docstrings excluded).**

| Module | Construction sites | Listed? |
|---|---|---|
| `semantic_layer/compiler.py` | 4 (`SELECT … FROM` at lines 284 and 307, plus two SPARQL strings) | yes |
| `semantic_layer/predicates.py` | 2 (`COALESCE(SUM(...) FILTER (WHERE ...), 0)` at 193, `COUNT(*) FILTER (WHERE ...)` at 209) | **no** |
| `synthetic_data/warehouse.py` | 5 (DDL, `INSERT`, `SELECT count(*)`, `SET`) | yes |
| `harnesses/ungoverned.py` | **0**. The model authors its SQL; the harness only executes it (lines 299 and 400) | yes |

`predicates.py` holds the SQL fragments that `compiler.py` assembles. Together the two are U5's
compiler. `ungoverned.py` is correctly listed in the execution role already.

- **A. Record the measured list (recommended).** The construction role becomes
  `semantic_layer/compiler.py`, `semantic_layer/predicates.py` and `synthetic_data/warehouse.py`. The
  execution and driver roles are unchanged. Set equality and the one-site-per-module rule then hold on
  today's tree, and any new construction site anywhere else still fails. The change to `AC9.2.2`'s
  wording owed to User Stories gains `predicates.py`, beside the executor and the loader. The team rule
  in `team.md` ("query strings are constructed only in the semantic compiler … and in the ungoverned
  harness") stays true in substance: `predicates.py` is part of the compiler, and the ungoverned
  harness builds none.
- **B. U5 moves its two renderers into `compiler.py`.** The construction list then needs only
  `ungoverned.py` removed. This touches built and reviewed U5 code, and U5's 20,000-claim correctness
  suite has to re-run, to satisfy a list that describes the modules rather than the role.
- X. Other (please specify)

[Answer]: A. Record the measured list.

---

## Q2 — The manifest records the configured claim count, not the one generated

**Why the record cannot settle this.** `BR1.6` (decided at functional-design `Q3`) compares
`generator_parameters`' `claim_count` with the run's generation request, so that a manifest from
another world is named as such. The generator records its configured parameters, not the resolved
request.

**What is true today (measured 2026-09-28).**

- A request for 400 claims at seed 7, with default parameters, writes `generator_parameters.claim_count`
  as **20000** and `counts.claims` as **400**. The source is `generator.py:189`, which passes
  `parameters.as_recorded()`, and `parameters.claim_count` is the default. The request's override is
  applied only at line 131.
- Every verification this unit runs in its default tests uses a small world (NFR-requirements `Q1`).
  So, as `BR1.6` stands, the governed-path row would `FAIL` on every one of them, on a field that
  misstates the generation rather than on a wrong answer.
- At the default size the two agree, which is why nothing has noticed.

- **A. U3 records the resolved claim count (recommended).** In the same small U3 change as `C4`'s
  identity fields (`SD2`), `generator.py:189` passes
  `replace(parameters, claim_count=claim_count).as_recorded()`. The manifest then states the parameters
  that actually produced the world. `BR1.6` stays as it is, and the manifest's bytes change only for
  requests that override the count. The default world's manifest is unchanged, apart from `SD2`'s new
  fields.
- **B. U8 compares `counts.claims` instead.** `generator_parameters` becomes envelope, and `counts`
  moves from envelope to compared, against the resolved request count. U3 is untouched, but
  `generator_parameters.claim_count` keeps misstating small worlds in every manifest, and `BR1.6`'s
  two lists change.
- X. Other (please specify)

[Answer]: A. U3 records the actual claim count.

## Sources

- `../functional-design/rules.md` — `BR1.6`, `BR9.2`; `../functional-design/functional-design-questions.md`
  — `Q3`, `Q5`.
- `../nfr-requirements/security-requirements.md` — `NFR3.5`, `NFR3.7`, `NFR9.4`;
  `../nfr-requirements/nfr-requirements-questions.md` — `Q1`, `Q2`.
- `aidlc/spaces/default/memory/team.md` — Code Style, on where free-form SQL may exist.
- **Built source read:** `meaninggate/semantic_layer/compiler.py`, `predicates.py`, `executor.py`;
  `meaninggate/harnesses/ungoverned.py`; `meaninggate/synthetic_data/warehouse.py`, `generator.py`,
  `parameters.py`, `records.py`.
- **Executed under `/tmp/u8nd/`, bytecode off:** a prototype of `SD5`'s site scan over
  `meaninggate/`; one 400-claim generation at seed 7.

## Assumptions & Open Questions

- **Neither question reopens a decision.** `Q5` and `Q3` chose a structure, and both structures stand.
  These questions correct a module list and a recorded value that the chosen structure depends on.
- **Both were answered with option A** (2026-09-28), as drafted in `security-design.md` and
  `logical-components.md`.
