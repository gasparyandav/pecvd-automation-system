
"""Immutable condition models for PECVD supervisory automation."""

from __future__ import annotations

import math

from dataclasses import dataclass
from enum import Enum

from desktop.core.device_models import FactoryMode


VALID_ZONE_IDS = (1, 2, 3)

MIN_STEP_NUMBER = 1
MAX_STEP_NUMBER = 30


def _validate_zone_id(value: object) -> None:
    """Require a valid zone identifier."""

    if (
        type(value) is not int
        or value not in VALID_ZONE_IDS
    ):
        raise ValueError(
            "Zone ID must be 1, 2, or 3"
        )


def _validate_step_number(value: object) -> None:
    """Require a valid factory step number."""

    if (
        type(value) is not int
        or not MIN_STEP_NUMBER <= value <= MAX_STEP_NUMBER
    ):
        raise ValueError(
            "Step number must be an integer "
            "between 1 and 30"
        )


def _validate_finite_number(
    value: object,
    name: str,
) -> None:
    """Require a finite numeric value."""

    if type(value) not in (int, float):
        raise ValueError(
            f"{name} must be a number"
        )

    try:
        finite = math.isfinite(value)
    except OverflowError as error:
        raise ValueError(
            f"{name} is outside the supported numeric range"
        ) from error

    if not finite:
        raise ValueError(
            f"{name} must be finite"
        )


def _validate_non_empty_string(
    value: object,
    name: str,
) -> None:
    """Require a non-empty string."""

    if not isinstance(value, str) or not value.strip():
        raise ValueError(
            f"{name} must be a non-empty string"
        )


class AutomationConditionType(Enum):
    """Supported automation condition types."""

    TEMPERATURE_AT_OR_ABOVE = "temperature_at_or_above"
    TEMPERATURE_AT_OR_BELOW = "temperature_at_or_below"

    STEP_STARTED = "step_started"
    STEP_COMPLETED = "step_completed"

    PROGRAM_COMPLETED = "program_completed"

    MODE_IS = "mode_is"

    TIME_ELAPSED = "time_elapsed"

    MANUAL_CONFIRMATION = "manual_confirmation"


class ConditionOperator(Enum):
    """Logical operators for condition groups."""

    AND = "and"
    OR = "or"


class ConditionResult(Enum):
    """Three-valued condition evaluation result."""

    TRUE = "true"
    FALSE = "false"
    UNKNOWN = "unknown"


class TimeReference(Enum):
    """Reference for elapsed-time conditions."""

    SESSION = "session"
    ZONE_STEP = "zone_step"


@dataclass(frozen=True)
class AutomationCondition:
    """Immutable description of a single automation condition.

    This model describes a condition but does not evaluate it.

    Actual evaluation requires trusted device observations,
    session information, or verified automation events.
    """

    condition_type: AutomationConditionType

    zone_id: int | None = None
    temperature: float | None = None
    step_number: int | None = None
    mode: FactoryMode | None = None
    duration_seconds: float | None = None
    time_reference: TimeReference | None = None
    confirmation_id: str | None = None

    def __post_init__(self) -> None:

        if not isinstance(
            self.condition_type,
            AutomationConditionType,
        ):
            raise ValueError(
                "Condition type must be "
                "an AutomationConditionType"
            )

        if self.condition_type in (
            AutomationConditionType.TEMPERATURE_AT_OR_ABOVE,
            AutomationConditionType.TEMPERATURE_AT_OR_BELOW,
        ):
            self._validate_temperature_condition()

        elif self.condition_type in (
            AutomationConditionType.STEP_STARTED,
            AutomationConditionType.STEP_COMPLETED,
        ):
            self._validate_step_condition()

        elif (
            self.condition_type
            is AutomationConditionType.PROGRAM_COMPLETED
        ):
            self._validate_program_condition()

        elif (
            self.condition_type
            is AutomationConditionType.MODE_IS
        ):
            self._validate_mode_condition()

        elif (
            self.condition_type
            is AutomationConditionType.TIME_ELAPSED
        ):
            self._validate_time_condition()

        elif (
            self.condition_type
            is AutomationConditionType.MANUAL_CONFIRMATION
        ):
            self._validate_manual_condition()

        else:
            raise ValueError(
                "Unsupported condition type"
            )

    def _reject_unexpected_parameters(
        self,
        *allowed_parameters: str,
    ) -> None:
        """Reject parameters unrelated to the condition type."""

        parameters = (
            "zone_id",
            "temperature",
            "step_number",
            "mode",
            "duration_seconds",
            "time_reference",
            "confirmation_id",
        )

        for parameter in parameters:

            if (
                parameter not in allowed_parameters
                and getattr(self, parameter) is not None
            ):
                raise ValueError(
                    f"{parameter} is not allowed for "
                    f"{self.condition_type.value}"
                )

    def _validate_temperature_condition(self) -> None:
        """Validate a temperature threshold condition."""

        _validate_zone_id(self.zone_id)

        _validate_finite_number(
            self.temperature,
            "Temperature threshold",
        )

        self._reject_unexpected_parameters(
            "zone_id",
            "temperature",
        )

    def _validate_step_condition(self) -> None:
        """Validate a factory step event condition."""

        _validate_zone_id(self.zone_id)

        _validate_step_number(self.step_number)

        self._reject_unexpected_parameters(
            "zone_id",
            "step_number",
        )

    def _validate_program_condition(self) -> None:
        """Validate a program completion condition."""

        _validate_zone_id(self.zone_id)

        self._reject_unexpected_parameters(
            "zone_id",
        )

    def _validate_mode_condition(self) -> None:
        """Validate a factory operating mode condition."""

        _validate_zone_id(self.zone_id)

        if not isinstance(self.mode, FactoryMode):
            raise ValueError(
                "Mode must be a FactoryMode"
            )

        if self.mode is FactoryMode.UNKNOWN:
            raise ValueError(
                "UNKNOWN cannot be used "
                "as a requested factory mode"
            )

        self._reject_unexpected_parameters(
            "zone_id",
            "mode",
        )

    def _validate_time_condition(self) -> None:
        """Validate an elapsed-time condition."""

        _validate_finite_number(
            self.duration_seconds,
            "Duration",
        )

        if self.duration_seconds < 0:
            raise ValueError(
                "Duration cannot be negative"
            )

        if not isinstance(
            self.time_reference,
            TimeReference,
        ):
            raise ValueError(
                "Time reference must be a TimeReference"
            )

        if self.time_reference is TimeReference.SESSION:

            self._reject_unexpected_parameters(
                "duration_seconds",
                "time_reference",
            )

        elif self.time_reference is TimeReference.ZONE_STEP:

            _validate_zone_id(self.zone_id)

            _validate_step_number(self.step_number)

            self._reject_unexpected_parameters(
                "zone_id",
                "step_number",
                "duration_seconds",
                "time_reference",
            )

        else:
            raise ValueError(
                "Unsupported time reference"
            )

    def _validate_manual_condition(self) -> None:
        """Validate an operator confirmation condition."""

        _validate_non_empty_string(
            self.confirmation_id,
            "Confirmation ID",
        )

        self._reject_unexpected_parameters(
            "confirmation_id",
        )


@dataclass(frozen=True)
class AutomationConditionGroup:
    """Immutable logical group of conditions.

    Groups may contain individual conditions or nested groups.

    Evaluation is the responsibility of the condition engine.
    """

    operator: ConditionOperator

    conditions: tuple[
        AutomationCondition | AutomationConditionGroup,
        ...,
    ]

    def __post_init__(self) -> None:

        if not isinstance(
            self.operator,
            ConditionOperator,
        ):
            raise ValueError(
                "Operator must be a ConditionOperator"
            )

        if not isinstance(
            self.conditions,
            (list, tuple),
        ):
            raise ValueError(
                "Conditions must be a list or tuple"
            )

        immutable_conditions = tuple(
            self.conditions
        )

        if not immutable_conditions:
            raise ValueError(
                "Condition group cannot be empty"
            )

        for condition in immutable_conditions:

            if not isinstance(
                condition,
                (
                    AutomationCondition,
                    AutomationConditionGroup,
                ),
            ):
                raise ValueError(
                    "Group members must be "
                    "AutomationCondition or "
                    "AutomationConditionGroup objects"
                )

        object.__setattr__(
            self,
            "conditions",
            immutable_conditions,
        )
