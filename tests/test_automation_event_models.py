
import unittest

from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

from desktop.core.automation_event_models import (
    AutomationEventType,
    AutomationEvent,
)


NOW = datetime(
    2026, 12, 8, 12, 0, 0,
    tzinfo=timezone.utc,
)


def create_event(**overrides):
    values = {
        "event_id": "event-001",
        "event_type": AutomationEventType.STEP_STARTED,
        "session_id": "session-001",
        "occurred_at": NOW,
        "zone_id": 1,
        "step_number": 4,
        "program_id": "program-001",
        "confirmation_id": None,
        "evidence_snapshot_id": "snapshot-001",
    }

    values.update(overrides)

    return AutomationEvent(**values)


def create_program_event(**overrides):
    values = {
        "event_type": (
            AutomationEventType.PROGRAM_COMPLETED
        ),
        "step_number": None,
    }

    values.update(overrides)

    return create_event(**values)


def create_manual_event(**overrides):
    values = {
        "event_type": (
            AutomationEventType.MANUAL_CONFIRMATION
        ),
        "zone_id": None,
        "step_number": None,
        "program_id": None,
        "confirmation_id": "operator-check-001",
        "evidence_snapshot_id": None,
    }

    values.update(overrides)

    return create_event(**values)


class TestAutomationEventEnums(unittest.TestCase):

    def test_event_types(self):
        self.assertEqual(
            {item.value for item in AutomationEventType},
            {
                "step_started",
                "step_completed",
                "program_completed",
                "manual_confirmation",
            },
        )


class TestAutomationEvent(unittest.TestCase):

    def test_create_valid_event(self):
        event = create_event()

        self.assertEqual(
            event.event_id,
            "event-001",
        )

        self.assertEqual(
            event.session_id,
            "session-001",
        )

        self.assertEqual(
            event.occurred_at,
            NOW,
        )

    def test_invalid_event_id_is_rejected(self):
        for value in ("", "   ", None, 123, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_event(
                        event_id=value,
                    )

    def test_invalid_event_type_is_rejected(self):
        for value in (
            "step_started", None, 123, True
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_event(
                        event_type=value,
                    )

    def test_session_id_is_required(self):
        with self.assertRaises(ValueError):
            create_event(
                session_id=None,
            )

    def test_invalid_session_id_is_rejected(self):
        for value in ("", "   ", 123, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_event(
                        session_id=value,
                    )

    def test_invalid_timestamp_is_rejected(self):
        for value in (
            None,
            "2026-12-08",
            123,
            True,
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_event(
                        occurred_at=value,
                    )

    def test_naive_timestamp_is_rejected(self):
        with self.assertRaises(ValueError):
            create_event(
                occurred_at=datetime(
                    2026, 12, 8, 12, 0, 0
                ),
            )

    def test_event_is_immutable(self):
        event = create_event()

        with self.assertRaises(FrozenInstanceError):
            event.step_number = 5


class TestStepEvents(unittest.TestCase):

    def test_step_started(self):
        event = create_event()

        self.assertEqual(
            event.event_type,
            AutomationEventType.STEP_STARTED,
        )

        self.assertEqual(
            event.step_number,
            4,
        )

    def test_step_completed(self):
        event = create_event(
            event_type=(
                AutomationEventType.STEP_COMPLETED
            ),
        )

        self.assertEqual(
            event.event_type,
            AutomationEventType.STEP_COMPLETED,
        )

        self.assertEqual(
            event.step_number,
            4,
        )

    def test_all_three_zones_are_supported(self):
        for zone_id in (1, 2, 3):
            with self.subTest(zone_id=zone_id):
                event = create_event(
                    zone_id=zone_id,
                )

                self.assertEqual(
                    event.zone_id,
                    zone_id,
                )

    def test_invalid_zone_id_is_rejected(self):
        for value in (
            None, 0, -1, 4, True, 1.0, "1"
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_event(
                        zone_id=value,
                    )

    def test_step_number_is_required(self):
        with self.assertRaises(ValueError):
            create_event(
                step_number=None,
            )

    def test_step_boundaries(self):
        for step_number in (1, 30):
            with self.subTest(step_number=step_number):
                event = create_event(
                    step_number=step_number,
                )

                self.assertEqual(
                    event.step_number,
                    step_number,
                )

    def test_invalid_step_number_is_rejected(self):
        for value in (
            0, -1, 31, True, 1.0, "4"
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_event(
                        step_number=value,
                    )

    def test_program_id_is_required(self):
        with self.assertRaises(ValueError):
            create_event(
                program_id=None,
            )

    def test_invalid_program_id_is_rejected(self):
        for value in ("", "   ", 123, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_event(
                        program_id=value,
                    )

    def test_evidence_snapshot_id_is_required(self):
        with self.assertRaises(ValueError):
            create_event(
                evidence_snapshot_id=None,
            )

    def test_invalid_evidence_id_is_rejected(self):
        for value in ("", "   ", 123, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_event(
                        evidence_snapshot_id=value,
                    )

    def test_confirmation_id_is_not_allowed(self):
        with self.assertRaises(ValueError):
            create_event(
                confirmation_id="confirmation-001",
            )

    def test_completed_event_requires_zone(self):
        with self.assertRaises(ValueError):
            create_event(
                event_type=(
                    AutomationEventType.STEP_COMPLETED
                ),
                zone_id=None,
            )

    def test_completed_event_requires_step(self):
        with self.assertRaises(ValueError):
            create_event(
                event_type=(
                    AutomationEventType.STEP_COMPLETED
                ),
                step_number=None,
            )

    def test_completed_event_requires_program(self):
        with self.assertRaises(ValueError):
            create_event(
                event_type=(
                    AutomationEventType.STEP_COMPLETED
                ),
                program_id=None,
            )

    def test_completed_event_requires_evidence(self):
        with self.assertRaises(ValueError):
            create_event(
                event_type=(
                    AutomationEventType.STEP_COMPLETED
                ),
                evidence_snapshot_id=None,
            )


class TestProgramCompletedEvent(unittest.TestCase):

    def test_program_completed(self):
        event = create_program_event()

        self.assertEqual(
            event.event_type,
            AutomationEventType.PROGRAM_COMPLETED,
        )

        self.assertEqual(
            event.zone_id,
            1,
        )

        self.assertEqual(
            event.program_id,
            "program-001",
        )

        self.assertIsNone(
            event.step_number,
        )

    def test_program_completed_requires_zone(self):
        with self.assertRaises(ValueError):
            create_program_event(
                zone_id=None,
            )

    def test_invalid_zone_is_rejected(self):
        for value in (0, 4, True, "1"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_program_event(
                        zone_id=value,
                    )

    def test_program_completed_requires_program(self):
        with self.assertRaises(ValueError):
            create_program_event(
                program_id=None,
            )

    def test_invalid_program_id_is_rejected(self):
        for value in ("", "   ", 123, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_program_event(
                        program_id=value,
                    )

    def test_program_completed_requires_evidence(self):
        with self.assertRaises(ValueError):
            create_program_event(
                evidence_snapshot_id=None,
            )

    def test_invalid_evidence_is_rejected(self):
        for value in ("", "   ", 123, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_program_event(
                        evidence_snapshot_id=value,
                    )

    def test_step_number_is_not_allowed(self):
        with self.assertRaises(ValueError):
            create_program_event(
                step_number=30,
            )

    def test_confirmation_id_is_not_allowed(self):
        with self.assertRaises(ValueError):
            create_program_event(
                confirmation_id="confirmation-001",
            )


class TestManualConfirmationEvent(unittest.TestCase):

    def test_manual_confirmation(self):
        event = create_manual_event()

        self.assertEqual(
            event.event_type,
            AutomationEventType.MANUAL_CONFIRMATION,
        )

        self.assertEqual(
            event.confirmation_id,
            "operator-check-001",
        )

        self.assertIsNone(event.zone_id)
        self.assertIsNone(event.step_number)
        self.assertIsNone(event.program_id)
        self.assertIsNone(event.evidence_snapshot_id)

    def test_confirmation_id_is_required(self):
        with self.assertRaises(ValueError):
            create_manual_event(
                confirmation_id=None,
            )

    def test_invalid_confirmation_id_is_rejected(self):
        for value in ("", "   ", 123, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_manual_event(
                        confirmation_id=value,
                    )

    def test_zone_id_is_not_allowed(self):
        with self.assertRaises(ValueError):
            create_manual_event(
                zone_id=1,
            )

    def test_step_number_is_not_allowed(self):
        with self.assertRaises(ValueError):
            create_manual_event(
                step_number=4,
            )

    def test_program_id_is_not_allowed(self):
        with self.assertRaises(ValueError):
            create_manual_event(
                program_id="program-001",
            )

    def test_snapshot_evidence_is_not_allowed(self):
        with self.assertRaises(ValueError):
            create_manual_event(
                evidence_snapshot_id="snapshot-001",
            )

    def test_manual_confirmation_requires_session(self):
        with self.assertRaises(ValueError):
            create_manual_event(
                session_id=None,
            )


if __name__ == "__main__":
    unittest.main()
