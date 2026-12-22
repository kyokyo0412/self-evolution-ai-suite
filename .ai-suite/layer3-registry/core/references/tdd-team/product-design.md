# Product design by user task
**Document Revision:** 2

Use the rows that fit the user's goal. A product can fit several rows. Treat the capabilities as candidates and keep explicit exclusions. For each essential task record an entry point, action, expected result, recovery and verification in the current checklist.

For example, define side view relative to the orbital plane. Start above it. Can the user reach the plane, inspect the intended target, then restore the overview with time held fixed? For free orbit, probe horizontal and vertical drags separately. Lock elevation in a test double or replay a failing trace. The vertical test must fail even if the horizontal test passes. A side preset can satisfy a preset-only brief. Do not infer a specific gesture from a destination alone.

| Product | Commonly missed need | State or contract | Acceptance example |
|---|---|---|---|
| Exploratory 3D viewer | Zoom, orbit and return to the overview | Camera state independent of scene and simulation time | Inspect an inner planet from the side, zoom and reset view while simulation time remains fixed. Compare with a run without input. |
| Simulation | Understand and reproduce the modeled behavior | Simulation time, units, parameters and display scale | Check motion against an independent reference and compare equal elapsed time at different frame rates. State approximations and visual scaling separately. |
| Game | Learn the goal, recover from loss and replay | Input, rules and session lifecycle | Lose, restart and verify previous session state is cleared. |
| Dashboard | Understand stale, empty and unavailable data | Query state and last successful result | Change a filter while a request is pending and verify stale results cannot overwrite the newer view. |
| Data editor or business workflow | Finish edits after a rejected save | Draft state, authoritative record and retry semantics | Correct invalid input and retry without losing valid values or duplicating the record. |
| Media player | Control playback and recover from interruption | Playback position, readiness and errors | Seek, pause and resume after interruption. Respect passive export when requested. |
| CLI or batch tool | Discover usage and recover from partial failure | Inputs, outputs and exit codes | Run a mixed batch, inspect failures and retry without duplicating completed results. |
| Backend service | Preserve the result across retries | Durable state, acknowledgement and caller contract | Retry after lost acknowledgement and verify the observed result and stored state. |

When selecting a design, trace the hardest essential task through its state owners. For the solar system viewer, keep orbital and spin computation on the simulation clock, transforms in the scene, and orbit, zoom and reset in the camera. Document the intended fidelity and acceptance tolerance. Verify camera behavior independently of animation.
