# Simulate Learning in a software-development enterprise

Ntshembho Mhlongo's unpublished paper *Simulate Learning: A Novel Paradigm for Augmenting Entrepreneurship and Employee Role Fulfillment in Digital Enterprises Through Artificial Intelligence and Software Automation* starts with an enterprise and its product. Who produces it? What does each employee know, what decision do they own, what do they deliver, and whose work depends on that delivery? The companion manifesto combines business-process and software-process modelling. The author's original case was a FinTech software-development firm. [1, 2]

## Applying the framework in Codex

The two software review studies apply this framework to a TestOps employee. A scripted workflow establishes what happened during a repair. A facilitator turns that experience into a written lesson. Fresh Codex sessions configured for **GPT-6.2 Astra** then make decisions about new incidents with or without the lesson. The experiment measures whether the additional context changes those decisions. [Study design, model records and findings](README.md)

## From a job description to executable work

A Lead TestOps Engineer in TSV can commission a repair, challenge the evidence and pass a finding to another employee. In this extraction the employee receives a candidate configuration fake. One actual discrepancy is visible on the second callback. The reference validates observer 2. The faulty fake commits observer 1. Both calls can later report success. Checking the final return value alone would qualify the wrong candidate. [Trace observations and replay](../cases/change-review/README.md)

The software represents the employee's decision with a named case, a frozen requirement, an independent verifier and a receipt. A reviewer can inspect the specific evidence and give a reason. A change owner can return the work. The named recipient resumes at the recorded revision in a different process. The design makes it possible to inspect which decisions an AI worker was entitled to make and which evidence supported its handoff. [Executable role workflow](workflow-design.md)

## Testing transfer

The facilitator records the observation, its scope and the accepted source revision. Two assessors each judge the same five incidents. The scorer reveals the answers after both have committed their decisions. A false acceptance lets a defect through. A false hold sends correct work back to the developer.

- In the TSV configuration study, the reviewers had to distinguish an early commit within a single change from legitimate overlap between independent changes. [TSV study](rehearsal.md)
- In the Dots calendar study, they had to decide which observations a time window actually required before accepting a claim of completeness. [Dots study](dots_calendar/README.md)

Both studies produced five correct decisions per condition. The perfect baselines left no room to demonstrate an accuracy gain. These results describe the two software exercises. The broader question of how to model a digital enterprise remains part of the original research.

The original TSV compiler-feedback router records diagnostics and the data feeder can return recent observations, actions and reflections in later context. That machinery established a mechanism for retaining experience. The public rehearsal uses a small, inspectable SQLite record and separate assessor endpoints so a reader can examine when access to that record changes a judgment. The model weights are fixed during the exercise.

## Archival references

1. Ntshembho Mhlongo. *The Simulate Learning Fundamental Thesis*. “Simulate Learning” and “Transforming Software Development” abstracts, author's research archive, lines 3–29.
2. Ntshembho Mhlongo. *Simulate Learning Manifesto v.001*. FPSFGTS standards collection, lines 4–10 and 134–140. Describes role responsibilities, dependencies, inputs, outputs and decisions.
3. Six Vessel role collection. *Requirements Engineering Liaison*, *Bespoke Implementation Detail Coder*, *Lead TestOps Engineer* and *Bespoke Multidisciplinary Code Reviewer*. The role specifications informed the division of work in this public implementation.
4. Six Vessel source archive. `CompilerFeedbackRouter.process_gate_failure`, `AutoContextHydrator.sample_channel_5_proprioception`, `test_feedback_contract.py` and `test_self_data_feeder.py`.
