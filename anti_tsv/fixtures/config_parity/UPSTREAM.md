# Source provenance

This fixture uses the observer transaction phases and the fake's original validation-and-commit loop from the uploaded TSV runtime. The paths below are relative to the source checkout.

| Source | SHA-256 and relevant lines |
| --- | --- |
| `tsv-runtime-version 2 codebase/mlqahftss/agentic_engine/src/config/config_service.py` | `fc95cf5f838ceb3b764bb0234a579f2a67fb8d16572ccea061984a183a6e6ab9`, lines 325–371. Validation precedes commits, successful commits are compensated on failure, and publication occurs afterward. |
| `tsv-runtime-version 2 codebase/mlqahftss/agentic_engine/src/tsv_test_kit/fakes/config_service.py` | `7c28ef8af1b6d46263860d87dcac8b6e830d3d47c8a07ac00e1925f56c4d7686`, lines 62–71. The fake interleaves validation and commit with a shared staged map. |
| `tsv-runtime-version 2 codebase/mlqahftss/agentic_engine/src/platform_core/protocols/config.py` | `4885759c33c17006b3abee9c4669a7df6d42da8acf76e41bf34d958feba79905`, lines 24–39. The observer contract declares validation, commit, and compensation callbacks. |
| `tsv-runtime-version 2 codebase/mlqahftss/agentic_engine/src/tsv_test_kit/contracts/test_config_service_contract.py` | `94e14440f2fbf52f4ca8d07eeb4862f9b91d3f94928bbccb9d871786e0ba36bb`, lines 47–69. The shared contract checks one accepting observer. |
| `tsv-runtime-version 2 codebase/mlqahftss/agentic_engine/src/tests/unit/test_config_service.py` | `1fdaeeacf59a9dde3a68f9b5d756c6b0bd6a38b263c4218badf89a0752ba7eae`, lines 71–90 and 147–180. Both services use the shared suite, and the separate production test checks compensation. |
| `tsv-runtime-version 2 codebase/docs/specs/tsv_code_strat.txt` | `2614c8347f32aeb6f9fcff127f04d444b045d60e3e049123dcbe2f81d592547c`, lines 4932–4938. The strategy defines reusable behavioral contracts for both adapters and fakes. |

The fixture replaces native configuration resolution with an explicitly staged in-memory mapping and reduces the exception hierarchy to the relevant types. Its reference preserves the original rollback callback scope. Previously committed observers receive the same detached snapshot in registration order. Validation and commit callbacks each receive their own staged copy.

`fake_config.py` contains the seeded double. `repair.py` is a new demonstration correction scoped to that file. TestOps stages the candidate under the filename `fake_config.py` and runs the original seven `acceptance.py` methods. `capture_contract_traces.py` runs the reference and staged candidate on six scenarios. A payload digest represents the canonical JSON of the mapping at the time the callback starts. `run_suite.py` also compares every event and outcome and records the first differing event in each failing scenario. The original seed observations are bundled in [the replay case](../../../cases/change-review/observations.json).
