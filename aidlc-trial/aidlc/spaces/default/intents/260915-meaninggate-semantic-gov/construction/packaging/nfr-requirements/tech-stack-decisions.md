# Tech Stack Decisions — unit `packaging`

Every version below was confirmed real and published, and the whole set was installed together in a clean
virtual environment on Python 3.12.13 before being written down. `TC-3` forbids declaring a fabricated,
renamed or unverified package; `TC-2` requires exact pins. Neither is satisfied by reading a changelog.

## The interpreter

| | |
|---|---|
| Requirement | Python 3.11 or newer (`TC-1`) |
| Verified interpreter | 3.12.13 at `~/.local/bin/python3.12` |
| Environment | A dedicated virtual environment, created from zero |

The ambient interpreter on this machine is 3.9.25 and is **not** usable: it is below `TC-1`'s floor. Nothing
may be installed into it or run with it.

## Direct dependencies

| Package | Pin | Why it is here | Authority |
|---|---|---|---|
| `duckdb` | `1.5.5` | Warehouse query engine — embedded, file-backed, DB-API 2.0 | Contract Design, verified by execution |
| `rdflib` | `7.6.0` | Ontology model, instance graph, traversal | `TC-4`, mandated at intent capture |
| `pyshacl` | `0.40.1` | The validation gate | `TC-4`, mandated at intent capture |
| `pytest` | `9.1.1` | Test runner | Affirmed practice |
| `ruff` | `0.16.8` | Lint and format, 88 columns | Affirmed practice |
| `mypy` | `2.3.1` | Type checking over `meaninggate/` | Affirmed practice |

## The full lock — twenty packages

`requirements.txt` pins the **transitive closure**, not just the six above. `TC-2` requires every dependency
pinned to an exact version; `TC-7` requires byte-identical reruns; `LC-2` requires a clean clone to behave the
same on someone else's machine. A direct-only pin leaves a transitive package free to change between two
clones, which is exactly the class of difference those three constraints exist to exclude.

```
# pip freeze, verbatim, from a clean virtual environment on Python 3.12.13
# that installed only the six direct dependencies. Frozen on Linux/CPython.
ast_serialize==0.11.2
duckdb==1.5.5
html5rdf==1.2.1
iniconfig==2.3.0
librt==0.15.0
mypy==2.3.1
mypy_extensions==1.1.0
owlrl==7.6.2
packaging==26.3
pathspec==1.1.1
pluggy==1.6.0
prettytable==3.18.0
Pygments==2.21.0
pyparsing==3.3.3
pyshacl==0.40.1
pytest==9.1.1
rdflib==7.6.0
ruff==0.16.8
typing_extensions==4.16.0
wcwidth==0.8.5
```

Six direct, fourteen transitive. This is `pip freeze` output pasted verbatim, in its own ordering — an earlier
draft sorted it by hand, which undercut the claim that it was not hand-assembled.

**The full-lock decision was vindicated within hours, by accident.** Two clean-environment freezes taken the
same day on the same machine differed: `wcwidth` resolved to `0.8.4` in the first and `0.8.5` in the second. A
transitive dependency moved underneath the project between two runs, with nothing in a direct-only manifest
that would have recorded it. That is precisely the class of difference `TC-7`'s byte-identical requirement and
`LC-2`'s clean-clone guarantee exist to exclude, and it is no longer hypothetical. The value above is the
later, current one.

**A consequence of that drift:** this lock is a point-in-time snapshot and will go stale on its own, without
anyone editing it. It is correct today and it is not self-maintaining.

**Regeneration obligation.** Changing any direct dependency means regenerating this whole list, **in a clean
environment**. Regenerating it in an environment with anything else installed will capture that too, silently
widening the lock. This is a real cost of the reproducibility `TC-7` asks for, and it falls on whoever bumps a
version.

## Verification performed

Not a changelog reading exercise. What was actually run:

| Check | Result |
|---|---|
| All six published on the index | Yes, each at the version pinned |
| All six resolve together | Yes — no version conflict |
| Clean-environment install on 3.12.13 | Succeeded; froze to exactly the twenty above |
| `rdflib` parses a graph | Yes — N-Triples parsed, one triple |
| **`pyshacl` validates in both directions** | **Yes** — accepts a conformant graph, rejects one missing a required property, and the report names the violated shape |
| `ruff --version` | `ruff 0.16.8` |
| `mypy --version` | `mypy 2.3.1 (compiled: yes)` |
| `duckdb` behavioural checks | Separately committed as `../../../inception/contract-design/engine-verification.py` |
| **All of the above, re-runnable** | **`stack-verification.py` in this directory** — see the note below |

**The `pyshacl` result is the one worth noticing.** `VC-4` makes it a confirmed success criterion that the
validation gate rejects each seeded violation shape *and* accepts clean data — a passing test whose subject is
the gate. That property was just shown to be achievable with the two mandated libraries, at these exact
versions, five Bolts before the ontology unit needs it. Had `pyshacl` and `rdflib` been incompatible at their
current releases, this is where it needed to be found, not at Bolt 5.

**These claims are now committed rather than narrated.** An earlier version of this table asserted all seven
verifications with no reproduction path, which the adversarial review identified as this artifact violating a
standard the project had just adopted at Contract Design. The reviewer could reproduce the twenty-pin freeze
only because a scratch directory happened to survive on this machine. `stack-verification.py` closes that.

**Why checking the pair mattered.** `pyshacl` constrains `rdflib` tightly. A clash between their latest
releases would have been invisible to a version-by-version review and would have surfaced as a failed install
in the middle of the ontology Bolt.

## Configuration placement

| File | Holds |
|---|---|
| `requirements.txt` | The twenty exact pins above, and nothing else |
| `pyproject.toml` | `ruff` (88 columns, lint and format), `mypy` (scope `meaninggate/`), `pytest` configuration |

`TC-2` mandates the pins; it does not forbid a `pyproject.toml`, and without one there is nowhere to configure
any of the three tools. These are separate concerns and coexist normally.

## Not chosen, and why

- **No dependency-management tool** — no Poetry, PDM, uv or Pipenv. `LC-2` documents the install path as
  `pip install -r requirements.txt`, and adding a tool would mean a prospective customer needs it installed
  before they can run the demo.
- **No test-coverage plugin.** The affirmed practice records no numeric coverage floor; `VC-1` through `VC-7`
  are the bar instead. Coverage may be reported as a number, but it is not a gate, so a plugin enforcing one
  would misrepresent the project's own standard.
- **No CI service.** None exists and nothing gates a merge today; the checks adopted here run locally.
- **No containerisation.** Out of scope — distribution is the repository itself.

## Sources

- `../../../../ideation/feasibility/constraint-register.md` — `TC-1`, `TC-2`, `TC-3`, `TC-4`, `TC-7`, `LC-2`,
  `VC-1`, `VC-4`.
- `../../../inception/contract-design/contract-summary.md` — `C2`'s `pinned_here` and
  `declared_but_not_yet_pinned` split, which this pass closes; the engine decision it records.
- `../../../inception/contract-design/engine-verification.py` — the committed DuckDB evidence.
- `aidlc/spaces/default/memory/team.md` — the tool trio, the 88-column setting, the absence of a coverage
  floor, and the no-CI position.
- `aidlc/spaces/default/memory/project.md` — the mandated rules on exact pins, package verification, and the
  interpreter floor.
- `nfr-requirements-questions.md` — `Q1`'s confirmed full-lock answer.
- **`stack-verification.py` in this directory** — the committed, runnable form of every claim in the
  verification table, written after the adversarial review found the table narrated rather than reproducible.
  It asserts the three library versions, that `ruff` and `mypy` run, that `rdflib` parses, that `pyshacl`
  validates in both directions and names the violated shape, and both halves of the `SR-3` confinement finding.
  It exits non-zero if any claim stops reproducing, and it caught a real gap on its first run: `ruff` and `mypy`
  were absent from the project's virtual environment, so the declared stack and the actual environment did not
  match.

## Assumptions & Open Questions

- **A1 — These are latest-at-time-of-writing versions**, pinned on the date of this pass. Nothing upstream
  requires a specific version of any of the six, so "current latest, verified working together" was the
  selection rule. A later bump is a deliberate act with the regeneration obligation above.
- **A2 — The lock is platform-specific in principle, and the narrowing now reaches Bolt 1.** It was frozen on
  Linux with CPython 3.12.13, and that platform is recorded as a comment in the manifest itself so a reader on
  another operating system knows what they are installing. None of the twenty is obviously platform-conditional,
  but nothing here has tested a clone elsewhere. `LC-2` and `NFR9` are confirmed success criteria and Bolt 1's
  own confidence hypothesis is "that clone-and-run works on a machine that is not this one" — so **Bolt 1's
  definition of done gains a clause**: verified on at least one platform other than the authoring machine, or
  the limitation stated plainly in the README. An honest admission in an assumption register does not satisfy a
  success criterion.
- **A3 — `duckdb` is absent from the resolution dry run's output** because it was already installed in the
  working environment when that check ran. It appears in the lock because the clean-environment freeze — the
  authoritative check — includes it. This is why the questions file said nineteen and this artifact says
  twenty.
- **A4 — No lower bound is expressed anywhere.** Every pin is an equality, so there is no recorded statement
  of the oldest version that would work. That is what `TC-2` asks for and it means a bump has no compatibility
  floor to check against.
