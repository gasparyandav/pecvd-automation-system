
import unittest
from dataclasses import FrozenInstanceError

from desktop.core.factory_program_models import (
    ProgramPoint,
    FactoryProgram,
    ProgramTransition,
    TransitionType,
)


class TestProgramPoint(unittest.TestCase):

    def test_create_valid_point(self):
        point = ProgramPoint(
            point_number=1,
            temperature=22.0,
            duration_to_next_minutes=25.0,
        )

        self.assertEqual(point.point_number, 1)
        self.assertEqual(point.temperature, 22.0)
        self.assertEqual(
            point.duration_to_next_minutes,
            25.0,
        )

    def test_create_final_point(self):
        point = ProgramPoint(
            point_number=4,
            temperature=400.0,
            duration_to_next_minutes=None,
        )

        self.assertIsNone(
            point.duration_to_next_minutes
        )

    def test_invalid_point_number_is_rejected(self):
        for number in (0, -1, 31, True, 1.0, "1"):
            with self.subTest(number=number):
                with self.assertRaises(ValueError):
                    ProgramPoint(number, 100.0, 10.0)

    def test_invalid_temperature_is_rejected(self):
        for temperature in (
            -1,
            1101,
            float("nan"),
            float("inf"),
            float("-inf"),
            True,
            "100",
            None,
        ):
            with self.subTest(temperature=temperature):
                with self.assertRaises(ValueError):
                    ProgramPoint(1, temperature, 10.0)

    def test_temperature_boundaries(self):
        for temperature in (0.0, 1100.0):
            with self.subTest(temperature=temperature):
                point = ProgramPoint(
                    1,
                    temperature,
                    10.0,
                )

                self.assertEqual(
                    point.temperature,
                    temperature,
                )

    def test_invalid_duration_is_rejected(self):
        for duration in (
            0,
            -1,
            float("nan"),
            float("inf"),
            float("-inf"),
            True,
            "10",
        ):
            with self.subTest(duration=duration):
                with self.assertRaises(ValueError):
                    ProgramPoint(1, 100.0, duration)

    def test_point_is_immutable(self):
        point = ProgramPoint(1, 100.0, 10.0)

        with self.assertRaises(FrozenInstanceError):
            point.temperature = 200.0


class TestProgramTransition(unittest.TestCase):

    def test_heating_transition(self):
        transition = ProgramTransition(
            start_point=ProgramPoint(1, 22.0, 25.0),
            end_point=ProgramPoint(2, 800.0, None),
        )

        self.assertEqual(transition.step_number, 1)
        self.assertEqual(
            transition.transition_type,
            TransitionType.HEATING,
        )
        self.assertEqual(
            transition.duration_minutes,
            25.0,
        )
        self.assertAlmostEqual(
            transition.nominal_rate,
            31.12,
        )

    def test_maintenance_transition(self):
        transition = ProgramTransition(
            start_point=ProgramPoint(2, 800.0, 30.0),
            end_point=ProgramPoint(3, 800.0, None),
        )

        self.assertEqual(
            transition.transition_type,
            TransitionType.MAINTENANCE,
        )
        self.assertEqual(
            transition.nominal_rate,
            0.0,
        )

    def test_passive_cooling_transition(self):
        transition = ProgramTransition(
            start_point=ProgramPoint(3, 800.0, 20.0),
            end_point=ProgramPoint(4, 400.0, None),
        )

        self.assertEqual(
            transition.transition_type,
            TransitionType.PASSIVE_COOLING,
        )
        self.assertAlmostEqual(
            transition.nominal_rate,
            -20.0,
        )

    def test_non_adjacent_points_are_rejected(self):
        with self.assertRaises(ValueError):
            ProgramTransition(
                start_point=ProgramPoint(1, 22.0, 10.0),
                end_point=ProgramPoint(3, 200.0, None),
            )

    def test_missing_transition_duration_is_rejected(self):
        with self.assertRaises(ValueError):
            ProgramTransition(
                start_point=ProgramPoint(1, 22.0, None),
                end_point=ProgramPoint(2, 200.0, None),
            )

    def test_transition_is_immutable(self):
        transition = ProgramTransition(
            start_point=ProgramPoint(1, 22.0, 10.0),
            end_point=ProgramPoint(2, 200.0, None),
        )

        with self.assertRaises(FrozenInstanceError):
            transition.start_point = ProgramPoint(
                1,
                50.0,
                10.0,
            )


class TestFactoryProgram(unittest.TestCase):

    def setUp(self):
        self.points = (
            ProgramPoint(1, 22.0, 25.0),
            ProgramPoint(2, 800.0, 30.0),
            ProgramPoint(3, 800.0, 20.0),
            ProgramPoint(4, 400.0, None),
        )

    def create_program(self, **overrides):
        values = {
            "program_id": "program-001",
            "name": "Test Program",
            "version": 1,
            "zone_id": 1,
            "points": self.points,
            "equipment_model": "CY-PECVD-T01",
        }

        values.update(overrides)

        return FactoryProgram(**values)

    def test_create_valid_program(self):
        program = self.create_program()

        self.assertEqual(
            program.program_id,
            "program-001",
        )
        self.assertEqual(program.name, "Test Program")
        self.assertEqual(program.version, 1)
        self.assertEqual(program.zone_id, 1)
        self.assertEqual(len(program.points), 4)
        self.assertEqual(
            program.equipment_model,
            "CY-PECVD-T01",
        )

    def test_all_three_zone_ids_are_supported(self):
        for zone_id in (1, 2, 3):
            with self.subTest(zone_id=zone_id):
                program = self.create_program(
                    zone_id=zone_id
                )

                self.assertEqual(
                    program.zone_id,
                    zone_id,
                )

    def test_invalid_zone_id_is_rejected(self):
        for zone_id in (0, 4, -1, True, 1.0, "1"):
            with self.subTest(zone_id=zone_id):
                with self.assertRaises(ValueError):
                    self.create_program(
                        zone_id=zone_id
                    )

    def test_invalid_program_id_is_rejected(self):
        for program_id in ("", "   ", None, 123):
            with self.subTest(program_id=program_id):
                with self.assertRaises(ValueError):
                    self.create_program(
                        program_id=program_id
                    )

    def test_invalid_program_name_is_rejected(self):
        for name in ("", "   ", None, 123):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    self.create_program(name=name)

    def test_invalid_version_is_rejected(self):
        for version in (0, -1, True, 1.0, "1"):
            with self.subTest(version=version):
                with self.assertRaises(ValueError):
                    self.create_program(
                        version=version
                    )

    def test_invalid_equipment_model_is_rejected(self):
        for model in ("", "   ", None, 123):
            with self.subTest(model=model):
                with self.assertRaises(ValueError):
                    self.create_program(
                        equipment_model=model
                    )

    def test_empty_program_is_rejected(self):
        with self.assertRaises(ValueError):
            self.create_program(points=())

    def test_single_point_program_is_rejected(self):
        with self.assertRaises(ValueError):
            self.create_program(
                points=(
                    ProgramPoint(1, 22.0, None),
                )
            )

    def test_two_point_program_is_supported(self):
        program = self.create_program(
            points=(
                ProgramPoint(1, 22.0, 10.0),
                ProgramPoint(2, 200.0, None),
            )
        )

        self.assertEqual(len(program.points), 2)
        self.assertEqual(len(program.transitions), 1)

    def test_thirty_points_are_supported(self):
        points = tuple(
            ProgramPoint(
                point_number=number,
                temperature=100.0,
                duration_to_next_minutes=(
                    10.0 if number < 30 else None
                ),
            )
            for number in range(1, 31)
        )

        program = self.create_program(points=points)

        self.assertEqual(len(program.points), 30)
        self.assertEqual(len(program.transitions), 29)

    def test_more_than_thirty_points_are_rejected(self):
        points = tuple(
            ProgramPoint(
                number,
                100.0,
                10.0 if number < 30 else None,
            )
            for number in range(1, 31)
        )

        points += (
            ProgramPoint(30, 100.0, None),
        )

        with self.assertRaises(ValueError):
            self.create_program(points=points)

    def test_duplicate_point_numbers_are_rejected(self):
        points = (
            ProgramPoint(1, 22.0, 10.0),
            ProgramPoint(1, 200.0, None),
        )

        with self.assertRaises(ValueError):
            self.create_program(points=points)

    def test_missing_point_number_is_rejected(self):
        points = (
            ProgramPoint(1, 22.0, 10.0),
            ProgramPoint(3, 200.0, None),
        )

        with self.assertRaises(ValueError):
            self.create_program(points=points)

    def test_program_must_start_at_point_one(self):
        points = (
            ProgramPoint(2, 22.0, 10.0),
            ProgramPoint(3, 200.0, None),
        )

        with self.assertRaises(ValueError):
            self.create_program(points=points)

    def test_invalid_point_object_is_rejected(self):
        with self.assertRaises(ValueError):
            self.create_program(
                points=("invalid", "invalid")
            )

    def test_missing_intermediate_duration_is_rejected(self):
        points = (
            ProgramPoint(1, 22.0, None),
            ProgramPoint(2, 200.0, None),
        )

        with self.assertRaises(ValueError):
            self.create_program(points=points)

    def test_final_point_must_not_have_outgoing_duration(self):
        points = (
            ProgramPoint(1, 22.0, 10.0),
            ProgramPoint(2, 200.0, 10.0),
        )

        with self.assertRaises(ValueError):
            self.create_program(points=points)

    def test_program_generates_transitions(self):
        program = self.create_program()

        self.assertEqual(len(program.transitions), 3)

        self.assertEqual(
            tuple(
                transition.transition_type
                for transition in program.transitions
            ),
            (
                TransitionType.HEATING,
                TransitionType.MAINTENANCE,
                TransitionType.PASSIVE_COOLING,
            ),
        )

    def test_total_planned_duration(self):
        program = self.create_program()

        self.assertAlmostEqual(
            program.total_duration_minutes,
            75.0,
        )

    def test_program_is_immutable(self):
        program = self.create_program()

        with self.assertRaises(FrozenInstanceError):
            program.zone_id = 2

    def test_program_points_are_immutable(self):
        source_points = list(self.points)

        program = self.create_program(
            points=source_points
        )

        source_points.clear()

        self.assertIsInstance(program.points, tuple)
        self.assertEqual(len(program.points), 4)


if __name__ == "__main__":
    unittest.main()
