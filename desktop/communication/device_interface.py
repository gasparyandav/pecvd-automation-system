
"""Protocol-independent interface for PECVD devices."""

from __future__ import annotations

from abc import ABC, abstractmethod

from desktop.core.factory_program_models import (
    FactoryProgram,
)

from desktop.core.device_models import (
    DeviceCapabilities,
    DeviceSnapshot,
)

from desktop.core.command_models import (
    CommandRequest,
    CommandResult,
)


class DeviceInterface(ABC):
    """Common interface for PECVD device implementations.

    Implementations may represent a simulated device
    or a physical device accessed through a supported
    communication interface.

    The interface does not depend on any specific
    communication protocol.
    """

    @abstractmethod
    def connect(self) -> None:
        """Establish communication with the device.

        Connecting must not automatically start heating
        or resume a previously interrupted process.

        Raise ConnectionError if communication cannot
        be established.
        """

        raise NotImplementedError

    @abstractmethod
    def disconnect(self) -> None:
        """Close communication with the device.

        Disconnecting does not guarantee that the
        physical equipment has stopped operating.

        This operation must not be treated as an
        emergency stop.
        """

        raise NotImplementedError

    @abstractmethod
    def get_capabilities(self) -> DeviceCapabilities:
        """Return the supported device capabilities.

        Unsupported or unverified capabilities must
        not be advertised as available.
        """

        raise NotImplementedError

    @abstractmethod
    def read_snapshot(self) -> DeviceSnapshot:
        """Read the current device state.

        Return observations for all three zones,
        pressure, connection status, and capabilities.

        Missing, invalid, or stale measurements must
        not be represented as valid current data.

        Raise ConnectionError if a snapshot cannot
        be obtained because communication is unavailable.
        """

        raise NotImplementedError

    @abstractmethod
    def read_program(
        self,
        zone_id: int,
    ) -> FactoryProgram:
        """Read the configured program of a zone.

        This operation must not modify the program
        or change the operating state of the zone.

        Raise ValueError for an invalid zone ID.
        Raise ConnectionError if communication fails.
        Raise NotImplementedError if program reading
        is not supported by the device.
        """

        raise NotImplementedError

    @abstractmethod
    def execute_command(
        self,
        request: CommandRequest,
    ) -> CommandResult:
        """Process a device command request.

        Unsupported commands must be rejected.

        A command must not be reported as confirmed
        without the required confirmation evidence.

        If a command may have been applied but its
        outcome cannot be verified, its status must
        remain unknown until reconciliation.

        Commands with unknown outcomes must not
        be automatically retried.
        """

        raise NotImplementedError
