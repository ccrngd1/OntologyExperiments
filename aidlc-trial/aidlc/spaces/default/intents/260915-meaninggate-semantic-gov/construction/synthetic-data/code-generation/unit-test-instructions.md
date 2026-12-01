# Unit Test Instructions — unit `synthetic-data`

The 43 checks of `../infrastructure-design/cicd-pipeline.md`, written as instructions an implementer
follows, grouped by test module. **Check 1** is a script (already committed as
`../nfr-requirements/seed-stability-verification.py`) and **check 10** is deferred to Bolt 6, so 41 are
implemented here.

**Command:** `.venv/bin/python -m pytest tests/synthetic_data -q`
**No credentials, no network, no spend.** Three of the four components are pure computation; the fourth
touches only a local temporary file.

**Seven negative controls** — checks 5, 15, 19, 23, 34, 43 implemented here, plus check 10 at Bolt 6. Each is
marked. **Do not delete them as redundant**; each exists because the check it guards would otherwise pass
against a broken implementation.

---

## `tests/synthetic_data/test_determinism.py`

1. **`test_two_generations_at_one_seed_are_byte_identical`** (check 2, `AC5.1.5`) — generate twice at seed
   42, serialize both worlds and both manifests, compare bytes. **Subject is the world and the manifest, not
   the DuckDB file** — a database file may legitimately differ byte-wise while holding identical data, so
   asserting over it would be flaky dressed as strict.
2. **`test_a_different_seed_produces_a_different_world`** (check 5) — **NEGATIVE CONTROL for 1.** Generate
   at 42 and 43; assert the bytes differ. Without this, test 1 would pass against a generator that ignored
   its seed entirely and returned a constant.
3. **`test_byte_identical_after_a_thousand_global_draws`** (check 3, `AC9.3.5`) — consume 1,000 draws from
   the module-level `random` stream, then generate at seed 42, and compare against a **fresh subprocess**
   generating at 42. This is the real content of the constraint: a fresh-process-only check passes against a
   generator that draws from the global stream, because a fresh process has a fresh stream.
4. **`test_no_builtin_hash_on_any_generation_path`** (check 4, `NFR1.4`) — AST scan every module under
   `meaninggate/synthetic_data/` for a `hash(` call. `hash()` over a `str` is per-process randomised, so a
   sub-seed derived from it would break `TC-7` intermittently and only across process boundaries.
5. **`test_importing_every_module_mutates_no_global_random_state`** (check 6, `AC9.3.2`) — in a
   **subprocess**: snapshot `random.getstate()`, import every module of the unit, snapshot again, assert
   equal.

---

## `tests/synthetic_data/test_manifest.py`

6. **`test_the_emitter_reaches_neither_warehouse_nor_semantic_layer`** (check 7, `AC9.1.1`) — AST
   import-graph walk from `manifest.py` as root, closed transitively over `meaninggate.*`.
7. **`test_no_warehouse_module_in_sys_modules_after_manifest_production`** (check 8, `AC9.1.2`) — in a fresh
   **subprocess**, produce a manifest and inspect `sys.modules`. Strictly stronger than the static walk,
   which misses `importlib.import_module`.
8. **`test_the_generator_imports_nothing_from_the_semantic_layer`** (check 9, `D2`, `NFR3.1`) — the same
   walk rooted at `generator.py` **and** `eligibility.py`. This is what keeps `VC-1`'s two routes
   independent; without it the oracle could be built from the data it validates.
9. **`test_no_json_float_in_a_produced_manifest`** (check 11, `NFR12.6`) — scan the written manifest for
   float-typed JSON values.
10. **`test_unrounded_value_equals_repr_of_the_quotient`** (check 12, `NFR3.3`) — for every definition with
    a non-zero denominator, recompute `repr(numerator / denominator)` and compare **exactly**.
11. **`test_a_zero_denominator_yields_null_with_a_reason`** (check 13, `C4`) — a fixture whose population is
    empty produces `unrounded_value` null and `undefined_reason` set. `repr(n/0)` raises, so this case must
    be represented rather than computed.
12. **`test_a_manifest_missing_a_definition_fails_loudly`** (check 14, `NFR3.3`) — delete one
    `DefinitionGroundTruth` entry, assert the reader raises and **names the missing definition**. This is
    the check that catches a stale oracle, which no `schema_version` bump can.
13. **`test_a_complete_manifest_reads_cleanly`** (check 15) — **NEGATIVE CONTROL for 12.** Without it,
    test 12 would pass against a reader that rejected every manifest.
14. **`test_all_four_required_values_are_present`** (check 16, `AC5.1.4`) — denial rate, dollar figure,
    root cause, accountable party.
15. **`test_field_count_matches_the_actual_field_count`** (check 17, `AC3.1.1`) — the manifest states its
    own field count so the verifier can fail when it compared *fewer* fields than exist.

---

## `tests/synthetic_data/test_world.py`

16. **`test_every_entity_type_is_present_above_its_minimum`** (check 18, `AC5.1.1`).
17. **`test_all_six_denominators_are_non_empty`** (check 18, `AC5.1.1`) — a separate function: "every entity
    present" and "no denominator empty" are different failures and one combined assertion would hide either.
18. **`test_degenerate_parameters_fail_the_run`** (check 19) — **NEGATIVE CONTROL for 16 and 17.** Supply a
    parameter set that would empty a denominator; assert the run raises rather than emitting a world whose
    six rates are meaningless.
19. **`test_exactly_one_cohort_member_is_absent`** (check 20, `AC5.1.2`).
20. **`test_the_absent_members_contract_requires_notice`** (check 20, `AC5.1.2`) — a separate function.
    Without the notice requirement the omission is a permissible gap, and the governed path's root-cause
    conclusion would be *wrong* rather than *unsupported*.
21. **`test_no_authorization_request_exists_for_the_absent_member`** (`BR1.5`) — the absence the graph
    concludes from.
22. **`test_several_tax_identifiers_roll_up_to_one_parent`** (check 21, `AC5.1.3`).
23. **`test_every_npi_fails_a_real_luhn_validation`** (check 22, `NFR12.3`).
24. **`test_the_luhn_validator_accepts_a_known_valid_number`** (check 23) — **NEGATIVE CONTROL for 23.**
    Without it, test 23 passes against a validator that rejects everything. Use a published valid
    check-digit example.
25. **`test_every_member_identifier_carries_the_synthetic_prefix`** (check 24, `NFR12.2`).
26. **`test_every_organisation_name_comes_from_the_curated_list`** (check 25, `NFR12.4`).
27. **`test_no_generation_path_reads_a_file_or_opens_a_socket`** (check 26, `NFR12.1`) — AST scan for
    `open(`, `socket`, `urllib`, `requests`, and any fixture-data import.
28. **`test_a_front_end_rejection_is_never_also_denied`** (`BR1.11`) — the disjointness U4 formalises as an
    axiom. If the generator conflated them, that axiom would be unfalsifiable.

---

## `tests/synthetic_data/test_violations.py`

29–31. **`test_<shape>_is_injected_alone`** — **three separate functions**, one per shape (check 41,
`AC9.7.1`, `AC9.7.3`): denied line without reason code; patient responsibility typed as a denial; service
date outside the coverage span. One combined dirty fixture would pass even if two of the three were never
produced.

32. **`test_the_injector_record_has_exactly_one_member_and_names_the_shape`** (check 42, `AC9.7.2`) —
    assert against the **injector's own record**, never the gate's view. Using the gate to certify its own
    fixture is the circularity `BR3.3` forbids.
33. **`test_the_clean_world_carries_an_empty_injected_set`** (check 43) — **NEGATIVE CONTROL / clean
    control.** Without it the gate's *acceptance* direction is untested and `VC-4` is half-proved.
34. **`test_the_service_date_violation_moves_the_date_not_the_span`** (`entities.md`) — the coverage span is
    never corrupted; only the line's date moves. Corrupting the span would make the violation a different
    defect from the one named.

---

## `tests/synthetic_data/test_warehouse.py`

35. **`test_one_wide_table_with_both_grains_and_a_value_determined_column`** (check 27, `AC6.1.1`).
36. **`test_money_columns_are_bigint_and_sum_is_exact`** (check 28, `NFR1.1`) — inspect the types, then
    `SUM` and assert an exact integer. `SUM` over a float is order-dependent and the measured row-ordering
    instability is what varies the order.
37. **`test_no_column_represents_the_three_withheld_facts`** (check 29, `AC7.3.5`, `BR4.7`) — assert the
    column set contains nothing for the authorization request, the contract notice term, or the
    tax-identifier-to-parent relation. **This is the most fragile property in the unit**: adding any of the
    three would collapse the demonstration's contrast into a query-skill difference while every other test
    still passed.
38. **`test_every_column_has_exactly_one_register_row`** (check 30, `AC6.1.2`) — and every
    `ambiguity_class` is in the enumerated set, and no column is absent.
39. **`test_the_schema_dump_carries_no_definitional_content`** (check 31, `AC6.1.4`) — no metric definition,
    glossary, or register field value.
40. **`test_the_load_path_binds_every_value`** (check 32, `AC9.2.4`) — AST scan: no f-string, `%`,
    `.format` or `+` builds SQL; every `execute` passes a parameter sequence.
41. **`test_nothing_on_the_ungoverned_path_imports_the_register`** (check 40, `NFR4.1`) — import-graph walk
    mirroring `AC9.2.1` in reverse. `components.md` places the register inside `ClaimWarehouse`, whose
    dependent **is** the ungoverned harness, so this is enforcement rather than description.

---

## `tests/synthetic_data/test_confinement.py`

42. **`test_the_five_settings_are_resolved_on_the_live_connection`** (check 33, `NFR12.7`) — assert the
    **resolved** state, not the sequence of calls made.
43. **`test_a_setting_after_lock_configuration_is_refused`** (check 34) — **NEGATIVE CONTROL for 42.**
    Attempt a sixth setting after locking and assert it fails. This is the only way to prove
    `lock_configuration` ran **last**: asserting the five settings are configured would pass against an
    implementation that locked first and had every subsequent setting silently refused.
44–47. **`test_<escape>_fails_on_a_confined_connection`** — **four separate functions** (checks 35–38,
`NFR12.8`): `COPY TO`, `read_csv` over an arbitrary path, filesystem `glob`, `INSTALL`. `packaging` verified
in both directions that a read-only connection alone leaves all four open, so one combined assertion would
pass with three routes live.

48. **`test_a_temp_view_still_works_on_a_confined_connection`** (check 39, `NFR12.9`) — the counterweight.
    Confinement must not be bought by breaking the demo, because `VC-7` needs the ungoverned agent able to
    work.
49. **`test_drop_table_fails_on_the_ungoverned_connection`** — added from the `nfr-design` review's finding
    R-02, which verified by execution that the five settings alone **accept** `DROP TABLE`. The ungoverned
    connection is therefore opened `read_only=True` as well, and this asserts the DML route is closed.
50. **`test_delete_from_fails_on_the_ungoverned_connection`** — a separate function, same reason. `DROP` and
    `DELETE` are different statements and one assertion would leave the other untested.
51. **`test_the_governed_connection_is_not_read_only`** — the designed asymmetry. The compiler needs temp
    views, so its connection is writable. Asserting it explicitly stops a later "tidy-up" collapsing the two
    connections into one read-only one and silently breaking the governed path.

---

## What these instructions must never do

| Never | Why |
|---|---|
| Make a network call or read a credential | This unit needs neither; `NFR8`, `LC-2` |
| Use a hand-written data fixture as domain data | `BR1.8`, `DC-1` — the invalid worlds come from the injector |
| Assert against a committed warehouse file | It is disposable (`NFR12.10`); tests use `tmp_path` |
| Rename, clarify or lint a warehouse column to make a check pass | `BR4.4`. If a naming check flags the wide table, **the check is wrong and the table is right** |
| Combine the three violation shapes, or the four confinement escapes, into one fixture | A combined fixture passes while most of what it claims to cover goes undetected |
| Lower or disable a target to make a step pass | The stage's Critical Rules forbid it; surface the gap instead |

## Coverage

Line coverage is **reported, never gated** — the human settled this on 2026-09-24 in favour of the affirmed
team posture. `VC-1`–`VC-7` are the bar. No instruction above was chosen to move a percentage.
