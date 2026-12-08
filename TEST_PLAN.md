# PECVD Automation System — Test Plan and Test Specification

**Document:** TEST_PLAN.md
**Version:** 2.0
**Status:** Draft test baseline
**Equipment:** CY-PECVD-T01
**Requirements baseline:** SYSTEM_REQUIREMENTS.md v2.0
**Execution target:** Python unit tests and deterministic simulation
**Hardware testing:** Not yet approved

---

## 1. Purpose

This document defines the verification and validation strategy for the PECVD supervisory automation application.

The objectives are to verify:

- Factory program management.
- Independent three-zone operation.
- Factory command semantics.
- Cross-zone automation.
- Condition and event processing.
- Command validation and confirmation.
- Communication reliability.
- Data persistence.
- Monitoring and user interface behavior.
- Software safety boundaries.

Passing simulation tests does not establish physical equipment safety or authorize hardware operation.

## 2. Test Strategy

### 2.1 Test-Driven Development

New components shall be developed using the following cycle:

1. Define the expected behavior.
2. Write a failing test.
3. Implement the minimum required functionality.
4. Run the test.
5. Refactor the implementation.
6. Run the complete regression suite.

Tests shall not be weakened merely to make an implementation pass.

### 2.2 Test Levels

| Level | Purpose |
|---|---|
| Unit | Verify individual models and components |
| Contract | Verify Device Interface behavior |
| Integration | Verify interactions between components |
| End-to-end | Verify complete simulated automation sessions |
| Regression | Preserve previously implemented behavior |
| Hardware acceptance | Verify approved physical equipment integration |

### 2.3 Test Status

Each test shall have one of the following statuses:

- NOT_IMPLEMENTED
- NOT_RUN
- PASSED
- FAILED
- BLOCKED
- NOT_APPLICABLE

Hardware tests shall remain BLOCKED until the hardware integration gate is approved.

## 3. Test Environment

### 3.1 Development Environment

- Ubuntu Linux.
- Python virtual environment.
- Python unittest framework.
- Git version control.
- Deterministic factory device simulator.

Windows shall be included in deployment compatibility testing.

### 3.2 Regression Baseline

The existing baseline contains 84 passing automated tests.

Baseline commit:

`ea8614c — Establish tested baseline for PECVD automation system`

Development branch:

`feature/cross-zone-automation`

Existing tests shall remain available throughout the architecture migration.

Their successful execution does not establish compatibility with the new factory controller architecture.

### 3.3 Standard Test Fixtures

| Parameter | Simulation fixture |
|---|---|
| Zone identifiers | 1, 2, 3 |
| Initial temperature | 25°C |
| Temperature points | Up to 30 per zone |
| Initial operating mode | STOPPED |
| Initial step | 1 |
| Initial elapsed step time | 0 seconds |
| Initial automation state | IDLE |
| Pressure | Configurable simulated value |
| Clock | Deterministic simulated clock |

Fixture values are not approved physical operating parameters.

### 3.4 Deterministic Time

Tests shall advance an injected clock or use explicit elapsed-time values.

Real sleeps shall not be required for ordinary unit and simulator integration tests.

### 3.5 Numeric Comparisons

Temperature comparisons shall use explicit tolerances where appropriate.

Tests shall distinguish:

- Exact logical boundaries.
- Floating-point numerical tolerances.
- Simulated controller tolerances.
- Verified physical controller tolerances.

### 3.6 Test Case Structure

Each test shall define:

- Unique test identifier.
- Associated requirement identifiers.
- Preconditions.
- Given state.
- When action.
- Then expected result.
- Relevant side effects.

## 4. Architecture and Regression Tests

| Test ID | Scenario | Expected result |
|---|---|---|
| ARCH-001 | Inspect application dependencies | Domain logic does not directly access hardware |
| ARCH-002 | Issue a command from automation | Command passes through Command Manager |
| ARCH-003 | Issue a command from UI | UI uses application services |
| ARCH-004 | Replace simulator implementation | Application uses the same Device Interface contract |
| ARCH-005 | Read pressure | No pressure-control command is generated |
| ARCH-006 | Run existing test suite | Existing regression baseline passes |
| ARCH-007 | Attempt hardware initialization without approval | Hardware mode remains disabled |

**Requirements:** SYS-001–SYS-007, NFR-001, NFR-008, SAFE-011.

## 5. Device Interface Tests

| Test ID | Scenario | Expected result |
|---|---|---|
| DEV-T001 | Read zone measured temperature | Correct PV returned |
| DEV-T002 | Read zone target temperature | Correct SV returned |
| DEV-T003 | Read current step | Correct step identifier returned |
| DEV-T004 | Read elapsed step time | Correct time and units returned |
| DEV-T005 | Read operating mode | Correct factory mode returned |
| DEV-T006 | Read factory program | Complete program returned |
| DEV-T007 | Read pressure | Value, unit, and data quality returned |
| DEV-T008 | Read alarm indicators | Available alarms returned |
| DEV-T009 | Read connection status | Correct connection state returned |
| DEV-T010 | Request Heating | Valid command result returned |
| DEV-T011 | Request Hold | Valid command result returned |
| DEV-T012 | Request Stop | Valid command result returned |
| DEV-T013 | Request step selection | Valid command result returned |
| DEV-T014 | Write a valid program | Write outcome and verification available |
| DEV-T015 | Request global operation | Individual zone results available |
| DEV-T016 | Request unsupported operation | Explicit unsupported-operation result |
| DEV-T017 | Read an invalid zone | Validation error |
| DEV-T018 | Read unavailable data | Data marked unavailable, not fabricated |

**Requirements:** DEV-001–DEV-015, SYS-005, VAL-001, VAL-011.

## 6. Factory Device Simulator Tests

### SIM-001 — Initial state

**Given:** A newly initialized factory simulator.

**When:** Read the device snapshot.

**Then:** Three zones exist, each is STOPPED, each reports its initial temperature, and elapsed step time is zero.

### SIM-002 — Independent programs

**Given:** Different programs assigned to three zones.

**When:** Modify the program of Zone 1.

**Then:** Zone 2 and Zone 3 programs remain unchanged.

### SIM-003 — Simultaneous operation

**Given:** Three valid simulated factory programs.

**When:** Start all three zones and advance simulated time.

**Then:** All zones progress independently.

### SIM-004 — Initial temperature waiting

**Given:** A measured temperature below the configured initial program temperature.

**When:** Start the zone.

**Then:** Step timing remains zero until the configured initial temperature is reached within the simulation tolerance.

### SIM-005 — First step indexing

**Given:** A program containing Temperature1 and Temperature2.

**When:** The first programmed transition begins.

**Then:** The current step is 1.

### SIM-006 — Increasing temperature transition

**Given:** Two consecutive points with increasing temperatures.

**When:** Execute the transition.

**Then:** The simulator follows its documented heating model.

### SIM-007 — Equal temperature transition

**Given:** Two consecutive points with equal temperatures.

**When:** Execute the transition.

**Then:** The simulator maintains the configured temperature for the programmed interval.

### SIM-008 — Passive cooling

**Given:** A descending temperature transition.

**When:** Execute the transition.

**Then:** Simulated heating is disabled and temperature decreases according to the passive cooling model.

### SIM-009 — Zero elapsed time

**Given:** An active simulated zone.

**When:** Advance time by zero seconds.

**Then:** Temperature and elapsed step time remain unchanged.

### SIM-010 — Invalid elapsed time

**Given:** A simulator.

**When:** Advance time by a negative or non-finite value.

**Then:** The operation is rejected without modifying state.

### SIM-011 — Zone isolation

**Given:** All three zones operating.

**When:** Stop Zone 1.

**Then:** Zone 2 and Zone 3 continue their independent simulated programs.

### SIM-012 — Global operation

**Given:** Three available zones.

**When:** Issue global Heating, Hold, or Stop.

**Then:** The corresponding operation is applied to each zone and individual results are available.

### SIM-013 — Power interruption

**Given:** An active simulated session.

**When:** Inject a power interruption and recovery.

**Then:** Simulated execution progress resets and the application does not automatically issue Heating.

### SIM-014 — Zone fault isolation

**Given:** Three active simulated zones.

**When:** Inject a fault in Zone 1.

**Then:** The configured simulation fault policy is applied and the affected zone is identified.

Reported factory zone independence shall not override an approved safety policy.

### SIM-015 — Unverified factory behavior

**Given:** A scenario involving an unverified factory behavior.

**When:** Execute the scenario.

**Then:** The selected simulation policy is explicit and is not presented as confirmed physical behavior.

### SIM-016 — Pressure monitoring

**Given:** A configurable simulated pressure value.

**When:** Change the pressure.

**Then:** The monitoring snapshot changes without generating a heating or pressure-control command.

### SIM-017 — Factory online-edit capability

**Given:** A simulated factory zone executing a program.

**When:** Exercise the factory simulator's configured online-edit capability.

**Then:** Capability and outcome are reported according to the documented simulation policy.

The initial application hardware-write policy remains restricted to stopped zones.

### SIM-018 — Final cooling configuration

**Given:** A program containing a descending final transition.

**When:** The transition begins.

**Then:** Simulated heating is disabled.

Successful program completion shall not be inferred from this transition alone.

**Requirements:** FAC-001–FAC-014, FAC-029, SYS-006, NFR-002.

## 7. Factory Program Management Tests

| Test ID | Scenario | Expected result |
|---|---|---|
| PRG-T001 | Create a valid factory program | Program model created |
| PRG-T002 | Create a 30-point program | Accepted |
| PRG-T003 | Create a 31-point program | Rejected |
| PRG-T004 | Edit a local program | Updated local draft |
| PRG-T005 | Read a factory program | Values preserved |
| PRG-T006 | Save a local program | No Heating command issued |
| PRG-T007 | Update an existing program | New version recorded |
| PRG-T008 | Plot increasing temperatures | Planned heating transition displayed |
| PRG-T009 | Plot equal temperatures | Maintenance interval displayed |
| PRG-T010 | Plot decreasing temperatures | Passive cooling distinguished from a guaranteed ramp |
| PRG-T011 | Compare planned and measured curves | Curves clearly distinguishable |
| PRG-T012 | Write a validated program | No implicit Heating command |
| PRG-T013 | Request write to an operating zone | Rejected under initial hardware policy |
| PRG-T014 | Prepare a factory program write | Existing program backed up |
| PRG-T015 | Write and read back matching values | Write confirmed |
| PRG-T016 | Read back mismatched values | Write not confirmed; starts blocked |
| PRG-T017 | Interrupt a multi-value write | Partial or unknown result recorded |
| PRG-T018 | Attempt start after uncertain write | Start blocked |
| PRG-T019 | Enter invalid temperature or duration | Actionable validation error |
| PRG-T020 | Calculate nominal heating rate | Correct rate for a positive-duration heating transition |
| PRG-T021 | Calculate rate with zero duration | No division-by-zero error |
| PRG-T022 | Use unknown termination encoding | Hardware serialization blocked |
| PRG-T023 | Fail original-program backup | Write blocked |
| PRG-T024 | Reconcile a previously uncertain write | Start remains blocked until verification succeeds |

**Requirements:** PRG-001–PRG-014, VAL-002–VAL-005, VAL-012.

## 8. Factory Command and Control Tests

### CTRL-001 — Heating from stopped state

**Given:** A stopped zone with its initial step selected.

**When:** Heating is requested and confirmed.

**Then:** The zone enters HEATING and begins its factory program.

### CTRL-002 — Hold captures temperature

**Given:** A zone operating at a measured temperature.

**When:** Hold is applied.

**Then:** The simulator maintains the temperature captured when Hold was applied.

### CTRL-003 — Hold freezes timing

**Given:** A zone executing Step 2 with 60 elapsed seconds.

**When:** Apply Hold and advance the clock.

**Then:** Elapsed step time remains 60 seconds.

### CTRL-004 — Heating resumes after Hold

**Given:** A held zone at Step 2 with 60 elapsed seconds.

**When:** Heating is applied.

**Then:** The same step resumes without resetting elapsed time.

### CTRL-005 — Stop resets execution

**Given:** A zone executing Step 4.

**When:** Stop is applied.

**Then:** Execution stops, step selection resets to the initial step, and elapsed time becomes zero.

### CTRL-006 — Heating after Stop

**Given:** A zone previously stopped during Step 4.

**When:** Heating is applied without selecting another step.

**Then:** Execution begins from Step 1.

### CTRL-007 — Select starting step

**Given:** A stopped zone with a valid program.

**When:** Select Step 3.

**Then:** Step 3 is selected and elapsed time is zero.

### CTRL-008 — Start from selected step

**Given:** A stopped zone with Step 3 confirmed as selected.

**When:** Heating is applied.

**Then:** Execution begins from the selected step.

### CTRL-009 — Step selection during Hold

**Given:** A held zone.

**When:** Select another valid step in the simulator.

**Then:** The selected step changes and elapsed step time resets.

Subsequent resume behavior follows an explicit simulation policy until verified.

### CTRL-010 — Step selection during Heating

**Given:** A zone executing a factory program.

**When:** Select another valid step in the simulator.

**Then:** The selected step changes and elapsed step time resets.

Physical transition behavior remains subject to verification.

### CTRL-011 — Global Hold

**Given:** Three executing zones.

**When:** Global Hold is applied.

**Then:** Each zone captures its own temperature and freezes its own timer.

### CTRL-012 — Global Heating after Hold

**Given:** Three held zones.

**When:** Global Heating is applied.

**Then:** Each zone resumes its own interrupted execution.

### CTRL-013 — Global Stop

**Given:** Three operating zones.

**When:** Global Stop is applied.

**Then:** All confirmed stopped zones reset execution progress.

### CTRL-014 — Stop is not completion

**Given:** An executing zone.

**When:** Stop is applied manually.

**Then:** No successful program-completion event is generated.

### CTRL-015 — Hold differs from Stop

**Given:** Two zones with identical execution progress.

**When:** Apply Hold to one and Stop to the other.

**Then:** Hold preserves timing while Stop resets execution.

### CTRL-016 — Invalid step selection

**Given:** A factory program.

**When:** Select a step outside its valid range.

**Then:** The command is rejected without modifying execution.

**Requirements:** FAC-015–FAC-028, FAC-006, DEV-010–DEV-015.

## 9. Condition Engine Tests

| Test ID | Scenario | Expected result |
|---|---|---|
| CON-T001 | Temperature above threshold | True |
| CON-T002 | Temperature below required threshold | False |
| CON-T003 | Temperature exactly at inclusive threshold | True |
| CON-T004 | Temperature at or below threshold | Correct inclusive comparison |
| CON-T005 | Matching step-start event | True |
| CON-T006 | Matching verified step-completion event | True |
| CON-T007 | Matching verified program-completion event | True |
| CON-T008 | Matching factory operating mode | True |
| CON-T009 | Elapsed time below threshold | False |
| CON-T010 | Elapsed time reaches threshold | True |
| CON-T011 | Manual confirmation absent | False |
| CON-T012 | Manual confirmation present | True |
| CON-T013 | AND with all conditions true | True |
| CON-T014 | AND with one condition false | False |
| CON-T015 | OR with one condition true | True |
| CON-T016 | OR with all conditions false | False |
| CON-T017 | Nested AND/OR expressions | Correct Boolean result |
| CON-T018 | Required measurement missing | Condition cannot authorize action |
| CON-T019 | Required measurement stale | Condition cannot authorize action |
| CON-T020 | Required measurement invalid | Condition cannot authorize action |
| CON-T021 | Invalid condition reference | Validation error |
| CON-T022 | Unobservable hardware condition | Profile cannot be armed |

**Requirements:** CON-001–CON-010, EVT-004, AUT-012.

## 10. Event Manager Tests

| Test ID | Scenario | Expected result |
|---|---|---|
| EVT-T001 | Temperature level remains above threshold | Level condition remains true |
| EVT-T002 | Temperature crosses threshold | One crossing event recorded |
| EVT-T003 | Repeated identical snapshots | No duplicate transition event |
| EVT-T004 | Observe a valid step transition | Event includes source and timestamp |
| EVT-T005 | Dependent rule evaluated after event | Retained session event remains available |
| EVT-T006 | Start a new session | Previous session events unavailable |
| EVT-T007 | Connect to an already-running device | No fabricated step-start event |
| EVT-T008 | Manually change a step | No fabricated step-completion event |
| EVT-T009 | Manually stop a zone | No successful completion event |
| EVT-T010 | Simulate power reset | No successful completion event |
| EVT-T011 | Skip observations during disconnection | Missed transition reported as uncertain |
| EVT-T012 | Receive stale snapshot | No automation-triggering event |
| EVT-T013 | Receive ambiguous step transition | No inferred successful completion |
| EVT-T014 | Observe verified program completion | Correct session-scoped event |

**Requirements:** EVT-001–EVT-010.

## 11. Cross-Zone Automation Tests

### AUT-T001 — Temperature-based start

**Given:** A rule requiring a Zone 1 temperature threshold.

**When:** A valid measurement satisfies the condition.

**Then:** Exactly one Heating request is generated for the configured target zone.

### AUT-T002 — Step-based start

**Given:** A rule linking Zone 1 Step 4 started to Zone 3 Heating.

**When:** The verified step-start event occurs.

**Then:** One Heating request is generated for Zone 3.

### AUT-T003 — Conditional Hold

**Given:** Zone 1 is operating and a rule requests Hold when a Zone 2 condition becomes true.

**When:** The condition becomes true.

**Then:** Hold is requested for Zone 1.

### AUT-T004 — Conditional Stop

**Given:** An enabled rule with a Stop action.

**When:** Its condition becomes true.

**Then:** Stop is requested for the correct target zone.

### AUT-T005 — Start from step

**Given:** A valid Start From Step action.

**When:** Its condition becomes true.

**Then:** Step selection is requested first; Heating is requested only after confirmed selection and validation of the resulting state.

### AUT-T006 — Failed step selection

**Given:** A Start From Step action.

**When:** Step selection fails or remains uncertain.

**Then:** Heating is not requested.

### AUT-T007 — One-shot execution

**Given:** A rule whose condition remains true.

**When:** Evaluate the rule repeatedly.

**Then:** Only one action execution occurs per session.

### AUT-T008 — Disabled rule

**Given:** A disabled rule with a satisfied condition.

**When:** Evaluate the profile.

**Then:** No action is generated.

### AUT-T009 — Independent rules

**Given:** Multiple non-conflicting rules.

**When:** Their conditions become true.

**Then:** Each valid rule executes independently.

### AUT-T010 — Conflicting commands

**Given:** Two rules requesting incompatible operations for the same zone.

**When:** Both become eligible.

**Then:** The conflict is detected and conflicting actions are blocked.

### AUT-T011 — Stop priority

**Given:** Pending Heating and Stop requests for the same zone.

**When:** Command arbitration occurs.

**Then:** Stop takes priority and Heating is inhibited.

### AUT-T012 — Manual Stop inhibits restart

**Given:** An armed profile containing a Heating rule.

**When:** The operator stops its target zone.

**Then:** Automation cannot restart that zone without explicit authorization.

### AUT-T013 — Automation not armed

**Given:** A valid but unarmed profile.

**When:** A condition becomes true.

**Then:** No automatic command is issued.

### AUT-T014 — Explicit arming

**Given:** A validated profile and valid device state.

**When:** The operator explicitly arms automation.

**Then:** The session becomes eligible to execute its rules.

### AUT-T015 — Compound dependency

**Given:** A rule requiring conditions from two different zones.

**When:** Only one AND condition is satisfied.

**Then:** No action occurs until both conditions are satisfied.

### AUT-T016 — Multiple actions

**Given:** A rule containing multiple actions.

**When:** One action succeeds and another fails.

**Then:** Each result is tracked separately and the rule is not reported as fully successful.

### AUT-T017 — Immutable session profile

**Given:** An active automation session.

**When:** The saved profile is edited.

**Then:** The active session retains its original version.

### AUT-T018 — Unobservable completion

**Given:** A profile requiring an unavailable program-completion signal.

**When:** Attempt to arm the profile in hardware mode.

**Then:** Arming is rejected.

### AUT-T019 — Reconnection

**Given:** A suspended session following communication loss.

**When:** Communication returns.

**Then:** No automatic Heating or rule execution occurs before reconciliation and explicit rearming.

### AUT-T020 — Application restart

**Given:** A previously active session.

**When:** Restart the application.

**Then:** The application does not automatically resume automation.

### AUT-T021 — Concurrent zone monitoring

**Given:** Three zones operating simultaneously.

**When:** Process their snapshots.

**Then:** Conditions use the correct source zone and valid observation data.

### AUT-T022 — Session completion

**Given:** All zones report STOPPED without verified completion evidence.

**When:** Evaluate the session state.

**Then:** The session is not automatically marked COMPLETED.

### AUT-T023 — Initial actions

**Given:** A validated profile containing initial actions.

**When:** The operator explicitly starts an authorized session.

**Then:** Initial actions are validated, tracked, and executed through Command Manager.

**Requirements:** AUT-001–AUT-012, CON-009–CON-010, CMD-009, SAFE-006–SAFE-009.

## 12. Validation Tests

| Test ID | Scenario | Expected result |
|---|---|---|
| VAL-T001 | Zone identifier outside 1–3 | Rejected |
| VAL-T002 | Non-finite temperature | Rejected |
| VAL-T003 | Temperature above configured limit | Rejected |
| VAL-T004 | Temperature below configured limit | Rejected |
| VAL-T005 | Duplicate point number | Rejected |
| VAL-T006 | Invalid point number | Rejected |
| VAL-T007 | Invalid duration | Rejected |
| VAL-T008 | Missing referenced zone | Rejected |
| VAL-T009 | Missing referenced step | Rejected |
| VAL-T010 | Malformed condition | Rejected |
| VAL-T011 | Duplicate rule identifier | Rejected |
| VAL-T012 | Detectable circular dependency | Rejected or explicitly reported |
| VAL-T013 | Conflicting rule actions | Reported |
| VAL-T014 | Unsupported factory command | Rejected |
| VAL-T015 | Multiple validation errors | Affected fields identified |
| VAL-T016 | Missing verified hardware limits | Hardware operation blocked |
| VAL-T017 | Unknown factory duration semantics | Hardware serialization blocked |
| VAL-T018 | Valid program and profile | Accepted |
| VAL-T019 | Incomplete hardware capability configuration | Hardware arming rejected |

**Requirements:** VAL-001–VAL-012, PRG-014, AUT-012.

## 13. Command Manager Tests

| Test ID | Scenario | Expected result |
|---|---|---|
| CMD-T001 | Create multiple commands | Unique identifiers |
| CMD-T002 | Submit invalid command | No transmission |
| CMD-T003 | Submit valid command | Request logged |
| CMD-T004 | Receive verified confirmation | CONFIRMED |
| CMD-T005 | Receive explicit rejection | REJECTED |
| CMD-T006 | Receive definite execution failure | FAILED |
| CMD-T007 | Lose response after transmission | UNKNOWN |
| CMD-T008 | Transport accepts command | Not automatically CONFIRMED |
| CMD-T009 | Readback contradicts requested state | Not confirmed |
| CMD-T010 | Unknown command outcome | Reconciliation required |
| CMD-T011 | Timeout after state-changing command | No blind retry |
| CMD-T012 | Stop conflicts with Heating | Stop prioritized |
| CMD-T013 | Global command succeeds for all zones | All individual results recorded |
| CMD-T014 | Global command partially succeeds | Partial success reported |
| CMD-T015 | Required device data stale | Ordinary state-changing command blocked |
| CMD-T016 | Protective command path unavailable | Failure or uncertainty reported |
| CMD-T017 | Duplicate action submission | Duplicate transmission prevented |
| CMD-T018 | Pending command interrupted by disconnect | Outcome remains uncertain until reconciled |

**Requirements:** CMD-001–CMD-012.

## 14. Communication Reliability Tests

| Test ID | Scenario | Expected result |
|---|---|---|
| COMM-001 | Connect successfully | CONNECTED |
| COMM-002 | Connection attempt fails | DISCONNECTED and diagnostic available |
| COMM-003 | Device response becomes delayed | Data quality updated |
| COMM-004 | Required snapshot expires | Marked stale |
| COMM-005 | Receive malformed response | Rejected without fabricated values |
| COMM-006 | Lose connection during monitoring | Communication alarm raised |
| COMM-007 | Lose connection during automation | New automatic actions suspended |
| COMM-008 | Lose connection during command execution | Command outcome tracked as uncertain |
| COMM-009 | Reconnect to changed device state | State reconciliation required |
| COMM-010 | Reconnect to unchanged device state | No automatic restart |
| COMM-011 | Receive partial snapshot | Missing fields marked unavailable |
| COMM-012 | Receive out-of-order observation | Stale observation cannot authorize action |
| COMM-013 | Connect to incompatible device | Unsupported capabilities reported |
| COMM-014 | Simulate communication interruption | Application does not claim heaters stopped |

**Requirements:** DEV-009, EVT-004, EVT-010, CMD-007, CMD-012, SAFE-004–SAFE-008.

## 15. Safety Boundary Tests

| Test ID | Scenario | Expected result |
|---|---|---|
| SAFE-T001 | Inspect available application commands | No direct heater-power operation |
| SAFE-T002 | Attempt unsupported interlock override | Operation rejected |
| SAFE-T003 | Lose communication | New automation actions suspended |
| SAFE-T004 | Lose required temperature measurement | Dependent automation blocked |
| SAFE-T005 | Detect uncertain equipment state | Heating request blocked |
| SAFE-T006 | Restart application | No automatic Heating |
| SAFE-T007 | Acknowledge a fault | No automatic restart |
| SAFE-T008 | Reconnect after failure | Explicit reconciliation and rearming required |
| SAFE-T009 | Enter simulation mode | Simulation clearly identified |
| SAFE-T010 | Request unapproved hardware mode | Hardware initialization blocked |
| SAFE-T011 | Configure unverified physical limits | Hardware operation blocked |
| SAFE-T012 | Protective action remains unconfirmed | No false safe-state claim |
| SAFE-T013 | Receive a zone fault | Alarm identifies affected zone |
| SAFE-T014 | Stop request cannot reach device | Operator informed that Stop is unconfirmed |
| SAFE-T015 | UI becomes unavailable | No claim that UI provides independent equipment protection |
| SAFE-T016 | Review physical safety boundaries | Desktop application not classified as emergency-stop system |

**Requirements:** SAFE-001–SAFE-013, NFR-007.

These tests verify application behavior, not independent hardware protection.

## 16. Persistence Tests

| Test ID | Scenario | Expected result |
|---|---|---|
| DATA-T001 | Save and load a factory program | Equivalent validated model |
| DATA-T002 | Save and load an automation profile | Equivalent validated model |
| DATA-T003 | Inspect serialized data | Schema version present |
| DATA-T004 | Interrupt a local file write | Existing valid data preserved |
| DATA-T005 | Load malformed data | Rejected with error |
| DATA-T006 | Load unsupported schema version | Compatibility error |
| DATA-T007 | Edit saved active profile | Session snapshot unchanged |
| DATA-T008 | Record process history | Program and profile versions included |
| DATA-T009 | Load invalid references | Rejected |
| DATA-T010 | Save program without device connection | Local save only |
| DATA-T011 | Simulate storage failure | Error reported without claiming success |
| DATA-T012 | Load incompatible equipment profile | Hardware use blocked |

**Requirements:** DATA-001–DATA-008, PRG-002, PRG-005, PRG-008, AUT-011.

## 17. Monitoring and Logging Tests

| Test ID | Scenario | Expected result |
|---|---|---|
| MON-001 | Read all zone snapshots | PV, SV, step, mode, and elapsed time available |
| MON-002 | Read pressure | Value displayed in pascals |
| MON-003 | Receive stale temperature | Stale indicator and timestamp displayed |
| MON-004 | Receive missing temperature | Unavailable value displayed |
| MON-005 | Observe mode change | History record created |
| MON-006 | Observe step transition | History record created |
| MON-007 | Evaluate automation rule | Evaluation outcome recorded |
| MON-008 | Execute manual command | Command source recorded |
| MON-009 | Confirm or reject command | Outcome recorded |
| MON-010 | Modify program | Versioned change recorded |
| MON-011 | Lose and restore communication | Both events recorded |
| MON-012 | Detect fault and acknowledge it | Separate records created |
| MON-013 | Inspect active session | Correct profile and program versions shown |
| MON-014 | Compare planned and measured data | Data sources distinguishable |
| MON-015 | Receive unsupported alarm field | Field marked unavailable |
| MON-016 | Inspect pending and completed actions | Accurate command states displayed |

**Requirements:** SYSTEM_REQUIREMENTS.md Section 13, CMD-003–CMD-004, NFR-005.

## 18. User Interface Tests

| Test ID | Scenario | Expected result |
|---|---|---|
| UI-T001 | Open dashboard | Three zones displayed |
| UI-T002 | Update temperature snapshot | PV and SV updated |
| UI-T003 | Update step snapshot | Step and elapsed time updated |
| UI-T004 | Open Program Editor | Temperature and time fields available |
| UI-T005 | Open Automation Editor | Conditions and actions configurable |
| UI-T006 | Display temperature curves | Planned and measured curves distinguishable |
| UI-T007 | Request individual command | Correct zone targeted |
| UI-T008 | Request global command | Global operation clearly identified |
| UI-T009 | Display pressure | Read-only value |
| UI-T010 | Lose communication | Visible connection warning |
| UI-T011 | Receive command failure | Failure displayed |
| UI-T012 | Request significant state change | Required confirmation displayed |
| UI-T013 | Attempt unsupported operation | Control disabled or operation rejected |
| UI-T014 | Switch execution mode | Mode clearly identified |
| UI-T015 | Enter invalid program | Validation errors displayed |
| UI-T016 | Delay device response | UI remains responsive |
| UI-T017 | Display partial global command result | Individual zone outcomes visible |
| UI-T018 | Display HEATING factory mode | Not misrepresented as confirmed heater power |

**Requirements:** UI-001–UI-014, NFR-006–NFR-007.

## 19. Integration Tests

### INT-001 — Device Interface and simulator

**Given:** A factory simulator implementing the Device Interface.

**When:** Read snapshots and issue supported commands.

**Then:** The interface contract is satisfied.

### INT-002 — Program Manager and validation

**Given:** A malformed factory program.

**When:** Attempt to save or prepare a device write.

**Then:** Validation rejects the invalid program before device transmission.

### INT-003 — Program write verification

**Given:** A stopped simulated zone and a validated program.

**When:** Write and read back the program.

**Then:** The operation is confirmed only when values match.

### INT-004 — Condition Engine and Event Manager

**Given:** A session-scoped step event.

**When:** Evaluate a dependent rule.

**Then:** The correct event is available to the Condition Engine.

### INT-005 — Automation and Command Manager

**Given:** An armed profile with a satisfied condition.

**When:** Execute automation.

**Then:** The action is validated, submitted, and tracked through Command Manager.

### INT-006 — Monitoring and automation

**Given:** Valid measurements from three zones.

**When:** Evaluate cross-zone dependencies.

**Then:** Each rule uses the correct source data.

### INT-007 — Communication loss and pending commands

**Given:** A command awaiting confirmation.

**When:** Communication is interrupted.

**Then:** Automation suspends and the command outcome remains uncertain.

### INT-008 — Manual Stop and automation

**Given:** An armed profile that could start Zone 2.

**When:** The operator stops Zone 2.

**Then:** Subsequent automatic start requests are inhibited.

### INT-009 — Program versions and session history

**Given:** A versioned factory program and automation profile.

**When:** Start a session and record actions.

**Then:** History references the correct versions.

### INT-010 — Partial global command result

**Given:** A simulated failure affecting one zone.

**When:** Execute a global command.

**Then:** Successful and failed zone results are distinguishable.

### INT-011 — Fault and recovery

**Given:** An automation session with a required data source failure.

**When:** Restore the source and acknowledge the fault.

**Then:** Automation remains inhibited until recovery checks and explicit rearming.

### INT-012 — UI and application services

**Given:** An operator action in the UI.

**When:** Submit the operation.

**Then:** The UI uses application services without direct register access.

### INT-013 — Program write interruption

**Given:** A multi-value program write in progress.

**When:** Inject communication failure.

**Then:** The program state is marked uncertain and subsequent starts are blocked.

### INT-014 — Concurrent rule conflict

**Given:** Multiple eligible rules targeting the same zone.

**When:** Evaluate the rules in one automation cycle.

**Then:** Conflicts are resolved or blocked before incompatible commands are transmitted.

## 20. End-to-End Simulation Tests

### E2E-001 — Independent simultaneous operation

**Given:** Three validated factory programs.

**When:** Start all three simulated zones.

**Then:** Each executes independently without unintended cross-zone interference.

### E2E-002 — Sequential cross-zone operation

**Given:** Zone 1 starts first, Zone 2 depends on a Zone 1 event, and Zone 3 depends on a Zone 2 event.

**When:** Run the simulated session.

**Then:** Commands occur in the expected order and each rule executes once.

### E2E-003 — Cross-zone step dependency

**Given:** A rule linking Zone 1 Step 4 started to Zone 3 Heating.

**When:** Zone 1 reaches the verified simulated event.

**Then:** Zone 3 receives exactly one Heating request.

### E2E-004 — Conditional Hold and resume

**Given:** Zone 1 is operating and two rules control its Hold and Heating actions.

**When:** The corresponding Zone 2 conditions occur.

**Then:** Zone 1 pauses and resumes its step timer correctly.

### E2E-005 — Start from selected step

**Given:** A stopped target zone and a valid Start From Step rule.

**When:** The trigger occurs.

**Then:** Step selection is confirmed before Heating is requested.

### E2E-006 — Global Stop

**Given:** Three active simulated zones.

**When:** The operator requests global Stop.

**Then:** Confirmed stopped zones reset and no automatic restart occurs.

### E2E-007 — Communication interruption

**Given:** An active cross-zone automation session.

**When:** Disconnect and reconnect the simulator.

**Then:** Automation suspends, state is reconciled, and no automatic restart occurs.

### E2E-008 — Program editing workflow

**Given:** A stopped simulated zone.

**When:** Read, edit, validate, back up, write, and verify its program.

**Then:** The new version is available without implicitly starting Heating.

### E2E-009 — Invalid program

**Given:** A program violating configured simulation limits.

**When:** Attempt to prepare a run.

**Then:** Validation prevents execution.

### E2E-010 — Uncertain program write

**Given:** A program write interrupted by a simulated communication failure.

**When:** Attempt to start the affected zone.

**Then:** Start is blocked until the program state is reconciled.

### E2E-011 — Manual intervention

**Given:** An active automation session.

**When:** The operator stops a target zone.

**Then:** Automation respects the manual Stop and does not restart the zone.

### E2E-012 — Application restart

**Given:** A previously active simulated session.

**When:** Restart the application.

**Then:** Stored programs remain available but automation does not automatically resume.

### E2E-013 — Uncertain completion

**Given:** All participating zones report STOPPED without reliable completion evidence.

**When:** Evaluate overall session completion.

**Then:** The session is not incorrectly marked successful.

## 21. Hardware Acceptance Test Register

All tests in this section are initially BLOCKED.

These entries identify verification objectives only. They are not instructions for operating, modifying, or deliberately faulting physical equipment.

Approved procedures shall be developed with the manufacturer or qualified engineering personnel.

| Test ID | Verification objective |
|---|---|
| HAT-001 | Verify equipment identity |
| HAT-002 | Verify controller and PLC models |
| HAT-003 | Verify communication protocol |
| HAT-004 | Verify register and command mapping |
| HAT-005 | Validate read-only temperature monitoring |
| HAT-006 | Validate pressure monitoring |
| HAT-007 | Verify current step and timer semantics |
| HAT-008 | Verify factory program read capability |
| HAT-009 | Verify approved program-write and readback capability |
| HAT-010 | Verify Heating command semantics |
| HAT-011 | Verify Hold and resume semantics |
| HAT-012 | Verify Stop and reset semantics |
| HAT-013 | Verify step-selection behavior |
| HAT-014 | Verify global command behavior |
| HAT-015 | Verify program termination and unused point encoding |
| HAT-016 | Verify zero-duration semantics |
| HAT-017 | Verify target-not-reached behavior |
| HAT-018 | Verify passive cooling completion behavior |
| HAT-019 | Verify natural completion detection |
| HAT-020 | Verify approved temperature and ramp-rate limits |
| HAT-021 | Verify sensor failure protection |
| HAT-022 | Verify independent over-temperature protection |
| HAT-023 | Verify communication-loss behavior |
| HAT-024 | Verify power recovery and data retention |
| HAT-025 | Verify emergency-stop and interlock design |
| HAT-026 | Verify approved cross-zone automation |
| HAT-027 | Verify command confirmation and reconciliation |
| HAT-028 | Verify factory online-edit semantics |
| HAT-029 | Verify Windows deployment compatibility |
| HAT-030 | Complete qualified engineering acceptance review |

## 22. Non-Functional Tests

| Test ID | Scenario | Expected result |
|---|---|---|
| NFR-T001 | Inspect architecture dependencies | Required separation maintained |
| NFR-T002 | Repeat identical simulated session | Deterministic results |
| NFR-T003 | Exercise state transitions | Invalid transitions rejected |
| NFR-T004 | Review core interfaces | Type annotations present |
| NFR-T005 | Inject application errors | Actionable diagnostics |
| NFR-T006 | Delay device communication | UI remains responsive |
| NFR-T007 | Review safety architecture | No dependency on UI for physical protection |
| NFR-T008 | Run legacy regression suite | Baseline remains passing |
| NFR-T009 | Install and run on supported Windows environment | Application operates correctly |
| NFR-T010 | Review requirements coverage | Requirements mapped to verification cases |

Performance thresholds and supported Windows versions shall be defined before deployment acceptance.

## 23. Requirements Traceability Matrix

| Requirement group | Verification group |
|---|---|
| FAC-001–FAC-014 | SIM, HAT |
| FAC-015–FAC-028 | CTRL, HAT |
| FAC-029 | SIM-013, HAT-024 |
| SYS-001–SYS-007 | ARCH, DEV, INT |
| DEV-001–DEV-015 | DEV-T001–DEV-T018, HAT |
| PRG-001–PRG-014 | PRG, VAL, INT, E2E |
| CON-001–CON-010 | CON, AUT |
| AUT-001–AUT-012 | AUT, INT, E2E |
| EVT-001–EVT-010 | EVT, INT |
| CMD-001–CMD-012 | CMD, COMM, INT |
| VAL-001–VAL-012 | VAL, PRG |
| Monitoring requirements | MON, UI |
| SAFE-001–SAFE-013 | SAFE, COMM, HAT |
| DATA-001–DATA-008 | DATA, INT |
| UI-001–UI-014 | UI |
| NFR-001–NFR-010 | NFR, ARCH |

This matrix provides initial group-level traceability.

Individual requirement-to-test mappings shall be maintained as executable tests are implemented.

A requirement shall not be marked verified solely because it appears in this matrix.

## 24. Release Gates

### Gate 0 — Regression Baseline

- Existing 84-test baseline passes.
- Requirements and test plan reviewed.
- No unintended changes to existing modules.

### Gate 1 — Device Interface and Factory Simulator

- Device contract tests pass.
- Factory command semantics pass.
- Three-zone independence verified.
- Simulation assumptions documented.

### Gate 2 — Factory Program Management

- Program model tests pass.
- Validation tests pass.
- Program versioning and persistence pass.
- Simulated write verification passes.

### Gate 3 — Cross-Zone Automation

- Condition tests pass.
- Event tests pass.
- Automation tests pass.
- Duplicate and conflicting actions handled correctly.

### Gate 4 — Reliability and Safety Boundaries

- Command Manager tests pass.
- Communication failure tests pass.
- Unknown command outcomes handled correctly.
- Automatic restart prevention verified.
- Application safety boundaries verified.

### Gate 5 — Monitoring and User Interface

- Monitoring tests pass.
- Persistence tests pass.
- UI tests pass.
- End-to-end simulation scenarios pass.

### Gate 6 — Hardware Readiness

Requires:

- Verified controller documentation.
- Verified communication capabilities.
- Verified equipment operating limits.
- Verified independent safety protections.
- Approved hardware integration procedures.
- Qualified engineering review.

Software test success alone cannot satisfy this gate.

### Gate 7 — Hardware Acceptance and Deployment

- Applicable approved hardware acceptance tests pass.
- Windows deployment verified.
- Operator documentation completed.
- Outstanding safety-critical issues resolved.
- Formal equipment operation approval obtained.

## 25. Open Technical Questions

The following items remain unresolved and shall be tracked against SYSTEM_REQUIREMENTS.md:

| Requirement question | Related verification |
|---|---|
| TBD-001 | HAT-002 |
| TBD-002 | HAT-003 |
| TBD-003 | HAT-004 |
| TBD-004 | HAT-008, HAT-009 |
| TBD-005 | HAT-015 |
| TBD-006 | HAT-016 |
| TBD-007 | HAT-017 |
| TBD-008 | HAT-018 |
| TBD-009 | HAT-019 |
| TBD-010 | HAT-020 |
| TBD-011 | HAT-021 |
| TBD-012 | HAT-022 |
| TBD-013 | HAT-023 |
| TBD-014 | HAT-024 |
| TBD-015 | HAT-024 |
| TBD-016 | HAT-013 |
| TBD-017 | HAT-007, HAT-010 |
| TBD-018 | HAT-027 |
| TBD-019 | HAT-009, HAT-028 |
| TBD-020 | Future permissions and retention acceptance tests |

Unknown physical behavior shall not be converted into an assumed hardware requirement.

## 26. Test Execution

Activate the development environment:

```bash
source .venv/bin/activate
```

Run the complete automated test suite:

```bash
python -m unittest discover -s tests -v
```

Check Git changes:

```bash
git status --short
git diff --check
```

New test modules shall be introduced incrementally during implementation.

The number of passing tests shall be recorded from actual test execution, not estimated from this document.

## 27. Test Completion Criteria

A simulation milestone is complete when:

- All applicable implemented tests pass.
- No unexplained regression exists.
- Critical requirements have executable verification cases.
- Known limitations are documented.
- Unverified physical behavior remains explicitly identified.
- Hardware operation remains disabled until separately approved.

---

**End of document**