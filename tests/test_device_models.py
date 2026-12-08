
import unittest
from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

from desktop.core.device_models import (
    FactoryMode,
    ConnectionStatus,
    DataQuality,
    Observation,
    ZoneSnapshot,
    DeviceSnapshot,
    DeviceCapabilities,
)


NOW = datetime(
    2026, 12, 8, 12, 0, 0,
    tzinfo=timezone.utc,
)


def valid_observation(value):
    return Observation(
        value=value,
        observed_at=NOW,
        quality=DataQuality.VALID,
    )


def unavailable_observation():
    return Observation(
        value=None,
        observed_at=None,
        quality=DataQuality.UNAVAILABLE,
    )


def create_zone(zone_id=1, **overrides):
    values = {
        "zone_id": zone_id,
        "measured_temperature": valid_observation(250.0),
        "target_temperature": valid_observation(800.0),
        "current_step": valid_observation(1),
        "elapsed_step_seconds": valid_observation(60.0),
        "mode": valid_observation(FactoryMode.HEATING),
        "program_id": unavailable_observation(),
        "fault_codes": unavailable_observation(),
    }

    values.update(overrides)

    return ZoneSnapshot(**values)


class TestDeviceEnums(unittest.TestCase):

    def test_factory_modes(self):
        self.assertEqual(
            FactoryMode.STOPPED.value,
            "stopped",
        )
        self.assertEqual(
            FactoryMode.HEATING.value,
            "heating",
        )
        self.assertEqual(
            FactoryMode.HOLD.value,
            "hold",
        )
        self.assertEqual(
            FactoryMode.UNKNOWN.value,
            "unknown",
        )

    def test_connection_statuses(self):
        self.assertEqual(
            {status.value for status in ConnectionStatus},
            {
                "disconnected",
                "connecting",
                "connected",
                "degraded",
            },
        )

    def test_data_quality_values(self):
        self.assertEqual(
            {quality.value for quality in DataQuality},
            {
                "valid",
                "stale",
                "invalid",
                "unavailable",
            },
        )


class TestObservation(unittest.TestCase):

    def test_valid_observation(self):
        observation = valid_observation(250.0)

        self.assertEqual(observation.value, 250.0)
        self.assertEqual(observation.observed_at, NOW)
        self.assertEqual(
            observation.quality,
            DataQuality.VALID,
        )

    def test_stale_observation_retains_value(self):
        observation = Observation(
            value=800.0,
            observed_at=NOW,
            quality=DataQuality.STALE,
        )

        self.assertEqual(observation.value, 800.0)
        self.assertEqual(
            observation.quality,
            DataQuality.STALE,
        )

    def test_unavailable_observation(self):
        observation = unavailable_observation()

        self.assertIsNone(observation.value)
        self.assertIsNone(observation.observed_at)

    def test_invalid_observation_without_value(self):
        observation = Observation(
            value=None,
            observed_at=NOW,
            quality=DataQuality.INVALID,
        )

        self.assertEqual(
            observation.quality,
            DataQuality.INVALID,
        )

    def test_valid_observation_requires_value(self):
        with self.assertRaises(ValueError):
            Observation(
                value=None,
                observed_at=NOW,
                quality=DataQuality.VALID,
            )

    def test_valid_observation_requires_timestamp(self):
        with self.assertRaises(ValueError):
            Observation(
                value=250.0,
                observed_at=None,
                quality=DataQuality.VALID,
            )

    def test_stale_observation_requires_value(self):
        with self.assertRaises(ValueError):
            Observation(
                value=None,
                observed_at=NOW,
                quality=DataQuality.STALE,
            )

    def test_stale_observation_requires_timestamp(self):
        with self.assertRaises(ValueError):
            Observation(
                value=250.0,
                observed_at=None,
                quality=DataQuality.STALE,
            )

    def test_invalid_quality_is_rejected(self):
        with self.assertRaises(ValueError):
            Observation(
                value=250.0,
                observed_at=NOW,
                quality="valid",
            )

    def test_naive_timestamp_is_rejected(self):
        with self.assertRaises(ValueError):
            Observation(
                value=250.0,
                observed_at=datetime(2026, 12, 8),
                quality=DataQuality.VALID,
            )

    def test_invalid_timestamp_type_is_rejected(self):
        with self.assertRaises(ValueError):
            Observation(
                value=250.0,
                observed_at="2026-12-08",
                quality=DataQuality.VALID,
            )

    def test_unavailable_observation_rejects_value(self):
        with self.assertRaises(ValueError):
            Observation(
                value=250.0,
                observed_at=NOW,
                quality=DataQuality.UNAVAILABLE,
            )

    def test_mutable_observation_value_is_rejected(self):
        for value in ([], {}, set(), ([1],)):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    valid_observation(value)

    def test_observation_is_immutable(self):
        observation = valid_observation(250.0)

        with self.assertRaises(FrozenInstanceError):
            observation.value = 300.0


class TestZoneSnapshot(unittest.TestCase):

    def test_create_valid_zone_snapshot(self):
        zone = create_zone()

        self.assertEqual(zone.zone_id, 1)
        self.assertEqual(
            zone.measured_temperature.value,
            250.0,
        )
        self.assertEqual(
            zone.target_temperature.value,
            800.0,
        )
        self.assertEqual(zone.current_step.value, 1)
        self.assertEqual(
            zone.elapsed_step_seconds.value,
            60.0,
        )
        self.assertEqual(
            zone.mode.value,
            FactoryMode.HEATING,
        )

    def test_all_three_zones_are_supported(self):
        for zone_id in (1, 2, 3):
            with self.subTest(zone_id=zone_id):
                zone = create_zone(zone_id)

                self.assertEqual(zone.zone_id, zone_id)

    def test_invalid_zone_id_is_rejected(self):
        for zone_id in (0, -1, 4, True, 1.0, "1"):
            with self.subTest(zone_id=zone_id):
                with self.assertRaises(ValueError):
                    create_zone(zone_id)

    def test_invalid_measured_temperature_is_rejected(self):
        for value in (
            float("nan"),
            float("inf"),
            float("-inf"),
            True,
            "250",
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_zone(
                        measured_temperature=valid_observation(
                            value
                        ),
                    )

    def test_overtemperature_observation_is_preserved(self):
        zone = create_zone(
            measured_temperature=valid_observation(1150.0),
        )

        self.assertEqual(
            zone.measured_temperature.value,
            1150.0,
        )

    def test_negative_temperature_observation_is_preserved(self):
        zone = create_zone(
            measured_temperature=valid_observation(-5.0),
        )

        self.assertEqual(
            zone.measured_temperature.value,
            -5.0,
        )

    def test_invalid_target_temperature_is_rejected(self):
        for value in (
            float("nan"),
            float("inf"),
            True,
            "800",
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_zone(
                        target_temperature=valid_observation(
                            value
                        ),
                    )

    def test_invalid_step_number_is_rejected(self):
        for value in (-1, 31, True, 1.0, "1"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_zone(
                        current_step=valid_observation(value),
                    )

    def test_reset_step_number_is_supported(self):
        zone = create_zone(
            current_step=valid_observation(0),
            mode=valid_observation(FactoryMode.STOPPED),
        )

        self.assertEqual(zone.current_step.value, 0)

    def test_step_thirty_can_be_observed(self):
        zone = create_zone(
            current_step=valid_observation(30),
        )

        self.assertEqual(zone.current_step.value, 30)

    def test_invalid_elapsed_time_is_rejected(self):
        for value in (
            -1,
            float("nan"),
            float("inf"),
            True,
            "60",
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_zone(
                        elapsed_step_seconds=valid_observation(
                            value
                        ),
                    )

    def test_zero_elapsed_time_is_supported(self):
        zone = create_zone(
            elapsed_step_seconds=valid_observation(0.0),
        )

        self.assertEqual(
            zone.elapsed_step_seconds.value,
            0.0,
        )

    def test_all_factory_modes_are_supported(self):
        for mode in FactoryMode:
            with self.subTest(mode=mode):
                zone = create_zone(
                    mode=valid_observation(mode),
                )

                self.assertEqual(zone.mode.value, mode)

    def test_invalid_mode_is_rejected(self):
        with self.assertRaises(ValueError):
            create_zone(
                mode=valid_observation("heating"),
            )

    def test_unavailable_temperature_is_supported(self):
        zone = create_zone(
            measured_temperature=unavailable_observation(),
        )

        self.assertIsNone(
            zone.measured_temperature.value
        )

    def test_raw_value_is_rejected(self):
        with self.assertRaises(ValueError):
            create_zone(
                measured_temperature=250.0,
            )

    def test_program_identification(self):
        zone = create_zone(
            program_id=valid_observation("program-001"),
        )

        self.assertEqual(
            zone.program_id.value,
            "program-001",
        )

    def test_invalid_program_identification_is_rejected(self):
        for value in ("", "   ", 123):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_zone(
                        program_id=valid_observation(value),
                    )

    def test_fault_codes_are_supported(self):
        zone = create_zone(
            fault_codes=valid_observation(
                ("SENSOR_FAULT",),
            ),
        )

        self.assertEqual(
            zone.fault_codes.value,
            ("SENSOR_FAULT",),
        )

    def test_empty_fault_codes_are_supported(self):
        zone = create_zone(
            fault_codes=valid_observation(()),
        )

        self.assertEqual(zone.fault_codes.value, ())

    def test_invalid_fault_codes_are_rejected(self):
        for value in ("FAULT", (123,), ("",)):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    create_zone(
                        fault_codes=valid_observation(value),
                    )

    def test_zone_snapshot_is_immutable(self):
        zone = create_zone()

        with self.assertRaises(FrozenInstanceError):
            zone.zone_id = 2


class TestDeviceCapabilities(unittest.TestCase):

    def test_default_capabilities_are_disabled(self):
        capabilities = DeviceCapabilities()

        self.assertFalse(capabilities.can_read_program)
        self.assertFalse(capabilities.can_write_program)
        self.assertFalse(capabilities.can_heat)
        self.assertFalse(capabilities.can_hold)
        self.assertFalse(capabilities.can_stop)
        self.assertFalse(capabilities.can_select_step)
        self.assertFalse(capabilities.can_global_control)
        self.assertFalse(capabilities.can_read_pressure)
        self.assertFalse(capabilities.can_read_faults)

    def test_explicit_capabilities(self):
        capabilities = DeviceCapabilities(
            can_read_program=True,
            can_write_program=True,
            can_heat=True,
            can_hold=True,
            can_stop=True,
            can_select_step=True,
            can_global_control=True,
            can_read_pressure=True,
            can_read_faults=True,
        )

        self.assertTrue(capabilities.can_read_program)
        self.assertTrue(capabilities.can_write_program)
        self.assertTrue(capabilities.can_heat)
        self.assertTrue(capabilities.can_hold)
        self.assertTrue(capabilities.can_stop)
        self.assertTrue(capabilities.can_select_step)
        self.assertTrue(capabilities.can_global_control)
        self.assertTrue(capabilities.can_read_pressure)
        self.assertTrue(capabilities.can_read_faults)

    def test_invalid_capability_values_are_rejected(self):
        for value in (1, 0, "true", None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    DeviceCapabilities(
                        can_heat=value,
                    )

    def test_capabilities_are_immutable(self):
        capabilities = DeviceCapabilities()

        with self.assertRaises(FrozenInstanceError):
            capabilities.can_heat = True


class TestDeviceSnapshot(unittest.TestCase):

    def create_snapshot(self, **overrides):
        values = {
            "snapshot_id": "snapshot-001",
            "observed_at": NOW,
            "zones": (
                create_zone(1),
                create_zone(2),
                create_zone(3),
            ),
            "pressure": valid_observation(326.0),
            "connection_status": ConnectionStatus.CONNECTED,
            "capabilities": DeviceCapabilities(
                can_read_pressure=True,
            ),
        }

        values.update(overrides)

        return DeviceSnapshot(**values)

    def test_create_valid_device_snapshot(self):
        snapshot = self.create_snapshot()

        self.assertEqual(
            snapshot.snapshot_id,
            "snapshot-001",
        )
        self.assertEqual(snapshot.observed_at, NOW)
        self.assertEqual(len(snapshot.zones), 3)
        self.assertEqual(snapshot.pressure.value, 326.0)
        self.assertEqual(
            snapshot.connection_status,
            ConnectionStatus.CONNECTED,
        )

    def test_get_zone_by_id(self):
        snapshot = self.create_snapshot()

        for zone_id in (1, 2, 3):
            with self.subTest(zone_id=zone_id):
                self.assertEqual(
                    snapshot.get_zone(zone_id).zone_id,
                    zone_id,
                )

    def test_unknown_zone_is_rejected(self):
        snapshot = self.create_snapshot()

        for zone_id in (0, 4, True, 1.0, "1"):
            with self.subTest(zone_id=zone_id):
                with self.assertRaises(ValueError):
                    snapshot.get_zone(zone_id)

    def test_duplicate_zones_are_rejected(self):
        with self.assertRaises(ValueError):
            self.create_snapshot(
                zones=(
                    create_zone(1),
                    create_zone(1),
                    create_zone(3),
                ),
            )

    def test_missing_zone_is_rejected(self):
        with self.assertRaises(ValueError):
            self.create_snapshot(
                zones=(
                    create_zone(1),
                    create_zone(2),
                ),
            )

    def test_invalid_zone_object_is_rejected(self):
        with self.assertRaises(ValueError):
            self.create_snapshot(
                zones=(create_zone(1), create_zone(2), "3"),
            )

    def test_invalid_pressure_is_rejected(self):
        for value in (
            -1,
            float("nan"),
            float("inf"),
            True,
            "326",
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    self.create_snapshot(
                        pressure=valid_observation(value),
                    )

    def test_zero_pressure_is_supported(self):
        snapshot = self.create_snapshot(
            pressure=valid_observation(0.0),
        )

        self.assertEqual(snapshot.pressure.value, 0.0)

    def test_unavailable_pressure_is_supported(self):
        snapshot = self.create_snapshot(
            pressure=unavailable_observation(),
        )

        self.assertIsNone(snapshot.pressure.value)

    def test_invalid_connection_status_is_rejected(self):
        with self.assertRaises(ValueError):
            self.create_snapshot(
                connection_status="connected",
            )

    def test_invalid_capabilities_are_rejected(self):
        with self.assertRaises(ValueError):
            self.create_snapshot(capabilities={})

    def test_invalid_snapshot_id_is_rejected(self):
        for value in ("", "   ", None, 123):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    self.create_snapshot(
                        snapshot_id=value,
                    )

    def test_naive_snapshot_timestamp_is_rejected(self):
        with self.assertRaises(ValueError):
            self.create_snapshot(
                observed_at=datetime(2026, 12, 8),
            )

    def test_disconnected_snapshot_is_supported(self):
        zones = tuple(
            create_zone(
                zone_id,
                measured_temperature=unavailable_observation(),
                target_temperature=unavailable_observation(),
                current_step=unavailable_observation(),
                elapsed_step_seconds=unavailable_observation(),
                mode=unavailable_observation(),
            )
            for zone_id in (1, 2, 3)
        )

        snapshot = self.create_snapshot(
            zones=zones,
            pressure=unavailable_observation(),
            connection_status=ConnectionStatus.DISCONNECTED,
        )

        self.assertEqual(
            snapshot.connection_status,
            ConnectionStatus.DISCONNECTED,
        )
        self.assertIsNone(
            snapshot.get_zone(1).mode.value
        )

    def test_snapshot_is_immutable(self):
        snapshot = self.create_snapshot()

        with self.assertRaises(FrozenInstanceError):
            snapshot.snapshot_id = "changed"

    def test_snapshot_zones_are_immutable(self):
        zones = [
            create_zone(1),
            create_zone(2),
            create_zone(3),
        ]

        snapshot = self.create_snapshot(zones=zones)

        zones.clear()

        self.assertIsInstance(snapshot.zones, tuple)
        self.assertEqual(len(snapshot.zones), 3)


if __name__ == "__main__":
    unittest.main()
