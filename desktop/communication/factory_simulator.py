
"""Factory-level simulator for the three-zone PECVD device."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import TypeVar
from uuid import uuid4

from desktop.communication.device_interface import (
    DeviceInterface,
)

from desktop.core.factory_program_models import (
    FactoryProgram,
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
    CommandStatus,
)


VALID_ZONE_IDS = (1, 2, 3)

DEFAULT_TEMPERATURE = 25.0
DEFAULT_PRESSURE = 326.0
DEFAULT_STEP_NUMBER = 1

T = TypeVar("T")


@dataclass
class _SimulatedZone:
    """Internal mutable state of a simulated zone."""

    zone_id: int

    measured_temperature: float = DEFAULT_TEMPERATURE

    target_temperature: float = DEFAULT_TEMPERATURE

    mode: FactoryMode = FactoryMode.STOPPED

    current_step: int = DEFAULT_STEP_NUMBER

    elapsed_step_seconds: float = 0.0

    program: FactoryProgram | None = None

    fault_codes: tuple[str, ...] = ()


class FactorySimulator(DeviceInterface):
    """Simulate the factory-level PECVD device.

    The simulator implements the common device interface
    without communicating with physical equipment.

    Phase 3.1 supports initialization, connection
    management, capabilities, and device observations.
    """

    def __init__(self) -> None:

        self._connection_status = (
            ConnectionStatus.DISCONNECTED
        )

        self._zones = {
            zone_id: _SimulatedZone(
                zone_id=zone_id,
            )
            for zone_id in VALID_ZONE_IDS
        }

        self._pressure = DEFAULT_PRESSURE

        self._capabilities = DeviceCapabilities(
            can_read_program=False,
            can_write_program=False,
            can_heat=False,
            can_hold=False,
            can_stop=False,
            can_select_step=False,
            can_global_control=False,
            can_read_pressure=True,
            can_read_faults=True,
        )

    @property
    def connection_status(self) -> ConnectionStatus:
        """Return the current connection status."""

        return self._connection_status

    def connect(self) -> None:
        """Establish a simulated connection.

        Connecting does not change zone operating modes
        or start heating.
        """

        self._connection_status = (
            ConnectionStatus.CONNECTED
        )

    def disconnect(self) -> None:
        """Close the simulated connection.

        Disconnecting does not reset zone state
        or change zone operating modes.
        """

        self._connection_status = (
            ConnectionStatus.DISCONNECTED
        )

    def get_capabilities(self) -> DeviceCapabilities:
        """Return currently implemented capabilities."""

        return self._capabilities

    def read_snapshot(self) -> DeviceSnapshot:
        """Return an immutable snapshot of the device."""

        self._require_connection()

        observed_at = datetime.now(timezone.utc)

        zones = tuple(
            self._create_zone_snapshot(
                zone,
                observed_at,
            )
            for zone in self._zones.values()
        )

        return DeviceSnapshot(
            snapshot_id=str(uuid4()),
            observed_at=observed_at,
            zones=zones,
            pressure=self._valid_observation(
                self._pressure,
                observed_at,
            ),
            connection_status=self._connection_status,
            capabilities=self._capabilities,
        )

    def read_program(
        self,
        zone_id: int,
    ) -> FactoryProgram:
        """Read a zone program.

        Program reading will be implemented
        in Phase 3.2.
        """

        self._validate_zone_id(zone_id)

        self._require_connection()

        raise NotImplementedError(
            "Program reading is not implemented yet"
        )

    def execute_command(
        self,
        request: CommandRequest,
    ) -> CommandResult:
        """Reject commands that are not implemented.

        No command changes simulator state
        during Phase 3.1.
        """

        if not isinstance(request, CommandRequest):
            raise ValueError(
                "Request must be a CommandRequest"
            )

        updated_at = max(
            datetime.now(timezone.utc),
            request.requested_at,
        )

        if (
            self._connection_status
            is not ConnectionStatus.CONNECTED
        ):
            return CommandResult(
                request=request,
                status=CommandStatus.REJECTED,
                updated_at=updated_at,
                message="Simulator is disconnected",
            )

        return CommandResult(
            request=request,
            status=CommandStatus.REJECTED,
            updated_at=updated_at,
            message=(
                f"Command {request.command_type.value} "
                "is not implemented yet"
            ),
        )

    def _require_connection(self) -> None:
        """Require an active simulated connection."""

        if (
            self._connection_status
            is not ConnectionStatus.CONNECTED
        ):
            raise ConnectionError(
                "Simulator is disconnected"
            )

    @staticmethod
    def _validate_zone_id(zone_id: int) -> None:
        """Validate a zone identifier."""

        if (
            type(zone_id) is not int
            or zone_id not in VALID_ZONE_IDS
        ):
            raise ValueError(
                "Zone ID must be 1, 2, or 3"
            )

    @staticmethod
    def _valid_observation(
        value: T,
        observed_at: datetime,
    ) -> Observation[T]:
        """Create a valid simulator observation."""

        return Observation(
            value=value,
            observed_at=observed_at,
            quality=DataQuality.VALID,
        )

    @staticmethod
    def _unavailable_observation() -> Observation:
        """Represent an unavailable observation."""

        return Observation(
            value=None,
            observed_at=None,
            quality=DataQuality.UNAVAILABLE,
        )

    def _create_zone_snapshot(
        self,
        zone: _SimulatedZone,
        observed_at: datetime,
    ) -> ZoneSnapshot:
        """Convert internal zone state into a snapshot."""

        if zone.program is None:
            program_id = (
                self._unavailable_observation()
            )
        else:
            program_id = self._valid_observation(
                zone.program.program_id,
                observed_at,
            )

        return ZoneSnapshot(
            zone_id=zone.zone_id,

            measured_temperature=(
                self._valid_observation(
                    zone.measured_temperature,
                    observed_at,
                )
            ),

            target_temperature=(
                self._valid_observation(
                    zone.target_temperature,
                    observed_at,
                )
            ),

            current_step=(
                self._valid_observation(
                    zone.current_step,
                    observed_at,
                )
            ),

            elapsed_step_seconds=(
                self._valid_observation(
                    zone.elapsed_step_seconds,
                    observed_at,
                )
            ),

            mode=self._valid_observation(
                zone.mode,
                observed_at,
            ),

            program_id=program_id,

            fault_codes=self._valid_observation(
                zone.fault_codes,
                observed_at,
            ),
        )
