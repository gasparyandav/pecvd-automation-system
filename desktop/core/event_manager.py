
from dataclasses import dataclass


@dataclass(frozen=True)
class TemperatureEvent:
    event_id: str
    zone_id: int
    threshold: float


class EventManager:

    def __init__(self):
        self.registered_events = {}
        self.triggered_events = set()
        self.previous_temperatures = {}

    def register_temperature_event(
        self,
        event_id: str,
        zone_id: int,
        threshold: float,
        initial_temperature: float,
    ):
        if not event_id:
            raise ValueError("Event ID cannot be empty")

        if zone_id not in (1, 2, 3):
            raise ValueError(f"Invalid zone: {zone_id}")

        if threshold < 0 or initial_temperature < 0:
            raise ValueError("Temperature cannot be negative")

        if event_id in self.registered_events:
            raise ValueError(f"Event already registered: {event_id}")

        event = TemperatureEvent(
            event_id=event_id,
            zone_id=zone_id,
            threshold=threshold,
        )

        self.registered_events[event_id] = event

        # Remember the temperature when this event is registered.
        self.previous_temperatures[event_id] = initial_temperature

    def update(self, temperatures: dict[int, float]):

        for event_id, event in self.registered_events.items():

            if event_id in self.triggered_events:
                continue

            current_temperature = temperatures.get(event.zone_id)

            if current_temperature is None:
                continue

            previous_temperature = self.previous_temperatures[event_id]

            # Trigger only when temperature crosses the threshold
            # from below to at or above the threshold.
            if (
                previous_temperature < event.threshold
                and current_temperature >= event.threshold
            ):
                self.triggered_events.add(event_id)

            self.previous_temperatures[event_id] = current_temperature

    def has_event(self, event_id: str) -> bool:
        return event_id in self.triggered_events

    def reset(self):
        self.registered_events.clear()
        self.triggered_events.clear()
        self.previous_temperatures.clear()
