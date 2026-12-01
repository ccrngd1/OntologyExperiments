# Technology Stack Decisions — unit `refusal-evaluation`

**This unit selects nothing new.** It needs the standard library, the governed harness, and U2's run
record store, all of which are already built and pinned.

| Decision | Choice | Alternative rejected |
|---|---|---|
| `D1` | The authored set as a Python data module of frozen dataclasses | YAML or JSON file loaded at runtime |
| `D2` | `json` from the standard library for the results file, written by hand to `C14`'s field list | `pydantic` or a schema library |
| `D3` | Atomic write: a temporary file in the same directory, then `os.replace` | Writing in place |
| `D4` | The set digest from `hashlib.sha256` over a canonical serialisation of the set | Hashing the source file's bytes |
| `D5` | The scoring command lives in U9's command-line surface and calls this unit's entry point | A second entry point owned by this unit |

## `D1` — The set as a data module

A Python module of frozen `EvaluationQuestion` records is typed, is checked by `mypy`, and needs no
parser. It also cannot fail to load at runtime from a malformed file. A YAML file would need PyYAML,
which is not pinned in `requirements.txt`, and that would be a new dependency (`NFR11.1`). A JSON
file would lose type checking over the enumerations. The canonical entry's text is taken from
`harnesses.question.CANONICAL_QUESTION` by import, which a data file could not do (`BR1.4`).

## `D2` — Hand-written JSON to `C14`'s field list

`C14` is small and frozen, and it forbids JSON floats. The writer emits exactly `C14`'s fields and
nothing else, so a new field on an in-process object cannot leak into the file (`NFR12.2`). A schema
library would be a new pinned dependency for sixteen fields: eight top-level fields and eight per entry.

## `D3` — Atomic write

`os.replace` within one directory is atomic on POSIX. A half-written file would be read by U8 as
present-and-malformed, which is a different finding from absent (`BR3.6`).

## `D4` — The set digest over a canonical serialisation

The digest is taken over the set's canonical content (sorted keys, fixed separators), not over the
source file. A reformatting pass by `ruff` then cannot change a result's identifier, while any change
to a question's content does (`NFR1.1`).

## `D5` — The command belongs to U9

Frozen contract `C1` already places `scoring_run` in U9's command-line surface, and U9 builds the
world, the harness and the header (`BR3.2`, `BR3.5`). A second entry point in this unit would mean two
places deciding how a scoring run is wired. `C14`'s `produced_by` ("U7's opt-in scoring command only")
and `C13`'s docstring ("U7's separate opt-in, marker-gated scoring command") are read as naming this
unit's entry point, which U9's command calls. No contract wording changes.

## Versions

Standard library only, plus `meaninggate.harnesses` and `meaninggate.foundations`, both built.
`requirements.txt` does not change.

## Sources

- `aidlc/spaces/default/codekb/aidlc-trial/technology-stack.md` — the reverse-engineered baseline, which records zero third-party dependencies at the scan commit. That scan is now stale; `harnesses`' `tech-stack-decisions.md` tabulates how. This unit keeps the count unchanged.
- `./security-requirements.md` — `NFR1.1`, `NFR11.1`, `NFR12.2`.
- `../functional-design/rules.md` — `BR1.4`, `BR3.2`, `BR3.5`, `BR3.6`.
- `<record>/inception/contract-design/contract-summary.md` — `C1`, `C14`.
- `requirements.txt` — PyYAML is absent, which is checked rather than assumed.

## Assumptions & Open Questions

- **`D1` means the set changes only through a code change**, which is deliberate. The set is a
  measurement target, and it must change reviewably, never at runtime.
