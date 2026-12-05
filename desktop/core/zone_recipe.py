from dataclasses import dataclass
from enum import Enum


class StartMode(Enum):
    IMMEDIATE = "immediate"
    TEMPERATURE_REACHED = "temperature_reached"
    HOLD_COMPLETED = "hold_completed"


class HoldEndMode(Enum):
    SAME_ZONE_REACHES_TEMPERATURE = "same_zone_reaches_temperature"
    OTHER_ZONE_REACHES_TEMPERATURE = "other_zone_reaches_temperature"
    MANUAL = "manual"


@dataclass
class StartCondition:
    mode: StartMode
    source_zone: int | None = None
    temperature: float | None = None


@dataclass
class HoldEndCondition:
    mode: HoldEndMode
    source_zone: int | None = None
    temperature: float | None = None


@dataclass
class ZoneRecipe:
    zone_id: int

    heating_temperature: float
    heating_rate: float

    hold_temperature: float

    start_condition: StartCondition
    hold_end_condition: HoldEndCondition

    def __post_init__(self):
        if self.zone_id not in (1, 2, 3):
            raise ValueError("Zone ID must be 1, 2, or 3")

        if self.heating_temperature < 0:
            raise ValueError("Heating temperature cannot be negative")

        if self.heating_rate <= 0:
            raise ValueError("Heating rate must be greater than zero")

        if self.hold_temperature < 0:
            raise ValueError("Hold temperature cannot be negative")

        if self.hold_temperature > self.heating_temperature:
            raise ValueError(
                "Hold temperature cannot be higher than heating temperature "
                "when passive cooling is used"
            )

        self._validate_start_condition()
        self._validate_hold_end_condition()

    def _validate_start_condition(self):
        condition = self.start_condition

        if condition.mode == StartMode.IMMEDIATE:
            return

        if condition.source_zone not in (1, 2, 3):
            raise ValueError("A valid source zone is required")

        if condition.source_zone == self.zone_id:
            raise ValueError("A zone cannot depend on itself")

        if condition.mode == StartMode.TEMPERATURE_REACHED:
            if condition.temperature is None or condition.temperature < 0:
                raise ValueError("A valid start temperature is required")

        elif condition.mode == StartMode.HOLD_COMPLETED:
            if condition.temperature is not None:
                raise ValueError(
                    "Hold completion does not require a temperature"
                )

    def _validate_hold_end_condition(self):
        condition = self.hold_end_condition

        if condition.mode == HoldEndMode.MANUAL:
            return

        if condition.mode == HoldEndMode.SAME_ZONE_REACHES_TEMPERATURE:
            if condition.source_zone is not None:
                raise ValueError(
                    "Same-zone condition does not need a source zone"
                )

        elif condition.mode == HoldEndMode.OTHER_ZONE_REACHES_TEMPERATURE:
            if condition.source_zone not in (1, 2, 3):
                raise ValueError("A valid source zone is required")

            if condition.source_zone == self.zone_id:
                raise ValueError("Use same-zone mode for this zone")

        if condition.temperature is None or condition.temperature < 0:
            raise ValueError("A valid hold-end temperature is required")