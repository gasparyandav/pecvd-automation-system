
import unittest

from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone

from desktop.core.automation_condition_models import (
    AutomationCondition,
    AutomationConditionType,
)

from desktop.core.automation_models import (
    AutomationAction,
    AutomationActionType,
    AutomationRule,
    AutomationProfile,
)

from desktop.core.session_models import (
    SessionStatus,
    RuleExecutionStatus,
    RuleExecutionState,
    AutomationSession,
)


NOW = datetime(
    2026, 1, 1, 12, 0, 0,
    tzinfo=timezone.utc,
)

LATER = NOW + timedelta(seconds=60)


def create_rule(rule_id="rule-001", enabled=True):
    return AutomationRule(
        rule_id=rule_id,
        name=f"Automation {rule_id}",
        condition=AutomationCondition(
            condition_type=(
                AutomationConditionType.STEP_STARTED
            ),
            zone_id=1,
            step_number=4,
        ),
        action=AutomationAction(
            action_type=AutomationActionType.HEATING,
            zone_id=3,
        ),
        enabled=enabled,
    )


def create_profile(rules=None):
    if rules is None:
        rules = (create_rule(),)

    return AutomationProfile(
        profile_id="profile-001",
        name="PECVD automation",
        version=1,
        rules=rules,
    )


def create_rule_state(**overrides):
    values = {
        "rule_id": "rule-001",
        "status": RuleExecutionStatus.PENDING,
        "updated_at": NOW,
        "attempted_at": None,
        "message": None,
    }

    values.update(overrides)

    return RuleExecutionState(**values)


def create_session(**overrides):
    values = {
        "session_id": "session-001",
        "profile": create_profile(),
        "status": SessionStatus.IDLE,
        "created_at": NOW,
        "updated_at": NOW,
        "started_at": None,
        "ended_at": None,
        "rule_states": (create_rule_state(),),
        "inhibited_zone_ids": (),
    }

    values.update(overrides)

    return AutomationSession(**values)


class TestSessionEnums(unittest.TestCase):

    def test_session_statuses(self):
        self.assertEqual(
            {item.value for item in SessionStatus},
            {
                "idle",
                "armed",
                "running",
                "suspended",
                "completed",
                "aborted",
                "fault",
            },
        )

    def test_rule_execution_statuses(self):
        self.assertEqual(
            {
                item.value
                for item in RuleExecutionStatus
            },
            {
                "pending",
                "executing",
                "succeeded",
                "failed",
                "unknown",
                "skipped",
            },
        )


class TestRuleExecutionState(unittest.TestCase):

    def test_create_pending_state(self):
        state = create_rule_state()

        self.assertEqual(state.rule_id, "rule-001")
        self.assertEqual(
            state.status,
            RuleExecutionStatus.PENDING,
        )
        self.assertEqual(state.updated_at, NOW)
        self.assertIsNone(state.attempted_at)
        self.assertIsNone(state.message)

    def test_create_executing_state(self):
        state = create_rule_state(
            status=RuleExecutionStatus.EXECUTING,
            attempted_at=NOW,
        )

        self.assertEqual(
            state.status,
            RuleExecutionStatus.EXECUTING,
        )
        self.assertEqual(state.attempted_at, NOW)

    def test_create_succeeded_state(self):
        state = create_rule_state(
            status=RuleExecutionStatus.SUCCEEDED,
            attempted_at=NOW,
            updated_at=LATER,
        )

        self.assertEqual(
            state.status,
            RuleExecutionStatus.SUCCEEDED,
        )

    def test_create_failed_state(self):
        state = create_rule_state(
            status=RuleExecutionStatus.FAILED,
            attempted_at=NOW,
            updated_at=LATER,
            message="Command failed",
        )

        self.assertEqual(
            state.status,
            RuleExecutionStatus.FAILED,
        )

    def test_create_unknown_state(self):
        state = create_rule_state(
            status=RuleExecutionStatus.UNKNOWN,
            attempted_at=NOW,
            updated_at=LATER,
            message="Connection lost",
        )

        self.assertEqual(
            state.status,
            RuleExecutionStatus.UNKNOWN,
        )

    def test_create_skipped_state(self):
        state = create_rule_state(
            status=RuleExecutionStatus.SKIPPED,
            message="Rule disabled",
        )

        self.assertEqual(
            state.status,
            RuleExecutionStatus.SKIPPED,
        )
        self.assertIsNone(state.attempted_at)

    def test_invalid_rule_id_is_rejected(self):
        for value in ("", "   ", None, 123, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_rule_state(rule_id=value)

    def test_invalid_status_is_rejected(self):
        for value in (None, "pending", 1, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_rule_state(status=value)

    def test_invalid_updated_at_is_rejected(self):
        for value in (
            None,
            "2026-01-01",
            123,
            datetime(2026, 1, 1),
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_rule_state(updated_at=value)

    def test_invalid_attempted_at_is_rejected(self):
        for value in (
            "2026-01-01",
            123,
            datetime(2026, 1, 1),
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_rule_state(
                        status=(
                            RuleExecutionStatus.EXECUTING
                        ),
                        attempted_at=value,
                    )

    def test_attempted_states_require_timestamp(self):
        for status in (
            RuleExecutionStatus.EXECUTING,
            RuleExecutionStatus.SUCCEEDED,
            RuleExecutionStatus.FAILED,
            RuleExecutionStatus.UNKNOWN,
        ):
            with self.subTest(status=status):
                with self.assertRaises(ValueError):
                    create_rule_state(
                        status=status,
                        attempted_at=None,
                        message="Example",
                    )

    def test_pending_rejects_attempt_timestamp(self):
        with self.assertRaises(ValueError):
            create_rule_state(attempted_at=NOW)

    def test_skipped_rejects_attempt_timestamp(self):
        with self.assertRaises(ValueError):
            create_rule_state(
                status=RuleExecutionStatus.SKIPPED,
                attempted_at=NOW,
                message="Rule disabled",
            )

    def test_attempt_cannot_follow_update(self):
        with self.assertRaises(ValueError):
            create_rule_state(
                status=RuleExecutionStatus.EXECUTING,
                attempted_at=LATER,
                updated_at=NOW,
            )

    def test_failed_unknown_and_skipped_require_reason(self):
        for status in (
            RuleExecutionStatus.FAILED,
            RuleExecutionStatus.UNKNOWN,
            RuleExecutionStatus.SKIPPED,
        ):
            attempted_at = (
                None
                if status == RuleExecutionStatus.SKIPPED
                else NOW
            )

            for message in (None, "", "   "):
                with self.subTest(
                    status=status,
                    message=message,
                ):
                    with self.assertRaises(ValueError):
                        create_rule_state(
                            status=status,
                            attempted_at=attempted_at,
                            message=message,
                        )

    def test_invalid_message_is_rejected(self):
        for value in ("", "   ", 123, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_rule_state(message=value)

    def test_only_pending_state_is_eligible(self):
        for status in RuleExecutionStatus:
            attempted_at = (
                None
                if status in (
                    RuleExecutionStatus.PENDING,
                    RuleExecutionStatus.SKIPPED,
                )
                else NOW
            )

            state = create_rule_state(
                status=status,
                attempted_at=attempted_at,
                message="Example",
            )

            with self.subTest(status=status):
                self.assertEqual(
                    state.is_pending,
                    status == RuleExecutionStatus.PENDING,
                )

    def test_unknown_requires_reconciliation(self):
        state = create_rule_state(
            status=RuleExecutionStatus.UNKNOWN,
            attempted_at=NOW,
            message="Connection lost",
        )

        self.assertTrue(state.requires_reconciliation)

    def test_pending_requires_no_reconciliation(self):
        state = create_rule_state()

        self.assertFalse(state.requires_reconciliation)

    def test_state_is_immutable(self):
        state = create_rule_state()

        with self.assertRaises(FrozenInstanceError):
            state.status = RuleExecutionStatus.SUCCEEDED


class TestAutomationSession(unittest.TestCase):

    def test_create_idle_session(self):
        session = create_session()

        self.assertEqual(
            session.session_id,
            "session-001",
        )
        self.assertEqual(
            session.status,
            SessionStatus.IDLE,
        )
        self.assertEqual(session.profile.version, 1)
        self.assertEqual(session.created_at, NOW)
        self.assertIsNone(session.started_at)
        self.assertIsNone(session.ended_at)

    def test_create_armed_session(self):
        session = create_session(
            status=SessionStatus.ARMED,
        )

        self.assertEqual(
            session.status,
            SessionStatus.ARMED,
        )

    def test_create_running_session(self):
        session = create_session(
            status=SessionStatus.RUNNING,
            started_at=NOW,
        )

        self.assertEqual(
            session.status,
            SessionStatus.RUNNING,
        )

    def test_create_suspended_session(self):
        session = create_session(
            status=SessionStatus.SUSPENDED,
            started_at=NOW,
            updated_at=LATER,
        )

        self.assertEqual(
            session.status,
            SessionStatus.SUSPENDED,
        )

    def test_create_completed_session(self):
        session = create_session(
            status=SessionStatus.COMPLETED,
            started_at=NOW,
            ended_at=LATER,
            updated_at=LATER,
            rule_states=(
                create_rule_state(
                    status=RuleExecutionStatus.SUCCEEDED,
                    attempted_at=NOW,
                    updated_at=LATER,
                ),
            ),
        )

        self.assertEqual(
            session.status,
            SessionStatus.COMPLETED,
        )
        self.assertEqual(session.ended_at, LATER)

    def test_create_aborted_session_before_start(self):
        session = create_session(
            status=SessionStatus.ABORTED,
            ended_at=LATER,
            updated_at=LATER,
        )

        self.assertIsNone(session.started_at)

    def test_create_fault_session_before_start(self):
        session = create_session(
            status=SessionStatus.FAULT,
            ended_at=LATER,
            updated_at=LATER,
        )

        self.assertEqual(
            session.status,
            SessionStatus.FAULT,
        )

    def test_invalid_session_id_is_rejected(self):
        for value in ("", "   ", None, 123, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_session(session_id=value)

    def test_invalid_profile_is_rejected(self):
        for value in (None, "profile", 123, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_session(profile=value)

    def test_invalid_status_is_rejected(self):
        for value in (None, "running", 123, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_session(status=value)

    def test_required_timestamps_must_be_aware(self):
        for field in ("created_at", "updated_at"):
            for value in (
                None,
                "2026-01-01",
                datetime(2026, 1, 1),
            ):
                with self.subTest(
                    field=field,
                    value=value,
                ):
                    with self.assertRaises(ValueError):
                        create_session(**{field: value})

    def test_optional_timestamps_must_be_aware(self):
        for field in ("started_at", "ended_at"):
            for value in (
                "2026-01-01",
                datetime(2026, 1, 1),
            ):
                with self.subTest(
                    field=field,
                    value=value,
                ):
                    with self.assertRaises(ValueError):
                        create_session(**{field: value})

    def test_update_cannot_precede_creation(self):
        with self.assertRaises(ValueError):
            create_session(
                created_at=LATER,
                updated_at=NOW,
            )

    def test_start_cannot_precede_creation(self):
        with self.assertRaises(ValueError):
            create_session(
                status=SessionStatus.RUNNING,
                started_at=NOW - timedelta(seconds=1),
            )

    def test_start_cannot_follow_update(self):
        with self.assertRaises(ValueError):
            create_session(
                status=SessionStatus.RUNNING,
                started_at=LATER,
            )

    def test_end_cannot_precede_start(self):
        with self.assertRaises(ValueError):
            create_session(
                status=SessionStatus.ABORTED,
                started_at=LATER,
                ended_at=NOW,
                updated_at=LATER,
            )

    def test_end_cannot_precede_creation(self):
        with self.assertRaises(ValueError):
            create_session(
                status=SessionStatus.ABORTED,
                ended_at=NOW - timedelta(seconds=1),
            )

    def test_end_cannot_follow_update(self):
        with self.assertRaises(ValueError):
            create_session(
                status=SessionStatus.ABORTED,
                ended_at=LATER,
                updated_at=NOW,
            )

    def test_idle_and_armed_reject_start_timestamp(self):
        for status in (
            SessionStatus.IDLE,
            SessionStatus.ARMED,
        ):
            with self.subTest(status=status):
                with self.assertRaises(ValueError):
                    create_session(
                        status=status,
                        started_at=NOW,
                    )

    def test_running_suspended_completed_require_start(self):
        for status in (
            SessionStatus.RUNNING,
            SessionStatus.SUSPENDED,
            SessionStatus.COMPLETED,
        ):
            with self.subTest(status=status):
                with self.assertRaises(ValueError):
                    create_session(
                        status=status,
                        started_at=None,
                        ended_at=(
                            NOW
                            if status == SessionStatus.COMPLETED
                            else None
                        ),
                    )

    def test_terminal_sessions_require_end(self):
        for status in (
            SessionStatus.COMPLETED,
            SessionStatus.ABORTED,
            SessionStatus.FAULT,
        ):
            with self.subTest(status=status):
                with self.assertRaises(ValueError):
                    create_session(
                        status=status,
                        started_at=NOW,
                        ended_at=None,
                    )

    def test_non_terminal_sessions_reject_end(self):
        for status in (
            SessionStatus.IDLE,
            SessionStatus.ARMED,
            SessionStatus.RUNNING,
            SessionStatus.SUSPENDED,
        ):
            started_at = (
                NOW
                if status in (
                    SessionStatus.RUNNING,
                    SessionStatus.SUSPENDED,
                )
                else None
            )

            with self.subTest(status=status):
                with self.assertRaises(ValueError):
                    create_session(
                        status=status,
                        started_at=started_at,
                        ended_at=NOW,
                    )

    def test_terminal_status_property(self):
        for status in (
            SessionStatus.ABORTED,
            SessionStatus.FAULT,
        ):
            session = create_session(
                status=status,
                ended_at=NOW,
            )

            with self.subTest(status=status):
                self.assertTrue(session.is_terminal)

    def test_idle_is_not_terminal(self):
        self.assertFalse(
            create_session().is_terminal,
        )

    def test_session_is_immutable(self):
        session = create_session()

        with self.assertRaises(FrozenInstanceError):
            session.status = SessionStatus.RUNNING


class TestSessionRuleStates(unittest.TestCase):

    def test_multiple_rule_states(self):
        profile = create_profile(
            rules=(
                create_rule("rule-001"),
                create_rule("rule-002"),
            ),
        )

        states = (
            create_rule_state(rule_id="rule-001"),
            create_rule_state(rule_id="rule-002"),
        )

        session = create_session(
            profile=profile,
            rule_states=states,
        )

        self.assertEqual(len(session.rule_states), 2)

    def test_missing_rule_state_is_rejected(self):
        with self.assertRaises(ValueError):
            create_session(rule_states=())

    def test_unknown_rule_state_is_rejected(self):
        with self.assertRaises(ValueError):
            create_session(
                rule_states=(
                    create_rule_state(
                        rule_id="unknown-rule",
                    ),
                ),
            )

    def test_duplicate_rule_states_are_rejected(self):
        with self.assertRaises(ValueError):
            create_session(
                rule_states=(
                    create_rule_state(),
                    create_rule_state(),
                ),
            )

    def test_invalid_rule_states_collection(self):
        for value in (None, "states", {}, 123, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_session(rule_states=value)

    def test_invalid_rule_state_object(self):
        for value in (None, "state", 123, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_session(rule_states=(value,))

    def test_rule_states_are_immutable(self):
        states = [create_rule_state()]

        session = create_session(rule_states=states)

        states.clear()

        self.assertIsInstance(session.rule_states, tuple)
        self.assertEqual(len(session.rule_states), 1)

    def test_get_rule_state(self):
        session = create_session()

        self.assertEqual(
            session.get_rule_state("rule-001"),
            create_rule_state(),
        )

    def test_get_unknown_rule_state_is_rejected(self):
        session = create_session()

        with self.assertRaises(ValueError):
            session.get_rule_state("unknown-rule")

    def test_rule_update_cannot_precede_session_creation(self):
        with self.assertRaises(ValueError):
            create_session(
                rule_states=(
                    create_rule_state(
                        updated_at=(
                            NOW - timedelta(seconds=1)
                        ),
                    ),
                ),
            )

    def test_rule_update_cannot_follow_session_update(self):
        with self.assertRaises(ValueError):
            create_session(
                rule_states=(
                    create_rule_state(updated_at=LATER),
                ),
            )

    def test_rule_attempt_requires_started_session(self):
        with self.assertRaises(ValueError):
            create_session(
                rule_states=(
                    create_rule_state(
                        status=(
                            RuleExecutionStatus.EXECUTING
                        ),
                        attempted_at=NOW,
                    ),
                ),
            )

    def test_rule_attempt_cannot_precede_session_start(self):
        with self.assertRaises(ValueError):
            create_session(
                status=SessionStatus.RUNNING,
                started_at=LATER,
                updated_at=LATER,
                rule_states=(
                    create_rule_state(
                        status=(
                            RuleExecutionStatus.SUCCEEDED
                        ),
                        attempted_at=NOW,
                        updated_at=LATER,
                    ),
                ),
            )

    def test_disabled_rule_can_be_skipped(self):
        profile = create_profile(
            rules=(create_rule(enabled=False),),
        )

        session = create_session(
            profile=profile,
            rule_states=(
                create_rule_state(
                    status=RuleExecutionStatus.SKIPPED,
                    message="Rule disabled",
                ),
            ),
        )

        self.assertEqual(
            session.rule_states[0].status,
            RuleExecutionStatus.SKIPPED,
        )

    def test_disabled_rule_cannot_be_pending(self):
        profile = create_profile(
            rules=(create_rule(enabled=False),),
        )

        with self.assertRaises(ValueError):
            create_session(profile=profile)

    def test_disabled_rule_cannot_be_executed(self):
        profile = create_profile(
            rules=(create_rule(enabled=False),),
        )

        with self.assertRaises(ValueError):
            create_session(
                profile=profile,
                status=SessionStatus.RUNNING,
                started_at=NOW,
                rule_states=(
                    create_rule_state(
                        status=(
                            RuleExecutionStatus.EXECUTING
                        ),
                        attempted_at=NOW,
                    ),
                ),
            )

    def test_empty_profile_idle_session(self):
        session = create_session(
            profile=create_profile(rules=()),
            rule_states=(),
        )

        self.assertEqual(session.rule_states, ())

    def test_completed_session_rejects_unresolved_rules(self):
        for status in (
            RuleExecutionStatus.PENDING,
            RuleExecutionStatus.EXECUTING,
            RuleExecutionStatus.UNKNOWN,
            RuleExecutionStatus.FAILED,
        ):
            attempted_at = (
                None
                if status == RuleExecutionStatus.PENDING
                else NOW
            )

            with self.subTest(status=status):
                with self.assertRaises(ValueError):
                    create_session(
                        status=SessionStatus.COMPLETED,
                        started_at=NOW,
                        ended_at=LATER,
                        updated_at=LATER,
                        rule_states=(
                            create_rule_state(
                                status=status,
                                attempted_at=attempted_at,
                                updated_at=LATER,
                                message="Example",
                            ),
                        ),
                    )


class TestSessionInhibitedZones(unittest.TestCase):

    def test_no_inhibited_zones_by_default(self):
        session = create_session()

        self.assertEqual(
            session.inhibited_zone_ids,
            (),
        )

    def test_single_inhibited_zone(self):
        session = create_session(
            inhibited_zone_ids=(3,),
        )

        self.assertTrue(session.is_zone_inhibited(3))
        self.assertFalse(session.is_zone_inhibited(1))

    def test_all_zones_can_be_inhibited(self):
        session = create_session(
            inhibited_zone_ids=(1, 2, 3),
        )

        for zone_id in (1, 2, 3):
            with self.subTest(zone_id=zone_id):
                self.assertTrue(
                    session.is_zone_inhibited(zone_id),
                )

    def test_invalid_zone_ids_are_rejected(self):
        for value in (
            None, 0, -1, 4, True, 1.0, "1"
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_session(
                        inhibited_zone_ids=(value,),
                    )

    def test_duplicate_inhibited_zones_are_rejected(self):
        with self.assertRaises(ValueError):
            create_session(
                inhibited_zone_ids=(3, 3),
            )

    def test_invalid_zone_collection_is_rejected(self):
        for value in (None, "3", {}, 3, True, {3}):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_session(
                        inhibited_zone_ids=value,
                    )

    def test_inhibited_zones_are_immutable(self):
        zones = [3]

        session = create_session(
            inhibited_zone_ids=zones,
        )

        zones.append(2)

        self.assertEqual(
            session.inhibited_zone_ids,
            (3,),
        )

    def test_invalid_zone_lookup_is_rejected(self):
        session = create_session()

        for value in (0, 4, True, 1.0, "1"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    session.is_zone_inhibited(value)


if __name__ == "__main__":
    unittest.main()
