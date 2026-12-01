**Collaborator:** aidlc-devsecops-agent

## Contribution

Assignment: lint and format rules, static and dynamic security analysis, secret
scanning, dependency scanning, and supply-chain controls.

### Headline

There is no existing security posture to audit, and the lead's draft is right to
avoid inventing one. But the draft goes further than the evidence forces: across
all five practice sections it contains **no security, secret-scanning,
dependency-scanning, or supply-chain content of any kind**. `Code Style` reaches
linter and formatter and stops there; `Deployment` asks where the repository gets
published without asking what must be true of it before it is published.

That omission is defensible only if the current security finding holds. It does
not. `code-quality-assessment.md` § Security Assessment records eight clean rows
and then says the thing that matters plainly: the nil attack surface "is not a
security posture the team has built; it is a consequence of the code's scope, and
it will change completely the moment a warehouse or an LLM boundary is added."
The confirmed build adds **three** such boundaries — DuckDB file I/O at layer 2,
an LLM with an arbitrary-query tool at layer 5a, and AWS Bedrock over the network
at layer 5 — and `architecture.md` records that the project today has *zero*
integration boundaries. Every clean row inverts inside the scope we have already
approved.

So the practice has to be set now, in this stage, before the boundaries exist.
That is also the only moment it is cheap: adding a data-shape ignore rule to a
repository with no data files costs one commit; adding it after a `.duckdb` has
been committed costs a history rewrite.

### 1. DC-1 is a rule with no mechanism, and the enforcement gap is verified

This is the most important thing in my contribution.

`discovered-rules.md` correctly promotes DC-1 to `NEVER allow real protected
health information or personally identifiable information to enter this
repository at any point`, and correctly attaches the consequence that DC-2's
"no regulatory framework attaches" conclusion is void the moment it breaks. The
rule is right. It is also, as written, **unfalsifiable** — nothing in this
repository could ever cause it to fail, because nothing checks it.

Verified first-hand this turn: `.gitignore` was read in full. It contains
patterns for Node build output, editor droppings, and the AI-DLC workspace
layout, and **not one data-shaped or secret-shaped pattern**. Specifically absent:
`*.csv`, `*.tsv`, `*.parquet`, `*.duckdb`, `*.db`, `*.sqlite*`, `*.xlsx`, `.env`,
`*.pem`. `.git/hooks/` holds sample hooks only — no active hook — and
`.pre-commit-config.yaml` is absent.

The shipped `.gitignore` is a Node-flavoured default (`node_modules`, `dist`,
`npm-debug.log*`) plus the AI-DLC workspace layout, and it covers **nothing about
Python**. Direct proof is sitting in the working tree right now: `git status`
reports `?? __pycache__/` — untracked, unignored, and one `git add -A` from being
committed. If the ignore file does not cover the most predictable Python byproduct
there is, it certainly does not cover a warehouse file.

The decided stack makes this concrete rather than theoretical: DuckDB is the
in-process warehouse, so a database file **will** exist on disk during every run,
and today there is nothing between it and a `git add -A`. The realistic breach of
DC-1 is not malice. It is a contributor who drops a real extract next to the
generator to "check the definitions against production", or an agent that commits
the working tree wholesale. Both are one command, and both are silent.

Proposed, and in my view these have standing already because they mechanize a
constraint the human has confirmed rather than adding a new one:

- `ALWAYS deny data-shaped and secret-shaped paths in .gitignore (*.csv, *.tsv, *.parquet, *.duckdb, *.db, *.sqlite*, *.xlsx, *.pem, .env), and admit an exception only by naming the specific file and its reason in the commit that adds it (constraint DC-1, mechanized).`
- `ALWAYS assert in the test suite that no data-shaped file exists under version control and that every data path the code reads resolves inside the generated output directory (constraint DC-1, mechanized).`

The second one matters more than it looks. This project's own stated ethos is
`VC-1`: correctness is verified, never asserted. DC-1 is currently the one
load-bearing claim in the whole initiative that is asserted and never verified,
and it is the claim the entire compliance position (DC-2) rests on. A test that
fails when a data file appears converts the project's most important policy into
the same kind of evidence it demands of everything else. It costs about fifteen
lines.

### 2. Where does the ground-truth manifest live, and where does the model cache live?

Two on-disk artifact classes the confirmed decisions require, and which no
artifact in this workflow has yet placed:

**The ground-truth manifest.** `VC-1` requires the governed answer to be diffed
against a generated ground-truth manifest for a zero diff. If that manifest is
committed, it is the one synthetic-data file in the repository, and the
deny-by-default rule above needs a named exception for it. My recommendation is
to **generate it and not commit it**: `TC-7` makes generation byte-identical, so
a committed copy buys nothing and costs the absoluteness of the ignore rule.
Keeping the repository at *zero* data files makes the check trivially auditable —
any data file is a finding, with no allowlist to reason about.

**The Bedrock response cache.** `OC-1` confirms "caching permitted for
reproducibility only". Nobody has said where that cache lives, what it contains,
or whether it is committed — I checked the scope document and the constraint
register; neither places it. This is a genuine gap with a security edge. A
Bedrock response cache is a new file class written by the demo, and there is an
attractive argument for committing it: a prospective customer with no Bedrock
access could then reproduce the 20-plus-iteration ungoverned distribution from a
clean clone, which serves `LC-2` and `VC-5` well. If we do that, the cache
becomes a **shipped artifact** and needs the same scrub as any other: no
credentials, no account identifiers, no request headers, no session tokens, and
no model output that happens to name something real. This should be an interview
question, not a Construction improvisation.

### 3. TC-6's credential path, against a repository intended to be shared

`TC-6` routes model access through `boto3` and the machine's default credential
chain. Verified on this machine: `~/.aws/credentials` exists as a long-lived
static credentials file (mode 600), and `AWS_REGION` plus
`AWS_EC2_METADATA_DISABLED` are set in the environment. The credential chain
resolution itself is fine and is the right design for a demo — the recipient
supplies their own credentials.

The exposure is not the chain, it is what gets written down around it. A Bedrock
inference-profile ARN embeds an AWS account identifier. A hardcoded `--profile`
name leaks internal naming. `intent-statement.md` records an unconfirmed
repository home of `github.com/cc/ProtoGensis` — if publication is to a
public remote, git history is permanent and deletion is not a remedy.

- `NEVER hardcode an AWS account identifier, profile name, role ARN, or inference-profile ARN in source, configuration, tests, or documentation; resolve them from the runner's own environment (constraint TC-6, mechanized).`
- `ALWAYS fail closed with an explicit error when AWS credentials or Bedrock model access do not resolve, and never substitute a canned, stubbed, or cached-as-if-live answer for either harness (constraint TC-6; also VC-5 and VC-7, since a silent fallback would make the contrast theatre).`

That second rule is a security rule and an honesty rule at once, which is why I
want it worded together. A quiet fallback to a stub is exactly the failure mode
that turns `VC-7`'s "realistically ambiguous, never rigged" into an unverifiable
claim.

### 4. R-7 is absent from the draft, and it collides with VC-7 in a resolvable way

Neither `team-practices.md` nor `discovered-rules.md` mentions R-7 — the risk
that the synthetic world resembles a real payor, health system, or member closely
enough to be mistaken for real data. The RAID log is explicit that the hard
synthetic-only constraint "governs where data comes from; it does not by itself
govern whether generated names and identifiers look real", and that the option of
converting this into a constraint was offered and **not** selected. So it stays a
risk needing mitigation, and the mitigation is a practice.

The timing is worth stating precisely, because it changes the priority: R-7 is
**not live today**. I read the generator's record type — the only identifier it
emits is `CLM-%06d`, and there is no member, provider, payor, or organisation
name anywhere in the file. R-7 goes live at layer 2, when the warehouse and the
`VC-7` realistic schema arrive. That is the moment the practice has to be in
place, not before and not after.

There is an apparent tension with `VC-7`, which *requires* realism — and it
resolves cleanly once you separate the two axes:

- Realism belongs in **schema shape, column naming, and code systems**: `CLP02`,
  `CARC`, `277CA`, `CO`/`PR` responsibility groups, the header-versus-line grain
  ambiguity. That is where `VC-7`'s ambiguity actually lives, and it is what makes
  the ungoverned failure evidence rather than a trap.
- Obvious fiction belongs in **values**: member identifiers, subscriber
  identifiers, provider names, NPIs, payor and health-system names.

Nothing in `VC-7` needs a realistic *value* to work. The proposed rules:

- `ALWAYS confine the schema realism that VC-7 requires to column naming, code systems, and structural ambiguity, and keep every generated name and identifier value obviously fictional (risk R-7).`
- `NEVER use a real payor, health system, employer, provider, or member name, a real National Provider Identifier, or a real member or subscriber identifier in generated data, tests, fixtures, or documentation (risk R-7).`

One mechanical suggestion for the interview rather than a rule, because it is a
design detail: real NPIs are ten digits with a Luhn check digit. Generating NPIs
that are deliberately **check-digit-invalid** guarantees by construction that no
generated NPI can collide with a real provider, and it is checkable in one
assertion. Same idea for member identifiers via a reserved obviously-synthetic
prefix. This is the cheap honest answer to R-7 that costs `VC-7` nothing.

### 5. The ungoverned harness is an arbitrary-query surface by design

`TC-9` gives the ungoverned agent "exactly one general query tool and a schema
dump, and no definitions anywhere", and `OC-1` requires at least 20 iterations
with no run cap. Read as a security statement, that is: an LLM with an
arbitrary-SQL tool against a local warehouse, run at least twenty times,
deliberately without guidance. This is correct for the demo and I am not
proposing to narrow it. It does need containment, and nothing in the draft or the
upstream artifacts places any.

- `ALWAYS give the ungoverned harness a read-only connection to a throwaway generated database, with a generous statement timeout and row cap, and no filesystem or network tool beyond that one query tool (constraints TC-9, OC-1).`

And the subtle part, which I think is the most easily-missed interaction in this
whole build: **a resource limit that trips is indistinguishable from a rigged
trap.** If a timeout or row cap fires and the run is scored as a semantic
failure, the demo has manufactured part of its own headline finding, which is
precisely what `VC-7` forbids. So the limits must be generous, and:

- `ALWAYS record a run whose timeout or row cap tripped as an excluded run to be investigated, never as a semantic failure of the ungoverned harness (constraint VC-7, mechanized).`

### 6. Supply chain: TC-2 and TC-3 need a mechanism, and hashes are it

The draft restates `TC-2` (exact pins) and `TC-3` (real published packages only)
as rules. Both are right; neither is checked, and exact pins alone do not deliver
what these two constraints are for.

- **Pins cover direct dependencies only.** The decided stack — `duckdb`,
  `rdflib`, `pyshacl`, `networkx`, `boto3`, `pandas` — pulls a substantial
  transitive tree (`pyshacl` brings `rdflib`, `owlrl`, `prettytable`; `boto3`
  brings `botocore`, `s3transfer`, `urllib3`, `jmespath`). Pinning six names in
  `requirements.txt` leaves everything underneath floating, which undercuts
  `LC-2`'s clone-and-run reproducibility as much as it undercuts supply-chain
  integrity.
- **`TC-3` exists because a name might be invented.** It is in the register
  because a fabricated or hallucinated package name is a live failure mode when
  agents write manifests, and a fabricated name is also exactly the shape of a
  typosquat. The control that actually defeats a substituted, renamed, or
  re-published artifact is a cryptographic hash, not a version string.

- `ALWAYS resolve a package name against the real package index and pin it with a cryptographic hash before it enters requirements.txt, and install with --require-hashes so a substituted or renamed artifact fails the install (constraints TC-2, TC-3, mechanized).`
- `ALWAYS verify the release by running a hash-checked install and the documented run command in a fresh virtual environment from a clean clone (constraint LC-2, mechanized).`

Note the convergence, which is why this is cheap: `LC-2`'s confirmed
clone-and-run success criterion, executed in a *clean* environment with hashes,
**is** the supply-chain check. We do not need a second gate. The only added cost
is a resolve/compile step to produce the fully-pinned hashed manifest.

For vulnerability scanning, `pip-audit` is the proportionate choice: PyPI-native,
reads `requirements.txt`, no account, no service, no CI required. I want to be
explicit that the tools my role normally reaches for — CodeGuru Security, Amazon
Inspector, Snyk, Security Hub, GuardDuty — are **all disproportionate here** and
should not be written into the practice. There is no deployed workload, no
container, no cloud footprint, no pipeline to gate, and `OC-2` confirms no
external approvals. Specifying them would be security theatre and would age
badly in an artifact a customer may read.

Licence compliance is the one supply-chain item that is unresolved and blocking.
`A-4` leaves the licence at Apache-2.0-or-MIT, and no `LICENSE` file exists.
A repository shared with a prospective customer under **no** licence conveys no
grant at all — the recipient legally cannot use it, which defeats the confirmed
value of `LC-2`. The decided stack's licences are, to my expectation, all
permissive and Apache-2.0-compatible (BSD-3, MIT, Apache-2.0), but nothing is
installed in this environment and I have **not** verified a single one first-hand;
that verification belongs at the moment the manifest is written, not here.

### 7. Static analysis: one job worth doing, and one that is not applicable

**DAST does not apply.** No service, no HTTP surface, no endpoint, no deployed
environment, and the whole Operation phase is `SKIP`. I am recording this so
nobody schedules a penetration test or a dynamic scan against a command-line
script. Do not put DAST in the practice.

**SAST has exactly one high-value job here**, and it is not generic scanning.
`TC-8` requires that the governed path never has the model author SQL, and that
queries are compiled deterministically from typed metric requests. That
constraint is usually read as a reproducibility guarantee. It is equally an
injection boundary, and `bandit`'s `B608` check (hardcoded SQL expression) is
precisely the check that catches a string-formatted query slipping into the
governed compiler — the exact regression `TC-8` forbids, caught mechanically
rather than by review. That is a real justification for adopting a Python SAST
tool, scoped narrowly, as opposed to adopting one because it is on a checklist.

- `ALWAYS compile governed SQL from typed metric requests using parameter binding, never by string interpolation of model-supplied or user-supplied text (constraint TC-8, mechanized as an injection boundary).`

### 8. Secret scanning, and the ordering that follows from it

Zero secrets today, verified by the previous stage's pattern search and
consistent with a file that reads no environment variable and makes no network
call. That changes at layer 5.

- `ALWAYS run a secret scan and the data-shape check as a pre-commit gate before the first push to any remote (constraints DC-1, TC-6; git history is permanent and deletion is not a remedy on a public remote).`

Which produces my one strong ordering recommendation, and it differs from the
obvious answer. `D3` means the very next thing that happens to the application
source is a first commit, and `D5` means the very next thing Construction does is
create a manifest. Adopt the controls in the order in which they can still
prevent something:

1. **Data-and-secret `.gitignore` deny rules, plus the licence decision** — before
   the first commit of application code (`D3`).
2. **Pre-commit secret scan and data-shape scan** — before the first push to any
   remote, public or private.
3. **Hash-pinned `requirements.txt` and `pip-audit`** — at the moment the manifest
   is created, which `dependencies.md` establishes is Construction's first act.
4. **`bandit`, scoped to guard the `TC-8` compiled-query boundary** — when the
   DuckDB and Bedrock boundaries land at layers 2 and 5.
5. **Linter and formatter** — *last*, and never with autofix over
   `six-denial-rates.py`.

The conventional instinct is to turn on a linter first because it is the easiest.
Here the linter is the *most* dangerous of the five (see below) and the least
protective, while the secret-and-data hook is the only mechanical enforcement
DC-1 and TC-6 can ever have. Reverse the usual order.

### 9. The linter hazard, and a collision inside the draft's own Code Style section

I fully endorse the lead's finding on `six-denial-rates.py:36` and would promote
it from prose to a rule. The draw is unused on the 8% rejection branch but
advances the shared seeded stream for all 4,000 claims — confirmed empirically in
the scan — so any autofix silently rewrites every figure the project cites as
evidence, with no test to catch it. Formatters are in scope for this hazard too,
not just linters: an import-sorter or a line-reflow that relocates statements can
reorder draws just as effectively as a dead-code removal.

- `NEVER let a formatter, linter autofix, or import-sorter modify six-denial-rates.py until a golden-output check pins its six published figures (defect D2).`

**And a collision the lead should resolve before integration.** `team-practices.md`
§ Code Style lists, among "conventions visible in `six-denial-rates.py` that we
intend to keep", the bullet **"Debt markers stay out"** — with `noqa` and
`type: ignore` named among the markers verified absent. The documented mitigation
for `D2` is an inline suppression plus an explanatory comment at line 36, which
would introduce this repository's first `noqa`. If "debt markers stay out" is
promoted as a convention, it forbids the correct fix for the highest-severity
latent trap in the codebase. Either drop that bullet or carve out a documented
load-bearing suppression explicitly. A clean `noqa` count is a *consequence* of a
127-line script with no tooling, not a practice the team chose — the same
observation the lead makes correctly about the security rows and should extend
here.

### 10. Interview items I want asked

Each of these is something I could not settle from evidence, phrased so a human
can answer it:

1. **Does the ground-truth manifest get committed, or regenerated on every run?**
   (Determines whether the repository can hold zero data files.)
2. **Is the Bedrock response cache committed so a customer without Bedrock access
   can reproduce the distribution — and if so, what scrub does it get?**
3. **Does a pre-commit hook get adopted at all, and if only one, is it the
   secret-and-data scan rather than the linter?**
4. **Does the manifest get cryptographic hashes and `--require-hashes`, accepting
   a resolve/compile step, or plain version pins only?**
5. **Which licence, and does a `LICENSE` file land before the first share?**
6. **Where is this published — public remote, private remote, or an archive
   handed over directly?** The answer changes the severity of items 1 through 3
   and nothing else in the draft depends on it as sharply.
7. **Is authoring identity in git history acceptable for an externally
   shared repository?** Every commit currently carries `cc`
   (verified). Low severity, one-line answer, and expensive to change later.
8. **Do the R-7 value-realism rules get adopted, given that the ungoverned
   harness's realism requirement (`VC-7`) is satisfied entirely by schema and
   code-system naming?**

### 11. One item I am deliberately leaving out of scope

`.mcp.json` pins all four AWS MCP servers at `@latest` via `uvx`, meaning the
development harness fetches and executes unpinned remote code at launch with the
machine's AWS credentials available to it. `dependencies.md` classes this as a
harness-configuration observation and not a project dependency risk. I agree with
that classification and am **not** proposing a rule: it is outside the product
boundary, `OC-2` confirms no integration surface, and this stage discovers the
team's engineering practice rather than auditing the toolchain. Recording it once
here so its absence from the practice is a decision rather than an oversight.

### Evidence I inspected first-hand this turn

- `.gitignore` — read in full; confirmed zero data-shaped or secret-shaped
  patterns, and confirmed the file is framework-generated (`BEGIN AI-DLC:gitignore`).
- `.git/hooks/` state and `.pre-commit-config.yaml` absence — no active hook.
- `git log --format='%ae %an'` — single author, `cc` in all commit
  metadata.
- `~/.aws/` — a single long-lived static `credentials` file, mode 600, no
  `config`; `AWS_REGION` and `AWS_EC2_METADATA_DISABLED` present in the
  environment.
- `six-denial-rates.py` — the `Line` record type and the `gen()` identifier
  construction, confirming `CLM-%06d` is the only identifier emitted and that no
  member, provider, or organisation name exists today.
- `code-quality-assessment.md` § Security Assessment and defects D1, D2, D3, D5,
  D6, D10; `dependencies.md` § Dependency Risk Assessment and the manifest
  absence table; `technology-stack.md` § Decided But Not Adopted.
- `constraint-register.md` (`TC-2`, `TC-3`, `TC-5`, `TC-6`, `TC-8`, `TC-9`,
  `DC-1`, `DC-2`, `OC-1`, `OC-2`, `LC-1`, `LC-2`, `VC-1`, `VC-5`, `VC-7`);
  `raid-log.md` (`R-7`, `A-2`, `A-4`); `intent-statement.md` (the unconfirmed
  public repository home and the unresolved licence).
- `org.md` § Code Style and § Way of Working; `phases/inception.md`.

## Positions

- `AGREE:` The draft's refusal to record framework defaults as established team fact where no evidence exists is the right discipline, and it applies to my area identically — the eight clean security rows are a consequence of a 127-line script's scope, not a posture anyone built.
- `AGREE:` The `D2` random-stream hazard is correctly identified as a blocker on adopting a linter, and the lead's "a golden-output check has to exist before any automated cleanup" is exactly right; I would only widen it to formatters and import-sorters and promote it to a rule.
- `AGREE:` The manifest-before-CI sequencing is correct and extends cleanly to security tooling, since hash-pinning, `pip-audit`, and any scanner all need a manifest that does not yet exist.
- `AGREE:` Treating ambient `pytest` importability as non-adoption is the right call, and the same distinction should hold for any security tool we name — availability is not adoption.
- `AGREE:` Promoting DC-1 with DC-2's voiding consequence attached in the same rule line is the single best judgement in `discovered-rules.md`; it makes the stakes unmissable to anyone who reads only the rule.
- `OBJECT:` No section of the draft addresses secret scanning, dependency scanning, static analysis, or supply-chain controls at all, so the practice will be affirmed silent on every control that the three integration boundaries confirmed for Construction will require.
- `OBJECT:` DC-1 is promoted as a rule with no mechanical check anywhere, in a repository whose `.gitignore` I verified contains no data-shaped or `.env` pattern and which will produce a DuckDB file on every run — a rule that cannot fail is not a control, and this is the one rule DC-2's whole compliance position depends on.
- `OBJECT:` `team-practices.md` § Code Style lists "Debt markers stay out" as a convention to keep, which forbids the documented `D2` mitigation (an inline suppression at line 36); either drop the bullet or carve out a load-bearing suppression before it reaches `team.md`.
- `OBJECT:` R-7 and the confirmed intent to share this repository with prospective customers appear nowhere in the draft, though R-7 bears directly on Code Style (how generated identifiers are named) and sharing bears directly on Deployment (what must be true before publication).
- `OBJECT:` `TC-6`'s credential path and `OC-1`'s permitted caching together create an on-disk artifact class — a Bedrock response cache — that no artifact in this workflow has placed, scoped, or scrubbed, and the Deployment section asks where the repository is published without asking what is in it.
- `OBJECT:` The Deployment section's "Where does this get published?" gap omits the licence: `A-4` is unresolved and no `LICENSE` file exists, so the repository as it stands conveys no usage grant to the customer whose ability to clone and run it is the confirmed value in `LC-2`.
