
"""Factory-level simulator for the three-zone PECVD device."""

from __future__ import annotations

import math

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import TypeVar
from uuid import uuid4

from desktop.communication.device_interface import DeviceInterface

from desktop.core.factory_program_models import FactoryProgram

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

AMBIENT_TEMPERATURE = 25.0
HEATING_RATE_PER_SECOND = 1.0
COOLING_TIME_CONSTANT = 600.0
TEMPERATURE_TOLERANCE = 0.1

T = TypeVar("T")


@dataclass
class _SimulatedZone:
    """Internal mutable state of a simulated factory zone."""

    zone_id: int

    measured_temperature: float = DEFAULT_TEMPERATURE
    target_temperature: float = DEFAULT_TEMPERATURE

    mode: FactoryMode = FactoryMode.STOPPED

    current_step: int = DEFAULT_STEP_NUMBER
    elapsed_step_seconds: float = 0.0

    program: FactoryProgram | None = None

    fault_codes: tuple[str, ...] = ()

    initial_temperature_reached: bool = False
    program_completed: bool = False

    heating_rate: float = HEATING_RATE_PER_SECOND
    cooling_time_constant: float = COOLING_TIME_CONSTANT


class FactorySimulator(DeviceInterface):
    """Protocol-independent simulator of the factory controller."""

    def __init__(self) -> None:
        self._connection_status = ConnectionStatus.DISCONNECTED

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

    # =========================================================
    # Connection management
    # =========================================================

    @property
    def connection_status(self) -> ConnectionStatus:
        return self._connection_status

    def connect(self) -> None:
        """Establish a simulated communication connection."""

        self._connection_status = ConnectionStatus.CONNECTED

    def disconnect(self) -> None:
        """Disconnect communication without stopping the device."""

        self._connection_status = ConnectionStatus.DISCONNECTED

    def get_capabilities(self) -> DeviceCapabilities:
        """Return the currently supported device capabilities."""

        return self._capabilities

    # =========================================================
    # Snapshot and program reading
    # =========================================================

    def read_snapshot(self) -> DeviceSnapshot:
        """Return an immutable snapshot of the current device state."""

        self._require_connection()

        observed_at = datetime.now(timezone.utc)

        zones = tuple(
            self._create_zone_snapshot(zone, observed_at)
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

    def read_program(self, zone_id: int) -> FactoryProgram:
        """Read the configured factory program of a zone."""

        self._validate_zone_id(zone_id)
        self._require_connection()

        program = self._zones[zone_id].program

        if program is None:
            raise LookupError(
                f"No program configured for zone {zone_id}"
            )

        return program

    # =========================================================
    # Command execution
    # =========================================================

    def execute_command(
        self,
        request: CommandRequest,
    ) -> CommandResult:
        """Execute a supported factory command."""

        if not isinstance(request, CommandRequest):
            raise ValueError(
                "Request must be a CommandRequest"
            )

        if self._connection_status is not ConnectionStatus.CONNECTED:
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
            f"Command {request.command_type.value} "
            "is not implemented yet",
        )

    # =========================================================
    # Program writing
    # =========================================================

    def _write_program(
        self,
        request: CommandRequest,
    ) -> CommandResult:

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
                f"Zone {zone.zone_id} must be STOPPED "
                "before writing a program",
            )

        zone.program = program

        zone.current_step = DEFAULT_STEP_NUMBER
        zone.elapsed_step_seconds = 0.0

        zone.initial_temperature_reached = False
        zone.program_completed = False

        try:
            stored_program = self.read_program(zone.zone_id)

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

        confirmed_zone = snapshot.get_zone(zone.zone_id)

        if (
            not confirmed_zone.program_id.is_valid
            or confirmed_zone.program_id.value != program.program_id
            or not confirmed_zone.mode.is_valid
            or confirmed_zone.mode.value is not FactoryMode.STOPPED
            or not confirmed_zone.current_step.is_valid
            or confirmed_zone.current_step.value != DEFAULT_STEP_NUMBER
            or not confirmed_zone.elapsed_step_seconds.is_valid
            or confirmed_zone.elapsed_step_seconds.value != 0.0
        ):
            return self._unknown_command(
                request,
                "Snapshot does not confirm program state",
            )

        return self._confirmed_command(
            request,
            snapshot,
            f"Program written and verified for zone {zone.zone_id}",
        )

    # =========================================================
    # Operating commands
    # =========================================================

    def _heating(
        self,
        request: CommandRequest,
    ) -> CommandResult:

        zone = self._zones[request.zone_id]

        if zone.program is None:
            return self._reject_command(
                request,
                f"No program configured for zone {zone.zone_id}",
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

        if zone.mode is FactoryMode.HEATING:
            return self._confirm_zone_state(
                request,
                zone,
            )

        if zone.mode is FactoryMode.STOPPED:

            if zone.program_completed:
                zone.current_step = DEFAULT_STEP_NUMBER
                zone.elapsed_step_seconds = 0.0

            zone.program_completed = False
            zone.initial_temperature_reached = False

        zone.target_temperature = (
            self._get_programmed_temperature(zone)
        )

        zone.mode = FactoryMode.HEATING

        return self._confirm_zone_state(
            request,
            zone,
        )

    def _hold(
        self,
        request: CommandRequest,
    ) -> CommandResult:

        zone = self._zones[request.zone_id]

        if zone.mode is FactoryMode.HOLD:
            return self._confirm_zone_state(
                request,
                zone,
            )

        if zone.mode is not FactoryMode.HEATING:
            return self._reject_command(
                request,
                f"Zone {zone.zone_id} must be HEATING "
                "before entering HOLD",
            )

        zone.target_temperature = zone.measured_temperature

        zone.mode = FactoryMode.HOLD

        return self._confirm_zone_state(
            request,
            zone,
        )

    def _stop(
        self,
        request: CommandRequest,
    ) -> CommandResult:

        zone = self._zones[request.zone_id]

        zone.mode = FactoryMode.STOPPED

        zone.current_step = DEFAULT_STEP_NUMBER
        zone.elapsed_step_seconds = 0.0

        zone.target_temperature = DEFAULT_TEMPERATURE

        zone.initial_temperature_reached = False
        zone.program_completed = False

        return self._confirm_zone_state(
            request,
            zone,
        )

    # =========================================================
    # Simulation time
    # =========================================================

    def update(self, elapsed_seconds: float) -> None:
        """
        Advance the simulated device by the specified time.

        Simulation time is independent of wall-clock time and
        communication connection status.
        """

        elapsed_seconds = self._validate_elapsed_seconds(
            elapsed_seconds
        )

        if elapsed_seconds == 0.0:
            return

        for zone in self._zones.values():
            self._update_zone(
                zone,
                elapsed_seconds,
            )

    @staticmethod
    def _validate_elapsed_seconds(
        elapsed_seconds: float,
    ) -> float:
        """Validate and normalize simulation time."""

        if type(elapsed_seconds) not in (int, float):
            raise ValueError(
                "Elapsed seconds must be a number"
            )

        try:
            elapsed_seconds = float(elapsed_seconds)

        except (OverflowError, ValueError):
            raise ValueError(
                "Elapsed seconds must be finite"
            ) from None

        if not math.isfinite(elapsed_seconds):
            raise ValueError(
                "Elapsed seconds must be finite"
            )

        if elapsed_seconds < 0.0:
            raise ValueError(
                "Elapsed seconds cannot be negative"
            )

        return elapsed_seconds

    def _update_zone(
        self,
        zone: _SimulatedZone,
        elapsed_seconds: float,
    ) -> None:
        """Advance one zone independently."""

        if zone.mode is FactoryMode.STOPPED:
            self._update_stopped_zone(
                zone,
                elapsed_seconds,
            )

        elif zone.mode is FactoryMode.HOLD:
            self._update_hold_zone(
                zone,
                elapsed_seconds,
            )

        elif zone.mode is FactoryMode.HEATING:
            self._update_heating_zone(
                zone,
                elapsed_seconds,
            )

    # =========================================================
    # Thermal simulation by operating mode
    # =========================================================

    def _update_stopped_zone(
        self,
        zone: _SimulatedZone,
        elapsed_seconds: float,
    ) -> None:
        """Simulate passive cooling with the heater disabled."""

        zone.measured_temperature = self._passive_temperature(
            current_temperature=zone.measured_temperature,
            elapsed_seconds=elapsed_seconds,
            time_constant=zone.cooling_time_constant,
        )

    def _update_hold_zone(
        self,
        zone: _SimulatedZone,
        elapsed_seconds: float,
    ) -> None:
        """
        Maintain the captured HOLD temperature.

        Program time and initial preparation state remain frozen.
        """

        self._move_towards_target(
            zone,
            zone.target_temperature,
            elapsed_seconds,
        )

    def _update_heating_zone(
        self,
        zone: _SimulatedZone,
        elapsed_seconds: float,
    ) -> None:
        """Advance initial preparation or program execution."""

        if zone.program is None:
            return

        if not (
            1 <= zone.current_step
            <= len(zone.program.transitions)
        ):
            return

        remaining_seconds = elapsed_seconds

        if not zone.initial_temperature_reached:

            remaining_seconds = (
                self._prepare_initial_temperature(
                    zone,
                    remaining_seconds,
                )
            )

            if not zone.initial_temperature_reached:
                return

        if remaining_seconds <= 0.0:
            return

        self._advance_program(
            zone,
            remaining_seconds,
        )

    # =========================================================
    # Initial temperature preparation
    # =========================================================

    def _prepare_initial_temperature(
        self,
        zone: _SimulatedZone,
        elapsed_seconds: float,
    ) -> float:
        """
        Reach the configured initial temperature.

        The program timer does not advance during preparation.

        Returns the unused simulation time after preparation.
        """

        transition = zone.program.transitions[
            zone.current_step - 1
        ]

        initial_temperature = (
            transition.start_point.temperature
        )

        zone.target_temperature = initial_temperature

        current_temperature = zone.measured_temperature

        # A temperature below ambient cannot be reached
        # using the simulated heater and passive cooling.
        if initial_temperature < AMBIENT_TEMPERATURE:

            zone.measured_temperature = (
                self._passive_temperature(
                    current_temperature,
                    elapsed_seconds,
                    zone.cooling_time_constant,
                )
            )

            return 0.0

        # Initial temperature is already available.
        if current_temperature == initial_temperature:

            zone.initial_temperature_reached = True

            return elapsed_seconds

        # Initial preparation requires heating.
        if current_temperature < initial_temperature:

            required_seconds = (
                initial_temperature - current_temperature
            ) / zone.heating_rate

            if elapsed_seconds < required_seconds:

                zone.measured_temperature = min(
                    initial_temperature,
                    current_temperature
                    + zone.heating_rate * elapsed_seconds,
                )

                return 0.0

            zone.measured_temperature = initial_temperature

            zone.initial_temperature_reached = True

            return max(
                0.0,
                elapsed_seconds - required_seconds,
            )

        # Initial preparation requires passive cooling.
        # Ambient temperature is approached asymptotically.
        cooling_threshold = initial_temperature

        if initial_temperature == AMBIENT_TEMPERATURE:

            cooling_threshold = (
                AMBIENT_TEMPERATURE
                + TEMPERATURE_TOLERANCE
            )

        if current_temperature <= cooling_threshold:

            zone.initial_temperature_reached = True

            return elapsed_seconds

        required_seconds = (
            zone.cooling_time_constant
            * (
                math.log(
                    current_temperature
                    - AMBIENT_TEMPERATURE
                )
                - math.log(
                    cooling_threshold
                    - AMBIENT_TEMPERATURE
                )
            )
        )

        if elapsed_seconds < required_seconds:

            zone.measured_temperature = (
                self._passive_temperature(
                    current_temperature,
                    elapsed_seconds,
                    zone.cooling_time_constant,
                )
            )

            return 0.0

        zone.measured_temperature = cooling_threshold

        zone.initial_temperature_reached = True

        return max(
            0.0,
            elapsed_seconds - required_seconds,
        )

    # =========================================================
    # Automatic program transitions
    # =========================================================

    def _advance_program(
        self,
        zone: _SimulatedZone,
        elapsed_seconds: float,
    ) -> None:
        """
        Advance the program across one or more transitions.

        Unused time is transferred to the next step or to
        passive cooling after natural program completion.
        """

        if zone.program is None:
            return

        remaining = elapsed_seconds

        while (
            remaining > 0.0
            and zone.mode is FactoryMode.HEATING
        ):
            transition = zone.program.transitions[
                zone.current_step - 1
            ]

            duration = (
                transition.duration_minutes * 60.0
            )

            step_remaining = max(
                0.0,
                duration - zone.elapsed_step_seconds,
            )

            active_seconds = min(
                remaining,
                step_remaining,
            )

            self._advance_program_step(
                zone,
                active_seconds,
            )

            remaining = max(
                0.0,
                remaining - active_seconds,
            )

            if active_seconds < step_remaining:
                break

            zone.elapsed_step_seconds = duration

            if zone.current_step == len(
                zone.program.transitions
            ):
                self._complete_program(zone)

            else:
                zone.current_step += 1

                zone.elapsed_step_seconds = 0.0

                zone.target_temperature = (
                    self._get_programmed_temperature(zone)
                )

        if (
            remaining > 0.0
            and zone.mode is FactoryMode.STOPPED
        ):
            self._update_stopped_zone(
                zone,
                remaining,
            )

    def _complete_program(
        self,
        zone: _SimulatedZone,
    ) -> None:
        """
        Complete the program naturally.

        Preserve the final step and elapsed step time.
        Disable heating and allow passive cooling.
        """

        zone.mode = FactoryMode.STOPPED

        zone.target_temperature = DEFAULT_TEMPERATURE

        zone.program_completed = True

    def _advance_program_step(
        self,
        zone: _SimulatedZone,
        elapsed_seconds: float,
    ) -> None:
        """Advance only the supplied portion of the current step."""

        transition = zone.program.transitions[
            zone.current_step - 1
        ]

        duration = (
            transition.duration_minutes * 60.0
        )

        zone.elapsed_step_seconds = min(
            duration,
            zone.elapsed_step_seconds + elapsed_seconds,
        )

        zone.target_temperature = (
            self._get_programmed_temperature(zone)
        )

        # Descending transitions use passive cooling only.
        if (
            transition.end_point.temperature
            < transition.start_point.temperature
        ):
            zone.measured_temperature = (
                self._passive_temperature(
                    zone.measured_temperature,
                    elapsed_seconds,
                    zone.cooling_time_constant,
                )
            )

        else:
            # Heating and maintenance follow the programmed
            # temperature using the existing thermal model.
            self._move_towards_target(
                zone,
                zone.target_temperature,
                elapsed_seconds,
            )

    @staticmethod
    def _get_programmed_temperature(
        zone: _SimulatedZone,
    ) -> float:
        """Calculate the nominal temperature of the current step."""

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
                zone.elapsed_step_seconds / duration_seconds,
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
            + (end_temperature - start_temperature)
            * progress
        )

    # =========================================================
    # Thermal model
    # =========================================================

    def _move_towards_target(
        self,
        zone: _SimulatedZone,
        target_temperature: float,
        elapsed_seconds: float,
    ) -> None:
        """
        Approach a target using bounded heating or passive cooling.

        No active cooling is simulated.
        """

        if elapsed_seconds <= 0.0:
            return

        current_temperature = zone.measured_temperature

        effective_target = max(
            AMBIENT_TEMPERATURE,
            target_temperature,
        )

        if current_temperature < effective_target:

            temperature_increase = (
                zone.heating_rate * elapsed_seconds
            )

            zone.measured_temperature = min(
                effective_target,
                current_temperature + temperature_increase,
            )

        elif current_temperature > effective_target:

            cooled_temperature = (
                self._passive_temperature(
                    current_temperature,
                    elapsed_seconds,
                    zone.cooling_time_constant,
                )
            )

            zone.measured_temperature = max(
                effective_target,
                cooled_temperature,
            )

    @staticmethod
    def _passive_temperature(
        current_temperature: float,
        elapsed_seconds: float,
        time_constant: float,
    ) -> float:
        """
        Calculate temperature using Newton's law of cooling.

        T(t) = Ta + (T0 - Ta) * exp(-t / tau)
        """

        return (
            AMBIENT_TEMPERATURE
            + (
                current_temperature
                - AMBIENT_TEMPERATURE
            )
            * math.exp(
                -elapsed_seconds / time_constant
            )
        )

    # =========================================================
    # Command confirmation
    # =========================================================

    def _confirm_zone_state(
        self,
        request: CommandRequest,
        zone: _SimulatedZone,
    ) -> CommandResult:
        """Verify the zone state using a fresh device snapshot."""

        expected_state = {
            "mode": zone.mode,
            "current_step": zone.current_step,
            "elapsed_step_seconds": zone.elapsed_step_seconds,
            "target_temperature": zone.target_temperature,
            "measured_temperature": zone.measured_temperature,
        }

        try:
            snapshot = self.read_snapshot()

        except ConnectionError:
            return self._unknown_command(
                request,
                "Operating command could not be verified",
            )

        confirmed_zone = snapshot.get_zone(zone.zone_id)

        for field_name, expected_value in expected_state.items():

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
                    f"Snapshot does not confirm {field_name}",
                )

        return self._confirmed_command(
            request,
            snapshot,
            f"Command {request.command_type.value} "
            f"confirmed for zone {zone.zone_id}",
        )

    @staticmethod
    def _confirmed_command(
        request: CommandRequest,
        snapshot: DeviceSnapshot,
        message: str,
    ) -> CommandResult:

        return CommandResult(
            request=request,
            status=CommandStatus.CONFIRMED,
            updated_at=max(
                snapshot.observed_at,
                request.requested_at,
            ),
            message=message,
            confirmation_snapshot_id=snapshot.snapshot_id,
        )

    @staticmethod
    def _reject_command(
        request: CommandRequest,
        message: str,
    ) -> CommandResult:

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

        return CommandResult(
            request=request,
            status=CommandStatus.UNKNOWN,
            updated_at=max(
                datetime.now(timezone.utc),
                request.requested_at,
            ),
            message=message,
        )

    # =========================================================
    # Validation
    # =========================================================

    def _require_connection(self) -> None:

        if self._connection_status is not ConnectionStatus.CONNECTED:

            raise ConnectionError(
                "Simulator is disconnected"
            )

    @staticmethod
    def _validate_zone_id(zone_id: int) -> None:

        if (
            type(zone_id) is not int
            or zone_id not in VALID_ZONE_IDS
        ):
            raise ValueError(
                "Zone ID must be 1, 2, or 3"
            )

    # =========================================================
    # Observation and snapshot creation
    # =========================================================

    @staticmethod
    def _valid_observation(
        value: T,
        observed_at: datetime,
    ) -> Observation[T]:

        return Observation(
            value=value,
            observed_at=observed_at,
            quality=DataQuality.VALID,
        )

    @staticmethod
    def _unavailable_observation() -> Observation:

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

        if zone.program is None:

            program_id = self._unavailable_observation()

        else:

            program_id = self._valid_observation(
                zone.program.program_id,
                observed_at,
            )

        return ZoneSnapshot(
            zone_id=zone.zone_id,

            measured_temperature=self._valid_observation(
                zone.measured_temperature,
                observed_at,
            ),

            target_temperature=self._valid_observation(
                zone.target_temperature,
                observed_at,
            ),

            current_step=self._valid_observation(
                zone.current_step,
                observed_at,
            ),

            elapsed_step_seconds=self._valid_observation(
                zone.elapsed_step_seconds,
                observed_at,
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
