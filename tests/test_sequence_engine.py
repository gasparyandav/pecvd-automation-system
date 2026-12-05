
import unittest

from desktop.communication.simulator import TemperatureSimulator
from desktop.core.sequence_engine import SequenceEngine, ZonePhase
from desktop.core.zone_recipe import (
    ZoneRecipe,
    StartCondition,
    StartMode,
    HoldEndCondition,
    HoldEndMode,
)


class TestSequenceEngine(unittest.TestCase):

    def setUp(self):
        self.simulator = TemperatureSimulator()
        self.engine = SequenceEngine(self.simulator)

        zone1 = ZoneRecipe(
            zone_id=1,
            heating_temperature=200,
            heating_rate=10,
            hold_temperature=150,
            start_condition=StartCondition(
                mode=StartMode.IMMEDIATE
            ),
            hold_end_condition=HoldEndCondition(
                mode=HoldEndMode.OTHER_ZONE_REACHES_TEMPERATURE,
                source_zone=2,
                temperature=100,
            ),
        )

        zone2 = ZoneRecipe(
            zone_id=2,
            heating_temperature=100,
            heating_rate=1,
            hold_temperature=80,
            start_condition=StartCondition(
                mode=StartMode.TEMPERATURE_REACHED,
                source_zone=1,
                temperature=200,
            ),
            hold_end_condition=HoldEndCondition(
                mode=HoldEndMode.MANUAL
            ),
        )

        self.engine.load_recipes([zone1, zone2])

    def test_zone1_starts_immediately(self):
        self.engine.start()

        self.assertEqual(
            self.engine.phases[1],
            ZonePhase.HEATING
        )

        self.assertEqual(
            self.engine.phases[2],
            ZonePhase.WAITING_TO_START
        )

    def test_zone2_starts_when_zone1_reaches_200(self):
        self.engine.start()
        self.engine.tick(1050)

        self.assertEqual(
            self.engine.phases[2],
            ZonePhase.HEATING
        )

    def test_zone1_waits_for_hold_temperature(self):
        self.engine.start()

        self.engine.tick(1050)

        self.assertEqual(
            self.engine.phases[1],
            ZonePhase.WAITING_FOR_HOLD_TEMPERATURE
        )

        self.engine.tick(1500)

        self.assertEqual(
            self.engine.phases[1],
            ZonePhase.INITIAL_HOLD
        )

        self.assertEqual(
            self.simulator.zones[1].current_temperature,
            150
        )

    def test_zone1_hold_completes_when_zone2_reaches_100(self):
        self.engine.start()

        self.engine.tick(1050)
        self.engine.tick(1500)

        self.assertEqual(
            self.engine.phases[1],
            ZonePhase.INITIAL_HOLD
        )

        # Zone 2 continues heating until it reaches 100°C.
        self.engine.tick(3000)

        self.assertEqual(
            self.engine.phases[1],
            ZonePhase.COMPLETED
        )

    def test_zone2_is_independent(self):
        self.engine.start()

        self.engine.tick(1050)
        self.engine.tick(1500)

        self.assertEqual(
            self.engine.phases[2],
            ZonePhase.HEATING
        )

        self.assertEqual(
            self.engine.phases[1],
            ZonePhase.INITIAL_HOLD
        )


if __name__ == "__main__":
    unittest.main()
