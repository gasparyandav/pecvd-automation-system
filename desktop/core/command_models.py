
"""Immutable command models for PECVD supervisory automation."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from desktop.core.factory_program_models import FactoryProgram


VALID_ZONE_IDS = (1, 2, 3)

MIN_SELECTABLE_STEP = 1
MAX_SELECTABLE_STEP = 30


def _validate_non_empty_string(
    value: object,
    name: str,
) -> None:
    """Validate a non-empty string."""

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


def _validate_zone_id(zone_id: object) -> None:
    """Validate a strict zone identifier."""

    if (
        type(zone_id) is not int
        or zone_id not in VALID_ZONE_IDS
    ):
        raise ValueError(
            "Zone ID must be 1, 2, or 3"
        )


def _validate_step_number(
    step_number: object,
) -> None:
    """Validate a selectable factory step number."""

    if (
        type(step_number) is not int
        or not (
            MIN_SELECTABLE_STEP
            <= step_number
            <= MAX_SELECTABLE_STEP
        )
    ):
        raise ValueError(
            "Step number must be an integer "
            "between 1 and 30"
        )


class CommandType(Enum):
    """Supported logical device commands."""

    HEATING = "heating"
    HOLD = "hold"
    STOP = "stop"
    SELECT_STEP = "select_step"
    WRITE_PROGRAM = "write_program"


class CommandSource(Enum):
    """Origin of a command request."""

    MANUAL = "manual"
    AUTOMATION = "automation"
    SYSTEM = "system"


class CommandStatus(Enum):
    """Lifecycle status of a command."""

    REQUESTED = "requested"
    VALIDATED = "validated"
    SENT = "sent"
    AWAITING_CONFIRMATION = "awaiting_confirmation"

    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    FAILED = "failed"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class CommandRequest:
    """Immutable request for a single-zone operation.

    A valid request describes an operation.

    It does not authorize the operation, confirm device
    capabilities, or guarantee that execution is safe.
    """

    command_id: str
    command_type: CommandType
    source: CommandSource
    zone_id: int
    requested_at: datetime

    session_id: str | None = None
    step_number: int | None = None
    program: FactoryProgram | None = None

    def __post_init__(self) -> None:

        _validate_non_empty_string(
            self.command_id,
            "Command ID",
        )

        if not isinstance(
            self.command_type,
            CommandType,
        ):
            raise ValueError(
                "Command type must be a CommandType"
            )

        if not isinstance(
            self.source,
            CommandSource,
        ):
            raise ValueError(
                "Command source must be a CommandSource"
            )

        _validate_zone_id(self.zone_id)

        _validate_timestamp(
            self.requested_at,
            "Request timestamp",
        )

        self._validate_session()
        self._validate_parameters()

    def _validate_session(self) -> None:
        """Validate command session association."""

        if self.session_id is not None:
            _validate_non_empty_string(
                self.session_id,
                "Session ID",
            )

        if (
            self.source is CommandSource.AUTOMATION
            and self.session_id is None
        ):
            raise ValueError(
                "Automation commands require a session ID"
            )

    def _validate_parameters(self) -> None:
        """Validate command-specific parameters."""

        if self.command_type is CommandType.SELECT_STEP:

            _validate_step_number(
                self.step_number,
            )

        elif self.step_number is not None:

            raise ValueError(
                "Step number is only allowed "
                "for SELECT_STEP commands"
            )

        if self.command_type is CommandType.WRITE_PROGRAM:

            if not isinstance(
                self.program,
                FactoryProgram,
            ):
                raise ValueError(
                    "WRITE_PROGRAM requires "
                    "a FactoryProgram object"
                )

            if self.program.zone_id != self.zone_id:
                raise ValueError(
                    "Program zone must match "
                    "command zone"
                )

        elif self.program is not None:

            raise ValueError(
                "Program is only allowed "
                "for WRITE_PROGRAM commands"
            )


@dataclass(frozen=True)
class CommandResult:
    """Immutable representation of a command outcome.

    CONFIRMED requires a reference to confirmation evidence.

    UNKNOWN represents an unresolved outcome and must not
    be interpreted as success or definite failure.

    Evidence verification and lifecycle transitions are
    responsibilities of the Command Manager.
    """

    request: CommandRequest
    status: CommandStatus
    updated_at: datetime

    message: str | None = None
    confirmation_snapshot_id: str | None = None

    def __post_init__(self) -> None:

        if not isinstance(
            self.request,
            CommandRequest,
        ):
            raise ValueError(
                "Request must be a CommandRequest"
            )

        if not isinstance(
            self.status,
            CommandStatus,
        ):
            raise ValueError(
                "Status must be a CommandStatus"
            )

        _validate_timestamp(
            self.updated_at,
            "Result timestamp",
        )

        if self.updated_at < self.request.requested_at:
            raise ValueError(
                "Result timestamp cannot precede "
                "request timestamp"
            )

        if self.message is not None:
            _validate_non_empty_string(
                self.message,
                "Result message",
            )

        self._validate_confirmation()
        self._validate_reason()

    def _validate_confirmation(self) -> None:
        """Validate the confirmation evidence reference."""

        if self.status is CommandStatus.CONFIRMED:

            _validate_non_empty_string(
                self.confirmation_snapshot_id,
                "Confirmation snapshot ID",
            )

        elif self.confirmation_snapshot_id is not None:

            raise ValueError(
                "Confirmation snapshot ID is only "
                "allowed for CONFIRMED results"
            )

    def _validate_reason(self) -> None:
        """Require explanations for unsuccessful outcomes."""

        if self.status in (
            CommandStatus.REJECTED,
            CommandStatus.FAILED,
            CommandStatus.UNKNOWN,
        ):

            _validate_non_empty_string(
                self.message,
                "Result reason",
            )

    @property
    def is_successful(self) -> bool:
        """Return whether the command is confirmed."""

        return self.status is CommandStatus.CONFIRMED

    @property
    def is_terminal(self) -> bool:
        """Return whether the outcome is resolved."""

        return self.status in (
            CommandStatus.CONFIRMED,
            CommandStatus.REJECTED,
            CommandStatus.FAILED,
        )

    @property
    def requires_reconciliation(self) -> bool:
        """Return whether an uncertain outcome needs resolution."""

        return self.status is CommandStatus.UNKNOWN
