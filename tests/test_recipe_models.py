
import unittest

from desktop.core.recipe_models import (
    StepType,
    ConditionType,
    ConditionOperator,
    WaitingBehavior,
    Condition,
    ConditionGroup,
    RecipeStep,
    ZoneRecipe,
    ProcessRecipe,
)


class TestRecipeModels(unittest.TestCase):

    def test_create_heat_step(self):
        step = RecipeStep(
            step_id="heat_1",
            step_type=StepType.HEAT,
            target_temperature=200,
            heating_rate=10,
        )

        self.assertEqual(step.step_type, StepType.HEAT)
        self.assertEqual(step.target_temperature, 200)

    def test_create_hold_step_with_start_condition(self):
        condition = Condition(
            condition_type=ConditionType.TEMPERATURE_AT_OR_ABOVE,
            zone_id=2,
            temperature=100,
        )

        step = RecipeStep(
            step_id="hold_1",
            step_type=StepType.HOLD,
            target_temperature=200,
            heating_rate=5,
            start_condition=ConditionGroup(
                operator=ConditionOperator.AND,
                conditions=[condition],
            ),
        )

        self.assertEqual(
            step.waiting_behavior,
            WaitingBehavior.MAINTAIN_PREVIOUS_TARGET,
        )

    def test_create_multiple_steps_for_zone(self):
        recipe = ZoneRecipe(
            zone_id=1,
            steps=[
                RecipeStep(
                    step_id="heat_1",
                    step_type=StepType.HEAT,
                    target_temperature=200,
                    heating_rate=10,
                ),
                RecipeStep(
                    step_id="hold_1",
                    step_type=StepType.HOLD,
                    target_temperature=200,
                    heating_rate=5,
                ),
                RecipeStep(
                    step_id="cool_1",
                    step_type=StepType.COOL,
                    target_temperature=50,
                ),
                RecipeStep(
                    step_id="complete_1",
                    step_type=StepType.COMPLETE,
                ),
            ],
        )

        self.assertEqual(len(recipe.steps), 4)

    def test_create_process_recipe_with_three_zones(self):
        zones = [
            ZoneRecipe(
                zone_id=zone_id,
                steps=[
                    RecipeStep(
                        step_id=f"complete_{zone_id}",
                        step_type=StepType.COMPLETE,
                    )
                ],
            )
            for zone_id in (1, 2, 3)
        ]

        recipe = ProcessRecipe(zones=zones)

        self.assertEqual(len(recipe.zones), 3)

    def test_condition_group_supports_and_or(self):
        conditions = [
            Condition(
                condition_type=ConditionType.TEMPERATURE_AT_OR_ABOVE,
                zone_id=1,
                temperature=200,
            ),
            Condition(
                condition_type=ConditionType.ZONE_COMPLETED,
                zone_id=2,
            ),
        ]

        group = ConditionGroup(
            operator=ConditionOperator.OR,
            conditions=conditions,
        )

        self.assertEqual(group.operator, ConditionOperator.OR)
        self.assertEqual(len(group.conditions), 2)

    def test_duplicate_zone_ids_are_rejected(self):
        zone = ZoneRecipe(
            zone_id=1,
            steps=[
                RecipeStep(
                    step_id="complete",
                    step_type=StepType.COMPLETE,
                )
            ],
        )

        with self.assertRaises(ValueError):
            ProcessRecipe(zones=[zone, zone])

    def test_negative_temperature_is_rejected(self):
        with self.assertRaises(ValueError):
            RecipeStep(
                step_id="heat_1",
                step_type=StepType.HEAT,
                target_temperature=-10,
                heating_rate=10,
            )

    # Validation tests

    def test_duplicate_step_ids_are_rejected(self):
        with self.assertRaises(ValueError):
            ZoneRecipe(
                zone_id=1,
                steps=[
                    RecipeStep(
                        step_id="heat",
                        step_type=StepType.HEAT,
                        target_temperature=200,
                        heating_rate=10,
                    ),
                    RecipeStep(
                        step_id="heat",
                        step_type=StepType.COMPLETE,
                    ),
                ],
            )

    def test_recipe_without_complete_step_is_rejected(self):
        with self.assertRaises(ValueError):
            ZoneRecipe(
                zone_id=1,
                steps=[
                    RecipeStep(
                        step_id="heat",
                        step_type=StepType.HEAT,
                        target_temperature=200,
                        heating_rate=10,
                    ),
                ],
            )

    def test_complete_must_be_last_step(self):
        with self.assertRaises(ValueError):
            ZoneRecipe(
                zone_id=1,
                steps=[
                    RecipeStep(
                        step_id="complete",
                        step_type=StepType.COMPLETE,
                    ),
                    RecipeStep(
                        step_id="heat",
                        step_type=StepType.HEAT,
                        target_temperature=200,
                        heating_rate=10,
                    ),
                ],
            )

    def test_invalid_zone_id_is_rejected(self):
        with self.assertRaises(ValueError):
            ZoneRecipe(
                zone_id=4,
                steps=[
                    RecipeStep(
                        step_id="complete",
                        step_type=StepType.COMPLETE,
                    )
                ],
            )

    def test_zero_heating_rate_is_rejected(self):
        with self.assertRaises(ValueError):
            RecipeStep(
                step_id="heat",
                step_type=StepType.HEAT,
                target_temperature=200,
                heating_rate=0,
            )

    def test_wait_requires_completion_condition(self):
        with self.assertRaises(ValueError):
            RecipeStep(
                step_id="wait",
                step_type=StepType.WAIT,
            )


if __name__ == "__main__":
    unittest.main()
