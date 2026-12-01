# Architecture

> Reverse-engineered from commit `ace5e59`, full-repository scan. Documents the
> architecture **as it exists**, which is minimal. Nothing in this file is a
> forward design proposal.

## Architecture Analysis

### System Overview

There is no system. There is **one Python script**, `six-denial-rates.py`
(127 lines), which runs to completion in a single process and prints a table.
It has no persistent state, no network activity, no file or database I/O, no
configuration inputs, and no dependents.

Architecturally significant properties of what exists:

| Property | Value |
|---|---|
| Deployable units | 1 — a standalone script, executed directly |
| Processes at runtime | 1, short-lived |
| Components (see `component-inventory.md`) | 1 |
| Inter-component boundaries | 0 |
| Integration boundaries (network, disk, database) | 0 |
| Persistent state | none — all data is generated in memory per run |
| External inputs | none — no arguments, no environment variables, no files read |
| External outputs | 1 — a human-readable report on stdout |
| Third-party dependencies | 0 |

### Architectural Style

**A single-file standalone script.** Not monolithic, not microservices, not
serverless — those categories describe systems with deployment topology, and
this has none. Evidence:

- One file, all logic at module level, executed via a `if __name__ == "__main__"`
  guard (`six-denial-rates.py:115-127`).
- No packages: no `__init__.py` anywhere in the repository, no import-path
  package, no internal module boundary. Confirmed by exhaustive search — the
  repository contains exactly one `.py` file.
- No build system, no dependency manifest, no container definition, no
  infrastructure-as-code. See `dependencies.md` and `code-quality-assessment.md`.
- No framework: no web framework, no CLI argument parser, no ORM, no task
  runner. See `technology-stack.md`.

This style is **appropriate for what the file is** — a de-risking spike whose
purpose is to be read end to end and re-run for identical numbers. It is not a
layered application and should not be assessed as one.

### Repository Content Map

The most consequential architectural fact about this repository is what is
*not* product code. Three distinct kinds of content coexist here, and only the
first is the project's own:

```mermaid
flowchart TD
    ROOT["Repository root — aidlc-trial"]
    APP["six-denial-rates.py<br/>APPLICATION SOURCE<br/>1 file, 127 lines"]
    FW[".claude/<br/>installed AI-DLC framework<br/>development tooling — NOT product code"]
    REC["aidlc/<br/>this workflow's own records<br/>NOT product code"]
    CFG[".gitignore + .mcp.json<br/>scaffold configuration"]
    ROOT --> APP
    ROOT --> FW
    ROOT --> REC
    ROOT --> CFG
```

Text fallback: the repository root holds four entries besides `.git` — the
single application source file `six-denial-rates.py`; the `.claude/` tree, which
is the installed AI-DLC development framework that drives this workflow and is
vendored tooling the team neither wrote nor maintains; the `aidlc/` tree, which
holds this workflow's own generated records; and two scaffold configuration
files, `.gitignore` and `.mcp.json`.

**The `.claude/` and `aidlc/` trees are excluded from this architecture on
purpose.** Their contents are not components of the system under design, and
their internal structure is deliberately not inventoried here — see
`component-inventory.md` § "Explicitly Not Components" and `code-structure.md`
for the classification rule and its rationale.

### Component Relationships

With one component there are no inter-component relationships. The diagram
below therefore shows the **internal call structure of that single component**,
which is where all the logic lives:

```mermaid
flowchart LR
    ENTRY["__main__ block<br/>lines 115-127"]
    GEN["gen<br/>synthetic quarter generator<br/>lines 32-63"]
    LINE["Line dataclass<br/>lines 22-30"]
    DEFS["six_definitions<br/>six eligibility filters<br/>lines 67-113"]
    PCT["pct<br/>percentage helper<br/>line 65"]
    CONST["CARC value sets<br/>DENIAL_CARCS, CONTRACTUAL_REDUCTION, DUPLICATE<br/>lines 18-20"]
    OUT["stdout report<br/>fixed-width table + SPREAD line"]

    ENTRY --> GEN
    ENTRY --> DEFS
    ENTRY --> OUT
    GEN --> LINE
    DEFS --> LINE
    DEFS --> PCT
    DEFS --> CONST
```

Text fallback: the `__main__` block calls `gen()` to build a list of `Line`
records, passes that list to `six_definitions()`, and prints the returned rows.
`gen()` constructs `Line` instances. `six_definitions()` reads `Line` fields,
consults the module-level CARC value sets to decide denial semantics, and calls
`pct()` to format each rate. Nothing calls back upward; the graph is acyclic
and one level deep.

### Interaction Diagrams

The system implements exactly **one business transaction**: *"measure the denial
rate of one synthetic quarter under six competing definitions."* Because there
is only one component and no integration boundary, this transaction is
implemented entirely **within a single process, with no cross-component
interaction, no remote call, and no transactional boundary**. The sequence below
is therefore an in-process call sequence, presented as the interaction record so
that later stages can see precisely where the semantic decisions are made.

#### Business transaction: produce six denial rates over one quarter

```mermaid
sequenceDiagram
    actor Analyst
    participant Entry as Script entry point
    participant Gen as gen generator
    participant Rows as Line record list
    participant Defs as six_definitions
    participant Pct as pct helper
    participant Out as stdout report

    Analyst->>Entry: run python3 six-denial-rates.py
    Note over Entry: random.seed 42 applied at import<br/>every figure below is reproducible
    Entry->>Gen: gen with 4000 claims
    loop for each of 4000 claims
        Gen->>Gen: draw line count, weights 60 30 10
        Gen->>Gen: draw front-end rejection, probability 0.08
        alt claim is a front-end rejection
            Gen->>Rows: append one rejection Line, header_denied true
        else claim is adjudicated
            loop for each service line
                Gen->>Gen: draw outcome from probability ladder
                Gen->>Gen: set header denial flag if a real denial
            end
            Gen->>Rows: append all adjudicated Lines with rolled-up flag
        end
    end
    Gen-->>Entry: 5904 Line records across 4000 claims
    Entry->>Defs: six_definitions with the row list
    Defs->>Rows: filter out rejections to form adjudicated set
    loop for each of six definitions
        Defs->>Rows: apply that definition's eligibility filter
        Defs->>Defs: count numerator under that definition's denial rule
        Defs->>Pct: pct numerator denominator
        Pct-->>Defs: rate to one decimal place
    end
    Defs-->>Entry: six label rate denominator triples
    Entry->>Out: print row count, table, and SPREAD line
    Out-->>Analyst: 7.6 percent to 25.7 percent, 3.4x, on identical data
```

Text fallback: the analyst runs the script. The random seed is fixed at import
time, so the whole transaction is deterministic. The entry point calls the
generator, which loops over 4,000 claims; for each claim it draws a line count
and then decides whether the claim is a front-end rejection — if so it emits a
single rejection row and moves on without adjudicating, otherwise it draws a
per-line outcome for each service line and rolls a header denial flag up from
those outcomes. The generator returns 5,904 rows. The entry point passes those
rows to `six_definitions()`, which first removes rejections to form the
adjudicated set, then for each of six definitions applies that definition's own
eligibility filter, counts its own numerator, and formats the rate through
`pct()`. The six results return to the entry point, which prints the table and
the spread. The analyst reads a 7.6% to 25.7% range over identical data.

#### Where the semantics live — the six eligibility paths

The same rows flow down six different paths. This is the architectural heart of
the spike and the thing later stages must preserve:

```mermaid
flowchart TD
    ALL["All generated rows<br/>5904 lines, 4000 claims"]
    REJ["Front-end rejections<br/>277CA, never adjudicated"]
    ADJ["Adjudicated rows<br/>5600 lines"]

    ALL --> REJ
    ALL --> ADJ

    D1["Def 1 — naive<br/>header flag over all claims<br/>rejections unioned in<br/>25.7 percent of 4000"]
    D2["Def 2 — header grain<br/>adjudicated only<br/>dupes and reversals counted<br/>22.8 percent of 3696"]
    D3["Def 3 — line grain<br/>anything not paid counts<br/>including PR<br/>20.3 percent of 5600"]
    D4["Def 4 — line grain<br/>excl reversals and dupes<br/>PR still counted<br/>15.8 percent of 5296"]
    D5["Def 5 — GOVERNED v4.2<br/>excl PR, reversals, dupes,<br/>contractual reductions<br/>12.8 percent of 4745"]
    D6["Def 6 — auth defect slice<br/>CARC 197 family only<br/>same eligible set as Def 5<br/>7.6 percent of 4745"]

    ALL --> D1
    REJ -.unioned into numerator.-> D1
    ADJ --> D2
    ADJ --> D3
    ADJ --> D4
    ADJ --> D5
    D5 --> D6
```

Text fallback: all 5,904 generated rows split into front-end rejections, which
were never adjudicated, and 5,600 adjudicated rows. Definition 1 operates on all
claims and unions the rejections into its numerator, giving 25.7% of 4,000
claims. Definitions 2 through 5 operate only on adjudicated rows, progressively
tightening the eligibility filter: definition 2 at header grain counting
duplicates and reversals gives 22.8% of 3,696; definition 3 at line grain
counting everything that is not paid, including patient responsibility, gives
20.3% of 5,600; definition 4 excludes reversals and duplicates but keeps patient
responsibility, giving 15.8% of 5,296; definition 5, the governed definition,
also excludes patient responsibility and contractual reductions and counts only
real denial CARC codes, giving 12.8% of 4,745. Definition 6 reuses definition
5's eligible set and narrows the numerator to the CARC 197 authorization family,
giving 7.6% of the same 4,745.

Note that definitions 5 and 6 share an eligible denominator — definition 6 is a
root-cause slice *within* the governed metric, not a seventh competing
definition of it.

### Data Flow

One pass, in memory, no persistence:

1. **Generation** — `gen()` produces `list[Line]`. Nothing is read from outside
   the process; the only input is the fixed random seed applied at line 12.
2. **Filtering and aggregation** — `six_definitions()` builds set and list
   comprehensions over that list. Each definition constructs its own eligible
   population independently; no shared intermediate is reused except that
   definition 6 reuses definition 5's `elig5` list.
3. **Formatting** — `pct()` rounds to one decimal place. The entry point formats
   fixed-width columns and computes the min/max spread.
4. **Emission** — `print()` to stdout. The process exits. Nothing is written to
   disk, no exit code is set on any condition, and no data survives the run.

There is no error path anywhere in the flow, because there is no boundary that
can fail. This is recorded as an accurate present-state observation in
`code-quality-assessment.md`, not as a criticism of the spike.

### Key Design Decisions (as found in the code)

These are decisions **embodied in the existing file**, reconstructed from the
code and its own comments. Where rationale is stated in the file it is quoted;
where it is inferred, it is marked as inference. No forward decision is made
here.

#### D1 — Encode denial semantics in value sets, not column names

- **As found**: `DENIAL_CARCS = {197, 198, 199, 96, 16}`,
  `CONTRACTUAL_REDUCTION = {45}`, `DUPLICATE = {18}` at lines 18-20, under the
  comment `# --- CARC semantics (the meaning that lives in VALUES, not column
  names) ---`.
- **Stated rationale**: the comment is explicit — the meaning lives in the
  values. A column named `carc` tells you nothing; the *value* 45 versus 197 is
  the entire difference between an expected contractual reduction and a denial.
- **Consequence**: the semantic content of the metric is concentrated in three
  module constants and is therefore inspectable and diff-able. This is the one
  structural choice in the file that anticipates a governed semantic layer.
- **Alternative visible in the code and rejected**: hard-coding the literals
  inline at each comparison site. Definition 3 and definition 4 partly do this
  (`l.group == "PR"`, `l.clp02 in (4, 22)`), so the discipline is applied to
  CARC codes but not to `clp02` status codes or responsibility groups —
  an inconsistency worth noting for whatever replaces this file.

#### D2 — Fixed seed as the correctness mechanism

- **As found**: `random.seed(42)` at line 12, commented
  `# deterministic: same numbers every run == the whole point`.
- **Consequence**: the spike's figures are citable evidence rather than a
  sample. It also means the script has a **reproducibility contract with no test
  protecting it** — see the RNG-stream defect in `code-quality-assessment.md`,
  which is the direct consequence of this decision meeting an unused variable.
- **Alternative rejected**: a written test suite asserting expected rates.
  Inference — nothing in the file states why; the absence of any test directory
  in the repository is consistent with determinism having been treated as
  sufficient for a spike.

#### D3 — Six definitions written out longhand rather than parameterized

- **As found**: `six_definitions()` (lines 67-113) is a flat sequence of six
  independent comprehension blocks, each with its own comment explaining its
  eligibility rule and intent (`# GOVERNED ...`, `# NAIVE (ungoverned
  favorite) ...`). The shape of the comprehensions repeats.
- **Stated rationale**: none explicit, but the per-definition comments and the
  deliberate independence make the intent legible — inference: each definition
  must be readable and auditable on its own, without the reader mentally
  unrolling a configuration table.
- **Consequence**: duplication is intentional and is **not** a defect at this
  size. It becomes one the moment a seventh definition or a second dataset shape
  is needed.
- **Alternative rejected**: a definition registry driven by declarative filter
  specifications — which is, notably, what the intended semantic layer would be.
  The spike deliberately does not prototype it.

#### D4 — No LLM, no warehouse, no dependencies

- **As found**: the module docstring commits to proving the thesis "WITHOUT any
  LLM"; the only imports are `random` and `dataclasses`.
- **Consequence**: the spike runs anywhere Python runs, in under a second, with
  no credentials and no setup. It executed successfully during this scan on
  Python 3.9.25 with nothing installed. That portability is why it survives as
  usable evidence.
- **Alternative rejected**: building the thesis demonstration on the intended
  DuckDB + RDF stack. Rejecting it kept the evidence independent of the stack
  decision — and the stack remains **decided but not adopted**, so this decision
  is currently the only reason any part of the project is runnable. See
  `technology-stack.md`.

### Improvement Opportunities

Scoped to the architecture of what exists. These are observations, not a plan.

1. **The governed definition is not a governable artifact.** Definition 5 is the
   project's de facto specification, and it exists as a Python comprehension
   with its version number embedded in a display string
   (`"5. GOVERNED first_pass_line_denial_rate v4.2"`). Nothing can validate it,
   diff it semantically, or detect that a code edit changed the metric's
   meaning. This is precisely the gap the intended semantic layer addresses.
2. **No boundary exists at which the eligibility rules could be enforced.** All
   six definitions read raw `Line` attributes directly. There is no eligibility
   abstraction to enforce, so a seventh definition added by hand is
   indistinguishable in kind from the governed one.
3. **Semantic constants are only partly extracted** — see D1. `clp02` status
   codes (`4`, `22`, `1`) and the `PR` group literal are inline while CARC codes
   are named.
4. **The output contract is a formatted string**, so nothing can consume the
   result programmatically without re-parsing a table whose column width is
   already too narrow for its own longest label. See `api-documentation.md` and
   `code-quality-assessment.md`.
5. **The single source file is untracked in git**, so the architecture described
   here has no baseline commit. Recorded in `code-quality-assessment.md`.

## Sources

- `six-denial-rates.py` — read in full and executed; every line reference,
  call relationship, figure, and quoted comment above comes from that file and
  that run
- Repository root listing and exhaustive `.py` census (one file) — verified
  during this scan
- Developer code scan handoff for this stage — content classification and the
  rationale for excluding `.claude/` and `aidlc/` from the architecture
