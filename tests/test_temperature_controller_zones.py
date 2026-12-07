
import unittest

from desktop.core.temperature_controller import TemperatureController


class TestTemperatureControllerZones(unittest.TestCase):

    def setUp(self):
        self.controller = TemperatureController(
            zone_ids=["zone_1", "zone_2", "zone_3"]
        )

    def test_zones_work_independently(self):
        zone1 = self.controller.update_zone(
            "zone_1", 190, 200, 5
        )

        zone2 = self.controller.update_zone(
            "zone_2", 300, 300, 5
        )

        zone3 = self.controller.update_zone(
            "zone_3", 90, 100, 5
        )

        self.assertTrue(zone1)
        self.assertFalse(zone2)
        self.assertTrue(zone3)

    def test_stopping_one_zone_does_not_stop_others(self):
        self.controller.update_zone("zone_1", 190, 200, 5)
        self.controller.update_zone("zone_2", 190, 200, 5)

        self.controller.stop_zone("zone_1")

        self.assertFalse(
            self.controller.controllers["zone_1"].heater_on
        )

        self.assertTrue(
            self.controller.controllers["zone_2"].heater_on
        )

    def test_stop_all_turns_off_all_heaters(self):
        for zone_id in ["zone_1", "zone_2", "zone_3"]:
            self.controller.update_zone(zone_id, 190, 200, 5)

        self.controller.stop_all()

        for zone_id in ["zone_1", "zone_2", "zone_3"]:
            self.assertFalse(
                self.controller.controllers[zone_id].heater_on
            )

    def test_unknown_zone_is_rejected(self):
        with self.assertRaises(ValueError):
            self.controller.update_zone("zone_4", 190, 200, 5)


if __name__ == "__main__":
    unittest.main()
