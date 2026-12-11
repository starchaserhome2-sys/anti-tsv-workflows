# Change review · When the test fake gives the wrong answer

**Work order.** A configuration service is changing how it distributes an update to observers. The real adapter validates the participating observers before committing. An engineer has submitted a test fake meant to represent that contract. TestOps must decide whether the team can rely on this fake to qualify subsequent changes.

**Your seat.** You are the independent reviewer. You can return the candidate, specify what evidence is missing, or recommend acceptance to the release owner. The implementer cannot certify their own fix. The observations supplied here come from a synthetic fixture with two local Python implementations. No production service or employee data is involved.

## Examine one decision

Open the `accepted-two` entry. Both calls returned normally. The reference's first two events validated the two observers. The candidate's second event committed the first observer. The second validation had yet to occur. The fake therefore models a different ordering guarantee, even when every participant ultimately agrees. In `isolated-validation`, the outcome and event labels look alike, but one observer sees different configuration bytes. The payload digests let a reviewer detect that difference without exposing the payload. [Recorded observations](observations.json)

| Public case | Contract issue exposed by the fixture |
| --- | --- |
| `accepted-two` | Validation and commit are interleaved. |
| `reject-first` | The fake performs extra work after a rejection. |
| `commit-fault-one` | The exception reported to the caller differs. |
| `commit-fault-after-write` | The observable sequence diverges after a partial commit. |
| `isolated-validation` | Payload isolation differs. |
| `single-success` | The two observed behaviors agree. |

**Disposition: return for rework.** Only one of six case pairs agrees on the observed outcome and complete ordered events. Package the `accepted-two` trace as the engineer's first repair example. The acceptance test for the repair should exercise independent inputs, including rejection and compensation, and check that the reference implementation is unchanged.

## Reproduce the comparison

Run `python cases/change-review/replay.py` from the repository root. It reads the adjacent JSON and compares the reported outcomes, then the ordered event phases, actors and payload digests. The archive fixture produced these observations on 11 December 2026. Their SHA-256 is `bc832bd045717fb6a0ddbe0b13a047eb6aa25dd46092949a5f9cd6e50d81cfbf`. Run `python quality/fitness.py --json` to regenerate all six pairs with the bundled reference and seed fake and compare every field.

This is one seeded adapter change with six related cases. The result demonstrates the information a reviewer loses by comparing only outcomes. It measures neither the productivity of an engineering team nor the learning ability of a model.
