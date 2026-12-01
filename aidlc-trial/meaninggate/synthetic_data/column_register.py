"""The warehouse's seventeen columns, each with its naming-convention source.

WHAT THIS MODULE IS FOR. `VC-7` makes it a success criterion that the ungoverned
agent's failure emerge from a realistically ambiguous schema modelled on real
payor naming conventions, NOT from a rigged trap. That is an honesty claim about
the schema, and an honesty claim needs evidence. This register is the evidence:
every column cites the X12 element it abbreviates, or explicitly declares that it
has no X12 antecedent.

NOTHING ON THE UNGOVERNED PATH MAY IMPORT THIS MODULE, and the constraint is
checked (`AC9.4.1`, cicd check 40). Handing the ungoverned harness a table that
explains what each cryptic column means would dissolve the ambiguity that the
demonstration depends on - the agent would no longer be working from a realistic
payor schema, it would be working from a data dictionary. The register exists for
the HUMAN reader and for the governed path's provenance, and the import-graph
assertion is what keeps that true as the code grows.

THE THREE `warehouse-local` SENTINELS ARE NOT A LOOPHOLE. A surrogate row key, a
denormalised header denial flag and an adjustment-type code are warehouse-isms
with no X12 antecedent. Requiring all seventeen to cite an X12 element would have
been unsatisfiable, and an unsatisfiable obligation gets quietly ignored rather
than met. The human signed off `AC6.1.3` on this basis on 2026-09-24.

THESE NAMES ARE NEVER "IMPROVED". The affirmed practice is explicit: the cryptic
names are a confirmed requirement, never renamed for clarity, never linted for
naming, never tidied by a style pass. If a naming check flags this module, the
check is wrong.
"""

from __future__ import annotations

from dataclasses import dataclass

from meaninggate.synthetic_data.records import AmbiguityClass, ColumnGrain

# The sentinel for a column with no X12 antecedent. A named constant rather than
# a repeated string literal, so a typo cannot silently create a fourth category
# that the completeness check would not notice.
WAREHOUSE_LOCAL = "warehouse-local, no X12 antecedent"


@dataclass(frozen=True, slots=True)
class ColumnRegisterRow:
    """One warehouse column, with the provenance of its name and its grain."""

    column_name: str
    naming_convention_source: str
    ambiguity_class: AmbiguityClass
    grain: ColumnGrain

    @property
    def has_x12_antecedent(self) -> bool:
        return self.naming_convention_source != WAREHOUSE_LOCAL


# The register, in warehouse column order. Reproduces the table in
# `functional-design/entities.md` that the human signed off; the ordering here is
# the DDL's column order, so `warehouse.py` can derive the DDL from this tuple
# rather than repeating the names and risking the two drifting apart.
COLUMN_REGISTER: tuple[ColumnRegisterRow, ...] = (
    ColumnRegisterRow(
        "WH_ROW_ID", WAREHOUSE_LOCAL, AmbiguityClass.ABBREVIATION, ColumnGrain.HEADER
    ),
    ColumnRegisterRow(
        "CLM_ID",
        "835 `CLP01` Claim Submitter's Identifier / 837 `CLM01`",
        AmbiguityClass.ABBREVIATION,
        ColumnGrain.HEADER,
    ),
    ColumnRegisterRow(
        "SVC_LN_NBR",
        "837 `LX01` Assigned Number (service line)",
        AmbiguityClass.ABBREVIATION,
        ColumnGrain.LINE,
    ),
    ColumnRegisterRow(
        "MBR_ID",
        "837 `NM109` subscriber identifier, loop 2010BA",
        AmbiguityClass.GRAIN_UNDERSPECIFIED,
        ColumnGrain.HEADER,
    ),
    ColumnRegisterRow(
        "PLN_ID",
        "837 `SBR03` group or policy number",
        AmbiguityClass.ABBREVIATION,
        ColumnGrain.HEADER,
    ),
    ColumnRegisterRow(
        "PROV_TIN",
        "837 `REF*EI` Tax Identification Number, billing provider loop 2010AA",
        AmbiguityClass.GRAIN_UNDERSPECIFIED,
        ColumnGrain.HEADER,
    ),
    ColumnRegisterRow(
        "CLP02_CD",
        "835 `CLP02` Claim Status Code",
        AmbiguityClass.MEANING_CARRIED_IN_VALUES,
        ColumnGrain.HEADER,
    ),
    ColumnRegisterRow(
        "CARC_CD",
        "835 `CAS02` Claim Adjustment Reason Code",
        AmbiguityClass.MEANING_CARRIED_IN_VALUES,
        ColumnGrain.LINE,
    ),
    ColumnRegisterRow(
        "GRP_CD",
        "835 `CAS01` Claim Adjustment Group Code (`CO`/`PR`)",
        AmbiguityClass.MEANING_CARRIED_IN_VALUES,
        ColumnGrain.LINE,
    ),
    ColumnRegisterRow(
        "SVC_DT",
        "837 `DTP*472` Service Date",
        AmbiguityClass.GRAIN_UNDERSPECIFIED,
        ColumnGrain.LINE,
    ),
    ColumnRegisterRow(
        "RCVD_DT",
        "277CA claim-level received date",
        AmbiguityClass.GRAIN_UNDERSPECIFIED,
        ColumnGrain.HEADER,
    ),
    ColumnRegisterRow(
        "CHG_AMT",
        "835 `CLP03` Total Claim Charge Amount / 837 `CLM02`",
        AmbiguityClass.GRAIN_UNDERSPECIFIED,
        ColumnGrain.LINE,
    ),
    ColumnRegisterRow(
        "PD_AMT",
        "835 `CLP04` Claim Payment Amount",
        AmbiguityClass.GRAIN_UNDERSPECIFIED,
        ColumnGrain.LINE,
    ),
    ColumnRegisterRow(
        "PAT_RESP_AMT",
        "835 `CLP05` Patient Responsibility Amount",
        AmbiguityClass.MEANING_CARRIED_IN_VALUES,
        ColumnGrain.LINE,
    ),
    ColumnRegisterRow(
        "DNL_FLG",
        WAREHOUSE_LOCAL,
        AmbiguityClass.GRAIN_UNDERSPECIFIED,
        ColumnGrain.HEADER,
    ),
    ColumnRegisterRow(
        "PROC_CD",
        "837 `SV101-2` / 835 `SVC01-2` procedure code (HCPCS/CPT)",
        AmbiguityClass.ABBREVIATION,
        ColumnGrain.LINE,
    ),
    ColumnRegisterRow(
        "ADJ_TYP_CD",
        WAREHOUSE_LOCAL,
        AmbiguityClass.MEANING_CARRIED_IN_VALUES,
        ColumnGrain.LINE,
    ),
)

COLUMN_NAMES: tuple[str, ...] = tuple(row.column_name for row in COLUMN_REGISTER)

# The register is keyed by column name, and the names must be unique - a
# duplicate would make one row unreachable while the count still looked right.
REGISTER_BY_COLUMN: dict[str, ColumnRegisterRow] = {
    row.column_name: row for row in COLUMN_REGISTER
}


def register_errors() -> tuple[str, ...]:
    """Self-check on the register. Returns a tuple of problems, empty if sound.

    Returns findings rather than raising, so a test can assert the WHOLE set at
    once and report every problem instead of only the first.
    """
    problems: list[str] = []
    if len(COLUMN_REGISTER) != 17:
        problems.append(
            f"the register has {len(COLUMN_REGISTER)} rows; AC6.1.1 fixes the "
            "warehouse at seventeen columns"
        )
    if len(REGISTER_BY_COLUMN) != len(COLUMN_REGISTER):
        duplicates = sorted(
            name for name in COLUMN_NAMES if COLUMN_NAMES.count(name) > 1
        )
        problems.append(f"duplicate column names in the register: {duplicates}")
    for row in COLUMN_REGISTER:
        if not row.naming_convention_source.strip():
            problems.append(f"{row.column_name}: empty naming_convention_source")
    # BOTH grains must be present. A register that drifted to a single grain
    # would destroy the header-versus-line ambiguity VC-7 depends on, and the
    # count check above would not notice.
    grains = {row.grain for row in COLUMN_REGISTER}
    if grains != set(ColumnGrain):
        problems.append(
            f"the register covers grains {sorted(g.value for g in grains)}; both "
            "header and line must be present or the central ambiguity is gone"
        )
    # At least one column whose meaning is carried in its VALUES, per AC6.1.1.
    if not any(
        row.ambiguity_class is AmbiguityClass.MEANING_CARRIED_IN_VALUES
        for row in COLUMN_REGISTER
    ):
        problems.append("no value-determined column; AC6.1.1 requires at least one")
    return tuple(problems)
