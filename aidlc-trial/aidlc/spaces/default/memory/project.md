# Project-Level Rules

> Project-specific specialisation and corrections. Loaded after `org.md` and
> `team.md` as strict-additive guidance; contradictions with broader policy
> are rejected. Populated by practices-discovery and the self-learning loop.
>
> Use sparingly: most teams don't need a project layer. Reach for it
> only when this specific project needs stable, durable guidance beyond the
> team practice (for example, package-specific release checks or an additional
> regression suite for a legacy component).

## Way of Working

<!-- Project-specific specialisation. Example: -->
<!-- This monorepo requires package-scoped branch names and a package owner -->
<!-- review in addition to the team's normal merge policy. -->

- Do not compute a sequencing score when the constraint structure already fixes the order. A score that agrees with the dependency graph adds no information and is then cited as though it decided something. State that the graph decided it, and reserve scoring for genuinely competing independent items. (learned 2026-09-22) <!-- cid:260915-meaninggate-semantic-gov:delivery-planning:2fbfb87f942fa065ae3befd73821dc49c87e5c4c3e03f0b9286a6cee5ed0cc08 -->

## Walking Skeleton

<!-- Project-specific specialisation. Example: -->
<!-- The walking skeleton must exercise the legacy service adapter as well -->
<!-- as the new service boundary. -->

## Testing Posture

<!-- Project-specific specialisation. -->

- Before trusting an assertion, ask what would make it fail. Comparing one expression against itself in a single process is a tautology however important the property it names. Derive the two sides by independent routes, and where the property is about stability across runs, compare across a fresh interpreter rather than within one. (learned 2026-09-22) <!-- cid:260915-meaninggate-semantic-gov:contract-design:c5f47e955101bef98b645ee7e8804ac4d1a610351c8ac323b015386514c95e3e -->

## Change Control

<!-- Project-specific. Mode: strict or relaxed. Strict here holds for every intent and cannot be changed from chat. -->

## Deployment

<!-- Project-specific specialisation. -->

## Code Style

<!-- Project-specific specialisation. -->

- Write no JSON float to any persisted file. Counts are integers, money is an integer in minor units, and an exact value is a decimal string. This keeps byte-identical reruns from depending on a float's text form while leaving the exact value present and comparable. The rule governs serialized files only: an in-process value type that is never written to disk keeps its float, because removing it would drop a field the requirements enumerate. (learned 2026-09-22) <!-- cid:260915-meaninggate-semantic-gov:contract-design:1539aeacd10da2e869dcd900fce756ac3bbfa540e166f4b50a295b5a1d01a0d7 -->

- Every compiled query carries an explicit ORDER BY over a total ordering of its output. Measured on this project's engine at this project's scale, GROUP BY without ORDER BY produced 21 distinct row orderings in 30 runs; a smaller case produced 2 in 30. Intermittent ordering instability is worse than a consistent wrong answer, because it passes in a small test and fails at scale. (learned 2026-09-22) <!-- cid:260915-meaninggate-semantic-gov:contract-design:5f7b881e6cad4902fbc2463ff31c2c3cba9c637270d08cb61e1a1a8ab399768f -->

- SQL returns integer counts only; every rate is divided in Python. The engine does not raise on division by zero: it returns inf, and zero over zero returns nan, so a rate computed in SQL over an empty population yields a value that formats as text and survives arithmetic. Keeping the division in Python is what lets the metric record return an explicit undefined instead of a number. (learned 2026-09-22) <!-- cid:260915-meaninggate-semantic-gov:contract-design:66d25998165b2f9182caefc19e66a5c088cebd7985c5e0887cd509fb345b8fa3 -->

## Tech Stack

<!-- Technology choices locked for this project. -->

## Decided

<!-- Decisions made in earlier stages that should not be re-asked. -->
<!-- Format: DECIDED: [decision] (Stage [slug], [date]) -->

## Scope Overrides

<!-- Custom scope rules for this project. -->

## Forbidden

<!-- Populated by practices-discovery affirmation gate. -->
<!-- Format: NEVER [behavior] (affirmed [date]) -->
<!-- Example: NEVER throw exceptions across service layer boundaries (affirmed 2026-05-17) -->

- NEVER allow real protected health information or personally identifiable information to enter this repository at any point (constraint DC-1, confirmed hard constraint; constraint DC-2's conclusion that no regulatory framework attaches is void the moment this is broken). (affirmed 2026-09-15)

- NEVER declare or install a fabricated, renamed, or unverified package name (constraint TC-3, confirmed). (affirmed 2026-09-15)

- NEVER present the ungoverned result as a single selected run instead of a distribution across runs (constraint VC-5, confirmed success criterion). (affirmed 2026-09-15)

- NEVER let a cached model response stand in for measuring a run or manufacture variance that was not observed; a cache may only replay a recorded set of distinct runs for someone who cannot make live calls (interview Q4, human-stated). (affirmed 2026-09-15)

- NEVER manufacture the ungoverned harness's failure by rigging the schema; the ambiguity must be modelled on real payor naming conventions even though that is the harder road (constraint VC-7, confirmed success criterion). (affirmed 2026-09-15)

- NEVER rename, clarify, or lint the generated warehouse's deliberately cryptic column names; their realistic ambiguity is a confirmed requirement rather than debt (constraint VC-7 and product unit PU-2, confirmed; interview Q6). (affirmed 2026-09-15)

- NEVER have the model author SQL on the governed path; governed queries are compiled deterministically from typed metric requests (constraint TC-8, confirmed). (affirmed 2026-09-15)

## Mandated

<!-- Populated by practices-discovery affirmation gate. -->
<!-- Format: ALWAYS [behavior] (affirmed [date]) -->
<!-- Example: ALWAYS use Result<T,E> for fallible operations in service layer (affirmed 2026-05-17) -->

- ALWAYS generate every dataset synthetically from the project's seeded generator, and treat that generator as the only source of data in this repository (constraint DC-1, confirmed hard constraint). (affirmed 2026-09-15)

- ALWAYS pin every dependency to an exact version in `requirements.txt` (constraint TC-2, confirmed). (affirmed 2026-09-15)

- ALWAYS confirm a package is real and published before declaring it as a dependency (constraint TC-3, confirmed). (affirmed 2026-09-15)

- ALWAYS use `ruff` for lint and format, `mypy` for type checking, and `pytest` for tests, with tool configuration in `pyproject.toml` and exact dependency pins in `requirements.txt` (interview Q7, human-stated). (affirmed 2026-09-15)

- ALWAYS keep the path from a clean clone to a running demo working through `pip install -r requirements.txt` and the documented run command, with no manual setup step that is not documented (constraint LC-2, confirmed success criterion). (affirmed 2026-09-15)

- ALWAYS build and run against Python 3.11 or newer inside the project's dedicated virtual environment (constraint TC-1, confirmed; satisfiable today with the verified Python 3.12.13 interpreter at `~/.local/bin/python3.12`). (affirmed 2026-09-15)

- ALWAYS make data generation deterministic from a fixed seed, such that reruns are byte-identical (constraint TC-7, confirmed success criterion). (affirmed 2026-09-15)

- ALWAYS prove the governed answer correct by diffing it against the generated ground-truth manifest for a zero diff, with that manifest emitted by the generator from the generative process rather than by querying through the semantic layer, instead of asserting that the answer is correct (constraint VC-1, confirmed success criterion). (affirmed 2026-09-15)

- ALWAYS assert run-to-run identity of the governed answer in tests rather than describing it in prose (constraint VC-2, confirmed success criterion). (affirmed 2026-09-15)

- ALWAYS test the validation gate in both directions as the subject under test, with a passing test asserting that the gate rejects each seeded semantic violation shape and accepts clean data (constraint VC-4, confirmed success criterion). (affirmed 2026-09-15)

- ALWAYS resolve every governed claim to a metric version, a graph path, a policy citation, and a lineage identifier (constraint VC-6, confirmed success criterion). (affirmed 2026-09-15)

- ALWAYS use the identical model and identical temperature on both harnesses, so any divergence is attributable to semantics rather than to the model (constraint TC-5, confirmed). (affirmed 2026-09-15)

- ALWAYS make every one of the at least 20 ungoverned iterations a distinct model call (interview Q4, human-stated; constraint OC-1, confirmed). (affirmed 2026-09-15)

- ALWAYS resolve the trunk, the Construction worktree base, and the merge target to the branch `main` (interview Q2, human-stated). (affirmed 2026-09-15)

- ALWAYS keep every application source file under version control (interview Q8, human-stated). (affirmed 2026-09-15)

- ALWAYS ship a licence file granting the recipient the right to use the repository before it is shared with anyone outside the team (interview Q8, human-stated). (affirmed 2026-09-15)

- ALWAYS give code identifiers, metric definition names, ontology terms, and test names that carry their domain meaning, with the generated warehouse's column names as the single exception (interview Q6, human-stated). (affirmed 2026-09-15)

## Corrections

<!-- Project-specific corrections from human feedback. -->
<!-- Format: NEVER/ALWAYS [behavior] (learned [date]) -->
- When a request names documents that are already onboarded into the space's document catalog, read them through the catalog's show path rather than the single-path document reader: it handles more than one document and keeps their claims out of artifacts except through confirmed question answers. (learned 2026-09-15) <!-- cid:260915-meaninggate-semantic-gov:intent-capture:8d50274206ad439d40081d74292f65496da7f3d0fd66e1d99ff852cdc77c3f1e -->
- A reference document's own stakeholder cast is not automatically this build's stakeholders. Decisions recorded in such a document can bind the build as confirmed success criteria without their authors becoming live decision-makers. (learned 2026-09-15) <!-- cid:260915-meaninggate-semantic-gov:intent-capture:8f0708f979124ff340b1a2486395fb720710bfb9787d1b26c27063b6ccd28c88 -->
- When a question has more options than the interface shows at once, carry the unshown options into a follow-up rather than dropping them, and re-ask explicitly when a shown-but-unselected option is one a reference document treats as required. (learned 2026-09-15) <!-- cid:260915-meaninggate-semantic-gov:intent-capture:cc1850b022f0d502832a9265317801d32a6dfb71afc7471026aca756d179f5c4 -->
- Run a prior spike or reference implementation rather than trusting the figures a reference document publishes for it. Verifying converts an inherited assertion into evidence, and lets tolerances be set against observation instead of guessed. (learned 2026-09-15) <!-- cid:260915-meaninggate-semantic-gov:feasibility:baa5347d0ed2aa28c657c404f7a110ae8b3c53524e7514da8c4b6e57979cc7a6 -->
- Inspect the environment and execute what already exists before writing a stage's questions, so the questions carry concrete findings rather than asking the human for facts that are discoverable from the workspace. (learned 2026-09-15) <!-- cid:260915-meaninggate-semantic-gov:feasibility:bffb005802e8fb5e7e9da39852082fae1b7bd613057e35e42224bc7dd8aa9a78 -->
- Keep constraints that bind the test suite in their own section of the constraint register, separate from those that bind the implementation; otherwise self-verification requirements get buried among ordinary technical boundaries. (learned 2026-09-15) <!-- cid:260915-meaninggate-semantic-gov:feasibility:ec27446effb5bd8362ee3dac14913059178daab9b54bf35afc23f702896dd17c -->
- Before adding an element to a designed output, check whether an acceptance criterion enumerates the set or merely describes it. Adding to an enumerated set breaks the criterion, not just the design. (learned 2026-09-17) <!-- cid:260915-meaninggate-semantic-gov:units-generation:00b3accd6fe52e0c0408815787207dff55498a66b68c266458dfcd86f156c6ce -->
- A property established at one granularity may be false at the next. Verify an inherited claim at the granularity you are working at before building a boundary on it. (learned 2026-09-17) <!-- cid:260915-meaninggate-semantic-gov:units-generation:bd2621a78bc441ab8e2bb99c13c576710918161966bb6accf009918ec98f53c6 -->
- When a review finding is carried forward to a later stage, re-check whether the stated reason for an earlier decision still holds once the finding is resolved. Resolving it can incur the very cost an earlier choice was made to avoid. (learned 2026-09-17) <!-- cid:260915-meaninggate-semantic-gov:units-generation:2d749afdc7b0cbd960be98cef07a9de322838d3d6617dcfe5440c3c7c94d2b99 -->
- When a prior stage has already declared an entity's attributes, write the downstream contract against that declaration rather than composing a payload shape in parallel. Parallel shapes diverge silently, and the divergence reads as a design choice rather than an oversight. (learned 2026-09-22) <!-- cid:260915-meaninggate-semantic-gov:contract-design:fb8408370d8c88b17f747c2786b20849f3d764b1ace452254beff59b924b1b8d -->
- Treat a verification claim found in an inherited artifact as unproven until the evidence is reproduced. A claim that something was verified by execution is checkable: look for the installed package, the environment, or the recorded output. Reproducing it either converts it to evidence or exposes it, and here it also surfaced two engine behaviours the claim did not contain. (learned 2026-09-22) <!-- cid:260915-meaninggate-semantic-gov:contract-design:52ca1b5634f19cd86833aa95dc63599d26c926734db144dfea31ab2dc9f7f1d0 -->
- Record a reviewer's verdict before applying any of its findings. The engine fingerprints the artifact when a review starts, so editing first invalidates the baseline and the verdict cannot be recorded; once the verdict is recorded the artifact is frozen, and further findings are quoted at the approval gate for the human rather than applied. Fixing before recording therefore costs a revision cycle, and there is no path that allows both in one pass. (learned 2026-09-22) <!-- cid:260915-meaninggate-semantic-gov:contract-design:757f0584d841d743d8b822e17703645166968bf067f872ca8af1586219364ad1 -->
- Checking a code snippet with compile() only proves it parses. Decorator misuse, bad imports and metaclass conflicts all raise at execution, not at parse time, so exec the snippet into a namespace instead. A claim that blocks compile is weaker than it sounds. (learned 2026-09-22) <!-- cid:260915-meaninggate-semantic-gov:contract-design:70ab6fbbfbdf8b1ec54832ea7e2ad5c22e81cea42d1c1f2e622cc4c984045cf8 -->
- When a repair makes a field mandatory or a policy absolute, re-check every path the system supports, not only the main one. Tightening a contract around the credentialed path can make a documented no-credentials path unrepresentable, and that path is often the first thing a new reader runs. (learned 2026-09-22) <!-- cid:260915-meaninggate-semantic-gov:contract-design:ddaa0fcbb1eb6d271fcb80e21aa15680e2c613651499b4732e37f57e04f89812 -->
- A dependency graph can be too coarse to express an ordering a criterion requires. Before treating topological order as the build order, check each ordering criterion against it: a component with no dependencies can sit inside a unit at depth six, and scheduling by the unit graph then violates the criterion while looking correct. (learned 2026-09-22) <!-- cid:260915-meaninggate-semantic-gov:delivery-planning:c7161da8a6da889a769ca1a83843468aa72af1f2364a3df31597584ca78c3fb7 -->
- When the largest uncertainty cannot be observed until late in the sequence and no reordering reaches it sooner, say so plainly and pull its mitigations forward instead. Claiming a risk-first order that the dependency chain does not permit is worse than admitting the risk resolves late. (learned 2026-09-22) <!-- cid:260915-meaninggate-semantic-gov:delivery-planning:2d8da91bcdbfffb2e8661fe31676f2ee1ece4d900e256435684c14597b8ba435 -->
- Distinguish a risk that is structurally accommodated from one that is mitigated. A designed-in outcome path - a dedicated exit status, a finding reported rather than triaged - protects the project's honesty when the risk lands, not its usefulness. Saying so prevents the accommodation being read as reassurance. (learned 2026-09-22) <!-- cid:260915-meaninggate-semantic-gov:delivery-planning:2d92977fe049eb2c5f49fcaba4b28f8352446d20712c70dbadb3ed8cda878d22 -->
