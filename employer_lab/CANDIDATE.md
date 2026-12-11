# Submit your own repair

Can a test double update every catalogue subscriber to the proposed configuration and recover when one subscriber fails? Edit one Python module and take it through the same handoffs as the demonstration. Use a local file you trust to run with your account's permissions.

From the repository root, copy the partial implementation into your working directory. On PowerShell run

```powershell
Copy-Item employer_lab/product/order_only.py my_candidate.py
python -m employer_lab --candidate my_candidate.py
```

On macOS or Linux, use `cp employer_lab/product/order_only.py my_candidate.py` for the first command. The starting edit orders validation before commits. It passes three of seven acceptance methods and matches three of six reference traces. Open the reported evidence file and choose one failing behavior to repair. For example, after a late commit fails, earlier successful subscribers must receive the previous configuration in registration order. One subscriber's rollback error must allow the others to recover. Run the same command after each edit. Each run keeps a fresh work order and evidence directory.

| What to inspect | Where to find it in each run |
| --- | --- |
| The exact bytes the developer submitted, including line endings | `submitted/fake_config.py` |
| Local TestOps exit code, SHA-256 values, checks and reference trace differences | `local-verifier.json` |
| Failed method names, first divergent events, reviewer rationale and owner decision | `candidate-evidence.json` |
| Calls and responses for each employee and the durable work order | `mcp.jsonl` and `workflow.sqlite` |

The liaison opens the work order. The developer submits the digest of the frozen copy. Local TestOps executes that copy against the pinned suite. The TestOps MCP independently binds the receipt to the submitted revision and requirement. For an exact bundled specimen it repeats the checks, and for a custom edit it reads the local CLI's recorded receipt. The reviewer and owner act when the receipts agree and the suite completed.

| Exit code | What happened |
| --- | --- |
| `0` | **PASS**. All seven checks and six traces passed. The owner accepted the edit. |
| `1` | **FAIL**. An acceptance method or reference trace disagreed. The reviewer gave a reason and the owner returned the edit. |
| `2` | **UNRESOLVED**. The candidate has no complete, matching evidence. For example, a syntax error prevents the suite from loading it. Read the local TestOps result and recorded workflow status. |

To see a concrete first-event difference, start with the [example repair](../anti_tsv/fixtures/config_parity/repair.py) and change `observer.commit_configuration_update(deepcopy(staged))` to `observer.commit_configuration_update(deepcopy(previous))`. This edit sends the old catalogue into a successful commit. The `accepted-two` trace in `trace_mismatches` shows which observer received the wrong value.
