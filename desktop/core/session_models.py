
"""Immutable session models for PECVD supervisory automation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from desktop.core.automation_models import (
    AutomationProfile,
)


VALID_ZONE_IDS = (1, 2, 3)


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


class SessionStatus(Enum):
    """Supported automation session states."""

    IDLE = "idle"

    ARMED = "armed"

    RUNNING = "running"

    SUSPENDED = "suspended"

    COMPLETED = "completed"

    ABORTED = "aborted"

    FAULT = "fault"


class RuleExecutionStatus(Enum):
    """Supported rule execution states."""

    PENDING = "pending"

    EXECUTING = "executing"

    SUCCEEDED = "succeeded"

    FAILED = "failed"

    UNKNOWN = "unknown"

    SKIPPED = "skipped"


@dataclass(frozen=True)
class RuleExecutionState:
    """Immutable execution state of a single rule.

    An execution attempt is recorded before dispatching
    the rule action.

    UNKNOWN represents an uncertain execution outcome
    and must not be treated as permission to retry.

    State transitions are managed by higher-level
    components.
    """

    rule_id: str

    status: RuleExecutionStatus

    updated_at: datetime

    attempted_at: datetime | None = None

    message: str | None = None

    def __post_init__(self) -> None:
        """Validate the rule execution state."""

        _validate_non_empty_string(
            self.rule_id,
            "Rule ID",
        )

        if not isinstance(
            self.status,
            RuleExecutionStatus,
        ):
            raise ValueError(
                "Status must be a RuleExecutionStatus"
            )

        _validate_timestamp(
            self.updated_at,
            "Rule update timestamp",
        )

        if self.attempted_at is not None:

            _validate_timestamp(
                self.attempted_at,
                "Rule attempt timestamp",
            )

            if self.attempted_at > self.updated_at:
                raise ValueError(
                    "Rule attempt cannot follow "
                    "the rule update"
                )

        self._validate_attempt()

        self._validate_message()

    def _validate_attempt(self) -> None:
        """Validate attempt requirements by status."""

        attempted_statuses = (
            RuleExecutionStatus.EXECUTING,
            RuleExecutionStatus.SUCCEEDED,
            RuleExecutionStatus.FAILED,
            RuleExecutionStatus.UNKNOWN,
        )

        if self.status in attempted_statuses:

            if self.attempted_at is None:
                raise ValueError(
                    f"{self.status.value} requires "
                    "an attempt timestamp"
                )

        elif self.attempted_at is not None:
            raise ValueError(
                f"{self.status.value} cannot have "
                "an attempt timestamp"
            )

    def _validate_message(self) -> None:
        """Validate optional and required messages."""

        if self.message is not None:

            _validate_non_empty_string(
                self.message,
                "Rule execution message",
            )

        if self.status in (
            RuleExecutionStatus.FAILED,
            RuleExecutionStatus.UNKNOWN,
            RuleExecutionStatus.SKIPPED,
        ):

            if self.message is None:
                raise ValueError(
                    f"{self.status.value} requires "
                    "an explanatory message"
                )

    @property
    def is_pending(self) -> bool:
        """Return whether the rule is still pending."""

        return (
            self.status
            is RuleExecutionStatus.PENDING
        )

    @property
    def requires_reconciliation(self) -> bool:
        """Return whether the outcome is uncertain."""

        return (
            self.status
            is RuleExecutionStatus.UNKNOWN
        )


@dataclass(frozen=True)
class AutomationSession:
    """Immutable snapshot of an automation session.

    The session retains the automation profile and
    execution state of every rule in that profile.

    Inhibited zones must not be automatically restarted
    by the automation system.

    Session status describes supervisory automation,
    not the physical operating mode of the equipment.

    This model validates a session snapshot.
    Lifecycle transitions, command reconciliation,
    and safety enforcement belong to higher-level
    components.
    """

    session_id: str

    profile: AutomationProfile

    status: SessionStatus

    created_at: datetime

    updated_at: datetime

    started_at: datetime | None = None

    ended_at: datetime | None = None

    rule_states: tuple[RuleExecutionState, ...] = ()

    inhibited_zone_ids: tuple[int, ...] = ()

    def __post_init__(self) -> None:
        """Validate and normalize the session."""

        _validate_non_empty_string(
            self.session_id,
            "Session ID",
        )

        if not isinstance(
            self.profile,
            AutomationProfile,
        ):
            raise ValueError(
                "Profile must be an AutomationProfile"
            )

        if not isinstance(
            self.status,
            SessionStatus,
        ):
            raise ValueError(
                "Status must be a SessionStatus"
            )

        self._validate_timestamps()

        self._validate_status_timestamps()

        self._validate_rule_states()

        self._validate_inhibited_zones()

    def _validate_timestamps(self) -> None:
        """Validate session timestamp consistency."""

        _validate_timestamp(
            self.created_at,
            "Session creation timestamp",
        )

        _validate_timestamp(
            self.updated_at,
            "Session update timestamp",
        )

        if self.updated_at < self.created_at:
            raise ValueError(
                "Session update cannot precede creation"
            )

        if self.started_at is not None:

            _validate_timestamp(
                self.started_at,
                "Session start timestamp",
            )

            if self.started_at < self.created_at:
                raise ValueError(
                    "Session start cannot precede creation"
                )

            if self.started_at > self.updated_at:
                raise ValueError(
                    "Session start cannot follow update"
                )

        if self.ended_at is not None:

            _validate_timestamp(
                self.ended_at,
                "Session end timestamp",
            )

            if self.ended_at < self.created_at:
                raise ValueError(
                    "Session end cannot precede creation"
                )

            if self.ended_at > self.updated_at:
                raise ValueError(
                    "Session end cannot follow update"
                )

            if (
                self.started_at is not None
                and self.ended_at < self.started_at
            ):
                raise ValueError(
                    "Session end cannot precede start"
                )

    def _validate_status_timestamps(self) -> None:
        """Validate timestamps required by each status."""

        if self.status in (
            SessionStatus.IDLE,
            SessionStatus.ARMED,
        ):

            if self.started_at is not None:
                raise ValueError(
                    f"{self.status.value} cannot have "
                    "a start timestamp"
                )

        if self.status in (
            SessionStatus.RUNNING,
            SessionStatus.SUSPENDED,
            SessionStatus.COMPLETED,
        ):

            if self.started_at is None:
                raise ValueError(
                    f"{self.status.value} requires "
                    "a start timestamp"
                )

        if self.is_terminal:

            if self.ended_at is None:
                raise ValueError(
                    f"{self.status.value} requires "
                    "an end timestamp"
                )

        elif self.ended_at is not None:
            raise ValueError(
                f"{self.status.value} cannot have "
                "an end timestamp"
            )

    def _validate_rule_states(self) -> None:
        """Validate execution states against the profile."""

        if not isinstance(
            self.rule_states,
            (list, tuple),
        ):
            raise ValueError(
                "Rule states must be a list or tuple"
            )

        states = tuple(self.rule_states)

        profile_rules = {
            rule.rule_id: rule
            for rule in self.profile.rules
        }

        seen_rule_ids: set[str] = set()

        for state in states:

            if not isinstance(
                state,
                RuleExecutionState,
            ):
                raise ValueError(
                    "Every rule state must be "
                    "a RuleExecutionState"
                )

            if state.rule_id in seen_rule_ids:
                raise ValueError(
                    f"Duplicate rule state: {state.rule_id}"
                )

            if state.rule_id not in profile_rules:
                raise ValueError(
                    f"Unknown rule state: {state.rule_id}"
                )

            seen_rule_ids.add(
                state.rule_id,
            )

            self._validate_rule_state_timestamps(
                state,
            )

            rule = profile_rules[state.rule_id]

            if (
                not rule.enabled
                and state.status
                is not RuleExecutionStatus.SKIPPED
            ):
                raise ValueError(
                    f"Disabled rule {state.rule_id} "
                    "must be skipped"
                )

            if self.status is SessionStatus.COMPLETED:

                if state.status not in (
                    RuleExecutionStatus.SUCCEEDED,
                    RuleExecutionStatus.SKIPPED,
                ):
                    raise ValueError(
                        "Completed session cannot contain "
                        f"unresolved or failed rule "
                        f"{state.rule_id}"
                    )

        if seen_rule_ids != set(profile_rules):
            raise ValueError(
                "Every profile rule must have "
                "exactly one execution state"
            )

        object.__setattr__(
            self,
            "rule_states",
            states,
        )

    def _validate_rule_state_timestamps(
        self,
        state: RuleExecutionState,
    ) -> None:
        """Validate rule timestamps within the session."""

        if state.updated_at < self.created_at:
            raise ValueError(
                "Rule update cannot precede "
                "session creation"
            )

        if state.updated_at > self.updated_at:
            raise ValueError(
                "Rule update cannot follow "
                "session update"
            )

        if state.attempted_at is not None:

            if self.started_at is None:
                raise ValueError(
                    "Rule attempt requires "
                    "a started session"
                )

            if state.attempted_at < self.started_at:
                raise ValueError(
                    "Rule attempt cannot precede "
                    "session start"
                )

            if (
                self.ended_at is not None
                and state.attempted_at > self.ended_at
            ):
                raise ValueError(
                    "Rule attempt cannot follow "
                    "session end"
                )

    def _validate_inhibited_zones(self) -> None:
        """Validate and normalize inhibited zones."""

        if not isinstance(
            self.inhibited_zone_ids,
            (list, tuple),
        ):
            raise ValueError(
                "Inhibited zones must be a list or tuple"
            )

        zones = tuple(self.inhibited_zone_ids)

        seen_zone_ids: set[int] = set()

        for zone_id in zones:

            _validate_zone_id(zone_id)

            if zone_id in seen_zone_ids:
                raise ValueError(
                    f"Duplicate inhibited zone: {zone_id}"
                )

            seen_zone_ids.add(zone_id)

        object.__setattr__(
            self,
            "inhibited_zone_ids",
            zones,
        )

    @property
    def is_terminal(self) -> bool:
        """Return whether the session has ended."""

        return self.status in (
            SessionStatus.COMPLETED,
            SessionStatus.ABORTED,
            SessionStatus.FAULT,
        )

    def get_rule_state(
        self,
        rule_id: str,
    ) -> RuleExecutionState:
        """Return the execution state of a profile rule."""

        _validate_non_empty_string(
            rule_id,
            "Rule ID",
        )

        for state in self.rule_states:

            if state.rule_id == rule_id:
                return state

        raise ValueError(
            f"Unknown rule ID: {rule_id}"
        )

    def is_zone_inhibited(
        self,
        zone_id: int,
    ) -> bool:
        """Return whether automatic restart is inhibited."""

        _validate_zone_id(zone_id)

        return zone_id in self.inhibited_zone_ids
