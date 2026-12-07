
import math
from dataclasses import dataclass
from enum import Enum

from desktop.core.recipe_models import (
    ProcessRecipe,
    StepType,
)
from desktop.core.recipe_validator import RecipeValidator
from desktop.core.condition_engine import ConditionEngine


class ProcessStatus(Enum):
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    ABORTED = "aborted"
    FAULT = "fault"


class ZoneStatus(Enum):
    IDLE = "idle"
    WAITING = "waiting"
    RUNNING = "running"
    COMPLETED = "completed"
    PAUSED = "paused"
    ABORTED = "aborted"
    FAULT = "fault"


@dataclass
class ZoneExecutionState:
    zone_id: int
    current_step_index: int = 0
    current_step_id: str | None = None
    status: ZoneStatus = ZoneStatus.IDLE
    elapsed_seconds: float = 0.0


class RecipeExecutionEngine:

    def __init__(self):
        self.status = ProcessStatus.IDLE
        self.recipe: ProcessRecipe | None = None
        self.zone_states: dict[int, ZoneExecutionState] = {}

        self.validator = RecipeValidator()
        self.condition_engine = ConditionEngine()

        self.completed_steps = set()
        self.manual_confirmed_zones = set()

    def start(self, recipe: ProcessRecipe):

        if self.status == ProcessStatus.RUNNING:
            raise RuntimeError("A recipe is already running")

        if self.status == ProcessStatus.PAUSED:
            raise RuntimeError(
                "A paused recipe must be resumed or stopped"
            )

        result = self.validator.validate(recipe)

        if not result.is_valid:
            raise ValueError(
                "Invalid recipe: " + "; ".join(result.errors)
            )

        self.recipe = recipe
        self.zone_states = {}
        self.completed_steps = set()
        self.manual_confirmed_zones = set()

        for zone in recipe.zones:
            first_step = zone.steps[0]

            self.zone_states[zone.zone_id] = ZoneExecutionState(
                zone_id=zone.zone_id,
                current_step_index=0,
                current_step_id=first_step.step_id,
                status=ZoneStatus.RUNNING,
            )

        self.status = ProcessStatus.RUNNING

    def tick(self, temperatures, elapsed_seconds=1.0):

        if self.status != ProcessStatus.RUNNING:
            return

        if (
            isinstance(elapsed_seconds, bool)
            or not isinstance(elapsed_seconds, (int, float))
            or not math.isfinite(elapsed_seconds)
            or elapsed_seconds < 0
        ):
            raise ValueError(
                "Elapsed time must be a finite non-negative number"
            )

        if not isinstance(temperatures, dict):
            raise ValueError("Temperatures must be a dictionary")

        for zone_id, temperature in temperatures.items():
            if (
                isinstance(temperature, bool)
                or not isinstance(temperature, (int, float))
                or not math.isfinite(temperature)
                or temperature < 0
            ):
                raise ValueError(
                    f"Invalid temperature for zone {zone_id}"
                )

        completed_zones = {
            zone_id
            for zone_id, state in self.zone_states.items()
            if state.status == ZoneStatus.COMPLETED
        }

        for zone_recipe in self.recipe.zones:

            state = self.zone_states[zone_recipe.zone_id]

            if state.status != ZoneStatus.RUNNING:
                continue

            step = zone_recipe.steps[state.current_step_index]

            if step.step_type == StepType.COMPLETE:
                self._complete_zone(zone_recipe, state)
                continue

            if step.step_type == StepType.HEAT:

                measured_temperature = temperatures.get(
                    zone_recipe.zone_id
                )

                if measured_temperature is None:
                    continue

                if measured_temperature >= step.target_temperature:
                    self._advance_step(zone_recipe, state)

            elif step.step_type == StepType.HOLD:

                state.elapsed_seconds += elapsed_seconds

                if step.completion_condition is None:
                    continue

                condition_met = self.condition_engine.evaluate(
                    step.completion_condition,
                    temperatures=temperatures,
                    completed_zones=completed_zones,
                    completed_steps=self.completed_steps,
                    elapsed_seconds=state.elapsed_seconds,
                    manual_confirmed_zones=self.manual_confirmed_zones,
                )

                if condition_met:
                    self._advance_step(zone_recipe, state)

        if all(
            state.status == ZoneStatus.COMPLETED
            for state in self.zone_states.values()
        ):
            self.status = ProcessStatus.COMPLETED

    def _advance_step(self, zone_recipe, state):

        current_step = zone_recipe.steps[state.current_step_index]

        self.completed_steps.add(
            (zone_recipe.zone_id, current_step.step_id)
        )

        state.current_step_index += 1

        next_step = zone_recipe.steps[state.current_step_index]

        state.current_step_id = next_step.step_id

        state.elapsed_seconds = 0.0

    def _complete_zone(self, zone_recipe, state):

        current_step = zone_recipe.steps[state.current_step_index]

        self.completed_steps.add(
            (zone_recipe.zone_id, current_step.step_id)
        )

        state.status = ZoneStatus.COMPLETED

    def pause(self):

        if self.status != ProcessStatus.RUNNING:
            raise RuntimeError(
                "Only a running recipe can be paused"
            )

        self.status = ProcessStatus.PAUSED

        for state in self.zone_states.values():

            if state.status in (
                ZoneStatus.RUNNING,
                ZoneStatus.WAITING,
            ):
                state.status = ZoneStatus.PAUSED

    def resume(self):

        if self.status != ProcessStatus.PAUSED:
            raise RuntimeError(
                "Only a paused recipe can be resumed"
            )

        self.status = ProcessStatus.RUNNING

        for state in self.zone_states.values():

            if state.status == ZoneStatus.PAUSED:
                state.status = ZoneStatus.RUNNING

    def stop(self):

        if self.status not in (
            ProcessStatus.RUNNING,
            ProcessStatus.PAUSED,
        ):
            raise RuntimeError(
                "Only a running or paused recipe can be stopped"
            )

        self.status = ProcessStatus.ABORTED

        for state in self.zone_states.values():

            if state.status not in (
                ZoneStatus.COMPLETED,
                ZoneStatus.FAULT,
            ):
                state.status = ZoneStatus.ABORTED
