
import math
from dataclasses import dataclass


@dataclass
class ZoneState:
    current_temperature: float = 25.0
    target_temperature: float = 25.0
    heating_rate: float = 10.0
    cooling_rate: float = 2.0
    enabled: bool = False


class TemperatureSimulator:

    def __init__(self):
        self.zones = {
            1: ZoneState(),
            2: ZoneState(),
            3: ZoneState(),
        }

        self.pressure = 326.0
        self.ambient_temperature = 25.0

    @staticmethod
    def _validate_number(value, name):
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
        ):
            raise ValueError(f"{name} must be a finite number")

    def set_zone_target(self, zone, temperature, rate):
        if zone not in self.zones:
            raise ValueError(f"Invalid zone: {zone}")

        self._validate_number(temperature, "Temperature")
        self._validate_number(rate, "Heating rate")

        if temperature < 0 or rate <= 0:
            raise ValueError("Invalid temperature or heating rate")

        state = self.zones[zone]

        state.target_temperature = temperature
        state.heating_rate = rate

        state.enabled = (
            state.current_temperature < temperature
        )

    def set_heater(self, zone, enabled):
        if zone not in self.zones:
            raise ValueError(f"Invalid zone: {zone}")

        if not isinstance(enabled, bool):
            raise ValueError("enabled must be a boolean")

        state = self.zones[zone]

        state.enabled = (
            enabled
            and state.current_temperature < state.target_temperature
        )

    def start_zone(self, zone):
        if zone not in self.zones:
            raise ValueError(f"Invalid zone: {zone}")

        state = self.zones[zone]

        if state.current_temperature < state.target_temperature:
            state.enabled = True

    def stop_zone(self, zone):
        if zone not in self.zones:
            raise ValueError(f"Invalid zone: {zone}")

        self.zones[zone].enabled = False

    def stop_all(self):
        for state in self.zones.values():
            state.enabled = False

    def set_pressure(self, pressure):
        self._validate_number(pressure, "Pressure")

        if pressure < 0:
            raise ValueError("Pressure cannot be negative")

        self.pressure = pressure

    def update(self, elapsed_seconds=1.0):
        self._validate_number(elapsed_seconds, "Elapsed time")

        if elapsed_seconds < 0:
            raise ValueError("Elapsed time cannot be negative")

        for state in self.zones.values():

            if state.enabled:
                difference = (
                    state.target_temperature
                    - state.current_temperature
                )

                if difference > 0:
                    temperature_step = (
                        state.heating_rate
                        * elapsed_seconds
                        / 60
                    )

                    state.current_temperature = min(
                        state.current_temperature + temperature_step,
                        state.target_temperature,
                    )

                    if (
                        state.current_temperature
                        >= state.target_temperature
                    ):
                        state.enabled = False

                else:
                    state.enabled = False

            else:
                if (
                    state.current_temperature
                    > self.ambient_temperature
                ):
                    temperature_step = (
                        state.cooling_rate
                        * elapsed_seconds
                        / 60
                    )

                    state.current_temperature = max(
                        state.current_temperature - temperature_step,
                        self.ambient_temperature,
                    )

    def read_snapshot(self):
        return {
            "zones": {
                zone: {
                    "current_temperature": state.current_temperature,
                    "target_temperature": state.target_temperature,
                    "enabled": state.enabled,
                }
                for zone, state in self.zones.items()
            },
            "pressure": self.pressure,
        }
