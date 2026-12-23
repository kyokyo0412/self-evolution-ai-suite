# Product design by user task
**Document Revision:** 3

Use the rows that fit the user's goal. A product can fit several rows. Treat the capabilities as candidates and keep explicit exclusions. For each essential task record an entry point, action, expected result, recovery and verification in the current checklist.

For example, define side view relative to the orbital plane. Start above it. Can the user reach the plane, inspect the intended target, then restore the overview with time held fixed? For free orbit, probe horizontal and vertical drags separately. Lock elevation in a test double or replay a failing trace. The vertical test must fail even if the horizontal test passes. A side preset can satisfy a preset-only brief. Do not infer a specific gesture from a destination alone.

| Product | Commonly missed need | State or contract | Acceptance example |
|---|---|---|---|
| Exploratory 3D viewer | Zoom, orbit and return to the overview | Camera state independent of scene and simulation time | Inspect an inner planet from the side, zoom and reset view while simulation time remains fixed. Compare with a run without input. |
| Simulation | Understand and reproduce the modeled behavior | Simulation time, units, parameters and display scale | Derive a signed prediction from the governing constraint. Check motion against an independent reference and compare equal elapsed time at different frame rates. State approximations and visual scaling separately. |
| Game | Learn the goal, recover from loss and replay | Input, rules and session lifecycle | Lose, restart and verify previous session state is cleared. |
| Dashboard | Understand stale, empty and unavailable data | Query state and last successful result | Change a filter while a request is pending and verify stale results cannot overwrite the newer view. |
| Data editor or business workflow | Finish edits after a rejected save | Draft state, authoritative record and retry semantics | Correct invalid input and retry without losing valid values or duplicating the record. |
| Media player | Control playback and recover from interruption | Playback position, readiness and errors | Seek, pause and resume after interruption. Respect passive export when requested. |
| CLI or batch tool | Discover usage and recover from partial failure | Inputs, outputs and exit codes | Run a mixed batch, inspect failures and retry without duplicating completed results. |
| Backend service | Preserve the result across retries | Durable state, acknowledgement and caller contract | Retry after lost acknowledgement and verify the observed result and stored state. |

When selecting a design, trace the hardest essential task through its state owners. For the solar system viewer, keep orbital and spin computation on the simulation clock, transforms in the scene, and orbit, zoom and reset in the camera. Document the intended fidelity and acceptance tolerance. Verify camera behavior independently of animation.

## Motion acceptance

First compare at least two rendered frames at known times against the expected direction. A static frame alone cannot prove motion. Follow an identifiable landmark through the actual input and render path. Hold the camera fixed or account for its transform. Sample away from turning points and below half a revolution per interval, unwrap angles and repeat across the cycle to catch reversals or drift.

For a bicycle moving right on stationary ground with +x right, +y up and counterclockwise rotation positive, rolling without slip requires horizontal contact point velocity `v + R * omega = 0`. Measure hub travel and rim rotation independently. For a stationary trainer or moving road use relative ground speed. Screen coordinates may invert vertical motion.

Check the crank separately during engaged forward pedaling. Derive its signed rate from the specified drivetrain and gear ratio. For an open chain viewed from the same side the sprockets rotate in the same sense. Track each foot contact against its own pedal in a common frame and check opposing crank phase for conventional cranks. Reverse only the crank in a faulty trace. The wheel check should still pass while the drivetrain check fails.
