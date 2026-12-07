
from dataclasses import dataclass, field

from desktop.core.recipe_models import (
    ProcessRecipe,
    Condition,
    ConditionGroup,
    ConditionType,
    ConditionOperator,
)


@dataclass
class ValidationResult:
    is_valid: bool
    errors: list[str] = field(default_factory=list)


class RecipeValidator:

    def validate(self, recipe: ProcessRecipe) -> ValidationResult:
        errors = []

        if not isinstance(recipe, ProcessRecipe):
            return ValidationResult(
                is_valid=False,
                errors=["Expected a ProcessRecipe object"],
            )

        zones = {
            zone.zone_id: zone
            for zone in recipe.zones
        }

        # Validate condition references.
        for zone in recipe.zones:
            for step in zone.steps:

                for group in (
                    step.start_condition,
                    step.completion_condition,
                ):
                    if group is None:
                        continue

                    self._validate_condition_group(
                        group,
                        zones,
                        errors,
                        zone.zone_id,
                        step.step_id,
                    )

                    self._validate_step_references(
                        group,
                        zones,
                        errors,
                        zone.zone_id,
                        step.step_id,
                    )

        # Build dependency graph.
        graph = self._build_dependency_graph(recipe)

        # Detect circular dependencies.
        cycle = self._find_cycle(graph)

        if cycle:
            errors.append(
                "Dependency cycle detected: "
                + " -> ".join(
                    f"Zone {zone_id}, Step {step_id}"
                    for zone_id, step_id in cycle
                )
            )

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
        )

    def _validate_condition_group(
        self,
        group,
        zones,
        errors,
        current_zone_id,
        current_step_id,
    ):
        for condition in group.conditions:

            if isinstance(condition, ConditionGroup):
                self._validate_condition_group(
                    condition,
                    zones,
                    errors,
                    current_zone_id,
                    current_step_id,
                )

            elif isinstance(condition, Condition):

                if condition.condition_type in (
                    ConditionType.TEMPERATURE_AT_OR_ABOVE,
                    ConditionType.TEMPERATURE_AT_OR_BELOW,
                    ConditionType.ZONE_COMPLETED,
                    ConditionType.STEP_COMPLETED,
                    ConditionType.MANUAL_CONFIRMATION,
                ):
                    if condition.zone_id not in zones:
                        errors.append(
                            f"Zone {condition.zone_id} referenced by "
                            f"zone {current_zone_id}, step "
                            f"'{current_step_id}' does not exist"
                        )

    def _validate_step_references(
        self,
        group,
        zones,
        errors,
        current_zone_id,
        current_step_id,
    ):
        for condition in group.conditions:

            if isinstance(condition, ConditionGroup):
                self._validate_step_references(
                    condition,
                    zones,
                    errors,
                    current_zone_id,
                    current_step_id,
                )

            elif (
                isinstance(condition, Condition)
                and condition.condition_type == ConditionType.STEP_COMPLETED
            ):
                referenced_zone = zones.get(condition.zone_id)

                if referenced_zone is None:
                    continue

                referenced_step_ids = {
                    step.step_id
                    for step in referenced_zone.steps
                }

                if condition.step_id not in referenced_step_ids:
                    errors.append(
                        f"Step '{condition.step_id}' referenced by "
                        f"zone {current_zone_id}, step "
                        f"'{current_step_id}' does not exist in "
                        f"zone {condition.zone_id}"
                    )

    def _build_dependency_graph(self, recipe):
        graph = {}
        final_steps = {}

        # Create a graph node for every recipe step.
        for zone in recipe.zones:
            for step in zone.steps:
                node = (zone.zone_id, step.step_id)
                graph[node] = set()

            final_steps[zone.zone_id] = (
                zone.zone_id,
                zone.steps[-1].step_id,
            )

        # Add dependencies.
        for zone in recipe.zones:
            for index, step in enumerate(zone.steps):
                current_node = (zone.zone_id, step.step_id)

                # Every step depends on the previous step in its zone.
                if index > 0:
                    previous_step = zone.steps[index - 1]

                    graph[current_node].add(
                        (zone.zone_id, previous_step.step_id)
                    )

                # Check start and completion conditions.
                for group in (
                    step.start_condition,
                    step.completion_condition,
                ):
                    if group is None:
                        continue

                    dependencies = self._get_and_dependencies(group)

                    for dependency in dependencies:

                        if dependency[1] == "__ZONE_COMPLETION__":
                            dependency = final_steps.get(dependency[0])

                        if dependency in graph:
                            graph[current_node].add(dependency)

        return graph

    def _get_and_dependencies(self, group):
        dependencies = set()

        # OR conditions are not treated as mandatory dependencies.
        if group.operator == ConditionOperator.OR:
            return dependencies

        for condition in group.conditions:

            if isinstance(condition, ConditionGroup):

                if condition.operator == ConditionOperator.AND:
                    dependencies.update(
                        self._get_and_dependencies(condition)
                    )

            elif isinstance(condition, Condition):

                if condition.condition_type == ConditionType.STEP_COMPLETED:
                    dependencies.add(
                        (condition.zone_id, condition.step_id)
                    )

                elif condition.condition_type == ConditionType.ZONE_COMPLETED:
                    dependencies.add(
                        (condition.zone_id, "__ZONE_COMPLETION__")
                    )

        return dependencies

    def _find_cycle(self, graph):
        visited = set()
        recursion_stack = set()
        path = []

        def dfs(node):
            visited.add(node)
            recursion_stack.add(node)
            path.append(node)

            for neighbor in graph[node]:

                if neighbor not in visited:
                    cycle = dfs(neighbor)

                    if cycle:
                        return cycle

                elif neighbor in recursion_stack:
                    cycle_start = path.index(neighbor)
                    return path[cycle_start:] + [neighbor]

            path.pop()
            recursion_stack.remove(node)

            return None

        for node in graph:

            if node not in visited:
                cycle = dfs(node)

                if cycle:
                    return cycle

        return None
