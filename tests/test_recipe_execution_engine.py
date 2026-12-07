
import unittest

from desktop.core.recipe_models import (
    ProcessRecipe,
    ZoneRecipe,
    RecipeStep,
    StepType,
    Condition,
    ConditionGroup,
    ConditionOperator,
    ConditionType,
)

from desktop.core.recipe_execution_engine import RecipeExecutionEngine


class TestRecipeExecutionEngine(unittest.TestCase):

    def setUp(self):
        self.recipe = ProcessRecipe(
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
                            "complete_1",
                            StepType.COMPLETE,
                        ),
                    ],
                ),
                ZoneRecipe(
                    zone_id=2,
                    steps=[
                        RecipeStep(
                            "heat_2",
                            StepType.HEAT,
                            target_temperature=150,
                            heating_rate=5,
                        ),
                        RecipeStep(
                            "complete_2",
                            StepType.COMPLETE,
                        ),
                    ],
                ),
            ]
        )

        self.engine = RecipeExecutionEngine()
        self.engine.start(self.recipe)

    def create_hold_recipe(self):
        return ProcessRecipe(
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
                            heating_rate=10,
                            completion_condition=ConditionGroup(
                                operator=ConditionOperator.AND,
                                conditions=[
                                    Condition(
                                        condition_type=ConditionType.TIME_ELAPSED,
                                        duration_seconds=10,
                                    )
                                ],
                            ),
                        ),
                        RecipeStep(
                            "complete_1",
                            StepType.COMPLETE,
                        ),
                    ],
                )
            ]
        )

    def test_engine_starts_with_idle_status(self):
        engine = RecipeExecutionEngine()

        self.assertEqual(engine.status.value, "idle")

    def test_start_recipe(self):
        self.assertEqual(self.engine.status.value, "running")

    def test_all_zones_are_initialized(self):
        self.assertEqual(
            set(self.engine.zone_states.keys()),
            {1, 2},
        )

    def test_each_zone_starts_from_first_step(self):
        self.assertEqual(
            self.engine.zone_states[1].current_step_id,
            "heat_1",
        )

        self.assertEqual(
            self.engine.zone_states[2].current_step_id,
            "heat_2",
        )

    def test_pause_recipe(self):
        self.engine.pause()

        self.assertEqual(self.engine.status.value, "paused")

    def test_resume_recipe(self):
        self.engine.pause()
        self.engine.resume()

        self.assertEqual(self.engine.status.value, "running")

    def test_stop_recipe(self):
        self.engine.stop()

        self.assertEqual(self.engine.status.value, "aborted")

    def test_heat_step_does_not_complete_before_target(self):
        self.engine.tick(
            temperatures={1: 190, 2: 120},
            elapsed_seconds=1,
        )

        self.assertEqual(
            self.engine.zone_states[1].current_step_id,
            "heat_1",
        )

    def test_heat_step_completes_at_target(self):
        self.engine.tick(
            temperatures={1: 200, 2: 120},
            elapsed_seconds=1,
        )

        self.assertEqual(
            self.engine.zone_states[1].current_step_id,
            "complete_1",
        )

    def test_zones_progress_independently(self):
        self.engine.tick(
            temperatures={1: 200, 2: 120},
            elapsed_seconds=1,
        )

        self.assertEqual(
            self.engine.zone_states[1].current_step_id,
            "complete_1",
        )

        self.assertEqual(
            self.engine.zone_states[2].current_step_id,
            "heat_2",
        )

    def test_complete_step_finishes_zone(self):
        self.engine.tick(
            temperatures={1: 200, 2: 120},
            elapsed_seconds=1,
        )

        self.engine.tick(
            temperatures={1: 200, 2: 120},
            elapsed_seconds=1,
        )

        self.assertEqual(
            self.engine.zone_states[1].status.value,
            "completed",
        )

    def test_all_zones_completed_finishes_recipe(self):
        self.engine.tick(
            temperatures={1: 200, 2: 150},
            elapsed_seconds=1,
        )

        self.engine.tick(
            temperatures={1: 200, 2: 150},
            elapsed_seconds=1,
        )

        self.assertEqual(
            self.engine.status.value,
            "completed",
        )

    def test_hold_does_not_complete_before_duration(self):
        engine = RecipeExecutionEngine()
        engine.start(self.create_hold_recipe())

        engine.tick(
            temperatures={1: 200},
            elapsed_seconds=1,
        )

        engine.tick(
            temperatures={1: 200},
            elapsed_seconds=5,
        )

        self.assertEqual(
            engine.zone_states[1].current_step_id,
            "hold_1",
        )

    def test_hold_completes_after_duration(self):
        engine = RecipeExecutionEngine()
        engine.start(self.create_hold_recipe())

        engine.tick(
            temperatures={1: 200},
            elapsed_seconds=1,
        )

        engine.tick(
            temperatures={1: 200},
            elapsed_seconds=10,
        )

        self.assertEqual(
            engine.zone_states[1].current_step_id,
            "complete_1",
        )

    def test_hold_timer_pauses_with_recipe(self):
        engine = RecipeExecutionEngine()
        engine.start(self.create_hold_recipe())

        engine.tick(
            temperatures={1: 200},
            elapsed_seconds=1,
        )

        engine.tick(
            temperatures={1: 200},
            elapsed_seconds=4,
        )

        engine.pause()

        engine.tick(
            temperatures={1: 200},
            elapsed_seconds=100,
        )

        engine.resume()

        engine.tick(
            temperatures={1: 200},
            elapsed_seconds=5,
        )

        self.assertEqual(
            engine.zone_states[1].current_step_id,
            "hold_1",
        )

        engine.tick(
            temperatures={1: 200},
            elapsed_seconds=1,
        )

        self.assertEqual(
            engine.zone_states[1].current_step_id,
            "complete_1",
        )


if __name__ == "__main__":
    unittest.main()
