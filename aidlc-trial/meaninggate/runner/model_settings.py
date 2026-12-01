"""Where the model configuration comes from, and its anchored validation (`SD4`, `D4`).

The three `MEANINGGATE_*` variables are read as raw strings, then each is matched in
FULL against an anchored pattern. `fullmatch` leaves no anchor to forget: with
`re.match`, `"0.7 "` would pass. The temperature stays the string given, end to end;
the only float ever made from it is U6's, on the wire (`NFR1.3`).

The model-free run and the six-rate command never call anything here (`NFR8.2`).
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass

from meaninggate.foundations.model_client import TEMPERATURE_UNSET
from meaninggate.runner.composer.text import untrusted_inline
from meaninggate.runner.refusals import (
    MODEL_IDENTIFIER_VARIABLE,
    StartRefused,
    model_identifier_not_configured,
    model_setting_invalid,
)

MODEL_REGION_VARIABLE = "MEANINGGATE_MODEL_REGION"
MODEL_TEMPERATURE_VARIABLE = "MEANINGGATE_MODEL_TEMPERATURE"
DEFAULT_REGION = "us-east-1"
DEFAULT_TEMPERATURE = "0.7"
#: One ceiling for both harnesses (`TC-5`).
MAX_TOKENS = 2048

MODEL_IDENTIFIER_PATTERN = re.compile(r"[\x21-\x7e]+")  # printable ASCII, no space
MODEL_REGION_PATTERN = re.compile(r"[a-z]{2}(-[a-z]+)+-[0-9]+")
MODEL_TEMPERATURE_PATTERN = re.compile(r"[0-9]+(\.[0-9]+)?")

#: The one literal a variable accepts besides its anchored pattern. Only the
#: temperature has one: `unset` means "send no temperature at all", which a model
#: that rejects the parameter needs (build-and-test loop-back 1). The PATTERN is
#: deliberately NOT widened - a widened one would accept `unset` as a region too,
#: and `fullmatch` stays the whole gate for every decimal.
ACCEPTED_LITERAL_BY_VARIABLE: dict[str, str] = {
    MODEL_TEMPERATURE_VARIABLE: TEMPERATURE_UNSET,
}


def setting_is_valid(pattern: re.Pattern[str], value: str) -> bool:
    """The ONLY caller of the three patterns, and it matches in full."""
    return pattern.fullmatch(value) is not None


@dataclass(frozen=True, slots=True)
class RawModelSettings:
    """The three variables exactly as the environment holds them, or None."""

    model_identifier: str | None
    region: str | None
    temperature: str | None


@dataclass(frozen=True, slots=True)
class ModelAccessSettings:
    """The validated configuration, turned into U2's one configuration per run."""

    model_identifier: str
    region: str
    temperature: str  # a decimal string, never a float (`NFR1.3`, `D6`)
    max_tokens: int = MAX_TOKENS

    def __post_init__(self) -> None:
        if not isinstance(self.temperature, str):
            raise TypeError(
                "the temperature is carried as a decimal string, never a "
                f"{type(self.temperature).__name__}"
            )


def read_raw(environment: Mapping[str, str]) -> RawModelSettings:
    """Read the three variables, and nothing else from the environment."""
    return RawModelSettings(
        model_identifier=environment.get(MODEL_IDENTIFIER_VARIABLE),
        region=environment.get(MODEL_REGION_VARIABLE),
        temperature=environment.get(MODEL_TEMPERATURE_VARIABLE),
    )


def validate(raw: RawModelSettings) -> ModelAccessSettings:
    """Anchored validation, or a refusal naming the variable (`NFR9.3`, `NFR9.4`).

    A refused value is shown only through U2's `render_untrusted`, so an ESC in the
    identifier reaches the terminal as the visible `\\x1b`.
    """
    identifier = raw.model_identifier
    if identifier is None or not identifier.strip():
        raise StartRefused(model_identifier_not_configured())
    region = DEFAULT_REGION if raw.region is None else raw.region
    temperature = DEFAULT_TEMPERATURE if raw.temperature is None else raw.temperature
    for variable, value, pattern in (
        (MODEL_IDENTIFIER_VARIABLE, identifier, MODEL_IDENTIFIER_PATTERN),
        (MODEL_REGION_VARIABLE, region, MODEL_REGION_PATTERN),
        (MODEL_TEMPERATURE_VARIABLE, temperature, MODEL_TEMPERATURE_PATTERN),
    ):
        if setting_is_valid(pattern, value):
            continue
        if value == ACCEPTED_LITERAL_BY_VARIABLE.get(variable):
            continue
        raise StartRefused(model_setting_invalid(variable, untrusted_inline(value)))
    return ModelAccessSettings(
        model_identifier=identifier, region=region, temperature=temperature
    )
