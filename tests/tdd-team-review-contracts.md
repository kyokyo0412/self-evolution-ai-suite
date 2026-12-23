# TDD review contracts
**Document Revision:** 1

The current capability is [tdd-team](../.ai-suite/layer3-registry/core/tdd-team.md)
and its declared [specialist guide](../.ai-suite/layer3-registry/core/references/tdd-team/review-guide.md).
The historical filename is retained for compatibility.

Run `python3 tests/tdd_contracts.py workflow` for the scoped instruction and
resource contracts. `tests/test_tdd_contracts.py` removes each required contract
from both documents and proves rejection, after first proving the complete
fixture passes. It also rejects contradictory authority and missing references.

These checks cover known document contracts and fixture exit statuses. Gherkin
files describe acceptance scenarios; syntax linting does not execute an agent or
prove its future behavior. No numeric coverage target, regulatory certification,
simulated expert identity or defect-free guarantee follows from passing them.

The Directional-behavior contract checks Phase 1 conventions, independent
references and signed expectations, the three design counterexamples and
rendered motion evidence in the product guide. The workflow profile reads
both declared guides. Mutation tests remove each required instruction.
These checks cover guidance. Each product must supply its own motion traces.
