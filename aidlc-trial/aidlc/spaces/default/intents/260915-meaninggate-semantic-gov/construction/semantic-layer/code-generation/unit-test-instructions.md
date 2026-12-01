# Unit Test Instructions — unit `semantic-layer`

Six test modules plus `_support.py`, implementing **checks 2–80** of
`../infrastructure-design/cicd-pipeline.md`. Check 1 is the standalone script and already
passes.

**Read this first.** Every one of this unit's three components fails **silently**. A test here
is not coverage — it is the only thing standing between a wrong exclusion and a published
number that looks fine. So for every test below, the question to answer before writing it is
*what would make this fail?* If the answer is "nothing", the test is wrong, not the code.

Two failure modes this project has hit repeatedly and must not hit again:

- **A tautology.** Comparing an expression against itself in one process, or against a value
  imported from the thing under test. Check 46 is exactly this risk: it must compare **this
  unit's own literal** names against the generator's constant, never the constant against
  itself.
- **A vacuous scan.** An import-closure walk or AST scan that resolves nothing passes every
  exclusion trivially. Every walk carries a non-vacuity assertion; the `ontology` unit's
  `_support.py` has the pattern and this unit inherits it.

## `tests/semantic_layer/_support.py`

No tests. Provides:

- `SMALL_WORLD_CLAIMS` and a bound, as `ontology`'s does. Definition 1 materialises a graph,
  so an unbounded world is expensive — check 1 measures ~120 seconds at 20,000 claims.
- `parse(path)`, `unit_module_paths()`, `runtime_nodes()` skipping `if TYPE_CHECKING:`,
  `imported_module_names()`, `import_closure()` **with its non-vacuity assertion**, and
  `run_python()` for a fresh interpreter.
- An **independent oracle** helper that evaluates the six definitions through
  `synthetic_data.eligibility` over generated records. It must never read the warehouse or any
  compiled query — that independence is what makes the exact diff mean anything.
- The planted fixtures for checks 11, 30, 48, 50, 55, 60, 62, 66 and 80.
- A builder for an **empty-population** world, for checks 33, 34, 35 and 40.

## `tests/semantic_layer/test_definitions.py` — the registry, checks 41–53

1. `test_the_registry_refuses_a_version_it_does_not_hold` (check 41) — assert both the name
   and the version appear in the refusal.
2. `test_the_registry_serves_a_version_it_holds` (check 42) — **the control for 41.** Without
   it, 41 passes against a registry that refuses everything.
3. `test_the_registry_refuses_more_than_one_graph_sourced_definition` (check 43) — construct
   such a registry; the load-time failure **is** the assertion.
4. `test_the_six_names_equal_the_generators_definition_names` (check 46) — **set equality
   across two units.** Assert additionally that `terms.py` contains the six names as literals
   and does **not** import from `synthetic_data`, because that import would make this test a
   tautology.
5. `test_no_definition_carries_a_bare_code_literal` (check 47) — every code reference resolves
   through a value set.
6. `test_a_definition_with_a_bare_literal_is_detected` (check 48) — **the control for 47.**
7. `test_no_eligibility_predicate_exists_outside_a_definition` (check 49) — AST scan over the
   package.
8. `test_the_predicate_scan_detects_a_planted_python_filter` (check 50) — **the control for
   49.**
9. `test_every_definition_carries_all_seven_descriptive_fields` (check 51).
10. `test_a_descriptor_missing_confusable_neighbours_is_rejected` (check 52) — **the control
    for 51.**
11. `test_the_metric_name_enumeration_has_exactly_seven_members` (check 53) — including
    `DOLLARS_AT_RISK`. A six-member enum is the failure.
12. `test_definitions_five_and_six_declare_each_other_as_sharing_a_denominator` (check 38's
    definition half).

## `tests/semantic_layer/test_compiler.py` — compilation, checks 10–26

13. `test_every_emitted_exclusion_admits_the_null_case` (check 10) — inspect emitted
    predicates.
14. `test_the_null_safety_inspection_detects_a_bare_predicate` (check 11) — **the control for
    10.** This is the highest-severity defect in the unit; the control is what proves the
    inspection works.
15. `test_header_grain_compiles_to_a_distinct_claim_aggregation` (check 12) — and line grain to
    a row aggregation, in the same test since the comparison is the assertion.
16. `test_the_wrong_aggregation_produces_the_wrong_figure` (check 13) — **the control for 12**,
    via the test-only seam. Assert the result no longer matches the oracle.
17. `test_reversals_use_the_type_code_and_duplicates_the_reason_code` (check 14).
18. `test_reading_the_type_code_as_duplicate_drives_the_numerator_to_zero` (check 15) — **the
    control for 14.** The expected value is **0**, already measured.
19. `test_line_denial_never_references_the_claim_status_column` (check 16).
20. `test_the_status_column_inflates_definition_three_from_191_to_403` (check 17) — **the
    control for 16.** Both figures are measured; assert them.
21. `test_every_compiled_query_carries_an_explicit_order_by` (check 19) — unconditionally.
22. `test_a_query_stripped_of_its_order_by_is_detected` (check 20) — **the control for 19.**
23. `test_every_ordering_key_set_is_a_unique_key_of_its_result` (check 21) — the contract's
    most-skipped enforcement. Assert no two result rows are equal on the ordering key.
24. `test_an_ordering_on_a_non_unique_key_is_detected_as_non_total` (check 22) — **the control
    for 21.** Construct a grouped query ordered on a non-unique key.
25. `test_compiling_the_same_request_twice_yields_identical_text` (check 23) — text **and**
    parameter sequence, byte for byte.
26. `test_a_changed_request_produces_different_text` (check 24) — **the control for 23.**
27. `test_no_bound_value_appears_in_the_query_text` (check 25).
28. `test_an_interpolated_value_is_found_by_the_same_search` (check 26) — **the control for
    25.**
29. `test_the_generator_invariant_holds_across_at_least_five_seeds` (check 18) — a
    counterexample **is** the failure. Use seeds the verification script does not use.
30. `test_every_compiled_query_carries_its_population_source` (check 44) — assert the source on
    every compiled query, read from the definition rather than inferred.
31. `test_definition_one_against_the_warehouse_returns_the_wrong_figure` (check 45) — **the
    control for 44**, via the test-only seam. Assert **110/485**, not 125/500. This is the
    silent wrong answer the graph source exists to prevent, and its figures are measured.

## `tests/semantic_layer/test_correctness.py` — the diff, checks 2–9

**This module carries the unit's correctness claim. Write check 3 with the most care of
anything in this unit.**

32. `test_each_definition_matches_the_manifest_exactly` (check 2) — numerator, denominator and
    unrounded value, **no tolerance**, through the metric interface.
33. `test_a_mutated_definition_produces_a_non_zero_diff` (check 3) — **the control for 2, and
    the check that proves the diff is not a tautology.** The mutation must change an
    eligibility **outcome** for at least one row; assert the diff's magnitude is non-zero
    rather than merely that it reported something. Mutate a **copy**; never the shipped
    definition.
34. `test_each_rate_is_within_one_point_of_its_reference` (check 4) — asserted per rate, not in
    aggregate.
35. `test_a_rate_shifted_by_two_points_is_outside_the_band` (check 5) — **the control for 4.**
36. `test_the_six_rates_are_descending_and_the_spread_is_in_band` (check 6) — ordering and
    spread asserted **separately** from the individual values. The spread from unrounded rates
    is 3.29.
37. `test_a_swapped_adjacent_pair_is_detected` (check 7) — **the control for 6.**
38. `test_an_undefined_result_sorts_last_not_as_zero` (check 8).
39. `test_sorting_an_undefined_as_zero_would_place_it_first` (check 9) — **the control for 8.**
    An empty population must not look like the best-performing definition.

## `tests/semantic_layer/test_record.py` — the record, checks 31–40, 78, 79

40. `test_every_record_carries_all_four_provenance_fields` (check 31) — on a **defined and an
    undefined** record.
41. `test_a_record_missing_a_provenance_field_is_rejected` (check 32) — **the control for 31.**
42. `test_an_empty_population_yields_an_explicit_undefined` (check 33) — with a reason, never a
    zero.
43. `test_the_undefined_record_has_no_bare_number_accessor` (check 34) — **the control for
    33.**
44. `test_a_money_result_over_an_empty_population_is_valid_not_malformed` (check 35) — the
    naive invariant rejects it; that is the point.
45. `test_the_non_selected_quantity_group_is_all_null` (check 36).
46. `test_a_record_with_both_groups_populated_is_malformed` (check 37) — **the control for
    36.**
47. `test_definitions_five_and_six_share_a_denominator_on_every_record` (check 38) — assert the
    denominators are equal **and** that each names the other. Equal denominators with an empty
    field is the failure.
48. `test_the_query_returns_integers_and_the_division_happens_in_python` (check 39).
49. `test_dividing_in_the_query_over_an_empty_population_is_non_numeric` (check 40) — **the
    control for 39.** The engine returns infinity or not-a-number rather than raising.
50. `test_an_engine_failure_propagates_with_its_cause` (check 78) — a missing or corrupt
    warehouse.
51. `test_an_engine_failure_is_never_an_undefined_result` (check 79) — **the control for 78.**
    An engine failure rendered as undefined is indistinguishable from the one honest case.

## `tests/semantic_layer/test_boundaries.py` — boundaries, checks 54–68, 80

52. `test_no_governed_parameter_resolves_to_a_bare_str` (check 54) — `typing.get_type_hints`
    over every public governed callable.
53. `test_a_planted_str_parameter_is_detected` (check 55) — **the control for 54.**
54. `test_the_governed_surface_exposes_exactly_two_operations` (check 56).
55. `test_the_registry_reaches_no_query_construction` (check 57) — transitive closure.
56. `test_the_closure_walk_resolves_a_known_present_import` (check 58) — **the control for 57
    and 63**, the import-closure checks only. Checks 59 and 61 are AST scans with their own
    controls.
57. `test_sql_construction_exists_only_in_the_compiler` (check 59).
58. `test_a_planted_sql_construction_is_detected` (check 60) — **the control for 59.**
59. `test_cursor_execute_and_the_driver_exist_only_in_the_executor` (check 61) — a **separate**
    allowlist from check 59.
60. `test_a_planted_execute_call_is_detected` (check 62) — **the control for 61.**
61. `test_no_module_reaches_the_ungoverned_harness` (check 63).
62. `test_the_sql_scan_is_never_applied_to_sparql` (check 64) — run this unit's SQL-construction
    scan over the **ontology unit's** SPARQL modules and assert **zero** hits. Scoping it to
    this unit's own files would be vacuous.
63. `test_no_model_sdk_credential_or_network_import` (check 65).
64. `test_a_planted_boto3_import_is_detected` (check 66) — **the control for 65.**
65. `test_the_metric_path_runs_with_no_credentials` (check 67).
66. `test_the_unit_requires_no_service_or_daemon` (check 68).
67. `test_the_test_seams_appear_in_no_non_test_file` (check 80) — AST scan over `meaninggate/`
    for the override parameter names. A seam reachable from production is a way to compile the
    wrong query.

## `tests/semantic_layer/test_determinism.py` — checks 27–30, 69–77

68. `test_the_record_is_identical_in_a_fresh_interpreter` (check 27) — subprocess; compare every
    field. The in-process comparison alone is a tautology.
69. `test_a_different_seed_yields_a_different_record` (check 28) — **the control for 27.**
70. `test_no_clock_uuid_or_builtin_hash_on_any_path` (check 29).
71. `test_the_clock_scan_detects_a_planted_call` (check 30) — **the control for 29.**
72. `test_quoted_policy_text_traces_to_a_generated_document` (check 69).
73. `test_a_fabricated_span_is_detected_as_absent` (check 70) — **the control for 69.**
74. `test_no_module_opens_a_file_for_writing` (check 71) — **heuristic**, literal modes only,
    and say so in the docstring.
75. `test_progress_appears_at_each_definition_boundary` (check 72).
76. `test_nothing_is_printed_when_progress_is_disabled` (check 73) — **the control for 72.**
77. `test_every_progress_message_is_ascii_within_eighty_columns` (check 74).
78. `test_no_test_depends_on_another_worlds_state` (check 75).
79. `test_the_determinism_check_uses_a_subprocess_not_a_reimport` (check 76).
80. `test_the_six_definition_path_is_measured_and_reported` (check 77) — **heuristic**: this
    unit does not own the bound, so assert a figure was produced, not that it met a target.
    Record the figure for the runner unit.

## Counting

**80 test functions** across six modules, covering checks 2–80. Several checks map to one test
where the comparison **is** the assertion (checks 12 and 19 each cover two properties in one
function); several tests cover one check each. The count to hold to is **checks covered**, not
tests written: every check from 2 to 80 must appear above exactly once.

Verify that before declaring the stage done — derive the covered set from this file and diff it
against 2–80 rather than reading down the list.
