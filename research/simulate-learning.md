# Simulate Learning · How I model a software engineering role

How could I learn to work across the roles of a software company while developing projects on my own? I started by modelling the decisions people make. For each role I ask what the person needs to know, what they can authorise and what the next person needs from them.

I developed this approach in my unpublished paper, *Simulate Learning: A Novel Paradigm for Augmenting Entrepreneurship and Employee Role Fulfillment in Digital Enterprises Through Artificial Intelligence and Software Automation*. My original case was a financial technology company that develops software. The accompanying manifesto connects its business processes to the work of individual employees. [1, 2]

## Adapting a model to a job

Much of my AI engineering focuses on customisable, open-weight models. I want to start with a model that performs poorly on a particular job and find out how much of the gap I can close by codifying a specialist’s process. The specialist decides which recommendations to act on.

Consider a tester reviewing a report that says five minutes of price data are complete. A useful assistant needs the trading schedule, the expected frequency of observations and the records themselves. It should identify missing minutes, check the report’s conclusion and show the tester where the two disagree. A developer receiving the finding needs the exact version, a reproducible example and the expected outcome.

In The Six Vessel, I am designing a workspace around those handoffs. Through Anti-TSV, I am extracting reusable tools from that design. The [Codex demonstration](../README.md#run-the-workflow) shows how to pass an assignment between roles and keep the evidence available across sessions. The [open-weight experiment](README.md#testing-an-open-weight-model) is a separate research proposal.

## Applying the framework in Codex

The two software review studies focus on a test engineer deciding whether a change meets its requirements. A scripted workflow establishes what happened during a repair. A facilitator turns that experience into a written lesson. Fresh Codex sessions configured for **GPT-6.2 Astra** then make decisions about new incidents with or without the lesson. The experiment measures whether the additional context changes those decisions. [Study design, model records and findings](README.md)

## From a job description to executable work

In the public TSV example, a tester needs to know whether a test double behaves like the configuration service it stands in for. The first difference appears on the second callback. The reference service asks a second component to validate the change. The faulty double has already applied the change to the first component. Both runs can report success, so a reviewer needs the order of events to spot the defect. [Trace observations and replay](../cases/change-review/README.md)

The workflow records the requirement, the code under review and the results of the independent checks. The reviewer gives a reason for the recommendation. If the change owner returns the repair, the developer can reopen the case at the recorded revision in a fresh process. [Executable role workflow](workflow-design.md)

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
