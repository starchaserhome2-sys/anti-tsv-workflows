# Anti-TSV · Verifying AI-assisted software repairs

**[Ntshembho Mhlongo](https://github.com/starchaserhome2-sys)** · Independent AI engineering and research · [Run the demo](#run-the-workflow) · [Explore the research](research/README.md) · [Try the employer lab](employer_lab/README.md)

**The tests passed. Which version of the code did they check?** In one experiment, I presented a passing result from a working program as evidence for a faulty copy. The verifier flagged the mismatch and left the decision open. [See the calendar experiment](research/dots_calendar/README.md)

I designed [The Six Vessel (TSV)](https://github.com/starchaserhome2-sys/ai-engineering-research/blob/main/guides/six-vessel.md) to explore how an agent should plan, act and recover from failure. I wanted to test one part of that design in tools I already used. **Could a new reviewer recover the original requirement and check exactly which code passed?**

I directed the AI-assisted implementation of [Python tools for Codex](hosts/README.md) using the Model Context Protocol (MCP). Five simulated engineering roles share a SQLite journal. The [review logic](anti_tsv/change.py) checks the requirement, revision, test suite and code fingerprint before accepting a result. This is one working part of my [agentic development method](https://github.com/starchaserhome2-sys/ai-engineering-research/blob/main/guides/lifecycle.md).

## Inspect a failure in two minutes

1. Open the [catalogue exercise](employer_lab/SAMPLE_RUN.md). The first search finds an existing lamp. In a separate rejection test, the software writes a new product to one index and searches another. The new product disappears from search.
2. Compare the [original configuration defect](anti_tsv/fixtures/config_parity/UPSTREAM.md) with the [scripted workflow](anti_tsv/demo.py). The faulty test double applies a change while another component can still reject it.
3. Read the [review tests](tests/test_change.py). A replacement needs fresh evidence, even if the previous version passed.

I explore how people might practise these responsibilities in [Simulate Learning](research/simulate-learning.md). The [review studies](#codex-studies-with-gpt-62-astra) below ask a narrower question about AI reviewers.

## From developer tools to evaluation

The handoff below answers a narrow question. Can software stop a reviewer from accepting evidence for the wrong revision? My next question was whether giving an AI agent access to that support changes what it can deliver.

In [Benchline](https://ntshembho-mhlongo.stunningcalf2.chatgpt.site/#chapter-13), I designed six environments and twelve assignments around a fictional lending service. A [recorded Nemotron Ultra attempt](https://ntshembho-mhlongo.stunningcalf2.chatgpt.site/#lab-events/orchestration-ultra-l3-01-f/6) shows why the distinction matters. Public checks passed twice on the original files, then the model edited the queue. Verification of the edit was unavailable. None of the fifteen hosted attempts produced a submitted repair, so I have no evidence of an advantage for The Six Vessel.

[Try my five-gate review](https://ntshembho-mhlongo.stunningcalf2.chatgpt.site/#lab-gates) · [Read the session transcript](https://github.com/starchaserhome2-sys/ai-engineering-research/blob/main/sessions/orchestration-ultra-l3-01-f.md) · [Explore the research collection](https://github.com/starchaserhome2-sys/ai-engineering-research)

## Run the workflow

From the repository root, run the offline demo with Python 3.10 or later. It uses only the standard library and requires no model account.

```sh
python -m anti_tsv.demo
```

The example comes from a defect in TSV. A configuration service must wait for every component to approve a change before any component applies it. In the faulty test double, the first component applied the change while another could still reject it. Both versions could report success. The order of events exposed the bug. [Original code and test design](anti_tsv/fixtures/config_parity/UPSTREAM.md)

| What the verifier checks | Faulty version | Corrected version |
| --- | ---: | ---: |
| Acceptance tests passed | 1/7 | 7/7 |
| Behaviour matched the reference | 1/6 scenarios | 6/6 scenarios |
| Decision | Return for repair | Accept at revision 9 |

The [scripted demo](anti_tsv/demo.py) submits both implementations through five roles. An independent verifier runs the tests. A fresh process then retrieves the accepted decision from SQLite. The script supplies both implementations without a model turn. The result verifies the workflow on this case. It establishes no gain in AI coding performance. The [Codex studies](#codex-studies-with-gpt-62-astra) measure how accurately AI reviewers judge new cases.

**Try a repair yourself.** Run `python -m employer_lab` to investigate a catalogue update where the search test passes but the next product disappears. The lab exercises eight roles and includes an editable repair. [Assignment](employer_lab/README.md) · [Worked results](employer_lab/SAMPLE_RUN.md)

## How the five roles hand off a repair

| Simulated role | Decision or action | What the next role receives |
| --- | --- | --- |
| Requirements analyst | Defines the allowed edit and the behaviour a repair must preserve. | A work order identifying the requirement and the test suite. |
| Developer | Submits a proposed repair. | A SHA-256 fingerprint identifying the exact code to test. |
| Test engineer | Runs the acceptance tests and compares six sequences of events with the reference. | A record of the results and the first difference in each failing scenario. |
| Code reviewer | Explains whether the evidence supports acceptance. | A recommendation tied to the reviewed results. |
| Change owner | Accepts the verified repair or sends it back. | A recorded decision or a new assignment for the developer. |

I modelled these roles while working independently. Each MCP server exposes the tools for one role. The caller cannot declare its own code correct. The [review logic](anti_tsv/change.py) checks the code, revision, requirement and test suite against the evidence before it accepts a result.

The SQLite journal preserves earlier decisions. Repeating an identical request returns its original result. Two writers starting from the same revision cannot both advance it. [Architecture and trade-offs](research/workflow-design.md) · [Tests for retries, concurrent writes and interrupted verification](tests/test_change.py)

## Codex studies with GPT-6.2 Astra

Can a written lesson from a repair help an AI reviewer judge a new case? Four fresh Codex sessions requested GPT-6.2 Astra. Within each study, two sessions received the same five cases. Only one received the lesson.

| Review task | Baseline | With lesson | Change in correct decisions | Evidence |
| --- | ---: | ---: | ---: | --- |
| [TSV configuration changes](research/rehearsal.md) · Check callback order, payloads and rollback | 5/5 | 5/5 | 0 | [Ten judgments](research/rehearsal/codex-trial.json#L146-L277) |
| [Dots calendar coverage](research/dots_calendar/README.md) · Check missing observations against actual session boundaries | 5/5 | 5/5 | 0 | [Ten judgments](research/dots_calendar/study.json#L273-L365) |

**No measured gain.** Both baseline reviewers already scored 5/5. There was no room for a higher score. The sessions made 24 successful MCP calls and recorded 20 decisions across ten distinct cases. The written lesson changed the context supplied to Codex. Model weights stayed fixed.

Whether a model with a weaker starting score benefits from codified specialist knowledge remains an open question. [Study design and proposed open-weight experiment](research/README.md#testing-an-open-weight-model) · [Model settings and limitations](research/README.md#model-and-run-records)

For example, in case `h46`, a service validated version D-2 and committed D-1. Both reviewers spotted the mismatch and held the release. [Incident trace](research/rehearsal/codex-trial.json#L421-L468) · [Reviewer decisions](research/rehearsal/codex-trial.json#L199-L230)

## Connect a Codex worker

**Exercise the Codex integration.** With Codex CLI on your path, run these commands in a virtual environment. The driver calls all five roles through the Codex app-server, then opens a second session to read back the decision. This check runs without a model turn. [Recorded app-server run](hosts/codex-run.json)

```sh
python -m pip install .
python hosts/check_codex.py
```

**Optional model study.** This command starts two model sessions. It requires a signed-in Codex CLI with access to the requested model and a new output filename. [Experiment procedure](research/rehearsal.md)

```sh
python research/rehearsal/run_codex.py --model gpt-6.2-astra --output my-trial.json
```

| Capability | MCP surface | Agent guidance |
| --- | --- | --- |
| Engineering handoff | Open a work order, read its history and submit the fingerprint of the proposed repair. | [Handoff skill](skills/tsv-engineering-handoff/SKILL.md) |
| Repair qualification | Verify, review, record the disposition and retrieve earlier evidence. Handoff and qualification share a journal. | [Qualification skill](skills/tsv-repair-qualification/SKILL.md) |
| TestOps incident rehearsal | Give both reviewers the same cases, record their answers and score both sessions. | [Rehearsal skill](skills/tsv-incident-rehearsal/SKILL.md) |

After installation, `python hosts/config.py codex liaison --db workflow.sqlite` prints the configuration for one role. Give each Codex worker its assigned endpoint and use the same absolute journal path across processes. Each server fixes the role at launch. Local operators with direct file access are trusted. [Codex setup and evidence](hosts/README.md) · [Case assignment and receipt hooks](hooks/README.md) · [Packaged release](https://github.com/starchaserhome2-sys/anti-tsv-workflows/releases/tag/v0.1.0)

## Reproduce the engineering evidence

```sh
python cases/change-review/replay.py
python -m unittest discover -s tests -v
python quality/fitness.py --json
python -m pip wheel --no-deps --wheel-dir dist .
python quality/wheel_smoke.py dist
```

The first command compares two review rules over the archived observations. The fitness functions regenerate those observations from executable code, check import boundaries, and rediscover every role's tools in fresh processes. The final command installs the built wheel outside the checkout and runs the repair and rehearsal through stdio. [Five test tiers and their failure cases](quality/README.md) · [MCP protocol choices](research/mcp-standard.md)

## Authorship and scope

I wrote *Simulate Learning*, defined the requirements and chose the acceptance criteria. AI assistants contributed substantially to design, implementation, testing, debugging and documentation. This independent project implements selected mechanisms from The Six Vessel. The engineering roles are simulated.

The public repository includes everything needed for the offline TSV demo. The [Dots calendar study](research/dots_calendar/README.md#inspect-or-repeat-the-run) publishes the results and reviewer decisions. Repeating its native tests requires a separate Dots checkout with the specified source files. [Research and attribution](research/simulate-learning.md)
