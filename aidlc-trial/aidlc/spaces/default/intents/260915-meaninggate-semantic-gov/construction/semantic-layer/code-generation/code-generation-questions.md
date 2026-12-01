# Code Generation Questions — unit `semantic-layer`

## Plan Approval

The plan is in `./code-generation-plan.md` and the test instructions in
`./unit-test-instructions.md`. Both derive from four design stages that are all `READY`.

**What gets built.** Eight source modules under `meaninggate/semantic_layer/` and six test
modules plus `_support.py` under `tests/semantic_layer/`, implementing **checks 2–80** of
`../infrastructure-design/cicd-pipeline.md`. Check 1 is the verification script that already
exists and exits 0 with 18 checks. Every check from 2 to 80 is covered exactly once by the
test instructions — derived and verified, not read down the list.

**The unifying problem is that this unit fails silently.** A wrong exclusion, an unsafe
predicate or a missing provenance field each produce a confident wrong number rather than an
error. Four properties were established by **running** this project's own code, and three
contradict what a reasonable author would write first:

- A front-end rejection produces **no warehouse row** — 485 distinct claims against a true
  500 — so definition 1 is uncomputable from the warehouse and draws from the semantic graph.
  A compiler that quietly used the warehouse returns a believable **22.7% where the truth is
  25.0%**, and every other criterion still passes.
- A bare `NOT IN` over a nullable coded column returned **26 rows where 826 is correct**.
- `ADJ_TYP_CD = 'D'` means **denied**, not duplicate; misreading it drives definitions 5 and 6
  to numerator **zero**.
- The row carries the **claim's** status code, not the line's, inflating definition 3 from
  **191 to 403**.

Each of those wrong answers is now a **negative control with its measured figure as the
assertion** — 32 of the 80 checks are controls.

**The most important check is number 3**: mutate a definition and assert the diff goes
non-zero. It is what proves the zero diff is not a tautology, and it sits in this unit because
only this unit can mutate a definition. The plan requires the mutation to change an
eligibility *outcome*, and the reviewer confirmed a vacuous mutation makes the check fail
loudly rather than pass.

**One requirement that is not a preference.** The registry must declare its six definition
names as **its own literals**, never by importing `synthetic_data`'s constant. Check 46
asserts set equality across the two units; importing would compare a value against itself and
could never detect drift. Spelling the names twice is the point.

**What the plan deliberately does not do:** no whole-system zero diff (that is the
verification unit's, and an oracle inside the path under test proves code equals itself), no
`dollars_at_risk` expected value (no criterion states one), and no line-coverage gate (none is
affirmed).

**One thing worth your attention.** Step 1 resolves an open mechanism by execution before
anything depends on it: whether the executor accepts a pre-materialised graph or materialises
on demand. Nine checks touch definition 1, and materialising at the production world is most
of check 1's measured **~120 seconds** — so the choice decides whether that cost is paid once
per run or once per call.

**Two carried corrections the code resolves.** `C11` declares `@dataclass` on an `Enum`, which
parses and then raises at execution — `ResultKind` here is a plain enumeration. And the
`ORDER BY` rule is unconditional, after both `BR2.9` and `NFR2.2` were drafted scoping it to
multi-row queries and corrected against the frozen `mandatory_ordering` contract.

[Approval Fingerprint]: sha256:v3:96aa713ec2e90fbe78a5695433867f9a6af6952cd4f01a983dbae534acf39454
[Planned Source]: 0255b8d6c6fc430f69ebe3b7339320d3c4fc9d7415134729b13c3b3d22cd044c

- "Approve Plan" — proceed to code generation
- "Request Changes" — say what should change and the plan is revised first

[Answer]: Approve Plan
