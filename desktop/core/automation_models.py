
"""Immutable models for PECVD supervisory automation rules."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from desktop.core.automation_condition_models import (
    AutomationCondition,
    AutomationConditionGroup,
)


VALID_ZONE_IDS = (1, 2, 3)

MIN_STEP_NUMBER = 1
MAX_STEP_NUMBER = 30


def _validate_non_empty_string(
    value: object,
    name: str,
) -> None:
    """Require a non-empty string."""

    if not isinstance(value, str) or not value.strip():
        raise ValueError(
            f"{name} must be a non-empty string"
        )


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


class AutomationActionType(Enum):
    """Supported supervisory automation actions."""

    HEATING = "heating"

    HOLD = "hold"

    STOP = "stop"

    SELECT_STEP = "select_step"

    START_FROM_STEP = "start_from_step"


@dataclass(frozen=True)
class AutomationAction:
    """Immutable description of an automation action.

    An action targets exactly one factory zone.

    SELECT_STEP and START_FROM_STEP require
    a factory step number.

    This model describes an action without
    executing any device command.
    """

    action_type: AutomationActionType

    zone_id: int

    step_number: int | None = None

    def __post_init__(self) -> None:
        """Validate the action structure."""

        if not isinstance(
            self.action_type,
            AutomationActionType,
        ):
            raise ValueError(
                "Action type must be "
                "an AutomationActionType"
            )

        _validate_zone_id(
            self.zone_id,
        )

        if self.action_type in (
            AutomationActionType.SELECT_STEP,
            AutomationActionType.START_FROM_STEP,
        ):
            _validate_step_number(
                self.step_number,
            )

        elif self.step_number is not None:
            raise ValueError(
                "Step number is not allowed for "
                f"{self.action_type.value}"
            )


@dataclass(frozen=True)
class AutomationRule:
    """Immutable condition-action automation rule.

    Each rule contains exactly one action and
    either a single condition or a condition group.

    The enabled field controls whether the rule
    is eligible for evaluation.

    Runtime execution state is managed separately.
    """

    rule_id: str

    name: str

    condition: (
        AutomationCondition
        | AutomationConditionGroup
    )

    action: AutomationAction

    enabled: bool = True

    def __post_init__(self) -> None:
        """Validate the automation rule."""

        _validate_non_empty_string(
            self.rule_id,
            "Rule ID",
        )

        _validate_non_empty_string(
            self.name,
            "Rule name",
        )

        if not isinstance(
            self.condition,
            (
                AutomationCondition,
                AutomationConditionGroup,
            ),
        ):
            raise ValueError(
                "Condition must be an AutomationCondition "
                "or AutomationConditionGroup"
            )

        if not isinstance(
            self.action,
            AutomationAction,
        ):
            raise ValueError(
                "Action must be an AutomationAction"
            )

        if type(self.enabled) is not bool:
            raise ValueError(
                "Enabled must be a boolean"
            )


@dataclass(frozen=True)
class AutomationProfile:
    """Immutable versioned collection of automation rules.

    A profile may contain zero or more rules.

    Rule identifiers must be unique within
    the profile, including disabled rules.

    Rule order is preserved for presentation
    and serialization, not execution priority.

    Structural validity does not imply that
    a profile is safe or ready to be armed.
    """

    profile_id: str

    name: str

    version: int

    rules: tuple[AutomationRule, ...]

    def __post_init__(self) -> None:
        """Validate and normalize the profile."""

        _validate_non_empty_string(
            self.profile_id,
            "Profile ID",
        )

        _validate_non_empty_string(
            self.name,
            "Profile name",
        )

        if (
            type(self.version) is not int
            or self.version < 1
        ):
            raise ValueError(
                "Profile version must be "
                "a positive integer"
            )

        if not isinstance(
            self.rules,
            (list, tuple),
        ):
            raise ValueError(
                "Rules must be a list or tuple"
            )

        rules = tuple(self.rules)

        rule_ids: set[str] = set()

        for rule in rules:

            if not isinstance(
                rule,
                AutomationRule,
            ):
                raise ValueError(
                    "Every rule must be "
                    "an AutomationRule"
                )

            if rule.rule_id in rule_ids:
                raise ValueError(
                    f"Duplicate rule ID: {rule.rule_id}"
                )

            rule_ids.add(
                rule.rule_id,
            )

        object.__setattr__(
            self,
            "rules",
            rules,
        )
