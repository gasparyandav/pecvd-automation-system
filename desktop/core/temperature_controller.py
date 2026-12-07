
import math


class HysteresisController:

    def __init__(self):
        self.heater_on = False

    def update(
        self,
        measured_temperature,
        target_temperature,
        hysteresis,
    ):
        values = (
            measured_temperature,
            target_temperature,
            hysteresis,
        )

        if not all(
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
            for value in values
        ):
            raise ValueError("All values must be finite numbers")

        if target_temperature < 0:
            raise ValueError("Target temperature cannot be negative")

        if hysteresis <= 0:
            raise ValueError("Hysteresis must be greater than zero")

        lower_threshold = target_temperature - hysteresis

        if measured_temperature <= lower_threshold:
            self.heater_on = True

        elif measured_temperature >= target_temperature:
            self.heater_on = False

        return self.heater_on


class TemperatureController:

    def __init__(self, zone_ids):
        if not zone_ids:
            raise ValueError("At least one zone is required")

        if len(zone_ids) != len(set(zone_ids)):
            raise ValueError("Zone IDs must be unique")

        self.controllers = {
            zone_id: HysteresisController()
            for zone_id in zone_ids
        }

        self.stopped_zones = set()

    def update_zone(
        self,
        zone_id,
        measured_temperature,
        target_temperature,
        hysteresis,
    ):
        if zone_id not in self.controllers:
            raise ValueError(f"Unknown zone: {zone_id}")

        if zone_id in self.stopped_zones:
            return False

        return self.controllers[zone_id].update(
            measured_temperature,
            target_temperature,
            hysteresis,
        )

    def stop_zone(self, zone_id):
        if zone_id not in self.controllers:
            raise ValueError(f"Unknown zone: {zone_id}")

        self.stopped_zones.add(zone_id)
        self.controllers[zone_id].heater_on = False

    def start_zone(self, zone_id):
        if zone_id not in self.controllers:
            raise ValueError(f"Unknown zone: {zone_id}")

        self.stopped_zones.discard(zone_id)

    def stop_all(self):
        for zone_id in self.controllers:
            self.stop_zone(zone_id)

    def start_all(self):
        self.stopped_zones.clear()
