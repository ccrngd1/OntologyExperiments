"""The negative-control register (`SD6`, `BR10`). Not collected.

Every member of an enumerated universe has exactly one entry here: a gate names the
cheapest test that proves it can fail; anything else is `not_a_gate`, with its
reason. The universe is enumerated mechanically by the test module, never typed in:

1. every `CheckIdentifier` row that can carry `FAIL`;
2. every exception class under `meaninggate/**`, the reference excepted;
3. every top-level `test_*` in `tests/verification/test_*.py` that no OTHER entry
   names as its control;
4. check 61, by exact node ID.

A control is RUNNABLE unless it is a member of `SUITE_SPAWNING_NODE_IDS`: a test that
starts a child containing the register runner would recurse. A non-runnable control
is passed to the register child AND deselected, so the child still proves it is
collected (an uncollectable ID exits 4) without running it.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path

from tests.verification._children import pytest_argv

REPO_ROOT = Path(__file__).resolve().parents[2]

CHECK_61 = (
    "tests/harnesses/test_determinism.py::"
    "test_default_selection_needs_no_credentials_or_network"
)
REGISTER_CHILD = (
    "tests/verification/test_negative_control_register.py::"
    "test_every_registered_control_passes_in_one_child"
)
REVERSE_ORDER_CHILD = (
    "tests/verification/test_independence.py::test_unit_tests_pass_in_reverse_order"
)
#: The exact node IDs whose tests start a child that contains the register runner.
SUITE_SPAWNING_NODE_IDS: frozenset[str] = frozenset(
    {CHECK_61, REGISTER_CHILD, REVERSE_ORDER_CHILD}
)


class RegisterRefused(Exception):
    """The register itself is malformed. Refused before any child starts."""


@dataclass(frozen=True, slots=True)
class NegativeControlRegisterEntry:
    register_entry_identifier: str
    subject_kind: str  # verification_row | exception_class | suite_assertion
    subject: str
    gate_name: str
    criterion_reference: str
    negative_control_test_identifier: str | None
    classification: str  # gate | not_a_gate
    not_a_gate_reason: str | None = None


V = "tests/verification/"


def _row(subject: str, criterion: str, control: str) -> NegativeControlRegisterEntry:
    return NegativeControlRegisterEntry(
        f"row:{subject}",
        "verification_row",
        subject,
        subject,
        criterion,
        control,
        "gate",
    )


def _exception(
    qualified: str, criterion: str, control: str
) -> NegativeControlRegisterEntry:
    name = qualified.rsplit(".", 1)[1]
    return NegativeControlRegisterEntry(
        f"exception:{qualified}",
        "exception_class",
        qualified,
        name,
        criterion,
        control,
        "gate",
    )


def _not_a_gate(qualified: str, reason: str) -> NegativeControlRegisterEntry:
    name = qualified.rsplit(".", 1)[1]
    return NegativeControlRegisterEntry(
        f"exception:{qualified}",
        "exception_class",
        qualified,
        name,
        "none",
        None,
        "not_a_gate",
        reason,
    )


def _suite(module: str, test: str, criterion: str, control: str | None = None):
    subject = f"{V}{module}::{test}"
    return NegativeControlRegisterEntry(
        f"suite:{module}::{test}",
        "suite_assertion",
        subject,
        test,
        criterion,
        control or subject,
        "gate",
    )


V33 = f"{V}test_correctness.py::test_answer_fields_are_compared_exactly_both_ways"
V35 = f"{V}test_correctness.py::test_correctness_rows_fail_through_a_mutated_executor"
V36 = f"{V}test_correctness.py::test_a_manifest_read_failure_is_fatal_and_never_a_row"
V47 = f"{V}test_gate.py::test_each_gate_row_can_fail_with_a_stub_gate"
REGISTER_TESTS = f"{V}test_negative_control_register.py"
FOUNDATIONS = "tests/foundations/"
HARNESSES = "tests/harnesses/"
RUNNER = "tests/runner/"
SEMANTIC = "tests/semantic_layer/"
SYNTHETIC = "tests/synthetic_data/"
REFUSAL = "tests/refusal_evaluation/"

ROW_ENTRIES: tuple[NegativeControlRegisterEntry, ...] = (
    _row(
        "governed_answer_matches_ground_truth_manifest",
        "AC3.1.1",
        f"{V33}[integer_differs]",
    ),
    _row("governed_claim_path_matches_ground_truth_manifest", "AC3.1.3", V35),
    _row(
        "governed_claim_set_reproducible_across_runs",
        "AC3.2.2",
        f"{V}test_identity.py::test_signature_is_a_provenance_multiset",
    ),
    _row(
        "governed_claim_path_reproducible_across_evaluations",
        "AC3.2.4",
        f"{V}test_identity.py::test_three_evaluations_are_three_executions",
    ),
    _row(
        "governed_claims_carry_four_part_provenance",
        "VC-6",
        f"{V}test_identity.py::test_every_claim_carries_four_part_provenance",
    ),
    _row("validation_gate_could_not_run", "AC3.3.5", f"{V47}[validation_error]"),
    _row(
        "validation_gate_rejects_each_seeded_violation",
        "AC3.3.1",
        f"{V47}[always_conformant]",
    ),
    _row("validation_gate_accepts_clean_data", "AC3.3.4", f"{V47}[rejects_clean]"),
    _row("six_definitions_match_ground_truth_manifest_exactly", "VC-1", V35),
    _row(
        "six_definitions_keep_reference_shape",
        "VC-3",
        f"{V}test_shape.py::test_each_rate_is_within_one_point_exactly",
    ),
    _row(
        "ungoverned_run_record_well_formed_and_complete",
        "C6",
        f"{V}test_records.py::test_line_ownership_and_completion_on_the_e41_shape",
    ),
    _row(
        "refusal_evaluation_results_well_formed",
        "C14",
        f"{V}test_results.py::test_results_file_is_traced_to_its_scoring_run",
    ),
)

_MC = f"{FOUNDATIONS}test_model_client.py::"
_RR = f"{FOUNDATIONS}test_run_record.py::"
EXCEPTION_ENTRIES: tuple[NegativeControlRegisterEntry, ...] = (
    _exception(
        "meaninggate.foundations.model_client.MissingProviderRequestIdentifier",
        "OC-1",
        f"{_MC}test_a_response_without_a_provider_request_identifier_is_an_error",
    ),
    _exception(
        "meaninggate.foundations.model_client.ModelAccessDenied",
        "team Code Style (model access fails closed)",
        f"{_MC}test_a_fatal_first_failure_carries_zero_retries",
    ),
    _exception(
        "meaninggate.foundations.model_client.ModelNotEnabled",
        "team Code Style (model access fails closed)",
        f"{_MC}test_fatal_classes_do_not_retry",
    ),
    _exception(
        # Loop-back 1 step 50. Its control proves the class fails fast and that its
        # advice is its own, which is the whole point of splitting it out of `other`.
        "meaninggate.foundations.model_client.ModelRequestRejected",
        "team Code Style (model access fails informatively)",
        f"{_MC}test_a_rejected_request_is_its_own_fatal_class_with_its_own_advice",
    ),
    _exception(
        "meaninggate.foundations.model_client.ModelThrottled",
        "FR8.5",
        f"{_MC}test_the_raised_exception_carries_its_retries_with_its_type_unchanged",
    ),
    _exception(
        "meaninggate.foundations.model_client.ModelTimeout",
        "FR8.5",
        f"{_MC}test_the_raised_exception_carries_its_retries_with_its_type_unchanged",
    ),
    _exception(
        "meaninggate.foundations.run_record.DuplicateProviderRequestIdentifier",
        "OC-1",
        f"{_RR}test_duplicate_provider_request_identifier_is_refused",
    ),
    _exception(
        "meaninggate.foundations.run_record.RunRecordError",
        "C6",
        f"{_RR}test_model_free_writes_no_record_at_all",
    ),
    _exception(
        "meaninggate.foundations.run_record.RunRecordMalformed",
        "C6",
        f"{_RR}test_read_fails_on_an_unparseable_line",
    ),
    _exception(
        "meaninggate.foundations.run_record.RunRecordNotFound",
        "C6",
        f"{_RR}test_read_fails_when_the_file_is_absent",
    ),
    _exception(
        "meaninggate.foundations.run_record.RunRecordVersionMismatch",
        "C6",
        f"{_RR}test_read_fails_on_a_schema_version_mismatch",
    ),
    _exception(
        "meaninggate.harnesses.governed.GovernedAnswerRejected",
        "VC-6",
        f"{HARNESSES}test_validation.py::test_v1_fails_a_figure_not_presented_by_its_tool",
    ),
    _exception(
        "meaninggate.harnesses.governed.GovernedRunFailed",
        "FR8.5",
        f"{HARNESSES}test_governed_surface.py::test_run_failed_carries_its_error_class",
    ),
    _exception(
        "meaninggate.harnesses.governed.GovernedTurnCeilingExhausted",
        "FR8.5",
        f"{HARNESSES}test_determinism.py::test_each_failure_path_appends_one_error_iteration",
    ),
    _exception(
        "meaninggate.harnesses.governed_terms.GovernedTermUnavailable",
        "AC3.5.3",
        f"{REGISTER_TESTS}::test_an_unbound_governed_term_is_refused_by_name",
    ),
    _exception(
        "meaninggate.harnesses.presentation.PresentationError",
        "team Code Style (never a zero)",
        f"{REGISTER_TESTS}::test_a_rate_over_an_empty_population_has_no_presented_figure",
    ),
    _exception(
        "meaninggate.harnesses.transport.ProviderCallFailed",
        "team Code Style (model access fails informatively)",
        f"{HARNESSES}test_transport.py::test_every_provider_failure_is_translated",
    ),
    _exception(
        "meaninggate.harnesses.ungoverned.UnconfinedConnectionRefused",
        "AC9.2.2",
        f"{HARNESSES}test_confinement_probe.py::"
        "test_probe_failure_records_nothing_and_calls_no_model",
    ),
    _exception(
        "meaninggate.harnesses.ungoverned.UngovernedRunAbandoned",
        "FR8.5",
        f"{HARNESSES}test_measurement.py::test_a_fatal_failure_abandons_the_run",
    ),
    _exception(
        "meaninggate.harnesses.ungoverned.UngovernedSurfaceInvalid",
        "AC9.2.1",
        f"{HARNESSES}test_ungoverned_surface.py::test_ungoverned_surface_is_exactly_two_tools",
    ),
    _exception(
        "meaninggate.ontology.materialise.MaterialisationError",
        "VC-4",
        f"{REGISTER_TESTS}::"
        "test_an_internally_inconsistent_world_is_refused_by_materialisation",
    ),
    _exception(
        "meaninggate.ontology.traversal.TraversalError",
        "FR6.2",
        "tests/ontology/test_traversal.py::"
        "test_an_absence_query_with_no_expectation_in_the_graph_raises",
    ),
    _exception(
        "meaninggate.refusal_evaluation.evaluation_set.EvaluationSetInvalid",
        "AC3.5.1",
        f"{REFUSAL}test_evaluation_set.py::"
        "test_each_set_rule_fails_on_its_own_violation[44 entries]",
    ),
    _exception(
        "meaninggate.refusal_evaluation.results.ResultsFileRefused",
        "C14",
        f"{REFUSAL}test_results.py::test_no_json_float_is_written",
    ),
    _exception(
        "meaninggate.refusal_evaluation.scoring.ScoringRefused",
        "C14",
        f"{REFUSAL}test_scoring.py::test_a_mismatched_seed_refuses_before_any_call",
    ),
    # Unit runner's four (runner `SD1` step 28, `R95`): each control is a cheap,
    # in-process check in `tests/runner/` whose module names the class; none sits
    # behind `R70`'s default-world fixture and none spawns the suite.
    _exception(
        "meaninggate.runner.command_line.ArgumentsRefused",
        "BR1.9",
        f"{RUNNER}test_command_line.py::test_the_parser_raises_and_prints_nothing",
    ),
    _exception(
        "meaninggate.runner.refusals.StartRefused",
        "SD4",
        f"{RUNNER}test_preflight.py::test_the_refusal_catalogue_is_closed_at_nine_kinds",
    ),
    _exception(
        "meaninggate.runner.stops.GateStopped",
        "BR2.9",
        f"{RUNNER}test_failure_paths.py::"
        "test_a_typed_stage_error_stops_the_run[GateStopped]",
    ),
    _exception(
        "meaninggate.runner.verification_stage.VerificationReportRefused",
        "BR8.4",
        f"{RUNNER}test_exit_register.py::"
        "test_report_shape_and_class_sum_refusals_and_the_failed_count_drift_guard",
    ),
    _exception(
        "meaninggate.semantic_layer.executor.ExecutionError",
        "BR3.8 (semantic layer)",
        f"{SEMANTIC}test_record.py::test_an_engine_failure_propagates_with_its_cause",
    ),
    _exception(
        "meaninggate.semantic_layer.registry.DefinitionNotFound",
        "FR3.1",
        f"{SEMANTIC}test_definitions.py::test_the_registry_refuses_a_version_it_does_not_hold",
    ),
    _exception(
        "meaninggate.semantic_layer.registry.DefinitionSetInvalid",
        "FR3.1",
        f"{SEMANTIC}test_definitions.py::"
        "test_the_registry_refuses_more_than_one_graph_sourced_definition",
    ),
    _exception(
        "meaninggate.semantic_layer.result.MalformedResult",
        "C11",
        f"{SEMANTIC}test_record.py::"
        "test_a_ratio_whose_value_disagrees_with_its_integers_is_malformed",
    ),
    _exception(
        "meaninggate.synthetic_data.generator.DegenerateWorldError",
        "AC5.1.1",
        f"{SYNTHETIC}test_world.py::test_degenerate_parameters_fail_the_run",
    ),
    _exception(
        "meaninggate.synthetic_data.manifest.ManifestIncomplete",
        "C4",
        f"{SYNTHETIC}test_manifest.py::test_a_manifest_missing_a_definition_fails_loudly",
    ),
    _exception(
        "meaninggate.synthetic_data.manifest.ManifestInconsistent",
        "C4",
        f"{V36}[ManifestInconsistent]",
    ),
    _exception(
        "meaninggate.synthetic_data.manifest.ManifestMalformed",
        "C4",
        f"{V36}[ManifestMalformed]",
    ),
    _exception(
        "meaninggate.synthetic_data.manifest.ManifestNotFound",
        "C4",
        f"{V36}[ManifestNotFound]",
    ),
    _exception(
        "meaninggate.synthetic_data.manifest.ManifestVersionMismatch",
        "C4",
        f"{V36}[ManifestVersionMismatch]",
    ),
    _exception(
        "meaninggate.synthetic_data.violations.ViolationInjectionError",
        "C5",
        f"{SYNTHETIC}test_violations.py::test_an_unknown_shape_is_refused",
    ),
    _exception(
        "meaninggate.synthetic_data.warehouse.WarehouseError",
        "LC-2",
        f"{SYNTHETIC}test_confinement.py::test_a_missing_warehouse_fails_informatively",
    ),
    _exception(
        "meaninggate.verification.evaluation_results.EvaluationResultsMalformed",
        "C14",
        f"{V}test_results.py::test_results_reader_refuses_each_structural_defect",
    ),
    _exception(
        "meaninggate.verification.report.CheckResultRefused",
        "C15",
        f"{V}test_report.py::test_malformed_rows_are_refused_at_construction[no_details]",
    ),
    _not_a_gate(
        "meaninggate.harnesses.governed.GovernedHarnessError",
        "an abstract base, never raised directly",
    ),
    _not_a_gate(
        "meaninggate.harnesses.ungoverned.UngovernedHarnessError",
        "an abstract base, never raised directly",
    ),
    _not_a_gate(
        "meaninggate.semantic_layer.registry.RegistryError",
        "an abstract base, never raised directly",
    ),
    _not_a_gate(
        "meaninggate.synthetic_data.manifest.ManifestError",
        "raised directly only for accumulator misuse: a programmer-error guard",
    ),
    _not_a_gate(
        "meaninggate.harnesses.governed.GovernedHarnessMisconfigured",
        "a misconfiguration guard: a registry holding one metric at two versions",
    ),
    _not_a_gate(
        "meaninggate.harnesses.transport.ToolSpecificationError",
        "a programmer-error guard: this unit's own tool specifications are malformed",
    ),
    _not_a_gate(
        "meaninggate.semantic_layer.compiler.CompilationError",
        "a programmer-error guard: a request and a definition that disagree",
    ),
    _not_a_gate(
        "meaninggate.semantic_layer.predicates.PredicateError",
        "a programmer-error guard: unreachable, refused at predicate construction",
    ),
    _not_a_gate(
        "meaninggate.synthetic_data.warehouse.WarehouseSchemaDrift",
        "a programmer-error guard: the DDL and the column register disagree in source",
    ),
)

_P = "test_reference_pin.py"
_S = "test_structure.py"
_M = "test_manifest_identity.py"
_C = "test_correctness.py"
_I = "test_identity.py"
_D = "test_distribution.py"
_R = "test_report.py"
_N = "test_negative_control_register.py"
_O = "test_independence.py"
SUITE_ENTRIES: tuple[NegativeControlRegisterEntry, ...] = (
    _suite(
        _P,
        "test_reference_stdout_digest_equals_the_pin",
        "AC9.5.2",
        f"{V}{_P}::test_a_perturbed_copy_changes_the_digest",
    ),
    _suite(
        _P,
        "test_exactly_one_reference_path_exists",
        "NFR9.5",
        f"{V}{_P}::test_exactly_one_reference_path_exists[both_present]",
    ),
    _suite(_P, "test_pinned_constants_are_proved_from_stdout", "AC9.5.5"),
    _suite(_P, "test_pinned_constants_agree_with_synthetic_data_by_name", "AC9.5.5"),
    _suite(_P, "test_nothing_imports_the_reference_script", "AC9.5.5"),
    _suite(
        _P,
        "test_pin_commit_is_an_ancestor_of_every_modification",
        "AC9.5.1",
        f"{V}{_P}::test_ancestry_check_branches_in_scratch_repositories"
        "[modified_in_a_commit_before_the_pin]",
    ),
    _suite(_P, "test_ancestry_check_never_writes_to_the_repository", "NFR9.3"),
    _suite(_P, "test_load_bearing_draw_carries_its_comment", "AC9.5.3"),
    _suite(_P, "test_reference_is_linted_and_type_checked_again", "AC9.5.4"),
    *(
        _suite(_S, name, "US9.2 / US9.3")
        for name in (
            "test_scanner_walks_the_whole_runtime_tree",
            "test_no_global_randomness_uuid_or_clock",
            "test_oracle_is_read_never_produced",
            "test_no_broad_exception_handler",
            "test_no_file_write",
            "test_prose_is_read_only_through_extract_rate",
            "test_thesis_expectation_is_literal",
            "test_row_state_is_settled_at_one_site",
            "test_no_module_reaches_the_ungoverned_harness_statically",
            "test_no_module_reaches_the_ungoverned_harness_at_runtime",
            "test_verification_modules_reach_no_harness_client_driver_or_clock",
            "test_importing_every_module_keeps_random_state_and_constructs_no_client",
            "test_importing_verification_constructs_nothing_and_reads_no_clock",
            "test_every_import_resolves_to_a_known_origin",
            "test_sql_sites_lie_only_in_their_roles",
            "test_warehouse_executes_only_fixed_text",
            "test_a_single_string_constant_is_not_a_construction_site",
        )
    ),
    _suite(_M, "test_root_cause_relation_literal_equals_the_ontology_member", "BR1.4"),
    _suite(_M, "test_synthetic_data_does_not_import_the_ontology", "BR1.4"),
    _suite(
        _M,
        "test_identity_fields_agree_with_the_traversal_at_three_seeds",
        "BR1.4",
        f"{V}{_M}::test_identity_fields_agree_with_the_traversal_at_three_seeds[7]",
    ),
    _suite(
        _M,
        "test_manifest_carries_fourteen_fields_and_the_generated_claim_count",
        "NFR3.5",
        f"{V}{_C}::test_every_manifest_field_is_accounted_for",
    ),
    _suite(_C, "test_six_definitions_are_matched_by_name", "BR1.8"),
    _suite(_C, "test_an_empty_population_is_fail_never_zero", "NFR3.6"),
    _suite(_C, "test_every_claim_is_bound_to_a_verified_provenance", "BR1.5"),
    _suite(
        _I,
        "test_two_fresh_interpreters_print_identical_signatures",
        "AC3.2.7",
        f"{V}{_I}::test_a_different_seed_prints_a_different_signature",
    ),
    _suite(_I, "test_prose_identity_is_reported_from_the_digest_only", "AC3.2.6"),
    _suite(
        _R,
        "test_real_gate_rejects_each_shape_alone_and_accepts_clean_data",
        "VC-4",
        f"{V47}[wrong_shape]",
    ),
    _suite(_R, "test_shape_row_applies_only_at_the_calibrated_size", "NFR5.4"),
    _suite(_R, "test_failed_count_counts_fail_only", "BR11.3"),
    _suite(_R, "test_each_row_accepts_only_its_allowed_states", "BR11.1"),
    _suite(
        _R,
        "test_model_free_verification_on_a_small_world",
        "BR11.4",
        f"{V}{_R}::test_full_run_assembly_and_report_invariants",
    ),
    _suite(_R, "test_no_prose_or_credential_reaches_a_row", "NFR12.2"),
    _suite(_R, "test_figures_are_formatted_in_the_report", "NFR14.2"),
    _suite(_R, "test_progress_goes_to_stderr_and_is_off_by_default", "NFR15.1"),
    _suite("test_shape.py", "test_ordering_is_strictly_descending_separately", "BR4.2"),
    _suite("test_shape.py", "test_spread_lies_in_its_band", "BR4.3"),
    # U9's SD1 steps 1-3 (R82-R84): each is its own cheap control.
    _suite(
        "test_shape.py",
        "test_the_spread_reading_is_exported_and_agrees_with_the_shape_row",
        "BR16.2 (runner)",
    ),
    _suite(
        "test_results.py",
        "test_per_expectation_counts_appear_on_a_clean_row_only",
        "BR8.6 (runner)",
    ),
    _suite(
        _D,
        "test_dollar_range_and_error_classes_hold_their_invariants",
        "BR6.5 (runner)",
    ),
    _suite(
        "test_records.py", "test_run_record_invariants_are_quoted_as_details", "BR5.4"
    ),
    _suite(
        "test_results.py",
        "test_reader_field_lists_agree_with_refusal_evaluation",
        "BR7.6",
    ),
    _suite(
        "test_results.py", "test_scoring_record_agrees_with_the_results_file", "BR7.5"
    ),
    _suite(_D, "test_every_ungoverned_iteration_is_counted_once", "BR6.2"),
    _suite(_D, "test_statistics_are_exact_and_undefined_rather_than_zero", "BR6.4"),
    _suite(_D, "test_histogram_buckets_follow_the_bucket_rule", "BR6.5"),
    _suite(
        _D,
        "test_thesis_outcome_boundary_is_inclusive",
        "BR6.9",
        f"{V}{_D}::test_thesis_outcome_boundary_is_inclusive[four_values]",
    ),
    _suite(
        _D, "test_governed_iterations_are_excluded_and_engine_noise_attributed", "BR6.6"
    ),
    _suite(_D, "test_no_public_callable_returns_a_single_run", "NFR7.6"),
    _suite(_N, "test_register_is_complete_over_its_universe", "AC9.4.2"),
    _suite(_N, "test_loader_refuses_before_any_child_starts", "NFR13.6"),
    _suite(_N, "test_spawning_list_is_exact", "NFR13.6"),
    _suite(
        _N,
        "test_every_registered_control_passes_in_one_child",
        "AC9.4.1",
        f"{V}{_N}::test_register_child_judgement_can_fail",
    ),
    _suite(_O, "test_child_helper_keeps_the_socket_guard_armed", "NFR8.1"),
    _suite(_O, "test_every_child_is_cache_free", "NFR13.7"),
    _suite(_O, "test_shuffle_hook_reorders_reproducibly_without_reseeding", "AC9.3.3"),
    _suite(_O, "test_unit_tests_pass_in_reverse_order", "NFR13.1"),
    _suite(
        _O, "test_order_command_is_uncollected_and_names_its_failing_seed", "NFR13.3"
    ),
    _suite(_O, "test_no_fixture_string_is_phi_shaped", "NFR12.1"),
    _suite(_O, "test_default_selection_holds_exactly_this_units_checks", "NFR8.2"),
)

CHECK_61_ENTRY = NegativeControlRegisterEntry(
    "suite:check-61", "suite_assertion", CHECK_61, "check 61", "BR9.6", CHECK_61, "gate"
)

REGISTER: tuple[NegativeControlRegisterEntry, ...] = (
    *ROW_ENTRIES,
    *EXCEPTION_ENTRIES,
    *SUITE_ENTRIES,
    CHECK_61_ENTRY,
)


def function_of(node_id: str) -> str:
    """A node ID without its parametrize bracket."""
    return node_id.split("[", 1)[0]


def _is_live_model(node_id: str, root: Path) -> bool:
    path, _, name = function_of(node_id).partition("::")
    source = root / path
    if not source.is_file():
        return False
    tree = ast.parse(source.read_text(encoding="utf-8"))
    if module_is_live_model(tree):
        return True
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return any("live_model" in ast.unparse(d) for d in node.decorator_list)
    return False


def module_is_live_model(tree: ast.Module) -> bool:
    """Whether a module marks every test in it `live_model` through `pytestmark`."""
    return any(
        isinstance(node, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "pytestmark" for t in node.targets)
        and "live_model" in ast.unparse(node.value)
        for node in tree.body
    )


@dataclass(frozen=True, slots=True)
class RegisterPlan:
    """The distinct control IDs to run, and those to pass and deselect."""

    runnable: tuple[str, ...]
    non_runnable: tuple[str, ...]


def load_register(
    entries: tuple[NegativeControlRegisterEntry, ...],
    *,
    spawning: frozenset[str] = SUITE_SPAWNING_NODE_IDS,
    root: Path = REPO_ROOT,
) -> RegisterPlan:
    """Refuse a malformed register, before any child starts (`BR10.1`, `NFR13.6`).

    A spawning member's entry may name ITSELF as its inline control; it is then
    non-runnable. Any other reference to a spawning ID as a control is refused.
    """
    subjects = [entry.subject for entry in entries]
    duplicated = sorted({s for s in subjects if subjects.count(s) > 1})
    if duplicated:
        raise RegisterRefused(f"subjects appear more than once: {duplicated}")
    runnable: list[str] = []
    non_runnable: list[str] = []
    for entry in entries:
        control = entry.negative_control_test_identifier
        if entry.classification == "gate" and not control:
            raise RegisterRefused(f"{entry.subject}: a gate with no control")
        if entry.classification == "not_a_gate":
            if not entry.not_a_gate_reason:
                raise RegisterRefused(f"{entry.subject}: not_a_gate with no reason")
            continue
        assert control is not None
        if _is_live_model(control, root):
            raise RegisterRefused(f"{entry.subject}: control {control} is live_model")
        if function_of(control) in spawning:
            if control != entry.subject:
                raise RegisterRefused(
                    f"{entry.subject}: control {control} is in SUITE_SPAWNING_NODE_IDS "
                    "and would recurse"
                )
            if control not in non_runnable:
                non_runnable.append(control)
            continue
        if control not in runnable:
            runnable.append(control)
    return RegisterPlan(tuple(runnable), tuple(non_runnable))


def register_child_argv(plan: RegisterPlan, tmp: Path) -> list[str]:
    """One pytest child: every runnable control, plus the non-runnable deselected."""
    deselect = [part for node in plan.non_runnable for part in ("--deselect", node)]
    return pytest_argv(
        tmp / "basetemp",
        "--junitxml",
        str(tmp / "register.xml"),
        "-q",
        *plan.runnable,
        *plan.non_runnable,
        *deselect,
    )
