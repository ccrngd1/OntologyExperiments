# Technology Stack

> Reverse-engineered from commit `ace5e59`, full-repository scan. **This file
> records what is actually in use.** Downstream stages plan against it, so a
> library listed as in-use that does not exist would mislead all of them. The
> decided-but-not-adopted stack is recorded separately below and is clearly
> labelled as intended, not present.

## ⚠️ Read this before planning against this file

The project's intended technology stack has been **decided in upstream
artifacts** but is **not installed and not written**. Nothing from that intended
stack appears in any file in this repository, and none of it is importable in the
environment. The two sections below must not be conflated:

- **§ Stack In Use** — verified present and exercised. Two standard-library
  modules on one interpreter. That is all.
- **§ Decided But Not Adopted** — a forward decision. Zero of it exists today.

## Stack In Use

Verified by direct probe of the interpreter on `PATH` and by reading the one
application source file in full.

### Languages

| Language | Version | Evidence | Scope |
|---|---|---|---|
| Python | **3.9.25** (`main, Jul 15 2026`, GCC 11.5.0) | `python3 -V`; `sys.version` | The entire application — 1 file, 127 lines |

Interpreters on `PATH`: `/usr/bin/python3` and `/usr/bin/python3.9` — the same
CPython 3.9.25 build, which is the **only** interpreter available.
`sys.executable` resolves to `/usr/bin/python3`. `pip3` is present at
`/usr/bin/pip3`.

**No other programming language is used by the project.** The 91 `.ts` files in
the repository belong to the installed AI-DLC development framework under
`.claude/`, not to this project — see `code-structure.md`.

### Frameworks

**None.** No web framework, no application framework, no CLI framework, no ORM,
no task runner, no test framework in use. Exhaustively verified absent.

`aidlc-state.md` records "Frameworks: Unknown"; the accurate value is **none**.

### Libraries in use

| Library | Version | Source | Purpose | Evidence |
|---|---|---|---|---|
| `random` | — (stdlib, tracks interpreter) | Python standard library | Seeded synthetic data generation; `random.seed(42)` | `six-denial-rates.py:9,12` |
| `dataclasses` | — (stdlib, tracks interpreter) | Python standard library | The `Line` record type via `@dataclass` | `six-denial-rates.py:10,22` |

**Third-party libraries in use: zero.** The one source file imports only the
standard library. This is why the spike ran successfully during this scan with
nothing installed, and it is a genuine asset — the project's load-bearing
evidence is portable to any machine with any Python 3.

### Build, packaging and dependency tooling

| Concern | State |
|---|---|
| Build system | **none** — see `code-quality-assessment.md` |
| Dependency manifest | **none anywhere in the repository** — see `dependencies.md` |
| Packaging | **none** — no package, no `__init__.py`, no distribution metadata |
| Virtual environment | **none in the repository** — verified absent |
| Container / IaC | **none** — no `Dockerfile`, no `docker-compose.yml`, no IaC of any kind |
| Datastore | **none** — nothing is persisted |

How the code runs today, in full: `python3 six-denial-rates.py`. No install
step, no environment activation, no configuration.

### Available in the environment but not used by the project

Present on the machine, incidental to it, and **not** part of this project's
stack. Recorded so nobody mistakes ambient availability for adoption:

| Item | Location / state | Note |
|---|---|---|
| `pyyaml` | importable | Not imported by any project file |
| `pytest` | importable | **No test exists to run** — see `code-quality-assessment.md` |
| `uv` / `uvx` | `~/.local/bin/` | Used by the AI-DLC harness to launch MCP servers; also the available route to a newer interpreter if one is needed |

## Decided But Not Adopted

The following libraries are **decided in upstream project artifacts** and are
**verified absent** — not installed in the environment, and not referenced in
any file in this repository. They are recorded here as *intended*, and they must
be treated as work to be done, never as an existing capability.

Verified by `importlib.util.find_spec` probe against the interpreter on `PATH`
during this synthesis:

| Library | Decided role | Actual state |
|---|---|---|
| `duckdb` | In-process warehouse | **NOT INSTALLED** |
| `rdflib` | Ontology / RDF graph | **NOT INSTALLED** |
| `pyshacl` | SHACL validation gate | **NOT INSTALLED** |
| `networkx` | Graph traversal (optional per feasibility) | **NOT INSTALLED** |
| `boto3` | AWS Bedrock LLM access | **NOT INSTALLED** |
| `pandas` | (referenced in planning) | **NOT INSTALLED** |

Also probed and absent: `streamlit`, `fastapi`.

Because there is **no dependency manifest anywhere** in the repository, none of
these is even *declared*, let alone installed. Every one of them is undeclared
and uninstalled simultaneously.

### Runtime version gap

| Dimension | Decided target | Actual |
|---|---|---|
| Python version | **3.11+** | **3.9.25** — the only interpreter on `PATH` |
| Environment | dedicated virtual environment | **none exists in the repository** |

The existing spike is 3.9-compatible and runs fine, so this gap does not block
anything today. It blocks the ontology layer hard, the moment that layer is
written. `uv`/`uvx` are available if a 3.11+ environment is needed.

### Decided build location gap

The confirmed build location is a `meaninggate/` subdirectory. **It does not
exist**; the one source file sits at the repository root. See
`component-inventory.md` § "Disposition — unresolved".

## Stack Assessment

| Question | Answer |
|---|---|
| Is the project runnable today? | **Yes** — one command, zero dependencies, sub-second, deterministic |
| Is the decided stack usable today? | **No** — zero of six decided libraries installed; interpreter floor unmet; no venv |
| Can dependencies be reproduced from the repository? | **No** — no manifest exists |
| Is the version of anything pinned? | **No** — nothing to pin, nowhere to pin it |
| What must Construction create first? | A dependency manifest and a target-version environment — neither exists |

The stack's current strength is its portability, and that strength is entirely a
consequence of the spike deliberately avoiding the intended stack. The moment the
intended stack is adopted, that portability is spent — which makes recording a
manifest the first non-optional step.

## Sources

- `six-denial-rates.py:9-10` — read in full; the complete import list, and
  therefore the complete in-use library list
- Environment probe run during this synthesis: `python3 -V`,
  `sys.executable` / `sys.version`, `which -a python3 python3.9 pip3 uv uvx`,
  and an `importlib.util.find_spec` probe over `duckdb`, `rdflib`, `pyshacl`,
  `networkx`, `boto3`, `pandas`, `yaml`, `pytest`, `streamlit`, `fastapi`
- Exhaustive absence checks run during this synthesis for every dependency
  manifest, build file, container definition, and virtual-environment directory
  named above
- Developer code scan handoff for this stage — source for the decided-but-not-
  adopted stack, the Python 3.11+ target, the dedicated-venv target, and the
  `meaninggate/` build location, all traced to upstream constraint artifacts
- `aidlc-state.md` — the recorded "Frameworks: Unknown" value this file corrects
