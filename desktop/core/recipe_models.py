
import math
from dataclasses import dataclass, field
from enum import Enum


class StepType(Enum):
    HEAT = "heat"
    HOLD = "hold"
    COOL = "cool"
    WAIT = "wait"
    COMPLETE = "complete"


class ConditionType(Enum):
    TEMPERATURE_AT_OR_ABOVE = "temperature_at_or_above"
    TEMPERATURE_AT_OR_BELOW = "temperature_at_or_below"
    ZONE_COMPLETED = "zone_completed"
    STEP_COMPLETED = "step_completed"
    TIME_ELAPSED = "time_elapsed"
    MANUAL_CONFIRMATION = "manual_confirmation"


class ConditionOperator(Enum):
    AND = "and"
    OR = "or"


class WaitingBehavior(Enum):
    MAINTAIN_PREVIOUS_TARGET = "maintain_previous_target"
    HEATER_OFF = "heater_off"


def validate_finite_number(value, name):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
    ):
        raise ValueError(f"{name} must be a finite number")


@dataclass
class Condition:
    condition_type: ConditionType
    zone_id: int | None = None
    temperature: float | None = None
    step_id: str | None = None
    duration_seconds: float | None = None

    def __post_init__(self):
        if not isinstance(self.condition_type, ConditionType):
            raise ValueError("Invalid condition type")

        if self.condition_type in (
            ConditionType.TEMPERATURE_AT_OR_ABOVE,
            ConditionType.TEMPERATURE_AT_OR_BELOW,
        ):
            if self.zone_id not in (1, 2, 3):
                raise ValueError("A valid zone ID is required")

            validate_finite_number(self.temperature, "Temperature")

            if self.temperature < 0:
                raise ValueError("Temperature cannot be negative")

        elif self.condition_type == ConditionType.ZONE_COMPLETED:
            if self.zone_id not in (1, 2, 3):
                raise ValueError("A valid zone ID is required")

        elif self.condition_type == ConditionType.STEP_COMPLETED:
            if self.zone_id not in (1, 2, 3):
                raise ValueError("A valid zone ID is required")

            if not isinstance(self.step_id, str) or not self.step_id.strip():
                raise ValueError("A valid step ID is required")

        elif self.condition_type == ConditionType.TIME_ELAPSED:
            validate_finite_number(
                self.duration_seconds,
                "Duration",
            )

            if self.duration_seconds < 0:
                raise ValueError("Duration cannot be negative")


@dataclass
class ConditionGroup:
    operator: ConditionOperator
    conditions: list["Condition | ConditionGroup"] = field(
        default_factory=list
    )

    def __post_init__(self):
        if not isinstance(self.operator, ConditionOperator):
            raise ValueError("Invalid condition operator")

        if not self.conditions:
            raise ValueError("Condition group cannot be empty")

        for condition in self.conditions:
            if not isinstance(condition, (Condition, ConditionGroup)):
                raise ValueError("Invalid item in condition group")


@dataclass
class RecipeStep:
    step_id: str
    step_type: StepType

    target_temperature: float | None = None
    heating_rate: float | None = None

    start_condition: ConditionGroup | None = None
    completion_condition: ConditionGroup | None = None

    waiting_behavior: WaitingBehavior = (
        WaitingBehavior.MAINTAIN_PREVIOUS_TARGET
    )

    def __post_init__(self):
        if not isinstance(self.step_id, str) or not self.step_id.strip():
            raise ValueError("Step ID cannot be empty")

        if not isinstance(self.step_type, StepType):
            raise ValueError("Invalid step type")

        if not isinstance(self.waiting_behavior, WaitingBehavior):
            raise ValueError("Invalid waiting behavior")

        if self.step_type in (StepType.HEAT, StepType.HOLD, StepType.COOL):
            validate_finite_number(
                self.target_temperature,
                "Target temperature",
            )

            if self.target_temperature < 0:
                raise ValueError("Target temperature cannot be negative")

        if self.step_type in (StepType.HEAT, StepType.HOLD):
            validate_finite_number(self.heating_rate, "Heating rate")

            if self.heating_rate <= 0:
                raise ValueError("Heating rate must be greater than zero")

        if self.step_type == StepType.WAIT:
            if self.completion_condition is None:
                raise ValueError("WAIT requires a completion condition")

        if self.start_condition is not None:
            if not isinstance(self.start_condition, ConditionGroup):
                raise ValueError("Invalid start condition")

        if self.completion_condition is not None:
            if not isinstance(self.completion_condition, ConditionGroup):
                raise ValueError("Invalid completion condition")


@dataclass
class ZoneRecipe:
    zone_id: int
    steps: list[RecipeStep]

    def __post_init__(self):
        if self.zone_id not in (1, 2, 3):
            raise ValueError("Zone ID must be 1, 2, or 3")

        if not self.steps:
            raise ValueError("Zone recipe must contain at least one step")

        step_ids = [step.step_id for step in self.steps]

        if len(step_ids) != len(set(step_ids)):
            raise ValueError("Step IDs must be unique within a zone")

        if not all(isinstance(step, RecipeStep) for step in self.steps):
            raise ValueError("All steps must be RecipeStep objects")

        if self.steps[-1].step_type != StepType.COMPLETE:
            raise ValueError("Zone recipe must end with COMPLETE")

        if any(
            step.step_type == StepType.COMPLETE
            for step in self.steps[:-1]
        ):
            raise ValueError("COMPLETE must be the last step")


@dataclass
class ProcessRecipe:
    zones: list[ZoneRecipe]

    def __post_init__(self):
        if not self.zones:
            raise ValueError("Process recipe cannot be empty")

        zone_ids = [zone.zone_id for zone in self.zones]

        if len(zone_ids) != len(set(zone_ids)):
            raise ValueError("Duplicate zone IDs are not allowed")

        if not all(isinstance(zone, ZoneRecipe) for zone in self.zones):
            raise ValueError("All zones must be ZoneRecipe objects")
