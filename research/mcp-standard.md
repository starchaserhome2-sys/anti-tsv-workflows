# Which parts of an MCP workflow travel between clients?

**Research date — 11 December 2026.** A client can run the same workflow when it can discover the server's tools, supply their typed inputs and interpret their results. Resuming that workflow in a fresh process adds a separate requirement. The application must be able to recover its progress. This chapter defines how to test both claims.

## Protocol baseline

The current published revision is **`2026-07-28`**. The maintainers tagged the stable release on 28 July 2026. Their 11 November announcement targets 30 March 2027 for the next revision. The `draft` pages track work in progress. [Versioning](https://modelcontextprotocol.io/docs/2026-07-28/learn/versioning) · [Release tag](https://github.com/modelcontextprotocol/modelcontextprotocol/releases/tag/2026-07-28) · [Release schedule](https://blog.modelcontextprotocol.io/posts/mcp-release-cycle/)

The current base protocol uses JSON-RPC 2.0 and stateless requests. Each request declares its protocol revision and client capabilities in `_meta`. A server must implement `server/discover` and return its supported versions, capabilities and identity. A client may call it up front or start with a versioned request. Both local stdio and Streamable HTTP are standard transports. This portfolio targets local stdio first. [Dated specification](https://modelcontextprotocol.io/specification/2026-07-28) · [Changes from 2025-11-25](https://modelcontextprotocol.io/specification/2026-07-28/changelog)

| Published server feature | Role in an evidence workflow | Wire-level test |
| --- | --- | --- |
| Tools | Run a repeatable check and return a result with a documented schema. | List tools, call a named tool with a known fixture, validate its result, then try an invalid input. |
| Resources | Make a source excerpt or a result artifact available at a stable URI. | If advertised, list resources and read the expected URI. Check its content against the fixture. |
| Prompts | Offer a user-selectable template that guides the agent through the evidence. | If advertised, retrieve a named prompt with arguments and inspect the returned messages. |

Each of these features is optional. A workflow can compose several calls. Its retry policy, durable progress and completion criteria are application decisions. [Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) · [Resources](https://modelcontextprotocol.io/specification/2026-07-28/server/resources) · [Prompts](https://modelcontextprotocol.io/specification/2026-07-28/server/prompts)

## Legacy evidence and compatibility tests

On 11 December 2026, the **earlier archival evidence server** answered the legacy handshake and returned method-not-found for current discovery. The public workflow package implements the dated stateless requests and legacy stdio initialization. Subprocess tests exercise both paths. [Protocol tests](../tests/test_protocol.py) · [Legacy lifecycle](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle)

| Test path | Expected evidence |
| --- | --- |
| Current protocol, fresh process | A `2026-07-28` request to `server/discover` returns that supported revision and the advertised features. A versioned `tools/list` and fixture `tools/call` succeed. |
| Legacy protocol, fresh process | `initialize` returns an agreed `2025-11-25` revision. The client sends `notifications/initialized`, lists tools and runs the same fixture. |
| Resume, fresh client and server process | The application reopens the saved run using its ID or an explicit checkpoint. Repeating a completed step preserves its result. The next step completes from the recorded inputs. |

For a resumable implementation, store the workflow version, input digests, completed step IDs and result references in application-owned state. Pass the run identifier as an ordinary tool argument. This makes recovery testable after a process restart and keeps the runtime independent of a connection's lifetime. [Protocol state and explicit handles](https://modelcontextprotocol.io/specification/2026-07-28/changelog)

## Optional extensions and host behavior

- **Tasks** is an official Beta extension intended for eventual promotion to core. It adds durable handles and polling for long-running operations. The July revision replaced the 2025 experimental Tasks API. Test Tasks only where the client and server advertise the relevant extension. A task handle tracks an operation. The application still owns the meaning of a completed workflow step. [Extension stages](https://modelcontextprotocol.io/extensions/overview) · [July changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog)
- **Skills over MCP** is an official Beta extension. `skills/list` and `skills/get` discover workflow instructions, and `resources/read` returns their contents. The host controls skill activation. Test a locally installed `SKILL.md` and a skill distributed through MCP independently. [Skills over MCP](https://skills.extensions.modelcontextprotocol.io/) · [Agent Skills format](https://agentskills.io/specification)
- **Code mode** is a host implementation pattern. A client can expose typed wrappers for MCP tools in a sandbox and return a compact result after composing several calls. The workflow can support ordinary direct calls and publish an `outputSchema` for hosts that generate these wrappers. [MCP client best practices](https://modelcontextprotocol.io/docs/2026-07-28/develop/clients/client-best-practices)

## Native client acceptance

Use one public fixture with an expected result. Record the package commit, client version and surface, transport, protocol revision, actual tool call and fixture result. For a skill or hook claim, also record the named skill that loaded or the event and observable effect. An Inspector run supplies an independent protocol check. A native-client row requires a run through that named client. [MCP Inspector](https://modelcontextprotocol.io/docs/tools/inspector)

The [native client matrix](../hosts/README.md) records which surface exercised each operation. In particular, the Codex app-server RPC, a model-driven Codex CLI session, the Hermes registry and the Antigravity SDK harness each establish different behavior. The [paired Codex study](rehearsal.md) records the decisions that the actual assessor models made.
