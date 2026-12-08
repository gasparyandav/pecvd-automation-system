
import unittest

from dataclasses import FrozenInstanceError

from desktop.core.automation_condition_models import (
    AutomationCondition,
    AutomationConditionGroup,
    AutomationConditionType,
    ConditionOperator,
)

from desktop.core.automation_models import (
    AutomationActionType,
    AutomationAction,
    AutomationRule,
    AutomationProfile,
)


def create_condition():
    return AutomationCondition(
        condition_type=(
            AutomationConditionType.STEP_STARTED
        ),
        zone_id=1,
        step_number=4,
    )


def create_action(**overrides):
    values = {
        "action_type": AutomationActionType.HEATING,
        "zone_id": 3,
        "step_number": None,
    }

    values.update(overrides)

    return AutomationAction(**values)


def create_rule(**overrides):
    values = {
        "rule_id": "rule-001",
        "name": "Start Zone 3",
        "condition": create_condition(),
        "action": create_action(),
        "enabled": True,
    }

    values.update(overrides)

    return AutomationRule(**values)


def create_profile(**overrides):
    values = {
        "profile_id": "profile-001",
        "name": "Three-zone automation",
        "version": 1,
        "rules": (create_rule(),),
    }

    values.update(overrides)

    return AutomationProfile(**values)


class TestAutomationActionEnums(unittest.TestCase):

    def test_action_types(self):
        self.assertEqual(
            {item.value for item in AutomationActionType},
            {
                "heating",
                "hold",
                "stop",
                "select_step",
                "start_from_step",
            },
        )


class TestAutomationAction(unittest.TestCase):

    def test_heating_action(self):
        action = create_action()

        self.assertEqual(
            action.action_type,
            AutomationActionType.HEATING,
        )
        self.assertEqual(action.zone_id, 3)
        self.assertIsNone(action.step_number)

    def test_hold_action(self):
        action = create_action(
            action_type=AutomationActionType.HOLD,
        )

        self.assertEqual(
            action.action_type,
            AutomationActionType.HOLD,
        )

    def test_stop_action(self):
        action = create_action(
            action_type=AutomationActionType.STOP,
        )

        self.assertEqual(
            action.action_type,
            AutomationActionType.STOP,
        )

    def test_select_step_action(self):
        action = create_action(
            action_type=AutomationActionType.SELECT_STEP,
            step_number=5,
        )

        self.assertEqual(
            action.action_type,
            AutomationActionType.SELECT_STEP,
        )
        self.assertEqual(action.step_number, 5)

    def test_start_from_step_action(self):
        action = create_action(
            action_type=(
                AutomationActionType.START_FROM_STEP
            ),
            step_number=5,
        )

        self.assertEqual(
            action.action_type,
            AutomationActionType.START_FROM_STEP,
        )
        self.assertEqual(action.step_number, 5)

    def test_all_three_zones_are_supported(self):
        for zone_id in (1, 2, 3):
            with self.subTest(zone_id=zone_id):
                action = create_action(zone_id=zone_id)

                self.assertEqual(
                    action.zone_id,
                    zone_id,
                )

    def test_invalid_zone_id_is_rejected(self):
        for value in (
            None, 0, -1, 4, True, 1.0, "1"
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_action(zone_id=value)

    def test_invalid_action_type_is_rejected(self):
        for value in (
            None, "heating", 123, True
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_action(action_type=value)

    def test_select_step_requires_step_number(self):
        with self.assertRaises(ValueError):
            create_action(
                action_type=(
                    AutomationActionType.SELECT_STEP
                ),
                step_number=None,
            )

    def test_start_from_step_requires_step_number(self):
        with self.assertRaises(ValueError):
            create_action(
                action_type=(
                    AutomationActionType.START_FROM_STEP
                ),
                step_number=None,
            )

    def test_step_boundaries(self):
        for action_type in (
            AutomationActionType.SELECT_STEP,
            AutomationActionType.START_FROM_STEP,
        ):
            for step_number in (1, 30):
                with self.subTest(
                    action_type=action_type,
                    step_number=step_number,
                ):
                    action = create_action(
                        action_type=action_type,
                        step_number=step_number,
                    )

                    self.assertEqual(
                        action.step_number,
                        step_number,
                    )

    def test_invalid_step_number_is_rejected(self):
        for action_type in (
            AutomationActionType.SELECT_STEP,
            AutomationActionType.START_FROM_STEP,
        ):
            for value in (
                0, -1, 31, True, 1.0, "5"
            ):
                with self.subTest(
                    action_type=action_type,
                    value=value,
                ):
                    with self.assertRaises(ValueError):
                        create_action(
                            action_type=action_type,
                            step_number=value,
                        )

    def test_unexpected_step_number_is_rejected(self):
        for action_type in (
            AutomationActionType.HEATING,
            AutomationActionType.HOLD,
            AutomationActionType.STOP,
        ):
            with self.subTest(action_type=action_type):
                with self.assertRaises(ValueError):
                    create_action(
                        action_type=action_type,
                        step_number=5,
                    )

    def test_action_is_immutable(self):
        action = create_action()

        with self.assertRaises(FrozenInstanceError):
            action.zone_id = 2


class TestAutomationRule(unittest.TestCase):

    def test_create_valid_rule(self):
        rule = create_rule()

        self.assertEqual(rule.rule_id, "rule-001")
        self.assertEqual(rule.name, "Start Zone 3")
        self.assertEqual(
            rule.condition,
            create_condition(),
        )
        self.assertEqual(
            rule.action,
            create_action(),
        )
        self.assertTrue(rule.enabled)

    def test_condition_group_is_supported(self):
        group = AutomationConditionGroup(
            operator=ConditionOperator.AND,
            conditions=(
                create_condition(),
                AutomationCondition(
                    condition_type=(
                        AutomationConditionType
                        .TEMPERATURE_AT_OR_ABOVE
                    ),
                    zone_id=2,
                    temperature=800,
                ),
            ),
        )

        rule = create_rule(condition=group)

        self.assertEqual(rule.condition, group)

    def test_nested_condition_groups_are_supported(self):
        inner_group = AutomationConditionGroup(
            operator=ConditionOperator.OR,
            conditions=(create_condition(),),
        )

        outer_group = AutomationConditionGroup(
            operator=ConditionOperator.AND,
            conditions=(
                inner_group,
                create_condition(),
            ),
        )

        rule = create_rule(condition=outer_group)

        self.assertEqual(
            rule.condition,
            outer_group,
        )

    def test_disabled_rule_is_supported(self):
        rule = create_rule(enabled=False)

        self.assertFalse(rule.enabled)

    def test_rule_is_enabled_by_default(self):
        rule = AutomationRule(
            rule_id="rule-001",
            name="Start Zone 3",
            condition=create_condition(),
            action=create_action(),
        )

        self.assertTrue(rule.enabled)

    def test_invalid_rule_id_is_rejected(self):
        for value in ("", "   ", None, 123, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_rule(rule_id=value)

    def test_invalid_rule_name_is_rejected(self):
        for value in ("", "   ", None, 123, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_rule(name=value)

    def test_invalid_condition_is_rejected(self):
        for value in (
            None, "condition", 123, True, []
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_rule(condition=value)

    def test_invalid_action_is_rejected(self):
        for value in (
            None, "heating", 123, True, []
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_rule(action=value)

    def test_invalid_enabled_value_is_rejected(self):
        for value in (
            None, 0, 1, "true", "false"
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_rule(enabled=value)

    def test_same_zone_condition_is_supported(self):
        rule = create_rule(
            action=create_action(
                action_type=AutomationActionType.STOP,
                zone_id=1,
            ),
        )

        self.assertEqual(
            rule.condition.zone_id,
            rule.action.zone_id,
        )

    def test_rule_is_immutable(self):
        rule = create_rule()

        with self.assertRaises(FrozenInstanceError):
            rule.enabled = False


class TestAutomationProfile(unittest.TestCase):

    def test_create_valid_profile(self):
        profile = create_profile()

        self.assertEqual(
            profile.profile_id,
            "profile-001",
        )
        self.assertEqual(
            profile.name,
            "Three-zone automation",
        )
        self.assertEqual(profile.version, 1)
        self.assertEqual(
            profile.rules,
            (create_rule(),),
        )

    def test_multiple_rules_are_supported(self):
        rules = (
            create_rule(rule_id="rule-001"),
            create_rule(rule_id="rule-002"),
            create_rule(rule_id="rule-003"),
        )

        profile = create_profile(rules=rules)

        self.assertEqual(profile.rules, rules)

    def test_rule_order_is_preserved(self):
        rules = (
            create_rule(rule_id="rule-003"),
            create_rule(rule_id="rule-001"),
            create_rule(rule_id="rule-002"),
        )

        profile = create_profile(rules=rules)

        self.assertEqual(profile.rules, rules)

    def test_empty_profile_is_supported(self):
        profile = create_profile(rules=())

        self.assertEqual(profile.rules, ())

    def test_disabled_rules_are_preserved(self):
        rule = create_rule(enabled=False)

        profile = create_profile(rules=(rule,))

        self.assertFalse(
            profile.rules[0].enabled,
        )

    def test_all_rules_can_be_disabled(self):
        rules = (
            create_rule(
                rule_id="rule-001",
                enabled=False,
            ),
            create_rule(
                rule_id="rule-002",
                enabled=False,
            ),
        )

        profile = create_profile(rules=rules)

        self.assertTrue(
            all(
                not rule.enabled
                for rule in profile.rules
            )
        )

    def test_duplicate_rule_ids_are_rejected(self):
        rules = (
            create_rule(
                rule_id="rule-001",
                name="First rule",
            ),
            create_rule(
                rule_id="rule-001",
                name="Second rule",
            ),
        )

        with self.assertRaises(ValueError):
            create_profile(rules=rules)

    def test_disabled_duplicate_rule_ids_are_rejected(self):
        rules = (
            create_rule(
                rule_id="rule-001",
                enabled=True,
            ),
            create_rule(
                rule_id="rule-001",
                enabled=False,
            ),
        )

        with self.assertRaises(ValueError):
            create_profile(rules=rules)

    def test_duplicate_rule_names_are_supported(self):
        rules = (
            create_rule(
                rule_id="rule-001",
                name="Start zone",
            ),
            create_rule(
                rule_id="rule-002",
                name="Start zone",
            ),
        )

        profile = create_profile(rules=rules)

        self.assertEqual(len(profile.rules), 2)

    def test_invalid_profile_id_is_rejected(self):
        for value in ("", "   ", None, 123, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_profile(profile_id=value)

    def test_invalid_profile_name_is_rejected(self):
        for value in ("", "   ", None, 123, True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_profile(name=value)

    def test_invalid_version_is_rejected(self):
        for value in (
            None, 0, -1, True, 1.0, "1"
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_profile(version=value)

    def test_positive_versions_are_supported(self):
        for version in (1, 2, 100):
            with self.subTest(version=version):
                profile = create_profile(
                    version=version,
                )

                self.assertEqual(
                    profile.version,
                    version,
                )

    def test_invalid_rules_collection_is_rejected(self):
        for value in (
            None,
            "rules",
            {},
            123,
            True,
            {create_rule()},
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_profile(rules=value)

    def test_invalid_rule_object_is_rejected(self):
        for value in (
            None, "rule", 123, True, create_action()
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_profile(rules=(value,))

    def test_rules_are_immutable(self):
        rules = [create_rule()]

        profile = create_profile(rules=rules)

        rules.append(
            create_rule(rule_id="rule-002"),
        )

        self.assertIsInstance(
            profile.rules,
            tuple,
        )
        self.assertEqual(len(profile.rules), 1)

    def test_profile_is_immutable(self):
        profile = create_profile()

        with self.assertRaises(FrozenInstanceError):
            profile.version = 2


if __name__ == "__main__":
    unittest.main()
