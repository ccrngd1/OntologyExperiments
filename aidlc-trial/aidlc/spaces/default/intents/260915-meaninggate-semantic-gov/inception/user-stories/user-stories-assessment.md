# User Stories — Assessment

## Decision

**Execute**, but for a different reason than usual, and the difference shapes what the stories
should look like.

## Rationale

The stage's skip conditions are pure refactoring, isolated bug fixes, infrastructure-only changes,
and developer tooling. This is none of those: it is a new build with a user-facing surface and
genuinely intricate domain logic. So the mechanical answer is execute.

But the usual *reason* to write stories barely applies here. Stories earn their place when a
system serves several kinds of people with competing goals, and persona modelling is what
disentangles them. This project has one audience — prospective customers — and one thing they do:
clone the repository and run a command. The persona work will be thin, and pretending otherwise
would produce invented personas with invented goals.

What does apply, strongly, is the other half of what stories are for: cutting a large body of
requirements into independently deliverable, independently testable slices with concrete
acceptance criteria. That is where the value is here, for three reasons.

**The requirements are numerous and uneven in altitude.** Ninety-three identifiers — twelve
groups, sixty-six leaf requirements, fifteen non-functional — ranging from "emit a ground-truth
manifest" to "no code path from manifest production reaches the semantic layer". Something has to
group these into units of work a person can pick up and finish, and stories are that grouping.

**The domain logic is the hard part, and it is invisible in the requirements list.** Six denial-rate
definitions that differ only in their eligibility rules; a conclusion drawn from a record that is
absent; a roll-up across tax identifiers. These are exactly the cases where a requirement reads as
one line and takes real thought to implement correctly. Acceptance criteria in Given/When/Then form
are where that thought gets recorded.

**The inception phase rules require Given/When/Then acceptance criteria and independent
testability.** The requirements carry pass/fail criteria, which is not the same thing: a criterion
says how to check a requirement, while an acceptance criterion says what observable behaviour
counts as done. This stage is where the second form is written.

## Factors considered

| Factor | Finding |
|--------|---------|
| Project type | New build, nine must-have deliverables across four data layers and two agent harnesses |
| User-facing scope | Real but narrow: a command-line runner and a README. No graphical interface (deferred out of scope) |
| Number of personas | Effectively one — prospective customers. A second (the builder) is the same person as the sole stakeholder |
| Complexity signals | High: six differing metric definitions, formal ontology with a validation gate, inference from absence, a self-verifying correctness check |
| Cross-team coordination | None. One operator, no remote, no integration surface |
| Requirement volume | 93 identifiers needing a story-level home |

## Where stories will add the most value

In descending order:

1. **The eligibility rules behind the six metric definitions.** Each definition differs from its
   neighbours by which rows it includes and excludes. Stories with worked Given/When/Then criteria
   are how those differences stop being tribal knowledge — which is, pointedly, this project's own
   thesis applied to itself.
2. **Inference from absence.** Concluding something from a missing authorization request is the
   demo's most distinctive move and the least obvious to implement. It deserves its own story with
   explicit criteria rather than a line in a requirements table.
3. **The self-verification behaviours.** A zero diff, an identical repeated answer, a gate that
   fails on purpose, a distribution reported against a stated expectation. Each is observable
   behaviour, which makes each a story with testable criteria.
4. **The reader's journey.** What someone sees when they run the demo with credentials, without
   credentials, and when a check fails. Three distinct observable outcomes, already designed in the
   concept sketches, none of them yet expressed as something a person experiences.

## Where stories will add least

Persona modelling, and stories for the non-functional requirements. The NFRs are measurable targets
that constrain how stories are satisfied rather than things a user wants; forcing them into "as a
persona, I want 99% coverage" shapes would be dishonest. How they are handled instead is a question
for the plan.
