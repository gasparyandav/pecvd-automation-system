
"""Tests for the PECVD device interface contract."""

import inspect
import unittest

from abc import ABC
from datetime import datetime, timezone
from typing import get_type_hints

from desktop.core.factory_program_models import (
    FactoryProgram,
    ProgramPoint,
)

from desktop.core.device_models import (
    ConnectionStatus,
    DataQuality,
    DeviceCapabilities,
    DeviceSnapshot,
    FactoryMode,
    Observation,
    ZoneSnapshot,
)

from desktop.core.command_models import (
    CommandRequest,
    CommandResult,
    CommandSource,
    CommandStatus,
    CommandType,
)

from desktop.communication.device_interface import (
    DeviceInterface,
)


NOW = datetime(
    2026, 12, 10, 12, 0, 0,
    tzinfo=timezone.utc,
)


REQUIRED_METHODS = {
    "connect",
    "disconnect",
    "get_capabilities",
    "read_snapshot",
    "read_program",
    "execute_command",
}


def create_program(zone_id: int) -> FactoryProgram:
    """Create a sample factory program."""

    return FactoryProgram(
        program_id=f"program-{zone_id}",
        name=f"Zone {zone_id} program",
        version=1,
        zone_id=zone_id,
        equipment_model="CY-PECVD-T01",
        points=(
            ProgramPoint(
                point_number=1,
                temperature=25.0,
                duration_to_next_minutes=10.0,
            ),
            ProgramPoint(
                point_number=2,
                temperature=100.0,
                duration_to_next_minutes=None,
            ),
        ),
    )


def observation(value):
    """Create a valid observation."""

    return Observation(
        value=value,
        observed_at=NOW,
        quality=DataQuality.VALID,
    )


def create_zone(zone_id: int) -> ZoneSnapshot:
    """Create a sample zone snapshot."""

    return ZoneSnapshot(
        zone_id=zone_id,
        measured_temperature=observation(25.0),
        target_temperature=observation(25.0),
        current_step=observation(1),
        elapsed_step_seconds=observation(0.0),
        mode=observation(FactoryMode.STOPPED),
        program_id=observation(
            f"program-{zone_id}"
        ),
        fault_codes=observation(()),
    )


class StubDevice(DeviceInterface):
    """Test-only implementation of the interface.

    This is not a factory simulator or hardware adapter.
    """

    def __init__(self):
        self.connected = False

        self.capabilities = DeviceCapabilities(
            can_read_program=True,
        )

        self.programs = {
            zone_id: create_program(zone_id)
            for zone_id in (1, 2, 3)
        }

    def connect(self) -> None:
        self.connected = True

    def disconnect(self) -> None:
        self.connected = False

    def get_capabilities(self) -> DeviceCapabilities:
        return self.capabilities

    def read_snapshot(self) -> DeviceSnapshot:

        if not self.connected:
            raise ConnectionError(
                "Stub device is disconnected"
            )

        return DeviceSnapshot(
            snapshot_id="snapshot-001",
            observed_at=NOW,
            zones=tuple(
                create_zone(zone_id)
                for zone_id in (1, 2, 3)
            ),
            pressure=Observation(
                value=None,
                observed_at=None,
                quality=DataQuality.UNAVAILABLE,
            ),
            connection_status=(
                ConnectionStatus.CONNECTED
            ),
            capabilities=self.capabilities,
        )

    def read_program(
        self,
        zone_id: int,
    ) -> FactoryProgram:

        if not self.connected:
            raise ConnectionError(
                "Stub device is disconnected"
            )

        if (
            type(zone_id) is not int
            or zone_id not in self.programs
        ):
            raise ValueError("Invalid zone ID")

        return self.programs[zone_id]

    def execute_command(
        self,
        request: CommandRequest,
    ) -> CommandResult:

        return CommandResult(
            request=request,
            status=CommandStatus.REJECTED,
            updated_at=request.requested_at,
            message=(
                "Stub device does not execute commands"
            ),
        )


class TestDeviceInterface(unittest.TestCase):
    """Test the abstract interface contract."""

    def test_interface_inherits_abc(self):

        self.assertTrue(
            issubclass(DeviceInterface, ABC)
        )

    def test_interface_is_abstract(self):

        self.assertTrue(
            inspect.isabstract(DeviceInterface)
        )

    def test_interface_cannot_be_instantiated(self):

        with self.assertRaises(TypeError):
            DeviceInterface()

    def test_required_abstract_methods(self):

        self.assertEqual(
            DeviceInterface.__abstractmethods__,
            frozenset(REQUIRED_METHODS),
        )

    def test_all_required_methods_are_callable(self):

        for method_name in REQUIRED_METHODS:

            with self.subTest(method=method_name):

                self.assertTrue(
                    callable(
                        getattr(
                            DeviceInterface,
                            method_name,
                        )
                    )
                )

    def test_incomplete_implementation_is_abstract(self):

        class IncompleteDevice(DeviceInterface):

            def connect(self) -> None:
                pass

        self.assertTrue(
            inspect.isabstract(IncompleteDevice)
        )

        with self.assertRaises(TypeError):
            IncompleteDevice()

    def test_complete_implementation_is_concrete(self):

        self.assertFalse(
            inspect.isabstract(StubDevice)
        )

        self.assertIsInstance(
            StubDevice(),
            DeviceInterface,
        )


class TestDeviceInterfaceSignatures(
    unittest.TestCase
):
    """Test method signatures and type annotations."""

    def assert_parameters(
        self,
        method,
        expected,
    ):

        signature = inspect.signature(method)

        self.assertEqual(
            tuple(signature.parameters),
            expected,
        )

    def test_connect_signature(self):

        self.assert_parameters(
            DeviceInterface.connect,
            ("self",),
        )

        hints = get_type_hints(
            DeviceInterface.connect
        )

        self.assertIs(
            hints["return"],
            type(None),
        )

    def test_disconnect_signature(self):

        self.assert_parameters(
            DeviceInterface.disconnect,
            ("self",),
        )

        hints = get_type_hints(
            DeviceInterface.disconnect
        )

        self.assertIs(
            hints["return"],
            type(None),
        )

    def test_get_capabilities_signature(self):

        self.assert_parameters(
            DeviceInterface.get_capabilities,
            ("self",),
        )

        hints = get_type_hints(
            DeviceInterface.get_capabilities
        )

        self.assertIs(
            hints["return"],
            DeviceCapabilities,
        )

    def test_read_snapshot_signature(self):

        self.assert_parameters(
            DeviceInterface.read_snapshot,
            ("self",),
        )

        hints = get_type_hints(
            DeviceInterface.read_snapshot
        )

        self.assertIs(
            hints["return"],
            DeviceSnapshot,
        )

    def test_read_program_signature(self):

        self.assert_parameters(
            DeviceInterface.read_program,
            ("self", "zone_id"),
        )

        hints = get_type_hints(
            DeviceInterface.read_program
        )

        self.assertIs(
            hints["zone_id"],
            int,
        )

        self.assertIs(
            hints["return"],
            FactoryProgram,
        )

    def test_execute_command_signature(self):

        self.assert_parameters(
            DeviceInterface.execute_command,
            ("self", "request"),
        )

        hints = get_type_hints(
            DeviceInterface.execute_command
        )

        self.assertIs(
            hints["request"],
            CommandRequest,
        )

        self.assertIs(
            hints["return"],
            CommandResult,
        )


class TestDeviceInterfaceImplementation(
    unittest.TestCase
):
    """Test compatibility with existing domain models."""

    def setUp(self):

        self.device: DeviceInterface = StubDevice()

    def test_connect(self):

        self.device.connect()

        self.assertTrue(
            self.device.connected
        )

    def test_disconnect(self):

        self.device.connect()

        self.device.disconnect()

        self.assertFalse(
            self.device.connected
        )

    def test_get_capabilities(self):

        capabilities = (
            self.device.get_capabilities()
        )

        self.assertIsInstance(
            capabilities,
            DeviceCapabilities,
        )

        self.assertTrue(
            capabilities.can_read_program
        )

        self.assertFalse(
            capabilities.can_heat
        )

    def test_read_snapshot(self):

        self.device.connect()

        snapshot = self.device.read_snapshot()

        self.assertIsInstance(
            snapshot,
            DeviceSnapshot,
        )

        self.assertEqual(
            snapshot.connection_status,
            ConnectionStatus.CONNECTED,
        )

        self.assertEqual(
            len(snapshot.zones),
            3,
        )

    def test_read_snapshot_contains_all_zones(self):

        self.device.connect()

        snapshot = self.device.read_snapshot()

        self.assertEqual(
            {zone.zone_id for zone in snapshot.zones},
            {1, 2, 3},
        )

    def test_read_program(self):

        self.device.connect()

        program = self.device.read_program(1)

        self.assertIsInstance(
            program,
            FactoryProgram,
        )

        self.assertEqual(
            program.zone_id,
            1,
        )

    def test_read_program_for_all_zones(self):

        self.device.connect()

        for zone_id in (1, 2, 3):

            with self.subTest(zone_id=zone_id):

                program = self.device.read_program(
                    zone_id
                )

                self.assertEqual(
                    program.zone_id,
                    zone_id,
                )

    def test_execute_command_returns_command_result(self):

        request = CommandRequest(
            command_id="command-001",
            command_type=CommandType.HEATING,
            source=CommandSource.MANUAL,
            zone_id=1,
            requested_at=NOW,
        )

        result = self.device.execute_command(
            request
        )

        self.assertIsInstance(
            result,
            CommandResult,
        )

        self.assertEqual(
            result.request,
            request,
        )

        self.assertEqual(
            result.status,
            CommandStatus.REJECTED,
        )

        self.assertFalse(
            result.is_successful
        )


if __name__ == "__main__":
    unittest.main()
