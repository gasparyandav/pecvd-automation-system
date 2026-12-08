
"""Domain models for PECVD factory temperature programs."""

import math
from dataclasses import dataclass
from enum import Enum


MIN_PROGRAM_POINTS = 2
MAX_PROGRAM_POINTS = 30

MIN_TEMPERATURE = 0.0
MAX_TEMPERATURE = 1100.0

VALID_ZONE_IDS = (1, 2, 3)


def _validate_integer(value, name):
    """Validate a strict integer value."""

    if type(value) is not int:
        raise ValueError(f"{name} must be an integer")


def _validate_finite_number(value, name):
    """Validate a finite numeric value."""

    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
    ):
        raise ValueError(f"{name} must be a finite number")

    try:
        is_finite = math.isfinite(value)
    except OverflowError:
        is_finite = False

    if not is_finite:
        raise ValueError(f"{name} must be a finite number")


def _validate_non_empty_string(value, name):
    """Validate a non-empty string."""

    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


class TransitionType(Enum):
    """Planned temperature transition categories."""

    HEATING = "heating"
    MAINTENANCE = "maintenance"
    PASSIVE_COOLING = "passive_cooling"


@dataclass(frozen=True)
class ProgramPoint:
    """A temperature point in a factory program.

    The duration belongs to the transition from this point
    to the next point.

    None represents the final point in the application model.
    It does not represent a verified factory termination code.
    """

    point_number: int
    temperature: float
    duration_to_next_minutes: float | None

    def __post_init__(self):
        _validate_integer(
            self.point_number,
            "Point number",
        )

        if not 1 <= self.point_number <= MAX_PROGRAM_POINTS:
            raise ValueError(
                f"Point number must be between "
                f"1 and {MAX_PROGRAM_POINTS}"
            )

        _validate_finite_number(
            self.temperature,
            "Temperature",
        )

        if not (
            MIN_TEMPERATURE
            <= self.temperature
            <= MAX_TEMPERATURE
        ):
            raise ValueError(
                f"Temperature must be between "
                f"{MIN_TEMPERATURE} and "
                f"{MAX_TEMPERATURE} degrees Celsius"
            )

        if self.duration_to_next_minutes is not None:

            _validate_finite_number(
                self.duration_to_next_minutes,
                "Duration",
            )

            if self.duration_to_next_minutes <= 0:
                raise ValueError(
                    "Duration must be greater than zero"
                )


@dataclass(frozen=True)
class ProgramTransition:
    """A planned transition between two adjacent points."""

    start_point: ProgramPoint
    end_point: ProgramPoint

    def __post_init__(self):

        if not isinstance(self.start_point, ProgramPoint):
            raise ValueError(
                "Start point must be a ProgramPoint"
            )

        if not isinstance(self.end_point, ProgramPoint):
            raise ValueError(
                "End point must be a ProgramPoint"
            )

        if (
            self.end_point.point_number
            != self.start_point.point_number + 1
        ):
            raise ValueError(
                "Transition points must be adjacent"
            )

        if self.start_point.duration_to_next_minutes is None:
            raise ValueError(
                "Transition requires an outgoing duration"
            )

        if not math.isfinite(self.nominal_rate):
            raise ValueError(
                "Nominal transition rate must be finite"
            )

    @property
    def step_number(self) -> int:
        """Return the one-based factory step number."""

        return self.start_point.point_number

    @property
    def duration_minutes(self) -> float:
        """Return the planned transition duration."""

        duration = self.start_point.duration_to_next_minutes

        if duration is None:
            raise ValueError(
                "Transition duration is unavailable"
            )

        return duration

    @property
    def temperature_difference(self) -> float:
        """Return the signed temperature difference."""

        return (
            self.end_point.temperature
            - self.start_point.temperature
        )

    @property
    def transition_type(self) -> TransitionType:
        """Classify the planned temperature transition."""

        if self.temperature_difference > 0:
            return TransitionType.HEATING

        if self.temperature_difference < 0:
            return TransitionType.PASSIVE_COOLING

        return TransitionType.MAINTENANCE

    @property
    def nominal_rate(self) -> float:
        """Return the nominal rate in degrees Celsius/minute.

        This is a planned mathematical rate, not a verified
        physical heating or cooling capability.
        """

        return (
            self.temperature_difference
            / self.duration_minutes
        )


@dataclass(frozen=True)
class FactoryProgram:
    """An immutable, versioned factory temperature program."""

    program_id: str
    name: str
    version: int
    zone_id: int
    points: tuple[ProgramPoint, ...]
    equipment_model: str

    def __post_init__(self):

        _validate_non_empty_string(
            self.program_id,
            "Program ID",
        )

        _validate_non_empty_string(
            self.name,
            "Program name",
        )

        _validate_non_empty_string(
            self.equipment_model,
            "Equipment model",
        )

        _validate_integer(
            self.version,
            "Program version",
        )

        if self.version <= 0:
            raise ValueError(
                "Program version must be greater than zero"
            )

        _validate_integer(
            self.zone_id,
            "Zone ID",
        )

        if self.zone_id not in VALID_ZONE_IDS:
            raise ValueError(
                "Zone ID must be 1, 2, or 3"
            )

        if not isinstance(self.points, (list, tuple)):
            raise ValueError(
                "Program points must be a list or tuple"
            )

        immutable_points = tuple(self.points)

        if not (
            MIN_PROGRAM_POINTS
            <= len(immutable_points)
            <= MAX_PROGRAM_POINTS
        ):
            raise ValueError(
                f"Program must contain between "
                f"{MIN_PROGRAM_POINTS} and "
                f"{MAX_PROGRAM_POINTS} points"
            )

        for point in immutable_points:

            if not isinstance(point, ProgramPoint):
                raise ValueError(
                    "All program points must be "
                    "ProgramPoint objects"
                )

        for expected_number, point in enumerate(
            immutable_points,
            start=1,
        ):

            if point.point_number != expected_number:
                raise ValueError(
                    "Program point numbers must be "
                    "consecutive and start at 1"
                )

        for point in immutable_points[:-1]:

            if point.duration_to_next_minutes is None:
                raise ValueError(
                    f"Point {point.point_number} "
                    f"requires an outgoing duration"
                )

        final_point = immutable_points[-1]

        if final_point.duration_to_next_minutes is not None:
            raise ValueError(
                "The final point must not have "
                "an outgoing duration"
            )

        object.__setattr__(
            self,
            "points",
            immutable_points,
        )

        # Validate all derived transitions.
        self.transitions

        if not math.isfinite(self.total_duration_minutes):
            raise ValueError(
                "Total planned duration must be finite"
            )

    @property
    def transitions(self) -> tuple[ProgramTransition, ...]:
        """Return transitions between adjacent program points."""

        return tuple(
            ProgramTransition(
                start_point=current_point,
                end_point=next_point,
            )
            for current_point, next_point in zip(
                self.points,
                self.points[1:],
            )
        )

    @property
    def total_duration_minutes(self) -> float:
        """Return the total planned transition duration."""

        return sum(
            transition.duration_minutes
            for transition in self.transitions
        )
