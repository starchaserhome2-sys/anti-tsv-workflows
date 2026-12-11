# Simulate Learning in a software-development enterprise

Ntshembho Mhlongo's unpublished paper *Simulate Learning: A Novel Paradigm for Augmenting Entrepreneurship and Employee Role Fulfillment in Digital Enterprises Through Artificial Intelligence and Software Automation* starts with an enterprise and its product. Who produces it? What does each employee know, what decision do they own, what do they deliver, and whose work depends on that delivery? The companion manifesto combines business-process and software-process modelling. The author's original case was a FinTech software-development firm. [1, 2]

## From a job description to executable work

A Lead TestOps Engineer in TSV can commission a repair, challenge the evidence and pass a finding to another employee. In this extraction the employee receives a candidate configuration fake. One actual discrepancy is visible on the second callback. The reference validates observer 2. The faulty fake commits observer 1. Both calls can later report success. Checking the final return value alone would qualify the wrong candidate. [Trace observations and replay](../cases/change-review/README.md)

The software represents the employee's decision with a named case, a frozen requirement, an independent verifier and a receipt. A reviewer can inspect the specific evidence and give a reason. A change owner can return the work. The named recipient resumes at the recorded revision in a different process. The design makes it possible to inspect which decisions an AI worker was entitled to make and which evidence supported its handoff. [Executable role workflow](workflow-design.md)

## Testing transfer

A resolved incident can also teach an employee when to distrust a superficially green test. The rehearsal facilitator records the observation, its scope and the accepted source revision. A fresh assessor receives five further incidents. Each decision is frozen before the scorer exposes the answers. A comparison assessor sees the same incidents and contract without the prior lesson. Independent changes may legitimately interleave, and correct callback ordering can still carry the wrong payload. The study reports both false accepts and false holds. [Experiment design and results](rehearsal.md)

The original TSV compiler-feedback router records diagnostics and the data feeder can return recent observations, actions and reflections in later context. That machinery established a mechanism for retaining experience. The public rehearsal uses a small, inspectable SQLite record and separate assessor endpoints so a reader can examine when access to that record changes a judgment. The model weights are fixed during the exercise.

## Archival references

1. Ntshembho Mhlongo. *The Simulate Learning Fundamental Thesis*. “Simulate Learning” and “Transforming Software Development” abstracts, author's research archive, lines 3–29.
2. Ntshembho Mhlongo. *Simulate Learning Manifesto v.001*. FPSFGTS standards collection, lines 4–10 and 134–140. Describes role responsibilities, dependencies, inputs, outputs and decisions.
3. Six Vessel role collection. *Requirements Engineering Liaison*, *Bespoke Implementation Detail Coder*, *Lead TestOps Engineer* and *Bespoke Multidisciplinary Code Reviewer*. The role specifications informed the division of work in this public implementation.
4. Six Vessel source archive. `CompilerFeedbackRouter.process_gate_failure`, `AutoContextHydrator.sample_channel_5_proprioception`, `test_feedback_contract.py` and `test_self_data_feeder.py`.
