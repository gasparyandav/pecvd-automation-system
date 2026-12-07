
import unittest

from desktop.core.condition_engine import ConditionEngine
from desktop.core.recipe_models import (
    Condition,
    ConditionGroup,
    ConditionType,
    ConditionOperator,
)


class TestConditionEngine(unittest.TestCase):

    def setUp(self):
        self.engine = ConditionEngine()

        self.temperatures = {
            1: 200,
            2: 100,
            3: 50,
        }

        self.completed_zones = {3}

        self.completed_steps = {
            (1, "heat_1"),
            (2, "hold_1"),
        }

    def test_temperature_at_or_above(self):
        condition = Condition(
            condition_type=ConditionType.TEMPERATURE_AT_OR_ABOVE,
            zone_id=1,
            temperature=200,
        )

        self.assertTrue(
            self.engine.evaluate(
                condition,
                temperatures=self.temperatures,
            )
        )

    def test_temperature_below_threshold(self):
        condition = Condition(
            condition_type=ConditionType.TEMPERATURE_AT_OR_ABOVE,
            zone_id=2,
            temperature=150,
        )

        self.assertFalse(
            self.engine.evaluate(
                condition,
                temperatures=self.temperatures,
            )
        )

    def test_temperature_at_or_below(self):
        condition = Condition(
            condition_type=ConditionType.TEMPERATURE_AT_OR_BELOW,
            zone_id=3,
            temperature=50,
        )

        self.assertTrue(
            self.engine.evaluate(
                condition,
                temperatures=self.temperatures,
            )
        )

    def test_zone_completed(self):
        condition = Condition(
            condition_type=ConditionType.ZONE_COMPLETED,
            zone_id=3,
        )

        self.assertTrue(
            self.engine.evaluate(
                condition,
                completed_zones=self.completed_zones,
            )
        )

    def test_zone_not_completed(self):
        condition = Condition(
            condition_type=ConditionType.ZONE_COMPLETED,
            zone_id=1,
        )

        self.assertFalse(
            self.engine.evaluate(
                condition,
                completed_zones=self.completed_zones,
            )
        )

    def test_step_completed(self):
        condition = Condition(
            condition_type=ConditionType.STEP_COMPLETED,
            zone_id=1,
            step_id="heat_1",
        )

        self.assertTrue(
            self.engine.evaluate(
                condition,
                completed_steps=self.completed_steps,
            )
        )

    def test_step_not_completed(self):
        condition = Condition(
            condition_type=ConditionType.STEP_COMPLETED,
            zone_id=1,
            step_id="hold_1",
        )

        self.assertFalse(
            self.engine.evaluate(
                condition,
                completed_steps=self.completed_steps,
            )
        )

    def test_time_elapsed(self):
        condition = Condition(
            condition_type=ConditionType.TIME_ELAPSED,
            duration_seconds=60,
        )

        self.assertTrue(
            self.engine.evaluate(
                condition,
                elapsed_seconds=60,
            )
        )

    def test_time_not_elapsed(self):
        condition = Condition(
            condition_type=ConditionType.TIME_ELAPSED,
            duration_seconds=60,
        )

        self.assertFalse(
            self.engine.evaluate(
                condition,
                elapsed_seconds=30,
            )
        )

    def test_manual_confirmation(self):
        condition = Condition(
            condition_type=ConditionType.MANUAL_CONFIRMATION,
            zone_id=1,
        )

        self.assertTrue(
            self.engine.evaluate(
                condition,
                manual_confirmed_zones={1},
            )
        )

    def test_manual_confirmation_not_received(self):
        condition = Condition(
            condition_type=ConditionType.MANUAL_CONFIRMATION,
            zone_id=1,
        )

        self.assertFalse(
            self.engine.evaluate(
                condition,
                manual_confirmed_zones=set(),
            )
        )

    def test_and_group(self):
        group = ConditionGroup(
            operator=ConditionOperator.AND,
            conditions=[
                Condition(
                    condition_type=ConditionType.TEMPERATURE_AT_OR_ABOVE,
                    zone_id=1,
                    temperature=200,
                ),
                Condition(
                    condition_type=ConditionType.ZONE_COMPLETED,
                    zone_id=3,
                ),
            ],
        )

        self.assertTrue(
            self.engine.evaluate(
                group,
                temperatures=self.temperatures,
                completed_zones=self.completed_zones,
            )
        )

    def test_and_group_fails_if_one_condition_is_false(self):
        group = ConditionGroup(
            operator=ConditionOperator.AND,
            conditions=[
                Condition(
                    condition_type=ConditionType.TEMPERATURE_AT_OR_ABOVE,
                    zone_id=1,
                    temperature=200,
                ),
                Condition(
                    condition_type=ConditionType.ZONE_COMPLETED,
                    zone_id=1,
                ),
            ],
        )

        self.assertFalse(
            self.engine.evaluate(
                group,
                temperatures=self.temperatures,
                completed_zones=self.completed_zones,
            )
        )

    def test_or_group(self):
        group = ConditionGroup(
            operator=ConditionOperator.OR,
            conditions=[
                Condition(
                    condition_type=ConditionType.ZONE_COMPLETED,
                    zone_id=1,
                ),
                Condition(
                    condition_type=ConditionType.ZONE_COMPLETED,
                    zone_id=3,
                ),
            ],
        )

        self.assertTrue(
            self.engine.evaluate(
                group,
                completed_zones=self.completed_zones,
            )
        )

    def test_nested_condition_groups(self):
        group = ConditionGroup(
            operator=ConditionOperator.AND,
            conditions=[
                Condition(
                    condition_type=ConditionType.TEMPERATURE_AT_OR_ABOVE,
                    zone_id=1,
                    temperature=200,
                ),
                ConditionGroup(
                    operator=ConditionOperator.OR,
                    conditions=[
                        Condition(
                            condition_type=ConditionType.ZONE_COMPLETED,
                            zone_id=1,
                        ),
                        Condition(
                            condition_type=ConditionType.ZONE_COMPLETED,
                            zone_id=3,
                        ),
                    ],
                ),
            ],
        )

        self.assertTrue(
            self.engine.evaluate(
                group,
                temperatures=self.temperatures,
                completed_zones=self.completed_zones,
            )
        )


if __name__ == "__main__":
    unittest.main()
