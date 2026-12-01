# Security Design — unit `packaging`

How `packaging`'s four security requirements are realised in the only four things this unit ships: a
dependency manifest, a tool configuration, a licence and a README.

This is a short document because `packaging` executes almost nothing. Three of the four requirements are
realised here as **constraints on files**; one (`SR-3`) is realised in a later unit and appears here only as
an obligation `packaging` must not undermine.

## SR-1 — No real PHI or PII: realised as an absence, with one active measure

**Design.** There is nothing for `packaging` to build. The requirement is satisfied by the generator being the
only data source, and `packaging` ships no data at all.

**The one active measure `packaging` owns:** `.gitignore`. It must exclude the virtual environment directory,
and it must not be written so permissively that a stray data file would be silently ignored rather than
noticed. A `.gitignore` that hides `*.json` or `*.csv` would make an accidental real-data commit *less*
visible, which is the opposite of what `SR-1` needs given it has no automated guard.

**Design decision:** `.gitignore` lists specific paths — the virtual environment, `__pycache__`, the
disposable warehouse file — and uses no broad data-file wildcard. A new file appearing in `git status` is the
only detection this project has, and blanket ignores would remove it.

## SR-2 — No hardcoded credentials: realised as what the manifest and README do not contain

**Design.** `packaging` ships no code that authenticates, so there is no credential-handling logic to design
here. What it must get right is the two files a reader copies from:

- **`requirements.txt`** carries package pins only — no index URL with embedded credentials, no private index,
  no `--extra-index-url`. All twenty packages come from the public index.
- **The README** documents that model access resolves through the standard AWS credential chain and the
  environment. It gives **no example containing a placeholder key**, not even an obviously fake one. A README
  showing `AWS_ACCESS_KEY_ID=AKIA...` teaches the reader to put a credential in a file; naming the credential
  chain teaches them not to.
- **`pyproject.toml`** carries tool configuration only, and no environment defaults that could shadow a real
  credential variable.

## SR-3 — The untrusted-SQL surface: not `packaging`'s to build, and `packaging` must not undermine it

**Design.** The confinement — a read-only connection **with external access disabled and configuration
locked** — is built in `harnesses` (Bolt 7), and the per-run disposable warehouse file in `synthetic-data`
(Bolt 4). `packaging` has exactly one obligation: the disposable warehouse file's path must be in `.gitignore`,
so a warehouse mutated by model-authored SQL can never be committed and cannot travel to another clone.

**This section was written against a version of `SR-3` that was wrong**, and the correction changes
`packaging`'s obligation rather than merely the wording. The earlier `SR-3` specified `read_only=True` alone.
The adversarial review refuted that and it was reproduced: a plain read-only connection lets model-authored SQL
**overwrite any file the operator can write** and **read any file they can read**. So `.gitignore` was never the
protection `packaging` could offer — a `COPY TO` does not care what is ignored. The actual protection is the
connection configuration in `harnesses`, and `packaging`'s `.gitignore` entry only stops a *corrupted* warehouse
from travelling, which is a much smaller claim than the earlier text implied.

**The open question this section previously flagged is now answered, and answered well.** The concern was that
confinement might block `CREATE TEMP VIEW` and so narrow what the ungoverned agent can legitimately attempt,
working against `VC-7`. Verified: temp tables and temp views **remain available** under the corrected
configuration. What is removed is filesystem and network reach, which no legitimate query against a claims
warehouse needs. `VC-7` is protected rather than compromised, and this unit no longer carries the question.

## SR-4 — The run record carries no credential material: realised as a schema constraint

**Design.** `packaging` ships no run record. Its contribution is that `.gitignore` does not exclude the run
record, because the record is evidence a reader should be able to see and `C6` already closes its field list
by contract. Nothing `packaging` does can add a field to it.

## What this unit deliberately does not design

| | Why |
|---|---|
| A secrets-loading module | Nothing in `packaging` authenticates; the model client in `foundations` owns that. |
| A dependency vulnerability scan | Recorded as a real gap in `../nfr-requirements/security-requirements.md` `A2`. Adopting one needs a scanner and something to run it, and there is no continuous integration. Not designed rather than designed-and-skipped. |
| Hash pinning in the manifest | Recorded as a gap in `A3` of the same document. `pip`'s `--require-hashes` would close it; nothing upstream asks for it, and it would change the documented install command that `LC-2` fixes. |
| Any input validation | `packaging` accepts no input. |

## Verification

| Requirement | How it is checked in Bolt 1 | Automated? |
|---|---|---|
| `SR-1` | The clean-clone install-and-run check, and `git status` showing no unexpected files | No — discipline, per `A1` of the requirements |
| `SR-2` | A grep over `requirements.txt`, `pyproject.toml` and the README for index URLs and credential-shaped strings | Yes, and cheap |
| `SR-3` | Not verifiable here; verified in `harnesses` | Deferred |
| `SR-4` | Not verifiable here; the field list is `C6`'s | Deferred |

The `SR-2` check is worth automating even though it is trivial, because it is the only one of the four that
`packaging` can actually falsify.

## Sources

- `../nfr-requirements/security-requirements.md` — `SR-1` through `SR-4`, and the `A2`/`A3` gaps carried here.
- `../nfr-requirements/tech-stack-decisions.md` — the twenty-package lock and the public-index-only position.
- `../../../inception/contract-design/contract-summary.md` — `C2`'s `.gitignore` obligation and protected-path
  exclusions; `C6`'s closed run-record field list.
- `../../../inception/units-generation/unit-of-work.md` — U1's implementation notes.
- `../../../inception/delivery-planning/bolt-plan.md` — Bolt 1's definition of done.
- `../../../../ideation/feasibility/constraint-register.md` — `DC-1`, `LC-2`, `VC-7`.

## Assumptions & Open Questions

- **A1 — RESOLVED. Confinement does not narrow the ungoverned agent's legitimate reach.** Verified rather than
  reasoned about: `CREATE TEMP TABLE` and `CREATE TEMP VIEW` both still succeed with external access disabled
  and configuration locked, so a model's exploratory SQL is unaffected. Only filesystem and network reach are
  removed. The evidence is committed in `../nfr-requirements/stack-verification.py`.
- **A2 — The `SR-2` grep has no agreed pattern list yet.** "Credential-shaped string" needs definition before
  the check is written; that is Code Generation's to settle for this unit.
- **A3 — `.gitignore`'s no-broad-wildcard rule is a judgement, not a requirement.** Nothing upstream states
  it. It follows from `SR-1` having no automated guard, which makes `git status` the only detection available,
  and is recorded here so a later tidy-up does not "simplify" it into `*.json`.
