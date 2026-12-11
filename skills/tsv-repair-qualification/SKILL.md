---
name: tsv-repair-qualification
description: Qualify a configuration-observer repair through independent TestOps evidence, multidisciplinary review, and the change owner's disposition.
---

Read the dossier with `read_change` on your assigned endpoint. TestOps runs `verify_candidate` against the submitted revision. Inspect acceptance checks and the paired traces. Look at the order of validation and commit, the payload each observer saw, and compensation after a commit failure. A matching return value alone leaves all three questions open.

As reviewer, identify one concrete disagreement or explain why the evidence supports acceptance. Bind `review_candidate` to the revision you examined and record the rationale. If a required check never produced a result, report the missing evidence to TestOps. Keep the case open for that work.

The change owner uses `record_disposition` to accept or return the reviewed revision. Put the first distinguishing mismatch in a return handoff so the developer can correct it. After resubmission, TestOps verifies the new digest. Use `read_revision` to inspect a prior failed receipt. An accepted dossier is the source record for subsequent incident rehearsal.
