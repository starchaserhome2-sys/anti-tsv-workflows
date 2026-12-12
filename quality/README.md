# Test pyramid and architectural fitness functions

The TSV code strategy uses five tiers. Start with the smallest observable discrepancy, then move up to the boundaries where employees, storage and clients exchange work. The automated tests use public fixtures and disposable databases.

| Tier | Implementation | Regression it catches |
| --- | --- | --- |
| 1 · Domain logic | [Receipt tests](../tests/test_qualification.py) and [rehearsal oracle](../tests/test_rehearsal.py) | Duplicating a passing check cannot fill a missing slot. Independent updates can interleave. A changed payload or missing rollback can turn an apparent success into a hold. |
| 2 · Consumer contracts | [Executable fake/reference acceptance suite](../anti_tsv/fixtures/config_parity/acceptance.py) and [trace driver](../anti_tsv/fixtures/config_parity/capture_contract_traces.py) | Run the same observations against the reference, seeded fake and corrected fake. One observer accepting can hide an early commit. A second observer can expose it. |
| 3 · Adapter integration | [SQLite and local TestOps](../tests/test_change.py) and [stdio protocol](../tests/test_protocol.py) | A mismatched revision, missing local receipt, invalid frame or off-role action must produce the expected failure. A fresh connection can resume at the saved revision. |
| 4 · Cross-cutting behavior | [Three hook adapters](../tests/test_hooks.py), journal concurrency and [architecture mutation](../tests/test_fitness.py) | A second writer cannot win the same revision. An interrupted verifier cannot advance the case. Duplicate post events log once and discard private input. A host import introduced into the domain fails a fitness check. |
| 5 · Composition and recovery | [End-to-end stdio test](../tests/test_composition.py), [clean wheel acceptance](wheel_smoke.py) and [native host probes](../hosts/README.md) | Move a case from failed candidate through rework to acceptance, recover it from a fresh process, then conduct a two-arm rehearsal. The installed distribution must supply the fixture, hooks and skills outside the checkout. |

Run all five tiers with `python -m unittest discover -s tests -v`. The [CI workflow](../.github/workflows/verify.yml) additionally builds a wheel and installs it into a fresh environment on Windows and Linux. Native-client probes run separately with the named clients installed.

## Executable design constraints

Run `python quality/fitness.py --json` for gate-level evidence. A failed gate exits nonzero. The following criteria belong to this portfolio release.

| Property | Input and decision |
| --- | --- |
| Runtime boundaries | Walk imports in each runtime module. Reject imports of host entry points from business logic and dependencies outside the standard library and this package. A test deliberately introduces both violations. |
| Archive trace parity | Regenerate the six seed/reference trace pairs from the packaged programs and compare every field with the archived observations. The report includes the archived input digest. |
| Deterministic discovery | Launch each of eight role endpoints twice. Compare the advertised tools and schemas exactly. Opening a catalogue must leave the workflow database absent. |
| Context budget | Limit each role's complete tool descriptors to 8 KiB of compact JSON. The report records bytes and count for each role. This measures discovery payload size. Tool response size is a separate quantity. |
| Skill and schema alignment | Each skill's essential operations must appear in the tool catalogue and instructions. All advertised inputs must have a closed, explicit set of fields. |
| Independent acceptance and recovery | The composition test asserts the known failing and passing results, the handoff recipient at every transition, revision 9 after restart, and a score that remains sealed until judgments are complete. |
| Portable distribution | Build with `python -m pip wheel --no-deps --wheel-dir dist .`. Run `python quality/wheel_smoke.py dist` to install without an index, exercise both workflows, inspect bundled skills, and generate hook configuration for each host. |

The observed 1/7 versus 7/7 acceptance results and 1/6 versus 6/6 trace matches compare two candidate implementations. The [Codex studies with GPT-6.2 Astra](../research/README.md) ask whether a written lesson changes decisions on new incidents. Their session records come from separate model runs.
