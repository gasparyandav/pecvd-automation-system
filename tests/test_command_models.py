
import unittest

from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone

from desktop.core.factory_program_models import (
    FactoryProgram,
    ProgramPoint,
)

from desktop.core.command_models import (
    CommandType,
    CommandSource,
    CommandStatus,
    CommandRequest,
    CommandResult,
)


NOW = datetime(
    2026, 12, 8, 12, 0, 0,
    tzinfo=timezone.utc,
)

LATER = NOW + timedelta(seconds=1)


def create_program(zone_id=1):
    return FactoryProgram(
        program_id="program-001",
        name="Test Program",
        version=1,
        zone_id=zone_id,
        points=(
            ProgramPoint(1, 22.0, 10.0),
            ProgramPoint(2, 200.0, None),
        ),
        equipment_model="CY-PECVD-T01",
    )


def create_request(**overrides):
    values = {
        "command_id": "command-001",
        "command_type": CommandType.HEATING,
        "source": CommandSource.MANUAL,
        "zone_id": 1,
        "requested_at": NOW,
        "session_id": None,
        "step_number": None,
        "program": None,
    }

    values.update(overrides)

    return CommandRequest(**values)


def create_result(**overrides):
    values = {
        "request": create_request(),
        "status": CommandStatus.CONFIRMED,
        "updated_at": LATER,
        "message": None,
        "confirmation_snapshot_id": "snapshot-002",
    }

    values.update(overrides)

    return CommandResult(**values)


class TestCommandEnums(unittest.TestCase):

    def test_command_types(self):
        self.assertEqual(
            {item.value for item in CommandType},
            {
                "heating",
                "hold",
                "stop",
                "select_step",
                "write_program",
            },
        )

    def test_command_sources(self):
        self.assertEqual(
            {item.value for item in CommandSource},
            {
                "manual",
                "automation",
                "system",
            },
        )

    def test_command_statuses(self):
        self.assertEqual(
            {item.value for item in CommandStatus},
            {
                "requested",
                "validated",
                "sent",
                "awaiting_confirmation",
                "confirmed",
                "rejected",
                "failed",
                "unknown",
            },
        )


class TestCommandRequest(unittest.TestCase):

    def test_create_heating_request(self):
        request = create_request()

        self.assertEqual(
            request.command_id,
            "command-001",
        )
        self.assertEqual(
            request.command_type,
            CommandType.HEATING,
        )
        self.assertEqual(
            request.source,
            CommandSource.MANUAL,
        )
        self.assertEqual(request.zone_id, 1)
        self.assertEqual(request.requested_at, NOW)
        self.assertIsNone(request.session_id)
        self.assertIsNone(request.step_number)
        self.assertIsNone(request.program)

    def test_create_hold_request(self):
        request = create_request(
            command_type=CommandType.HOLD,
        )

        self.assertEqual(
            request.command_type,
            CommandType.HOLD,
        )

    def test_create_stop_request(self):
        request = create_request(
            command_type=CommandType.STOP,
        )

        self.assertEqual(
            request.command_type,
            CommandType.STOP,
        )

    def test_all_three_zones_are_supported(self):
        for zone_id in (1, 2, 3):
            with self.subTest(zone_id=zone_id):
                request = create_request(
                    zone_id=zone_id,
                )

                self.assertEqual(
                    request.zone_id,
                    zone_id,
                )

    def test_invalid_zone_id_is_rejected(self):
        for zone_id in (
            0, -1, 4, True, 1.0, "1", None
        ):
            with self.subTest(zone_id=zone_id):
                with self.assertRaises(ValueError):
                    create_request(
                        zone_id=zone_id,
                    )

    def test_invalid_command_id_is_rejected(self):
        for command_id in ("", "   ", None, 123):
            with self.subTest(command_id=command_id):
                with self.assertRaises(ValueError):
                    create_request(
                        command_id=command_id,
                    )

    def test_invalid_command_type_is_rejected(self):
        with self.assertRaises(ValueError):
            create_request(
                command_type="heating",
            )

    def test_invalid_source_is_rejected(self):
        with self.assertRaises(ValueError):
            create_request(
                source="manual",
            )

    def test_naive_timestamp_is_rejected(self):
        with self.assertRaises(ValueError):
            create_request(
                requested_at=datetime(2026, 12, 8),
            )

    def test_invalid_timestamp_is_rejected(self):
        for value in (None, "2026-12-08", 123):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_request(
                        requested_at=value,
                    )

    def test_automation_request_requires_session(self):
        with self.assertRaises(ValueError):
            create_request(
                source=CommandSource.AUTOMATION,
                session_id=None,
            )

    def test_automation_request_with_session(self):
        request = create_request(
            source=CommandSource.AUTOMATION,
            session_id="session-001",
        )

        self.assertEqual(
            request.session_id,
            "session-001",
        )

    def test_manual_request_can_reference_session(self):
        request = create_request(
            session_id="session-001",
        )

        self.assertEqual(
            request.session_id,
            "session-001",
        )

    def test_system_request_is_supported(self):
        request = create_request(
            source=CommandSource.SYSTEM,
            command_type=CommandType.STOP,
        )

        self.assertEqual(
            request.source,
            CommandSource.SYSTEM,
        )

    def test_invalid_session_id_is_rejected(self):
        for session_id in ("", "   ", 123, True):
            with self.subTest(session_id=session_id):
                with self.assertRaises(ValueError):
                    create_request(
                        session_id=session_id,
                    )

    def test_select_step_request(self):
        request = create_request(
            command_type=CommandType.SELECT_STEP,
            step_number=7,
        )

        self.assertEqual(request.step_number, 7)

    def test_select_step_requires_step_number(self):
        with self.assertRaises(ValueError):
            create_request(
                command_type=CommandType.SELECT_STEP,
            )

    def test_select_step_boundaries(self):
        for step_number in (1, 30):
            with self.subTest(step_number=step_number):
                request = create_request(
                    command_type=CommandType.SELECT_STEP,
                    step_number=step_number,
                )

                self.assertEqual(
                    request.step_number,
                    step_number,
                )

    def test_invalid_step_number_is_rejected(self):
        for step_number in (
            0, -1, 31, True, 1.0, "7"
        ):
            with self.subTest(step_number=step_number):
                with self.assertRaises(ValueError):
                    create_request(
                        command_type=CommandType.SELECT_STEP,
                        step_number=step_number,
                    )

    def test_unexpected_step_number_is_rejected(self):
        for command_type in (
            CommandType.HEATING,
            CommandType.HOLD,
            CommandType.STOP,
            CommandType.WRITE_PROGRAM,
        ):
            with self.subTest(command_type=command_type):
                with self.assertRaises(ValueError):
                    create_request(
                        command_type=command_type,
                        step_number=7,
                        program=(
                            create_program()
                            if command_type
                            is CommandType.WRITE_PROGRAM
                            else None
                        ),
                    )

    def test_write_program_request(self):
        program = create_program()

        request = create_request(
            command_type=CommandType.WRITE_PROGRAM,
            program=program,
        )

        self.assertEqual(
            request.program,
            program,
        )

    def test_write_program_requires_program(self):
        with self.assertRaises(ValueError):
            create_request(
                command_type=CommandType.WRITE_PROGRAM,
            )

    def test_invalid_program_object_is_rejected(self):
        for program in ({}, "program", 123):
            with self.subTest(program=program):
                with self.assertRaises(ValueError):
                    create_request(
                        command_type=CommandType.WRITE_PROGRAM,
                        program=program,
                    )

    def test_program_zone_must_match_command_zone(self):
        with self.assertRaises(ValueError):
            create_request(
                command_type=CommandType.WRITE_PROGRAM,
                zone_id=2,
                program=create_program(zone_id=1),
            )

    def test_unexpected_program_is_rejected(self):
        for command_type in (
            CommandType.HEATING,
            CommandType.HOLD,
            CommandType.STOP,
            CommandType.SELECT_STEP,
        ):
            with self.subTest(command_type=command_type):
                with self.assertRaises(ValueError):
                    create_request(
                        command_type=command_type,
                        program=create_program(),
                        step_number=(
                            1
                            if command_type
                            is CommandType.SELECT_STEP
                            else None
                        ),
                    )

    def test_command_request_is_immutable(self):
        request = create_request()

        with self.assertRaises(FrozenInstanceError):
            request.zone_id = 2


class TestCommandResult(unittest.TestCase):

    def test_create_confirmed_result(self):
        result = create_result()

        self.assertEqual(
            result.status,
            CommandStatus.CONFIRMED,
        )
        self.assertEqual(
            result.request.command_id,
            "command-001",
        )
        self.assertEqual(
            result.updated_at,
            LATER,
        )
        self.assertEqual(
            result.confirmation_snapshot_id,
            "snapshot-002",
        )
        self.assertTrue(result.is_successful)

    def test_pending_statuses_are_not_successful(self):
        for status in (
            CommandStatus.REQUESTED,
            CommandStatus.VALIDATED,
            CommandStatus.SENT,
            CommandStatus.AWAITING_CONFIRMATION,
        ):
            with self.subTest(status=status):
                result = create_result(
                    status=status,
                    confirmation_snapshot_id=None,
                )

                self.assertFalse(
                    result.is_successful
                )

    def test_confirmed_result_requires_evidence(self):
        with self.assertRaises(ValueError):
            create_result(
                confirmation_snapshot_id=None,
            )

    def test_invalid_confirmation_id_is_rejected(self):
        for value in ("", "   ", 123, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_result(
                        confirmation_snapshot_id=value,
                    )

    def test_non_confirmed_result_rejects_confirmation_id(self):
        for status in CommandStatus:
            if status is CommandStatus.CONFIRMED:
                continue

            with self.subTest(status=status):
                with self.assertRaises(ValueError):
                    create_result(
                        status=status,
                        message="Test message",
                    )

    def test_rejected_result_requires_reason(self):
        with self.assertRaises(ValueError):
            create_result(
                status=CommandStatus.REJECTED,
                message=None,
                confirmation_snapshot_id=None,
            )

    def test_failed_result_requires_reason(self):
        with self.assertRaises(ValueError):
            create_result(
                status=CommandStatus.FAILED,
                message=None,
                confirmation_snapshot_id=None,
            )

    def test_unknown_result_requires_reason(self):
        with self.assertRaises(ValueError):
            create_result(
                status=CommandStatus.UNKNOWN,
                message=None,
                confirmation_snapshot_id=None,
            )

    def test_rejected_result(self):
        result = create_result(
            status=CommandStatus.REJECTED,
            message="Capability not supported",
            confirmation_snapshot_id=None,
        )

        self.assertFalse(result.is_successful)
        self.assertTrue(result.is_terminal)

    def test_failed_result(self):
        result = create_result(
            status=CommandStatus.FAILED,
            message="Operation explicitly failed",
            confirmation_snapshot_id=None,
        )

        self.assertFalse(result.is_successful)
        self.assertTrue(result.is_terminal)

    def test_unknown_result(self):
        result = create_result(
            status=CommandStatus.UNKNOWN,
            message="Connection lost after sending",
            confirmation_snapshot_id=None,
        )

        self.assertFalse(result.is_successful)
        self.assertFalse(result.is_terminal)
        self.assertTrue(
            result.requires_reconciliation
        )

    def test_terminal_statuses(self):
        for status in (
            CommandStatus.CONFIRMED,
            CommandStatus.REJECTED,
            CommandStatus.FAILED,
        ):
            with self.subTest(status=status):
                result = create_result(
                    status=status,
                    message="Test message",
                    confirmation_snapshot_id=(
                        "snapshot-002"
                        if status
                        is CommandStatus.CONFIRMED
                        else None
                    ),
                )

                self.assertTrue(result.is_terminal)

    def test_pending_statuses_are_not_terminal(self):
        for status in (
            CommandStatus.REQUESTED,
            CommandStatus.VALIDATED,
            CommandStatus.SENT,
            CommandStatus.AWAITING_CONFIRMATION,
        ):
            with self.subTest(status=status):
                result = create_result(
                    status=status,
                    confirmation_snapshot_id=None,
                )

                self.assertFalse(result.is_terminal)

    def test_confirmed_result_requires_no_reconciliation(self):
        result = create_result()

        self.assertFalse(
            result.requires_reconciliation
        )

    def test_invalid_result_status_is_rejected(self):
        with self.assertRaises(ValueError):
            create_result(
                status="confirmed",
            )

    def test_invalid_request_object_is_rejected(self):
        with self.assertRaises(ValueError):
            create_result(
                request="command-001",
            )

    def test_result_timestamp_cannot_precede_request(self):
        with self.assertRaises(ValueError):
            create_result(
                updated_at=NOW - timedelta(seconds=1),
            )

    def test_result_timestamp_can_equal_request_timestamp(self):
        result = create_result(
            status=CommandStatus.REQUESTED,
            updated_at=NOW,
            confirmation_snapshot_id=None,
        )

        self.assertEqual(
            result.updated_at,
            NOW,
        )

    def test_naive_result_timestamp_is_rejected(self):
        with self.assertRaises(ValueError):
            create_result(
                updated_at=datetime(2026, 12, 8),
            )

    def test_invalid_result_timestamp_is_rejected(self):
        for value in (None, "2026-12-08", 123):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_result(
                        updated_at=value,
                    )

    def test_invalid_message_is_rejected(self):
        for message in ("", "   ", 123, True):
            with self.subTest(message=message):
                with self.assertRaises(ValueError):
                    create_result(
                        message=message,
                    )

    def test_result_is_immutable(self):
        result = create_result()

        with self.assertRaises(FrozenInstanceError):
            result.status = CommandStatus.FAILED


if __name__ == "__main__":
    unittest.main()
