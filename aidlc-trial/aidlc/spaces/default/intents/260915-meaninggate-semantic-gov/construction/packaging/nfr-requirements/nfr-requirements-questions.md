# NFR Requirements — Questions — unit `packaging`

This stage runs once per Unit of Work. This pass is for **`packaging`** (U1), the first Bolt: the dependency
manifest, the tool configuration, the licence and the README.

Because `packaging` is tagged `packaging` rather than `service` or `ui`, four of the seven artifacts this stage
can produce do not apply — performance, scalability, reliability and observability requirements all belong to
a running service, and there is no service here. This pass produces security requirements, tech-stack
decisions, and traceability.

## Verified before asking, rather than asked about

`TC-3` forbids declaring a fabricated, renamed or unverified package, and `TC-2` requires exact pins. So the
stack was checked rather than assumed. All six direct dependencies are real, published, and resolve together:

| Package | Latest | Role |
|---|---|---|
| `duckdb` | 1.5.5 | Warehouse query engine — already verified by execution at Contract Design |
| `rdflib` | 7.6.0 | Ontology model and graph — mandated by `TC-4` |
| `pyshacl` | 0.40.1 | Validation gate — mandated by `TC-4` |
| `pytest` | 9.1.1 | Tests |
| `ruff` | 0.16.8 | Lint and format |
| `mypy` | 2.3.1 | Type checking |

A dependency-resolution dry run over all six succeeds and pulls in 13 transitive packages: `Pygments`,
`ast_serialize`, `html5rdf`, `iniconfig`, `librt`, `mypy_extensions`, `owlrl`, `packaging`, `pathspec`,
`pluggy`, `prettytable`, `pyparsing`, `typing_extensions`, `wcwidth`. No version conflict — which was worth
checking, because `pyshacl` constrains `rdflib` tightly and a clash there would not have surfaced until Bolt 5.

## A finding from this pass, which changes a requirement rather than recording one

The ungoverned harness runs **model-authored SQL with no parameter binding**. That is its entire purpose —
`FR7.1` gives it one general query tool, and `VC-7` requires its confusion to be genuine. But it means the
governed path's protections do not apply to it: a bound parameter cannot inject, and the ungoverned harness
does not use bound parameters.

Verified by execution: on an ordinary read-write connection, `DROP TABLE` **succeeds**. The model can destroy
the warehouse mid-run. With `read_only=True`, `SELECT` works while `DROP`, `INSERT`, `UPDATE` and `CREATE` are
all blocked with `InvalidInputException`.

This is not a hypothetical. A mid-run `DROP` would corrupt the later iterations of the at-least-twenty-run
distribution, and `TC-7`'s byte-identical rerun guarantee would fail for a cause nobody would think to look
for. `Q2` settles it.

## Questions

## Q1. Does `requirements.txt` pin only the six direct dependencies, or all nineteen?

`TC-2` says "pin every dependency to an exact version". Read narrowly that means the six declared ones; read
literally it means the transitive closure too. `TC-7` wants byte-identical reruns and `LC-2` wants a clean
clone to behave the same on someone else's machine, and a transitive package bumping between those two clones
is exactly the gap a direct-only pin leaves open.

A. **All nineteen, a full lock.** Every direct and transitive package at an exact version. A clean clone
   installs byte-identical dependencies whenever it is run, which is what `TC-7` and `LC-2` together imply.
   Costs a longer file that must be regenerated when a direct dependency changes.
B. The six direct dependencies only. Shorter, conventional, and easier to maintain — and it lets a transitive
   package change underneath the demo without anything recording that it did.
C. Six direct pins in `requirements.txt`, with the full nineteen-package lock in a separate committed file that
   the documented install path uses. Both audiences served; two files to keep in step.
X. Other (please specify)

[Answer]: A

## Q2. How is the ungoverned harness's SQL surface confined?

The finding above. The demo deliberately executes untrusted model-authored SQL, and the data is synthetic, so
the blast radius is a throwaway file rather than anything real. The question is what the requirement says.

A. **A read-only connection for the ungoverned harness, and a disposable warehouse file per run.** Verified to
   block `DROP`, `INSERT`, `UPDATE` and `CREATE` while leaving `SELECT` working. Protects the run's integrity
   and `TC-7`, and it is honest about what the harness is: a deliberate execution surface for untrusted text,
   confined rather than trusted.
B. Read-only connection only, reusing one warehouse file across runs. Simpler; a corrupted file would persist
   between runs rather than being rebuilt.
C. No confinement — the data is synthetic and disposable, so a destroyed warehouse is a failed run and nothing
   worse. Fewest moving parts, and it leaves a determinism failure mode with no diagnostic.
X. Other (please specify)

[Answer]: A

## Q3. What security requirements apply to a project with no deployment and no real data?

There is no service, no network listener, no user accounts and no real data (`DC-1`). Most of a security
requirements document would be inapplicable boilerplate. What genuinely applies:

A. **Only the four that bite here**, stated precisely and checkably: no real protected health information or
   personally identifiable information ever enters the repository (`DC-1`); no credential is ever hardcoded —
   model access resolves through the standard AWS credential chain; the untrusted-SQL surface is confined per
   `Q2`; and the run record must carry no credential material, only model identifiers, temperatures and
   answer text. Everything else is recorded as not applicable, with the reason.
B. The four above plus a full conventional threat model — authentication, authorisation, transport security,
   secrets rotation — marked not-applicable item by item, so the absence is demonstrably considered rather
   than overlooked.
C. Only `DC-1`, since it is the sole confirmed hard constraint in this area and the rest follow from having no
   service.
X. Other (please specify)

[Answer]: A

## Q4. Seven corrections are owed to this stage, but only one belongs to `packaging`. Where do the other six go?

Delivery Planning front-loaded all ten outstanding corrections into Bolt 1. Seven of those are owed
specifically to NFR Requirements — but NFR Requirements runs **per unit**, and this pass is `packaging`. Only
the README's cost line is a `packaging` concern. The others belong to units that have not been reached:
the model-free mode's scope and the accessibility requirements to `runner` and `foundations`, the executor's
allowlist to `semantic-layer`, the narrowed reproducibility claim to `synthetic-data`.

A. **Record all seven here as a register, resolve the one that is `packaging`'s, and carry the other six
   forward to the unit that owns each** — naming the unit and the reason in this pass's artifacts, so the
   register travels with the workflow rather than living in a superseded note.
B. Resolve all seven here, in the `packaging` pass, since NFR Requirements is nominally their owner. Gets them
   closed in one place, and it means deciding the runner's accessibility requirements eight Bolts before the
   runner is designed.
C. Resolve only `packaging`'s, and rely on the delivery plan to surface the rest when their units come up.
X. Other (please specify)

[Answer]: A

## Consolidated Summary Confirmation

Summary of confirmed answers:

- **`requirements.txt` carries a full lock of all twenty packages** — the six direct dependencies and the
  fourteen transitive ones — each at an exact version. `TC-2` requires every dependency pinned; `TC-7` wants
  byte-identical reruns and `LC-2` wants a clean clone to behave the same elsewhere, and a transitive package
  bumping between two clones is precisely the gap a direct-only pin leaves open. [Q1]
- **The ungoverned harness gets a read-only connection and a disposable warehouse file per run.** Verified by
  execution: on a read-write connection a model-authored `DROP TABLE` succeeds and destroys the warehouse;
  with `read_only=True`, `SELECT` works while `DROP`, `INSERT`, `UPDATE` and `CREATE` all raise. [Q2]
- **Four security requirements, stated precisely, with everything else recorded as not applicable and why.**
  No real protected health information or personally identifiable information ever enters the repository; no
  credential is ever hardcoded, with model access resolving through the standard AWS credential chain; the
  untrusted-SQL surface is confined per `Q2`; and the run record carries no credential material. [Q3]
- **All seven corrections owed to this stage are registered here, `packaging`'s one is resolved, and the other
  six are carried forward** to the unit that owns each, named with its reason — because this stage runs per
  unit and six of the seven belong to units not yet reached. [Q4]

Corrected while writing this: the lock is **twenty** packages, not the nineteen stated in the questions above.
The resolution dry run omits a package already present in the working environment, so `duckdb` was missing
from that count. A fresh virtual environment on Python 3.12.13 installing all six directs freezes to twenty.

Verified by execution rather than asserted, and each of these is a fact a later Bolt depends on:

- All six direct dependencies are real and published, and they **resolve and install together** with no version
  conflict. Worth checking rather than assuming: `pyshacl` constrains `rdflib` tightly, and a clash there would
  not have surfaced until Bolt 5.
- **`pyshacl` 0.40.1 with `rdflib` 7.6.0 validates in both directions** — it accepts a conformant graph and
  rejects one missing a required property, and the validation report names the violated shape. That is the
  exact shape `VC-4` demands of the validation gate, and it is now known to be achievable with the mandated
  libraries five Bolts before the ontology unit needs it.
- `ruff` 0.16.8 and `mypy` 2.3.1 both run.

One consequence recorded rather than discovered later: the full lock has a maintenance cost. Changing any
direct dependency means regenerating the whole file, and the regeneration must happen in a clean environment
or it will capture whatever else is installed there. That is a real obligation on whoever bumps a version, and
it is the price of the reproducibility `TC-7` asks for.

Does this all look correct before I generate the artifacts?

- Looks correct
- Request changes

[Answer]: Looks correct
