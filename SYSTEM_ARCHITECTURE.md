# PECVD Automation System — System Architecture

**Document:** SYSTEM_ARCHITECTURE.md
**Version:** 1.0
**Status:** Proposed architecture baseline
**Equipment:** CY-PECVD-T01
**Requirements:** SYSTEM_REQUIREMENTS.md v2.0
**Verification:** TEST_PLAN.md v2.0
**Development branch:** feature/cross-zone-automation
**Execution mode:** Simulation-first

---

## 1. Purpose

This document defines the software architecture of the PECVD supervisory automation application.

The application extends the existing factory control system with factory program management, cross-zone automation, monitoring, command coordination, and process history.

The application shall not replace the factory temperature regulation system or independent equipment safety protections.

## 2. Architecture Drivers

The architecture is driven by the following requirements:

- Independent operation of three temperature zones.
- Factory programs containing up to 30 temperature points per zone.
- Factory program reading and editing.
- Cross-zone conditional automation.
- Heating, Hold, Stop, and step-selection commands.
- Reliable command confirmation.
- Explicit handling of unavailable and stale observations.
- Deterministic simulation.
- Preservation of existing regression tests.
- Windows desktop deployment.
- Separation of software supervision from physical equipment protection.

## 3. System Boundary

### 3.1 Application Responsibilities

The desktop application is responsible for:

- Factory program management.
- Automation profile management.
- Condition evaluation.
- Event detection.
- Command validation and coordination.
- Device monitoring.
- Session management.
- Alarm presentation.
- Process history.
- Local persistence.
- Operator interaction.

### 3.2 Factory System Responsibilities

The factory system remains responsible for:

- Temperature regulation.
- Factory program execution.
- Physical heating control.
- Factory step timing.
- Factory Heating, Hold, and Stop behavior.
- Equipment-level control functions.

Independent physical safety protections must be verified separately.

### 3.3 Excluded Responsibilities

The application shall not:

- Directly switch physical heater power.
- Replace independent equipment protection.
- Bypass factory interlocks.
- Control chamber pressure.
- Infer undocumented hardware capabilities.
- Automatically restart equipment following communication loss or application restart.

## 4. Architectural Style

The system uses a layered architecture with dependency inversion.

The main layers are:

1. Presentation.
2. Application.
3. Domain.
4. Infrastructure.

A composition root initializes concrete components and connects them through explicit interfaces.

Domain logic shall not depend on UI frameworks, communication protocols, or database implementations.

## 5. Logical Architecture

```text
Presentation Layer
        |
        v
Application Layer
        |
        v
Domain Models and Contracts
        ^
        |
Infrastructure Implementations
```

Infrastructure implementations satisfy application and domain contracts.

Runtime communication with the device occurs through the Device Interface.

The composition root selects the simulator or an approved hardware implementation.

## 6. Proposed Project Structure

```text
pecvd-automation-system/
|
|-- desktop/
|   |-- __init__.py
|   |
|   |-- core/
|   |   |-- __init__.py
|   |   |-- factory_program_models.py
|   |   |-- device_models.py
|   |   |-- command_models.py
|   |   |-- automation_models.py
|   |   |-- automation_condition_models.py
|   |   |-- automation_condition_engine.py
|   |   |-- automation_event_models.py
|   |   |-- automation_event_manager.py
|   |   |-- session_models.py
|   |   |-- program_validator.py
|   |   |-- automation_validator.py
|   |
|   |-- services/
|   |   |-- __init__.py
|   |   |-- program_manager.py
|   |   |-- command_manager.py
|   |   |-- monitoring_manager.py
|   |   |-- automation_engine.py
|   |   |-- session_manager.py
|   |   |-- alarm_manager.py
|   |
|   |-- communication/
|   |   |-- __init__.py
|   |   |-- device_interface.py
|   |   |-- factory_simulator.py
|   |   |-- hardware_adapter.py
|   |
|   |-- data/
|   |   |-- __init__.py
|   |   |-- program_repository.py
|   |   |-- automation_repository.py
|   |   |-- history_repository.py
|   |
|   |-- ui/
|   |   |-- __init__.py
|   |   |-- main_window.py
|   |   |-- dashboard.py
|   |   |-- zone_panel.py
|   |   |-- program_editor.py
|   |   |-- automation_editor.py
|   |   |-- history_view.py
|   |
|   |-- main.py
|
|-- plc/
|-- tests/
|-- SYSTEM_REQUIREMENTS.md
|-- SYSTEM_ARCHITECTURE.md
|-- TEST_PLAN.md
|-- requirements.txt
|-- .gitignore
```

This is a proposed target structure, not the current repository structure.

Existing modules and tests are omitted from this diagram for clarity and shall remain in the repository.

Files shall be introduced incrementally.

## 7. Domain Layer

### 7.1 Factory Program Models

Module: `desktop/core/factory_program_models.py`

Proposed classes:

- ProgramPoint
- FactoryProgram
- TransitionType
- ProgramTransition

ProgramPoint contains:

- Point number.
- Temperature in degrees Celsius.
- Duration to the next point in minutes.

FactoryProgram contains:

- Program identifier.
- Program name.
- Version.
- Zone identifier.
- Ordered temperature points.
- Equipment compatibility information.

ProgramTransition represents the transition between two adjacent points.

Transition classification:

- Increasing temperature: HEATING.
- Equal temperature: MAINTENANCE.
- Decreasing temperature: PASSIVE_COOLING.

A program containing N points defines N minus 1 adjacent transitions in the application model.

The factory encoding of the final point, unused points, and termination behavior remains unverified.

### 7.2 Device Models

Module: `desktop/core/device_models.py`

Proposed classes:

- FactoryMode
- ConnectionStatus
- DataQuality
- ZoneSnapshot
- DeviceSnapshot
- DeviceCapabilities

FactoryMode:

- STOPPED
- HEATING
- HOLD

Unavailable or unrecognized operating modes shall be represented explicitly without assigning a false factory state.

ConnectionStatus:

- DISCONNECTED
- CONNECTING
- CONNECTED
- DEGRADED

DataQuality:

- VALID
- STALE
- INVALID
- UNAVAILABLE

ZoneSnapshot contains:

- Zone identifier.
- Measured temperature.
- Target temperature.
- Current step number.
- Elapsed step time.
- Factory operating mode.
- Available program identification.
- Available fault indicators.
- Observation timestamps.
- Data quality information.

DeviceSnapshot contains:

- Zone snapshots.
- Pressure observation.
- Connection status.
- Snapshot identifier.
- Observation timestamp.
- Available device capabilities.

Data quality shall be represented at the observation level where fields can fail independently.

Snapshots shall be immutable, including their nested collections.

### 7.3 Command Models

Module: `desktop/core/command_models.py`

Proposed classes:

- CommandType
- CommandRequest
- CommandStatus
- CommandResult

CommandType:

- HEATING
- HOLD
- STOP
- SELECT_STEP
- WRITE_PROGRAM

Global operations are represented through explicitly scoped commands or coordinated individual commands.

START_FROM_STEP is a composite application operation, not an assumed native device command.

CommandStatus:

- REQUESTED
- VALIDATED
- SENT
- AWAITING_CONFIRMATION
- CONFIRMED
- REJECTED
- FAILED
- UNKNOWN

CommandRequest contains:

- Unique command identifier.
- Command type.
- Target zone or scope.
- Parameters.
- Request source.
- Session identifier when applicable.
- Creation timestamp.

CommandResult contains:

- Command identifier.
- Outcome.
- Available confirmation evidence.
- Error information.
- Completion timestamp.
- Individual zone results when applicable.

### 7.4 Automation Models

Module: `desktop/core/automation_models.py`

Proposed classes:

- AutomationProfile
- AutomationRule
- AutomationAction
- ActionType
- ExecutionPolicy

AutomationProfile contains:

- Profile identifier.
- Name.
- Version.
- Participating zones.
- Referenced factory program versions.
- Initial actions.
- Automation rules.

AutomationRule contains:

- Rule identifier.
- Name.
- Enabled state.
- Condition expression.
- Ordered actions.
- Execution policy.

The default execution policy is once per session.

### 7.5 Condition Models

Module: `desktop/core/automation_condition_models.py`

Proposed classes:

- AutomationCondition
- AutomationConditionGroup
- AutomationConditionType
- ConditionOperator
- ConditionResult
- EvaluationContext

Supported condition categories:

- Temperature at or above a threshold.
- Temperature at or below a threshold.
- Step started.
- Verified step completed.
- Verified program completed.
- Factory operating mode.
- Elapsed time.
- Manual confirmation.
- Nested AND and OR groups.

EvaluationContext provides:

- Current device observations.
- Current session information.
- Session-scoped events.
- Explicit elapsed-time sources.
- Manual confirmations.

Elapsed-time conditions shall identify the relevant time source.

ConditionResult:

- TRUE
- FALSE
- UNKNOWN

### 7.6 Event Models

Module: `desktop/core/automation_event_models.py`

Proposed classes:

- AutomationEvent
- EventType

Event categories include:

- STEP_STARTED
- STEP_COMPLETED
- PROGRAM_COMPLETED
- TEMPERATURE_CROSSED_ABOVE
- TEMPERATURE_CROSSED_BELOW
- MODE_CHANGED
- CONNECTION_LOST
- CONNECTION_RESTORED
- FAULT_DETECTED
- COMMAND_CONFIRMED

Events contain:

- Event identifier.
- Event type.
- Source.
- Zone identifier when applicable.
- Session identifier when applicable.
- Observation timestamp.
- Supporting evidence.

Events shall not represent unverified transitions as successful completion.

### 7.7 Session Models

Module: `desktop/core/session_models.py`

Proposed classes:

- SessionStatus
- ProcessSession
- RuleExecutionState

SessionStatus:

- IDLE
- ARMED
- RUNNING
- SUSPENDED
- COMPLETED
- ABORTED
- FAULT

Factory operating modes and application session states are separate concepts.

A session retains immutable versions of its active automation profile and expected factory programs.

## 8. Device Interface

Module: `desktop/communication/device_interface.py`

The Device Interface defines a protocol-independent contract.

Proposed interface operations:

```text
connect()
disconnect()
get_capabilities()
read_snapshot()
read_program(zone_id)
execute_command(command_request)
```

Program-write operations are represented through validated command requests.

The final Python signatures and return types shall be defined during implementation.

The interface shall distinguish:

- Unsupported operations.
- Communication failures.
- Invalid responses.
- Explicit device rejection.
- Unknown command outcomes.
- Verified confirmation.

The interface shall not expose raw hardware registers to the UI or automation engine.

## 9. Factory Device Simulator

Module: `desktop/communication/factory_simulator.py`

Proposed class: FactoryDeviceSimulator.

The simulator implements the Device Interface contract.

Responsibilities:

- Maintain independent factory programs for three zones.
- Maintain simulated factory operating modes.
- Track current step and elapsed step time.
- Simulate initial temperature waiting.
- Simulate increasing-temperature transitions.
- Simulate temperature maintenance.
- Simulate passive cooling.
- Implement Heating, Hold, Stop, and step selection.
- Provide deterministic time advancement.
- Provide simulated pressure observations.
- Support communication failure injection.
- Support command rejection and uncertain outcomes.
- Expose explicit simulation capabilities.

### 9.1 Thermal Model

The existing TemperatureSimulator may be reused as an internal thermal model after compatibility testing.

The existing TemperatureController and TemperatureSystem remain simulation-only components.

The thermal model shall not be presented as a verified physical model of CY-PECVD-T01.

### 9.2 Unverified Factory Behavior

Simulation policies shall be explicitly documented for:

- Program termination.
- Unused temperature points.
- Zero-duration transitions.
- Initial temperature tolerance.
- Target-not-reached behavior.
- Passive cooling completion.
- Online program editing.
- Step changes during operation.
- Power interruption and recovery.

Simulation policies do not establish physical controller behavior.

## 10. Hardware Adapter

Module: `desktop/communication/hardware_adapter.py`

The future Hardware Adapter shall implement the same Device Interface contract.

Responsibilities:

- Establish approved device communication.
- Decode verified controller data.
- Encode approved factory commands.
- Report communication status.
- Report supported capabilities.
- Provide command confirmation evidence.
- Reject unsupported operations.

The implementation remains blocked until the controller, protocol, register mapping, command semantics, and safety requirements are verified.

No protocol is assumed at this stage.

## 11. Application Services

### 11.1 Program Manager

Module: `desktop/services/program_manager.py`

Responsibilities:

- Create and edit local factory programs.
- Validate program models.
- Manage program versions.
- Read supported factory programs.
- Prepare validated write requests.
- Preserve original programs before device writes.
- Verify written values.
- Track uncertain program states.

Device writes shall pass through Command Manager.

### 11.2 Command Manager

Module: `desktop/services/command_manager.py`

Responsibilities:

- Accept command requests.
- Validate command parameters.
- Check session and device state.
- Check supported capabilities.
- Detect conflicting commands.
- Prioritize Stop.
- Serialize state-changing operations.
- Submit commands through Device Interface.
- Confirm command outcomes.
- Track partial and uncertain results.
- Prevent unauthorized automatic restart.

All state-changing device operations shall pass through this service.

### 11.3 Monitoring Manager

Module: `desktop/services/monitoring_manager.py`

Responsibilities:

- Read device snapshots.
- Validate observation data.
- Track observation freshness.
- Detect communication failures.
- Publish immutable snapshots.
- Provide observations to automation and UI.
- Record relevant monitoring history.

The monitoring service shall not generate direct heater commands.

### 11.4 Automation Engine

Module: `desktop/services/automation_engine.py`

Responsibilities:

- Evaluate enabled rules.
- Use session-scoped events.
- Identify eligible actions.
- Prevent duplicate rule execution.
- Detect conflicting actions.
- Respect manual Stop inhibition.
- Submit eligible commands to Command Manager.
- Track rule execution outcomes.

The Automation Engine shall not execute factory temperature transitions.

### 11.5 Session Manager

Module: `desktop/services/session_manager.py`

Responsibilities:

- Create automation sessions.
- Validate readiness.
- Arm automation explicitly.
- Maintain immutable active configuration.
- Track session state.
- Suspend automation after communication loss.
- Manage explicit recovery and rearming.
- Record session outcomes.

### 11.6 Alarm Manager

Module: `desktop/services/alarm_manager.py`

Responsibilities:

- Receive application and available device faults.
- Classify alarms.
- Track active alarms.
- Record acknowledgements.
- Notify application services and UI.

Alarm acknowledgement shall not automatically restart equipment.

## 12. Condition Evaluation

Module: `desktop/core/automation_condition_engine.py`

Proposed class: AutomationConditionEngine.

Proposed evaluation operation:

```text
evaluate(condition, context) -> ConditionResult
```

The engine shall be independent of device communication and command execution.

### 12.1 Three-Valued Logic

TRUE represents a satisfied condition supported by valid evidence.

FALSE represents an unsatisfied condition supported by valid evidence.

UNKNOWN represents insufficient, invalid, unavailable, or stale evidence.

AND semantics:

- FALSE if any operand is FALSE.
- TRUE if all operands are TRUE.
- UNKNOWN otherwise.

OR semantics:

- TRUE if any operand is TRUE.
- FALSE if all operands are FALSE.
- UNKNOWN otherwise.

Only TRUE may produce an eligible automation action.

Command Manager must independently verify all required command and safety preconditions, regardless of the condition result.

### 12.2 Condition Validation

Empty groups and malformed expressions shall be rejected.

Condition references shall be validated against the configured programs, zones, capabilities, and session context.

## 13. Event Management

Module: `desktop/core/automation_event_manager.py`

Proposed class: AutomationEventManager.

Responsibilities:

- Compare valid consecutive observations.
- Detect supported transitions.
- Record session-scoped events.
- Retain relevant events during a session.
- Prevent duplicate event generation.
- Reject stale or invalid observations as event evidence.
- Identify ambiguous or missed transitions.

An initial snapshot shall establish an observation baseline rather than fabricate a new step-start event.

Manual step selection, Stop, and power reset shall not be interpreted as successful step or program completion.

After communication loss, event detection shall establish a new valid observation baseline.

Missed events shall not be reconstructed without reliable evidence.

## 14. Automation Execution Flow

```text
Read Device Snapshot
        |
        v
Validate Observation Quality
        |
        v
Update Event Manager
        |
        v
Build Evaluation Context
        |
        v
Evaluate Enabled Rules
        |
        v
Collect Eligible Actions
        |
        v
Detect Conflicts and Duplicates
        |
        v
Submit Command Requests
        |
        v
Confirm and Record Outcomes
```

All eligible rules in an evaluation cycle should use a consistent observation context.

Command preconditions shall be checked again before transmission.

New automatic actions shall not be generated from uncertain required observations.

## 15. Command Execution Flow

```text
REQUESTED
    |
    v
Validation and Authorization
    |
    +-- Rejected --> REJECTED
    |
    v
VALIDATED
    |
    v
Device Submission
    |
    +-- Definite failure --> FAILED
    |
    v
SENT
    |
    v
AWAITING_CONFIRMATION
    |
    +-- Verified success --> CONFIRMED
    |
    +-- Explicit rejection --> REJECTED
    |
    +-- Definite failure --> FAILED
    |
    +-- Insufficient evidence --> UNKNOWN
```

Transmission success is not equivalent to execution confirmation.

Unknown outcomes shall require reconciliation.

State-changing commands shall not be blindly retried.

### 15.1 Start From Step

START_FROM_STEP is a composite operation:

1. Validate the target zone and requested step.
2. Validate the permitted factory state.
3. Submit the step-selection command.
4. Verify the selected step.
5. Recheck the current device state and authorization.
6. Submit Heating only if all checks succeed.
7. Record the outcome.

If selection fails or remains uncertain, Heating shall not be submitted.

### 15.2 Global Commands

Global commands shall provide individual zone outcomes.

Partial success shall not be reported as complete success.

## 16. State Management

### 16.1 Factory Zone State

```text
STOPPED -- Heating --> HEATING

HEATING -- Hold --> HOLD

HOLD -- Heating --> HEATING

HEATING -- Stop --> STOPPED

HOLD -- Stop --> STOPPED
```

This diagram represents confirmed operator-command relationships.

Additional transitions, including natural completion and fault behavior, require verification.

HEATING represents factory program execution mode, not confirmed heater energization.

### 16.2 Automation Session State

```text
IDLE --> ARMED --> RUNNING

ARMED --> ABORTED

RUNNING --> SUSPENDED
RUNNING --> COMPLETED
RUNNING --> ABORTED
RUNNING --> FAULT

SUSPENDED --> ARMED
SUSPENDED --> ABORTED
SUSPENDED --> FAULT

FAULT --> ABORTED
```

Recovery from SUSPENDED requires reconciliation and explicit authorization.

Terminal sessions shall not automatically restart.

A new session shall be created through an explicit operator action.

The complete transition table shall be implemented and verified through dedicated tests.

## 17. Concurrency Model

The initial application shall use a serialized device-operation model.

Device communication shall not block the UI thread.

Proposed responsibilities:

- UI thread: rendering and operator interaction.
- Background execution context: device communication and application processing.
- Serialized command processing: state-changing device operations.

Immutable snapshots shall be transferred between execution contexts.

Automation evaluation shall use a consistent observation context.

Command arbitration shall prevent concurrent conflicting device writes.

Stop requests shall take priority over queued incompatible requests.

An already transmitted command cannot be assumed cancelled.

The exact Qt threading and scheduling implementation shall be finalized during application integration.

## 18. Persistence Architecture

### 18.1 Program Repository

Module: `desktop/data/program_repository.py`

Responsibilities:

- Store versioned factory programs.
- Load and validate stored programs.
- Preserve previous versions.
- Support atomic local writes.

### 18.2 Automation Repository

Module: `desktop/data/automation_repository.py`

Responsibilities:

- Store versioned automation profiles.
- Validate loaded profiles.
- Preserve immutable active session configurations.

### 18.3 History Repository

Module: `desktop/data/history_repository.py`

Responsibilities:

- Store session records.
- Store measurements.
- Store event records.
- Store command outcomes.
- Store alarms and acknowledgements.
- Preserve program and profile version references.

### 18.4 Storage Technology

Versioned JSON is proposed for local program and profile storage.

SQLite with SQLAlchemy is a candidate for structured process history.

Final storage selection shall follow persistence requirements and testing.

## 19. Presentation Architecture

PySide6 is the proposed desktop UI framework.

PyQtGraph is the proposed real-time plotting library.

The UI shall communicate with application services rather than hardware implementations.

### 19.1 Dashboard

Displays:

- Three independent zone panels.
- Measured and target temperatures.
- Current step.
- Elapsed step time.
- Factory operating mode.
- Pressure.
- Connection status.
- Data quality.
- Session status.
- Active alarms.

### 19.2 Program Editor

Supports:

- Up to 30 temperature points.
- Temperature and duration editing.
- Planned temperature curves.
- Program validation.
- Local program versions.
- Supported factory program reading and writing.

### 19.3 Automation Editor

Supports:

- Source zone selection.
- Condition configuration.
- AND and OR groups.
- Target zone selection.
- Factory-level actions.
- Rule validation.
- Profile versioning.

### 19.4 History View

Displays:

- Previous sessions.
- Temperature measurements.
- Step transitions.
- Automation events.
- Command outcomes.
- Alarms.

## 20. Safety and Reliability Boundaries

The application shall:

- Block unapproved hardware initialization.
- Block unsupported commands.
- Block ordinary state-changing commands when required observations are stale or unavailable.
- Suspend new automatic actions after communication loss.
- Prevent automatic restart following Stop.
- Prevent automatic restart following application restart.
- Require reconciliation of uncertain program writes.
- Require explicit recovery authorization.
- Distinguish requested actions from confirmed device states.

Communication loss does not establish that the factory system has stopped.

The application is not an independent emergency-stop or equipment protection system.

## 21. Legacy Migration Strategy

The existing implementation shall remain available.

Legacy modules include:

- recipe_models.py
- recipe_validator.py
- recipe_execution_engine.py
- sequence_engine.py
- zone_recipe.py
- condition_engine.py
- event_manager.py
- temperature_controller.py
- temperature_system.py
- simulator.py

Existing modules shall not be removed or substantially modified without dedicated migration tests.

The new factory program model shall remain separate from the legacy RecipeStep model.

The new automation condition and event engines shall remain separate from their legacy implementations initially.

The existing thermal simulator may be reused after compatibility testing.

The existing 84-test baseline shall remain part of the regression suite.

## 22. Architecture Decision Records

| ID | Decision |
|---|---|
| ADR-001 | Supervisory automation instead of direct heater control |
| ADR-002 | Preserve existing implementation during migration |
| ADR-003 | Layered architecture with dependency inversion |
| ADR-004 | Immutable device snapshots |
| ADR-005 | Explicit evaluation context |
| ADR-006 | Three-valued condition evaluation |
| ADR-007 | Session-scoped event management |
| ADR-008 | Centralized command management |
| ADR-009 | Simulation-first development |
| ADR-010 | Explicit hardware integration approval gate |
| ADR-011 | Serialized device operations |
| ADR-012 | Separate factory and application states |
| ADR-013 | Versioned program and profile configurations |
| ADR-014 | No automatic restart after uncertain equipment state |

These decisions form the proposed architecture baseline.

Changes shall be documented and reviewed.

## 23. Implementation Roadmap

### Phase 1 — Domain Models

- Factory program models.
- Device models.
- Command models.
- Automation models.
- Session models.

### Phase 2 — Device Interface

- Abstract communication contract.
- Capability representation.
- Contract tests.

### Phase 3 — Factory Device Simulator

- Independent zone execution.
- Factory program transitions.
- Factory command semantics.
- Deterministic simulation.
- Failure injection.

### Phase 4 — Command and Program Management

- Command validation.
- Command confirmation.
- Program management.
- Write verification.
- Unknown outcome handling.

### Phase 5 — Condition and Event Processing

- Evaluation context.
- Three-valued condition logic.
- Session-scoped events.
- Observation quality handling.

### Phase 6 — Cross-Zone Automation

- Automation rule evaluation.
- Action scheduling.
- Duplicate prevention.
- Conflict detection.
- Session lifecycle.

### Phase 7 — Persistence and Monitoring

- Program repository.
- Automation repository.
- History repository.
- Monitoring services.
- Alarm management.

### Phase 8 — Reliability and Integration

- Communication failure handling.
- Recovery behavior.
- Integration tests.
- End-to-end simulation tests.

### Phase 9 — Desktop UI

- Dashboard.
- Program Editor.
- Automation Editor.
- Manual controls.
- Monitoring and history.

### Phase 10 — Hardware Integration

Blocked until the hardware readiness gate is approved.

### Phase 11 — Windows Deployment

- Dependency verification.
- Packaging.
- Installation testing.
- Operator documentation.
- Approved acceptance testing.

## 24. Architecture Verification

Architecture verification shall include:

- Dependency direction review.
- Domain model unit tests.
- Device Interface contract tests.
- Deterministic simulator tests.
- Command lifecycle tests.
- State transition tests.
- Cross-zone integration tests.
- Communication failure tests.
- Persistence tests.
- UI responsiveness tests.
- Legacy regression tests.

Verification shall follow TEST_PLAN.md.

## 25. Open Architecture Questions

The following remain subject to verification or later design decisions:

- Actual controller and HMI configuration.
- Communication protocol.
- Register mapping.
- External command capabilities.
- Factory program termination encoding.
- Physical operating limits.
- Independent safety protections.
- Communication-loss behavior.
- Physical command confirmation semantics.
- Exact polling intervals and freshness thresholds.
- Supported Windows versions.
- Final persistence technology.
- Deployment packaging strategy.

Unknown hardware behavior shall not be silently replaced with simulation assumptions.

## 26. Architecture Acceptance Criteria

The architecture is ready for incremental simulation implementation when:

- Component responsibilities are defined.
- Domain and infrastructure dependencies are separated.
- Device communication is abstracted.
- Command execution is centralized.
- Legacy implementation is preserved.
- Unverified hardware behavior is explicitly identified.
- Hardware operation remains disabled.
- Requirements and test plan are aligned with the architecture.

Architecture acceptance does not authorize physical equipment operation.

---

**End of document**