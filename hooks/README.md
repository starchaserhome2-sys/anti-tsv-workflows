# Assign a case to a Codex worker

The pre-tool hook checks the case ID on workflow MCP calls. Rehearsal calls also require the assigned study ID, and opening a study requires the correct source case. The MCP server independently checks the role, revision and evidence for each handoff.

Use the interpreter with the workflow installed to print a configuration fragment. Choose the case ID, study ID and an audit path in an existing directory. Omit `--study` to limit the worker to repair work.

```sh
python -m anti_tsv.hooks codex config --case observer-repair --study transfer-01 --audit audit.sqlite
```

Merge the printed entries into `.codex/hooks.json` in a trusted project. Keep the `tsv_<role>` server names from the [Codex setup guide](../hosts/README.md). Review the commands in Codex before relying on them for case assignment. [Codex hooks](https://developers.openai.com/codex/hooks/)

**Observed behavior.** In the disposable Codex profile the hook definitions were untrusted. Both the assigned and off-case calls wrote events, and the audit had zero rows. Enforcement after hook approval remains unverified in that run. [Skill and hook probe](../hosts/employee-guidance.md)

When the post-tool hook runs on an assigned call, it records a hashed correlation key, host, server, tool and assignment in `observed_calls`. Repeated deliveries with the same session and invocation IDs produce one row. A missing ID leaves no row. Use `read_change` to check what actually happened to the case. Operators who can edit the journal or launch another role are trusted.

[Historical hook configurations for other clients](../hosts/compatibility.md#skills-and-optional-assignment-hooks)
