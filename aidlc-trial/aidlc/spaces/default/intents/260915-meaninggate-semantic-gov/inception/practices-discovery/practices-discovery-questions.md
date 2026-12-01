# Practices Discovery — Interview

These questions settle how this project works. The answers are promoted into the team and
project rule files, where every later stage reads them — so they outlive this workflow.

Context. The draft was written by the release engineer from what evidence exists, then inspected
independently by three reviewers who did not see each other's work. Two of the five areas had no
evidence at all (Way of Working, Deployment) because there is one commit, one branch, one author,
no remote, and no CI. Only what the draft and the reviews could not settle is asked here.

One correction first, because it changes an earlier finding: **Python 3.12.13 is available** at
`~/.local/bin/python3.12` with working virtual-environment support. The feasibility
assessment reported 3.9.25 as the only interpreter and treated the version floor as a hard gap.
That was wrong. The floor is satisfiable now, and the draft repeats the error — it will be
corrected at integration.

## Q1. Build a thin end-to-end slice first?

A walking skeleton is a minimal version that runs the whole way through, built first to prove the
pieces connect before the real features go in.

There is a genuine conflict to settle here. The process configuration for this size of project
turns the skeleton ceremony on. But your approved scope document sequences strictly bottom-up,
treats nothing before the two agents as worth showing, and records that you were offered exactly
this kind of early thin slice and declined it. Both cannot hold.

A. No skeleton ceremony. The first build increment is the generator and its ground-truth manifest,
   run as an ordinary gated increment. This matches the sequencing you already approved.
B. Yes, run a skeleton first — a thin slice touching every layer, before the real work. This
   reverses the sequencing decision recorded in the scope document.
C. No ceremony, but the first increment must prove it can reach every layer even if each is a
   stub, so integration risk surfaces early without reversing the confirmed order.
X. Other (please specify)

[Answer]: A

## Q2. The trunk branch is named `master`, not `main`

Every branching default in this project resolves the build branch to `main`, so left as it is, the
first Construction step would look for a branch that does not exist. Separately, `master` is on
the list of terms we avoid.

A. Rename the trunk to `main`. Matches every default, removes the non-inclusive term, and costs
   one command while the repository has one branch and no remote.
B. Keep `master` and record it as this project's trunk name, so the branching practice names
   `master` explicitly wherever a base or target branch is resolved.
X. Other (please specify)

[Answer]: A

## Q3. When are tests written relative to the code they check?

The draft says tests come after implementation. Both the quality reviewer and the release engineer
independently disagreed, for the same reason: two layers already have their expected answers in
hand before the code exists. The ground-truth manifest is the oracle for the governed answer, and
the six reference rates are already measured. A third case, the validation gate, is specified up
front — its required behaviour in both directions is written down before any shape file exists.

A. Mixed, and say so honestly: where an expected answer already exists, write the check first;
   everywhere else, implement then test. This is what the confirmed criteria actually describe.
B. Tests after implementation throughout, accepting that for two layers the check will be written
   against an answer that was already known.
C. Tests first throughout, for every layer.
X. Other (please specify)

[Answer]: A

## Q4. May a cached model response count toward the twenty-plus runs?

Two things you have already confirmed are in conflict. Caching is permitted for reproducibility.
The ungoverned answer must be shown as a distribution across at least twenty runs. But replaying
one cached response twenty times satisfies the letter of the second while manufacturing the
distribution entirely — the spread would be an artifact of the cache, not a finding about the
agent.

A. No. Each of the twenty-plus runs must be a distinct model call. Caching may replay a *recorded
   set* of distinct runs for someone who cannot make live calls, but a cache may never
   manufacture variance that was not observed.
B. Yes, cached responses count. Reproducibility matters more than run independence here.
C. No cache at all. Every run is live, every time, and reproducibility applies only to the
   governed path.
X. Other (please specify)

[Answer]: A

## Q5. How should the synthetic-data-only rule actually be enforced?

You confirmed synthetic data only as a hard constraint, and the compliance position rests entirely
on it: no regulatory regime attaches *because* that rule holds. But the security reviewer found it
has no mechanism at all. The ignore file contains no data-shaped or secret-shaped pattern, there is
no commit hook, and the warehouse will write a database file on every single run. A rule that
cannot fail is not a control.

Which enforcement should exist (select all that apply)?

A. Ignore rules for every data and credential shape the project can produce — database files,
   CSV, Parquet, environment files, keys — added before the first commit.
B. A test that asserts no data file is under version control, so the claim is verified the same
   way every other claim in this project is verified rather than merely asserted.
C. A scan for secrets and data shapes before anything is pushed.
D. None of these. The rule stands on discipline alone.
X. Other (please specify)

[Answer]: D

## Q6. Two kinds of naming, one of them deliberately unhelpful

The draft proposes that names should carry their meaning. The developer reviewer objected that
this is exactly backwards for one part of the system: the warehouse's column names must be
realistically cryptic, because an agent that finds a clear schema has nothing to be confused by,
and the confirmed criteria require that ambiguity to be real rather than rigged. Promoted as
written, the rule would licence a future contributor to "improve" the wide table and destroy the
demonstration's premise.

A. Two registers, stated explicitly: code identifiers carry their meaning and stay
   domain-faithful; the warehouse's column names deliberately imitate real payor conventions and
   must not be clarified. Anyone tempted to tidy the second is breaking the demo.
B. One rule — names carry meaning — with the warehouse handled as a one-off exception noted
   elsewhere.
C. No naming practice at all; leave it to whoever writes each layer.
X. Other (please specify)

[Answer]: B

## Q7. What tooling gates a change, and how much test coverage is required?

Nothing exists today: no linter, no formatter, no type checker, no test runner installed on the
target interpreter, no coverage measurement, no continuous integration. The default for this size
of project attaches an eighty-percent line-coverage floor and requires tests to run before merge —
and because it is a default, staying silent leaves it in force while nothing can measure it.

The developer reviewer proposed a concrete toolchain: `ruff` for linting and formatting, `mypy`
for type checking, `pytest` for tests, with tool configuration in `pyproject.toml` and exact
dependency pins in `requirements.txt`. The quality reviewer advised against a bare coverage floor,
and recommended excluding the model-calling layer from any floor that is adopted.

A. Adopt that toolchain, and set the coverage floor at eighty percent excluding the
   model-calling layer, which cannot be measured meaningfully.
B. Adopt that toolchain, and drop the numeric coverage floor entirely: the confirmed
   verification criteria are a stronger and more specific bar than a percentage.
C. Adopt that toolchain and keep the eighty-percent floor with no exclusions.
D. Defer all tooling decisions to Construction.
X. Other (please specify)

[Answer]: B

## Q8. Where does this get published, and does the source get committed?

Clone-and-run is a confirmed success criterion, but the one application file is untracked, there
is no remote configured, and no licence file exists — so today there is nowhere to clone from and
no usage grant for anyone who did. The commit metadata also carries an authoring email address,
which is cheap to change now and expensive later.

A. Commit the source and settle the licence now; treat choosing a publication target as a separate
   later step. The immediate gap is that the code exists in one untracked copy on one machine.
B. Commit the source now and defer both licence and publication target.
C. Settle publication target and licence together before committing anything.
D. Not yet decided — record as an open risk.
X. Other (please specify)

[Answer]: A

## Q9. Deployment: is there anything to deploy?

The draft says the deployment default — deploy on merge to staging, gate production on approval —
is not merely unaffirmed here but inapplicable: there is no service, no environment, no
integration boundary, and every operations stage is out of scope for this workflow. What a reader
does instead is clone the repository and run one command.

A. Record plainly that this project has no deployment: distribution is the repository itself, and
   "shipping" means the demo runs correctly from a clean clone. Do not carry an inapplicable
   staging-and-production practice into the rules.
B. Record the standard staging-and-production practice anyway, as a forward-looking placeholder
   for if this ever becomes a service.
X. Other (please specify)

[Answer]: A

## Consolidated Summary Confirmation

Summary of confirmed answers:

- Walking skeleton: no ceremony. The first build increment is the generator plus its ground-truth
  manifest, run as an ordinary gated increment, matching the confirmed bottom-up sequencing. [Q1]
- Trunk branch: renamed to `main`. [Q2]
- Testing cadence: mixed, recorded as `custom` — where an expected answer already exists (the
  reference spike's pinned output, the ground-truth manifest, the six already-measured reference
  rates) the check is written first; everywhere else implement then test. [Q3]
- Ungoverned runs: each of the twenty-plus must be a distinct model call. A cache may replay a
  recorded set of distinct runs for someone who cannot call live, but may never manufacture
  variance that was not observed. [Q4]
- Synthetic-data-only: stands on discipline alone. Data-shaped ignore rules, an asserting test, and
  a pre-push scan were each offered and declined. The rule is recorded unsoftened, with its
  unenforced status stated plainly rather than papered over. [Q5]
- Naming: one rule — names carry their meaning — with the warehouse's deliberately cryptic column
  names as a stated exception, made unmissable so no future contributor clarifies the wide table.
  [Q6]
- Tooling: adopt `ruff`, `mypy`, and `pytest`, with tool configuration in `pyproject.toml` and
  exact dependency pins in `requirements.txt`. The numeric coverage floor is dropped; the confirmed
  verification criteria are the bar instead. [Q7]
- Publication: commit the source and settle the licence now; choosing a publication target is a
  separate later step. [Q8]
- Deployment: none. Distribution is the repository itself and shipping means the demo runs
  correctly from a clean clone. The inapplicable staging-and-production default is not carried into
  the rules, not even as a placeholder. [Q9]

Correction recorded during this stage: Python 3.12.13 is available with working virtual-environment
support, so the version floor is satisfiable today. The feasibility assessment's claim that 3.9.25
was the only interpreter was wrong, and the blocker conclusion drawn from it is withdrawn.

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
