# PECVD Automation System — System Requirements

**Document:** SYSTEM_REQUIREMENTS.md
**Version:** 2.0
**Status:** Draft requirements baseline
**Equipment:** CY-PECVD-T01
**Implementation:** Simulation-first
**Hardware integration:** Not yet approved

---

## 1. Purpose and Scope

The PECVD Automation System is a supervisory desktop application for a three-zone PECVD device.

The application shall extend the existing factory control system by providing:

- Factory temperature program editing.
- Cross-zone automation.
- Individual and global zone commands.
- Real-time monitoring.
- Conditional and event-driven actions.
- Program and automation profile management.
- Process history and diagnostics.

The application shall not replace the factory temperature regulation system or directly control heater power.

## 2. Equipment Specification

| Parameter | Value |
|---|---|
| Manufacturer | Zhengzhou CY Scientific Instrument Co., Ltd. |
| Model | CY-PECVD-T01 |
| Factory number | CY-810-20230324A |
| Production date | 2023-06-10 |
| Rated maximum working temperature | 1100°C |
| Rated power | 6.5 kW |
| Power supply | AC 220V, 50Hz |
| Thermal zones | 3 |
| Temperature points per zone | 30 |
| Observed tested heating rate | 50°C/min |
| Controller model | TBD |
| Communication protocol | TBD |
| Register map | TBD |

The observed heating rate is not a verified equipment safety limit.

The rated maximum working temperature does not establish a safe operating temperature for every process, material, or zone.

## 3. Terminology

| Term | Definition |
|---|---|
| Zone | An independently operated thermal zone |
| Factory Program | The temperature and time configuration executed by the factory controller |
| Program Point | A configured temperature and its associated outgoing duration |
| Factory Step | A transition between consecutive temperature points |
| Automation Profile | A collection of cross-zone automation rules |
| Condition | A Boolean expression evaluated using valid process data |
| Event | An observed process occurrence |
| Action | A requested factory-level operation |
| PV | Process value or measured temperature |
| SV | Set value or target temperature |
| HOLD | Factory mode that maintains temperature and pauses step timing |
| STOP | Factory command that stops and resets zone execution |
| TBD | To Be Determined |

## 4. Confirmed Factory Behavior

### 4.1 Independent Zone Operation

- FAC-001: The equipment has three thermal zones.
- FAC-002: Each zone has its own factory temperature program.
- FAC-003: All three zones can operate simultaneously.
- FAC-004: Stopping one zone does not stop the other zones.
- FAC-005: According to reported operation, a technical fault in one zone does not automatically stop the other zones.
- FAC-006: The main factory screen provides global Heating, Hold, and Stop commands.

FAC-005 describes reported factory behavior, not an approved system-wide safety policy.

### 4.2 Temperature Programs

- FAC-007: Each zone provides 30 temperature points.
- FAC-008: Time1 defines the planned duration from Temperature1 to Temperature2.
- FAC-009: The transition from Temperature1 to Temperature2 is Step 1.
- FAC-010: Equal consecutive temperatures represent a temperature-maintenance interval.
- FAC-011: A descending temperature transition disables heating and permits natural cooling.
- FAC-012: At initial program startup, step timing begins after the configured initial temperature is reached.
- FAC-013: The factory interface permits temperature and time editing during operation.
- FAC-014: The operator normally configures the final part of the program to disable heating and allow cooling.

The exact program termination mechanism, unused point representation, zero-duration behavior, and cooling transition completion criteria remain TBD.

### 4.3 Heating

- FAC-015: Heating starts or resumes factory program execution.
- FAC-016: Following Stop, Heating starts from the first step unless another starting step has been explicitly selected.
- FAC-017: Following Hold, Heating resumes the interrupted step.

### 4.4 Hold

- FAC-018: Hold maintains the temperature measured when the Hold command is applied.
- FAC-019: Hold pauses the current step timer.
- FAC-020: Resuming with Heating continues the interrupted step and its remaining time.
- FAC-021: The factory interface permits step selection while in Hold mode.

### 4.5 Stop

- FAC-022: Stop terminates the current zone execution.
- FAC-023: Stop resets execution progress and step timing.
- FAC-024: The next ordinary Heating command starts from the first step.

Stop must not be interpreted as successful program completion.

### 4.6 Step Selection

- FAC-025: The factory interface displays the current step.
- FAC-026: The operator can select a starting step before Heating.
- FAC-027: The factory interface permits step changes during Heating and Hold.
- FAC-028: Changing the step resets its elapsed time.

External step-selection capability and exact transition behavior must be verified before hardware use.

### 4.7 Power Recovery

- FAC-029: Execution progress resets following a power interruption, according to reported behavior.

Automatic restart behavior and program data retention require further verification.

## 5. System Architecture

The application shall use separated presentation, application, domain, and infrastructure layers.

### 5.1 Presentation Layer

- Dashboard.
- Factory Program Editor.
- Automation Rule Editor.
- Manual Control Panel.
- Process Monitoring.
- Alarm and History views.

### 5.2 Application Layer

- Factory Program Manager.
- Automation Engine.
- Command Manager.
- Monitoring Manager.
- Alarm Manager.
- Process Session Manager.

### 5.3 Domain Layer

- Factory program models.
- Automation profile models.
- Condition models.
- Event models.
- Command models.
- State models.
- Validation rules.

### 5.4 Infrastructure Layer

- Device Interface.
- Factory Device Simulator.
- Future Hardware Adapter.
- Program and profile repositories.
- Logging and persistence.

### 5.5 Architecture Boundaries

- SYS-001: Factory temperature regulation shall remain independent of the desktop application.
- SYS-002: All device commands shall pass through the Command Manager and Device Interface.
- SYS-003: The Automation Engine shall not directly access hardware registers.
- SYS-004: The UI shall not directly communicate with hardware.
- SYS-005: Simulator and hardware implementations shall expose compatible device interfaces.
- SYS-006: Pressure shall remain read-only.
- SYS-007: The existing simulation implementation shall be preserved as a regression baseline during migration.

## 6. Device Interface

### 6.1 Read Operations

The interface shall support the following logical operations:

- DEV-001: Read measured temperature for each zone.
- DEV-002: Read target temperature for each zone.
- DEV-003: Read the current factory step.
- DEV-004: Read elapsed step time.
- DEV-005: Read factory operating mode.
- DEV-006: Read factory temperature programs.
- DEV-007: Read pressure.
- DEV-008: Read available alarm and fault indicators.
- DEV-009: Report connection status and data quality.

### 6.2 Write Operations

- DEV-010: Request Heating for a selected zone.
- DEV-011: Request Hold for a selected zone.
- DEV-012: Request Stop for a selected zone.
- DEV-013: Request selection of a factory step.
- DEV-014: Write a validated factory program.
- DEV-015: Request global Heating, Hold, and Stop.

These are required application capabilities, not confirmed hardware communication operations.

Unsupported operations shall be explicitly reported and shall not be silently emulated in hardware mode.

## 7. Factory Program Management

### 7.1 Program Model

A Factory Program shall contain:

- Program identifier.
- Program name.
- Version.
- Zone identifier.
- Ordered temperature points.
- Equipment compatibility information.

Each Program Point shall contain:

- Point number.
- Temperature in degrees Celsius.
- Duration to the next point in minutes.

The final point representation shall remain configurable until the factory termination mechanism is verified.

### 7.2 Transition Classification

For two consecutive points:

- Increasing temperature represents a heating transition.
- Equal temperatures represent a maintenance interval.
- Decreasing temperature represents a passive cooling transition.

The nominal heating rate may be calculated as:

`(next_temperature - current_temperature) / duration_minutes`

This calculation describes the programmed transition, not guaranteed physical behavior.

Passive cooling shall not be represented as a guaranteed linear temperature ramp.

### 7.3 Program Requirements

- PRG-001: The editor shall support up to 30 temperature points per zone.
- PRG-002: Programs shall be editable and stored locally.
- PRG-003: Programs shall be readable from compatible factory controllers.
- PRG-004: Validated programs shall be writable to compatible factory controllers.
- PRG-005: Program changes shall be versioned.
- PRG-006: The editor shall display a planned temperature curve.
- PRG-007: Planned and measured temperature curves shall be distinguishable.
- PRG-008: Saving a local program shall not start equipment.
- PRG-009: Writing a factory program shall not implicitly start Heating.
- PRG-010: The initial hardware release shall prohibit program writes to an operating zone.
- PRG-011: Existing factory program data shall be backed up before modification.
- PRG-012: Written values shall be read back and verified.
- PRG-013: Failed, partial, or uncertain writes shall block application-issued starts until reconciled.
- PRG-014: Program values shall be validated against verified equipment and process limits.

Online editing may be introduced in a later release after its behavior and safety implications are verified.

## 8. Cross-Zone Automation

### 8.1 Automation Profile

An Automation Profile shall contain:

- Profile identifier.
- Name.
- Version.
- Associated factory program versions.
- Participating zones.
- Initial actions.
- Automation rules.

Each Automation Rule shall contain:

- Rule identifier.
- Name.
- Enabled state.
- Trigger or condition.
- One or more actions.
- Execution policy.

### 8.2 Supported Conditions

- CON-001: Measured temperature at or above a threshold.
- CON-002: Measured temperature at or below a threshold.
- CON-003: Factory step started.
- CON-004: Factory step completed.
- CON-005: Factory program completed.
- CON-006: Factory operating mode.
- CON-007: Elapsed time.
- CON-008: Manual operator confirmation.
- CON-009: Compound AND conditions.
- CON-010: Compound OR conditions.

Step completion and program completion conditions shall remain unavailable in hardware mode until reliable detection is verified.

### 8.3 Supported Actions

- Heating.
- Hold.
- Stop.
- Select Step.
- Start From Step.

Start From Step is a compound operation requiring confirmed step selection before Heating is requested.

The initial hardware release shall restrict Start From Step to verified permitted states.

### 8.4 Automation Requirements

- AUT-001: Rules shall support dependencies between different zones.
- AUT-002: Multiple zones shall be monitored concurrently.
- AUT-003: Multiple independent rules shall be supported.
- AUT-004: Rules shall execute once per automation session by default.
- AUT-005: Rules shall not repeatedly issue commands while a condition remains true.
- AUT-006: Conflicting actions shall be detected and blocked.
- AUT-007: Automation shall require explicit operator arming.
- AUT-008: Manual Stop shall inhibit automatic restart of the affected zone until explicitly authorized.
- AUT-009: Automation shall not automatically restart following reconnection or application restart.
- AUT-010: Each action shall have an independently tracked result.
- AUT-011: Active automation profiles shall use an immutable versioned snapshot.
- AUT-012: Unsupported or unobservable conditions shall prevent affected profiles from being armed.

### 8.5 Illustrative Rule

IF Zone 1 starts Step 4

THEN request Heating for Zone 3.

This example illustrates cross-zone coordination and is not an approved physical process recipe.

## 9. Conditions and Events

- EVT-001: Level conditions and edge-triggered events shall be distinguished.
- EVT-002: Events shall include timestamps and source zone identifiers.
- EVT-003: Events shall be associated with an automation session.
- EVT-004: Stale or invalid measurements shall not trigger actions.
- EVT-005: Initial connection snapshots shall not be interpreted as new step-start events.
- EVT-006: Manual step changes shall not be interpreted as successful step completion.
- EVT-007: Stop and power-reset events shall not be interpreted as successful program completion.
- EVT-008: Previously recorded events may be retained within the current session for dependent rules.
- EVT-009: Events from previous sessions shall not trigger a new session.
- EVT-010: Missed or ambiguous transitions shall be reported rather than reconstructed without evidence.

## 10. State Management

### 10.1 Factory Zone Modes

The confirmed factory operating modes are:

| Mode | Meaning |
|---|---|
| STOPPED | Factory execution stopped |
| HEATING | Factory program executing |
| HOLD | Temperature maintained and step timing paused |

HEATING describes factory program execution and does not prove that heater power is currently energized.

### 10.2 Connection States

- DISCONNECTED
- CONNECTING
- CONNECTED
- DEGRADED

### 10.3 Automation Session States

- IDLE
- ARMED
- RUNNING
- SUSPENDED
- COMPLETED
- ABORTED
- FAULT

Factory operating mode, connection state, and automation session state shall be maintained independently.

An automation session shall not be marked COMPLETED solely because every zone reports STOPPED.

## 11. Command Management

- CMD-001: Every command shall have a unique identifier.
- CMD-002: Commands shall be validated before transmission.
- CMD-003: Command requests shall be logged.
- CMD-004: Command results shall distinguish confirmed, rejected, failed, and unknown outcomes.
- CMD-005: Sending a command shall not be treated as successful execution.
- CMD-006: Device state shall be checked to confirm execution where supported.
- CMD-007: Unknown outcomes shall require reconciliation.
- CMD-008: State-changing commands shall not be blindly retried.
- CMD-009: Stop requests shall take priority over conflicting automation requests.
- CMD-010: Multi-zone commands shall track the result for each zone.
- CMD-011: Partial command success shall be visible to the operator.
- CMD-012: New commands shall be blocked when required device data is stale or unavailable, except separately verified protective command paths.

The application shall not claim that an emergency or protective action succeeded without confirmation.

## 12. Validation

- VAL-001: Zone identifiers shall be restricted to Zones 1, 2, and 3.
- VAL-002: Temperature values shall be finite.
- VAL-003: Temperatures shall respect verified equipment and process limits.
- VAL-004: Program point numbers shall be valid and unique.
- VAL-005: Duration values shall comply with verified factory semantics.
- VAL-006: All referenced zones and steps shall exist.
- VAL-007: Condition structures shall be valid.
- VAL-008: Rule identifiers shall be unique within a profile.
- VAL-009: Detectable circular dependencies shall be rejected or reported.
- VAL-010: Conflicting actions shall be identified.
- VAL-011: Unsupported factory operations shall be rejected.
- VAL-012: Validation errors shall identify the affected field or rule.

Static dependency validation shall not be presented as proof that every possible automation session will complete.

## 13. Monitoring and Logging

### 13.1 Zone Monitoring

Each zone shall display:

- Measured temperature.
- Target temperature.
- Current factory step.
- Elapsed step time.
- Factory operating mode.
- Program identity where available.
- Available fault indicators.
- Data quality and update timestamp.

### 13.2 Global Monitoring

The application shall display:

- Pressure in pascals.
- Device connection status.
- Automation session status.
- Active automation profile.
- Pending and completed actions.
- Active alarms.

### 13.3 History

The application shall record:

- Temperature measurements.
- Pressure measurements.
- Factory mode changes.
- Step transitions.
- Automation rule evaluations and executions.
- Manual commands.
- Command outcomes.
- Program changes.
- Communication interruptions.
- Fault and recovery events.

Missing measurements shall not be replaced with fabricated values.

## 14. Safety and Equipment Boundaries

- SAFE-001: The application shall not directly switch heater power.
- SAFE-002: Factory regulation and independent hardware safety protections shall remain responsible for physical equipment protection.
- SAFE-003: The application shall not bypass factory interlocks.
- SAFE-004: Communication loss shall suspend new automation actions.
- SAFE-005: Communication loss shall be clearly reported.
- SAFE-006: Reconnection shall require state reconciliation before automation can be rearmed.
- SAFE-007: Application restart shall not automatically issue Heating.
- SAFE-008: Uncertain equipment state shall block application-issued starts.
- SAFE-009: Fault acknowledgement shall not automatically restart equipment.
- SAFE-010: Simulation mode and hardware mode shall be clearly distinguishable.
- SAFE-011: Hardware mode shall remain disabled until integration approval.
- SAFE-012: Actual equipment limits and protective behavior shall be verified before physical operation.
- SAFE-013: The desktop application shall not be treated as an emergency-stop or independent safety system.

Communication loss does not guarantee that the factory controller has stopped heating.

Actual safe behavior shall be established through equipment documentation and qualified engineering review.

## 15. Persistence

- DATA-001: Factory programs shall use a versioned storage format.
- DATA-002: Automation profiles shall use a versioned storage format.
- DATA-003: Stored data shall include a schema version.
- DATA-004: Local file writes shall be atomic.
- DATA-005: Loaded data shall be validated before use.
- DATA-006: Editing a saved profile shall not silently modify an active automation session.
- DATA-007: Process history shall identify the program and profile versions used.
- DATA-008: Invalid or incompatible stored data shall be reported.

JSON is the proposed initial format for programs and automation profiles.

The process-history storage implementation shall be selected separately.

## 16. User Interface

- UI-001: Display all three zones simultaneously.
- UI-002: Display measured and target temperatures.
- UI-003: Display current steps and elapsed step times.
- UI-004: Provide a Factory Program Editor.
- UI-005: Provide an Automation Rule Editor.
- UI-006: Display planned and measured temperature curves.
- UI-007: Provide individual zone commands.
- UI-008: Provide global commands.
- UI-009: Display pressure as read-only monitoring data.
- UI-010: Display communication status.
- UI-011: Display alarms and command outcomes.
- UI-012: Require explicit confirmation for significant state-changing operations.
- UI-013: Prevent unsupported operations.
- UI-014: Clearly indicate simulation or hardware mode.

Windows is the intended operator platform.

Ubuntu may be used for development and testing.

## 17. Non-Functional Requirements

- NFR-001: Separate domain logic from UI and hardware communication.
- NFR-002: Support deterministic simulation and automated testing.
- NFR-003: Use explicit and testable state transitions.
- NFR-004: Use type annotations for core interfaces and models.
- NFR-005: Provide actionable errors and diagnostic logs.
- NFR-006: Avoid blocking the UI during device communication.
- NFR-007: Do not depend on UI responsiveness for physical safety.
- NFR-008: Preserve existing regression tests during migration.
- NFR-009: Support Windows deployment.
- NFR-010: Maintain requirements-to-test traceability.

## 18. Open Technical Questions

| ID | Open question |
|---|---|
| TBD-001 | Exact controller and PLC models |
| TBD-002 | Supported communication interfaces and protocols |
| TBD-003 | Register map and command encoding |
| TBD-004 | External program read/write capabilities |
| TBD-005 | Program termination and unused point representation |
| TBD-006 | Zero-duration behavior |
| TBD-007 | Behavior when target temperature is not reached within the programmed duration |
| TBD-008 | Passive cooling step completion criteria |
| TBD-009 | Reliable distinction between natural completion and manual Stop |
| TBD-010 | Verified zone-specific temperature and ramp-rate limits |
| TBD-011 | Temperature sensor type, accuracy, and failure behavior |
| TBD-012 | Independent over-temperature protection |
| TBD-013 | Factory communication-loss behavior |
| TBD-014 | Automatic restart behavior following power recovery |
| TBD-015 | Program data retention following power recovery |
| TBD-016 | Exact behavior of step selection during Heating and Hold |
| TBD-017 | Temperature tolerance and timing behavior at step entry |
| TBD-018 | External command confirmation capabilities |
| TBD-019 | Factory program editing consistency and write semantics |
| TBD-020 | Operator permissions and history retention |

Unknown behavior shall not be silently treated as confirmed factory behavior.

## 19. Acceptance Criteria

### 19.1 Simulation Release

The simulation release shall demonstrate:

- Independent operation of three simulated zones.
- Factory program editing and validation.
- Correct confirmed Heating, Hold, and Stop semantics.
- Step selection and timer reset behavior.
- Cross-zone rule execution.
- Duplicate action prevention.
- Conflict detection.
- Communication-loss simulation.
- Command result tracking.
- Program and profile persistence.
- Deterministic unit and integration tests.
- Preservation of the existing regression baseline.

Unverified factory behavior shall be represented by explicitly documented simulation policies.

### 19.2 Hardware Integration Gate

Hardware integration shall require:

- Verified equipment identity.
- Controller and communication documentation.
- Verified register and command mappings.
- Verified operating limits.
- Confirmed protective behavior and independent safety systems.
- Read-only communication validation.
- Approved command and program-write procedures.
- Qualified engineering review.
- Controlled hardware acceptance testing.

Successful simulation testing alone shall not authorize physical equipment operation.

---

**End of document**