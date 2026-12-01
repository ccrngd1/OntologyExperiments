# Reverse Engineering Timestamp

## When

| Field | Value |
|---|---|
| **Reverse engineering performed** | 2026-09-15 |
| **Synthesis completed (UTC)** | 2026-09-15T21:52:56Z |
| **Intent** | `260915-meaninggate-semantic-gov` |
| **Depth** | Standard |
| **Scan breadth** | Full rescan — the whole repository |
| **Store state before this run** | `NO_STORE` — first scan for this repository, nothing to merge |

## What was scanned

| Field | Value |
|---|---|
| **Repository** | workspace root, `~/aidlc-trial` — unrecorded project-root repo, no sibling repos |
| **Code knowledge base store** | `aidlc/spaces/default/codekb/aidlc-trial/` |
| **HEAD commit** | `ace5e5952474ef79cc7d214ba947b718d69e76b2` |
| **Commit subject** | "Scaffold AI-DLC 2.9.0 (Claude Code harness)" |
| **Commit date** | 2026-09-15 16:31:48 +0000 |
| **Commits in repository** | 1 |
| **Branch** | `master` |
| **Files scanned, excluding `.git`** | 401 |
| **Application source files** | **1** — `six-denial-rates.py`, 127 lines |

### Working-tree state at scan time

The scan was performed against a **dirty working tree**, which matters for
reproducing this knowledge base:

| Path | Git state |
|---|---|
| `six-denial-rates.py` | **untracked** (`??`) — the only application source file is not committed |
| `aidlc/spaces/default/intents/` | untracked (`??`) — this workflow's records |
| `aidlc/spaces/default/knowledge/` | untracked (`??`) |
| `aidlc/spaces/default/memory/project.md` | modified (` M`) |

Because the sole application source file is untracked, **the HEAD commit above
does not contain the code this knowledge base describes.** Checking out
`ace5e59` cleanly would yield a repository with no application code. The file's
content is instead identified by hash:

- `six-denial-rates.py` sha256 =
  `cefe50f178b23665b2f3724ae649e8bc2857591ff043b6e1cb54fa298c3e90a0`

This is recorded as defect D3 in `code-quality-assessment.md`.

## Verification performed during this run

The scan did not rely on documentation or on previously published claims for the
facts that mattered:

- `six-denial-rates.py` was **read in full and executed** (`python3
  six-denial-rates.py`) on Python 3.9.25. It produced 5,904 rows across 4,000
  claims and a 7.6% → 25.7% (3.4x) spread, matching the figures previously
  published for this spike to the decimal.
- The **decided technology stack was probed directly** —
  `duckdb`, `rdflib`, `pyshacl`, `networkx`, `boto3`, `pandas` all verified **not
  installed**. Recorded as decided-but-not-adopted in `technology-stack.md`.
- Every claimed **absence** (manifests, CI, linters, formatters, test
  directories, coverage config, README, `meaninggate/`, virtual environments) was
  confirmed by explicit existence check, not inferred.
- The two flagged code-level defects were **independently re-verified**: the
  `pct()` empty-denominator branch by reading line 65, and the line-36 RNG draw
  by an empirical stream-divergence check. Both in
  `code-quality-assessment.md` (D1, D2).

## Artifacts produced

All nine artifacts were created fresh by this run. There was no prior store, so
nothing was merged and no coverage backstop comparison was run.

| # | Artifact | Notes |
|---|---|---|
| 1 | `business-overview.md` | Domain, purpose, verified figures |
| 2 | `architecture.md` | Diagrams incl. interaction diagrams; decisions as found |
| 3 | `code-structure.md` | Owns content classification and symbol inventory |
| 4 | `api-documentation.md` | Thin — no programmatic API exists |
| 5 | `component-inventory.md` | 1 component; owns the "not components" exclusions |
| 6 | `technology-stack.md` | Separates in-use from decided-but-not-adopted |
| 7 | `dependencies.md` | Owns the manifest-absence record |
| 8 | `code-quality-assessment.md` | Owns the defect register and absences |
| 9 | `reverse-engineering-timestamp.md` | This file |

**Several artifacts are deliberately thin.** The repository contains one 127-line
application source file; a thin honest artifact is the correct output here, and
padding it would be a defect. Each inventory or finding is recorded once in its
owning artifact and cross-referenced elsewhere rather than repeated.

## Coverage caveats for the next rerun

Read these before trusting the scope block below:

1. **`.claude/` and `aidlc/` were skimmed at directory granularity only, and
   deliberately so.** `.claude/` is the installed AI-DLC development framework —
   vendored tooling that drives this workflow, not this project's code. `aidlc/`
   holds this workflow's own generated records. Neither was inventoried
   component-by-component, and **no such inventory should be inferred from a
   `kind: full` claim**. `kind: full` here means the repository's *application
   surface* was covered exhaustively — which it was, because that surface is one
   file.
2. **The `aidlc/` tree is a moving target.** Its file count grew from 102 to 105
   between the developer's scan and this synthesis, because the workflow writes
   records while it runs. Nothing architectural should be inferred from its size.
3. **The scanned application code is uncommitted**, so a rerun that begins from a
   clean checkout of `ace5e59` will find no application code and will legitimately
   disagree with this store. Compare against the sha256 above.
4. **The decided stack is absent, not undiscovered.** If a future rerun finds
   `duckdb`, `rdflib`, `pyshacl`, `networkx`, or `boto3` present, that is genuine
   adoption between runs, not a correction of this scan.

## Scope of Analysis

```yaml
scope_version: 1
kind: full
intent: 260915-meaninggate-semantic-gov
fingerprint: 6f16172cd62156b0183b7df3b2a9115c93cf2125
analyzed:
  paths:
    - ./
    - six-denial-rates.py
    - .gitignore
    - .mcp.json
  components:
    - six-denial-rates-spike
shallow:
  paths:
    - .claude/
    - aidlc/
```
