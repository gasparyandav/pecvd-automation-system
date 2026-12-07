
import math

from desktop.core.recipe_models import (
    Condition,
    ConditionGroup,
    ConditionType,
    ConditionOperator,
)


class ConditionEngine:
    """
    Evaluates recipe conditions.

    The engine does not control heaters or change recipe states.
    It only evaluates whether conditions are satisfied.
    """

    def evaluate(
        self,
        condition,
        temperatures=None,
        completed_zones=None,
        completed_steps=None,
        elapsed_seconds=0.0,
        manual_confirmed_zones=None,
    ) -> bool:

        temperatures = temperatures or {}
        completed_zones = completed_zones or set()
        completed_steps = completed_steps or set()
        manual_confirmed_zones = manual_confirmed_zones or set()

        if isinstance(condition, ConditionGroup):
            return self._evaluate_group(
                condition,
                temperatures,
                completed_zones,
                completed_steps,
                elapsed_seconds,
                manual_confirmed_zones,
            )

        if isinstance(condition, Condition):
            return self._evaluate_condition(
                condition,
                temperatures,
                completed_zones,
                completed_steps,
                elapsed_seconds,
                manual_confirmed_zones,
            )

        raise ValueError("Expected Condition or ConditionGroup")

    def _evaluate_group(
        self,
        group,
        temperatures,
        completed_zones,
        completed_steps,
        elapsed_seconds,
        manual_confirmed_zones,
    ):

        results = [
            self.evaluate(
                condition,
                temperatures=temperatures,
                completed_zones=completed_zones,
                completed_steps=completed_steps,
                elapsed_seconds=elapsed_seconds,
                manual_confirmed_zones=manual_confirmed_zones,
            )
            for condition in group.conditions
        ]

        if group.operator == ConditionOperator.AND:
            return all(results)

        if group.operator == ConditionOperator.OR:
            return any(results)

        raise ValueError("Unsupported condition operator")

    def _evaluate_condition(
        self,
        condition,
        temperatures,
        completed_zones,
        completed_steps,
        elapsed_seconds,
        manual_confirmed_zones,
    ):

        condition_type = condition.condition_type

        if condition_type == ConditionType.TEMPERATURE_AT_OR_ABOVE:
            measured = temperatures.get(condition.zone_id)

            if measured is None:
                return False

            return measured >= condition.temperature

        if condition_type == ConditionType.TEMPERATURE_AT_OR_BELOW:
            measured = temperatures.get(condition.zone_id)

            if measured is None:
                return False

            return measured <= condition.temperature

        if condition_type == ConditionType.ZONE_COMPLETED:
            return condition.zone_id in completed_zones

        if condition_type == ConditionType.STEP_COMPLETED:
            return (
                condition.zone_id,
                condition.step_id,
            ) in completed_steps

        if condition_type == ConditionType.TIME_ELAPSED:
            if (
                isinstance(elapsed_seconds, bool)
                or not isinstance(elapsed_seconds, (int, float))
                or not math.isfinite(elapsed_seconds)
                or elapsed_seconds < 0
            ):
                raise ValueError(
                    "Elapsed time must be a finite non-negative number"
                )

            return elapsed_seconds >= condition.duration_seconds

        if condition_type == ConditionType.MANUAL_CONFIRMATION:
            return condition.zone_id in manual_confirmed_zones

        raise ValueError(
            f"Unsupported condition type: {condition_type}"
        )
