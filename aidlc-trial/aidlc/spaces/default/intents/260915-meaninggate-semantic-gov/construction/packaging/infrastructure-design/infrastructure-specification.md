# Infrastructure Specification — unit `packaging`

**There is no infrastructure.** No cloud resources, no environments, no network topology, no compute, no
storage service, no identity configuration, no infrastructure-as-code.

This is not a gap and it is not deferral. `Q9` of practices discovery confirmed that this project has no
deployment: distribution is the repository itself, and "shipping" means the demo runs correctly from a clean
clone. Every Operation-phase stage is out of scope for this workflow. A specification inventing a virtual
private cloud here would be a fabrication, and this stage's own condition says to skip when there are no
infrastructure changes.

What follows is the honest content: the four things that *are* environmental, and the explicit list of what
was considered and correctly found not to apply.

## The only environment: a local virtual environment

| | |
|---|---|
| Host | The operator's machine. One machine, one operator (`OC-3`). |
| Interpreter | Python 3.12.13, verified, at `~/.local/bin/python3.12`. Floor is 3.11 (`TC-1`). |
| Isolation | A dedicated virtual environment, created from zero. Excluded from version control. |
| Dependencies | Twenty-seven exactly-pinned packages (7 direct, 20 transitive) from the public index. |
| Persistent state | The repository, the pinned-output digest, and the append-only run record (which survives a run and a crash, per `C6`). The disposable warehouse is the only thing that does NOT persist. |

The ambient 3.9.25 interpreter on this machine is below `TC-1`'s floor and is unusable. That is the single
most likely environment failure and it fails loudly at install time rather than subtly at run time.

## The one runtime resource: a disposable database file

The warehouse is an embedded DuckDB database in a file. It is the only thing this project writes that is not
source code or a recorded artifact.

| Property | Value | Why |
|---|---|---|
| Lifetime | Created per run, discarded after | `SR-3` — a warehouse mutated by model-authored SQL must not persist |
| Location | A temporary directory, not the repository | Excluded from version control by path, not by wildcard |
| Access from the ungoverned path | Read-only, external access disabled, configuration locked | `SR-3`, verified in both directions |
| Size | Bounded by the generator's claim count | 4,000 claims over 5,904 lines in the reference shape |

**This is the whole of the project's infrastructure.** Naming it as such rather than omitting it is the point:
it is a resource with a lifecycle, an access policy and a failure mode, and it is the only one.

## The one external service: AWS Bedrock

Not infrastructure this project provisions — infrastructure it *consumes*, and the distinction matters because
nothing here can create or configure it.

| | |
|---|---|
| Service | AWS Bedrock runtime, via `boto3` on the standard credential chain |
| Provisioned by | The operator's AWS account, outside this project |
| Needed by | Bolt 3 (`foundations`' model client), Bolt 7 (`harnesses`), Bolt 8's opt-in scoring run, Bolt 10's full run |
| Not needed by | The everyday test suite, the model-free command, Bolts 1, 2, 4, 5, 6, 9 |
| Failure mode | Fails closed and informatively — access-denied and model-not-enabled are fatal and name the model and region; throttling and timeouts retry with backoff |
| **Status** | **Control plane verified; invocation entitlement not.** See below. |

**The status was sharpened by a control-plane probe.** An earlier version of this row said "Unverified — no
live call has been made", and its assumption A1 claimed the only available mitigation was that failure is loud.
Both understated what could be checked without spend. The read-only, zero-spend control-plane probe was run:
`sts:GetCallerIdentity` returns present credentials
(`arn:aws:sts::000000000000:assumed-role/Admin/cc-REDACTED`), and `bedrock:ListFoundationModels` in
`us-east-1` returns 118 models including 14 Anthropic Claude ids. That retires the three most likely failure
classes — absent credentials, wrong region, an account with no Bedrock presence — without an `InvokeModel`
call and therefore within the credential-free rule.

**What remains genuinely unverified is invocation entitlement for a specific model id**, which is a
runtime-plane condition (`model-not-enabled`) that only a real `InvokeModel` at Bolt 3 or later will settle.
The residual risk is narrow and named, not blanket. This belongs in an infrastructure specification because an
unverified consumed dependency does; the sharpening belongs here because the project's own standard is to
reproduce a verification claim rather than assert it.

## Considered and not applicable

Each row is a thing a conventional infrastructure specification would carry, with the reason it is absent
rather than a silent omission.

| Area | Why not applicable |
|---|---|
| Compute (instances, containers, functions) | Nothing runs as a service. The demo is a command the operator invokes. |
| Networking (VPC, subnets, load balancing, DNS) | No listener, no inbound traffic, no address to resolve. |
| Managed storage (object, block, relational) | The one database is an embedded file. Nothing is hosted. |
| Identity and access management | The project creates no roles and no policies. It consumes the operator's existing credentials. |
| Infrastructure as code | There is no infrastructure to declare. A template describing nothing would still have to be maintained. |
| Containerisation | Out of scope (`Q9`). Distribution is the repository; a container would add a prerequisite `LC-2` does not want. |
| Environments (development, staging, production) | One machine. The framework default gates production deploys on a separate approval, which presumes environments this project does not have. |
| Secrets management | No secret is stored. Credentials live in the operator's AWS chain. |
| Backup and disaster recovery | Nothing to back up. Rollback is `git revert` plus re-running the demo. |
| Scaling and capacity | Fixed workload, one operator, no concurrency. |
| Cost management | The only spend is model calls: twenty-three per default run, forty-five to fifty-five for the opt-in scoring run, zero for the model-free command. No infrastructure cost at all. |

## What `packaging` specifically contributes

This unit is the one that makes the environment reproducible, which is the nearest thing to infrastructure work
in the project:

1. **The twenty-seven-package lock** — so the environment is the same twice.
2. **The interpreter floor**, recorded in the manifest and enforced by install failure.
3. **The virtual-environment exclusion** in `.gitignore`, so the environment is never committed and a clone
   builds its own.
4. **The disposable warehouse path exclusion**, so a mutated warehouse cannot travel.
5. **The platform the lock was frozen on**, recorded as a manifest comment, because `LC-2`'s clean-clone
   guarantee has only been exercised on one platform.

## Sources

- `aidlc/spaces/default/memory/team.md` § Deployment — `Q9`, no deployment, no environments, no CI, rollback is
  `git revert`.
- `../nfr-requirements/tech-stack-decisions.md` — the interpreter, the lock, the platform narrowing.
- `../nfr-requirements/security-requirements.md` — `SR-3`'s confinement and the credential chain.
- `../nfr-design/security-design.md` — the `.gitignore` design decisions.
- `../../../inception/delivery-planning/external-dependency-map.md` — Bedrock access and spend as gated items.
- `../../../inception/contract-design/contract-summary.md` — the engine decision and `C2`'s obligations.
- `../../../../ideation/feasibility/constraint-register.md` — `TC-1`, `LC-2`, `OC-1`, `OC-3`.

## Assumptions & Open Questions

- **A1 — Bedrock control-plane access is verified; invocation entitlement is not.** Credentials are present and
  118 models (14 Claude) list in `us-east-1`, so absent credentials, wrong region and no-Bedrock-account are
  ruled out. `InvokeModel` for a specific model id remains unexercised until Bolt 3, and `model-not-enabled` is
  the one failure class still open. Failure there is loud and names the model and region.
- **A2 — `LC-2`'s clean-clone guarantee has been exercised on one platform only.** Linux, CPython 3.12.13.
  Bolt 1's definition of done now carries a clause requiring either a second platform or a stated limitation in
  the README.
- **A3 — The disposable warehouse's temporary directory is unspecified.** Whether it uses the system temporary
  directory or a path inside the repository is `synthetic-data`'s decision at Bolt 4. If it lands inside the
  repository, `packaging`'s `.gitignore` must already exclude it — which is why the exclusion is written by path
  rather than discovered later.
- **A4 — No spend ceiling exists.** The call counts are known and the README will state them, but nothing
  upstream records a budget limit, so nothing enforces one.
