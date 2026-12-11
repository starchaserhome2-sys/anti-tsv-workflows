---
name: tsv-engineering-handoff
description: Freeze or resume a Six Vessel configuration-observer repair order and hand a scoped, identifiable candidate to TestOps.
---

Use the liaison endpoint to open the configuration-observer case with `open_change` and requirement `config-observer-parity-v1`. Use a stable case ID. Read the approved scope and expected behavior aloud to the developer. A rejection from observer B must leave observer A uncommitted. Confirm which artifact can change and who receives it.

As developer, start with `read_change`. Check the revision and next owner. Use the candidate digest from the work order for a bundled example, or hand the independently prepared local verifier receipt to TestOps for a custom repair. Submit the exact digest with `submit_candidate`. Include the causal hypothesis in your handoff message, for example which event sequence distinguishes the suspected defect.

Give the recipient the case ID, submitted revision and candidate SHA-256. If a connection drops after a write, retry with the same operation ID and identical arguments. On a stale revision, reopen the dossier before deciding whether the work still belongs to you.
