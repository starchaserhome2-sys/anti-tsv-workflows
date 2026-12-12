# Engineering handoff and repair qualification

The original TSV problem was a disagreement between a configuration service and its test fake. The repair scope is one file, `fake_config.py`. The requirements liaison pins that scope and the verifier at dispatch. The developer submits the SHA-256 of the candidate bytes. TestOps compares observable behavior with the reference. A reviewer can return a reasoned recommendation, and the change owner controls the disposition. [Archive provenance](../anti_tsv/fixtures/config_parity/UPSTREAM.md)

```mermaid
flowchart LR
  A[Open work order] --> B[Submitted candidate]
  B --> C{TestOps receipt}
  C -->|Evidence missing| T[Unresolved]
  T -->|TestOps retries| C
  C -->|Failed or verified| R[Review recommendation]
  R --> O{Owner decision}
  O -->|Return for rework| B
  O -->|Accept qualifying revision| D[Accepted dossier]
  D --> L[TestOps rehearsal]
```

## Decisions in the public implementation

The [Codex app-server driver](../hosts/check_codex.py) exercises the five repair roles with scripted inputs. At the final handoff a facilitator can open a study from the accepted repair. Two fresh Codex reviewers, configured for GPT-6.2 Astra in the published studies, then receive their own review packets and submit decisions. [Model settings and judgments](README.md)

| Design question | Implementation and trade-off |
| --- | --- |
| What travels through MCP? | Identifiers, candidate hashes, outcomes, differences and a bounded history. A custom candidate is qualified with the local TestOps CLI before its digest is used over MCP. That CLI executes trusted Python with the local operator's permissions. |
| Who owns the evidence? | The verifier regenerates the seven acceptance results and six trace comparisons for the bundled specimens. The caller cannot supply a pass flag. A custom candidate needs a locally produced receipt for the pinned verifier. |
| How does the receiving employee resume? | An append-only SQLite event journal stores the case, operation ID, revision and snapshot. Identical retries return the original revision. A competing write must re-read. The latest dossier carries recent history, and `read_revision` retrieves a full earlier snapshot. |
| What can the owner approve? | Acceptance needs a passing independent receipt, a positive reviewer recommendation and matching candidate, requirement, suite and receipt identities. The owner can still return a passing candidate. The decision records qualification of the scoped repair. Deployment is a separate responsibility. |
| Where is authority enforced? | Each server is launched for one role. Its tool catalogue and dispatch reject off-role actions. Optional host hooks also pin case and study assignment. SQLite and the launch configuration are inside the local operator trust boundary. |
| Why keep a review skill? | The server can reject an invalid transition. It cannot tell whether a valid reviewer rationale actually explains the mismatch. The skill asks the employee to identify the first discriminating event and name the worker who receives the result. |

## Qualifying a custom repair

Copy [the seed fake](../anti_tsv/fixtures/config_parity/fake_config.py), repair its implementation in your workspace, and have TestOps run the trusted candidate locally. Use the same database path for the CLI and the role-bound servers.

```sh
python -m anti_tsv.verifier --db workflow.sqlite --candidate path/to/fake_config.py
```

The command emits the candidate and suite digests. Exit 0 indicates pass, 1 indicates a failed qualification, and 2 indicates unresolved evidence. Submit the candidate digest, run `verify_candidate` on its submitted revision, and inspect the recorded receipt. The public seed and repair require no custom-candidate preparation.

## Source evidence

TSV's `TaskDAGPlanner` distinguishes audit, specification, implementation and test stages. Its category B/C handoff checks preconditions and assigns a role, branch and target paths. The compiler-feedback router produces diagnostics, and the Synaptic Bridge can return prior reflection records. These informed the division of labour and retention of experience. The public implementation replaces the archive runtime with standalone stdio processes and an independently runnable fixture. The [source manifest](../anti_tsv/fixtures/config_parity/UPSTREAM.md) records the underlying configuration contract, reference, fake and original tests.

A separate ML release desk is a future application of the same research. The data scientist and MLOps roles in the archive supply a starting point for dataset, feature-availability, validation and rollback handoffs. The shipped endpoints cover software repair and TestOps rehearsal.
