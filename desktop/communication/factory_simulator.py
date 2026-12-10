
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
    CommandType,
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

    Supported functionality:

    - Connection management.
    - Immutable device snapshots.
    - Independent zone programs.
    - Program reading and writing.
    - Heating, Hold, and Stop commands.
    - Command confirmation.

    Thermal dynamics and automatic step progression
    are not implemented yet.
    """

    def __init__(self) -> None:

        self._connection_status = (
            ConnectionStatus.DISCONNECTED
        )

        self._zones = {
            zone_id: _SimulatedZone(zone_id=zone_id)
            for zone_id in VALID_ZONE_IDS
        }

        self._pressure = DEFAULT_PRESSURE

        self._capabilities = DeviceCapabilities(
            can_read_program=True,
            can_write_program=True,
            can_heat=True,
            can_hold=True,
            can_stop=True,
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

        Connecting does not start or resume a program.
        """

        self._connection_status = (
            ConnectionStatus.CONNECTED
        )

    def disconnect(self) -> None:
        """Close the simulated connection.

        Disconnecting does not stop zone operation
        or remove configured programs.
        """

        self._connection_status = (
            ConnectionStatus.DISCONNECTED
        )

    def get_capabilities(self) -> DeviceCapabilities:
        """Return currently implemented capabilities."""

        return self._capabilities

    def read_snapshot(self) -> DeviceSnapshot:
        """Return an immutable device snapshot."""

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
        """Read the configured program of a zone."""

        self._validate_zone_id(zone_id)
        self._require_connection()

        program = self._zones[zone_id].program

        if program is None:
            raise LookupError(
                f"No program configured for zone {zone_id}"
            )

        return program

    def execute_command(
        self,
        request: CommandRequest,
    ) -> CommandResult:
        """Execute a supported simulator command."""

        if not isinstance(request, CommandRequest):
            raise ValueError(
                "Request must be a CommandRequest"
            )

        if (
            self._connection_status
            is not ConnectionStatus.CONNECTED
        ):
            return self._reject_command(
                request,
                "Simulator is disconnected",
            )

        if request.command_type is CommandType.WRITE_PROGRAM:
            return self._write_program(request)

        if request.command_type is CommandType.HEATING:
            return self._heating(request)

        if request.command_type is CommandType.HOLD:
            return self._hold(request)

        if request.command_type is CommandType.STOP:
            return self._stop(request)

        return self._reject_command(
            request,
            (
                f"Command {request.command_type.value} "
                "is not implemented yet"
            ),
        )

    def _write_program(
        self,
        request: CommandRequest,
    ) -> CommandResult:
        """Store and verify a factory program."""

        zone = self._zones[request.zone_id]
        program = request.program

        if not isinstance(program, FactoryProgram):
            return self._reject_command(
                request,
                "A valid factory program is required",
            )

        if program.zone_id != zone.zone_id:
            return self._reject_command(
                request,
                "Program zone does not match request zone",
            )

        if zone.mode is not FactoryMode.STOPPED:
            return self._reject_command(
                request,
                (
                    f"Zone {zone.zone_id} must be STOPPED "
                    "before writing a program"
                ),
            )

        zone.program = program
        zone.current_step = DEFAULT_STEP_NUMBER
        zone.elapsed_step_seconds = 0.0

        try:
            stored_program = self.read_program(
                zone.zone_id
            )

            if stored_program != program:
                return self._unknown_command(
                    request,
                    "Stored program does not match request",
                )

            snapshot = self.read_snapshot()

        except (ConnectionError, LookupError):
            return self._unknown_command(
                request,
                "Program write could not be verified",
            )

        confirmed_zone = snapshot.get_zone(
            zone.zone_id
        )

        if (
            not confirmed_zone.program_id.is_valid
            or confirmed_zone.program_id.value
            != program.program_id
            or not confirmed_zone.mode.is_valid
            or confirmed_zone.mode.value
            is not FactoryMode.STOPPED
            or not confirmed_zone.current_step.is_valid
            or confirmed_zone.current_step.value
            != DEFAULT_STEP_NUMBER
            or not confirmed_zone.elapsed_step_seconds.is_valid
            or confirmed_zone.elapsed_step_seconds.value
            != 0.0
        ):
            return self._unknown_command(
                request,
                "Snapshot does not confirm program state",
            )

        return self._confirmed_command(
            request,
            snapshot,
            (
                f"Program written and verified "
                f"for zone {zone.zone_id}"
            ),
        )

    def _heating(
        self,
        request: CommandRequest,
    ) -> CommandResult:
        """Start or resume a configured zone program."""

        zone = self._zones[request.zone_id]

        if zone.program is None:
            return self._reject_command(
                request,
                (
                    f"No program configured "
                    f"for zone {zone.zone_id}"
                ),
            )

        if zone.mode not in (
            FactoryMode.STOPPED,
            FactoryMode.HEATING,
            FactoryMode.HOLD,
        ):
            return self._reject_command(
                request,
                "Zone operating mode is unknown",
            )

        if not (
            1 <= zone.current_step
            <= len(zone.program.transitions)
        ):
            return self._reject_command(
                request,
                "Current program step is invalid",
            )

        # Repeated HEATING does not restart the program.
        if zone.mode is FactoryMode.HEATING:
            return self._confirm_zone_state(
                request,
                zone,
            )

        # Calculate the programmed setpoint at the
        # current execution position.
        zone.target_temperature = (
            self._get_programmed_temperature(zone)
        )

        # Preserve the current step and elapsed time.
        zone.mode = FactoryMode.HEATING

        return self._confirm_zone_state(
            request,
            zone,
        )

    def _hold(
        self,
        request: CommandRequest,
    ) -> CommandResult:
        """Pause program progression and hold temperature."""

        zone = self._zones[request.zone_id]

        if zone.mode is FactoryMode.HOLD:
            # Preserve the previously captured setpoint.
            return self._confirm_zone_state(
                request,
                zone,
            )

        if zone.mode is not FactoryMode.HEATING:
            return self._reject_command(
                request,
                (
                    f"Zone {zone.zone_id} must be HEATING "
                    "before entering HOLD"
                ),
            )

        # Capture the current measured temperature.
        zone.target_temperature = (
            zone.measured_temperature
        )

        zone.mode = FactoryMode.HOLD

        # Current step and elapsed time are preserved.

        return self._confirm_zone_state(
            request,
            zone,
        )

    def _stop(
        self,
        request: CommandRequest,
    ) -> CommandResult:
        """Stop program execution and reset its position."""

        zone = self._zones[request.zone_id]

        zone.mode = FactoryMode.STOPPED

        zone.current_step = DEFAULT_STEP_NUMBER
        zone.elapsed_step_seconds = 0.0

        # Represent the inactive simulator setpoint.
        # STOPPED must not maintain this temperature.
        zone.target_temperature = DEFAULT_TEMPERATURE

        # Preserve the measured temperature and program.

        return self._confirm_zone_state(
            request,
            zone,
        )

    @staticmethod
    def _get_programmed_temperature(
        zone: _SimulatedZone,
    ) -> float:
        """Calculate the nominal program setpoint.

        The setpoint is interpolated between the current
        transition's starting and ending temperatures.

        This does not simulate physical heating or cooling.
        """

        program = zone.program

        if program is None:
            raise LookupError(
                "No program configured"
            )

        transition = program.transitions[
            zone.current_step - 1
        ]

        duration_seconds = (
            transition.duration_minutes * 60.0
        )

        progress = min(
            1.0,
            max(
                0.0,
                zone.elapsed_step_seconds
                / duration_seconds,
            ),
        )

        start_temperature = (
            transition.start_point.temperature
        )

        end_temperature = (
            transition.end_point.temperature
        )

        return (
            start_temperature
            + (
                end_temperature - start_temperature
            ) * progress
        )

    def _confirm_zone_state(
        self,
        request: CommandRequest,
        zone: _SimulatedZone,
    ) -> CommandResult:
        """Verify an operating command using a snapshot."""

        expected_state = {
            "mode": zone.mode,
            "current_step": zone.current_step,
            "elapsed_step_seconds": (
                zone.elapsed_step_seconds
            ),
            "target_temperature": (
                zone.target_temperature
            ),
            "measured_temperature": (
                zone.measured_temperature
            ),
        }

        try:
            snapshot = self.read_snapshot()

        except ConnectionError:
            return self._unknown_command(
                request,
                "Operating command could not be verified",
            )

        confirmed_zone = snapshot.get_zone(
            zone.zone_id
        )

        for field_name, expected_value in (
            expected_state.items()
        ):
            observation = getattr(
                confirmed_zone,
                field_name,
            )

            if (
                not observation.is_valid
                or observation.value != expected_value
            ):
                return self._unknown_command(
                    request,
                    (
                        "Snapshot does not confirm "
                        f"{field_name}"
                    ),
                )

        return self._confirmed_command(
            request,
            snapshot,
            (
                f"Command {request.command_type.value} "
                f"confirmed for zone {zone.zone_id}"
            ),
        )

    @staticmethod
    def _confirmed_command(
        request: CommandRequest,
        snapshot: DeviceSnapshot,
        message: str,
    ) -> CommandResult:
        """Return a confirmed command result."""

        return CommandResult(
            request=request,
            status=CommandStatus.CONFIRMED,
            updated_at=max(
                snapshot.observed_at,
                request.requested_at,
            ),
            message=message,
            confirmation_snapshot_id=(
                snapshot.snapshot_id
            ),
        )

    @staticmethod
    def _reject_command(
        request: CommandRequest,
        message: str,
    ) -> CommandResult:
        """Return a rejected command result."""

        return CommandResult(
            request=request,
            status=CommandStatus.REJECTED,
            updated_at=max(
                datetime.now(timezone.utc),
                request.requested_at,
            ),
            message=message,
        )

    @staticmethod
    def _unknown_command(
        request: CommandRequest,
        message: str,
    ) -> CommandResult:
        """Represent an unverified command outcome."""

        return CommandResult(
            request=request,
            status=CommandStatus.UNKNOWN,
            updated_at=max(
                datetime.now(timezone.utc),
                request.requested_at,
            ),
            message=message,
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
