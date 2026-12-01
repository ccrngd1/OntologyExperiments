# Component Inventory

> Reverse-engineered from commit `ace5e59`, full-repository scan. Complete list
> of the components that exist in this repository. Component headings below are
> matched literally by the rerun scope guard against
> `reverse-engineering-timestamp.md`.

## Inventory Summary

**Total application components: 1.**

| Component | Kind | Files | Lines | Dependencies |
|---|---|---|---|---|
| `six-denial-rates-spike` | standalone script | 1 | 127 | none |

There is one component because there is one application source file. The
repository holds no packages, no services, no libraries, no user interfaces, and
no infrastructure definitions. Consult `code-structure.md` for the content
classification that produces this count and `architecture.md` for why there are
no inter-component relationships.

## Application Components

Component headings are H3 and the heading text is exactly the component name.

### six-denial-rates-spike

**File**: `six-denial-rates.py` (repository root)
**Kind**: standalone executable Python script — not a package, not a service
**Size**: 127 lines
**Status**: working and executable; **untracked in git**
**sha256**: `cefe50f178b23665b2f3724ae649e8bc2857591ff043b6e1cb54fa298c3e90a0`

#### Responsibility

Prove — without any LLM, warehouse, or third-party dependency — that six
individually defensible denial-rate definitions applied to byte-identical payor
claim rows yield materially different answers. It is a **de-risking spike and
evidence artifact**, not a product component.

It discharges that responsibility through three internal capabilities:

1. **Deterministic synthetic-quarter generation** — one fixed-seed quarter of
   adjudicated payor claim lines, including front-end rejections, fee-schedule
   reductions, patient responsibility, duplicates, reversals and clean payments.
2. **Six parallel denial-rate computations** — each with its own grain,
   eligibility filter and numerator rule, applied to the same rows.
3. **A human-readable stdout report** — a fixed-width table plus a spread line.

Symbol-level breakdown of these capabilities lives in `code-structure.md`; it is
not repeated here.

#### Dependencies

- **External / third-party**: **none.**
- **Standard library**: `random`, `dataclasses` — the only two imports in the
  entire project.
- **Internal components**: none — there is no second component to depend on.
- **Runtime services**: none. No database, no network, no filesystem, no
  credentials, no configuration file, no environment variable.
- **Build-time**: none. There is no build. It runs as
  `python3 six-denial-rates.py` with no install step.

Version detail for the above is owned by `technology-stack.md`; the dependency
graph and the absence of a manifest are owned by `dependencies.md`.

#### Dependents

**None.** Nothing in the repository imports, invokes, tests, packages, deploys,
or references this file. Its blast radius is itself.

#### Interfaces exposed

One: a formatted report on stdout, consumed by a human. No programmatic
interface. Fully specified in `api-documentation.md`.

#### Data owned

Nothing persistent. All data is generated in memory per run and discarded at
process exit. The one domain record type it defines, `Line`, is documented in
`code-structure.md`.

#### Known defects

Three code-level defects and several environment-level gaps affect this
component. They are recorded once, in `code-quality-assessment.md`. The two that
must not be "fixed" casually:

- `pct()` returns `0.0` on an empty denominator instead of failing — do not
  inherit this behaviour into a governed metric layer.
- The unused line-count draw in the rejection branch is a **live consumer of the
  RNG stream**; removing it silently changes every published figure.

#### Disposition — unresolved

The confirmed build location for the MeaningGate system is a `meaninggate/`
subdirectory, which **does not exist**. This component sits at the repository
root instead. Whether it is moved into that tree, absorbed into it, or frozen at
the root as a reference artifact is **an open decision that this scan cannot
settle** — it determines whether this component becomes product code or remains a
historical evidence artifact. Domain Design or Units Generation must resolve it.

## Explicitly Not Components

Recorded so that no later stage mistakes tooling or records for the system. None
of the following is a component of the system under design, and their internals
are deliberately **not** inventoried.

### The installed AI-DLC framework — `.claude/`

293 files. The AI-DLC development framework, installed whole by the repository's
single scaffold commit `ace5e59`. Its purpose is to drive this development
workflow; it is the tool being used to build the product. Its executable lives
outside the repository. Its agent definitions, skills, tool sources, hooks,
sensors and scope files are **development tooling, not project components**, and
must never appear in a component inventory for this system. Its `.ts` files are
not project modules.

### This workflow's records — `aidlc/`

105 files and growing as the workflow runs. Generated workflow artifacts, rule
layers, audit shards and the document catalog. Not code, not a component.

### Scaffold configuration — `.gitignore`, `.mcp.json`

Framework scaffold files. `.mcp.json` declares development-harness MCP servers,
which are neither project dependencies nor project components.

## Components That Do Not Exist Yet

Stated plainly because downstream stages plan against this inventory. The
MeaningGate system is **unwritten**. There is no:

- semantic layer or metric-definition registry
- ontology, RDF graph, or SHACL validation gate
- warehouse or persistence layer
- governed or ungoverned agent, and no LLM integration
- API, service, or user interface
- test suite, build, or deployment unit

Construction begins from a blank slate with one working reference script beside
it. The Brownfield classification recorded in `aidlc-state.md` is **nominal**:
with zero tests, zero APIs, zero build and one file with no dependents, there is
no baseline to protect, so brownfield safeguards have nothing to execute against.
Treat Construction as greenfield with one reference artifact.

## Sources

- `six-denial-rates.py` — read in full and executed; responsibility, imports,
  interfaces and defect facts come from that file and that run
- `sha256sum six-denial-rates.py` and `git status --porcelain` — hash and
  untracked status verified during this synthesis
- Repository census verified during this synthesis: one `.py` file, no
  `__init__.py`, no `meaninggate/` directory, per-tree file counts
- Developer code scan handoff for this stage — content classification, the
  exclusion rationale for `.claude/` and `aidlc/`, and the unresolved disposition
  of the spike relative to the decided `meaninggate/` build location
- `aidlc-state.md` — the recorded Brownfield classification this file qualifies
