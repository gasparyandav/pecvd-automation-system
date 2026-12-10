
"""Tests for factory simulator temperature and time simulation."""

import math
import unittest
from datetime import datetime, timezone
from uuid import uuid4

from desktop.communication.factory_simulator import FactorySimulator

from desktop.core.factory_program_models import (
    FactoryProgram,
    ProgramPoint,
)

from desktop.core.command_models import (
    CommandRequest,
    CommandSource,
    CommandStatus,
    CommandType,
)

from desktop.core.device_models import FactoryMode


AMBIENT_TEMPERATURE = 25.0
HEATING_RATE_PER_SECOND = 1.0
COOLING_TIME_CONSTANT = 600.0
TEMPERATURE_TOLERANCE = 0.1


def create_program(
    zone_id=1,
    start_temperature=25.0,
    end_temperature=200.0,
    duration_minutes=20.0,
):
    """Create a single-transition factory program."""

    return FactoryProgram(
        program_id=f"thermal-program-zone-{zone_id}",
        name=f"Thermal program zone {zone_id}",
        version=1,
        zone_id=zone_id,
        equipment_model="CY-PECVD-T01",
        points=(
            ProgramPoint(
                point_number=1,
                temperature=start_temperature,
                duration_to_next_minutes=duration_minutes,
            ),
            ProgramPoint(
                point_number=2,
                temperature=end_temperature,
                duration_to_next_minutes=None,
            ),
        ),
    )


class ThermalTestCase(unittest.TestCase):
    """Common helpers for thermal simulation tests."""

    def setUp(self):
        self.simulator = FactorySimulator()
        self.simulator.connect()

    def command(self, command_type, zone_id=1, program=None):
        request = CommandRequest(
            command_id=str(uuid4()),
            command_type=command_type,
            source=CommandSource.MANUAL,
            zone_id=zone_id,
            requested_at=datetime.now(timezone.utc),
            program=program,
        )

        result = self.simulator.execute_command(request)

        self.assertEqual(
            result.status,
            CommandStatus.CONFIRMED,
            result.message,
        )

        return result

    def configure_zone(
        self,
        zone_id=1,
        start_temperature=25.0,
        end_temperature=200.0,
        duration_minutes=20.0,
    ):
        program = create_program(
            zone_id=zone_id,
            start_temperature=start_temperature,
            end_temperature=end_temperature,
            duration_minutes=duration_minutes,
        )

        self.command(
            CommandType.WRITE_PROGRAM,
            zone_id=zone_id,
            program=program,
        )

        return program

    def start_zone(
        self,
        zone_id=1,
        start_temperature=25.0,
        end_temperature=200.0,
        duration_minutes=20.0,
    ):
        program = self.configure_zone(
            zone_id=zone_id,
            start_temperature=start_temperature,
            end_temperature=end_temperature,
            duration_minutes=duration_minutes,
        )

        self.command(
            CommandType.HEATING,
            zone_id=zone_id,
        )

        return program

    def get_zone(self, zone_id=1):
        return self.simulator.read_snapshot().get_zone(zone_id)

    def measured_temperature(self, zone_id=1):
        return self.get_zone(zone_id).measured_temperature.value

    def target_temperature(self, zone_id=1):
        return self.get_zone(zone_id).target_temperature.value

    def elapsed_time(self, zone_id=1):
        return self.get_zone(zone_id).elapsed_step_seconds.value

    def mode(self, zone_id=1):
        return self.get_zone(zone_id).mode.value

    def warm_zone(self, zone_id=1):
        """Prepare a zone above ambient temperature."""

        self.start_zone(
            zone_id=zone_id,
            start_temperature=25.0,
            end_temperature=325.0,
            duration_minutes=5.0,
        )

        self.simulator.update(300)

        self.assertGreater(
            self.measured_temperature(zone_id),
            AMBIENT_TEMPERATURE,
        )


class TestUpdateValidation(ThermalTestCase):

    def test_update_method_exists(self):
        self.assertTrue(
            callable(getattr(self.simulator, "update", None))
        )

    def test_update_accepts_integer_seconds(self):
        self.simulator.update(60)

    def test_update_accepts_float_seconds(self):
        self.simulator.update(0.5)

    def test_update_returns_none(self):
        self.assertIsNone(self.simulator.update(1))

    def test_negative_elapsed_time_is_rejected(self):
        with self.assertRaises(ValueError):
            self.simulator.update(-1)

    def test_invalid_elapsed_values_are_rejected(self):
        invalid_values = (
            None,
            "60",
            True,
            False,
            [],
            {},
            float("nan"),
            float("inf"),
            float("-inf"),
        )

        for value in invalid_values:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    self.simulator.update(value)

    def test_zero_elapsed_time_does_not_change_state(self):
        self.start_zone()

        before = self.get_zone()

        self.simulator.update(0)

        after = self.get_zone()

        self.assertEqual(
            before.measured_temperature.value,
            after.measured_temperature.value,
        )

        self.assertEqual(
            before.target_temperature.value,
            after.target_temperature.value,
        )

        self.assertEqual(
            before.elapsed_step_seconds.value,
            after.elapsed_step_seconds.value,
        )

        self.assertEqual(
            before.mode.value,
            after.mode.value,
        )

    def test_invalid_update_does_not_change_state(self):
        self.start_zone()

        before = self.get_zone()

        with self.assertRaises(ValueError):
            self.simulator.update(-60)

        after = self.get_zone()

        self.assertEqual(
            before.measured_temperature.value,
            after.measured_temperature.value,
        )

        self.assertEqual(
            before.elapsed_step_seconds.value,
            after.elapsed_step_seconds.value,
        )


class TestInitialTemperaturePreparation(ThermalTestCase):

    def test_initial_temperature_becomes_target(self):
        self.start_zone(
            start_temperature=100.0,
            end_temperature=300.0,
        )

        self.assertEqual(
            self.target_temperature(),
            100.0,
        )

    def test_temperature_increases_towards_initial_target(self):
        self.start_zone(
            start_temperature=100.0,
            end_temperature=300.0,
        )

        self.simulator.update(30)

        self.assertAlmostEqual(
            self.measured_temperature(),
            55.0,
            places=5,
        )

    def test_timer_waits_for_initial_temperature(self):
        self.start_zone(
            start_temperature=100.0,
            end_temperature=300.0,
        )

        self.simulator.update(30)

        self.assertEqual(
            self.elapsed_time(),
            0.0,
        )

    def test_target_remains_initial_temperature_while_waiting(self):
        self.start_zone(
            start_temperature=100.0,
            end_temperature=300.0,
        )

        self.simulator.update(30)

        self.assertEqual(
            self.target_temperature(),
            100.0,
        )

    def test_initial_preparation_does_not_overshoot(self):
        self.start_zone(
            start_temperature=100.0,
            end_temperature=300.0,
        )

        self.simulator.update(75)

        self.assertAlmostEqual(
            self.measured_temperature(),
            100.0,
            delta=TEMPERATURE_TOLERANCE,
        )

    def test_timer_starts_after_initial_temperature_is_reached(self):
        self.start_zone(
            start_temperature=100.0,
            end_temperature=300.0,
        )

        self.simulator.update(75)
        self.simulator.update(10)

        self.assertAlmostEqual(
            self.elapsed_time(),
            10.0,
            delta=TEMPERATURE_TOLERANCE,
        )

    def test_remaining_update_time_is_used_for_program(self):
        self.start_zone(
            start_temperature=100.0,
            end_temperature=300.0,
        )

        self.simulator.update(100)

        self.assertAlmostEqual(
            self.elapsed_time(),
            25.0,
            delta=TEMPERATURE_TOLERANCE,
        )

    def test_matching_initial_temperature_starts_immediately(self):
        self.start_zone(
            start_temperature=25.0,
            end_temperature=200.0,
        )

        self.simulator.update(60)

        self.assertAlmostEqual(
            self.elapsed_time(),
            60.0,
        )

    def test_initial_preparation_remains_in_heating_mode(self):
        self.start_zone(
            start_temperature=200.0,
            end_temperature=400.0,
        )

        self.simulator.update(10)

        self.assertEqual(
            self.mode(),
            FactoryMode.HEATING,
        )

    def test_initial_temperature_below_ambient_is_not_reached(self):
        self.start_zone(
            start_temperature=10.0,
            end_temperature=200.0,
        )

        self.simulator.update(3600)

        self.assertAlmostEqual(
            self.measured_temperature(),
            AMBIENT_TEMPERATURE,
        )

        self.assertEqual(
            self.elapsed_time(),
            0.0,
        )

    def test_initial_preparation_can_use_passive_cooling(self):
        self.warm_zone()

        self.command(CommandType.STOP)

        before = self.measured_temperature()

        self.start_zone(
            start_temperature=100.0,
            end_temperature=400.0,
        )

        self.simulator.update(60)

        self.assertLess(
            self.measured_temperature(),
            before,
        )

        self.assertGreater(
            self.measured_temperature(),
            100.0,
        )

        self.assertEqual(
            self.elapsed_time(),
            0.0,
        )


class TestHeatingSimulation(ThermalTestCase):

    def test_measured_temperature_increases(self):
        self.start_zone()

        before = self.measured_temperature()

        self.simulator.update(60)

        self.assertGreater(
            self.measured_temperature(),
            before,
        )

    def test_target_temperature_follows_program(self):
        self.start_zone(
            start_temperature=25.0,
            end_temperature=225.0,
            duration_minutes=20.0,
        )

        self.simulator.update(600)

        self.assertAlmostEqual(
            self.target_temperature(),
            125.0,
        )

    def test_heating_rate_is_limited(self):
        self.start_zone(
            start_temperature=25.0,
            end_temperature=1025.0,
            duration_minutes=1.0,
        )

        self.simulator.update(10)

        self.assertAlmostEqual(
            self.measured_temperature(),
            35.0,
            places=5,
        )

    def test_measured_temperature_can_lag_behind_target(self):
        self.start_zone(
            start_temperature=25.0,
            end_temperature=1025.0,
            duration_minutes=1.0,
        )

        self.simulator.update(30)

        self.assertLess(
            self.measured_temperature(),
            self.target_temperature(),
        )

    def test_heating_does_not_overshoot_target(self):
        self.start_zone(
            start_temperature=25.0,
            end_temperature=125.0,
            duration_minutes=20.0,
        )

        self.simulator.update(60)

        self.assertLessEqual(
            self.measured_temperature(),
            self.target_temperature(),
        )

    def test_temperature_is_maintained_for_equal_points(self):
        self.start_zone(
            start_temperature=100.0,
            end_temperature=100.0,
            duration_minutes=20.0,
        )

        self.simulator.update(75)
        self.simulator.update(300)

        self.assertAlmostEqual(
            self.measured_temperature(),
            100.0,
            delta=TEMPERATURE_TOLERANCE,
        )

        self.assertAlmostEqual(
            self.target_temperature(),
            100.0,
        )

    def test_maintenance_advances_step_timer(self):
        self.start_zone(
            start_temperature=100.0,
            end_temperature=100.0,
        )

        self.simulator.update(75)
        self.simulator.update(120)

        self.assertAlmostEqual(
            self.elapsed_time(),
            120.0,
            delta=TEMPERATURE_TOLERANCE,
        )


class TestStepTiming(ThermalTestCase):

    def test_elapsed_time_increases(self):
        self.start_zone()

        self.simulator.update(60)

        self.assertAlmostEqual(
            self.elapsed_time(),
            60.0,
        )

    def test_multiple_updates_accumulate_time(self):
        self.start_zone()

        self.simulator.update(10)
        self.simulator.update(20)
        self.simulator.update(30)

        self.assertAlmostEqual(
            self.elapsed_time(),
            60.0,
        )

    def test_fractional_seconds_are_preserved(self):
        self.start_zone()

        self.simulator.update(0.25)
        self.simulator.update(0.5)

        self.assertAlmostEqual(
            self.elapsed_time(),
            0.75,
        )

    def test_step_timer_does_not_exceed_duration(self):
        self.start_zone(
            duration_minutes=1.0,
        )

        self.simulator.update(120)

        self.assertAlmostEqual(
            self.elapsed_time(),
            60.0,
        )

    def test_completed_single_step_preserves_step_number(self):
        self.start_zone(
            duration_minutes=1.0,
        )

        self.simulator.update(120)
        self.assertEqual(self.mode(), FactoryMode.STOPPED)

        self.assertEqual(
            self.get_zone().current_step.value,
            1,
        )

    def test_program_completion_disables_target(self):
        self.start_zone(
            end_temperature=200.0,
            duration_minutes=1.0,
        )
        self.simulator.update(120)
        self.assertEqual(self.mode(), FactoryMode.STOPPED)
        self.assertAlmostEqual(
            self.target_temperature(), AMBIENT_TEMPERATURE
        )

    def test_reading_snapshot_does_not_advance_time(self):
        self.start_zone()

        self.simulator.update(10)

        for _ in range(10):
            self.simulator.read_snapshot()

        self.assertAlmostEqual(
            self.elapsed_time(),
            10.0,
        )


class TestPassiveCooling(ThermalTestCase):

    def test_stopped_zone_at_ambient_remains_stable(self):
        self.simulator.update(600)

        self.assertAlmostEqual(
            self.measured_temperature(),
            AMBIENT_TEMPERATURE,
        )

    def test_stopped_hot_zone_cools(self):
        self.warm_zone()

        self.command(CommandType.STOP)

        before = self.measured_temperature()

        self.simulator.update(60)

        self.assertLess(
            self.measured_temperature(),
            before,
        )

    def test_passive_cooling_follows_exponential_model(self):
        self.warm_zone()

        self.command(CommandType.STOP)

        before = self.measured_temperature()

        elapsed = 120.0

        expected = (
            AMBIENT_TEMPERATURE
            + (before - AMBIENT_TEMPERATURE)
            * math.exp(-elapsed / COOLING_TIME_CONSTANT)
        )

        self.simulator.update(elapsed)

        self.assertAlmostEqual(
            self.measured_temperature(),
            expected,
            places=5,
        )

    def test_passive_cooling_never_crosses_ambient(self):
        self.warm_zone()

        self.command(CommandType.STOP)

        self.simulator.update(86400)

        self.assertGreaterEqual(
            self.measured_temperature(),
            AMBIENT_TEMPERATURE,
        )

    def test_cooling_rate_decreases_near_ambient(self):
        self.warm_zone()

        self.command(CommandType.STOP)

        first = self.measured_temperature()

        self.simulator.update(60)

        second = self.measured_temperature()

        self.simulator.update(60)

        third = self.measured_temperature()

        self.assertGreater(
            first - second,
            second - third,
        )

    def test_descending_program_uses_passive_cooling(self):
        self.start_zone(
            start_temperature=325.0,
            end_temperature=100.0,
            duration_minutes=1.0,
        )

        self.simulator.update(300)

        before = self.measured_temperature()

        self.simulator.update(60)

        expected = (
            AMBIENT_TEMPERATURE
            + (before - AMBIENT_TEMPERATURE)
            * math.exp(-60.0 / COOLING_TIME_CONSTANT)
        )

        self.assertAlmostEqual(
            self.measured_temperature(),
            expected,
            delta=TEMPERATURE_TOLERANCE,
        )

    def test_descending_program_can_lag_above_target(self):
        self.start_zone(
            start_temperature=325.0,
            end_temperature=100.0,
            duration_minutes=1.0,
        )

        self.simulator.update(300)
        self.simulator.update(30)

        self.assertEqual(self.mode(), FactoryMode.HEATING)

        self.assertGreater(
            self.measured_temperature(),
            self.target_temperature(),
        )


class TestHoldAndResume(ThermalTestCase):

    def test_hold_freezes_nonzero_elapsed_time(self):
        self.start_zone()

        self.simulator.update(120)

        before = self.elapsed_time()

        self.assertGreater(before, 0.0)

        self.command(CommandType.HOLD)

        self.simulator.update(300)

        self.assertAlmostEqual(
            self.elapsed_time(),
            before,
        )

    def test_hold_preserves_measured_temperature(self):
        self.start_zone()

        self.simulator.update(120)

        before = self.measured_temperature()

        self.command(CommandType.HOLD)

        self.simulator.update(300)

        self.assertAlmostEqual(
            self.measured_temperature(),
            before,
        )

    def test_hold_preserves_target_temperature(self):
        self.start_zone()

        self.simulator.update(120)

        self.command(CommandType.HOLD)

        before = self.target_temperature()

        self.simulator.update(300)

        self.assertAlmostEqual(
            self.target_temperature(),
            before,
        )

    def test_hold_preserves_mode(self):
        self.start_zone()

        self.simulator.update(60)

        self.command(CommandType.HOLD)

        self.simulator.update(300)

        self.assertEqual(
            self.mode(),
            FactoryMode.HOLD,
        )

    def test_resume_continues_elapsed_time(self):
        self.start_zone()

        self.simulator.update(120)

        self.command(CommandType.HOLD)

        self.simulator.update(300)

        self.command(CommandType.HEATING)

        self.simulator.update(60)

        self.assertAlmostEqual(
            self.elapsed_time(),
            180.0,
        )

    def test_resume_restores_program_target(self):
        self.start_zone(
            start_temperature=25.0,
            end_temperature=225.0,
            duration_minutes=20.0,
        )

        self.simulator.update(600)

        self.command(CommandType.HOLD)

        self.simulator.update(300)

        self.command(CommandType.HEATING)

        self.assertAlmostEqual(
            self.target_temperature(),
            125.0,
        )

    def test_hold_during_initial_preparation(self):
        self.start_zone(
            start_temperature=200.0,
            end_temperature=400.0,
        )

        self.simulator.update(30)

        before = self.measured_temperature()

        self.command(CommandType.HOLD)

        self.simulator.update(300)

        self.assertAlmostEqual(
            self.measured_temperature(),
            before,
        )

        self.assertEqual(
            self.elapsed_time(),
            0.0,
        )

    def test_resume_continues_initial_preparation(self):
        self.start_zone(
            start_temperature=200.0,
            end_temperature=400.0,
        )

        self.simulator.update(30)

        self.command(CommandType.HOLD)

        self.simulator.update(300)

        self.command(CommandType.HEATING)

        self.simulator.update(30)

        self.assertAlmostEqual(
            self.measured_temperature(),
            85.0,
            places=5,
        )

        self.assertEqual(
            self.elapsed_time(),
            0.0,
        )


class TestStopSimulation(ThermalTestCase):

    def test_stopped_zone_timer_remains_zero(self):
        self.start_zone()

        self.simulator.update(120)

        self.command(CommandType.STOP)

        self.simulator.update(300)

        self.assertEqual(
            self.elapsed_time(),
            0.0,
        )

    def test_stopped_zone_remains_stopped(self):
        self.start_zone()

        self.simulator.update(120)

        self.command(CommandType.STOP)

        self.simulator.update(300)

        self.assertEqual(
            self.mode(),
            FactoryMode.STOPPED,
        )

    def test_stop_preserves_configured_program(self):
        program = self.start_zone()

        self.simulator.update(120)

        self.command(CommandType.STOP)

        self.simulator.update(300)

        self.assertEqual(
            self.simulator.read_program(1),
            program,
        )

    def test_restart_requires_initial_preparation_again(self):
        self.start_zone(
            start_temperature=25.0,
            end_temperature=325.0,
            duration_minutes=5.0,
        )

        self.simulator.update(300)

        self.command(CommandType.STOP)

        self.command(CommandType.HEATING)

        self.simulator.update(60)

        self.assertEqual(
            self.elapsed_time(),
            0.0,
        )

        self.assertGreater(
            self.measured_temperature(),
            AMBIENT_TEMPERATURE,
        )


class TestIndependentZoneSimulation(ThermalTestCase):

    def test_heating_one_zone_does_not_heat_other_zones(self):
        self.start_zone(zone_id=1)

        self.simulator.update(60)

        self.assertGreater(
            self.measured_temperature(1),
            AMBIENT_TEMPERATURE,
        )

        for zone_id in (2, 3):
            self.assertAlmostEqual(
                self.measured_temperature(zone_id),
                AMBIENT_TEMPERATURE,
            )

    def test_all_three_zones_can_heat_simultaneously(self):
        for zone_id in (1, 2, 3):
            self.start_zone(zone_id=zone_id)

        self.simulator.update(60)

        for zone_id in (1, 2, 3):
            self.assertGreater(
                self.measured_temperature(zone_id),
                AMBIENT_TEMPERATURE,
            )

            self.assertAlmostEqual(
                self.elapsed_time(zone_id),
                60.0,
            )

    def test_zones_have_independent_targets(self):
        self.start_zone(
            zone_id=1,
            end_temperature=225.0,
            duration_minutes=20.0,
        )

        self.start_zone(
            zone_id=2,
            end_temperature=425.0,
            duration_minutes=20.0,
        )

        self.simulator.update(600)

        self.assertAlmostEqual(
            self.target_temperature(1),
            125.0,
        )

        self.assertAlmostEqual(
            self.target_temperature(2),
            225.0,
        )

    def test_zones_have_independent_initial_preparation(self):
        self.start_zone(
            zone_id=1,
            start_temperature=25.0,
        )

        self.start_zone(
            zone_id=2,
            start_temperature=200.0,
            end_temperature=400.0,
        )

        self.simulator.update(60)

        self.assertAlmostEqual(
            self.elapsed_time(1),
            60.0,
        )

        self.assertEqual(
            self.elapsed_time(2),
            0.0,
        )

    def test_hold_does_not_freeze_other_zone_timers(self):
        self.start_zone(zone_id=1)
        self.start_zone(zone_id=2)

        self.simulator.update(60)

        self.command(
            CommandType.HOLD,
            zone_id=1,
        )

        self.simulator.update(60)

        self.assertAlmostEqual(
            self.elapsed_time(1),
            60.0,
        )

        self.assertAlmostEqual(
            self.elapsed_time(2),
            120.0,
        )

    def test_stop_does_not_freeze_other_zone_timers(self):
        self.start_zone(zone_id=1)
        self.start_zone(zone_id=2)

        self.simulator.update(60)

        self.command(
            CommandType.STOP,
            zone_id=1,
        )

        self.simulator.update(60)

        self.assertEqual(
            self.elapsed_time(1),
            0.0,
        )

        self.assertAlmostEqual(
            self.elapsed_time(2),
            120.0,
        )

    def test_three_zones_can_have_different_thermal_modes(self):
        for zone_id in (1, 2, 3):
            self.start_zone(zone_id=zone_id)

        self.simulator.update(120)

        self.command(
            CommandType.HOLD,
            zone_id=2,
        )

        self.command(
            CommandType.STOP,
            zone_id=3,
        )

        before = {
            zone_id: self.measured_temperature(zone_id)
            for zone_id in (1, 2, 3)
        }

        self.simulator.update(60)

        self.assertGreater(
            self.measured_temperature(1),
            before[1],
        )

        self.assertAlmostEqual(
            self.measured_temperature(2),
            before[2],
        )

        self.assertLess(
            self.measured_temperature(3),
            before[3],
        )


class TestConnectionIndependentSimulation(ThermalTestCase):

    def test_heating_continues_while_disconnected(self):
        self.start_zone()

        self.simulator.disconnect()

        self.simulator.update(60)

        self.simulator.connect()

        self.assertGreater(
            self.measured_temperature(),
            AMBIENT_TEMPERATURE,
        )

        self.assertAlmostEqual(
            self.elapsed_time(),
            60.0,
        )

    def test_hold_continues_while_disconnected(self):
        self.start_zone()

        self.simulator.update(60)

        self.command(CommandType.HOLD)

        before = self.measured_temperature()

        self.simulator.disconnect()

        self.simulator.update(300)

        self.simulator.connect()

        self.assertAlmostEqual(
            self.measured_temperature(),
            before,
        )

        self.assertAlmostEqual(
            self.elapsed_time(),
            60.0,
        )

    def test_passive_cooling_continues_while_disconnected(self):
        self.warm_zone()

        self.command(CommandType.STOP)

        before = self.measured_temperature()

        self.simulator.disconnect()

        self.simulator.update(60)

        self.simulator.connect()

        self.assertLess(
            self.measured_temperature(),
            before,
        )


class TestSimulationDeterminism(ThermalTestCase):

    def test_heating_is_independent_of_update_partition(self):
        self.start_zone()

        self.simulator.update(120)

        single_update = self.get_zone()

        self.simulator = FactorySimulator()
        self.simulator.connect()

        self.start_zone()

        for _ in range(12):
            self.simulator.update(10)

        multiple_updates = self.get_zone()

        self.assertAlmostEqual(
            single_update.measured_temperature.value,
            multiple_updates.measured_temperature.value,
            places=5,
        )

        self.assertAlmostEqual(
            single_update.target_temperature.value,
            multiple_updates.target_temperature.value,
            places=5,
        )

        self.assertAlmostEqual(
            single_update.elapsed_step_seconds.value,
            multiple_updates.elapsed_step_seconds.value,
            places=5,
        )

    def test_cooling_is_independent_of_update_partition(self):
        self.warm_zone()

        self.command(CommandType.STOP)

        self.simulator.update(120)

        single_update = self.measured_temperature()

        self.simulator = FactorySimulator()
        self.simulator.connect()

        self.warm_zone()

        self.command(CommandType.STOP)

        for _ in range(12):
            self.simulator.update(10)

        multiple_updates = self.measured_temperature()

        self.assertAlmostEqual(
            single_update,
            multiple_updates,
            places=5,
        )

    def test_initial_preparation_is_independent_of_update_partition(self):
        self.start_zone(
            start_temperature=100.0,
            end_temperature=300.0,
        )

        self.simulator.update(120)

        single_update = self.get_zone()

        self.simulator = FactorySimulator()
        self.simulator.connect()

        self.start_zone(
            start_temperature=100.0,
            end_temperature=300.0,
        )

        for _ in range(12):
            self.simulator.update(10)

        multiple_updates = self.get_zone()

        self.assertAlmostEqual(
            single_update.measured_temperature.value,
            multiple_updates.measured_temperature.value,
            delta=TEMPERATURE_TOLERANCE,
        )

        self.assertAlmostEqual(
            single_update.elapsed_step_seconds.value,
            multiple_updates.elapsed_step_seconds.value,
            delta=TEMPERATURE_TOLERANCE,
        )

    def test_old_snapshot_is_not_modified_by_update(self):
        self.start_zone()

        before = self.simulator.read_snapshot()

        self.simulator.update(60)

        self.assertEqual(
            before.get_zone(1).measured_temperature.value,
            AMBIENT_TEMPERATURE,
        )

        self.assertEqual(
            before.get_zone(1).elapsed_step_seconds.value,
            0.0,
        )

    def test_update_does_not_change_pressure(self):
        before = self.simulator.read_snapshot().pressure.value

        self.start_zone()

        self.simulator.update(300)

        after = self.simulator.read_snapshot().pressure.value

        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
