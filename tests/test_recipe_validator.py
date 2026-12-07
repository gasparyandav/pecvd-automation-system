
import unittest

from desktop.core.recipe_models import (
    ProcessRecipe,
    ZoneRecipe,
    RecipeStep,
    StepType,
    Condition,
    ConditionType,
    ConditionGroup,
    ConditionOperator,
)

from desktop.core.recipe_validator import RecipeValidator


class TestRecipeValidator(unittest.TestCase):

    def setUp(self):
        self.validator = RecipeValidator()

    def test_valid_recipe(self):
        recipe = ProcessRecipe(
            zones=[
                ZoneRecipe(
                    zone_id=1,
                    steps=[
                        RecipeStep(
                            "heat_1",
                            StepType.HEAT,
                            target_temperature=200,
                            heating_rate=10,
                        ),
                        RecipeStep("complete_1", StepType.COMPLETE),
                    ],
                )
            ]
        )

        result = self.validator.validate(recipe)

        self.assertTrue(result.is_valid)
        self.assertEqual(result.errors, [])

    def test_invalid_zone_reference(self):
        recipe = ProcessRecipe(
            zones=[
                ZoneRecipe(
                    zone_id=1,
                    steps=[
                        RecipeStep(
                            "wait_1",
                            StepType.WAIT,
                            completion_condition=ConditionGroup(
                                ConditionOperator.AND,
                                [
                                    Condition(
                                        ConditionType.ZONE_COMPLETED,
                                        zone_id=3,
                                    )
                                ],
                            ),
                        ),
                        RecipeStep("complete_1", StepType.COMPLETE),
                    ],
                )
            ]
        )

        result = self.validator.validate(recipe)

        self.assertFalse(result.is_valid)
        self.assertTrue(result.errors)

    def test_invalid_step_reference(self):
        recipe = ProcessRecipe(
            zones=[
                ZoneRecipe(
                    zone_id=1,
                    steps=[
                        RecipeStep(
                            "wait_1",
                            StepType.WAIT,
                            completion_condition=ConditionGroup(
                                ConditionOperator.AND,
                                [
                                    Condition(
                                        ConditionType.STEP_COMPLETED,
                                        zone_id=1,
                                        step_id="missing_step",
                                    )
                                ],
                            ),
                        ),
                        RecipeStep("complete_1", StepType.COMPLETE),
                    ],
                )
            ]
        )

        result = self.validator.validate(recipe)

        self.assertFalse(result.is_valid)
        self.assertTrue(result.errors)

    def test_valid_cross_zone_reference(self):
        recipe = ProcessRecipe(
            zones=[
                ZoneRecipe(
                    zone_id=1,
                    steps=[
                        RecipeStep(
                            "wait_1",
                            StepType.WAIT,
                            completion_condition=ConditionGroup(
                                ConditionOperator.AND,
                                [
                                    Condition(
                                        ConditionType.ZONE_COMPLETED,
                                        zone_id=2,
                                    )
                                ],
                            ),
                        ),
                        RecipeStep("complete_1", StepType.COMPLETE),
                    ],
                ),
                ZoneRecipe(
                    zone_id=2,
                    steps=[
                        RecipeStep("complete_2", StepType.COMPLETE),
                    ],
                ),
            ]
        )

        result = self.validator.validate(recipe)

        self.assertTrue(result.is_valid)
        self.assertEqual(result.errors, [])

    def test_detects_two_zone_cycle(self):
        recipe = ProcessRecipe(
            zones=[
                ZoneRecipe(
                    zone_id=1,
                    steps=[
                        RecipeStep(
                            "wait_1",
                            StepType.WAIT,
                            completion_condition=ConditionGroup(
                                ConditionOperator.AND,
                                [
                                    Condition(
                                        ConditionType.ZONE_COMPLETED,
                                        zone_id=2,
                                    )
                                ],
                            ),
                        ),
                        RecipeStep("complete_1", StepType.COMPLETE),
                    ],
                ),
                ZoneRecipe(
                    zone_id=2,
                    steps=[
                        RecipeStep(
                            "wait_2",
                            StepType.WAIT,
                            completion_condition=ConditionGroup(
                                ConditionOperator.AND,
                                [
                                    Condition(
                                        ConditionType.ZONE_COMPLETED,
                                        zone_id=1,
                                    )
                                ],
                            ),
                        ),
                        RecipeStep("complete_2", StepType.COMPLETE),
                    ],
                ),
            ]
        )

        result = self.validator.validate(recipe)

        self.assertFalse(result.is_valid)
        self.assertTrue(
            any("cycle" in error.lower() for error in result.errors)
        )

    def test_allows_valid_one_way_dependency(self):
        recipe = ProcessRecipe(
            zones=[
                ZoneRecipe(
                    zone_id=1,
                    steps=[
                        RecipeStep(
                            "wait_1",
                            StepType.WAIT,
                            completion_condition=ConditionGroup(
                                ConditionOperator.AND,
                                [
                                    Condition(
                                        ConditionType.ZONE_COMPLETED,
                                        zone_id=2,
                                    )
                                ],
                            ),
                        ),
                        RecipeStep("complete_1", StepType.COMPLETE),
                    ],
                ),
                ZoneRecipe(
                    zone_id=2,
                    steps=[
                        RecipeStep("complete_2", StepType.COMPLETE),
                    ],
                ),
            ]
        )

        result = self.validator.validate(recipe)

        self.assertTrue(result.is_valid)

    def test_ignores_or_dependency_for_cycle_detection(self):
        recipe = ProcessRecipe(
            zones=[
                ZoneRecipe(
                    zone_id=1,
                    steps=[
                        RecipeStep(
                            "wait_1",
                            StepType.WAIT,
                            completion_condition=ConditionGroup(
                                ConditionOperator.OR,
                                [
                                    Condition(
                                        ConditionType.ZONE_COMPLETED,
                                        zone_id=2,
                                    ),
                                    Condition(
                                        ConditionType.ZONE_COMPLETED,
                                        zone_id=3,
                                    ),
                                ],
                            ),
                        ),
                        RecipeStep("complete_1", StepType.COMPLETE),
                    ],
                ),
                ZoneRecipe(
                    zone_id=2,
                    steps=[
                        RecipeStep(
                            "wait_2",
                            StepType.WAIT,
                            completion_condition=ConditionGroup(
                                ConditionOperator.AND,
                                [
                                    Condition(
                                        ConditionType.ZONE_COMPLETED,
                                        zone_id=1,
                                    )
                                ],
                            ),
                        ),
                        RecipeStep("complete_2", StepType.COMPLETE),
                    ],
                ),
                ZoneRecipe(
                    zone_id=3,
                    steps=[
                        RecipeStep("complete_3", StepType.COMPLETE),
                    ],
                ),
            ]
        )

        result = self.validator.validate(recipe)

        self.assertTrue(result.is_valid)

    def test_detects_three_zone_cycle(self):
        recipe = ProcessRecipe(
            zones=[
                ZoneRecipe(
                    zone_id=1,
                    steps=[
                        RecipeStep(
                            "wait_1",
                            StepType.WAIT,
                            completion_condition=ConditionGroup(
                                ConditionOperator.AND,
                                [
                                    Condition(
                                        ConditionType.ZONE_COMPLETED,
                                        zone_id=2,
                                    )
                                ],
                            ),
                        ),
                        RecipeStep("complete_1", StepType.COMPLETE),
                    ],
                ),
                ZoneRecipe(
                    zone_id=2,
                    steps=[
                        RecipeStep(
                            "wait_2",
                            StepType.WAIT,
                            completion_condition=ConditionGroup(
                                ConditionOperator.AND,
                                [
                                    Condition(
                                        ConditionType.ZONE_COMPLETED,
                                        zone_id=3,
                                    )
                                ],
                            ),
                        ),
                        RecipeStep("complete_2", StepType.COMPLETE),
                    ],
                ),
                ZoneRecipe(
                    zone_id=3,
                    steps=[
                        RecipeStep(
                            "wait_3",
                            StepType.WAIT,
                            completion_condition=ConditionGroup(
                                ConditionOperator.AND,
                                [
                                    Condition(
                                        ConditionType.ZONE_COMPLETED,
                                        zone_id=1,
                                    )
                                ],
                            ),
                        ),
                        RecipeStep("complete_3", StepType.COMPLETE),
                    ],
                ),
            ]
        )

        result = self.validator.validate(recipe)

        self.assertFalse(result.is_valid)
        self.assertTrue(
            any("cycle" in error.lower() for error in result.errors)
        )

    def test_detects_step_dependency_cycle(self):
        recipe = ProcessRecipe(
            zones=[
                ZoneRecipe(
                    zone_id=1,
                    steps=[
                        RecipeStep(
                            "wait_1",
                            StepType.WAIT,
                            completion_condition=ConditionGroup(
                                ConditionOperator.AND,
                                [
                                    Condition(
                                        ConditionType.STEP_COMPLETED,
                                        zone_id=2,
                                        step_id="wait_2",
                                    )
                                ],
                            ),
                        ),
                        RecipeStep("complete_1", StepType.COMPLETE),
                    ],
                ),
                ZoneRecipe(
                    zone_id=2,
                    steps=[
                        RecipeStep(
                            "wait_2",
                            StepType.WAIT,
                            completion_condition=ConditionGroup(
                                ConditionOperator.AND,
                                [
                                    Condition(
                                        ConditionType.STEP_COMPLETED,
                                        zone_id=1,
                                        step_id="wait_1",
                                    )
                                ],
                            ),
                        ),
                        RecipeStep("complete_2", StepType.COMPLETE),
                    ],
                ),
            ]
        )

        result = self.validator.validate(recipe)

        self.assertFalse(result.is_valid)
        self.assertTrue(
            any("cycle" in error.lower() for error in result.errors)
        )

    def test_allows_reference_to_previous_step(self):
        recipe = ProcessRecipe(
            zones=[
                ZoneRecipe(
                    zone_id=1,
                    steps=[
                        RecipeStep(
                            "heat_1",
                            StepType.HEAT,
                            target_temperature=200,
                            heating_rate=10,
                        ),
                        RecipeStep(
                            "hold_1",
                            StepType.HOLD,
                            target_temperature=200,
                            heating_rate=5,
                            start_condition=ConditionGroup(
                                ConditionOperator.AND,
                                [
                                    Condition(
                                        ConditionType.STEP_COMPLETED,
                                        zone_id=1,
                                        step_id="heat_1",
                                    )
                                ],
                            ),
                        ),
                        RecipeStep("complete_1", StepType.COMPLETE),
                    ],
                )
            ]
        )

        result = self.validator.validate(recipe)

        self.assertTrue(result.is_valid)


if __name__ == "__main__":
    unittest.main()
