# Unit Test Instructions — unit `ontology`

Six test modules plus `_support.py`, implementing 47 of the 48 checks in
`../infrastructure-design/cicd-pipeline.md` — check 1 is a script, already passing.

**Every instruction names the check it implements.** Where a check needs more than one
test function, they are listed separately, because a single test asserting several
properties reports one failure for whatever broke first.

---

## `tests/ontology/_support.py`

Shared AST and import-graph helpers, reusing the pattern `U3` established in
`tests/synthetic_data/_u4_support.py` — including its `if TYPE_CHECKING:` skip, which is
needed again here because `__init__.py` uses the same lazy surface.

**It must also ship the fixture builders** for the five deliberately-broken shapes files
(malformed Turtle, invalid SHACL, invalid `sh:select`, a blank-node shape, and a planted
`except Exception` module). Three of those exist solely to make a check able to fail.

---

## `tests/ontology/test_determinism.py`

1. **`test_materialising_one_world_twice_yields_identical_triples`** (check 2, `NFR1.1`) —
   materialise seed 42 twice, compare sorted triple sets.
2. **`test_a_different_seed_yields_a_different_graph`** (check 3) — **NEGATIVE CONTROL
   for 1.** Without it, test 1 passes against a materialiser that ignores its input and
   returns a constant graph.
3. **`test_minted_iris_are_identical_across_a_fresh_interpreter`** (check 4, `NFR2.2`) —
   subprocess comparison. In-process only would pass against a materialiser seeded from
   `hash()`, because a fresh process is where that breaks.
4. **`test_no_clock_uuid_or_builtin_hash_on_any_path`** (check 5, `NFR1.2`) — AST scan for
   `hash(`, `uuid`, `datetime.now`, `date.today`, `time.time`, `time.monotonic`.
5. **`test_the_clock_scan_detects_a_planted_call`** (check 6) — **NEGATIVE CONTROL for 4.**
   Scan a fixture containing `datetime.now()` and assert it is flagged. Without it, test 4
   passes against a scanner that finds nothing ever.
6. **`test_importing_every_module_mutates_no_global_random_state`** (check 7, `NFR13.1`) —
   in a **subprocess**: snapshot `random.getstate()`, import every module, snapshot again.

---

## `tests/ontology/test_boundaries.py`

7. **`test_the_gate_closure_excludes_the_traversal`** (check 8, `BR2.8`, `US3.3`) —
   transitive AST import walk rooted at `gate.py`; assert no `traversal`, U5 or U7 module.
8. **`test_the_import_walk_sees_a_known_present_import`** (check 9) — **NEGATIVE CONTROL
   for 7 and 9.** Assert the closure contains `model.py`. A walk that resolves nothing
   passes vacuously, which is how a boundary assertion becomes decoration — `U3` hit
   exactly this.
9. **`test_no_module_reaches_the_column_register`** (check 10, `NFR4.4`) — the same walk
   rooted at **every** module in the unit.
10. **`test_importing_the_package_loads_no_submodule`** (check 11, `D5`) — fresh
    subprocess: `import meaninggate.ontology`, then assert no `meaninggate.ontology.gate`
    or `.traversal` in `sys.modules`. This is the check that keeps the lazy surface honest;
    an eager `__init__.py` is what broke the equivalent property in `U3`.

---

## `tests/ontology/test_model.py`

11. **`test_the_disjointness_axiom_is_present_and_mutual`** (check 12, `BR1.1`) — both
    classes carry `owl:disjointWith` naming the other.
12. **`test_all_four_model_parts_load`** (check 13, `AC7.2.1`) — the nine classes, the
    reason-code taxonomy, the disjointness axiom, and the procedure-code-to-group
    mappings. A **separate function** from 11 because "the axiom exists" and "the model
    loads" are different failures.
13. **`test_the_reason_code_taxonomy_carries_semantic_role_as_data`** (`BR1.6`) — assert
    CARC 197's term resolves to an authorization defect through its `semantic_role`, and
    that CARC 45 does not. This is what makes `FR6.1`'s traversal possible at all: a
    frozenset cannot be traversed.

---

## `tests/ontology/test_gate.py`

14. **`test_every_shape_is_a_named_node_shape`** (check 14, `NFR16.1`) — parse
    `shapes.ttl`; assert every `sh:NodeShape` subject is a `URIRef`, never a `BNode`.
15. **`test_a_blank_node_shape_is_detected_as_such`** (check 15) — **NEGATIVE CONTROL for
    14 and 16.** Validate against a fixture using inline `sh:property` and assert the
    reported `sh:sourceShape` **is** a blank node. This asserts the very property the
    design forbids, which is the only way to prove the check for it can fail.
16. **`test_no_shape_uses_a_top_level_sh_property`** (check 16, `D3`).
17–19. **`test_<shape>_is_rejected_and_named`** — **three separate functions** (checks
    17–19, `AC3.3.1`–`AC3.3.3`): denied line without reason code; patient responsibility
    typed as a denial; service date outside coverage span. Each against a world carrying
    **only** that violation. One combined fixture would pass even if two were never
    detected.
20. **`test_clean_data_is_accepted`** (check 20, `AC3.3.4`) — **THE NEGATIVE CONTROL THAT
    MATTERS MOST.** Three of the six defence layers would have passed the inverted
    `sh:not` formulation that flagged 2,000 of 2,000 clean claims; only this one failed
    it. Assert conformant with zero results.
21. **`test_each_reported_focus_node_matches_the_injectors_record`** (check 21, `BR3.3`) —
    compare against `U3`'s `InjectedViolation.subject_identifier`, **never** the gate's own
    view. Using the gate to certify its own fixture is the circularity `BR3.3` forbids.
22. **`test_exactly_one_violation_per_dirty_world`** (check 22, `BR3.2`).
23. **`test_the_disjointness_shape_detects_a_doubly_typed_instance`** (check 23,
    `AC7.2.2`).
24. **`test_owlrl_does_not_detect_the_disjointness_violation`** (check 24) — **NEGATIVE
    CONTROL for 23, over a negative result.** Run `owlrl`'s OWL RL closure and assert
    **zero** `rdf:type owl:Nothing` on the instance. This proves the SHACL shape is doing
    the work rather than riding on reasoning that happens to be enabled — and it means a
    later "simplification" that deleted the shape and switched on `inference='owlrl'`
    would fail rather than silently pass.
25. **`test_three_violation_shape_names_and_four_named_shapes`** (check 25, `BR2.11`) —
    assert both counts. The fourth shape is a gate capability, not a `VC-4` member.
26. **`test_shape_names_match_the_injectors_vocabulary`** (check 26, `BR2.6`) — set
    equality against `U3`'s `ViolationShape` values.
27. **`test_an_unparseable_shapes_file_yields_a_validation_error`** (check 27, `AC3.3.5`) —
    **self-proving**, not controlled by 20: control 20 runs clean data against a *valid*
    shapes file and so cannot detect a gate that returns `Conformant` on a malformed one.
    This test injects a specific broken fixture and asserts a specific outcome.
28. **`test_invalid_shacl_yields_a_validation_error`** (check 28) — `sh:minCount
    "not-an-integer"`. A **separate** function: `BadSyntax` and `ConstraintLoadError` come
    from two different libraries and a handler naming one leaves the other to crash.
29. **`test_an_invalid_sh_select_body_yields_a_validation_error_naming_the_shape`**
    (check 29, `D2`) — raises `pyparsing.exceptions.ParseException`; assert the outcome is
    `ValidationError` **and** that `error_cause` names the offending shape, which is what
    the load-time pre-parse buys.
30. **`test_no_broad_except_wraps_the_validation_call`** (check 30, `BR2.3`) — AST scan.
31. **`test_the_broad_except_scan_detects_a_planted_handler`** (check 31) — **NEGATIVE
    CONTROL for 30.**
32. **`test_the_three_outcomes_are_distinguishable_without_isinstance`** (check 32, `C10`)
    — branch on `outcome_kind` only.
33. **`test_a_validation_error_is_never_conformant_and_never_zero_exit`** (check 33,
    `BR2.4`).
34. **`test_every_gate_fixture_uses_a_small_world`** (check 44, `NFR9.2`) — assert each
    gate test passes an explicit `claim_count` below a stated ceiling. Measured: ~148 s at
    the default 20,000-claim world, which four gate runs would make unusable.

---

## `tests/ontology/test_traversal.py`

35. **`test_line_to_reason_code_to_governing_policy_traverses`** (check 34, `AC7.3.1`).
36. **`test_the_absence_is_returned_as_a_finding`** (check 35, `AC7.3.2`) — assert an
    `AbsenceFinding`, never `None`, never an empty collection. An empty result is
    indistinguishable from "not looked for".
37. **`test_a_complete_cohort_yields_no_finding`** (check 36) — **NEGATIVE CONTROL for
    36.** All members present; assert no finding is fabricated. Without it, test 36 passes
    against a traversal that always reports an absence.
38. **`test_the_root_cause_names_the_missing_notification`** (check 37, `AC7.3.3`) — assert
    `accountable_party` and that `conclusion` names the notification requirement.
    Attributing the cause to provider behaviour would be plausible and **wrong** — the
    exact error class the governed path exists to avoid.
39. **`test_edge_sequences_are_identical_across_runs_and_a_fresh_interpreter`** (check 38,
    `NFR2.1`, `VC-2`) — in-process repeat **and** subprocess.
40. **`test_every_graph_path_carries_its_identifier_endpoints_and_ordered_edges`**
    (check 39, `NFR4.1`).
41. **`test_every_absence_finding_carries_a_resolvable_graph_path`** (check 40, `NFR4.2`) —
    assert the field **and** resolve it. Without the path, "nothing is there" is an
    unfalsifiable claim.
42. **`test_every_policy_citation_has_four_fields_and_a_span_in_the_document`** (check 41,
    `NFR4.3`).
43. **`test_a_citation_whose_span_is_absent_is_rejected`** (check 42) — **NEGATIVE CONTROL
    for 42.**
44. **`test_a_missing_start_node_raises_rather_than_returning_empty`** (`BR3.9`) — a
    traversal that returned an empty path on a missing node would make `BR3.2`'s
    meaningful absence indistinguishable from a lookup bug.

---

## `tests/ontology/test_confidentiality.py`

45. **`test_no_graph_store_client_is_importable`** (check 43, `NFR9.1`) — AST scan plus a
    `requirements.txt` assertion.
46. **`test_no_url_literal_reaches_graph_parse`** (check 45, `NFR12.2`) — **heuristic**, and
    `cicd-pipeline` A6 says so: a plain AST scan catches a literal, not a variable. Assert
    additionally that the shapes load goes through `importlib.resources`. `rdflib` *will*
    resolve a URL if handed one.
47. **`test_no_module_opens_a_file_for_writing`** (check 46, `NFR12.3`) — **heuristic**,
    literal modes and `serialize(destination=…)` only.
48. **`test_quoted_policy_text_traces_to_a_generated_document`** (check 47, `NFR12.4`).
49. **`test_no_sdk_credential_or_network_import`** (check 48, `NFR13.2`) — `boto3`,
    `botocore`, `socket`, `urllib`, `requests`, `http`.

---

## What these instructions must never do

| Never | Why |
|---|---|
| Assert the gate found "some violation" | It must name the shape and match the injector's record; otherwise a gate detecting the wrong defect passes |
| Combine the three shapes into one dirty fixture | Passes even if two are never detected |
| Use the gate to certify its own fixture | `BR3.3`'s circularity |
| Wrap the validation call in a broad `except`, even re-raising | Check 30's scan cannot distinguish re-raise from swallow |
| Validate the full 20,000-claim world | ~148 s × four runs; `NFR9.2` |
| Rename a warehouse column to satisfy a check | `BR4.4` — the check would be wrong, the table right |
| Require model access, credentials or network | This unit needs none |
| Gate on line coverage | Settled by the human 2026-09-24 |
| Assert the fourth exception mode is caught | It raises a bare `Exception`; naming it needs the broad `except` `BR2.3` forbids |

## Coverage

Line coverage is **reported, never gated**. `VC-1`–`VC-7` are the bar. No instruction
above was chosen to move a percentage.
