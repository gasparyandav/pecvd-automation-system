
import unittest

from desktop.core.event_manager import EventManager


class TestEventManager(unittest.TestCase):

    def setUp(self):
        self.events = EventManager()

    def test_event_triggers_when_temperature_reaches_threshold(self):
        self.events.register_temperature_event(
            event_id="zone2_100",
            zone_id=2,
            threshold=100,
            initial_temperature=25,
        )

        self.events.update({2: 99})

        self.assertFalse(self.events.has_event("zone2_100"))

        self.events.update({2: 100})

        self.assertTrue(self.events.has_event("zone2_100"))

    def test_event_remains_triggered_after_temperature_decreases(self):
        self.events.register_temperature_event(
            event_id="zone2_100",
            zone_id=2,
            threshold=100,
            initial_temperature=25,
        )

        self.events.update({2: 100})
        self.events.update({2: 99})

        self.assertTrue(self.events.has_event("zone2_100"))

    def test_event_does_not_trigger_if_temperature_was_already_high(self):
        self.events.register_temperature_event(
            event_id="zone2_100",
            zone_id=2,
            threshold=100,
            initial_temperature=120,
        )

        self.events.update({2: 130})

        self.assertFalse(self.events.has_event("zone2_100"))

        # It must first fall below the threshold.
        self.events.update({2: 99})
        self.events.update({2: 100})

        self.assertTrue(self.events.has_event("zone2_100"))

    def test_reset_clears_events(self):
        self.events.register_temperature_event(
            event_id="zone2_100",
            zone_id=2,
            threshold=100,
            initial_temperature=25,
        )

        self.events.update({2: 100})
        self.events.reset()

        self.assertFalse(self.events.has_event("zone2_100"))
        self.assertEqual(len(self.events.registered_events), 0)


if __name__ == "__main__":
    unittest.main()
