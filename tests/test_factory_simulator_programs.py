
"""Tests for factory simulator program management."""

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
    DataQuality,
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
    temperature: float = 200.0,
) -> FactoryProgram:
    """Create a sample factory program."""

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
                temperature=temperature,
                duration_to_next_minutes=10.0,
            ),
            ProgramPoint(
                point_number=3,
                temperature=temperature,
                duration_to_next_minutes=15.0,
            ),
            ProgramPoint(
                point_number=4,
                temperature=100.0,
                duration_to_next_minutes=None,
            ),
        ),
    )


def create_write_request(
    program: FactoryProgram,
) -> CommandRequest:
    """Create a program writing command."""

    return CommandRequest(
        command_id=str(uuid4()),
        command_type=CommandType.WRITE_PROGRAM,
        source=CommandSource.MANUAL,
        zone_id=program.zone_id,
        requested_at=datetime.now(timezone.utc),
        program=program,
    )


class TestFactorySimulatorProgramCapabilities(
    unittest.TestCase
):
    """Test program management capabilities."""

    def setUp(self):
        self.simulator = FactorySimulator()

    def test_read_program_capability(self):
        self.assertTrue(
            self.simulator
            .get_capabilities()
            .can_read_program
        )

    def test_write_program_capability(self):
        self.assertTrue(
            self.simulator
            .get_capabilities()
            .can_write_program
        )

    def test_other_commands_remain_unsupported(self):
        capabilities = (
            self.simulator.get_capabilities()
        )

        for name in (
            "can_heat",
            "can_hold",
            "can_stop",
            "can_select_step",
            "can_global_control",
        ):
            with self.subTest(capability=name):
                self.assertFalse(
                    getattr(capabilities, name)
                )


class TestFactorySimulatorProgramReading(
    unittest.TestCase
):
    """Test program reading."""

    def setUp(self):
        self.simulator = FactorySimulator()
        self.simulator.connect()

    def test_read_program_without_configuration(self):
        for zone_id in (1, 2, 3):
            with self.subTest(zone=zone_id):
                with self.assertRaises(LookupError):
                    self.simulator.read_program(
                        zone_id
                    )

    def test_read_program_while_disconnected(self):
        self.simulator.disconnect()

        with self.assertRaises(ConnectionError):
            self.simulator.read_program(1)

    def test_invalid_zone_ids_are_rejected(self):
        for zone_id in (
            0, 4, -1, True, False, 1.0, "1", None
        ):
            with self.subTest(zone=zone_id):
                with self.assertRaises(ValueError):
                    self.simulator.read_program(
                        zone_id
                    )

    def test_read_written_program(self):
        program = create_program()

        self.simulator.execute_command(
            create_write_request(program)
        )

        result = self.simulator.read_program(1)

        self.assertIsInstance(
            result,
            FactoryProgram,
        )

        self.assertEqual(result, program)

    def test_read_program_does_not_change_zone_state(self):
        program = create_program()

        self.simulator.execute_command(
            create_write_request(program)
        )

        before = (
            self.simulator.read_snapshot().get_zone(1)
        )

        self.simulator.read_program(1)

        after = (
            self.simulator.read_snapshot().get_zone(1)
        )

        for name in (
            "measured_temperature",
            "target_temperature",
            "current_step",
            "elapsed_step_seconds",
            "mode",
            "program_id",
            "fault_codes",
        ):
            with self.subTest(field=name):
                self.assertEqual(
                    getattr(before, name).value,
                    getattr(after, name).value,
                )


class TestFactorySimulatorProgramWriting(
    unittest.TestCase
):
    """Test writing programs to simulated zones."""

    def setUp(self):
        self.simulator = FactorySimulator()
        self.simulator.connect()

    def write_program(
        self,
        program: FactoryProgram,
    ) -> CommandResult:

        return self.simulator.execute_command(
            create_write_request(program)
        )

    def test_write_program_returns_command_result(self):
        result = self.write_program(
            create_program()
        )

        self.assertIsInstance(
            result,
            CommandResult,
        )

    def test_write_program_is_confirmed(self):
        result = self.write_program(
            create_program()
        )

        self.assertEqual(
            result.status,
            CommandStatus.CONFIRMED,
        )

        self.assertTrue(result.is_successful)

    def test_result_references_original_request(self):
        request = create_write_request(
            create_program()
        )

        result = self.simulator.execute_command(
            request
        )

        self.assertEqual(
            result.request,
            request,
        )

    def test_confirmation_snapshot_id_is_present(self):
        result = self.write_program(
            create_program()
        )

        self.assertIsInstance(
            result.confirmation_snapshot_id,
            str,
        )

        self.assertTrue(
            result.confirmation_snapshot_id.strip()
        )

    def test_result_timestamp_is_valid(self):
        request = create_write_request(
            create_program()
        )

        result = self.simulator.execute_command(
            request
        )

        self.assertGreaterEqual(
            result.updated_at,
            request.requested_at,
        )

    def test_write_program_for_all_three_zones(self):
        for zone_id in (1, 2, 3):
            with self.subTest(zone=zone_id):

                program = create_program(
                    zone_id=zone_id
                )

                result = self.write_program(program)

                self.assertTrue(
                    result.is_successful
                )

                self.assertEqual(
                    self.simulator.read_program(
                        zone_id
                    ),
                    program,
                )

    def test_programs_are_independent(self):
        programs = {
            zone_id: create_program(
                zone_id=zone_id,
                temperature=200.0 * zone_id,
            )
            for zone_id in (1, 2, 3)
        }

        for program in programs.values():
            self.write_program(program)

        for zone_id, program in programs.items():
            with self.subTest(zone=zone_id):
                self.assertEqual(
                    self.simulator.read_program(
                        zone_id
                    ),
                    program,
                )

    def test_replace_existing_program(self):
        original = create_program(
            version=1,
            temperature=200.0,
        )

        replacement = create_program(
            version=2,
            temperature=400.0,
        )

        self.write_program(original)

        result = self.write_program(replacement)

        self.assertTrue(result.is_successful)

        self.assertEqual(
            self.simulator.read_program(1),
            replacement,
        )

    def test_replacement_does_not_modify_other_programs(self):
        zone1 = create_program(zone_id=1)
        zone2 = create_program(zone_id=2)
        zone3 = create_program(zone_id=3)

        for program in (zone1, zone2, zone3):
            self.write_program(program)

        replacement = create_program(
            zone_id=1,
            version=2,
            temperature=500.0,
        )

        self.write_program(replacement)

        self.assertEqual(
            self.simulator.read_program(2),
            zone2,
        )

        self.assertEqual(
            self.simulator.read_program(3),
            zone3,
        )

    def test_write_program_does_not_start_heating(self):
        self.write_program(create_program())

        zone = (
            self.simulator.read_snapshot().get_zone(1)
        )

        self.assertEqual(
            zone.mode.value,
            FactoryMode.STOPPED,
        )

    def test_write_preserves_measured_temperature(self):
        before = (
            self.simulator.read_snapshot().get_zone(1)
        )

        self.write_program(create_program())

        after = (
            self.simulator.read_snapshot().get_zone(1)
        )

        self.assertEqual(
            before.measured_temperature.value,
            after.measured_temperature.value,
        )

    def test_write_preserves_target_temperature(self):
        before = (
            self.simulator.read_snapshot().get_zone(1)
        )

        self.write_program(create_program())

        after = (
            self.simulator.read_snapshot().get_zone(1)
        )

        self.assertEqual(
            before.target_temperature.value,
            after.target_temperature.value,
        )

    def test_write_sets_initial_step(self):
        self.write_program(create_program())

        zone = (
            self.simulator.read_snapshot().get_zone(1)
        )

        self.assertEqual(
            zone.current_step.value,
            1,
        )

    def test_write_sets_zero_elapsed_time(self):
        self.write_program(create_program())

        zone = (
            self.simulator.read_snapshot().get_zone(1)
        )

        self.assertEqual(
            zone.elapsed_step_seconds.value,
            0.0,
        )

    def test_snapshot_contains_program_id(self):
        program = create_program()

        self.write_program(program)

        zone = (
            self.simulator.read_snapshot().get_zone(1)
        )

        self.assertEqual(
            zone.program_id.value,
            program.program_id,
        )

        self.assertEqual(
            zone.program_id.quality,
            DataQuality.VALID,
        )

    def test_unconfigured_zones_remain_unavailable(self):
        self.write_program(
            create_program(zone_id=1)
        )

        snapshot = self.simulator.read_snapshot()

        for zone_id in (2, 3):
            zone = snapshot.get_zone(zone_id)

            self.assertIsNone(
                zone.program_id.value
            )

            self.assertEqual(
                zone.program_id.quality,
                DataQuality.UNAVAILABLE,
            )

    def test_program_survives_reconnection(self):
        program = create_program()

        self.write_program(program)

        self.simulator.disconnect()
        self.simulator.connect()

        self.assertEqual(
            self.simulator.read_program(1),
            program,
        )

    def test_old_snapshot_remains_unchanged(self):
        old_snapshot = (
            self.simulator.read_snapshot()
        )

        self.write_program(create_program())

        old_zone = old_snapshot.get_zone(1)

        self.assertIsNone(
            old_zone.program_id.value
        )

        self.assertEqual(
            old_zone.program_id.quality,
            DataQuality.UNAVAILABLE,
        )


class TestFactorySimulatorProgramRejection(
    unittest.TestCase
):
    """Test rejected commands and state preservation."""

    def setUp(self):
        self.simulator = FactorySimulator()
        self.simulator.connect()

    def test_write_while_disconnected_is_rejected(self):
        self.simulator.disconnect()

        result = self.simulator.execute_command(
            create_write_request(
                create_program()
            )
        )

        self.assertEqual(
            result.status,
            CommandStatus.REJECTED,
        )

        self.assertFalse(result.is_successful)

    def test_rejected_write_has_reason(self):
        self.simulator.disconnect()

        result = self.simulator.execute_command(
            create_write_request(
                create_program()
            )
        )

        self.assertTrue(result.message)

    def test_rejected_write_has_no_confirmation(self):
        self.simulator.disconnect()

        result = self.simulator.execute_command(
            create_write_request(
                create_program()
            )
        )

        self.assertIsNone(
            result.confirmation_snapshot_id
        )

    def test_rejected_write_does_not_store_program(self):
        self.simulator.disconnect()

        self.simulator.execute_command(
            create_write_request(
                create_program()
            )
        )

        self.simulator.connect()

        with self.assertRaises(LookupError):
            self.simulator.read_program(1)

    def test_rejected_write_preserves_existing_program(self):
        original = create_program(version=1)

        self.simulator.execute_command(
            create_write_request(original)
        )

        self.simulator.disconnect()

        replacement = create_program(
            version=2,
            temperature=500.0,
        )

        self.simulator.execute_command(
            create_write_request(replacement)
        )

        self.simulator.connect()

        self.assertEqual(
            self.simulator.read_program(1),
            original,
        )

    def test_unsupported_commands_are_rejected(self):
        for command_type in (
            CommandType.HEATING,
            CommandType.HOLD,
            CommandType.STOP,
            CommandType.SELECT_STEP,
        ):
            with self.subTest(command=command_type):

                request = CommandRequest(
                    command_id=str(uuid4()),
                    command_type=command_type,
                    source=CommandSource.MANUAL,
                    zone_id=1,
                    requested_at=datetime.now(
                        timezone.utc
                    ),
                    step_number=(
                        1
                        if command_type
                        is CommandType.SELECT_STEP
                        else None
                    ),
                )

                result = (
                    self.simulator.execute_command(
                        request
                    )
                )

                self.assertEqual(
                    result.status,
                    CommandStatus.REJECTED,
                )

    def test_invalid_request_is_rejected(self):
        for request in (None, "command", 123, {}):
            with self.subTest(request=request):
                with self.assertRaises(ValueError):
                    self.simulator.execute_command(
                        request
                    )


if __name__ == "__main__":
    unittest.main()
