**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Iteration:** 2

### Scope and method

I verified the four iteration-1 findings against the working-tree changes on top of HEAD `62092ce`. All execution ran in `/tmp/rv-ont2/` (a `cp -r` of `meaninggate/`, `tests/`, `pyproject.toml`, and `requirements.txt`), using the workspace `.venv/bin/python`, `PYTHONDONTWRITEBYTECODE=1`, `RUFF_NO_CACHE=true`, and `-p no:cacheprovider`. I modified no workspace file other than this review.

**Mutation probes:**

- **R-1, cohort-filter removal**: Removed the `if (request, model.REQUEST_FOR_COHORT, cohort) in self._graph` guard from the `submitted` set. `test_a_request_for_another_cohort_does_not_answer_this_one` failed with `AssertionError: HS0007's request for NC0001 was counted as answering NC0000`. Mutation killed.
- **R-1, unknown-cohort raise removal**: Removed the `if (cohort, None, None) not in self._graph` guard. `test_an_unknown_cohort_is_refused_rather_than_blamed_on_a_health_system` failed with `Failed: DID NOT RAISE TraversalError`. Mutation killed.
- **R-2, span reverted to `body[:160]`**: Replaced `span = _section_span(body, labelled, section)` with `span = body[:160]`. All 22 traversal tests **passed**. Mutation survived — see R-5 below.
- **R-3, IRI check removed, reverted to string interpolation**: Replaced the `startswith(IRI_BASE)` guard and `initBindings` call with `template % {"start": ...}`. Three parametrised cases of `test_a_start_node_this_unit_did_not_mint_is_refused` failed. Mutation killed.

**Cross-unit impact**: `requestForCohort` is a new materialised edge consumed only by `traversal.py`'s `conclude_from_absence`. External consumers (`verification/`, `runner/`) call `AbsenceQuery` and receive `AbsenceFinding`; neither reads the raw edge. `tests/verification/` ran 122 passed, 1 skipped. No downstream breakage.

**Harness digest re-pin**: `test_canonical_and_ungoverned_prompts_are_unchanged` passed. The comment at line 399 in `test_governed_surface.py` records that the old digest `08b2ce29...a97cf` was reproduced against the previous `traversal.py`, and the two prompts differ in exactly one line (`citation:UMP0000:1.0` → `citation:UMP0000:2.1`). The re-pin claim is accurate.

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-1 | Major | meaninggate/ontology/traversal.py (`conclude_from_absence`) | The absence query ignored its cohort: every cohort returned the same graph-wide answer. | Fixed: `materialise.py` now emits `requestForCohort` edges; `conclude_from_absence` filters the `submitted` set to requests linking to the queried cohort and raises `TraversalError` for an unknown cohort. Both mutations killed. | Resolved |
| R-2 | Major | meaninggate/ontology/traversal.py (`resolve_policy_citation`) | The citation's section and span were chosen independently; every caller cited section `1.0` while the span announced itself as `Section 2.1`. | Fixed: section is now derived from the first labelled section in the body; span is extracted from that section's own text via `_section_span`; unknown section, no sections, and empty body all raise `TraversalError`. Harness digest correctly re-pinned. | Resolved |
| R-3 | Minor | meaninggate/ontology/traversal.py:180 (`resolve_path`) | Start node was interpolated into SPARQL text rather than bound. | Fixed: `startswith(IRI_BASE)` guard added; start node passed via `initBindings`. Mutation killed. | Resolved |
| R-4 | Minor | meaninggate/ontology/gate.py:174 (`validate` docstring) | Docstring said "The single `try` in this module" after the module grew three. | Fixed: docstring now reads "The single `try` on the validation path". | Resolved |
| R-5 | Minor | tests/ontology/test_traversal.py:537 (`test_a_citation_quotes_the_section_it_names`) | The R-2 span mutation (`body[:160]` with correct section detection) survives all tests. The test fixture (UMP0000) has one body section that starts at position 0, so `body[:160]` and `_section_span(body, labelled, "2.1")` return equivalent text, and `startswith("Section 2.1:")` passes for both. The span-section coupling is not independently verified by a test that requests a non-first section or a body where the first section does not start at offset 0. The delivered code is correct; the gap is in test coverage. | Add a test case that calls `resolve_policy_citation` with a non-first `section_identifier` and asserts the returned span belongs to that section's text, not to the beginning of the document body. | New |

### Validation tool results

| Tool | Result | Interpretation |
|---|---|---|
| `pytest tests/ontology` (73 tests) | PASS: 73 passed in 36.79 s | All four fixed paths clean; 8 new tests from the iteration. |
| `pytest tests/harnesses/test_governed_surface.py::test_canonical_and_ungoverned_prompts_are_unchanged` | PASS | Digest re-pin confirmed: citation id changed from 1.0 to 2.1 exactly. |
| `pytest tests/verification/` (122 passed, 1 skipped) | PASS | No downstream breakage from the new `requestForCohort` edge. |
| R-1 cohort-filter mutation | KILLED | `test_a_request_for_another_cohort_does_not_answer_this_one` fails. |
| R-1 unknown-cohort raise mutation | KILLED | `test_an_unknown_cohort_is_refused_rather_than_blamed_on_a_health_system` fails. |
| R-2 body[:160] span mutation | SURVIVED | All 22 traversal tests pass. New Minor R-5. |
| R-3 interpolation mutation | KILLED | Three parametrised cases of `test_a_start_node_this_unit_did_not_mint_is_refused` fail. |

### Summary

Both Major findings are substantively fixed and mutations are killed. R-5 records a surviving Minor mutation against R-2's span test: the code is correct, but the test fixture cannot distinguish `_section_span` from `body[:160]` because UMP0000's body has exactly one section starting at position 0. The unit is READY to advance.
