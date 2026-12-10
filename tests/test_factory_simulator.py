
"""Tests for the PECVD factory simulator."""

import inspect
import unittest

from desktop.communication.device_interface import (
    DeviceInterface,
)

from desktop.communication.factory_simulator import (
    FactorySimulator,
)

from desktop.core.device_models import (
    ConnectionStatus,
    DataQuality,
    DeviceCapabilities,
    DeviceSnapshot,
    FactoryMode,
)


class TestFactorySimulatorInitialization(
    unittest.TestCase
):
    """Test simulator initialization."""

    def setUp(self):
        self.simulator = FactorySimulator()

    def test_implements_device_interface(self):
        self.assertIsInstance(
            self.simulator,
            DeviceInterface,
        )

    def test_simulator_is_concrete(self):
        self.assertFalse(
            inspect.isabstract(FactorySimulator)
        )

    def test_initial_connection_status(self):
        self.assertEqual(
            self.simulator.connection_status,
            ConnectionStatus.DISCONNECTED,
        )

    def test_initial_capabilities(self):
        capabilities = (
            self.simulator.get_capabilities()
        )

        self.assertIsInstance(
            capabilities,
            DeviceCapabilities,
        )

        self.assertTrue(
            capabilities.can_read_pressure
        )

        self.assertTrue(
            capabilities.can_read_faults
        )

        self.assertTrue(
            capabilities.can_read_program
        )

        self.assertTrue(
            capabilities.can_write_program
        )

    def test_unimplemented_capabilities_are_disabled(self):
        capabilities = (
            self.simulator.get_capabilities()
        )

        for name in (
            "can_heat",
            "can_hold",
            "can_stop",
            "can_select_step",
            "can_global_control",
        ):
            with self.subTest(capability=name):
                self.assertFalse(
                    getattr(capabilities, name)
                )


class TestFactorySimulatorConnection(
    unittest.TestCase
):
    """Test simulator connection lifecycle."""

    def setUp(self):
        self.simulator = FactorySimulator()

    def test_connect(self):
        self.simulator.connect()

        self.assertEqual(
            self.simulator.connection_status,
            ConnectionStatus.CONNECTED,
        )

    def test_disconnect(self):
        self.simulator.connect()
        self.simulator.disconnect()

        self.assertEqual(
            self.simulator.connection_status,
            ConnectionStatus.DISCONNECTED,
        )

    def test_connect_returns_none(self):
        self.assertIsNone(
            self.simulator.connect()
        )

    def test_disconnect_returns_none(self):
        self.assertIsNone(
            self.simulator.disconnect()
        )

    def test_repeated_connect_is_supported(self):
        self.simulator.connect()
        self.simulator.connect()

        self.assertEqual(
            self.simulator.connection_status,
            ConnectionStatus.CONNECTED,
        )

    def test_repeated_disconnect_is_supported(self):
        self.simulator.disconnect()
        self.simulator.disconnect()

        self.assertEqual(
            self.simulator.connection_status,
            ConnectionStatus.DISCONNECTED,
        )

    def test_reconnect(self):
        self.simulator.connect()
        self.simulator.disconnect()
        self.simulator.connect()

        self.assertEqual(
            self.simulator.connection_status,
            ConnectionStatus.CONNECTED,
        )

    def test_read_snapshot_while_disconnected(self):
        with self.assertRaises(ConnectionError):
            self.simulator.read_snapshot()

    def test_read_snapshot_after_disconnect(self):
        self.simulator.connect()
        self.simulator.disconnect()

        with self.assertRaises(ConnectionError):
            self.simulator.read_snapshot()


class TestFactorySimulatorSnapshot(
    unittest.TestCase
):
    """Test initial simulator observations."""

    def setUp(self):
        self.simulator = FactorySimulator()
        self.simulator.connect()

    def test_snapshot_type(self):
        snapshot = self.simulator.read_snapshot()

        self.assertIsInstance(
            snapshot,
            DeviceSnapshot,
        )

    def test_snapshot_connection_status(self):
        snapshot = self.simulator.read_snapshot()

        self.assertEqual(
            snapshot.connection_status,
            ConnectionStatus.CONNECTED,
        )

    def test_snapshot_contains_three_zones(self):
        snapshot = self.simulator.read_snapshot()

        self.assertEqual(
            len(snapshot.zones),
            3,
        )

        self.assertEqual(
            {zone.zone_id for zone in snapshot.zones},
            {1, 2, 3},
        )

    def test_initial_measured_temperatures(self):
        snapshot = self.simulator.read_snapshot()

        for zone in snapshot.zones:
            with self.subTest(zone=zone.zone_id):
                self.assertEqual(
                    zone.measured_temperature.value,
                    25.0,
                )

                self.assertEqual(
                    zone.measured_temperature.quality,
                    DataQuality.VALID,
                )

    def test_initial_target_temperatures(self):
        snapshot = self.simulator.read_snapshot()

        for zone in snapshot.zones:
            with self.subTest(zone=zone.zone_id):
                self.assertEqual(
                    zone.target_temperature.value,
                    25.0,
                )

                self.assertEqual(
                    zone.target_temperature.quality,
                    DataQuality.VALID,
                )

    def test_initial_zone_modes(self):
        snapshot = self.simulator.read_snapshot()

        for zone in snapshot.zones:
            with self.subTest(zone=zone.zone_id):
                self.assertEqual(
                    zone.mode.value,
                    FactoryMode.STOPPED,
                )

                self.assertEqual(
                    zone.mode.quality,
                    DataQuality.VALID,
                )

    def test_initial_step_numbers(self):
        snapshot = self.simulator.read_snapshot()

        for zone in snapshot.zones:
            with self.subTest(zone=zone.zone_id):
                self.assertEqual(
                    zone.current_step.value,
                    1,
                )

                self.assertEqual(
                    zone.current_step.quality,
                    DataQuality.VALID,
                )

    def test_initial_elapsed_step_times(self):
        snapshot = self.simulator.read_snapshot()

        for zone in snapshot.zones:
            with self.subTest(zone=zone.zone_id):
                self.assertEqual(
                    zone.elapsed_step_seconds.value,
                    0.0,
                )

                self.assertEqual(
                    zone.elapsed_step_seconds.quality,
                    DataQuality.VALID,
                )

    def test_initial_program_is_unavailable(self):
        snapshot = self.simulator.read_snapshot()

        for zone in snapshot.zones:
            with self.subTest(zone=zone.zone_id):
                self.assertIsNone(
                    zone.program_id.value
                )

                self.assertEqual(
                    zone.program_id.quality,
                    DataQuality.UNAVAILABLE,
                )

    def test_initial_fault_codes(self):
        snapshot = self.simulator.read_snapshot()

        for zone in snapshot.zones:
            with self.subTest(zone=zone.zone_id):
                self.assertEqual(
                    zone.fault_codes.value,
                    (),
                )

                self.assertEqual(
                    zone.fault_codes.quality,
                    DataQuality.VALID,
                )

    def test_initial_pressure(self):
        snapshot = self.simulator.read_snapshot()

        self.assertEqual(
            snapshot.pressure.value,
            326.0,
        )

        self.assertEqual(
            snapshot.pressure.quality,
            DataQuality.VALID,
        )

    def test_snapshot_capabilities(self):
        snapshot = self.simulator.read_snapshot()

        self.assertEqual(
            snapshot.capabilities,
            self.simulator.get_capabilities(),
        )

    def test_snapshot_ids_are_unique(self):
        first = self.simulator.read_snapshot()
        second = self.simulator.read_snapshot()

        self.assertNotEqual(
            first.snapshot_id,
            second.snapshot_id,
        )

    def test_snapshot_timestamp_is_timezone_aware(self):
        snapshot = self.simulator.read_snapshot()

        self.assertIsNotNone(
            snapshot.observed_at.tzinfo
        )

        self.assertIsNotNone(
            snapshot.observed_at.utcoffset()
        )

    def test_valid_observations_have_snapshot_timestamp(self):
        snapshot = self.simulator.read_snapshot()

        for zone in snapshot.zones:
            observations = (
                zone.measured_temperature,
                zone.target_temperature,
                zone.current_step,
                zone.elapsed_step_seconds,
                zone.mode,
                zone.fault_codes,
            )

            for observation in observations:
                self.assertEqual(
                    observation.observed_at,
                    snapshot.observed_at,
                )

        self.assertEqual(
            snapshot.pressure.observed_at,
            snapshot.observed_at,
        )

    def test_connect_does_not_start_heating(self):
        snapshot = self.simulator.read_snapshot()

        for zone in snapshot.zones:
            self.assertEqual(
                zone.mode.value,
                FactoryMode.STOPPED,
            )

    def test_reconnect_does_not_start_heating(self):
        self.simulator.disconnect()
        self.simulator.connect()

        snapshot = self.simulator.read_snapshot()

        for zone in snapshot.zones:
            self.assertEqual(
                zone.mode.value,
                FactoryMode.STOPPED,
            )


if __name__ == "__main__":
    unittest.main()
