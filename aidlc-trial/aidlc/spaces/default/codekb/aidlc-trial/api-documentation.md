# API Documentation

> Reverse-engineered from commit `ace5e59`, full-repository scan. This artifact
> is thin because the repository has almost no API surface. That is an accurate
> finding, not an incomplete one.

## Summary

**There is no programmatic API of any kind.** Verified absent across the whole
repository:

| Surface | Status |
|---|---|
| HTTP / REST endpoints | **none** — no web framework, no route definitions, no handlers |
| GraphQL schema | **none** |
| gRPC / protobuf services | **none** — no `.proto` files |
| Event-driven / message contracts | **none** — no queue, topic, or broker client |
| CLI interface | **none** — no argument parser, no flags, no subcommands, no environment-variable inputs |
| Serialization boundary | **none** — nothing is marshalled to or from any wire format |
| Schema files | **none** — no JSON Schema, OpenAPI, Avro, or SHACL shapes |
| Database interface | **none** — no driver, no connection, no query |
| Published library surface | **none** — no package, so nothing is importable by path |

The repository contains exactly one application source file and it has no
integration boundary at all. See `architecture.md` for the consequences.

## The one external contract: the stdout report

The only thing that crosses the process boundary is **text printed to stdout**,
read by a human. It is a *de facto* contract — nothing declares it, nothing
validates it, and nothing consumes it programmatically.

### Invocation

```
python3 six-denial-rates.py
```

- **Arguments**: none accepted. Any argument passed is silently ignored.
- **Environment variables**: none read.
- **stdin**: not read.
- **Files / network**: none touched.
- **Exit code**: `0` on success by default. **No exit code is ever set
  deliberately**, so there is no failure signal — a non-zero code can only come
  from an unhandled Python exception.
- **stderr**: never written to.
- **Determinism**: guaranteed by `random.seed(42)` at line 12. Identical output
  on every run on a given Python version.

### Response shape

Structure emitted by lines 118-127:

1. A blank line, then a row-count header:
   `Synthetic quarter: {rows:,} rows ({claims:,} claims)`, then a blank line.
2. A column header formatted `{'Definition':<52}{'Rate':>8}{'Denominator':>14}`.
3. A rule of 74 hyphens.
4. Six data rows, each formatted `{name:<52}{rate:>7}%{den:>14,}`.
5. A second rule of 74 hyphens.
6. A spread line:
   `SPREAD: {min}%  ->  {max}%   ({ratio}x)   on IDENTICAL data`, then a blank
   line.

### Observed response (executed during this scan)

```
Synthetic quarter: 5,904 rows (4,000 claims)

Definition                                              Rate   Denominator
--------------------------------------------------------------------------
1. Naive header + rejections unioned (ungoverned default)   25.7%         4,000
2. Header grain, +dupes +reversals                     22.8%         3,696
3. Line grain, PR+dupes+reversals all counted          20.3%         5,600
4. Line grain, excl reversals+dupes, keep PR           15.8%         5,296
5. GOVERNED first_pass_line_denial_rate v4.2           12.8%         4,745
6. Auth-defect-only slice (CARC 197 family)             7.6%         4,745
--------------------------------------------------------------------------
SPREAD: 7.6%  ->  25.7%   (3.4x)   on IDENTICAL data
```

**The contract is already broken in row 1.** The `Definition` field is 52
characters wide, but definition 1's label is **57** characters, so that row's
rate and denominator are pushed right and do not align with the other five. This
is visible in the output above and is recorded as a defect in
`code-quality-assessment.md`. Any consumer that parsed this table by column
offset would mis-read row 1 today.

### Field semantics

| Field | Type | Meaning |
|---|---|---|
| `Definition` | string, left-aligned, nominal width 52 | Human label naming the grain, the eligibility rule, and whether the definition is the governed one |
| `Rate` | float, one decimal place, `%` suffix | Percentage of the eligible population counted as denied under that definition |
| `Denominator` | integer, thousands-separated | Size of that definition's eligible population — **differs per definition**, which is the point of the report |
| `SPREAD` | two rates and a ratio | Minimum rate, maximum rate, and `max / min` rounded to one decimal place |

Note the ratio guard at line 127: `round(max(vals)/max(min(vals),0.1),1)` floors
the divisor at `0.1` to avoid division by zero. This is the only defensive
construct in the file.

## Internal call surface

Recorded for completeness. These are module-level functions in an untracked
standalone script; **none of them is a published or stable interface**, and
nothing outside the file calls any of them.

| Signature | Returns | Notes |
|---|---|---|
| `gen(n_claims=4000)` | `list[Line]` | Only parameter is the claim count. No type annotations. Consumes the module RNG, so call order affects output. |
| `six_definitions(lines)` | `list[tuple[str, float, int]]` | Six `(label, rate, denominator)` triples in fixed order. Pure with respect to its input. |
| `pct(num, den)` | `float` | Percentage to one decimal place. **Returns `0.0` when `den` is falsy** rather than raising — see the defect record in `code-quality-assessment.md`. |
| `Line(...)` | `Line` | Plain dataclass constructor, 7 positional-or-keyword fields, no defaults, no validation. See `code-structure.md` for field meanings. |

Contract characteristics across all four: no input validation, no precondition
checks, no raised exceptions, no documented error behaviour, and no type
annotations on any function signature.

## Not an API surface: `.mcp.json`

`.mcp.json` at the repository root declares five MCP servers (`context7` over
HTTP; `aws-mcp`, `aws-pricing`, `aws-iac`, `aws-serverless` launched via `uvx`).
These are **development-harness integrations for the AI-DLC framework**, not
interfaces of this project. The project's code makes no network call of any kind.
See `dependencies.md`.

## Implication for downstream stages

Because there is no existing API surface:

- There is **no external contract to preserve** during Construction. Contract
  Design starts from nothing, with full freedom.
- There is **no consumer to break**. Blast-radius analysis of the one source file
  finds zero dependents.
- The stdout report is the only observable behaviour, and its only current
  consumer is a human reading a demo. If the spike's figures are to remain
  citable evidence, the reproducibility of those numbers — not the table's
  formatting — is the property worth protecting.

## Sources

- `six-denial-rates.py` — read in full and executed (`python3
  six-denial-rates.py`); the observed report above is that run's actual output,
  and every format string, signature and line reference comes from the file
- Field-width arithmetic verified during this synthesis: the definition 1 label
  measures 57 characters against a 52-character field
- Exhaustive repository search for web frameworks, route definitions, argument
  parsers, schema files, and protobuf definitions — all absent
- `.mcp.json` — read in full; declares development-harness servers only
