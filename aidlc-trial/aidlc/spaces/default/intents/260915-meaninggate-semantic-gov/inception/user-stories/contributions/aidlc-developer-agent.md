**Collaborator:** aidlc-developer-agent

## Contribution

Reviewed for implementability and sizing: can each story be built as written, is the sizing honest,
are the dependency claims right, and would anything here mislead the implementer. I ran the
reference script under both available interpreters and ran one controlled perturbation of it, so the
numbers below are measured rather than inherited.

### 0. Measured facts the stories should carry (they currently carry none of them)

The reference implementation's committed figures do not appear anywhere in `stories.md`, yet
`AC7.1.3` through `AC7.1.8` are each written as "within 2 percentage points of *its* committed
figure". Confirmed answer `[Q5]` option A promised "the six definitions as six acceptance criteria
**carrying their worked expected values**". That half of the confirmed answer is unimplemented: an
implementer reading `AC7.1.4` today has no number to compare against and no pointer to where one
lives. Measured now, from `~/aidlc-trial/six-denial-rates.py`:

| Definition | Rate | Denominator |
|---|---|---|
| 1. Naive header + rejections unioned | 25.7% | 4,000 |
| 2. Header grain, +dupes +reversals | 22.8% | 3,696 |
| 3. Line grain, PR+dupes+reversals counted | 20.3% | 5,600 |
| 4. Line grain, excl reversals+dupes, keep PR | 15.8% | 5,296 |
| 5. GOVERNED first_pass_line_denial_rate v4.2 | 12.8% | 4,745 |
| 6. Auth-defect-only slice (CARC 197 family) | 7.6% | 4,745 |

5,904 rows over 4,000 claims; spread `7.6% -> 25.7%` = **3.4x**. The `sha256` of stdout is
`096eb20d63602fb9afe416947cd953906ab2313a237b26192231164d71783ee7`, and it is **byte-identical under
Python 3.9.25 and Python 3.12.13** — so the digest pin `AC9.5.2` and `AC7.1.12` call for is
genuinely interpreter-independent, as the affirmed practice claims. Please put the six figures and
that digest into the criteria (or into a named fixture the criteria reference), because otherwise
every one of `AC7.1.3`–`AC7.1.8` and `AC9.5.2` is a criterion whose expected value has to be
rediscovered at Construction time — after the freeze window has already been risked.

Two further measured facts worth carrying: definitions 5 and 6 **share the denominator 4,745**
(`elig5`), and the affirmed practice requires a shared denominator to be explicit on the metric
record rather than implied by code order. No criterion in `US7.1` asserts that. `AC7.1.10` lists the
record's fields but not the shared-denominator disclosure.

### 1. The reference-script trap is real, but `US9.5`'s rationale describes the wrong threat

`US9.5`'s Rationale says removing the draw "as dead code" would change the figures. I do not believe
any linter will offer to remove it. At `six-denial-rates.py:36` the draw binds `n_lines`, and
`n_lines` **is** used at line 46 (`for ln in range(1, n_lines + 1)`). `ruff`'s F841 fires only when a
local is never used anywhere in the function, so it will not fire here. (I could not execute `ruff`
or `pyflakes` to confirm — neither is installed and no virtual environment exists yet — so this is a
reading of the rule against the code, not an observation.)

The real threat vector is a *reordering* refactor: moving the draw below the 8% front-end-rejection
branch at line 38, which is the natural "don't compute what you don't need" cleanup and which no
linter would object to either way. I ran exactly that transformation:

| Definition | Committed | After the lazy-evaluation reorder | Shift |
|---|---|---|---|
| 1 | 25.7% | 27.0% | +1.3 |
| 2 | 22.8% | 25.0% | +2.2 |
| 3 | 20.3% | 22.1% | +1.8 |
| 4 | 15.8% | 17.3% | +1.5 |
| 5 | 12.8% | 14.3% | +1.5 |
| 6 | 7.6% | 8.9% | +1.3 |
| spread | 3.4x | 3.0x | -0.4 |

Three consequences the stories should absorb:

- **Five of the six shifts fall inside the +/-2 percentage point tolerance**, and the reordered set
  is still strictly descending. So neither `AC7.1.3`–`AC7.1.8` nor `AC7.1.9` would detect this
  perturbation. Only a digest pin over stdout catches it (the row count 5,904 and every denominator
  move too). That is measured evidence, not judgement, that `US9.5` must be sequenced into the
  **first** Construction increment ahead of `US5.1`, and it is the strongest argument available for
  the freeze.
- `US9.5`'s Rationale should be rewritten to name reordering and relocation rather than dead-code
  removal, or an implementer will conclude the trap is already handled by "we won't run
  `ruff --fix`" and reorder the function while tidying it.
- This is also concrete evidence for **assumption A3's stated risk**: a +/-2pp band absorbs a
  perturbation of exactly the magnitude a real defect produces. `AC7.1.3`–`AC7.1.8` are therefore
  much weaker checks than they read as, and `stories.md` should say so where it currently only
  restates A3.

Two smaller things on `US9.5`:

- **`AC9.5.1` is not implementable as a check.** "Given the reference script, When any automated
  modification is attempted before the pin exists, Then it does not occur" asserts a counterfactual
  about an attempt that did not happen; no test can observe it. It is a process rule, and it already
  binds Code Generation through `team.md`. Either drop it in favour of a sequencing note on the
  Delivery Plan, or replace it with something executable: *the commit introducing the pinned-digest
  test is an ancestor of every commit touching the reference file*, which is a real `git` assertion.
  The same unverifiable temporal clause is tacked onto `AC7.1.12` ("that pin was in place before any
  modification to it") and should be removed there too.
- **`AC9.5.1` as written forbids the actions `AC9.5.3` and `FR12.1` require.** `AC9.5.3` mandates
  adding a comment to line 36, and `FR12.1` mandates giving the file an importable module name — both
  are modifications of a frozen file. `team.md` names exactly these two as stream-safe. The
  constraint text needs to state that rename and comment-insertion are exempt, otherwise the two
  criteria contradict each other and an implementer has to guess which wins.

### 2. `AC9.3.2` contradicts `FR12.1` once the reference script is absorbed

`AC9.3.2` is universally quantified: "**Given any module**, When it is imported, Then it mutates no
process-global random state." `six-denial-rates.py:12` executes `random.seed(42)` at module scope,
and `FR12.1` requires that file to be moved inside the package "and keep an importable module name".
The moment it is, it becomes a module of `meaninggate` that violates `AC9.3.2`. `AC9.3.4`
acknowledges the global seed but only scopes the *check* around it; `AC9.3.2`'s quantifier is never
narrowed. As written, `US9.3` and `US7.1`/`US9.5` cannot both pass.

Cleanest resolution, and it costs nothing: **nothing ever imports the reference module.** `FR12.3`
says its committed figures are what `FR4.2` compares against — so record those six figures as
literal constants next to the pinned digest (sourced from the pinned stdout), and have `AC9.3.4`'s
subprocess invocation be the only way the file is ever executed. `FR12.1`'s "importable name" then
holds as a latent property rather than an exercised one. `AC9.3.2` should then read "any module
**other than the frozen reference implementation, which is never imported**", with that exclusion
stated rather than implied.

### 3. `US7.1` is not one story, and it can be split without reopening `[Q5]`

Twelve criteria spanning three proto-Units: `PU-3` (Large) for the definitions and compiler, `PU-4`
(Small) for the six-rate reproduction, and a slice of `FR12` for the digest pin. Concretely it asks
for seven metric definitions with seven fields each, a deterministic query compiler over a mixed-grain
wide table, an eight-field result record type, an empty-population semantics decision, six numeric
reproductions, an ordering-and-spread assertion, and a digest pin over a file that must be frozen
before layer 1 begins. That is not one unit of work and the sizing note ("Fine-grained on the six
definitions") describes only two of the twelve criteria.

The important point for the lead: **splitting `US7.1` does not reopen `[Q5]`.** `[Q5]` asked whether
the six *definitions* are one story or six, and answer A keeps them together as criteria. A split
that keeps `AC7.1.3`–`AC7.1.9` intact on a single story honours that answer exactly. Suggested:

- **`US7.1a` — metrics defined as data**: `AC7.1.1`, `AC7.1.10`, `AC7.1.11`, plus a new criterion for
  the shared denominator between definitions 5 and 6.
- **`US7.1b` — the deterministic compiler**: `AC7.1.2`, plus the two capabilities no criterion
  currently names (see §4).
- **`US7.1c` — the six-rate reproduction**: `AC7.1.3`–`AC7.1.9` unchanged, matching `PU-4`.
- **`AC7.1.12` moves to `US9.5`**, where it duplicates `AC9.5.2` today. Two stories asserting the
  same pin is a defect in its own right: it lets each be satisfied by pointing at the other.

`US5.1` is the other honestly-oversized story. `AC5.1.1` alone requires eleven entity types with
non-zero cardinality *and* the inter-entity structure that three later stories depend on: coverage
spans with effective dates (which `AC3.3.3`'s out-of-span violation needs), the notification-cohort
gap, the provider roll-up. `PU-1` is sized Large and `US5.1` is the whole of it. Suggest splitting
the generated world (`AC5.1.1`–`AC5.1.3`) from the manifest and determinism (`AC5.1.4`–`AC5.1.5`),
because the manifest is the oracle and carries its own structural constraint (`US9.1`) hanging off
it, and because the manifest can be built and pinned while entity families are still being added.

### 4. Compiler capabilities no criterion names, and a technology decision nobody owns

Definitions 1 and 2 are **header grain** (`COUNT(DISTINCT claim_id)` over the wide table); 3 through
6 are **line grain**. Definition 1 additionally unions in front-end rejections that have no
adjudicated line. So `US7.1`'s compiler must support at least two grains and set-based distinct
counting, driven from the definition's `grain` field. `AC7.1.1` lists `grain` as a stored field and
`AC7.1.2` asserts determinism, but nothing states that the compiler must *act* on grain — and an
implementer who builds a line-grain-only compiler will satisfy every criterion in `US7.1` except the
two numbers that then come out wrong, with no criterion telling them why. Please add a criterion to
`US7.1b`: given two definitions differing only in grain, the compiled queries differ in their
aggregation and both produce the reference figure.

Separately, **no story or open question names the warehouse storage technology**, yet `AC6.1.1` (one
wide table), `AC8.1.1` (one general query tool), and `AC9.2.3` (parameter binding) all presume a SQL
engine. `sqlite3` is the obvious answer — standard library, so zero new pins under `TC-2`/`TC-3`,
and native `?` parameter binding for `AC9.2.3`. `duckdb` would be a pinned dependency. This decision
gates `US6.1`, `US7.1b`, `US8.1` and `US9.2` and belongs in the assumptions list at minimum.

Same shape for the ontology: `AC3.3.5` says "an unparseable **shapes file**", which is SHACL, which
means `pyshacl` over `rdflib`. Two implementability notes if so. First, SHACL validation over 5,900
line records is slow enough to matter and no NFR bounds it — `AC3.3.4`'s "clean generated world"
should be explicitly a *small* clean world, matching the deliberately minimal violation fixtures in
`AC3.3.1`–`AC3.3.3`. Second, SPARQL also uses the keyword `SELECT`, which breaks the naive form of
`AC9.2.2` (see §5).

### 5. `US9` as automated checks: four are straightforward, two need rewriting

Taking the brief's question directly — yes, most of `US9` is implementable, and here is how.

**Implementable as written, with a stated technique:**

- `AC9.1.1` and `AC9.2.1` — import-graph closure. Walk `ast` over every module under `meaninggate`,
  collect `Import`/`ImportFrom` from the **full** tree (this catches function-local imports, which is
  the obvious evasion), compute the transitive closure restricted to the `meaninggate.*` namespace,
  assert disjointness. Static analysis alone misses `importlib.import_module`, so pair it with a
  runtime assertion that is strictly stronger and just as cheap: in a fresh subprocess, invoke
  manifest production, then assert no `meaninggate.warehouse` or `meaninggate.semantic` key appears
  in `sys.modules`. I would add that runtime half as a second criterion on each, because it is the
  one that cannot be defeated by accident.
- `AC9.3.2` — in a subprocess: `random.seed(0)`, snapshot `random.getstate()`, import every module
  via `pkgutil.walk_packages`, assert the state is unchanged. Complete and cheap. Needs the scope fix
  from §2. Worth extending to assert no module constructs a `boto3` client at import, which is what
  actually makes `AC1.1.5`'s "no credential error" true.
- `AC9.3.1` — the signature half is `inspect.signature` introspection. "Draws from its own instance"
  is not signature-inspectable; the executable form is a negative control: patch
  `random.random`/`choice`/`choices`/`randint`/`shuffle`/`sample`/`seed` with raising stubs, run the
  full generator, assert it completes. Better still as a property test that subsumes both: consume
  1,000 draws from the global stream, then generate, and assert the output is byte-identical to a
  fresh process. That single assertion is the real content of `US9.3` and I would make it a criterion.
- `AC9.4.1`, `AC9.4.2` — ordinary tests. Fine as written.

**Needs rewriting to be implementable:**

- **`AC9.2.2`** ("scanned for query construction, occurs only in the compiler and the ungoverned
  harness") is defeatable and noisy as a textual scan. If the graph layer uses SPARQL, every governed
  graph query contains the literal `SELECT`, so a keyword grep flags the module the constraint is
  meant to protect. Replace the textual scan with a structural one, which is both stronger and
  false-positive-free: **no module outside `meaninggate.semantic.compiler` and the ungoverned harness
  imports the database driver at all**, asserted by the same import-graph closure already needed for
  `AC9.2.1`. Keep a narrow AST check alongside it — no f-string, `%`, `.format`, or `+` building a
  string that reaches an `execute` call outside those two modules — and say "SQL" explicitly so
  nobody applies it to SPARQL.
- **`AC9.2.3`** ("values are bound as parameters rather than interpolated from model-supplied text").
  The parameter-binding half is AST-checkable (every `execute(...)` call in the compiler passes a
  second argument; no string concatenation in the query-building function). "Model-supplied text"
  cannot be traced statically at all. The implementable and much more valuable form is a **runtime
  type-boundary assertion**: for every public governed tool, `typing.get_type_hints` shows every
  parameter annotated as an `Enum` subclass, a `Literal`, or a dataclass composed of those — and no
  parameter annotated `str`. That converts `AC8.2.1`'s "none accepts a free-text query" from a
  code-review claim into an executable check, and it is the single highest-leverage test in the whole
  set for `TC-8`. I would add it as a criterion on `US8.2` and cross-reference it from `AC9.2.3`.
- **`AC9.3.3`** ("suite runs in a different order, it passes") needs a plugin, which means a new pin
  under `TC-2`/`TC-3` — and the obvious candidate is the wrong one. A shuffling plugin that also
  reseeds `random` before each test would mask exactly the global-state problem `AC9.3.2` exists to
  catch, and could make an order-dependent determinism test spuriously pass. Whichever plugin is
  chosen, the criterion should state that the determinism tests run with per-test reseeding disabled,
  and the package must be verified real and published before it is pinned. I have no network access
  here and deliberately do not assert a package name.
- **`AC6.1.4`** ("no column whose name misleads rather than merely underspecifies") is not
  automatable and, with `OQ1` open, not falsifiable either. It should be labelled a human review
  criterion rather than left looking testable. The draft already flags `AC6.1.2`; `AC6.1.4` has the
  same problem and is not flagged.

### 6. Dependency claims: the headline count is wrong, and five stories have missing dependencies

The brief asks whether the dependency claims are correct and complete. Two findings.

**The "six stories are not independent" claim understates the coupling by a factor of three and a
half.** Counting the `Depends on` rows: **21 of the 22 stories declare a dependency**. Only `US5.1`
does not, and it says so explicitly. The assumption line in `stories.md` reads "Six stories are not
independent", which would tell Delivery Planning this backlog is mostly parallelisable when in fact
it is almost entirely serial. That is the one number in this document a planner is most likely to act
on, and it needs correcting to 21 of 22.

**The Coverage summary's story counts are also wrong.** It states "Nineteen stories: 9 reader-facing
(US1–US4), 5 build-facing (US5–US8), 5 structural constraints (US9)". Actual counts: reader-facing
`US1.1`–`US4.3` = **13**; build-facing `US5.1`–`US8.2` = **9**; constraints = **5**; total **27**
items, of which 22 are stories. `9 + 5 + 5` does not equal 19 either, and the total conflates stories
with constraints.

**Missing dependencies**, checked criterion by criterion:

- **`US3.3` is missing `US5.3`.** `AC3.3.1`–`AC3.3.3` each require a generated world containing one
  seeded violation, and `AC3.3.6` explicitly requires that world to come from the generator's
  violation-injection mode — which is `US5.3`. `US3.3` declares only `US7.2`. This is the clearest
  wrong dependency in the set: as declared, `US3.3` looks buildable straight after the ontology.
- **`US7.1` is missing `US7.3`.** `AC7.1.10` requires the metric result record to carry a **graph
  path**, and the graph is `US7.3` (`PU-6`), two layers away and on the other dependency branch.
  Either add `US7.3`, or split `AC7.1.10` so the record's *shape* belongs to `US7.1a` and *population*
  of the graph-path field belongs to `US7.3`/`US8.2`. As it stands `US7.1` cannot pass at the point
  the build order places it.
- **`US1.2` is missing `US4.1`.** `AC1.2.2` requires the six-rate output to appear as the final
  section of the full run — that is the runner.
- **`US2.1` is missing `US3.1`.** `AC2.1.3` requires the `Verified?` row to state the governed side
  was verified against known truth with no differences, which is the verifier's output.
- **`US4.3` is missing `US8.1` and `US8.2`.** `AC4.3.2`–`AC4.3.4` are all model-boundary behaviours
  inside the harnesses, not runner behaviours.
- `US2.2` and `US2.3` declare only their harness, though their criteria describe rendered output
  sections (`AC2.2.3`'s histogram, `AC2.3.1`'s inline markers). That may be a deliberate
  harness-owns-its-output call, but it is inconsistent with `US2.1`, which does declare `US4.1`. Worth
  settling one way.
- **The `US9` constraints have no `Depends on` row at all.** For four of them that is right. For
  `US9.5` it loses the only ordering signal that matters: given §1's measurement, `US9.5` must land in
  increment 1 ahead of `US5.1`. Please give it an explicit sequencing note.
- One inconsistency with upstream rather than internal: the backlog has `PU-12` depending on `PU-10`
  (the runner), while `US3.5` declares only `US8.2`. `US3.5` looks right to me — authoring the
  question set needs no runner — so the backlog's edge is sequencing rather than dependency, and the
  divergence should be noted rather than silently resolved.

### 7. Three criteria that contradict other criteria, and would mislead the implementer

- **`AC7.1.9` can fail while `AC7.1.3`–`AC7.1.8` all pass, and vice versa.** Measured adjacent gaps
  are 2.9, 2.5, 4.5, 3.0 and 5.2 percentage points. With +/-2pp permitted on each rate independently,
  any adjacent pair less than 4pp apart can legally invert — that is three of the five gaps (1 to 2,
  2 to 3, 4 to 5). So a correct implementation over a materially different world (assumption A3, which
  is *required* for the tolerance to mean anything) may honestly invert definitions 2 and 3 and fail
  `AC7.1.9`. The ordering assertion is not implied by the tolerance and is in tension with it. The
  criterion should either state which orderings are load-bearing (1 highest and 6 lowest, which have
  4.5pp+ of headroom at both ends) or accept that strict six-way ordering is a flaky check.
- **`AC1.1.3` and `AC7.1.9` say different things about the same number.** `AC1.1.3` requires the
  spread to be "at least the confirmed ratio"; `AC7.1.9` requires it "within its confirmed band".
  Neither names a value. The measured ratio is 3.4x, and because the denominator is the *smallest*
  rate, +/-2pp on 7.6% is +/-26% relative: propagating the tolerance gives a legitimate band of
  roughly **2.5x to 5.0x**. "At least 3.4x" is therefore a criterion a correct implementation may
  honestly fail. Make both criteria say "within the band", and name the band.
- **`AC4.1.3` contradicts `AC2.2.5` and `AC4.3.3`.** `AC4.1.3` requires the actual model-call count to
  match the header estimate; `AC4.3.3` requires retries with backoff and `AC2.2.5` requires retries to
  be visible in the record. A single throttled call makes actual exceed estimate and fails `AC4.1.3`
  on a perfectly good run. The criterion should count planned *iterations* (23 by default: 20
  ungoverned + 3 governed) and report retries as a separate visible figure. While there: `FR9.3`
  states "twenty-three by default" and that number survives nowhere in the stories — `AC4.1.2` says
  only "the expected number".

### 8. The hardest implementability problem in the set is not flagged anywhere

`AC3.2.2` requires three governed runs to produce answers that are "identical", and `NFR2` sharpens
that to "character for character". `AC8.1.3` requires identical model **and identical temperature**
on both harnesses (`TC-5`). `NFR7` expects the ungoverned side to show at least 5 distinct answer
values across 20 runs, which needs temperature above zero.

Those cannot all hold if "answer" means the generated prose. At non-zero temperature an LLM will not
emit character-identical prose three times; and even at temperature 0 a hosted model is not
bit-deterministic, so `AC3.2.2`'s "any difference is reported as a failure" would make the demo fail
intermittently on a property outside this project's control — in front of Sam, on the criterion
Sam cares about most.

The defensible reading is that what must be identical across the three governed runs is the
**structured claim set** the governed path produces — the metric values with their versions,
denominators, lineage identifiers, policy citations and graph paths, the root cause, the accountable
party — while prose wording may vary. That is also the thing `VC-2` actually cares about, and it is
exactly what `AC7.1.10`'s record type makes available to compare. `AC3.2.2` and `NFR2` should be
narrowed to the structured payload, with prose variation explicitly permitted and stated in the
output so Sam is not misled.

This is a judgement call with a real trade-off (narrowing `NFR2` weakens a confirmed success
criterion's apparent strength), so per the stage plan I think it belongs in front of the human rather
than being settled in integration.

### 9. Coverage over-claims in `traceability.json`

Four requirements are marked `OK` with a target story that has no criterion covering them:

- **`FR3.5`** ("each eligibility rule has exactly one implementation") -> `US7.1`. No criterion in
  `AC7.1.1`–`AC7.1.12` asserts single implementation. It is structurally a source-scan constraint and
  belongs in `US9` beside `AC9.2.2`. The implementable form: the CARC/CLP02 value sets exist only as
  metric-definition data, and no module outside the compiler references them in a filter — checkable
  with the import-graph machinery already required.
- **`FR8.6`** (report the distribution's shape against a stated expectation, with no verdict) ->
  `US2.2`. `AC2.2.1`–`AC2.2.5` cover sample size, per-run fields, the histogram, the no-single-run
  rule and error outcomes — but not the expected-versus-observed report with no pass/fail. That is
  the criterion which protects against the pressure to rig the schema that `VC-7` exists to resist,
  and it is the one missing.
- **`FR12.1`** ("absorbed into the package and keep an importable module name") -> `US7.1`, `US9.5`.
  No criterion says the file is moved into the package under an importable name. `AC7.1.12` covers the
  digest; `AC9.5.x` covers the freeze, the pin and the comment. Given §2, this needs a criterion of
  its own precisely so the rename-without-import resolution is written down.
- **`NFR8`** (default test command needs no credentials, no network, zero spend) -> `US1.1` via
  `AC1.1.5`, which is about the six-rate *command*, not the test suite. The suite-level property is
  unowned, and it is load-bearing: `AC2.2.1` requires at least 20 live calls in a full run, so the
  suite must verify `FR8.3`/`FR8.4` against a **recorded** run artifact rather than by calling the
  model. No criterion says where that record lives (`OQ3`/`OQ4` circle it without landing), and
  without one an implementer will reasonably write a suite that spends money.

### 10. Nothing owns Construction's first act

`team.md` states plainly that "a dependency manifest has to exist before any runner, linter, or type
checker can, and that manifest is Construction's first act". No story owns creating `requirements.txt`,
`pyproject.toml`, the virtual environment, or the `meaninggate/` package tree; `NFR11` is deferred to
the NFR stage by `[Q4]` and `AC4.2.1` only *consumes* an install that already works. The mandated
`master` -> `main` rename likewise has no story or criterion, and it is a precondition for the first
Bolt worktree. I am not arguing these must become user stories — none has a persona — but if they are
Delivery Planning's business, `stories.md` should say so explicitly, because right now the gap reads
as an omission rather than a decision.

## Positions

- AGREE: Keeping `US9` as five labelled structural constraints rather than dressing them as user
  stories is right, and four of the five are implementable as automated checks with the techniques in
  §5.
- AGREE: Recording dependencies rather than claiming false independence is the correct call given a
  strictly bottom-up build order; the mechanism is sound even where individual claims are wrong.
- AGREE: The uneven granularity of `[Q3]` is applied honestly in most places — `US3.3`, `US2.2` and
  `US7.3` are fine-grained exactly where the work is most easily faked.
- AGREE: `AC3.1.2`'s provenance criterion and `US9.1`'s import-graph assertion are the right pair for
  keeping the oracle out of the system under test, and both are genuinely mechanisable.
- AGREE: The draft's own admission that sizing is unvalidated and that `US7.1` may need splitting is
  accurate; §3 supplies the split.
- OBJECT: `AC3.2.2` and `NFR2` require character-identical prose from three LLM runs at a temperature
  that `NFR7` needs to be non-zero — unbuildable as written, and flaky even at temperature 0 (§8).
- OBJECT: `US7.1` bundles two proto-Units and a slice of a third across twelve criteria, one of which
  (`AC7.1.12`) must be delivered before layer 1 while the story sits at layer 3 (§3).
- OBJECT: `US3.3` omits `US5.3`, and `US7.1` omits `US7.3` — both stories are undeliverable at the
  point their declared dependencies place them (§6).
- OBJECT: "Six stories are not independent" is wrong; 21 of 22 declare a dependency, and the Coverage
  summary's `9 + 5 + 5 = 19` does not describe the 27 items present (§6).
- OBJECT: `US9.5`'s Rationale names dead-code removal, which no linter will attempt; the measured
  threat is a reordering refactor that shifts every figure and slips inside the +/-2pp tolerance (§1).
- OBJECT: `AC9.3.2`'s universal quantifier contradicts `FR12.1` the moment the globally-seeding
  reference module is absorbed into the package (§2).
- OBJECT: `AC9.5.1` asserts a counterfactual no test can observe, and simultaneously forbids the
  rename `FR12.1` mandates and the comment `AC9.5.3` mandates (§1).
- OBJECT: `AC9.2.2`'s textual scan for query construction would flag the graph layer if it uses
  SPARQL, and is trivially defeated otherwise; the structural driver-import form is stronger (§5).
- OBJECT: `AC4.1.3` (actual calls match the estimate) contradicts `AC4.3.3` and `AC2.2.5`, which
  mandate retries (§7).
- OBJECT: `AC1.1.3` ("at least the confirmed ratio") and `AC7.1.9` ("within its confirmed band") make
  different claims about the same number, and neither names a value; the measured band is about 2.5x
  to 5.0x against a point value of 3.4x (§7).
- OBJECT: `AC7.1.3`–`AC7.1.8` carry no expected values, which is the half of confirmed answer `[Q5]`
  option A that promised "worked expected values"; §0 supplies the six figures and the stdout digest.
- OBJECT: `FR3.5`, `FR8.6`, `FR12.1` and `NFR8` are marked covered in `traceability.json` against
  stories that contain no criterion for them (§9).
- OBJECT: `AC6.1.4` is presented as testable but is neither automatable nor falsifiable while `OQ1`
  is open; `AC6.1.2` is flagged and it is not (§5).
