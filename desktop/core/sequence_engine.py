
from enum import Enum

from desktop.core.zone_recipe import (
    ZoneRecipe,
    StartMode,
    HoldEndMode,
)
from desktop.core.event_manager import EventManager
from desktop.communication.simulator import TemperatureSimulator


class ZonePhase(Enum):
    WAITING_TO_START = "waiting_to_start"
    HEATING = "heating"
    WAITING_FOR_HOLD_TEMPERATURE = "waiting_for_hold_temperature"
    INITIAL_HOLD = "initial_hold"
    COMPLETED = "completed"


class SequenceEngine:

    def __init__(self, simulator: TemperatureSimulator):
        self.simulator = simulator
        self.event_manager = EventManager()

        self.recipes = {}
        self.phases = {}
        self.manual_hold_completed = set()

        self.event_ids = {}

    def load_recipes(self, recipes: list[ZoneRecipe]):
        self.recipes = {}
        self.phases = {}
        self.manual_hold_completed = set()
        self.event_ids = {}

        self.event_manager.reset()

        for recipe in recipes:
            if recipe.zone_id in self.recipes:
                raise ValueError(
                    f"Duplicate recipe for Zone {recipe.zone_id}"
                )

            self.recipes[recipe.zone_id] = recipe
            self.phases[recipe.zone_id] = ZonePhase.WAITING_TO_START

    def start(self):
        if not self.recipes:
            raise RuntimeError("No recipes loaded")

        for zone_id, recipe in self.recipes.items():
            if recipe.start_condition.mode == StartMode.IMMEDIATE:
                self._start_heating(zone_id)

    def _start_heating(self, zone_id: int):
        recipe = self.recipes[zone_id]

        self.simulator.set_zone_target(
            zone=zone_id,
            temperature=recipe.heating_temperature,
            rate=recipe.heating_rate,
        )

        self.phases[zone_id] = ZonePhase.HEATING

    def _register_hold_end_event(self, zone_id: int):
        recipe = self.recipes[zone_id]
        condition = recipe.hold_end_condition

        if condition.mode == HoldEndMode.MANUAL:
            return

        if condition.mode == HoldEndMode.SAME_ZONE_REACHES_TEMPERATURE:
            source_zone = zone_id

        elif condition.mode == HoldEndMode.OTHER_ZONE_REACHES_TEMPERATURE:
            source_zone = condition.source_zone

        else:
            return

        event_id = f"zone_{zone_id}_hold_end"

        current_temperature = (
            self.simulator.read_snapshot()["zones"][source_zone][
                "current_temperature"
            ]
        )

        self.event_manager.register_temperature_event(
            event_id=event_id,
            zone_id=source_zone,
            threshold=condition.temperature,
            initial_temperature=current_temperature,
        )

        self.event_ids[zone_id] = event_id

    def complete_hold_manually(self, zone_id: int):
        if self.phases.get(zone_id) != ZonePhase.INITIAL_HOLD:
            raise RuntimeError(
                f"Zone {zone_id} is not in Initial Hold"
            )

        self.manual_hold_completed.add(zone_id)

    def tick(self, elapsed_seconds: float = 1.0):
        self.simulator.update(elapsed_seconds)

        snapshot = self.simulator.read_snapshot()

        temperatures = {
            zone_id: data["current_temperature"]
            for zone_id, data in snapshot["zones"].items()
        }

        # Update registered temperature events.
        self.event_manager.update(temperatures)

        for zone_id, recipe in self.recipes.items():
            phase = self.phases[zone_id]

            if phase == ZonePhase.WAITING_TO_START:
                if self._start_condition_met(recipe, temperatures):
                    self._start_heating(zone_id)

            elif phase == ZonePhase.HEATING:
                if temperatures[zone_id] >= recipe.heating_temperature:

                    self.simulator.set_zone_target(
                        zone=zone_id,
                        temperature=recipe.hold_temperature,
                        rate=recipe.heating_rate,
                    )

                    self.phases[zone_id] = (
                        ZonePhase.WAITING_FOR_HOLD_TEMPERATURE
                    )

            elif phase == ZonePhase.WAITING_FOR_HOLD_TEMPERATURE:
                if temperatures[zone_id] <= recipe.hold_temperature:

                    self.simulator.set_zone_target(
                        zone=zone_id,
                        temperature=recipe.hold_temperature,
                        rate=recipe.heating_rate,
                    )

                    self.phases[zone_id] = ZonePhase.INITIAL_HOLD

                    # Start monitoring the hold-end condition
                    # only after Initial Hold begins.
                    self._register_hold_end_event(zone_id)

            elif phase == ZonePhase.INITIAL_HOLD:
                if self._hold_end_condition_met(zone_id, recipe):
                    self.simulator.stop_zone(zone_id)
                    self.phases[zone_id] = ZonePhase.COMPLETED

    def _start_condition_met(self, recipe, temperatures):
        condition = recipe.start_condition

        if condition.mode == StartMode.IMMEDIATE:
            return True

        if condition.mode == StartMode.TEMPERATURE_REACHED:
            return (
                temperatures[condition.source_zone]
                >= condition.temperature
            )

        if condition.mode == StartMode.HOLD_COMPLETED:
            return (
                self.phases.get(condition.source_zone)
                == ZonePhase.COMPLETED
            )

        return False

    def _hold_end_condition_met(self, zone_id, recipe):
        condition = recipe.hold_end_condition

        if condition.mode == HoldEndMode.MANUAL:
            return zone_id in self.manual_hold_completed

        event_id = self.event_ids.get(zone_id)

        if event_id is None:
            return False

        return self.event_manager.has_event(event_id)

    def get_status(self):
        snapshot = self.simulator.read_snapshot()

        return {
            zone_id: {
                "phase": self.phases[zone_id].value,
                "temperature": snapshot["zones"][zone_id][
                    "current_temperature"
                ],
                "target_temperature": snapshot["zones"][zone_id][
                    "target_temperature"
                ],
                "heater_enabled": snapshot["zones"][zone_id][
                    "enabled"
                ],
            }
            for zone_id in self.recipes
        }
