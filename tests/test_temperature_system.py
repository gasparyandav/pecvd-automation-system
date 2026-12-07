
import unittest

from desktop.core.temperature_system import TemperatureSystem


class TestTemperatureSystem(unittest.TestCase):

    def setUp(self):
        self.system = TemperatureSystem(hysteresis=5)

    def test_three_zones_heat_independently(self):
        self.system.set_target(1, 200, 10)
        self.system.set_target(2, 300, 15)
        self.system.set_target(3, 100, 5)

        snapshot = self.system.update()

        self.assertTrue(snapshot["zones"][1]["enabled"])
        self.assertTrue(snapshot["zones"][2]["enabled"])
        self.assertTrue(snapshot["zones"][3]["enabled"])

    def test_stopping_one_zone_does_not_stop_others(self):
        for zone in (1, 2, 3):
            self.system.set_target(zone, 200, 10)

        self.system.stop_zone(1)
        snapshot = self.system.update()

        self.assertFalse(snapshot["zones"][1]["enabled"])
        self.assertTrue(snapshot["zones"][2]["enabled"])
        self.assertTrue(snapshot["zones"][3]["enabled"])

    def test_stop_all_stops_every_heater(self):
        for zone in (1, 2, 3):
            self.system.set_target(zone, 200, 10)

        self.system.stop_all()
        snapshot = self.system.update()

        for zone in (1, 2, 3):
            self.assertFalse(snapshot["zones"][zone]["enabled"])

    def test_stopped_zone_does_not_restart_automatically(self):
        self.system.set_target(1, 200, 10)
        self.system.stop_zone(1)

        for _ in range(10):
            snapshot = self.system.update()

        self.assertFalse(snapshot["zones"][1]["enabled"])

    def test_start_stopped_zone(self):
        self.system.set_target(1, 200, 10)
        self.system.stop_zone(1)
        self.system.start_zone(1)

        snapshot = self.system.update()

        self.assertTrue(snapshot["zones"][1]["enabled"])

    def test_pressure_reading(self):
        self.system.set_pressure(350)

        snapshot = self.system.get_snapshot()

        self.assertEqual(snapshot["pressure"], 350)


if __name__ == "__main__":
    unittest.main()
