---
name: tsv-incident-rehearsal
description: Design or assess a paired TestOps rehearsal that tests whether an explicit lesson from an accepted repair transfers to unseen configuration incidents.
---

As facilitator, open a study from an accepted case with `open_rehearsal`. State the observation that changed the decision and a condition under which applying the lesson could mislead. Freeze the assessor and lesson before examining either arm. Assign separate fresh workers to the baseline and lesson endpoints with the same brief, tool budget and model settings.

As an assessor, use only the assigned endpoint. Call `read_trial`, independently judge each incident, and use `submit_judgment` with the decision and evidence that supports it. Keep the answer key, other worker's responses and source code outside both workers' contexts.

When all judgments are locked, the facilitator calls `score_rehearsal`. Report the denominator, each arm's correct decisions and any false holds or false accepts. Attribute an illustrative scripted comparison to the decision rules used. An AI comparison also needs the actual model, independent sessions, conditions and limits of the sample.
