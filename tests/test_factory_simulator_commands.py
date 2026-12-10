
"""Tests for factory simulator operating commands."""

import unittest

from datetime import datetime, timezone
from uuid import uuid4

from desktop.communication.factory_simulator import (
    FactorySimulator,
)

from desktop.core.factory_program_models import (
    FactoryProgram,
    ProgramPoint,
)

from desktop.core.device_models import (
    FactoryMode,
)

from desktop.core.command_models import (
    CommandRequest,
    CommandResult,
    CommandSource,
    CommandStatus,
    CommandType,
)


def create_program(
    zone_id: int = 1,
    version: int = 1,
) -> FactoryProgram:
    """Create a sample temperature program."""

    return FactoryProgram(
        program_id=f"program-zone-{zone_id}",
        name=f"Zone {zone_id} program",
        version=version,
        zone_id=zone_id,
        equipment_model="CY-PECVD-T01",
        points=(
            ProgramPoint(
                point_number=1,
                temperature=25.0,
                duration_to_next_minutes=20.0,
            ),
            ProgramPoint(
                point_number=2,
                temperature=200.0,
                duration_to_next_minutes=10.0,
            ),
            ProgramPoint(
                point_number=3,
                temperature=200.0,
                duration_to_next_minutes=None,
            ),
        ),
    )


class SimulatorCommandTestCase(unittest.TestCase):
    """Shared simulator command test helpers."""

    def setUp(self):
        self.simulator = FactorySimulator()
        self.simulator.connect()

    def command(
        self,
        command_type: CommandType,
        zone_id: int = 1,
        program: FactoryProgram | None = None,
    ) -> CommandResult:

        request = CommandRequest(
            command_id=str(uuid4()),
            command_type=command_type,
            source=CommandSource.MANUAL,
            zone_id=zone_id,
            requested_at=datetime.now(timezone.utc),
            program=program,
        )

        return self.simulator.execute_command(
            request
        )

    def configure_zone(
        self,
        zone_id: int = 1,
    ) -> FactoryProgram:

        program = create_program(zone_id)

        result = self.command(
            CommandType.WRITE_PROGRAM,
            zone_id,
            program,
        )

        self.assertTrue(result.is_successful)

        return program

    def get_zone(self, zone_id: int = 1):

        return (
            self.simulator
            .read_snapshot()
            .get_zone(zone_id)
        )

    def start_zone(self, zone_id: int = 1):

        self.configure_zone(zone_id)

        result = self.command(
            CommandType.HEATING,
            zone_id,
        )

        self.assertTrue(result.is_successful)

        return result

    def hold_zone(self, zone_id: int = 1):

        self.start_zone(zone_id)

        result = self.command(
            CommandType.HOLD,
            zone_id,
        )

        self.assertTrue(result.is_successful)

        return result


class TestOperatingCapabilities(
    SimulatorCommandTestCase
):
    """Test supported operating capabilities."""

    def test_heating_capability(self):
        self.assertTrue(
            self.simulator
            .get_capabilities()
            .can_heat
        )

    def test_hold_capability(self):
        self.assertTrue(
            self.simulator
            .get_capabilities()
            .can_hold
        )

    def test_stop_capability(self):
        self.assertTrue(
            self.simulator
            .get_capabilities()
            .can_stop
        )

    def test_select_step_remains_unsupported(self):
        self.assertFalse(
            self.simulator
            .get_capabilities()
            .can_select_step
        )

    def test_global_control_remains_unsupported(self):
        self.assertFalse(
            self.simulator
            .get_capabilities()
            .can_global_control
        )


class TestHeatingCommand(
    SimulatorCommandTestCase
):
    """Test starting and resuming programs."""

    def test_heating_without_program_is_rejected(self):

        result = self.command(
            CommandType.HEATING
        )

        self.assertEqual(
            result.status,
            CommandStatus.REJECTED,
        )

    def test_rejected_heating_preserves_stopped_mode(self):

        self.command(CommandType.HEATING)

        self.assertEqual(
            self.get_zone().mode.value,
            FactoryMode.STOPPED,
        )

    def test_heating_with_program_is_confirmed(self):

        self.configure_zone()

        result = self.command(
            CommandType.HEATING
        )

        self.assertEqual(
            result.status,
            CommandStatus.CONFIRMED,
        )

    def test_heating_changes_zone_mode(self):

        self.start_zone()

        self.assertEqual(
            self.get_zone().mode.value,
            FactoryMode.HEATING,
        )

    def test_heating_has_confirmation_snapshot(self):

        result = self.start_zone()

        self.assertTrue(
            result.confirmation_snapshot_id
        )

    def test_heating_starts_at_initial_step(self):

        self.start_zone()

        self.assertEqual(
            self.get_zone().current_step.value,
            1,
        )

    def test_heating_initial_elapsed_time(self):

        self.start_zone()

        self.assertEqual(
            self.get_zone().elapsed_step_seconds.value,
            0.0,
        )

    def test_heating_does_not_instantly_change_temperature(self):

        self.configure_zone()

        before = (
            self.get_zone()
            .measured_temperature.value
        )

        self.command(CommandType.HEATING)

        self.assertEqual(
            self.get_zone()
            .measured_temperature.value,
            before,
        )

    def test_repeated_heating_is_confirmed(self):

        self.start_zone()

        result = self.command(
            CommandType.HEATING
        )

        self.assertTrue(result.is_successful)

        self.assertEqual(
            self.get_zone().mode.value,
            FactoryMode.HEATING,
        )

    def test_heating_resumes_from_hold(self):

        self.hold_zone()

        result = self.command(
            CommandType.HEATING
        )

        self.assertTrue(result.is_successful)

        self.assertEqual(
            self.get_zone().mode.value,
            FactoryMode.HEATING,
        )

    def test_resume_preserves_current_step(self):

        self.hold_zone()

        before = (
            self.get_zone().current_step.value
        )

        self.command(CommandType.HEATING)

        self.assertEqual(
            self.get_zone().current_step.value,
            before,
        )

    def test_resume_preserves_elapsed_time(self):

        self.hold_zone()

        before = (
            self.get_zone()
            .elapsed_step_seconds.value
        )

        self.command(CommandType.HEATING)

        self.assertEqual(
            self.get_zone()
            .elapsed_step_seconds.value,
            before,
        )


class TestHoldCommand(
    SimulatorCommandTestCase
):
    """Test holding the current temperature."""

    def test_hold_from_stopped_is_rejected(self):

        self.configure_zone()

        result = self.command(
            CommandType.HOLD
        )

        self.assertEqual(
            result.status,
            CommandStatus.REJECTED,
        )

        self.assertEqual(
            self.get_zone().mode.value,
            FactoryMode.STOPPED,
        )

    def test_hold_from_heating_is_confirmed(self):

        self.start_zone()

        result = self.command(
            CommandType.HOLD
        )

        self.assertTrue(result.is_successful)

    def test_hold_changes_zone_mode(self):

        self.hold_zone()

        self.assertEqual(
            self.get_zone().mode.value,
            FactoryMode.HOLD,
        )

    def test_hold_has_confirmation_snapshot(self):

        result = self.hold_zone()

        self.assertTrue(
            result.confirmation_snapshot_id
        )

    def test_hold_captures_measured_temperature(self):

        self.start_zone()

        measured = (
            self.get_zone()
            .measured_temperature.value
        )

        self.command(CommandType.HOLD)

        self.assertEqual(
            self.get_zone()
            .target_temperature.value,
            measured,
        )

    def test_hold_preserves_current_step(self):

        self.start_zone()

        before = (
            self.get_zone().current_step.value
        )

        self.command(CommandType.HOLD)

        self.assertEqual(
            self.get_zone().current_step.value,
            before,
        )

    def test_hold_preserves_elapsed_time(self):

        self.start_zone()

        before = (
            self.get_zone()
            .elapsed_step_seconds.value
        )

        self.command(CommandType.HOLD)

        self.assertEqual(
            self.get_zone()
            .elapsed_step_seconds.value,
            before,
        )

    def test_hold_preserves_program(self):

        program = self.configure_zone()

        self.command(CommandType.HEATING)
        self.command(CommandType.HOLD)

        self.assertEqual(
            self.simulator.read_program(1),
            program,
        )

    def test_repeated_hold_is_confirmed(self):

        self.hold_zone()

        result = self.command(
            CommandType.HOLD
        )

        self.assertTrue(result.is_successful)

        self.assertEqual(
            self.get_zone().mode.value,
            FactoryMode.HOLD,
        )

    def test_repeated_hold_preserves_target(self):

        self.hold_zone()

        before = (
            self.get_zone()
            .target_temperature.value
        )

        self.command(CommandType.HOLD)

        self.assertEqual(
            self.get_zone()
            .target_temperature.value,
            before,
        )


class TestStopCommand(
    SimulatorCommandTestCase
):
    """Test stopping program execution."""

    def test_stop_from_heating_is_confirmed(self):

        self.start_zone()

        result = self.command(
            CommandType.STOP
        )

        self.assertTrue(result.is_successful)

    def test_stop_from_hold_is_confirmed(self):

        self.hold_zone()

        result = self.command(
            CommandType.STOP
        )

        self.assertTrue(result.is_successful)

    def test_stop_changes_zone_mode(self):

        self.start_zone()

        self.command(CommandType.STOP)

        self.assertEqual(
            self.get_zone().mode.value,
            FactoryMode.STOPPED,
        )

    def test_stop_has_confirmation_snapshot(self):

        self.start_zone()

        result = self.command(
            CommandType.STOP
        )

        self.assertTrue(
            result.confirmation_snapshot_id
        )

    def test_stop_resets_current_step(self):

        self.start_zone()

        self.command(CommandType.STOP)

        self.assertEqual(
            self.get_zone().current_step.value,
            1,
        )

    def test_stop_resets_elapsed_time(self):

        self.start_zone()

        self.command(CommandType.STOP)

        self.assertEqual(
            self.get_zone()
            .elapsed_step_seconds.value,
            0.0,
        )

    def test_stop_preserves_program(self):

        program = self.configure_zone()

        self.command(CommandType.HEATING)
        self.command(CommandType.STOP)

        self.assertEqual(
            self.simulator.read_program(1),
            program,
        )

    def test_stop_preserves_measured_temperature(self):

        self.start_zone()

        before = (
            self.get_zone()
            .measured_temperature.value
        )

        self.command(CommandType.STOP)

        self.assertEqual(
            self.get_zone()
            .measured_temperature.value,
            before,
        )

    def test_stop_without_program_is_confirmed(self):

        result = self.command(
            CommandType.STOP
        )

        self.assertTrue(result.is_successful)

    def test_repeated_stop_is_confirmed(self):

        self.start_zone()

        self.command(CommandType.STOP)

        result = self.command(
            CommandType.STOP
        )

        self.assertTrue(result.is_successful)

    def test_heating_after_stop_restarts_program(self):

        self.start_zone()

        self.command(CommandType.STOP)

        result = self.command(
            CommandType.HEATING
        )

        self.assertTrue(result.is_successful)

        zone = self.get_zone()

        self.assertEqual(
            zone.mode.value,
            FactoryMode.HEATING,
        )

        self.assertEqual(
            zone.current_step.value,
            1,
        )

        self.assertEqual(
            zone.elapsed_step_seconds.value,
            0.0,
        )


class TestIndependentZoneCommands(
    SimulatorCommandTestCase
):
    """Test independent zone operation."""

    def test_heating_does_not_start_other_zones(self):

        self.start_zone(1)

        for zone_id in (2, 3):
            self.assertEqual(
                self.get_zone(zone_id).mode.value,
                FactoryMode.STOPPED,
            )

    def test_all_zones_can_heat_simultaneously(self):

        for zone_id in (1, 2, 3):
            self.start_zone(zone_id)

        for zone_id in (1, 2, 3):
            self.assertEqual(
                self.get_zone(zone_id).mode.value,
                FactoryMode.HEATING,
            )

    def test_hold_does_not_pause_other_zones(self):

        self.start_zone(1)
        self.start_zone(2)

        self.command(CommandType.HOLD, 1)

        self.assertEqual(
            self.get_zone(1).mode.value,
            FactoryMode.HOLD,
        )

        self.assertEqual(
            self.get_zone(2).mode.value,
            FactoryMode.HEATING,
        )

    def test_stop_does_not_stop_other_zones(self):

        for zone_id in (1, 2, 3):
            self.start_zone(zone_id)

        self.command(CommandType.STOP, 1)

        self.assertEqual(
            self.get_zone(1).mode.value,
            FactoryMode.STOPPED,
        )

        for zone_id in (2, 3):
            self.assertEqual(
                self.get_zone(zone_id).mode.value,
                FactoryMode.HEATING,
            )

    def test_zones_can_have_different_modes(self):

        self.start_zone(1)
        self.hold_zone(2)

        expected = {
            1: FactoryMode.HEATING,
            2: FactoryMode.HOLD,
            3: FactoryMode.STOPPED,
        }

        for zone_id, mode in expected.items():
            self.assertEqual(
                self.get_zone(zone_id).mode.value,
                mode,
            )


class TestProgramWritingRestrictions(
    SimulatorCommandTestCase
):
    """Test STOPPED-only program writing."""

    def test_write_during_heating_is_rejected(self):

        self.start_zone()

        result = self.command(
            CommandType.WRITE_PROGRAM,
            program=create_program(version=2),
        )

        self.assertEqual(
            result.status,
            CommandStatus.REJECTED,
        )

    def test_write_during_hold_is_rejected(self):

        self.hold_zone()

        result = self.command(
            CommandType.WRITE_PROGRAM,
            program=create_program(version=2),
        )

        self.assertEqual(
            result.status,
            CommandStatus.REJECTED,
        )

    def test_rejected_write_preserves_heating_program(self):

        original = self.configure_zone()

        self.command(CommandType.HEATING)

        self.command(
            CommandType.WRITE_PROGRAM,
            program=create_program(version=2),
        )

        self.assertEqual(
            self.simulator.read_program(1),
            original,
        )

        self.assertEqual(
            self.get_zone().mode.value,
            FactoryMode.HEATING,
        )

    def test_rejected_write_preserves_hold_program(self):

        original = self.configure_zone()

        self.command(CommandType.HEATING)
        self.command(CommandType.HOLD)

        self.command(
            CommandType.WRITE_PROGRAM,
            program=create_program(version=2),
        )

        self.assertEqual(
            self.simulator.read_program(1),
            original,
        )

        self.assertEqual(
            self.get_zone().mode.value,
            FactoryMode.HOLD,
        )

    def test_write_after_stop_is_confirmed(self):

        self.start_zone()

        self.command(CommandType.STOP)

        replacement = create_program(version=2)

        result = self.command(
            CommandType.WRITE_PROGRAM,
            program=replacement,
        )

        self.assertTrue(result.is_successful)

        self.assertEqual(
            self.simulator.read_program(1),
            replacement,
        )

    def test_write_to_stopped_zone_while_another_heats(self):

        self.start_zone(1)

        program = create_program(zone_id=2)

        result = self.command(
            CommandType.WRITE_PROGRAM,
            zone_id=2,
            program=program,
        )

        self.assertTrue(result.is_successful)

        self.assertEqual(
            self.get_zone(1).mode.value,
            FactoryMode.HEATING,
        )

        self.assertEqual(
            self.get_zone(2).mode.value,
            FactoryMode.STOPPED,
        )

    def test_read_program_during_heating(self):

        program = self.configure_zone()

        self.command(CommandType.HEATING)

        self.assertEqual(
            self.simulator.read_program(1),
            program,
        )

    def test_read_program_during_hold(self):

        program = self.configure_zone()

        self.command(CommandType.HEATING)
        self.command(CommandType.HOLD)

        self.assertEqual(
            self.simulator.read_program(1),
            program,
        )


class TestOperatingCommandConnection(
    SimulatorCommandTestCase
):
    """Test connection-related command behavior."""

    def test_heating_while_disconnected_is_rejected(self):

        self.configure_zone()

        self.simulator.disconnect()

        result = self.command(
            CommandType.HEATING
        )

        self.assertEqual(
            result.status,
            CommandStatus.REJECTED,
        )

    def test_hold_while_disconnected_is_rejected(self):

        self.start_zone()

        self.simulator.disconnect()

        result = self.command(
            CommandType.HOLD
        )

        self.assertEqual(
            result.status,
            CommandStatus.REJECTED,
        )

    def test_stop_while_disconnected_is_rejected(self):

        self.start_zone()

        self.simulator.disconnect()

        result = self.command(
            CommandType.STOP
        )

        self.assertEqual(
            result.status,
            CommandStatus.REJECTED,
        )

    def test_disconnect_does_not_stop_heating(self):

        self.start_zone()

        self.simulator.disconnect()
        self.simulator.connect()

        self.assertEqual(
            self.get_zone().mode.value,
            FactoryMode.HEATING,
        )

    def test_disconnect_preserves_hold_mode(self):

        self.hold_zone()

        self.simulator.disconnect()
        self.simulator.connect()

        self.assertEqual(
            self.get_zone().mode.value,
            FactoryMode.HOLD,
        )

    def test_rejected_disconnected_stop_preserves_mode(self):

        self.start_zone()

        self.simulator.disconnect()

        self.command(CommandType.STOP)

        self.simulator.connect()

        self.assertEqual(
            self.get_zone().mode.value,
            FactoryMode.HEATING,
        )


if __name__ == "__main__":
    unittest.main()
