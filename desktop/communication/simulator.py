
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

    def set_zone_target(
        self,
        zone: int,
        temperature: float,
        rate: float,
    ):
        if zone not in self.zones:
            raise ValueError(f"Invalid zone: {zone}")

        if temperature < 0 or rate <= 0:
            raise ValueError("Invalid temperature or rate")

        state = self.zones[zone]

        state.target_temperature = temperature
        state.heating_rate = rate

        # Enable heater only if temperature is below target.
        state.enabled = (
            state.current_temperature < temperature
        )

    def stop_zone(self, zone: int):
        if zone not in self.zones:
            raise ValueError(f"Invalid zone: {zone}")

        self.zones[zone].enabled = False

    def set_pressure(self, pressure: float):
        if pressure < 0:
            raise ValueError("Pressure cannot be negative")

        self.pressure = pressure

    def update(self, elapsed_seconds: float = 1.0):
        if elapsed_seconds < 0:
            raise ValueError("Elapsed time cannot be negative")

        for state in self.zones.values():

            difference = (
                state.target_temperature
                - state.current_temperature
            )

            # Heating
            if difference > 0:
                step = (
                    state.heating_rate
                    * elapsed_seconds
                    / 60
                )

                if difference <= step:
                    state.current_temperature = (
                        state.target_temperature
                    )
                    state.enabled = False
                else:
                    state.current_temperature += step
                    state.enabled = True

            # Natural cooling
            elif difference < 0:
                step = (
                    state.cooling_rate
                    * elapsed_seconds
                    / 60
                )

                if abs(difference) <= step:
                    state.current_temperature = (
                        state.target_temperature
                    )
                else:
                    state.current_temperature -= step

                state.enabled = False

            # Target temperature reached
            else:
                state.enabled = False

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
