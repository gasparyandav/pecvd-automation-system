# PECVD Automation System — System Requirements

**Document:** `SYSTEM_REQUIREMENTS.md`  
**Status:** Draft baseline — requirements agreed in project discussions  
**System:** Three-zone PECVD temperature-process automation  
**Implementation status:** Simulation-first; hardware integration is not yet approved

---

## 1. Purpose and scope

The system will let an operator configure, validate, run, monitor, pause, resume, and abort multi-step temperature recipes for three independent thermal zones. It will also display pressure readings for monitoring.

The system must support:
- Three independently configured thermal zones.
- Multi-step recipes per zone.
- Sequential and simultaneous operation.
- Cross-zone dependencies and event-driven transitions.
- Automatic temperature maintenance during HOLD.
- Passive cooling when heating is disabled.
- Global PAUSE, RESUME, and STOP controls.
- Recipe validation, event tracking, status reporting, and safety fault handling.

The first implementation target is a simulator. Real equipment control is a separate engineering phase and must not be inferred from simulator success.

## 2. Terms

| Term | Meaning |
|---|---|
| Zone | One of the three independently controlled thermal zones |
| Recipe | A complete process definition containing a step sequence for each configured zone |
| Step | One operation in a zone recipe |
| Condition | A Boolean expression that determines whether a step may start or finish |
| Event | A recorded occurrence, such as a step starting or a temperature threshold being crossed |
| Target temperature | The temperature a HEAT, HOLD, or COOL step uses |
| Passive cooling | Temperature reduction while the zone heater is disabled; no active cooling command is assumed |
| Global PAUSE | Pauses the process and turns off all three heaters |
| Global STOP | Aborts the current process and turns off all three heaters |
| RESUME | Continues the paused step using current measured temperatures |
| FAULT | A safety-related or equipment-related error state requiring fault handling |

## 3. Confirmed operating rules

The following rules have been explicitly agreed:

1. The system has three thermal zones: Zone 1, Zone 2, and Zone 3.
2. Each zone has its own ordered list of recipe steps.
3. Zones can operate independently and simultaneously.
4. One zone can start or advance based on another zone's temperature, step event, or completion event.
5. A zone can execute multiple heating stages, for example 150°C followed by 200°C.
6. HOLD automatically reheats as needed to maintain its target temperature.
7. HOLD ends only when its configured completion condition is satisfied.
8. COOL supports completion by reaching a target temperature or by satisfying a configured condition.
9. WAIT waits for its configured condition and does not request heating.
10. COMPLETE turns the zone heater off and the zone cools naturally.
11. Global PAUSE turns off all three heaters; the zones cool naturally while paused.
12. RESUME continues the current step using actual current temperatures; it does not restart the step from its initial temperature.
13. Global STOP turns off all three heaters, aborts the process, and allows natural cooling.
14. Pressure is displayed/recorded for monitoring only. No pressure-control action is currently required.
15. Simulation and tests must be completed before hardware integration is considered.

## 4. System architecture

The software should be separated into the following responsibilities:

- **Recipe Manager:** create, load, save, list, and version recipes.
- **Recipe Validator:** validate step definitions, references, limits, and dependency graphs before execution.
- **Multi-Zone Sequence Engine:** coordinate the overall process and global lifecycle.
- **Zone Engine:** maintain the state and current step for each zone.
- **Step Engine:** execute HEAT, HOLD, COOL, WAIT, and COMPLETE behavior.
- **Condition Engine:** evaluate simple and compound conditions.
- **Event Manager:** publish and retain process events for dependent steps.
- **Safety Manager:** handle faults, limits, and safe-output requests.
- **Device Interface:** abstract simulator and future hardware communication.
- **UI:** let an operator configure recipes and observe process state, temperatures, pressure, and alarms.

A zone engine must not directly control another zone. Cross-zone coordination must occur through conditions/events managed by the sequence and condition layers.

## 5. Recipe model

A recipe contains up to three zone definitions. A zone definition contains an ordered list of steps.

Each step should have:
- A unique `step_id` within the recipe.
- A `step_type`.
- Optional `start_when` condition.
- Type-specific parameters.
- A required or explicitly defined completion behavior.
- Optional timeout and timeout policy where appropriate.

Suggested conceptual structure:

```text
Recipe
├── recipe_id
├── name
├── version
├── process_limits
└── zones
    ├── zone_1
    │   └── steps[]
    ├── zone_2
    │   └── steps[]
    └── zone_3
        └── steps[]
```

The final serialization format and schema version must be defined during implementation. JSON is the proposed initial storage format.

### 5.1 Step types

| Step type | Required behavior | Completion |
|---|---|---|
| `HEAT` | Heat toward a configured target at a configured ramp rate | Target reached |
| `HOLD` | Maintain target using automatic reheating | Configured `complete_when` condition |
| `COOL` | Heater off; allow passive cooling | Target reached or configured condition, according to selected mode |
| `WAIT` | Wait for a configured condition; do not request heating | Condition satisfied |
| `COMPLETE` | Finish the zone recipe and keep heater off | Terminal zone state |

### 5.2 HEAT parameters

A HEAT step should define:
- `target_temperature`
- `heating_rate`
- Optional `start_when`
- Optional timeout and timeout policy

The simulator must approach the target without overshooting it. Real-device ramp-rate behavior must be confirmed against the controller's capabilities before hardware integration.



### 5.2.1 HEAT completion and waiting for the next step

When a HEAT step reaches its target, that step becomes `COMPLETED`. If the next step's
`start_when` condition is not yet true, the zone enters the zone-level state
`WAITING_FOR_NEXT_STEP`. The completed HEAT step remains completed; the zone does not
re-enter that step.

During `WAITING_FOR_NEXT_STEP`, the zone maintains the previous HEAT target using
passive cooling and automatic reheating:

- No active cooling is requested.
- If measured temperature is above the maintenance target, the heater request is OFF.
- The zone is allowed to cool naturally.
- If measured temperature falls below the configured maintenance band's lower
  threshold, automatic reheating is requested toward the previous HEAT target.
- When the next step's `start_when` condition becomes true, the next step starts
  according to its own type and configuration.

The maintenance band, including its lower threshold / hysteresis behavior, must be
configurable and validated. Do not hard-code a numeric tolerance or hysteresis value.
The exact control algorithm, sensor filtering, and control-cycle timing remain
engineering parameters to be established from device/controller requirements.

`WAITING_FOR_NEXT_STEP` is a zone-level state, not a step state. The preceding HEAT
step is `COMPLETED`; the next step is pending/waiting for its own start condition.

### 5.3 HOLD parameters

A HOLD step should define:
- `target_temperature`
- Required `complete_when` condition
- Optional temperature tolerance/deadband, to be specified before implementation
- Optional timeout and timeout policy

The controller should request heating when the measured temperature is below the effective hold target, and stop requesting heat when the target/tolerance is satisfied. The exact control algorithm, hysteresis, sensor filtering, and control-cycle timing must be engineered and validated; a simulator's ideal control is not proof of physical control performance.

HOLD completion is condition-based. Supported condition families should include temperature conditions, elapsed time, step/zone events, and manual operator confirmation.

### 5.4 COOL parameters

A COOL step must keep the heater off and rely on passive cooling. It supports:
- Completion when a configured target temperature is reached; or
- Completion when a configured condition is satisfied.

The selected completion mode must be explicit. No active cooling hardware or cooling command is assumed.

### 5.5 WAIT parameters

A WAIT step must have a valid condition. While waiting, the step must not request heating. The zone remains subject to the global safety system.

### 5.6 COMPLETE behavior

When a zone reaches COMPLETE:
- Its heater output is off.
- Its recipe state becomes completed.
- Its temperature is allowed to decrease naturally.
- Other zones continue unless the overall recipe/process completion rule or a global command says otherwise.

## 6. Conditions and events

### 6.1 Simple condition types

The initial condition model should support:

| Condition | Meaning |
|---|---|
| `TEMPERATURE_AT_OR_ABOVE` | Current temperature is greater than or equal to a threshold |
| `TEMPERATURE_AT_OR_BELOW` | Current temperature is less than or equal to a threshold |
| `TEMPERATURE_CROSSES_UP` | Temperature crosses a threshold from below to at/above |
| `TEMPERATURE_CROSSES_DOWN` | Temperature crosses a threshold from above to at/below |
| `STEP_STARTED` | A referenced zone step has started |
| `STEP_COMPLETED` | A referenced zone step has completed |
| `ZONE_COMPLETED` | A referenced zone recipe has completed |
| `TIME_ELAPSED` | A duration measured from a defined step/process start has elapsed |
| `MANUAL` | An authorized operator has confirmed the condition |

Condition names are conceptual identifiers; exact enum names may be refined while preserving the semantics.

### 6.2 Level conditions versus edge events

The system must distinguish:
- **Level condition:** e.g. `TEMPERATURE_AT_OR_ABOVE`. If already true when evaluated, it is true immediately.
- **Edge condition:** e.g. `TEMPERATURE_CROSSES_UP`. It is true only when a below-to-at/above transition is observed.

This distinction prevents a dependent step from waiting forever when a threshold was already reached before the dependent step became active.

Edge events must be latched for the duration of the recipe so a dependent zone does not miss an event merely because it evaluates later in the same control cycle.

### 6.3 Compound conditions

Support nested Boolean expressions:
- `AND`: every child condition must be true.
- `OR`: at least one child condition must be true.

Examples:
- `(Zone 2 >= 200°C) AND (Zone 3 Step 1 completed)`
- `(Zone 2 >= 200°C) OR (Zone 3 Step 1 completed)`

The validator must reject empty or malformed compound expressions and invalid references.

### 6.4 Event identity and lifecycle

Events should have stable identifiers and source references. The system must prevent accidental duplicate registration, define whether events are one-shot or repeatable, and clear recipe-scoped event state when a new run is initialized. Event history should remain available for UI/logging during the run.

## 7. Zone and process states

### 7.1 Zone states

Suggested zone states:
- `IDLE`
- `WAITING`
- `HEATING`
- `HOLDING`
- `COOLING`
- `COMPLETED`
- `FAULT`

The zone's current step type and execution state should both be available. For example, the process can show a HOLD step while the zone state is HOLDING.

### 7.2 Overall process states

- `IDLE`
- `RUNNING`
- `PAUSED`
- `COMPLETED`
- `ABORTED`
- `FAULT`

The overall process can be RUNNING while individual zones are in different states.

### 7.3 Completion of the overall process

The overall process becomes COMPLETED only when every participating zone recipe has reached its terminal COMPLETE state. A zone finishing must not automatically stop other zones.

## 8. Global controls

### 8.1 PAUSE

When PAUSE is requested:
- Turn off heater requests for all three zones.
- Keep monitoring temperatures and pressure.
- Let all zones cool naturally.
- Freeze recipe step progression and step timers while paused.
- Mark the overall process PAUSED.
- Preserve the active step and event context needed for a safe resume.

PAUSE is not an emergency stop and must not be represented as a safety-rated function.

### 8.2 RESUME

RESUME:
- Is accepted only from PAUSED, subject to safety checks.
- Continues the same current step; it does not reset the recipe or step.
- Re-evaluates the current step using fresh measured temperatures.
- For HEAT, continues toward its target based on the current temperature.
- For HOLD, reheats toward the hold target as needed.
- For COOL, continues passive cooling.
- For WAIT, re-evaluates its condition.
- For COMPLETE, keeps the heater off.
- Resumes paused step timers according to the defined timer policy.

If a safety condition is not healthy, RESUME must be rejected.

### 8.3 Global STOP

When Global STOP is requested:
- Turn off heater requests for all three zones.
- Mark the process ABORTED.
- Do not automatically continue the recipe.
- Allow natural cooling.
- Require a new explicit process start to run a recipe again.

### 8.4 FAULT

A FAULT:
- Must cause the configured safe response, including heater-off requests.
- Must stop normal recipe progression.
- Must be visible to the operator with cause and timestamp.
- Must not be cleared by ordinary RESUME.
- Requires fault acknowledgement and recovery checks as defined by the safety design.

## 9. Safety and equipment boundaries

This project is initially simulator-only. The following are mandatory before real equipment operation:

1. Confirm the exact controller/PLC model, supported protocol, I/O mapping, sensor types, and controller operating modes.
2. Obtain the equipment electrical and control documentation.
3. Define validated temperature limits, ramp-rate limits, sensor-failure behavior, and interlocks from equipment documentation and qualified engineering review.
4. Use independent hardware safety protections; the PC application must not be the sole safety layer.
5. Ensure heater power is switched by appropriately rated industrial control hardware, not directly by a PC.
6. Define safe behavior for communication loss, stale sensor readings, out-of-range readings, emergency stop, and power recovery.
7. Verify that a PC restart or application crash cannot leave heaters energized unexpectedly.
8. Have qualified personnel review wiring, power electronics, grounding, over-temperature protection, and emergency-stop design.

No protocol such as Modbus/RS-485 may be assumed until the actual controller documentation confirms it.

Pressure is currently read-only monitoring. No pressure-control action is in scope unless separately specified and approved.

## 10. Validation and error handling

Before a recipe can start, validate:
- Unique recipe and step identifiers.
- Zone IDs restricted to the three configured zones.
- Valid step parameters and condition structures.
- Numeric values are finite and within configured limits.
- Positive heating rates and valid durations.
- All zone/step references exist.
- No self-dependencies or dependency cycles that prevent progress.
- Every HOLD/WAIT/COOL step has a defined completion policy.
- All terminal paths are defined.
- Any timeout has an explicit timeout action.
- The recipe can be serialized and loaded without losing meaning.

Validation limits must come from a controlled configuration based on verified equipment data, not hard-coded guesses.

Errors should be explicit and actionable. Invalid recipes must not be partially loaded or started.

## 11. Monitoring and logging

The system should expose, for each zone:
- Current temperature.
- Target temperature.
- Current step ID and type.
- Zone state.
- Heater request/output state (clearly distinguish requested from physically confirmed output).
- Active condition/wait reason.
- Fault/alarm state.

Global monitoring should expose:
- Overall process state.
- Recipe identity/version.
- Elapsed process time.
- Pressure reading and timestamp/quality.
- Event and transition history.
- PAUSE/RESUME/STOP and fault history.

Missing or stale sensor values must be identified as invalid/stale, not silently displayed as current valid measurements.

## 12. Persistence and recipe compatibility

- Recipes should be stored in a versioned format; JSON is the proposed first format.
- A schema version is required to support future migrations.
- Saving must be atomic so a partial write does not corrupt a recipe.
- Loading must validate the complete recipe before making it available to run.
- The active run should have a snapshot of the recipe version used to start it.
- Editing a saved recipe must not silently mutate an already-running process.

## 13. UI requirements

The future desktop UI should:
- Display all three zones simultaneously.
- Show current/target temperature, current step, state, and heater status.
- Show pressure graphically as monitoring data.
- Display recipe steps and cross-zone dependencies.
- Provide clear Start, Pause, Resume, and Global Stop controls with confirmation where appropriate.
- Show alarms, faults, stale sensor data, and event history.
- Prevent invalid recipes from being started.
- Make it clear when the system is in simulation mode versus hardware mode.

## 14. Non-functional requirements

- Deterministic and testable state transitions.
- Separation of UI, process logic, safety logic, and device communication.
- Clear logging and diagnosable errors.
- Unit and integration test coverage for all critical behavior.
- No dependence on UI responsiveness for control-loop safety.
- Windows is the intended final-user desktop platform; development may continue on Ubuntu.
- Hardware control must be independently reviewed and tested before deployment.

## 15. Open decisions / items requiring verification

These are not silently assumed:
1. Actual PLC/controller model and communication protocol.
2. Actual maximum temperatures and ramp rates for each zone.
3. Sensor types, accuracy, update frequency, and fault indicators.
4. HOLD control tolerance, hysteresis/deadband, filtering, and control-cycle period.
5. Whether a zone can be omitted from a recipe and how it is treated in overall completion.
6. Timeout policies for HEAT, HOLD, COOL, and WAIT.
7. Whether a condition/event may be reused by multiple steps and whether repeated events are needed.
8. Exact timer behavior on PAUSE and FAULT. The baseline requirement is that process step timers freeze during PAUSE.
9. Whether recipe editing is allowed during a run (baseline: no changes to the active run snapshot).
10. Required audit-log retention and operator permissions.

---

## 16. Acceptance criteria

The requirements baseline is ready for implementation when:
- Every confirmed rule in Section 3 has a corresponding test.
- Every step type has defined start, execution, completion, and interruption behavior.
- Conditions clearly distinguish level checks from edge events.
- Three zones can progress independently and concurrently.
- PAUSE, RESUME, STOP, and FAULT are distinct and tested.
- Recipe validation catches invalid references and dependency cycles.
- Simulator behavior is not misrepresented as real hardware behavior.
- Hardware-specific limits and protocols remain blocked until verified from equipment documentation.
