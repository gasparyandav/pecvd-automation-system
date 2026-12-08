
import unittest

from dataclasses import FrozenInstanceError

from desktop.core.device_models import FactoryMode

from desktop.core.automation_condition_models import (
    AutomationConditionType,
    ConditionOperator,
    ConditionResult,
    TimeReference,
    AutomationCondition,
    AutomationConditionGroup,
)


def create_condition(**overrides):
    values = {
        "condition_type": (
            AutomationConditionType.TEMPERATURE_AT_OR_ABOVE
        ),
        "zone_id": 1,
        "temperature": 600.0,
        "step_number": None,
        "mode": None,
        "duration_seconds": None,
        "time_reference": None,
        "confirmation_id": None,
    }

    values.update(overrides)

    return AutomationCondition(**values)


def create_step_condition(**overrides):
    values = {
        "condition_type": (
            AutomationConditionType.STEP_STARTED
        ),
        "temperature": None,
        "step_number": 4,
    }

    values.update(overrides)

    return create_condition(**values)


def create_time_condition(**overrides):
    values = {
        "condition_type": (
            AutomationConditionType.TIME_ELAPSED
        ),
        "zone_id": None,
        "temperature": None,
        "duration_seconds": 600.0,
        "time_reference": TimeReference.SESSION,
    }

    values.update(overrides)

    return create_condition(**values)


class TestConditionEnums(unittest.TestCase):

    def test_condition_types(self):
        self.assertEqual(
            {item.value for item in AutomationConditionType},
            {
                "temperature_at_or_above",
                "temperature_at_or_below",
                "step_started",
                "step_completed",
                "program_completed",
                "mode_is",
                "time_elapsed",
                "manual_confirmation",
            },
        )

    def test_condition_operators(self):
        self.assertEqual(
            {item.value for item in ConditionOperator},
            {"and", "or"},
        )

    def test_condition_results(self):
        self.assertEqual(
            {item.value for item in ConditionResult},
            {"true", "false", "unknown"},
        )

    def test_time_references(self):
        self.assertEqual(
            {item.value for item in TimeReference},
            {"session", "zone_step"},
        )


class TestTemperatureConditions(unittest.TestCase):

    def test_temperature_at_or_above(self):
        condition = create_condition()

        self.assertEqual(
            condition.condition_type,
            AutomationConditionType.TEMPERATURE_AT_OR_ABOVE,
        )

        self.assertEqual(condition.zone_id, 1)
        self.assertEqual(condition.temperature, 600.0)

    def test_temperature_at_or_below(self):
        condition = create_condition(
            condition_type=(
                AutomationConditionType.TEMPERATURE_AT_OR_BELOW
            ),
            temperature=100.0,
        )

        self.assertEqual(condition.temperature, 100.0)

    def test_all_three_zones_are_supported(self):
        for zone_id in (1, 2, 3):
            with self.subTest(zone_id=zone_id):
                condition = create_condition(
                    zone_id=zone_id,
                )

                self.assertEqual(
                    condition.zone_id,
                    zone_id,
                )

    def test_invalid_zone_id_is_rejected(self):
        for zone_id in (
            None, 0, -1, 4, True, 1.0, "1"
        ):
            with self.subTest(zone_id=zone_id):
                with self.assertRaises(ValueError):
                    create_condition(
                        zone_id=zone_id,
                    )

    def test_temperature_is_required(self):
        with self.assertRaises(ValueError):
            create_condition(
                temperature=None,
            )

    def test_invalid_temperature_is_rejected(self):
        for value in (
            float("nan"),
            float("inf"),
            float("-inf"),
            True,
            "600",
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_condition(
                        temperature=value,
                    )

    def test_temperature_boundaries(self):
        for value in (0.0, 1100.0):
            with self.subTest(value=value):
                condition = create_condition(
                    temperature=value,
                )

                self.assertEqual(
                    condition.temperature,
                    value,
                )

    def test_negative_threshold_is_supported(self):
        condition = create_condition(
            temperature=-5.0,
        )

        self.assertEqual(
            condition.temperature,
            -5.0,
        )

    def test_overtemperature_threshold_is_supported(self):
        condition = create_condition(
            temperature=1150.0,
        )

        self.assertEqual(
            condition.temperature,
            1150.0,
        )

    def test_unexpected_parameters_are_rejected(self):
        parameters = (
            {"step_number": 4},
            {"mode": FactoryMode.HOLD},
            {"duration_seconds": 60.0},
            {"time_reference": TimeReference.SESSION},
            {"confirmation_id": "confirmation-001"},
        )

        for parameter in parameters:
            with self.subTest(parameter=parameter):
                with self.assertRaises(ValueError):
                    create_condition(**parameter)


class TestStepConditions(unittest.TestCase):

    def test_step_started(self):
        condition = create_step_condition()

        self.assertEqual(
            condition.condition_type,
            AutomationConditionType.STEP_STARTED,
        )

        self.assertEqual(condition.step_number, 4)

    def test_step_completed(self):
        condition = create_step_condition(
            condition_type=(
                AutomationConditionType.STEP_COMPLETED
            ),
            step_number=7,
        )

        self.assertEqual(condition.step_number, 7)

    def test_step_number_is_required(self):
        with self.assertRaises(ValueError):
            create_step_condition(
                step_number=None,
            )

    def test_step_boundaries(self):
        for step_number in (1, 30):
            with self.subTest(step_number=step_number):
                condition = create_step_condition(
                    step_number=step_number,
                )

                self.assertEqual(
                    condition.step_number,
                    step_number,
                )

    def test_invalid_step_number_is_rejected(self):
        for value in (
            0, -1, 31, True, 1.0, "4"
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_step_condition(
                        step_number=value,
                    )

    def test_step_condition_requires_zone(self):
        with self.assertRaises(ValueError):
            create_step_condition(
                zone_id=None,
            )

    def test_unexpected_parameters_are_rejected(self):
        parameters = (
            {"temperature": 600.0},
            {"mode": FactoryMode.HOLD},
            {"duration_seconds": 60.0},
            {"time_reference": TimeReference.SESSION},
            {"confirmation_id": "confirmation-001"},
        )

        for parameter in parameters:
            with self.subTest(parameter=parameter):
                with self.assertRaises(ValueError):
                    create_step_condition(**parameter)


class TestProgramCompletedCondition(unittest.TestCase):

    def create_program_condition(self, **overrides):
        values = {
            "condition_type": (
                AutomationConditionType.PROGRAM_COMPLETED
            ),
            "temperature": None,
        }

        values.update(overrides)

        return create_condition(**values)

    def test_program_completed(self):
        condition = self.create_program_condition(
            zone_id=2,
        )

        self.assertEqual(condition.zone_id, 2)

        self.assertEqual(
            condition.condition_type,
            AutomationConditionType.PROGRAM_COMPLETED,
        )

    def test_program_completed_requires_zone(self):
        with self.assertRaises(ValueError):
            self.create_program_condition(
                zone_id=None,
            )

    def test_unexpected_parameters_are_rejected(self):
        parameters = (
            {"temperature": 600.0},
            {"step_number": 4},
            {"mode": FactoryMode.STOPPED},
            {"duration_seconds": 60.0},
            {"time_reference": TimeReference.SESSION},
            {"confirmation_id": "confirmation-001"},
        )

        for parameter in parameters:
            with self.subTest(parameter=parameter):
                with self.assertRaises(ValueError):
                    self.create_program_condition(
                        **parameter
                    )


class TestModeConditions(unittest.TestCase):

    def create_mode_condition(self, **overrides):
        values = {
            "condition_type": (
                AutomationConditionType.MODE_IS
            ),
            "temperature": None,
            "mode": FactoryMode.HOLD,
        }

        values.update(overrides)

        return create_condition(**values)

    def test_mode_condition(self):
        condition = self.create_mode_condition()

        self.assertEqual(
            condition.mode,
            FactoryMode.HOLD,
        )

    def test_known_factory_modes_are_supported(self):
        for mode in (
            FactoryMode.STOPPED,
            FactoryMode.HEATING,
            FactoryMode.HOLD,
        ):
            with self.subTest(mode=mode):
                condition = self.create_mode_condition(
                    mode=mode,
                )

                self.assertEqual(condition.mode, mode)

    def test_unknown_mode_is_rejected(self):
        with self.assertRaises(ValueError):
            self.create_mode_condition(
                mode=FactoryMode.UNKNOWN,
            )

    def test_mode_is_required(self):
        with self.assertRaises(ValueError):
            self.create_mode_condition(
                mode=None,
            )

    def test_invalid_mode_is_rejected(self):
        for mode in ("hold", 1, True):
            with self.subTest(mode=mode):
                with self.assertRaises(ValueError):
                    self.create_mode_condition(
                        mode=mode,
                    )

    def test_mode_condition_requires_zone(self):
        with self.assertRaises(ValueError):
            self.create_mode_condition(
                zone_id=None,
            )

    def test_unexpected_parameters_are_rejected(self):
        parameters = (
            {"temperature": 600.0},
            {"step_number": 4},
            {"duration_seconds": 60.0},
            {"time_reference": TimeReference.SESSION},
            {"confirmation_id": "confirmation-001"},
        )

        for parameter in parameters:
            with self.subTest(parameter=parameter):
                with self.assertRaises(ValueError):
                    self.create_mode_condition(
                        **parameter
                    )


class TestTimeConditions(unittest.TestCase):

    def test_session_elapsed_time(self):
        condition = create_time_condition()

        self.assertEqual(
            condition.duration_seconds,
            600.0,
        )

        self.assertEqual(
            condition.time_reference,
            TimeReference.SESSION,
        )

        self.assertIsNone(condition.zone_id)

    def test_zone_step_elapsed_time(self):
        condition = create_time_condition(
            time_reference=TimeReference.ZONE_STEP,
            zone_id=2,
            step_number=4,
        )

        self.assertEqual(condition.zone_id, 2)
        self.assertEqual(condition.step_number, 4)

    def test_duration_is_required(self):
        with self.assertRaises(ValueError):
            create_time_condition(
                duration_seconds=None,
            )

    def test_invalid_duration_is_rejected(self):
        for value in (
            -1,
            float("nan"),
            float("inf"),
            float("-inf"),
            True,
            "600",
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_time_condition(
                        duration_seconds=value,
                    )

    def test_zero_duration_is_supported(self):
        condition = create_time_condition(
            duration_seconds=0.0,
        )

        self.assertEqual(
            condition.duration_seconds,
            0.0,
        )

    def test_time_reference_is_required(self):
        with self.assertRaises(ValueError):
            create_time_condition(
                time_reference=None,
            )

    def test_invalid_time_reference_is_rejected(self):
        with self.assertRaises(ValueError):
            create_time_condition(
                time_reference="session",
            )

    def test_session_time_rejects_zone(self):
        with self.assertRaises(ValueError):
            create_time_condition(
                zone_id=1,
            )

    def test_session_time_rejects_step(self):
        with self.assertRaises(ValueError):
            create_time_condition(
                step_number=4,
            )

    def test_zone_step_time_requires_zone(self):
        with self.assertRaises(ValueError):
            create_time_condition(
                time_reference=TimeReference.ZONE_STEP,
                step_number=4,
            )

    def test_zone_step_time_requires_step(self):
        with self.assertRaises(ValueError):
            create_time_condition(
                time_reference=TimeReference.ZONE_STEP,
                zone_id=2,
            )

    def test_invalid_zone_step_reference_is_rejected(self):
        for step_number in (0, 31, True, "4"):
            with self.subTest(step_number=step_number):
                with self.assertRaises(ValueError):
                    create_time_condition(
                        time_reference=TimeReference.ZONE_STEP,
                        zone_id=2,
                        step_number=step_number,
                    )

    def test_invalid_time_zone_is_rejected(self):
        for zone_id in (0, 4, True, "2"):
            with self.subTest(zone_id=zone_id):
                with self.assertRaises(ValueError):
                    create_time_condition(
                        time_reference=TimeReference.ZONE_STEP,
                        zone_id=zone_id,
                        step_number=4,
                    )

    def test_unexpected_parameters_are_rejected(self):
        parameters = (
            {"temperature": 600.0},
            {"mode": FactoryMode.HOLD},
            {"confirmation_id": "confirmation-001"},
        )

        for parameter in parameters:
            with self.subTest(parameter=parameter):
                with self.assertRaises(ValueError):
                    create_time_condition(**parameter)


class TestManualConfirmation(unittest.TestCase):

    def create_manual_condition(self, **overrides):
        values = {
            "condition_type": (
                AutomationConditionType.MANUAL_CONFIRMATION
            ),
            "zone_id": None,
            "temperature": None,
            "confirmation_id": "operator-check-001",
        }

        values.update(overrides)

        return create_condition(**values)

    def test_manual_confirmation(self):
        condition = self.create_manual_condition()

        self.assertEqual(
            condition.confirmation_id,
            "operator-check-001",
        )

    def test_confirmation_id_is_required(self):
        with self.assertRaises(ValueError):
            self.create_manual_condition(
                confirmation_id=None,
            )

    def test_invalid_confirmation_id_is_rejected(self):
        for value in ("", "   ", 123, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    self.create_manual_condition(
                        confirmation_id=value,
                    )

    def test_unexpected_parameters_are_rejected(self):
        parameters = (
            {"zone_id": 1},
            {"temperature": 600.0},
            {"step_number": 4},
            {"mode": FactoryMode.HOLD},
            {"duration_seconds": 60.0},
            {"time_reference": TimeReference.SESSION},
        )

        for parameter in parameters:
            with self.subTest(parameter=parameter):
                with self.assertRaises(ValueError):
                    self.create_manual_condition(
                        **parameter
                    )


class TestAutomationCondition(unittest.TestCase):

    def test_invalid_condition_type_is_rejected(self):
        with self.assertRaises(ValueError):
            create_condition(
                condition_type="temperature_at_or_above",
            )

    def test_condition_is_immutable(self):
        condition = create_condition()

        with self.assertRaises(FrozenInstanceError):
            condition.temperature = 800.0


class TestAutomationConditionGroup(unittest.TestCase):

    def test_and_group(self):
        group = AutomationConditionGroup(
            operator=ConditionOperator.AND,
            conditions=(
                create_condition(),
                create_step_condition(),
            ),
        )

        self.assertEqual(
            group.operator,
            ConditionOperator.AND,
        )

        self.assertEqual(len(group.conditions), 2)

    def test_or_group(self):
        group = AutomationConditionGroup(
            operator=ConditionOperator.OR,
            conditions=(
                create_condition(),
                create_step_condition(),
            ),
        )

        self.assertEqual(
            group.operator,
            ConditionOperator.OR,
        )

    def test_nested_condition_groups(self):
        inner = AutomationConditionGroup(
            operator=ConditionOperator.OR,
            conditions=(
                create_condition(zone_id=1),
                create_condition(zone_id=2),
            ),
        )

        outer = AutomationConditionGroup(
            operator=ConditionOperator.AND,
            conditions=(
                inner,
                create_step_condition(zone_id=3),
            ),
        )

        self.assertIsInstance(
            outer.conditions[0],
            AutomationConditionGroup,
        )

        self.assertEqual(
            outer.conditions[0].operator,
            ConditionOperator.OR,
        )

    def test_empty_group_is_rejected(self):
        with self.assertRaises(ValueError):
            AutomationConditionGroup(
                operator=ConditionOperator.AND,
                conditions=(),
            )

    def test_single_condition_group_is_supported(self):
        group = AutomationConditionGroup(
            operator=ConditionOperator.AND,
            conditions=(create_condition(),),
        )

        self.assertEqual(len(group.conditions), 1)

    def test_invalid_operator_is_rejected(self):
        with self.assertRaises(ValueError):
            AutomationConditionGroup(
                operator="and",
                conditions=(create_condition(),),
            )

    def test_invalid_condition_object_is_rejected(self):
        for value in (None, "condition", {}, 123):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    AutomationConditionGroup(
                        operator=ConditionOperator.AND,
                        conditions=(value,),
                    )

    def test_invalid_collection_is_rejected(self):
        for value in (None, {}, "conditions", 123):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    AutomationConditionGroup(
                        operator=ConditionOperator.AND,
                        conditions=value,
                    )

    def test_conditions_are_immutable(self):
        conditions = [
            create_condition(),
            create_step_condition(),
        ]

        group = AutomationConditionGroup(
            operator=ConditionOperator.AND,
            conditions=conditions,
        )

        conditions.clear()

        self.assertIsInstance(
            group.conditions,
            tuple,
        )

        self.assertEqual(len(group.conditions), 2)

    def test_group_is_immutable(self):
        group = AutomationConditionGroup(
            operator=ConditionOperator.AND,
            conditions=(create_condition(),),
        )

        with self.assertRaises(FrozenInstanceError):
            group.operator = ConditionOperator.OR


if __name__ == "__main__":
    unittest.main()
