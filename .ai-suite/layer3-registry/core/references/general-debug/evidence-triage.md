# Evidence triage for system debugging
**Document Revision:** 2

## Work one decision at a time

1. State what failed and who observed it. Pick one affected operation and a comparable healthy operation. Record their IDs, endpoint or host, deployed revision and time window. Note differences in load, configuration or topology before treating the healthy case as a control.
2. Trace the affected operation to the first component where its behavior differs. A downstream error or a noisy event may be an effect. Align clocks using an event visible at both ends or keep the ordering uncertain. When source and runtime disagree, establish the deployed revision before explaining runtime behavior from code.
3. Write the strongest two explanations. For each, predict what the same read-only check would show. Prefer the smallest check with different predictions. Record its source, scope and result. Missing data counts as negative evidence only when that source covers the relevant target, event type and interval.
4. Update the conclusion. If a check is blocked, use an independent observation that can answer the same question. Report the remaining uncertainty and one decisive next check when both explanations still fit. Verify any authorized change through the affected caller and record the resulting state.

| Decision to make | Explanation A and prediction | Explanation B and prediction | Next observation |
|---|---|---|---|
| Find where a failed request stopped | Routing sent the request to the wrong worker. The dispatcher records a different destination from a comparable success. | The correct worker received it and stalled. Both requests have the same destination, but only the successful worker trace completes. | Correlate the dispatch and worker records for the two operation IDs. |

## Worked cases

- **A nearby error belongs to another request.** A client times out and a database alarm occurs in the same minute. The alarm belongs to a different worker. The failing request has a dispatch record and a worker acknowledgement but no completion. A comparable request completes on that worker. Keep database failure and worker delay open until a check scoped to the actual request distinguishes them. Report the missing completion with its coverage limits.
- **The error count is zero.** The collector stopped ingesting before the incident. Zero observed errors in that window says nothing about component health. Inspect an upstream or downstream event stream with verified coverage. If none is available, report an undetermined cause and name the interval and operation to retrieve.
- **The local code contradicts a trace.** The trace is from an older deployment and the clock offset is unknown. Match build identity and correlate a shared event before merging observations. A new source implementation cannot explain what a different deployed revision executed.
- **A trace explains part of a slow request.** Two samples show the request waiting for a connection. Healthy requests usually acquire one immediately. This supports the observation of pool contention. Its contribution to the total latency is provisional while the subsequent query duration is unknown. Retrieve the acquisition and query timestamps for that request to compare their durations before choosing a repair.

For callers, keep the handoff to the observed state, evidence reference and coverage, remaining alternative, and next check. Let the domain skill choose commands and interpret its subsystem. Use the caller's authorization and existing read-only and restoration limits.
