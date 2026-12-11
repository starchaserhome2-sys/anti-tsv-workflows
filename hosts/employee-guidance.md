# Native skill and hook checks

## Codex

On 11 December 2026, Codex CLI `0.177.0-alpha.2.1` listed the bundled engineering-handoff skill through its native `skills/list` API in a fresh Git project. A signed-in ephemeral `gpt-6.2-astra` session received an explicit skill invocation, read the project's `SKILL.md`, used its requirement identifier for both liaison MCP calls, and returned the observer-rejection example from the body. The prompt supplied neither the identifier nor that example. [Reproduce the Codex check](check_codex_hooks.py) · [Codex skill discovery](https://learn.chatgpt.com/docs/build-skills)

In a separate fresh Codex profile, the native `hooks/list` inventory marked the supplied `preToolUse` and `postToolUse` definitions **untrusted**. The model probe used an unapproved copy of the project configuration in its temporary Git repository. Both synthetic `open_change` calls reached the local journal. The assigned case and the deliberately different case each had one event. The hook audit had zero rows. A worker that relies on cross-case prevention needs its operator to review and trust the exact definitions. Successful enforcement after review is unverified on this host. [Codex hook review](https://learn.chatgpt.com/docs/hooks)

From the repository root, use the Python interpreter in which you installed the package and an available model. The script uses a disposable journal.

```sh
python hosts/check_codex_hooks.py --model gpt-6.2-astra
```

## Hermes Agent

Hermes Agent `0.21.4` (upstream `836b5f82`) discovered the engineering-handoff skill in a temporary profile. Its native `skill_view` returned the skill body and the same prompt builder used by CLI `--skills` included it in the session prompt. The shell-hook registry requested consent for each of `pre_tool_call` and `post_tool_call`. With input closed, it registered zero hooks. A model-backed CLI probe exited before its first tool call because the isolated profile had no configured provider. No journal or post-hook audit was produced. The separate Hermes native registry probe covers the liaison-to-developer handoff. [Skill and consent probe](check_hermes_hooks.py) · [Native MCP handoff](check_hermes.py) · [Hermes shell hooks](https://hermesagent.com/docs/user-guide/features/hooks)

Run the script with the interpreter in the Hermes installation. Pass the workflow package's interpreter as its first argument. The optional `--model` attempts a real CLI turn through the temporary profile's OpenAI Codex provider. The probe writes its configuration and synthetic cases into that disposable profile.

```sh
<hermes-python> hosts/check_hermes_hooks.py <workflow-python> --model gpt-6.2-astra
```
