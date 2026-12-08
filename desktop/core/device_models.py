
"""Immutable device observation models for PECVD automation."""

import math

from dataclasses import dataclass, fields
from datetime import datetime
from enum import Enum
from typing import Generic, TypeVar


T = TypeVar("T")

VALID_ZONE_IDS = (1, 2, 3)

MIN_OBSERVED_STEP = 0
MAX_OBSERVED_STEP = 30


def _validate_zone_id(zone_id: object) -> None:
    """Validate a strict zone identifier."""

    if (
        type(zone_id) is not int
        or zone_id not in VALID_ZONE_IDS
    ):
        raise ValueError("Zone ID must be 1, 2, or 3")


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


def _validate_finite_number(
    value: object,
    name: str,
) -> None:
    """Validate a finite numeric observation."""

    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
    ):
        raise ValueError(
            f"{name} must be a finite number"
        )

    try:
        is_finite = math.isfinite(value)
    except OverflowError:
        is_finite = False

    if not is_finite:
        raise ValueError(
            f"{name} must be a finite number"
        )


def _validate_non_empty_string(
    value: object,
    name: str,
) -> None:
    """Validate a non-empty string."""

    if (
        not isinstance(value, str)
        or not value.strip()
    ):
        raise ValueError(
            f"{name} must be a non-empty string"
        )


class FactoryMode(Enum):
    """Observed factory operating mode."""

    STOPPED = "stopped"
    HEATING = "heating"
    HOLD = "hold"
    UNKNOWN = "unknown"


class ConnectionStatus(Enum):
    """Communication state of the device."""

    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    DEGRADED = "degraded"


class DataQuality(Enum):
    """Quality of an individual observation."""

    VALID = "valid"
    STALE = "stale"
    INVALID = "invalid"
    UNAVAILABLE = "unavailable"


def _is_immutable_value(value: object) -> bool:
    """Check supported immutable observation values."""

    if value is None:
        return True

    if type(value) in (
        bool,
        int,
        float,
        str,
        bytes,
    ):
        return True

    if isinstance(value, FactoryMode):
        return True

    if type(value) is tuple:
        return all(
            _is_immutable_value(item)
            for item in value
        )

    return False


@dataclass(frozen=True)
class Observation(Generic[T]):
    """An observed value with timestamp and quality.

    VALID does not mean that the equipment is safe.
    It means the observation is considered valid data.
    """

    value: T | None
    observed_at: datetime | None
    quality: DataQuality

    def __post_init__(self) -> None:

        if not isinstance(self.quality, DataQuality):
            raise ValueError(
                "Quality must be a DataQuality value"
            )

        if self.observed_at is not None:
            _validate_timestamp(
                self.observed_at,
                "Observation timestamp",
            )

        if not _is_immutable_value(self.value):
            raise ValueError(
                "Observation value must be immutable"
            )

        if self.quality in (
            DataQuality.VALID,
            DataQuality.STALE,
        ):

            if self.value is None:
                raise ValueError(
                    "Valid and stale observations "
                    "require a value"
                )

            if self.observed_at is None:
                raise ValueError(
                    "Valid and stale observations "
                    "require a timestamp"
                )

        elif self.quality is DataQuality.UNAVAILABLE:

            if self.value is not None:
                raise ValueError(
                    "Unavailable observations "
                    "must not contain a value"
                )

    @property
    def is_valid(self) -> bool:
        """Return whether the observation is marked valid.

        Freshness and equipment safety must be checked
        separately by application services.
        """

        return self.quality is DataQuality.VALID


def _validate_observation(
    observation: object,
    name: str,
) -> None:
    """Require an Observation object."""

    if not isinstance(observation, Observation):
        raise ValueError(
            f"{name} must be an Observation"
        )


def _has_usable_value(
    observation: Observation,
) -> bool:
    """Return whether a value requires typed validation.

    Stale values are validated for display and history,
    but must not authorize automation actions.
    """

    return observation.quality in (
        DataQuality.VALID,
        DataQuality.STALE,
    )


def _validate_temperature_observation(
    observation: Observation,
    name: str,
) -> None:
    """Validate temperature data without clamping it."""

    _validate_observation(observation, name)

    if _has_usable_value(observation):
        _validate_finite_number(
            observation.value,
            name,
        )


def _validate_step_observation(
    observation: Observation,
) -> None:
    """Validate an observed factory step number."""

    _validate_observation(
        observation,
        "Current step",
    )

    if not _has_usable_value(observation):
        return

    value = observation.value

    if (
        type(value) is not int
        or not (
            MIN_OBSERVED_STEP
            <= value
            <= MAX_OBSERVED_STEP
        )
    ):
        raise ValueError(
            "Observed step must be an integer "
            "between 0 and 30"
        )


def _validate_elapsed_observation(
    observation: Observation,
) -> None:
    """Validate elapsed factory step time."""

    _validate_observation(
        observation,
        "Elapsed step time",
    )

    if not _has_usable_value(observation):
        return

    _validate_finite_number(
        observation.value,
        "Elapsed step time",
    )

    if observation.value < 0:
        raise ValueError(
            "Elapsed step time cannot be negative"
        )


def _validate_mode_observation(
    observation: Observation,
) -> None:
    """Validate an observed factory mode."""

    _validate_observation(
        observation,
        "Factory mode",
    )

    if not _has_usable_value(observation):
        return

    if not isinstance(
        observation.value,
        FactoryMode,
    ):
        raise ValueError(
            "Observed mode must be a FactoryMode"
        )


def _validate_program_id_observation(
    observation: Observation,
) -> None:
    """Validate observed program identification."""

    _validate_observation(
        observation,
        "Program ID",
    )

    if _has_usable_value(observation):
        _validate_non_empty_string(
            observation.value,
            "Program ID",
        )


def _validate_fault_codes_observation(
    observation: Observation,
) -> None:
    """Validate immutable fault-code collections."""

    _validate_observation(
        observation,
        "Fault codes",
    )

    if not _has_usable_value(observation):
        return

    if not isinstance(
        observation.value,
        tuple,
    ):
        raise ValueError(
            "Fault codes must be a tuple"
        )

    for code in observation.value:
        _validate_non_empty_string(
            code,
            "Fault code",
        )


@dataclass(frozen=True)
class ZoneSnapshot:
    """Observed state of one independent temperature zone."""

    zone_id: int

    measured_temperature: Observation[float]
    target_temperature: Observation[float]

    current_step: Observation[int]
    elapsed_step_seconds: Observation[float]

    mode: Observation[FactoryMode]

    program_id: Observation[str]
    fault_codes: Observation[tuple[str, ...]]

    def __post_init__(self) -> None:

        _validate_zone_id(self.zone_id)

        _validate_temperature_observation(
            self.measured_temperature,
            "Measured temperature",
        )

        _validate_temperature_observation(
            self.target_temperature,
            "Target temperature",
        )

        _validate_step_observation(
            self.current_step,
        )

        _validate_elapsed_observation(
            self.elapsed_step_seconds,
        )

        _validate_mode_observation(
            self.mode,
        )

        _validate_program_id_observation(
            self.program_id,
        )

        _validate_fault_codes_observation(
            self.fault_codes,
        )


@dataclass(frozen=True)
class DeviceCapabilities:
    """Capabilities exposed by a device implementation.

    Capabilities are disabled by default.

    A supported capability does not automatically
    authorize an operation.
    """

    can_read_program: bool = False
    can_write_program: bool = False

    can_heat: bool = False
    can_hold: bool = False
    can_stop: bool = False

    can_select_step: bool = False
    can_global_control: bool = False

    can_read_pressure: bool = False
    can_read_faults: bool = False

    def __post_init__(self) -> None:

        for field in fields(self):

            value = getattr(
                self,
                field.name,
            )

            if type(value) is not bool:
                raise ValueError(
                    f"{field.name} must be a boolean"
                )


@dataclass(frozen=True)
class DeviceSnapshot:
    """Immutable observation of the complete PECVD device.

    Pressure is expressed in pascals.

    The snapshot timestamp represents the collection time.
    Individual observations retain their own timestamps.
    """

    snapshot_id: str
    observed_at: datetime

    zones: tuple[ZoneSnapshot, ...]

    pressure: Observation[float]

    connection_status: ConnectionStatus

    capabilities: DeviceCapabilities

    def __post_init__(self) -> None:

        _validate_non_empty_string(
            self.snapshot_id,
            "Snapshot ID",
        )

        _validate_timestamp(
            self.observed_at,
            "Snapshot timestamp",
        )

        if not isinstance(
            self.connection_status,
            ConnectionStatus,
        ):
            raise ValueError(
                "Connection status must be "
                "a ConnectionStatus value"
            )

        if not isinstance(
            self.capabilities,
            DeviceCapabilities,
        ):
            raise ValueError(
                "Capabilities must be "
                "a DeviceCapabilities object"
            )

        if not isinstance(
            self.zones,
            (list, tuple),
        ):
            raise ValueError(
                "Zones must be a list or tuple"
            )

        immutable_zones = tuple(self.zones)

        if len(immutable_zones) != len(VALID_ZONE_IDS):
            raise ValueError(
                "Device snapshot must contain "
                "exactly three zones"
            )

        for zone in immutable_zones:

            if not isinstance(zone, ZoneSnapshot):
                raise ValueError(
                    "All zones must be "
                    "ZoneSnapshot objects"
                )

        zone_ids = {
            zone.zone_id
            for zone in immutable_zones
        }

        if zone_ids != set(VALID_ZONE_IDS):
            raise ValueError(
                "Device snapshot must contain "
                "zones 1, 2, and 3 exactly once"
            )

        _validate_observation(
            self.pressure,
            "Pressure",
        )

        if _has_usable_value(self.pressure):

            _validate_finite_number(
                self.pressure.value,
                "Pressure",
            )

            if self.pressure.value < 0:
                raise ValueError(
                    "Pressure cannot be negative"
                )

        object.__setattr__(
            self,
            "zones",
            immutable_zones,
        )

    def get_zone(
        self,
        zone_id: int,
    ) -> ZoneSnapshot:
        """Return the snapshot of the requested zone."""

        _validate_zone_id(zone_id)

        for zone in self.zones:

            if zone.zone_id == zone_id:
                return zone

        raise ValueError(
            f"Zone {zone_id} is unavailable"
        )
