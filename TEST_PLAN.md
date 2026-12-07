# PECVD Automation System — Test Plan and Test Specification

**Document:** `TEST_PLAN.md`  
**Status:** Draft test baseline  
**Applies to:** Three-zone, multi-step recipe engine  
**Execution target:** Python unit tests and deterministic simulator integration tests

---

## 1. Purpose

This document defines the test strategy and acceptance scenarios for the PECVD automation software. Tests must be written against the agreed system requirements. Tests must not be weakened merely to make an implementation pass.

The initial test environment is simulation-only. Passing simulator tests does not certify real equipment safety or physical performance.

## 2. Test levels

1. **Unit tests:** individual models, validators, event manager, condition evaluator, step engine, zone engine, simulator, and safety manager.
2. **Integration tests:** multiple components working together across two or three zones.
3. **End-to-end simulation tests:** complete recipes including simultaneous steps, dependencies, pause/resume, and abort.
4. **Hardware acceptance tests:** separate future activity, only after controller and safety design are verified and approved.

## 3. Test conventions and shared fixtures

### 3.1 Zones
- Valid zone identifiers: 1, 2, 3.
- Simulator initial temperature: use a configurable fixture; existing tests currently use 25°C.
- Each zone has independent temperature and heater-request state.
- Pressure is a monitoring value and does not command heating.

### 3.2 Deterministic time
Tests must advance a fake/simulated clock or call engine ticks with explicit elapsed time. Avoid real sleeps.

### 3.3 Floating-point temperatures
Use an explicit numeric tolerance (`assertAlmostEqual` or configured tolerance) unless testing an exact state boundary.

### 3.4 Event semantics
- Level conditions are true whenever their current expression is true.
- Edge conditions trigger only when the specified crossing is observed.
- Edge events are latched for the run so a dependent step cannot miss an event due to evaluation order.
- Events from a previous run must not leak into a new run.

### 3.5 Test result convention
Each test must assert both:
- The resulting state/transition; and
- The relevant side effect, such as heater request off/on, target temperature, event record, or error.

---

## 4. Simulator test specification

### SIM-001 — Initial state of all zones
**Given:** A new simulator.  
**When:** A snapshot is read.  
**Then:** Zones 1, 2, and 3 report the configured initial temperature; heaters are off; pressure is available.

### SIM-002 — Independent zone targets
**Given:** Three zones at the initial temperature.  
**When:** Assign different targets and rates to all zones.  
**Then:** Each zone stores its own target/rate; changing one zone does not change the others.

### SIM-003 — Simultaneous heating
**Given:** All three zones are enabled with different targets/rates.  
**When:** Advance simulated time.  
**Then:** All three temperatures progress according to their own rates in the same tick.

### SIM-004 — Heating rate calculation
**Given:** A zone with a known rate in degrees per minute.  
**When:** Advance exactly 60 seconds.  
**Then:** Temperature changes by the configured rate, bounded by the target.

### SIM-005 — No target overshoot
**Given:** A zone is just below its target.  
**When:** Advance by a time interval that would otherwise exceed the target.  
**Then:** Temperature stops exactly at the target and does not overshoot.

### SIM-006 — Zero elapsed time
**Given:** Any valid simulator state.  
**When:** Advance by zero seconds.  
**Then:** No temperature or pressure value changes.

### SIM-007 — Negative elapsed time rejected
**Given:** A simulator.  
**When:** Advance by a negative duration.  
**Then:** Raise a clear validation error and leave state unchanged.

### SIM-008 — Invalid zone rejected
**Given:** A simulator.  
**When:** Set or stop a zone outside 1, 2, or 3.  
**Then:** Raise a clear validation error.

### SIM-009 — Invalid target/rate rejected
**Given:** A simulator.  
**When:** Supply negative/non-finite temperature or non-positive/non-finite rate.  
**Then:** Reject input and preserve the previous state.

### SIM-010 — Heater stop really stops heating
**Given:** A zone is heating toward a higher target.  
**When:** Stop its heater and advance time.  
**Then:** Heater request remains off and temperature does not continue increasing due to commanded heating.

### SIM-011 — Passive cooling after heater off
**Given:** A zone is hotter than ambient and heater is off.  
**When:** Advance time.  
**Then:** Temperature decreases according to the simulator's passive-cooling model and never goes below its configured physical/model floor.

### SIM-012 — Hold controller reheats after a drop
**Given:** A zone is in HOLD at a target temperature.  
**When:** Its simulated measured temperature is below target.  
**Then:** The control request reheats toward target; it does not remain permanently off.

### SIM-013 — Hold does not overshoot target
**Given:** A zone is below its HOLD target.  
**When:** Advance a sufficiently large time step.  
**Then:** The simulator reaches but does not exceed the target, subject to the defined control model.

### SIM-014 — Pressure monitoring is independent
**Given:** A simulator with three zones.  
**When:** Pressure changes.  
**Then:** Zone temperatures, targets, and heater states remain unchanged.

### SIM-015 — Invalid pressure rejected
**Given:** A simulator.  
**When:** Set negative or non-finite pressure.  
**Then:** Reject input and preserve the previous pressure value.

### SIM-016 — Snapshot isolation
**Given:** A snapshot has been returned.  
**When:** The simulator changes afterward.  
**Then:** Mutating or retaining the old snapshot must not mutate simulator internals or falsely change the prior snapshot.

---

## 5. Recipe model and validator tests

### REC-001 — Valid three-zone recipe accepted
**Given:** A valid recipe with steps for all three zones.  
**When:** Validate it.  
**Then:** Validation succeeds and preserves the recipe structure.

### REC-002 — Zone omitted according to explicit policy
**Given:** A recipe with one or two participating zones.  
**When:** Validate it.  
**Then:** Accept or reject according to the configured participation policy; the behavior must be explicit and tested.

### REC-003 — Invalid zone ID rejected
**Given:** A step assigned to zone 0 or 4.  
**When:** Validate.  
**Then:** Reject with a clear error.

### REC-004 — Duplicate step ID rejected
**Given:** Two steps with the same identifier in a recipe.  
**When:** Validate.  
**Then:** Reject.

### REC-005 — Missing step reference rejected
**Given:** A condition references a step that does not exist.  
**When:** Validate.  
**Then:** Reject.

### REC-006 — Missing zone reference rejected
**Given:** A condition references an unknown zone.  
**When:** Validate.  
**Then:** Reject.

### REC-007 — Self-dependency rejected
**Given:** A step depends on its own completion in a way that prevents it from starting.  
**When:** Validate.  
**Then:** Reject.

### REC-008 — Dependency cycle detected
**Given:** Zone 1 waits for Zone 2, Zone 2 waits for Zone 3, and Zone 3 waits for Zone 1.  
**When:** Validate.  
**Then:** Detect the dependency cycle and reject or explicitly classify it as unsupported. No process may silently deadlock.

### REC-009 — HEAT requires target and positive rate
**Given:** A HEAT step missing target or with non-positive rate.  
**When:** Validate.  
**Then:** Reject.

### REC-010 — HOLD requires target and completion condition
**Given:** A HOLD step missing its target or `complete_when`.  
**When:** Validate.  
**Then:** Reject.

### REC-011 — COOL requires an explicit completion mode
**Given:** A COOL step with neither target completion nor condition completion.  
**When:** Validate.  
**Then:** Reject.

### REC-012 — WAIT requires a condition
**Given:** A WAIT step without a condition.  
**When:** Validate.  
**Then:** Reject.

### REC-013 — COMPLETE has no heating request
**Given:** A COMPLETE step.  
**When:** Validate and execute.  
**Then:** It cannot request heating.

### REC-014 — Non-finite numeric values rejected
**Given:** NaN or infinity in a temperature, rate, duration, or pressure field.  
**When:** Validate.  
**Then:** Reject.

### REC-015 — Equipment limits enforced from configuration
**Given:** A target above the configured approved limit.  
**When:** Validate.  
**Then:** Reject. Limits must come from verified equipment configuration, not arbitrary constants.

### REC-016 — Recipe JSON round-trip
**Given:** A valid recipe with nested conditions.  
**When:** Save and load it.  
**Then:** The loaded recipe is semantically identical, including identifiers, types, numeric values, and conditions.

### REC-017 — Unsupported schema version rejected/migrated
**Given:** A recipe file with an unsupported schema version.  
**When:** Load it.  
**Then:** Reject with a clear error or apply an explicit tested migration.

### REC-018 — Failed load does not partially replace active recipe
**Given:** A valid recipe is loaded, followed by an invalid recipe file.  
**When:** The invalid file is loaded.  
**Then:** The prior valid recipe state remains intact.

---

## 6. Condition Engine tests

### CON-001 — Temperature at/above is true at equality
**Given:** Temperature equals threshold.  
**When:** Evaluate `TEMPERATURE_AT_OR_ABOVE`.  
**Then:** True.

### CON-002 — Temperature at/above is true above threshold
**Given:** Temperature is above threshold.  
**When:** Evaluate.  
**Then:** True immediately, even if the threshold was crossed before this condition became active.

### CON-003 — Temperature at/below is true at equality
**Given:** Temperature equals threshold.  
**When:** Evaluate `TEMPERATURE_AT_OR_BELOW`.  
**Then:** True.

### CON-004 — Upward crossing triggers once
**Given:** Previous temperature below threshold.  
**When:** Current temperature reaches or exceeds threshold.  
**Then:** The crossing event is latched.

### CON-005 — Upward crossing does not trigger when already above
**Given:** Event monitoring begins with temperature already above threshold.  
**When:** Temperature remains above.  
**Then:** No upward crossing event is fabricated.

### CON-006 — Downward crossing triggers once
**Given:** Previous temperature above threshold.  
**When:** Current temperature reaches or falls below threshold.  
**Then:** The downward crossing event is latched.

### CON-007 — AND requires all children
**Given:** Two child conditions, only one true.  
**When:** Evaluate AND.  
**Then:** False.

### CON-008 — AND becomes true when all children are true
**Given:** All child conditions true.  
**When:** Evaluate AND.  
**Then:** True.

### CON-009 — OR requires at least one child
**Given:** One child true and another false.  
**When:** Evaluate OR.  
**Then:** True.

### CON-010 — Nested Boolean expression
**Given:** `(A AND B) OR C`.  
**When:** Evaluate all truth combinations.  
**Then:** Results match Boolean logic.

### CON-011 — Step started event
**Given:** A referenced step transitions into active state.  
**When:** Evaluate `STEP_STARTED`.  
**Then:** True and latched for the run.

### CON-012 — Step completed event
**Given:** A referenced step transitions to completed.  
**When:** Evaluate `STEP_COMPLETED`.  
**Then:** True and latched for the run.

### CON-013 — Zone completed event
**Given:** A zone reaches terminal completion.  
**When:** Evaluate `ZONE_COMPLETED`.  
**Then:** True and latched.

### CON-014 — Time elapsed
**Given:** A step has an associated timer.  
**When:** Advance simulated time to just below and then to the duration.  
**Then:** False before the duration and true at/after the duration.

### CON-015 — Manual condition
**Given:** A manual condition is pending.  
**When:** An authorized operator confirms it.  
**Then:** It becomes true; unauthorized or invalid requests are rejected.

### CON-016 — Missing source data is not treated as success
**Given:** A condition references a missing/stale/invalid sensor value.  
**When:** Evaluate.  
**Then:** It returns an explicit invalid/unknown/error result or triggers configured fault handling; it must not silently return true.

### CON-017 — Events are isolated between runs
**Given:** An event triggers in one run.  
**When:** A new run starts.  
**Then:** Old run-scoped events do not satisfy new-run conditions.

### CON-018 — Event is not lost due to zone evaluation order
**Given:** A source zone crosses a threshold in the same engine tick that a dependent zone is evaluated.  
**When:** The tick completes.  
**Then:** The dependent step can observe the latched event on that tick or the next defined evaluation cycle; it must not miss it.

### CON-019 — Invalid compound conditions rejected
**Given:** Empty AND/OR or malformed child condition.  
**When:** Validate/evaluate.  
**Then:** Reject clearly.

---

## 7. Step Engine tests

### STEP-001 — HEAT starts and requests heating
**Given:** A valid HEAT step becomes active and current temperature is below target.  
**When:** Execute one tick.  
**Then:** Heater request is on and target/rate are correct.

### STEP-002 — HEAT reaches target
**Given:** An active HEAT step.  
**When:** Temperature reaches target.  
**Then:** Step completes exactly once and the next step becomes eligible.

### STEP-003 — HEAT target already reached
**Given:** Current temperature is already at/above target when HEAT activates.  
**When:** Evaluate.  
**Then:** Apply the documented level-condition behavior; do not heat unnecessarily.

### STEP-004 — HOLD maintains target
**Given:** An active HOLD step at target.  
**When:** Temperature remains within control tolerance.  
**Then:** Control maintains target without unnecessary repeated switching.

### STEP-005 — HOLD reheats after temperature drop
**Given:** An active HOLD step.  
**When:** Temperature drops below the effective control threshold.  
**Then:** Heating request turns on and temperature is driven back toward target.

### STEP-006 — HOLD completion condition ends the step
**Given:** An active HOLD with a configured condition.  
**When:** The condition becomes true.  
**Then:** HOLD completes and advances to the next step.

### STEP-007 — HOLD does not complete from an unconfigured condition
**Given:** An active HOLD.  
**When:** An unrelated event occurs.  
**Then:** HOLD remains active.

### STEP-008 — COOL turns heater off
**Given:** A COOL step becomes active.  
**When:** Execute.  
**Then:** Heater request is off.

### STEP-009 — COOL completes at target
**Given:** COOL configured for target-temperature completion.  
**When:** Temperature reaches the target from above.  
**Then:** Step completes.

### STEP-010 — COOL completes by condition
**Given:** COOL configured for condition completion.  
**When:** Its condition becomes true.  
**Then:** Step completes even if target mode is not selected.

### STEP-011 — WAIT does not request heating
**Given:** A WAIT step is active.  
**When:** Its condition is false.  
**Then:** It remains waiting and heater request is off.

### STEP-012 — WAIT advances when condition becomes true
**Given:** An active WAIT.  
**When:** Its condition becomes true.  
**Then:** It completes and advances once.

### STEP-013 — COMPLETE turns heater off
**Given:** A zone reaches COMPLETE.  
**When:** Execute.  
**Then:** Heater request is off and the zone recipe is terminal.


### STEP-014 — HEAT completion waits while maintaining previous target
**Given:** A HEAT step reaches its target, but the next step's `start_when` condition is false.  
**When:** The zone evaluates its next-step transition and temperature-control behavior.  
**Then:** The HEAT step remains `COMPLETED`; the zone enters `WAITING_FOR_NEXT_STEP`; the previous target remains the maintenance target; no active cooling is requested.

### STEP-015 — Waiting-for-next-step does not heat above target
**Given:** A zone is in `WAITING_FOR_NEXT_STEP` and measured temperature is above the previous HEAT target.  
**When:** The temperature controller evaluates the zone.  
**Then:** Heater request is OFF and the zone is allowed to cool naturally.

### STEP-016 — Waiting-for-next-step reheats below maintenance band
**Given:** A zone is in `WAITING_FOR_NEXT_STEP` and measured temperature falls below the configured maintenance band's lower threshold.  
**When:** The temperature controller evaluates the zone.  
**Then:** Heater request is enabled toward the previous HEAT target; no active cooling is requested.

### STEP-017 — Next step starts when its condition becomes true
**Given:** A zone is in `WAITING_FOR_NEXT_STEP` and the next step's `start_when` condition becomes true.  
**When:** The sequence engine evaluates transitions.  
**Then:** The next step starts according to its configured type; the previous HEAT target is no longer used unless the next step explicitly requires it.

### STEP-018 — Waiting-for-next-step survives PAUSE and RESUME
**Given:** A zone is in `WAITING_FOR_NEXT_STEP` and the process is paused.  
**When:** The process resumes while the next step's start condition is still false.  
**Then:** The zone returns to `WAITING_FOR_NEXT_STEP`, maintains the previous HEAT target using current measured temperature, and does not restart the completed HEAT step.

### STEP-014 — COMPLETE allows passive cooling
**Given:** A completed zone is hotter than its passive-cooling model floor.  
**When:** Advance simulated time.  
**Then:** Temperature decreases naturally.

### STEP-015 — Step cannot complete twice
**Given:** A step has already completed.  
**When:** Repeated ticks occur.  
**Then:** No duplicate completion event or repeated transition is emitted.

### STEP-016 — Invalid transition rejected
**Given:** A step/state transition not allowed by the state model.  
**When:** Attempt it.  
**Then:** Reject and preserve valid state.

### STEP-017 — Timeout behavior
**Given:** A step with a configured timeout.  
**When:** Timeout expires before normal completion.  
**Then:** The configured timeout action occurs and is logged.

---

## 8. Zone Engine tests

### ZONE-001 — Zone starts at configured first step
**Given:** A valid zone recipe whose first step is immediately eligible.  
**When:** Start the process.  
**Then:** The zone enters the correct active state.

### ZONE-002 — Zone waits for first-step condition
**Given:** A first step with an unmet `start_when`.  
**When:** Start the process.  
**Then:** Zone remains WAITING and heater is off.

### ZONE-003 — Zone advances through ordered steps
**Given:** A sequence HEAT → HOLD → COOL → COMPLETE.  
**When:** Each completion condition is satisfied in turn.  
**Then:** The zone advances in order without skipping or repeating steps.

### ZONE-004 — Zone maintains independent state
**Given:** Three different zone recipes.  
**When:** One zone advances.  
**Then:** Other zones' current steps and states are unchanged unless a configured dependency is satisfied.

### ZONE-005 — Zone completion does not stop other zones
**Given:** Zone 1 completes while Zone 2 and Zone 3 are active.  
**When:** Zone 1 completes.  
**Then:** Zone 2 and Zone 3 continue.

### ZONE-006 — Zone fault is surfaced globally
**Given:** One zone enters FAULT.  
**When:** The safety policy is applied.  
**Then:** The overall process enters the configured fault response and safe outputs are requested.

---

## 9. Three-zone integration tests

### INT-001 — Three zones heat simultaneously
**Given:** All three zone recipes start immediately with different targets and rates.  
**When:** Advance simulated time.  
**Then:** All three heat concurrently and independently.

### INT-002 — Sequential Zone 1 → Zone 2 → Zone 3
**Given:** Zone 1 starts immediately; Zone 2 waits for Zone 1 threshold; Zone 3 waits for Zone 2 threshold.  
**When:** Advance time through thresholds.  
**Then:** Zones start in the intended order.

### INT-003 — User example: Zone 1 starts Zone 2 at 150°C, then Zone 1 heats to 200°C
**Given:** Zone 1 HEAT to 150°C; Zone 2 first step waits for Zone 1 at/above 150°C; Zone 1 next HEAT step starts when Zone 2 Step 1 starts and targets 200°C.  
**When:** Run the process.  
**Then:** Zone 2 starts after the 150°C condition; Zone 1 then advances to its 200°C HEAT step; neither event is missed.

### INT-004 — One source event starts two dependent zones
**Given:** Zone 2 and Zone 3 both wait for Zone 1 to cross a configured threshold.  
**When:** Zone 1 crosses the threshold.  
**Then:** Both dependent zones observe the event and start.

### INT-005 — Cross-zone step completion dependency
**Given:** A zone waits for a specific step in another zone to complete.  
**When:** The referenced step completes.  
**Then:** The waiting step starts.

### INT-006 — Zone 1 HOLD while Zone 2 HEAT and Zone 3 WAIT
**Given:** Each zone has the described active step.  
**When:** Advance time.  
**Then:** Each zone behaves according to its own step and state.

### INT-007 — Multiple HOLD steps concurrently
**Given:** All three zones enter HOLD with separate targets and completion conditions.  
**When:** Temperatures are perturbed below targets.  
**Then:** Each zone independently reheats to its own target.

### INT-008 — One zone completes while two continue
**Given:** Zone 1 completes; Zone 2 holds; Zone 3 heats.  
**When:** Continue ticks.  
**Then:** Zone 1 cools naturally; Zone 2 and Zone 3 continue.

### INT-009 — Dependency already true when dependent step becomes active
**Given:** A level condition was already true before the dependent step is evaluated.  
**When:** The dependent step activates.  
**Then:** It proceeds immediately.

### INT-010 — Edge event occurs before dependent step is evaluated
**Given:** A threshold crossing occurs earlier in the same tick or before dependent evaluation.  
**When:** Evaluate the dependent step.  
**Then:** The latched event is observed; no missed event.

### INT-011 — AND dependency across two zones
**Given:** A step waits for Zone 2 temperature threshold AND Zone 3 step completion.  
**When:** Only one condition is true.  
**Then:** It remains waiting. When both are true, it starts.

### INT-012 — OR dependency across two zones
**Given:** A step waits for Zone 2 threshold OR Zone 3 step completion.  
**When:** Either condition becomes true.  
**Then:** It starts once.

### INT-013 — No cross-zone interference
**Given:** Three independent active steps.  
**When:** Change one zone's target or state.  
**Then:** Other zones remain unchanged unless their declared conditions depend on that change.

### INT-014 — Overall process completion
**Given:** Three participating zone recipes.  
**When:** Only two zones complete.  
**Then:** Overall process remains RUNNING. When the third completes, overall state becomes COMPLETED.

### INT-015 — Three-zone natural cooling after completion
**Given:** All three zones have completed at elevated temperatures.  
**When:** Advance simulator time.  
**Then:** All heater requests remain off and all zones cool naturally.

---

## 10. PAUSE, RESUME, and STOP tests

### CTRL-001 — PAUSE turns off all three heaters
**Given:** All three zones are actively requesting heat.  
**When:** Global PAUSE is requested.  
**Then:** All heater requests turn off and overall state becomes PAUSED.

### CTRL-002 — PAUSE permits natural cooling
**Given:** Process is PAUSED and zones are above the simulator cooling floor.  
**When:** Advance time.  
**Then:** Temperatures decrease naturally.

### CTRL-003 — PAUSE freezes recipe progression
**Given:** A timed step is active.  
**When:** Pause and advance simulated time.  
**Then:** Step timer and step progression remain frozen according to the baseline timer policy.

### CTRL-004 — RESUME continues HEAT using actual temperature
**Given:** HEAT was active, PAUSE caused temperature to fall.  
**When:** RESUME is requested.  
**Then:** The same step continues toward its target from the current temperature.

### CTRL-005 — RESUME continues HOLD using actual temperature
**Given:** HOLD was active at 200°C; during PAUSE the temperature fell to 170°C.  
**When:** RESUME is requested.  
**Then:** Same HOLD step remains active and requests heating toward 200°C.

### CTRL-006 — RESUME continues COOL
**Given:** COOL was active before PAUSE.  
**When:** RESUME is requested.  
**Then:** The same COOL step continues with heater off.

### CTRL-007 — RESUME re-evaluates WAIT
**Given:** WAIT was active before PAUSE.  
**When:** RESUME is requested.  
**Then:** The same condition is re-evaluated using current data.

### CTRL-008 — RESUME keeps COMPLETE heater off
**Given:** A zone had completed before PAUSE.  
**When:** Resume the overall process if allowed.  
**Then:** Completed zone remains completed with heater off and continues cooling.

### CTRL-009 — RESUME rejected outside PAUSED
**Given:** Process is RUNNING, IDLE, ABORTED, or FAULT.  
**When:** RESUME is requested.  
**Then:** Reject the command.

### CTRL-010 — Global STOP turns off all heaters
**Given:** Any combination of active zone states.  
**When:** Global STOP is requested.  
**Then:** All three heater requests turn off.

### CTRL-011 — STOP aborts process
**Given:** Process is RUNNING or PAUSED.  
**When:** Global STOP is requested.  
**Then:** Overall state becomes ABORTED; recipe does not continue automatically.

### CTRL-012 — STOP allows passive cooling
**Given:** Process is ABORTED and zones are hot.  
**When:** Advance time.  
**Then:** Temperatures decrease naturally.

### CTRL-013 — STOP requires explicit new start
**Given:** Process is ABORTED.  
**When:** Ticks continue without a new start.  
**Then:** No recipe step resumes and heaters remain off.

### CTRL-014 — Repeated PAUSE/STOP handling
**Given:** Process is already PAUSED or ABORTED.  
**When:** Duplicate commands are received.  
**Then:** Behavior is deterministic and does not create duplicate transitions or unsafe outputs.

---

## 11. Safety Manager tests

These are software behavior tests only. They do not replace hardware safety validation.

### SAFE-001 — Sensor value missing
**Given:** A required zone sensor value is missing.  
**When:** A control cycle evaluates the zone.  
**Then:** Data is marked invalid and the configured safe fault response is applied.

### SAFE-002 — Sensor value stale
**Given:** Sensor data is older than the configured freshness limit.  
**When:** The control cycle evaluates it.  
**Then:** It is not treated as valid current data.

### SAFE-003 — Sensor value non-finite
**Given:** NaN or infinity sensor value.  
**When:** Process evaluates it.  
**Then:** Fault handling occurs; no heating command is based on the invalid value.

### SAFE-004 — Temperature above configured maximum
**Given:** A measured temperature exceeds the approved configured maximum.  
**When:** Safety evaluation runs.  
**Then:** Fault response requests all heaters off and records the cause.

### SAFE-005 — Communication loss
**Given:** Device interface reports communication loss.  
**When:** Safety evaluation runs.  
**Then:** The configured safe response is requested and process enters FAULT.

### SAFE-006 — Emergency-stop input
**Given:** Emergency-stop status is active.  
**When:** Safety evaluation runs.  
**Then:** Normal process commands are inhibited and fault/alarm state is recorded.

### SAFE-007 — FAULT cannot be cleared by RESUME
**Given:** Overall process is FAULT.  
**When:** RESUME is requested.  
**Then:** Reject it.

### SAFE-008 — Fault acknowledgement does not automatically restart
**Given:** Fault cause has been acknowledged.  
**When:** Acknowledge operation completes.  
**Then:** No heater is automatically re-enabled; a separate authorized recovery/start sequence is required.

### SAFE-009 — Global safe-off covers all zones
**Given:** Any zone fault requires global safe-off under the configured policy.  
**When:** Fault response runs.  
**Then:** All three heater requests are off.

### SAFE-010 — Fault and event audit
**Given:** A fault occurs.  
**When:** The event log is inspected.  
**Then:** Fault type, source, time, and resulting state transition are recorded.

---

## 12. Event Manager tests

### EVT-001 — Register valid event
**Given:** A valid unique event.  
**When:** Register it.  
**Then:** Event is stored with source and threshold.

### EVT-002 — Duplicate event ID rejected
**Given:** An event ID is already registered.  
**When:** Register the same ID again.  
**Then:** Reject duplicate registration.

### EVT-003 — Invalid event source rejected
**Given:** Invalid zone or step reference.  
**When:** Register event.  
**Then:** Reject.

### EVT-004 — Upward crossing is latched
**Given:** Previous value below threshold.  
**When:** New value reaches/exceeds threshold.  
**Then:** Event remains triggered even if temperature later falls.

### EVT-005 — Downward crossing is latched
**Given:** Previous value above threshold.  
**When:** New value reaches/falls below threshold.  
**Then:** Event remains triggered.

### EVT-006 — Reset clears run-scoped events
**Given:** Registered and triggered events.  
**When:** Start a new run/reset.  
**Then:** Run-scoped events and prior temperatures are cleared.

### EVT-007 — Missing sensor sample does not fabricate crossing
**Given:** A missing sample.  
**When:** Event manager updates.  
**Then:** No false threshold crossing is generated.

### EVT-008 — Multiple subscribers observe one event
**Given:** Multiple dependent steps subscribe to one event.  
**When:** Event occurs.  
**Then:** Every subscriber can observe it; one subscriber does not consume it for the others.

---

## 13. Recipe persistence tests

### DATA-001 — Save recipe
**Given:** A valid recipe.  
**When:** Save it.  
**Then:** A complete versioned file is created.

### DATA-002 — Load recipe
**Given:** A saved valid recipe.  
**When:** Load it.  
**Then:** The recipe is restored with equivalent structure and values.

### DATA-003 — Atomic save
**Given:** A save operation is interrupted/fails.  
**When:** Inspect the destination.  
**Then:** The previous valid recipe is not replaced by a partial/corrupt file.

### DATA-004 — Recipe version retained in active run
**Given:** A recipe is loaded and a run starts.  
**When:** A saved recipe is edited separately.  
**Then:** The active run continues using its original immutable snapshot.

### DATA-005 — Invalid file rejected
**Given:** Malformed JSON or invalid schema.  
**When:** Load it.  
**Then:** Clear validation error; no partial activation.

---

## 14. UI and monitoring tests

### UI-001 — Three zones visible
**Given:** UI is open.  
**When:** Process is idle or running.  
**Then:** All three zones and their current states are visible.

### UI-002 — Current and target temperatures distinct
**Given:** A zone is heating or holding.  
**When:** UI renders.  
**Then:** Measured temperature and target are clearly distinguished.

### UI-003 — Step and state visible
**Given:** A zone changes step/state.  
**When:** UI refreshes.  
**Then:** Current step ID/type and zone state update.

### UI-004 — Pressure monitoring
**Given:** Valid pressure samples.  
**When:** UI updates.  
**Then:** Pressure value and graph update without changing thermal control state.

### UI-005 — Stale pressure/sensor indication
**Given:** Data becomes stale.  
**When:** UI renders.  
**Then:** Stale/invalid indication is visible.

### UI-006 — Global controls reflect process state
**Given:** Different process states.  
**When:** UI renders controls.  
**Then:** Start/Pause/Resume/Stop availability matches allowed transitions.

### UI-007 — Fault/alarm visibility
**Given:** A fault occurs.  
**When:** UI updates.  
**Then:** Fault cause and affected zone/process are visible.

### UI-008 — Simulation versus hardware mode
**Given:** Application is running in simulator mode.  
**When:** UI renders.  
**Then:** Simulation mode is unmistakably displayed; no user can mistake it for connected hardware.

---

## 15. End-to-end acceptance scenarios

### E2E-001 — Three-zone simultaneous process
**Given:** All three zones have immediate HEAT steps followed by HOLD and COMPLETE conditions.  
**When:** Run the recipe to completion.  
**Then:** All three zones operate concurrently, hold their own targets, complete independently, and cool naturally.

### E2E-002 — Three-zone sequential process
**Given:** Zone 1 starts immediately; Zone 2 waits for Zone 1 threshold; Zone 3 waits for Zone 2 threshold.  
**When:** Run the process.  
**Then:** Start order is correct and no event is missed.

### E2E-003 — User's staged Zone 1 / Zone 2 example
**Given:** Zone 1 heats to 150°C; Zone 2 starts at Zone 1 >= 150°C; Zone 1 then heats to 200°C and holds.  
**When:** Run the process.  
**Then:** Zone 2 starts at the 150°C condition; Zone 1 executes the second heating step and maintains 200°C until its configured HOLD completion condition.

### E2E-004 — Cross-zone compound dependency
**Given:** A Zone 3 step waits for `(Zone 1 >= threshold) AND (Zone 2 Step 2 completed)`.  
**When:** Conditions become true at different times.  
**Then:** Zone 3 starts only after both are true.

### E2E-005 — Pause and resume across three zones
**Given:** Zone 1 HOLD, Zone 2 HEAT, Zone 3 COOL.  
**When:** Pause, allow passive cooling, then resume.  
**Then:** All zones continue their same active steps using current temperatures and correct heater behavior.

### E2E-006 — Global stop during simultaneous activity
**Given:** All three zones are active.  
**When:** Global STOP.  
**Then:** All heaters are off, process is ABORTED, and all zones cool naturally without automatic restart.

### E2E-007 — Fault during multi-zone run
**Given:** Three zones are operating and one required sensor becomes invalid.  
**When:** Safety policy detects the fault.  
**Then:** Configured safe-off behavior occurs, process enters FAULT, and no automatic resume occurs.

---

## 16. Test coverage and release gates

A development milestone is not complete merely because existing tests pass.

### Gate 1 — Core simulation
- SIM tests pass.
- No zone cross-interference.
- Heater stop and passive cooling behavior are correct.
- HOLD reheating behavior is correct.

### Gate 2 — Recipe and conditions
- REC and CON tests pass.
- Invalid dependencies and malformed recipes are rejected.
- Level and edge condition semantics are distinct and tested.

### Gate 3 — Multi-zone engine
- STEP, ZONE, and INT tests pass.
- Three zones operate concurrently.
- Cross-zone events are not missed.
- Overall completion is correct.

### Gate 4 — Controls and safety logic
- CTRL and SAFE tests pass.
- PAUSE, RESUME, STOP, and FAULT are distinct.
- All safe-off requests cover the three zones according to policy.

### Gate 5 — Persistence and UI
- DATA and UI tests pass.
- Recipe schema/versioning works.
- Active run uses an immutable recipe snapshot.
- Monitoring clearly distinguishes stale/invalid data.

### Gate 6 — Hardware readiness review
This is not granted by software tests. It requires verified equipment documentation, qualified electrical/control engineering review, independent hardware safety functions, and controlled commissioning procedures.

---

## 17. Known open questions

The following must be decided or verified before their related tests can be finalized:

1. Equipment-approved maximum temperature and ramp rate for each zone.
2. HOLD tolerance/deadband, hysteresis, sensor filtering, and control period.
3. Passive cooling model parameters and ambient/floor behavior in the simulator.
4. Timeout action for each step type (fault, abort, skip, or operator intervention).
5. Whether missing zones are allowed in a recipe and how overall completion is calculated.
6. Whether conditions can be reused across runs or repeated within a run.
7. Whether `COOL` condition completion is allowed to complete before the target temperature is reached (baseline: yes, if that completion mode is explicitly selected).
8. PAUSE timer semantics (baseline: step timers freeze).
9. Whether a fault in one zone always requires all-zone heater-off or whether any exceptions are permitted; default safe policy for initial implementation should be all-zone heater-off.
10. Operator authentication/permissions for manual conditions and control commands.

These items must be resolved explicitly; tests must not encode guessed equipment behavior.
