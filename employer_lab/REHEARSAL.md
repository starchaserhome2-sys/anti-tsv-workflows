# When a release dashboard clears a broken change

The old dashboard knows that change D should finish with status `applied`. It sees `applied` and clears the release. In the callback log, the catalog's commit received the new version D-2 while the mirror's commit received the **old version D-1**. The two callbacks received different payloads. You can inspect the five packets and every scored judgment in the lab output file `rehearsal-scorecard.json`.

| Incident | What the input contains | What the reviewer should do |
| --- | --- | --- |
| h17 | The cache commits before the audit observer votes on the same change. | Hold. The success status hides an early write. |
| h28 | Search finishes change B while the audit observer is still validating change C. | Accept. B and C satisfy the contract independently. |
| h46 | The mirror commits D-1 while the catalog commits D-2. | Hold. Compare the payload version each observer received. |
| h63 | All three observers validate and commit E-2 in registration order. | Accept. A reviewer who holds every release would fail this control. |
| h85 | The archive commit fails. The catalog rolls back and the index stays updated. | Hold. A correct rejection status still leaves an incomplete recovery. |

Read the three functions in [review_rules.py](review_rules.py). `review_reported_outcomes` reproduces the dashboard decision. `review_global_barrier` shows what happens if a team applies the original ordering lesson to every change in the log at once. `review_per_change` checks registration order, payload versions, failures and compensation inside each change. It consumes the incident packet and returns a judgment with the offending observation.

The [rehearsal driver](rehearsal.py) opens a study against the accepted `rollout-repair` revision and gives five identical incidents to the two role-bound assessor endpoints. It submits the dashboard's judgments in one arm and the per-change reviewer's judgments in the other. The facilitator receives an independent scorecard only after all ten responses have been frozen. The dashboard gets two correct decisions and makes three false accepts. The per-change reviewer gets five correct decisions. The separate global-barrier rule produces a false hold on h28.

The editable score-sheet specimen then demonstrates the measurement problem. A reviewer can read the sheet's grading key and overwrite the original 2/5 with 5/5. Against the real MCP, the driver attempts an early reveal after nine responses, attempts to read the other arm, and attempts to replace a decision after grading. Each request returns a refusal. Reopening the scorecard retrieves the original frozen judgments.

These decisions come from deterministic example programs. The [TSV study](../research/rehearsal.md) ran two fresh Codex sessions configured for GPT-6.2 Astra. Each scored 5/5.
