# Codex skill discovery and hook trust

On 11 December 2026, Codex CLI `0.177.0-alpha.2.1` listed the bundled engineering-handoff skill through its native `skills/list` API in a fresh Git project. An ephemeral session requesting GPT-6.2 Astra (`gpt-6.2-astra`) received an explicit skill invocation, read the project's `SKILL.md`, used its requirement identifier for both liaison MCP calls, and returned the observer-rejection example from the body. The prompt supplied neither the identifier nor that example. [Reproduce the Codex check](check_codex_hooks.py) · [Codex skill discovery](https://learn.chatgpt.com/docs/build-skills)

In a separate fresh Codex profile, the native `hooks/list` inventory marked the supplied `preToolUse` and `postToolUse` definitions **untrusted**. The model probe used an unapproved copy of the project configuration in its temporary Git repository. Both synthetic `open_change` calls reached the local journal. The assigned case and the deliberately different case each had one event. The hook audit had zero rows. A worker that relies on cross-case prevention needs its operator to review and trust the exact definitions. Successful enforcement after review is unverified on this host. [Codex hook review](https://learn.chatgpt.com/docs/hooks)

To repeat this check, use a signed-in Codex CLI with access to the requested model. Run the script from the repository root with the workflow package installed. It uses a disposable journal.

```sh
python hosts/check_codex_hooks.py --model gpt-6.2-astra
```

[Hook configuration](../hooks/README.md) · [Other clients’ skill and consent checks](compatibility.md#hermes-agent)
