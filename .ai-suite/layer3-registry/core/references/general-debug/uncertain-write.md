# Diagnosing an interrupted write
**Document Revision:** 1

A client submits a change and times out. The operator needs to know whether the requested effect happened once. Start with a read scoped to the logical operation and its intended destination. Check how retries are identified and whether the observed store covers all attempts through their terminal state. A missing entry in a lagging replica leaves the outcome open.

| Observation | Decision and evidence to carry forward |
|---|---|
| The authoritative history shows every attempt terminated before applying the change. | Report zero effects. Recovery may submit the change within the caller's authorization once no attempt is still queued. |
| The history links one durable effect to the operation but the client timed out. | Report the committed revision. Verify the caller can read the result. Replaying a write could duplicate its effect. The timing alone leaves the exact cause of the lost acknowledgement open. |
| Two distinct durable effects belong to the same logical operation. | Preserve both identifiers. Hand the developer the violated invariant and a restart or retry case that demonstrates it. Reconciliation requires knowing which downstream effects can be reversed. |
| Only a gateway receipt survives. | Report acceptance and unknown completion. Seek the owner's commit history or a consistent snapshot that distinguishes this operation from another writer. Defer replay while a prior attempt could still take effect. |

A visible final value can conceal two writes that set the same value or emitted two notifications. Verify the effect the user cares about. For a handoff, name the logical operation, observed state, evidence source and coverage limit. A useful regression interrupts acknowledgement after commit and checks the number of durable effects through the normal retry path. A useful deployment check inspects that same state after restart.
