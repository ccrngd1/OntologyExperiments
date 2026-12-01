# Dependencies

> Reverse-engineered from commit `ace5e59`, full-repository scan. This file owns
> the **dependency graph and the manifest situation**. Library versions are owned
> by `technology-stack.md` and are not repeated here.

## Headline

**The project has zero third-party dependencies, and there is no dependency
manifest anywhere in the repository to record that fact.**

Both halves matter. The first is an asset: the one application source file runs
on a bare Python interpreter. The second is debt: nothing in the repository
states what the project needs to run — not even that today it needs nothing
beyond the standard library.

## External Dependencies

### Third-party runtime dependencies

**None.** The complete import list of the entire application is two lines:

```
six-denial-rates.py:9   import random
six-denial-rates.py:10  from dataclasses import dataclass
```

Both are Python standard library. There is no third import anywhere, because
there is no second source file.

Consequence, verified by execution during this scan: `python3
six-denial-rates.py` completes successfully with **no install step, no virtual
environment, and no configuration**.

### Third-party build / development dependencies

**None declared.** No linter, formatter, type checker, test framework, coverage
tool, or build backend is declared or configured anywhere. See
`code-quality-assessment.md`.

Note the distinction from ambient availability: `pytest` and `pyyaml` happen to
be importable in this environment, but neither is declared by the project nor
used by it. Ambient availability is not a dependency.

### Decided-but-not-declared dependencies

Six libraries have been decided for the intended system and **none of them is
declared or installed**: `duckdb`, `rdflib`, `pyshacl`, `networkx`, `boto3`, and
`pandas`. They are enumerated with their intended roles and verified-absent
status in `technology-stack.md` § "Decided But Not Adopted". They are listed
there rather than here precisely because **they are not dependencies of this
repository** — they are a forward decision.

## Dependency Manifest — absent

There is no dependency manifest of any kind. Verified absent at the repository
root during this synthesis:

| Ecosystem | Files checked — all absent |
|---|---|
| Python (pip) | `requirements.txt`, `requirements-dev.txt` |
| Python (PEP 621 / build) | `pyproject.toml`, `setup.py`, `setup.cfg` |
| Python (Pipenv) | `Pipfile` |
| Python (Poetry) | `poetry.lock` |
| Python (uv) | `uv.lock` |
| Conda | `environment.yml` |
| Node | `package.json` |
| Make / container | `Makefile`, `Dockerfile`, `docker-compose.yml` |
| Test / tooling config | `tox.ini`, `pytest.ini` |

`aidlc-state.md` records "Build System: Unknown". The accurate value is
**absent** — not unknown. Nothing was missed; there is nothing there.

### Consequences

1. **The environment is not reproducible from the repository.** A fresh clone
   tells you nothing about what to install. Today the correct answer happens to
   be "nothing", but that is discoverable only by reading the source.
2. **Nothing pins a version.** There is no place to pin the interpreter floor,
   and the decided 3.11+ target is unrecorded in the repository — it lives only
   in upstream planning artifacts.
3. **Creating a manifest is the first thing Construction must do.** It is a
   prerequisite for adopting any part of the decided stack, and for any CI, test
   runner, or linter.

## Internal Dependencies

### Cross-package dependencies

**Not applicable.** There are no packages. The repository contains one `.py`
file, no `__init__.py` anywhere, and no import-path packages, so no
package-to-package relationship can exist. See `code-structure.md`.

### Intra-file dependencies

The only dependency structure in the project is the internal call graph of the
single component, which is one level deep and acyclic. It is diagrammed in
`architecture.md` § "Component Relationships" and broken down by symbol in
`code-structure.md`.

Two internal couplings are worth flagging because they are load-bearing:

| Coupling | Nature | Why it matters |
|---|---|---|
| `six_definitions()` → module CARC constants | Reads `DENIAL_CARCS`, `CONTRACTUAL_REDUCTION`, `DUPLICATE` at lines 18-20 | The semantic content of every metric is concentrated in three constants. Changing one silently changes published figures. |
| Definition 6 → definition 5's `elig5` | Definition 6 reuses definition 5's eligible population (line 103) | Intentional — definition 6 is a root-cause slice *within* the governed metric. Changing definition 5's filter also moves definition 6. |

A third coupling is implicit and easy to miss: **every function that draws from
`random` is coupled to every other one through the shared, seeded RNG stream.**
Call order and the number of draws are part of the output contract. This is the
mechanism behind the RNG-stream defect recorded in
`code-quality-assessment.md`.

### Dependents

**None.** Nothing imports, tests, packages, deploys, or references
`six-denial-rates.py`. Blast radius of a change to it is the file itself.

## Version Control Dependency Status

The one application source file is **untracked in git** (`?? six-denial-rates.py`
in `git status`). It is not ignored — simply never committed. The repository's
sole commit, `ace5e59`, contains only the framework scaffold and the workflow's
memory layer; `git ls-files` does not list any `.py` file.

Consequence for dependencies specifically: there is **no committed baseline** from
which a dependency set could be reconstructed or diffed, and a clean checkout of
this repository produces a working tree with **no application code at all**.

## Not project dependencies: the development harness

Recorded so nothing here is mistaken for a project dependency.

### `.mcp.json` — development-harness MCP servers

Declares five MCP servers for the AI-DLC framework, read in full during this
synthesis:

| Server | Transport | Note |
|---|---|---|
| `context7` | HTTP to `mcp.context7.com` | Reads `CONTEXT7_API_KEY` from the environment |
| `aws-mcp` | `uvx mcp-proxy-for-aws@latest` | Region metadata `us-east-1` |
| `aws-pricing` | `uvx awslabs.aws-pricing-mcp-server@latest` | — |
| `aws-iac` | `uvx awslabs.aws-iac-mcp-server@latest` | — |
| `aws-serverless` | `uvx awslabs.aws-serverless-mcp-server@latest` | — |

These are **tooling for the humans and agents building the project**, not
dependencies of the product. No project code makes any network call, and the
project reads no environment variable. Note that all four AWS servers pin
`@latest`, which is a harness-configuration observation, not a project
dependency risk.

### `.claude/` — the installed AI-DLC framework

293 files of vendored development tooling whose executable lives **outside the
repository**. Its own internal dependencies are not project dependencies and are
deliberately not analyzed. See `code-structure.md` for the classification rule.

## Dependency Risk Assessment

| Risk | Level | Basis |
|---|---|---|
| Supply-chain exposure of the product | **None today** | Zero third-party imports |
| Reproducibility of the environment | **High risk** | No manifest; environment knowledge is entirely tacit |
| Loss of the application code | **High risk** | The only source file is uncommitted |
| Transitive vulnerability exposure | **None today** | Nothing to be transitive through |
| Readiness to adopt the decided stack | **Not started** | Nothing declared, nothing installed, interpreter floor unmet |
| Version drift | **Not measurable** | Nothing is pinned anywhere |

## Sources

- `six-denial-rates.py:9-10` — read in full; the complete import list
- Exhaustive absence checks run during this synthesis for every manifest, lock
  file, build file, and container definition listed above
- `git status --porcelain`, `git ls-files`, `git log -1` — untracked status of
  the source file and the contents of the single commit, verified during this
  synthesis
- Repository census verified during this synthesis: one `.py` file, no
  `__init__.py`, no packages
- `.mcp.json` — read in full; the five declared harness servers above
- Developer code scan handoff for this stage — content classification and the
  decided-but-not-adopted stack
- `aidlc-state.md` — the recorded "Build System: Unknown" value this file corrects
