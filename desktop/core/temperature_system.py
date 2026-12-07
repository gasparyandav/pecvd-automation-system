
import math

from desktop.communication.simulator import TemperatureSimulator
from desktop.core.temperature_controller import TemperatureController


class TemperatureSystem:

    def __init__(self, hysteresis=5.0):

        if (
            isinstance(hysteresis, bool)
            or not isinstance(hysteresis, (int, float))
            or not math.isfinite(hysteresis)
            or hysteresis <= 0
        ):
            raise ValueError("Hysteresis must be a positive finite number")

        self.hysteresis = hysteresis

        self.simulator = TemperatureSimulator()

        self.controller = TemperatureController(
            zone_ids=[1, 2, 3]
        )

    def set_target(self, zone, temperature, heating_rate):
        if zone in self.controller.stopped_zones:
            raise RuntimeError(
                f"Zone {zone} is stopped. Start it before setting a target."
            )

        self.simulator.set_zone_target(
            zone=zone,
            temperature=temperature,
            rate=heating_rate,
        )

    def update(self, elapsed_seconds=1.0):

        snapshot = self.simulator.read_snapshot()

        for zone, data in snapshot["zones"].items():

            heater_on = self.controller.update_zone(
                zone_id=zone,
                measured_temperature=data["current_temperature"],
                target_temperature=data["target_temperature"],
                hysteresis=self.hysteresis,
            )

            self.simulator.set_heater(
                zone=zone,
                enabled=heater_on,
            )

        self.simulator.update(elapsed_seconds)

        return self.simulator.read_snapshot()

    def stop_zone(self, zone):
        self.controller.stop_zone(zone)
        self.simulator.stop_zone(zone)

    def start_zone(self, zone):
        self.controller.start_zone(zone)

        snapshot = self.simulator.read_snapshot()
        state = snapshot["zones"][zone]

        if state["current_temperature"] < state["target_temperature"]:
            self.simulator.start_zone(zone)

    def stop_all(self):
        self.controller.stop_all()
        self.simulator.stop_all()

    def start_all(self):
        self.controller.start_all()

        for zone in self.simulator.zones:
            self.start_zone(zone)

    def set_pressure(self, pressure):
        self.simulator.set_pressure(pressure)

    def get_snapshot(self):
        return self.simulator.read_snapshot()
