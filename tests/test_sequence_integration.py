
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


class TestSequenceIntegration(unittest.TestCase):

    def setUp(self):
        self.simulator = TemperatureSimulator()
        self.engine = SequenceEngine(self.simulator)

        recipes = [
            ZoneRecipe(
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
            ),
            ZoneRecipe(
                zone_id=2,
                heating_temperature=120,
                heating_rate=2,
                hold_temperature=100,
                start_condition=StartCondition(
                    mode=StartMode.TEMPERATURE_REACHED,
                    source_zone=1,
                    temperature=200,
                ),
                hold_end_condition=HoldEndCondition(
                    mode=HoldEndMode.MANUAL
                ),
            ),
        ]

        self.engine.load_recipes(recipes)
        self.engine.start()

    def test_complete_two_zone_sequence(self):

        # Zone 1 starts immediately.
        self.assertEqual(
            self.engine.phases[1],
            ZonePhase.HEATING,
        )

        self.assertEqual(
            self.engine.phases[2],
            ZonePhase.WAITING_TO_START,
        )

        # Heat Zone 1 to 200°C.
        self.engine.tick(1050)

        self.assertEqual(
            self.engine.phases[1],
            ZonePhase.WAITING_FOR_HOLD_TEMPERATURE,
        )

        # Zone 2 should start after Zone 1 reaches 200°C.
        self.engine.tick(1)

        self.assertEqual(
            self.engine.phases[2],
            ZonePhase.HEATING,
        )

        # Zone 1 passively cools to 150°C.
        self.engine.tick(1500)

        self.assertEqual(
            self.engine.phases[1],
            ZonePhase.INITIAL_HOLD,
        )

        # Zone 1 should remain in Initial Hold
        # until Zone 2 reaches 100°C.
        self.assertEqual(
            self.engine.phases[1],
            ZonePhase.INITIAL_HOLD,
        )

        # Continue until Zone 2 reaches 100°C.
        self.engine.tick(750)

        self.assertEqual(
            self.engine.phases[1],
            ZonePhase.COMPLETED,
        )


if __name__ == "__main__":
    unittest.main()
