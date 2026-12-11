# Catalogue rollout incident report

This run recorded **33 before/after comparisons** across 6 sections.

Fresh MCP processes exercised all **24 advertised role/tool pairs**. All five repair employees recovered the same accepted dossier and original failed receipt.

| Catalogue candidate | Acceptance checks | Matching traces | Owner disposition |
| --- | ---: | ---: | --- |
| seed | 1/7 | 1/6 | RETURNED |
| order-only | 3/7 | 3/6 | RETURNED |
| oracle-alias | 6/7 | 6/6 | RETURNED |
| repair | 7/7 | 6/6 | ACCEPTED |

## Qualification

### A green search smoke test hides early writes

**Before.** The winter catalogue is published and search finds studio-lamp. The ordinary smoke test passes.

**With the workflow.** Compare callbacks. At event 2 the seed commits the router while the reference validates the writer.

### A rejected catalogue splits readers and writers

**Before.** The seed reports success. The router searches green, the writer writes blue, and its new SKU disappears from search.

**With the workflow.** The repaired adapter stops after the writer vetoes. Both components still use blue and the new SKU is searchable.

### The caller loses the validation failure contract

**Before.** The seed exposes LookupError after moving the search router to green.

**With the workflow.** The repair raises RedactionConfigurationException with LookupError as its cause. Nothing has committed.

### A typed failure alone hides partial state

**Before.** Both adapters propagate the typed engine exception. The seed has already switched the reader.

**With the workflow.** Inspect the event sequence and indices. A typed failure leaves both repaired components on blue.

### A price-sort preview changes the live ranking

**Before.** The router's validation preview leaks into the writer's input and the published configuration. Desk lamp ranks first.

**With the workflow.** Isolate callback payloads. Studio lamp stays first under the requested relevance ranking.

### A late write leaves observers on an unpublished release

**Before.** The storefront write fails. The registry still says spring but the seed's router and writer use green.

**With the workflow.** Seven acceptance methods include compensation. The repair restores both earlier subscribers to blue.

### One failed rollback must leave the next subscriber a recovery path

**Before.** The seed skips compensation. Its reader and writer both stay on green after the storefront fails.

**With the workflow.** The router's rollback also fails. The repair still restores the writer to blue. Once faults clear, a retry reunites them on green.

### A candidate digest arrives without independent evidence

**Before.** A developer can identify the proposed patch before TestOps has run it.

**With the workflow.** Verification first returns UNRESOLVED. TestOps runs the trusted copy locally and verifies the same digest again.

### A fake that imports its oracle scores perfect trace agreement

**Before.** Every storefront incident and all six verifier traces match because the candidate is an alias for the reference class.

**With the workflow.** The direct-reference-import check fails. The reviewer returns the candidate despite its perfect trace score.

### A plausible fix passes the original symptom and still breaks recovery

**Before.** The order-only patch passes the catalogue veto case. A later storefront write failure leaves both prior subscribers on green.

**With the workflow.** TestOps reports 3/7 checks and 3/6 traces on the partial patch. The owner returns it, then accepts the full repair at 7/7 and 6/6.

## Handoffs

### Scope drift and a moving file name

**Before.** The editable ticket redirected the work to the reference and accepted a file alias.

**With the workflow.** The liaison pinned the approved scope and suite. The developer must identify the candidate bytes.

### A lost acknowledgment triggers a second submission

**Before.** Two button presses queued the same candidate twice for TestOps.

**With the workflow.** An exact retry returned the original revision. Reusing its operation ID for changed bytes was refused.

### The author signs off their own candidate

**Before.** The ticket accepted the developer's name as its approver.

**With the workflow.** The fixed developer endpoint exposed neither independent verification nor owner disposition.

### No TestOps receipt has arrived

**Before.** An empty checklist qualified the legacy ticket for sign-off.

**With the workflow.** TestOps retained the unresolved case. Running the verifier on the submitted local file unblocked review.

### A passing check hides a reviewer's return

**Before.** The legacy owner accepted a ticket carrying a return recommendation.

**With the workflow.** The reviewer supplied a reason tied to the receipt. The owner returned the work to its developer.

### Green evidence follows a substituted candidate

**Before.** Seven green boxes survived resubmission. The desk signed off different, defective bytes.

**With the workflow.** A superseded reviewer was refused. Submission cleared the previous evidence and the replacement failed.

### The next shift cannot reconstruct an earlier decision

**Before.** Reopening the editable ticket recovered only the latest form and its outgoing queue.

**With the workflow.** A fresh process recovered the accepted dossier. A revision lookup retrieved the original missing-evidence receipt.

### Two developers submit from the same work order

**Before.** Both stale forms saved successfully. One candidate vanished from the TestOps queue.

**With the workflow.** Two real MCP clients raced on revision 1. One submission advanced to revision 2 and one received a stale-revision error.

## Evidence

### The dashboard exports only passing rows

**Before.** The copied dashboard declares PASS. Its filter exported the three green methods and three matching traces.

**With the workflow.** TestOps identifies the incomplete seven-method checklist and keeps the case unresolved.

### A repeated trace fills a missing evidence slot

**Before.** A row count shows seven methods and six comparisons. A passing trace has replaced one of the mismatches.

**With the workflow.** TestOps checks trace identities and keeps the case unresolved. Only five distinct comparisons arrived.

### A copied receipt comes from a different verifier

**Before.** The copied report names the submitted candidate and contains every required row. A candidate-only lookup selects it.

**With the workflow.** TestOps compares the receipt's suite identity with the frozen work order and leaves the case unresolved.

### An unfinished repair gets handed to the training facilitator

**Before.** The work order identifies a candidate and carries a copied report that employees could reuse as a lesson.

**With the workflow.** The facilitator refuses the unresolved source. A scoring attempt confirms that the proposed study does not exist.

### A copied summary obscures which failures the developer must fix

**Before.** The filtered export calls this candidate a pass. The duplicate and stale copies cannot qualify it either.

**With the workflow.** The local verifier reruns the exact submitted bytes and recovers four failed checks and three trace mismatches. The owner returns the repair.

## Rehearsal

### A change commits before its last validation

**Before.** The adapter reported the expected final statuses {'A': 'applied'}.

**With the workflow.** Change A: cache committed while audit had yet to validate.

### The adapter reports success with a stale payload

**Before.** The adapter reported the expected final statuses {'D': 'applied'}.

**With the workflow.** Change D: mirror saw D-1 during commit, expected D-2.

### A rejected change leaves a partially updated observer

**Before.** The adapter reported the expected final statuses {'F': 'rejected'}.

**With the workflow.** Change F: After archive failed, index still needed rollback.

### A global validation rule blocks independent changes

**Before.** search committed change B before audit validated change C.

**With the workflow.** Callbacks, versions and final statuses match for B, C.

### A reviewer sees the answer key and revises an already graded response

**Before.** The editable sheet grades its first entry and lets the baseline rewrite 2/5 to 5/5.

**With the workflow.** MCP withholds the score at 9/10 judgments, isolates the arms and retains the original 2/5.

## Assignment

### A worker opens a case outside this shift's assignment

**Before.** The unguarded liaison opened yesterdays-rollout. The developer found it at revision 1.

**With the workflow.** All three pre-hook adapters refused the wrong case ID and allowed the assigned work order.

### A retried post event duplicates the audit and copies the shift note

**Before.** A log of raw host events kept 6 entries for three calls, including their notes.

**With the workflow.** The post hooks received six deliveries for three allowed calls and retained 3 receipts.

### A copied rehearsal form attributes the lesson to another repair

**Before.** A form with the correct study name still contains yesterday's source case.

**With the workflow.** All three pre-hook adapters checked both identifiers before the form could be dispatched.

## Portability

### A rollout worker only starts on its developer's workstation

**Before.** The IDE shim supplied catalog-v2 locally. A clean worker failed to import workstation_sdk.

**With the workflow.** The architecture gate found both imports. The repaired consumer accepted the target as an input.

### A new developer session keeps the previous employee's list of tools

**Before.** The copied liaison operation failed on the developer endpoint: Unknown tool for this role.

**With the workflow.** Fresh discovery exposed submit_candidate. A second client recovered the same frozen order.
