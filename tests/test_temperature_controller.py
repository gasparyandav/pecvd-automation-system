
import unittest

from desktop.core.temperature_controller import HysteresisController


class TestHysteresisController(unittest.TestCase):

    def setUp(self):
        self.controller = HysteresisController()

    def test_heater_turns_on_below_lower_threshold(self):
        # Target = 200, hysteresis = 5
        # Lower threshold = 195
        result = self.controller.update(
            measured_temperature=194,
            target_temperature=200,
            hysteresis=5,
        )

        self.assertTrue(result)

    def test_heater_stays_on_inside_hysteresis_band(self):
        self.controller.update(194, 200, 5)

        result = self.controller.update(
            measured_temperature=198,
            target_temperature=200,
            hysteresis=5,
        )

        self.assertTrue(result)

    def test_heater_turns_off_at_target(self):
        self.controller.update(194, 200, 5)

        result = self.controller.update(
            measured_temperature=200,
            target_temperature=200,
            hysteresis=5,
        )

        self.assertFalse(result)

    def test_heater_stays_off_inside_band_after_turning_off(self):
        self.controller.update(194, 200, 5)
        self.controller.update(200, 200, 5)

        result = self.controller.update(
            measured_temperature=198,
            target_temperature=200,
            hysteresis=5,
        )

        self.assertFalse(result)

    def test_heater_turns_on_again_at_lower_threshold(self):
        self.controller.update(194, 200, 5)
        self.controller.update(200, 200, 5)

        result = self.controller.update(
            measured_temperature=195,
            target_temperature=200,
            hysteresis=5,
        )

        self.assertTrue(result)

    def test_invalid_hysteresis_is_rejected(self):
        with self.assertRaises(ValueError):
            self.controller.update(190, 200, 0)

    def test_invalid_temperature_is_rejected(self):
        with self.assertRaises(ValueError):
            self.controller.update(float("nan"), 200, 5)


if __name__ == "__main__":
    unittest.main()
