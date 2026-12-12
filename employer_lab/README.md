# Can a green search test hide a missing product?

This is an offline test codebase for the Anti-TSV workflow MCPs. Its catalogue has two in-memory search indexes, a search router, a writer and a storefront. During the winter rollout, the writer can veto a switch from blue to green. The faulty configuration fake has already switched the router. A write succeeds against blue, a search succeeds against green, and the new product is missing. [Catalogue application](product/catalog.py) · [Original TSV fake](../anti_tsv/fixtures/config_parity/fake_config.py)

## Reproduce the first defect

Run these commands from the repository root with Python 3.10 or later. The lab includes the application, MCP servers and verifier. It runs without model credentials, an IDE or a network connection.

```sh
python -m employer_lab.product --implementation seed --incident clean --check smoke
python -m employer_lab.product --implementation seed --incident veto --check contract
python -m employer_lab.product --implementation repair --incident veto --check contract
```

The first command exits **0**. The second exits **1** and prints the first different callback plus the resulting application state. Look for `reader_index`, `writer_index` and `new_sku_searchable`. The third exits **0**. The repair keeps the reader and writer on blue, and the new SKU is visible. The Python repair changes the application behavior. TestOps runs the independent verifier, and the MCP records which candidate earned the result. [Product walkthrough](product/README.md)

| After the writer rejects the rollout | Search reads from | Inventory writes to | Can a customer find the newly written SKU? |
| --- | --- | --- | --- |
| Original fake | green | blue | No |
| Full repair | blue | blue | Yes |

## Run the full engineering shift

```sh
python -m employer_lab
```

The command drives the real MCP servers over stdio and leaves a new directory under `lab-runs/`. For one area, use `--only qualification`, `handoffs`, `evidence`, `rehearsal`, `assignment` or `portability`. Running rehearsal alone first completes its source repair. Use `--output PATH` to choose a parent directory. Each run gets a fresh journal. [Results from a completed run](SAMPLE_RUN.md)

| Where to look | The problem you can observe | How the bundle addresses it |
| --- | --- | --- |
| [Catalogue rollout](product/README.md) | A green smoke test hides an early commit. Validation mutates a price-sort preview. A failed commit leaves readers on an unpublished index. A fake that calls the reference can appear perfect. | The liaison freezes the work order. The developer submits the candidate's digest. TestOps compares outcomes, callbacks, payloads and recovery, and checks the fake's independence. The reviewer and owner decide what happens to those exact bytes. |
| [Release desk](handoffs.md) | A mutable ticket can accept an empty checklist, reuse a passing result for different code, lose a concurrent submission, duplicate a retry or let the author sign off. | Role-bound tools check the expected revision and operation ID, insist on matching evidence, preserve a reviewer's return and let the next shift reopen the original receipt. |
| [Evidence transfer](evidence.py) | A copied receipt can contain only green rows and still omit a required check or belong to an older verifier. | TestOps keeps the candidate unresolved, identifies the missing evidence and can requalify the same candidate bytes. |
| [Incident rehearsal](REHEARSAL.md) | An outcome-only dashboard clears bad releases. An overly broad ordering rule blocks two independent updates. A mutable score sheet lets a reviewer change an answer after seeing the key. | Two isolated assessor endpoints freeze judgments. The facilitator scores both arms together, counts false accepts and false holds, and binds the study to an accepted repair. |
| [Assignment hooks](assignment.py) | A worker carries yesterday's case ID into an otherwise valid request, a study form carries the wrong source, and a raw log stores a private shift note twice after redelivery. | The lab feeds Codex events and two other client formats to the command hooks. It checks the deny/allow responses, journal effects for the case calls, and one sanitized receipt per allowed invocation. [Native Codex hook evidence](../hosts/employee-guidance.md) · [Compatibility records](../hosts/compatibility.md) |
| [Portability](portability.py) | A worker runs on the developer's workstation and fails as soon as the local IDE dependency disappears. The next employee also inherits a cached tool list from a different role. | Run the same worker with and without its synthetic IDE module. The shipped architecture gate identifies the imports. Fresh MCP discovery gives the new employee its own tools, and a legacy stdio client recovers the current client's work order. |

At the end of a full run the driver discovers every role's public tools and compares them with the successful role-and-tool calls it observed. All five repair employees also reopen the accepted dossier and the same original failed receipt. An unexpected result makes the command exit nonzero. The seeded failures are expected observations. [Driver and coverage check](__main__.py)

## Try your own repair

Copy the seed fake to a working file and edit it. Give trusted local candidate code to the evaluator below. The evaluator submits the exact bytes to a new work order, invokes the independent local TestOps verifier and records the disposition. Start with the supplied partial repair to see the form of a failing receipt.

```sh
python -m employer_lab --candidate employer_lab/product/order_only.py
python -m employer_lab --candidate anti_tsv/fixtures/config_parity/repair.py
```

The first exits **1** and the second exits **0**. An incomplete verification exits **2**. The local verifier executes the supplied Python with your operating-system permissions. [Candidate exercise](CANDIDATE.md)

## Inspect the evidence

| File in your run directory | What it lets you inspect |
| --- | --- |
| `report.md` and `report.json` | Readable before/after observations, detailed measurements and role/tool coverage for the selected sections. |
| `catalogue-observations.json` | The live search results, published configuration, exception and callback history for each adapter and incident. |
| `qualification-receipts.json` | The independent checks, trace differences, candidate identities and disposition revisions. |
| `editable-ticket.json` and `concurrent-ticket.json` | What the flawed release desk actually retained. Compare it with the versioned `workflow.sqlite` journal. |
| `rehearsal-scorecard.json` | All five packets, reviewer decisions and reasons, independent verdicts, and the comparison with a rewritable score sheet. |
| `mcp.jsonl` and `hook-audit.sqlite` | Exact requests and replies from the lab client, and the smaller sanitized records from the hook adapter exercise. |

The catalogue and release desk are synthetic applications built to exhibit the engineering problems in the [source-traced TSV configuration case](../anti_tsv/fixtures/config_parity/UPSTREAM.md). The lab uses scripted employees so anyone can reproduce a failure offline. The [Codex studies with GPT-6.2 Astra](../research/README.md) record what happened when model sessions performed the assessor roles.

The [employer lab release](https://github.com/starchaserhome2-sys/anti-tsv-workflows/releases/tag/employer-lab-v1) contains the source archive and a downloadable evidence pack from a complete run. The source lab exercises the v0.1.0 workflow servers. The [CI check](../quality/verify_employer_lab.py) reruns the full walkthrough, compares the report with the published example, and independently checks the wire records and owner decisions.
