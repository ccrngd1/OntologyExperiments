"""Enumerations and identifier aliases for the semantic layer.

THE SIX DENIAL-RATE NAMES ARE SPELLED HERE AS THIS UNIT'S OWN LITERALS, and this module
deliberately imports NOTHING from `meaninggate.synthetic_data`. Check 46 asserts set
equality between these names and the generator's `DEFINITION_NAMES`; if this module
imported that constant the assertion would compare a value against itself and could
never detect drift. Spelling them twice is the point, and the duplication is
load-bearing rather than redundant.

`C9`'s pattern: an identifier is a `NewType` over `str`, so a bare string cannot be
passed where one is expected. `C12` requires every governed parameter to be an
enumeration, a literal, or a composite of those - never a bare `str` - and check 54
resolves the annotations to prove it.
"""

from __future__ import annotations

from enum import Enum, StrEnum
from typing import NewType

# --- Identifier aliases (C9) ------------------------------------------------

MetricResultIdentifier = NewType("MetricResultIdentifier", str)
CompiledQueryIdentifier = NewType("CompiledQueryIdentifier", str)
RequestIdentifier = NewType("RequestIdentifier", str)
LineageIdentifier = NewType("LineageIdentifier", str)
MetricVersion = NewType("MetricVersion", str)
ValueSetName = NewType("ValueSetName", str)


class MetricName(StrEnum):
    """SEVEN members, not six (`BR4.4`, `C12`).

    The six denial-rate definitions plus the dollars-at-risk metric. With this
    enumeration the only way the governed model can name a metric, a six-member version
    would make the governed path structurally UNABLE to produce the dollar figure the
    contrast table needs.

    The six string values are byte-identical to `synthetic_data`'s `DEFINITION_NAMES`
    because they are the domain's names and the ground-truth manifest keys its recorded
    figures by them - but they are DECLARED here, not imported. See the module
    docstring.
    """

    NAIVE_HEADER_WITH_FRONT_END_REJECTIONS = "naive_header_with_front_end_rejections"
    HEADER_GRAIN_WITH_DUPLICATES_AND_REVERSALS = (
        "header_grain_with_duplicates_and_reversals"
    )
    LINE_GRAIN_WITH_PATIENT_RESPONSIBILITY_DUPLICATES_AND_REVERSALS = (
        "line_grain_with_patient_responsibility_duplicates_and_reversals"
    )
    LINE_GRAIN_EXCLUDING_REVERSALS_AND_DUPLICATES = (
        "line_grain_excluding_reversals_and_duplicates"
    )
    FIRST_PASS_LINE_DENIAL_RATE = "first_pass_line_denial_rate"
    AUTHORIZATION_DEFECT_SLICE = "authorization_defect_slice"
    DOLLARS_AT_RISK = "dollars_at_risk"


#: The six denial-rate members, in the descending order `AC7.1.9` requires the computed
#: rates to hold. Declaration order is NOT relied on anywhere: `BR3.10` orders a result
#: set by measured value, and this tuple exists so a reader can see the intended shape.
DENIAL_RATE_METRICS: tuple[MetricName, ...] = (
    MetricName.NAIVE_HEADER_WITH_FRONT_END_REJECTIONS,
    MetricName.HEADER_GRAIN_WITH_DUPLICATES_AND_REVERSALS,
    MetricName.LINE_GRAIN_WITH_PATIENT_RESPONSIBILITY_DUPLICATES_AND_REVERSALS,
    MetricName.LINE_GRAIN_EXCLUDING_REVERSALS_AND_DUPLICATES,
    MetricName.FIRST_PASS_LINE_DENIAL_RATE,
    MetricName.AUTHORIZATION_DEFECT_SLICE,
)

#: The governed definition and its version (`NFR3.3`). The manifest's
#: `governed_denial_rate` is the ground truth for exactly this pair.
GOVERNED_METRIC = MetricName.FIRST_PASS_LINE_DENIAL_RATE
GOVERNED_METRIC_VERSION = MetricVersion("4.2")


class ResultKind(StrEnum):
    """The discriminator a consumer branches on (`C11`, `D5`).

    A PLAIN ENUMERATION WITH NO DECORATOR. `C11` declares `@dataclass(frozen=True,
    slots=True)` on this class, which parses and then raises `AttributeError: 'dict'
    object has no attribute '_member_names'` at execution - a dataclass decorator cannot
    be applied to an enumeration. Everything else `C11` specifies about this field is
    adopted unchanged: it selects the quantity group, a consumer uses it without
    inspecting the type, and it survives serialization where a type check does not.
    """

    RATIO = "ratio"
    MONEY = "money"


class Grain(StrEnum):
    """What a definition counts (`BR2.2`, `AC7.1.14`).

    The compiler ACTS on this: header grain counts distinct claims, line grain counts
    rows. Header facts are stored on every line row in the warehouse, so a row count
    over a header-grain definition multiplies the answer by the average line count.
    """

    CLAIM_HEADER = "claim_header"
    SERVICE_LINE = "service_line"


class PopulationSource(StrEnum):
    """Where a definition's population comes from (`BR1.5`, `D4`).

    EXACTLY ONE definition may declare `SEMANTIC_GRAPH`, and the registry refuses to
    load if more than one does. Measured: the warehouse holds no row for a front-end
    rejection - 485 distinct claims against a true 500 - so definition 1's denominator
    is not in the table at all, and the graph is the only source that has it.
    """

    WAREHOUSE = "warehouse"
    SEMANTIC_GRAPH = "semantic_graph"


class TimeAnchor(StrEnum):
    """Which date column bounds a definition's window.

    Not cosmetic: the two differ in GRAIN. Service date is line grain, received date is
    claim grain, so the choice changes which rows a window admits.
    """

    SERVICE_DATE = "service_date"
    RECEIVED_DATE = "received_date"


class CodeSystem(StrEnum):
    """The four code systems a named value set may draw from (`BR1.2`).

    `ADJUSTMENT_TYPE_CODE` is warehouse-local with no X12 antecedent and is the most
    misleading of the four: its `D` means DENIED, not duplicate, and `D` and `P` are one
    character apart while meaning opposite things about who owes the money.
    """

    ADJUSTMENT_REASON_CODE = "adjustment_reason_code"
    CLAIM_STATUS_CODE = "claim_status_code"
    ADJUSTMENT_GROUP_CODE = "adjustment_group_code"
    ADJUSTMENT_TYPE_CODE = "adjustment_type_code"


class WarehouseColumn(StrEnum):
    """The warehouse columns a definition may reference, as an enumeration.

    An enumeration rather than free strings so a definition cannot name a column that
    does not exist, and so `BR1.5`'s population-source dispatch has a closed set to
    compile against. The names are the warehouse's own and are NEVER renamed or
    clarified - their cryptic form is a confirmed success criterion, not debt.
    """

    CLAIM_IDENTIFIER = "CLM_ID"
    SERVICE_LINE_NUMBER = "SVC_LN_NBR"
    CLAIM_STATUS_CODE = "CLP02_CD"
    ADJUSTMENT_REASON_CODE = "CARC_CD"
    ADJUSTMENT_GROUP_CODE = "GRP_CD"
    ADJUSTMENT_TYPE_CODE = "ADJ_TYP_CD"
    HEADER_DENIAL_FLAG = "DNL_FLG"
    SERVICE_DATE = "SVC_DT"
    RECEIVED_DATE = "RCVD_DT"
    CHARGE_AMOUNT = "CHG_AMT"
    PAID_AMOUNT = "PD_AMT"
    PATIENT_RESPONSIBILITY_AMOUNT = "PAT_RESP_AMT"


class Comparison(Enum):
    """How a predicate compares a column to a value set (`BR2.4`, `D2`).

    Every member is emitted in a NULL-SAFE form by `predicates.py`. There is no member
    for a bare inequality, because a bare inequality over a nullable column silently
    drops every null row - measured at 26 rows where 826 is correct.
    """

    IN_VALUE_SET = "in_value_set"
    NOT_IN_VALUE_SET = "not_in_value_set"
    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    IS_TRUE = "is_true"
