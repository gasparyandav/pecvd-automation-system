
"""Immutable event models for PECVD supervisory automation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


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


def _validate_timestamp(
    value: object,
    name: str,
) -> None:
    """Require a timezone-aware datetime."""

    if not isinstance(value, datetime):
        raise ValueError(
            f"{name} must be a datetime"
        )

    if (
        value.tzinfo is None
        or value.utcoffset() is None
    ):
        raise ValueError(
            f"{name} must be timezone-aware"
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


class AutomationEventType(Enum):
    """Supported supervisory automation events."""

    STEP_STARTED = "step_started"

    STEP_COMPLETED = "step_completed"

    PROGRAM_COMPLETED = "program_completed"

    MANUAL_CONFIRMATION = "manual_confirmation"


@dataclass(frozen=True)
class AutomationEvent:
    """Immutable record of an automation event.

    Events belong to a specific automation session.

    Device-related events require a program identifier
    and a reference to supporting snapshot evidence.

    Manual confirmation events require a confirmation
    identifier instead of device snapshot evidence.

    This model validates event structure only.

    Event detection, evidence verification, session
    membership, and duplicate prevention are handled
    by higher-level components.
    """

    event_id: str

    event_type: AutomationEventType

    session_id: str

    occurred_at: datetime

    zone_id: int | None = None

    step_number: int | None = None

    program_id: str | None = None

    confirmation_id: str | None = None

    evidence_snapshot_id: str | None = None

    def __post_init__(self) -> None:
        """Validate common and event-specific fields."""

        _validate_non_empty_string(
            self.event_id,
            "Event ID",
        )

        if not isinstance(
            self.event_type,
            AutomationEventType,
        ):
            raise ValueError(
                "Event type must be "
                "an AutomationEventType"
            )

        _validate_non_empty_string(
            self.session_id,
            "Session ID",
        )

        _validate_timestamp(
            self.occurred_at,
            "Event timestamp",
        )

        if self.event_type in (
            AutomationEventType.STEP_STARTED,
            AutomationEventType.STEP_COMPLETED,
        ):
            self._validate_step_event()

        elif (
            self.event_type
            is AutomationEventType.PROGRAM_COMPLETED
        ):
            self._validate_program_event()

        elif (
            self.event_type
            is AutomationEventType.MANUAL_CONFIRMATION
        ):
            self._validate_manual_event()

        else:
            raise ValueError(
                "Unsupported automation event type"
            )

    def _reject_unexpected_parameters(
        self,
        *allowed_parameters: str,
    ) -> None:
        """Reject fields unrelated to the event type."""

        parameters = (
            "zone_id",
            "step_number",
            "program_id",
            "confirmation_id",
            "evidence_snapshot_id",
        )

        for parameter in parameters:

            if (
                parameter not in allowed_parameters
                and getattr(self, parameter) is not None
            ):
                raise ValueError(
                    f"{parameter} is not allowed for "
                    f"{self.event_type.value}"
                )

    def _validate_device_event(self) -> None:
        """Validate fields shared by device events."""

        _validate_zone_id(
            self.zone_id,
        )

        _validate_non_empty_string(
            self.program_id,
            "Program ID",
        )

        _validate_non_empty_string(
            self.evidence_snapshot_id,
            "Evidence snapshot ID",
        )

    def _validate_step_event(self) -> None:
        """Validate a step-started or step-completed event."""

        self._validate_device_event()

        _validate_step_number(
            self.step_number,
        )

        self._reject_unexpected_parameters(
            "zone_id",
            "step_number",
            "program_id",
            "evidence_snapshot_id",
        )

    def _validate_program_event(self) -> None:
        """Validate a program-completed event."""

        self._validate_device_event()

        self._reject_unexpected_parameters(
            "zone_id",
            "program_id",
            "evidence_snapshot_id",
        )

    def _validate_manual_event(self) -> None:
        """Validate an operator confirmation event."""

        _validate_non_empty_string(
            self.confirmation_id,
            "Confirmation ID",
        )

        self._reject_unexpected_parameters(
            "confirmation_id",
        )
