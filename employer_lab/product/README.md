# A catalogue rollout that loses a new product

A search service publishes its winter catalogue by switching the search router, catalogue writer and storefront from a blue index to a green index. The new index contains a studio lamp. Search and inventory must move together. On a rejected rollout a product added by the inventory team should still be searchable.

The [catalogue caller](catalog.py) holds actual in-memory product records, runs text searches, inserts a new SKU through the writer and searches for that SKU through the router. Three subscribers receive the proposed configuration. The [driver](exercise.py) selects a candidate implementation, injects one incident and observes the trace, exception, catalogue ranking and customer-visible state. The catalogue and incidents are synthetic. The seed, full correction and reference are the exact Python sources in the [archive-derived configuration fixture](../../anti_tsv/fixtures/config_parity/UPSTREAM.md).

## Reproduce the red and green checks

From the repository root, run the ordinary smoke test. It checks that the update returns, the registry reports winter and a visitor can find the studio lamp. It exits **0** on the defective seed.

```sh
python -m employer_lab.product --implementation seed --incident clean --check smoke
```

Now make the writer veto the release. The seed continues, publishes winter and points the search router at green. Adding a new SKU succeeds on blue. Searching for it on green returns nothing. The comparison against the reference exits **1** and reports the first differing callback and resulting state.

```sh
python -m employer_lab.product --implementation seed --incident veto --check contract
```

Run the same command on the [order-only candidate](order_only.py). It performs the votes before the first write and passes the veto check. A failure while updating the storefront reveals the repair's missing compensation. The full repair restores both previously committed subscribers. The following checks exit **0**, **1** and **0**, respectively.

```sh
python -m employer_lab.product --implementation order-only --incident veto --check contract
python -m employer_lab.product --implementation order-only --incident commit-fault --check contract
python -m employer_lab.product --implementation repair --incident commit-fault --check contract
```

One more candidate exposes a different failure. The [oracle alias](oracle_alias.py) imports the reference class as its own implementation. Even the complete storefront comparison exits **0** because it ran the same code on both sides. Run the independent verifier below with a disposable journal path. Its direct-reference-import check rejects the candidate with exit **1**, even though all six traces match.

```sh
python -m employer_lab.product --implementation oracle-alias --incident rollback-fault --check contract
python -m anti_tsv.verifier --db alias-test.sqlite --candidate employer_lab/product/oracle_alias.py
```

## What each incident exposes

| `--incident` | What an employer can inspect |
| --- | --- |
| `clean` | The seed and reference produce the same customer-visible state. At callback 2 the seed is committing the router, while the reference is collecting the writer's vote. |
| `veto` | An unready writer leaves the seed's reader on green and writer on blue. A newly indexed SKU disappears from search. |
| `validation-error` | A failing writer validator raises `LookupError`. The reference wraps it in the contract exception and preserves the cause. No participant has switched at that point. |
| `typed-error` | The seed and reference both report the typed engine error. The seed has already committed the router. Compare the callback trace and actual indices. |
| `payload` | A validator changes its preview to price ordering. The seed publishes that nested mutation. The full repair preserves relevance order, keeping studio lamp first. |
| `commit-fault` | The storefront fails after two earlier writes. The seed leaves both earlier subscribers on green while the registry still announces spring. The reference compensates both from the prior snapshot. |
| `rollback-fault` | The storefront write and router compensation both fail. The full repair still attempts the writer's compensation. The trace shows the remaining split state and a fresh retry after both faults clear. |

## Connect the application to the MCP

The [qualification exercise](../qualification.py) submits the SHA-256 of each candidate to `submit_candidate`. TestOps runs the same seven acceptance methods and six paired traces for each submission. Each custom candidate first reaches `UNRESOLVED` because the server has no local receipt for its digest. TestOps runs a trusted copy through the local verifier, verifies the same submission again and hands the result to the reviewer. The change owner returns three candidates and accepts the full correction. A later `read_revision` retrieves the original failed seed receipt after it has dropped out of the latest dossier's recent history.

| Candidate source | Acceptance methods passed | Reference traces matched | Owner disposition |
| --- | ---: | ---: | --- |
| [Seed fake](../../anti_tsv/fixtures/config_parity/fake_config.py) | 1/7 | 1/6 | Returned |
| [Order-only repair](order_only.py) | 3/7 | 3/6 | Returned |
| [Oracle alias](oracle_alias.py) | 6/7 | 6/6 | Returned |
| [Full repair](../../anti_tsv/fixtures/config_parity/repair.py) | 7/7 | 6/6 | Accepted |

The full lab writes `catalogue-observations.json`, `qualification-receipts.json` and an editable `developer/fake_config.py` under the selected output directory. To try a different implementation, edit your copy and run the same checks with its path. The local harness and independent verifier execute this trusted Python file under your account.

```sh
python -m employer_lab.product --candidate path/to/fake_config.py --incident payload --check contract
python -m anti_tsv.verifier --db path/to/workflow.sqlite --candidate path/to/fake_config.py
```

The standalone verifier exits 0 for a qualified candidate, 1 for a failed contract, and 2 for unresolved evidence. Its receipt identifies the bytes tested. Qualify a further candidate in a new case once the example case has been accepted.
