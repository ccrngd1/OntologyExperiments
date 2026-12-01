# Discovered Rules

> Hard constraints only. Every rule below is either something the human stated in
> the practices-discovery interview (cited as `Q1`..`Q9`) or a boundary already
> confirmed in `ideation/feasibility/constraint-register.md` and
> `ideation/scope-definition/scope-document.md`, restated in rule form. Each rule
> names its source.
>
> Anything the reviewers proposed that the human did not elevate is **not** a rule.
> Two of the three reviewers said so explicitly about parts of their own
> contributions, and we have respected that: those items sit under "Candidates not
> promoted" below, and they stay there until a human elevates one. Working
> conventions we are adopting deliberately — negative controls, owned randomness,
> the typed metric record, the SQL confinement, the error-handling policies — live
> in `team-practices.md`, which is where a practice belongs.
>
> Two boundaries on what we admitted. First, these rules govern **how we build and
> commit**; several confirmed technical constraints (`TC-4`, `TC-9`, `TC-10`) are
> product-shaped requirements about what the system must be, they bind already
> through the register, and they belong to requirements analysis rather than to the
> team's practice guardrails. `TC-8` is the one exception, admitted because it is
> the product constraint an agent is most likely to breach while writing code.
> Second, each rule is written on exactly one physical line, because the promotion
> tool treats one line as one rule.

## Mandated

- ALWAYS generate every dataset synthetically from the project's seeded generator, and treat that generator as the only source of data in this repository (constraint DC-1, confirmed hard constraint).
- ALWAYS pin every dependency to an exact version in `requirements.txt` (constraint TC-2, confirmed).
- ALWAYS confirm a package is real and published before declaring it as a dependency (constraint TC-3, confirmed).
- ALWAYS use `ruff` for lint and format, `mypy` for type checking, and `pytest` for tests, with tool configuration in `pyproject.toml` and exact dependency pins in `requirements.txt` (interview Q7, human-stated).
- ALWAYS keep the path from a clean clone to a running demo working through `pip install -r requirements.txt` and the documented run command, with no manual setup step that is not documented (constraint LC-2, confirmed success criterion).
- ALWAYS build and run against Python 3.11 or newer inside the project's dedicated virtual environment (constraint TC-1, confirmed; satisfiable today with the verified Python 3.12.13 interpreter at `~/.local/bin/python3.12`).
- ALWAYS make data generation deterministic from a fixed seed, such that reruns are byte-identical (constraint TC-7, confirmed success criterion).
- ALWAYS prove the governed answer correct by diffing it against the generated ground-truth manifest for a zero diff, with that manifest emitted by the generator from the generative process rather than by querying through the semantic layer, instead of asserting that the answer is correct (constraint VC-1, confirmed success criterion).
- ALWAYS assert run-to-run identity of the governed answer in tests rather than describing it in prose (constraint VC-2, confirmed success criterion).
- ALWAYS test the validation gate in both directions as the subject under test, with a passing test asserting that the gate rejects each seeded semantic violation shape and accepts clean data (constraint VC-4, confirmed success criterion).
- ALWAYS resolve every governed claim to a metric version, a graph path, a policy citation, and a lineage identifier (constraint VC-6, confirmed success criterion).
- ALWAYS use the identical model and identical temperature on both harnesses, so any divergence is attributable to semantics rather than to the model (constraint TC-5, confirmed).
- ALWAYS make every one of the at least 20 ungoverned iterations a distinct model call (interview Q4, human-stated; constraint OC-1, confirmed).
- ALWAYS resolve the trunk, the Construction worktree base, and the merge target to the branch `main` (interview Q2, human-stated).
- ALWAYS keep every application source file under version control (interview Q8, human-stated).
- ALWAYS ship a licence file granting the recipient the right to use the repository before it is shared with anyone outside the team (interview Q8, human-stated).
- ALWAYS give code identifiers, metric definition names, ontology terms, and test names that carry their domain meaning, with the generated warehouse's column names as the single exception (interview Q6, human-stated).

## Forbidden

- NEVER allow real protected health information or personally identifiable information to enter this repository at any point (constraint DC-1, confirmed hard constraint; constraint DC-2's conclusion that no regulatory framework attaches is void the moment this is broken).
- NEVER declare or install a fabricated, renamed, or unverified package name (constraint TC-3, confirmed).
- NEVER present the ungoverned result as a single selected run instead of a distribution across runs (constraint VC-5, confirmed success criterion).
- NEVER let a cached model response stand in for measuring a run or manufacture variance that was not observed; a cache may only replay a recorded set of distinct runs for someone who cannot make live calls (interview Q4, human-stated).
- NEVER manufacture the ungoverned harness's failure by rigging the schema; the ambiguity must be modelled on real payor naming conventions even though that is the harder road (constraint VC-7, confirmed success criterion).
- NEVER rename, clarify, or lint the generated warehouse's deliberately cryptic column names; their realistic ambiguity is a confirmed requirement rather than debt (constraint VC-7 and product unit PU-2, confirmed; interview Q6).
- NEVER have the model author SQL on the governed path; governed queries are compiled deterministically from typed metric requests (constraint TC-8, confirmed).

## Candidates not promoted

Well-founded proposals that no human has elevated to a hard constraint. They are
written as topics rather than as `ALWAYS`/`NEVER` lines on purpose, so nothing here
can be promoted by accident. Where one is already covered as a working convention,
that is noted — a practice in `team-practices.md` binds Construction through the
team's practice file without claiming to be a human-stated rule.

1. **Freezing the reference spike until its output is pinned.** All three
   participants agree the load-bearing random draw at `six-denial-rates.py:36` must
   not be touched by a linter autofix, refactor, or import reorder before a
   golden-output check exists, and the security reviewer proposed it as a rule. The
   interview did not ask the human to elevate it. It is a practice in
   `team-practices.md` § Code Style.
2. **The three declined enforcement mechanisms for synthetic-data-only.** Data-shaped
   and secret-shaped ignore rules, a test asserting no data file is under version
   control, and a pre-push secret-and-data scan were each proposed and each
   **explicitly declined** (`Q5`). They are recorded here as declined, not pending.
3. **Cryptographic hash pinning and `--require-hashes`.** Proposed on the grounds
   that exact version pins leave the transitive tree floating and that a hash, not a
   version string, is what defeats a substituted artifact. The interview adopted the
   toolchain in `Q7` without it, and did not ask about hashes.
4. **`pip-audit`, `bandit`, and a pre-commit hook.** Proportionate suggestions, none
   put to the human. The same contribution is explicit that CodeGuru Security,
   Inspector, Snyk, Security Hub, and GuardDuty are all disproportionate here and
   should not enter the practice, and that dynamic security scanning does not apply
   at all — there is no service, no endpoint, and no deployed environment.
5. **Fail loudly on an empty denominator.** Nobody stated it as a constraint. It is
   a working convention in `team-practices.md`, expressed as the metric layer's
   return type rather than as a guard clause.
6. **A quality gate before merge.** There is nowhere for one to run, and the
   interview settled tooling adoption without settling enforcement.
7. **A numeric coverage floor.** Actively displaced rather than pending: `Q7`
   dropped it in favour of the confirmed verification criteria.
8. **Mandatory type annotations everywhere.** The interview adopted `mypy` over
   `meaninggate/`; how strict its settings become is a Construction decision, and
   the practice asks for annotations on new function signatures at package
   boundaries.
9. **Obviously fictional generated values (risk R-7).** The register records that
   converting this risk into a constraint was offered and **not** selected, so it
   remains a risk with a practice as its mitigation, and it is written as a
   convention in `team-practices.md` § Code Style rather than as a rule.
10. **Structural enforcement of the SQL boundary.** The import-graph assertion and
    the source scan that would make `TC-8` mechanically checkable are conventions in
    `team-practices.md`; the promoted `TC-8` rule states the constraint itself,
    which is what the human confirmed.
