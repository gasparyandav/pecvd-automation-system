
import unittest

from desktop.communication.simulator import TemperatureSimulator


class TestTemperatureSimulator(unittest.TestCase):

    def setUp(self):
        self.simulator = TemperatureSimulator()

    def test_initial_temperatures(self):

        data = self.simulator.read_snapshot()

        for zone in (1, 2, 3):
            self.assertEqual(
                data["zones"][zone]["current_temperature"],
                25.0
            )

    def test_heating_rate(self):

        self.simulator.set_zone_target(
            zone=1,
            temperature=200,
            rate=10,
        )

        self.simulator.update(60)

        data = self.simulator.read_snapshot()

        self.assertEqual(
            data["zones"][1]["current_temperature"],
            35.0
        )

    def test_independent_zones(self):

        self.simulator.set_zone_target(1, 200, 10)

        self.simulator.update(60)

        data = self.simulator.read_snapshot()

        self.assertEqual(
            data["zones"][2]["current_temperature"],
            25.0
        )

    def test_pressure_reading(self):

        data = self.simulator.read_snapshot()

        self.assertEqual(data["pressure"], 326.0)


if __name__ == "__main__":
    unittest.main()
