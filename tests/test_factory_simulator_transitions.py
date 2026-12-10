
"""Tests for automatic factory simulator step transitions."""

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
COOLING_TIME_CONSTANT = 600.0
TEMPERATURE_TOLERANCE = 0.1


def create_program(
    zone_id=1,
    start_temperature=25.0,
    heating_temperature=325.0,
    final_temperature=100.0,
    heating_minutes=5.0,
    maintenance_minutes=10.0,
    cooling_minutes=15.0,
):
    """Create a three-step factory program."""

    return FactoryProgram(
        program_id=f"transition-program-zone-{zone_id}",
        name=f"Transition program zone {zone_id}",
        version=1,
        zone_id=zone_id,
        equipment_model="CY-PECVD-T01",
        points=(
            ProgramPoint(
                point_number=1,
                temperature=start_temperature,
                duration_to_next_minutes=heating_minutes,
            ),
            ProgramPoint(
                point_number=2,
                temperature=heating_temperature,
                duration_to_next_minutes=maintenance_minutes,
            ),
            ProgramPoint(
                point_number=3,
                temperature=heating_temperature,
                duration_to_next_minutes=cooling_minutes,
            ),
            ProgramPoint(
                point_number=4,
                temperature=final_temperature,
                duration_to_next_minutes=None,
            ),
        ),
    )


class TransitionTestCase(unittest.TestCase):
    """Shared helpers for transition tests."""

    def setUp(self):
        self.simulator = FactorySimulator()
        self.simulator.connect()

    def command(
        self,
        command_type,
        zone_id=1,
        program=None,
    ):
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

    def start_zone(self, zone_id=1, **kwargs):
        program = create_program(
            zone_id=zone_id,
            **kwargs,
        )

        self.command(
            CommandType.WRITE_PROGRAM,
            zone_id=zone_id,
            program=program,
        )

        self.command(
            CommandType.HEATING,
            zone_id=zone_id,
        )

        return program

    def get_zone(self, zone_id=1):
        return self.simulator.read_snapshot().get_zone(
            zone_id
        )

    def step(self, zone_id=1):
        return self.get_zone(zone_id).current_step.value

    def elapsed(self, zone_id=1):
        return (
            self.get_zone(zone_id)
            .elapsed_step_seconds.value
        )

    def measured(self, zone_id=1):
        return (
            self.get_zone(zone_id)
            .measured_temperature.value
        )

    def target(self, zone_id=1):
        return (
            self.get_zone(zone_id)
            .target_temperature.value
        )

    def mode(self, zone_id=1):
        return self.get_zone(zone_id).mode.value


class TestAutomaticStepTransitions(TransitionTestCase):

    def test_program_starts_at_first_step(self):
        self.start_zone()

        self.assertEqual(self.step(), 1)

    def test_step_does_not_advance_before_duration(self):
        self.start_zone()

        self.simulator.update(299)

        self.assertEqual(self.step(), 1)

        self.assertAlmostEqual(
            self.elapsed(),
            299.0,
        )

    def test_step_advances_at_exact_duration(self):
        self.start_zone()

        self.simulator.update(300)

        self.assertEqual(self.step(), 2)

    def test_next_step_timer_starts_at_zero(self):
        self.start_zone()

        self.simulator.update(300)

        self.assertEqual(self.step(), 2)

        self.assertAlmostEqual(
            self.elapsed(),
            0.0,
        )

    def test_next_step_target_is_correct(self):
        self.start_zone()

        self.simulator.update(300)

        self.assertEqual(self.step(), 2)

        self.assertAlmostEqual(
            self.target(),
            325.0,
        )

    def test_measured_temperature_is_preserved_at_transition(self):
        self.start_zone()

        self.simulator.update(300)

        self.assertEqual(self.step(), 2)

        self.assertAlmostEqual(
            self.measured(),
            325.0,
            delta=TEMPERATURE_TOLERANCE,
        )

    def test_mode_remains_heating_after_transition(self):
        self.start_zone()

        self.simulator.update(300)

        self.assertEqual(self.step(), 2)

        self.assertEqual(
            self.mode(),
            FactoryMode.HEATING,
        )

    def test_second_step_advances_to_third_step(self):
        self.start_zone()

        self.simulator.update(300)
        self.simulator.update(600)

        self.assertEqual(self.step(), 3)

        self.assertAlmostEqual(
            self.elapsed(),
            0.0,
        )

    def test_transition_does_not_wait_for_target_temperature(self):
        self.start_zone(
            heating_temperature=1025.0,
            heating_minutes=1.0,
        )

        self.simulator.update(60)

        self.assertEqual(self.step(), 2)

        self.assertLess(
            self.measured(),
            1025.0,
        )


class TestRemainingTime(TransitionTestCase):

    def test_remaining_time_is_transferred_to_next_step(self):
        self.start_zone()

        self.simulator.update(360)

        self.assertEqual(self.step(), 2)

        self.assertAlmostEqual(
            self.elapsed(),
            60.0,
        )

    def test_single_update_can_cross_multiple_steps(self):
        self.start_zone()

        self.simulator.update(960)

        self.assertEqual(self.step(), 3)

        self.assertAlmostEqual(
            self.elapsed(),
            60.0,
        )

    def test_fractional_remaining_time_is_preserved(self):
        self.start_zone()

        self.simulator.update(300.25)

        self.assertEqual(self.step(), 2)

        self.assertAlmostEqual(
            self.elapsed(),
            0.25,
        )

    def test_multiple_updates_preserve_remaining_time(self):
        self.start_zone()

        self.simulator.update(200)
        self.simulator.update(150)

        self.assertEqual(self.step(), 2)

        self.assertAlmostEqual(
            self.elapsed(),
            50.0,
        )

    def test_initial_preparation_and_transition_in_one_update(self):
        self.start_zone(
            start_temperature=100.0,
        )

        self.simulator.update(435)

        self.assertEqual(self.step(), 2)

        self.assertAlmostEqual(
            self.elapsed(),
            60.0,
            delta=TEMPERATURE_TOLERANCE,
        )

    def test_initial_preparation_is_not_repeated_at_next_step(self):
        self.start_zone(
            heating_temperature=1025.0,
            heating_minutes=1.0,
        )

        self.simulator.update(90)

        self.assertEqual(self.step(), 2)

        self.assertAlmostEqual(
            self.elapsed(),
            30.0,
        )


class TestMaintenanceAndCooling(TransitionTestCase):

    def test_maintenance_step_preserves_temperature(self):
        self.start_zone()

        self.simulator.update(300)
        self.simulator.update(300)

        self.assertEqual(self.step(), 2)

        self.assertAlmostEqual(
            self.measured(),
            325.0,
            delta=TEMPERATURE_TOLERANCE,
        )

    def test_maintenance_step_advances_timer(self):
        self.start_zone()

        self.simulator.update(450)

        self.assertEqual(self.step(), 2)

        self.assertAlmostEqual(
            self.elapsed(),
            150.0,
        )

    def test_cooling_step_reduces_temperature(self):
        self.start_zone()

        self.simulator.update(900)

        self.assertEqual(self.step(), 3)

        before = self.measured()

        self.simulator.update(60)

        self.assertLess(
            self.measured(),
            before,
        )

    def test_cooling_step_follows_newton_model(self):
        self.start_zone()

        self.simulator.update(900)

        self.assertEqual(self.step(), 3)

        before = self.measured()

        self.simulator.update(120)

        expected = (
            AMBIENT_TEMPERATURE
            + (before - AMBIENT_TEMPERATURE)
            * math.exp(
                -120.0 / COOLING_TIME_CONSTANT
            )
        )

        self.assertAlmostEqual(
            self.measured(),
            expected,
            places=5,
        )

    def test_cooling_step_target_follows_program(self):
        self.start_zone()

        self.simulator.update(1350)

        self.assertEqual(self.step(), 3)

        self.assertAlmostEqual(
            self.target(),
            212.5,
        )

    def test_cooling_does_not_force_measured_to_target(self):
        self.start_zone(
            final_temperature=25.0,
            cooling_minutes=1.0,
        )

        self.simulator.update(930)

        self.assertEqual(self.step(), 3)

        self.assertGreater(
            self.measured(),
            self.target(),
        )


class TestProgramCompletion(TransitionTestCase):

    def test_program_completes_at_total_duration(self):
        self.start_zone()

        self.simulator.update(1800)

        self.assertEqual(
            self.mode(),
            FactoryMode.STOPPED,
        )

    def test_program_does_not_complete_early(self):
        self.start_zone()

        self.simulator.update(1799)

        self.assertEqual(self.step(), 3)

        self.assertEqual(
            self.mode(),
            FactoryMode.HEATING,
        )

    def test_completion_preserves_last_step_number(self):
        self.start_zone()

        self.simulator.update(1800)

        self.assertEqual(self.step(), 3)

    def test_completion_preserves_final_elapsed_time(self):
        self.start_zone()

        self.simulator.update(1800)

        self.assertEqual(self.step(), 3)

        self.assertAlmostEqual(
            self.elapsed(),
            900.0,
        )

    def test_completion_disables_heating_target(self):
        self.start_zone()

        self.simulator.update(1800)

        self.assertEqual(
            self.mode(),
            FactoryMode.STOPPED,
        )

        self.assertAlmostEqual(
            self.target(),
            AMBIENT_TEMPERATURE,
        )

    def test_completion_does_not_wait_for_final_temperature(self):
        self.start_zone(
            final_temperature=25.0,
            cooling_minutes=1.0,
        )

        self.simulator.update(960)

        self.assertEqual(
            self.mode(),
            FactoryMode.STOPPED,
        )

        self.assertGreater(
            self.measured(),
            25.0 + TEMPERATURE_TOLERANCE,
        )

    def test_completion_preserves_program(self):
        program = self.start_zone()

        self.simulator.update(1800)

        self.assertEqual(
            self.mode(),
            FactoryMode.STOPPED,
        )

        self.assertEqual(
            self.simulator.read_program(1),
            program,
        )

    def test_temperature_continues_cooling_after_completion(self):
        self.start_zone()

        self.simulator.update(1800)

        self.assertEqual(
            self.mode(),
            FactoryMode.STOPPED,
        )

        before = self.measured()

        self.simulator.update(60)

        self.assertLess(
            self.measured(),
            before,
        )

    def test_remaining_time_after_completion_is_used_for_cooling(self):
        self.start_zone()

        self.simulator.update(1800)

        self.assertEqual(
            self.mode(),
            FactoryMode.STOPPED,
        )

        final_temperature = self.measured()

        expected = (
            AMBIENT_TEMPERATURE
            + (
                final_temperature
                - AMBIENT_TEMPERATURE
            )
            * math.exp(
                -120.0 / COOLING_TIME_CONSTANT
            )
        )

        self.simulator = FactorySimulator()
        self.simulator.connect()

        self.start_zone()

        self.simulator.update(1920)

        self.assertEqual(
            self.mode(),
            FactoryMode.STOPPED,
        )

        self.assertAlmostEqual(
            self.measured(),
            expected,
            places=5,
        )

    def test_completed_program_does_not_restart_automatically(self):
        self.start_zone()

        self.simulator.update(1800)
        self.simulator.update(3600)

        self.assertEqual(
            self.mode(),
            FactoryMode.STOPPED,
        )

        self.assertEqual(self.step(), 3)

    def test_completed_program_timer_remains_frozen(self):
        self.start_zone()

        self.simulator.update(1800)
        self.simulator.update(600)

        self.assertEqual(self.step(), 3)

        self.assertAlmostEqual(
            self.elapsed(),
            900.0,
        )

    def test_manual_stop_resets_completed_program(self):
        self.start_zone()

        self.simulator.update(1800)

        self.assertEqual(self.step(), 3)

        self.command(CommandType.STOP)

        self.assertEqual(self.step(), 1)

        self.assertAlmostEqual(
            self.elapsed(),
            0.0,
        )

    def test_explicit_heating_restarts_completed_program(self):
        self.start_zone()

        self.simulator.update(1800)

        self.assertEqual(self.step(), 3)

        self.command(CommandType.HEATING)

        self.assertEqual(self.step(), 1)

        self.assertAlmostEqual(
            self.elapsed(),
            0.0,
        )

        self.assertEqual(
            self.mode(),
            FactoryMode.HEATING,
        )

    def test_single_step_program_completes(self):
        program = FactoryProgram(
            program_id="single-step-program",
            name="Single step program",
            version=1,
            zone_id=1,
            equipment_model="CY-PECVD-T01",
            points=(
                ProgramPoint(1, 25.0, 1.0),
                ProgramPoint(2, 85.0, None),
            ),
        )

        self.command(
            CommandType.WRITE_PROGRAM,
            program=program,
        )

        self.command(CommandType.HEATING)

        self.simulator.update(60)

        self.assertEqual(
            self.mode(),
            FactoryMode.STOPPED,
        )

        self.assertEqual(self.step(), 1)

        self.assertAlmostEqual(
            self.elapsed(),
            60.0,
        )

    def test_completion_after_ascending_final_step(self):
        self.start_zone(
            final_temperature=500.0,
        )

        self.simulator.update(1800)

        self.assertEqual(
            self.mode(),
            FactoryMode.STOPPED,
        )

        before = self.measured()

        self.simulator.update(60)

        self.assertLess(
            self.measured(),
            before,
        )


class TestHoldAndResumeTransitions(TransitionTestCase):

    def test_hold_preserves_second_step(self):
        self.start_zone()

        self.simulator.update(400)

        self.assertEqual(self.step(), 2)

        self.command(CommandType.HOLD)

        self.simulator.update(1000)

        self.assertEqual(self.step(), 2)

        self.assertAlmostEqual(
            self.elapsed(),
            100.0,
        )

    def test_resume_continues_second_step(self):
        self.start_zone()

        self.simulator.update(400)

        self.assertEqual(self.step(), 2)

        self.command(CommandType.HOLD)

        self.simulator.update(300)

        self.command(CommandType.HEATING)

        self.simulator.update(100)

        self.assertEqual(self.step(), 2)

        self.assertAlmostEqual(
            self.elapsed(),
            200.0,
        )

    def test_resume_can_cross_step_boundary(self):
        self.start_zone()

        self.simulator.update(800)

        self.assertEqual(self.step(), 2)

        self.command(CommandType.HOLD)

        self.simulator.update(300)

        self.command(CommandType.HEATING)

        self.simulator.update(150)

        self.assertEqual(self.step(), 3)

        self.assertAlmostEqual(
            self.elapsed(),
            50.0,
        )

    def test_hold_preserves_cooling_step_temperature(self):
        self.start_zone()

        self.simulator.update(1000)

        self.assertEqual(self.step(), 3)

        self.command(CommandType.HOLD)

        before = self.measured()

        self.simulator.update(300)

        self.assertAlmostEqual(
            self.measured(),
            before,
        )

        self.assertAlmostEqual(
            self.elapsed(),
            100.0,
        )

    def test_resume_restores_passive_cooling(self):
        self.start_zone()

        self.simulator.update(1000)

        self.assertEqual(self.step(), 3)

        self.command(CommandType.HOLD)

        self.simulator.update(300)

        before = self.measured()

        self.command(CommandType.HEATING)

        self.simulator.update(60)

        self.assertLess(
            self.measured(),
            before,
        )

        self.assertAlmostEqual(
            self.elapsed(),
            160.0,
        )

    def test_hold_prevents_program_completion(self):
        self.start_zone()

        self.simulator.update(1700)

        self.assertEqual(self.step(), 3)

        self.command(CommandType.HOLD)

        self.simulator.update(1000)

        self.assertEqual(
            self.mode(),
            FactoryMode.HOLD,
        )

        self.assertAlmostEqual(
            self.elapsed(),
            800.0,
        )

    def test_resume_can_complete_program(self):
        self.start_zone()

        self.simulator.update(1700)

        self.assertEqual(self.step(), 3)

        self.command(CommandType.HOLD)

        self.simulator.update(300)

        self.command(CommandType.HEATING)

        self.simulator.update(100)

        self.assertEqual(
            self.mode(),
            FactoryMode.STOPPED,
        )

        self.assertEqual(self.step(), 3)


class TestStopDuringProgram(TransitionTestCase):

    def test_stop_during_second_step_resets_position(self):
        self.start_zone()

        self.simulator.update(400)

        self.assertEqual(self.step(), 2)

        self.command(CommandType.STOP)

        self.assertEqual(self.step(), 1)

        self.assertAlmostEqual(
            self.elapsed(),
            0.0,
        )

    def test_stop_during_cooling_resets_position(self):
        self.start_zone()

        self.simulator.update(1000)

        self.assertEqual(self.step(), 3)

        self.command(CommandType.STOP)

        self.assertEqual(self.step(), 1)

        self.assertAlmostEqual(
            self.elapsed(),
            0.0,
        )

    def test_stop_preserves_measured_temperature(self):
        self.start_zone()

        self.simulator.update(400)

        self.assertEqual(self.step(), 2)

        before = self.measured()

        self.command(CommandType.STOP)

        self.assertAlmostEqual(
            self.measured(),
            before,
        )

    def test_stop_prevents_further_transitions(self):
        self.start_zone()

        self.simulator.update(400)

        self.assertEqual(self.step(), 2)

        self.command(CommandType.STOP)

        self.simulator.update(3600)

        self.assertEqual(self.step(), 1)

        self.assertEqual(
            self.mode(),
            FactoryMode.STOPPED,
        )


class TestIndependentZoneTransitions(TransitionTestCase):

    def test_zones_advance_independently(self):
        self.start_zone(
            zone_id=1,
            heating_minutes=5.0,
        )

        self.start_zone(
            zone_id=2,
            heating_minutes=10.0,
        )

        self.simulator.update(300)

        self.assertEqual(self.step(1), 2)
        self.assertEqual(self.step(2), 1)

    def test_three_zones_can_have_different_steps(self):
        self.start_zone(
            zone_id=1,
            heating_minutes=1.0,
            maintenance_minutes=1.0,
        )

        self.start_zone(
            zone_id=2,
            heating_minutes=2.0,
        )

        self.start_zone(
            zone_id=3,
            heating_minutes=10.0,
        )

        self.simulator.update(180)

        self.assertEqual(self.step(1), 3)
        self.assertEqual(self.step(2), 2)
        self.assertEqual(self.step(3), 1)

    def test_completion_does_not_stop_other_zones(self):
        self.start_zone(
            zone_id=1,
            heating_minutes=1.0,
            maintenance_minutes=1.0,
            cooling_minutes=1.0,
        )

        self.start_zone(zone_id=2)
        self.start_zone(zone_id=3)

        self.simulator.update(180)

        self.assertEqual(
            self.mode(1),
            FactoryMode.STOPPED,
        )

        self.assertEqual(
            self.mode(2),
            FactoryMode.HEATING,
        )

        self.assertEqual(
            self.mode(3),
            FactoryMode.HEATING,
        )

    def test_hold_does_not_prevent_other_zone_transition(self):
        self.start_zone(zone_id=1)
        self.start_zone(zone_id=2)

        self.simulator.update(200)

        self.command(
            CommandType.HOLD,
            zone_id=1,
        )

        self.simulator.update(150)

        self.assertEqual(self.step(1), 1)
        self.assertEqual(self.step(2), 2)

        self.assertAlmostEqual(
            self.elapsed(2),
            50.0,
        )

    def test_stop_does_not_prevent_other_zone_transition(self):
        self.start_zone(zone_id=1)
        self.start_zone(zone_id=2)

        self.simulator.update(200)

        self.command(
            CommandType.STOP,
            zone_id=1,
        )

        self.simulator.update(150)

        self.assertEqual(self.step(1), 1)
        self.assertEqual(self.step(2), 2)


class TestTransitionReliability(TransitionTestCase):

    def test_transitions_continue_while_disconnected(self):
        self.start_zone()

        self.simulator.disconnect()

        self.simulator.update(400)

        self.simulator.connect()

        self.assertEqual(self.step(), 2)

        self.assertAlmostEqual(
            self.elapsed(),
            100.0,
        )

    def test_program_can_complete_while_disconnected(self):
        self.start_zone()

        self.simulator.disconnect()

        self.simulator.update(1800)

        self.simulator.connect()

        self.assertEqual(
            self.mode(),
            FactoryMode.STOPPED,
        )

        self.assertEqual(self.step(), 3)

    def test_snapshot_does_not_trigger_transition(self):
        self.start_zone()

        self.simulator.update(299)

        for _ in range(20):
            self.simulator.read_snapshot()

        self.assertEqual(self.step(), 1)

        self.assertAlmostEqual(
            self.elapsed(),
            299.0,
        )

    def test_previous_snapshot_remains_unchanged(self):
        self.start_zone()

        before = self.simulator.read_snapshot()

        self.simulator.update(400)

        self.assertEqual(self.step(), 2)

        self.assertEqual(
            before.get_zone(1).current_step.value,
            1,
        )

        self.assertAlmostEqual(
            before.get_zone(1)
            .elapsed_step_seconds.value,
            0.0,
        )

    def test_transition_results_are_partition_independent(self):
        self.start_zone()

        self.simulator.update(1000)

        first = self.get_zone()

        self.simulator = FactorySimulator()
        self.simulator.connect()

        self.start_zone()

        for _ in range(100):
            self.simulator.update(10)

        second = self.get_zone()

        self.assertEqual(
            first.current_step.value,
            3,
        )

        self.assertEqual(
            first.current_step.value,
            second.current_step.value,
        )

        self.assertAlmostEqual(
            first.elapsed_step_seconds.value,
            second.elapsed_step_seconds.value,
            places=5,
        )

        self.assertAlmostEqual(
            first.measured_temperature.value,
            second.measured_temperature.value,
            places=5,
        )

        self.assertAlmostEqual(
            first.target_temperature.value,
            second.target_temperature.value,
            places=5,
        )

    def test_large_update_completes_program(self):
        self.start_zone()

        self.simulator.update(86400)

        self.assertEqual(
            self.mode(),
            FactoryMode.STOPPED,
        )

        self.assertEqual(self.step(), 3)

        self.assertAlmostEqual(
            self.measured(),
            AMBIENT_TEMPERATURE,
            delta=TEMPERATURE_TOLERANCE,
        )

    def test_program_with_maximum_points(self):
        points = tuple(
            ProgramPoint(
                point_number=number,
                temperature=25.0,
                duration_to_next_minutes=(
                    1.0 if number < 30 else None
                ),
            )
            for number in range(1, 31)
        )

        program = FactoryProgram(
            program_id="maximum-points-program",
            name="Maximum points program",
            version=1,
            zone_id=1,
            equipment_model="CY-PECVD-T01",
            points=points,
        )

        self.command(
            CommandType.WRITE_PROGRAM,
            program=program,
        )

        self.command(CommandType.HEATING)

        self.simulator.update(29 * 60)

        self.assertEqual(
            self.mode(),
            FactoryMode.STOPPED,
        )

        self.assertEqual(self.step(), 29)

        self.assertAlmostEqual(
            self.elapsed(),
            60.0,
        )


if __name__ == "__main__":
    unittest.main()
