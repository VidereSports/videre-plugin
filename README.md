# Videre plugin

Agent packaging for the Videre API: the hosted MCP server at
`https://videresports.com/api/mcp`, the `videre-api` skill, and a connector
that installs both. No server code lives here.

## Connect

```bash
videre-connect          # every detected harness
videre-connect --check  # report missing or stale entries; exit 1
```

Covers Claude Code, Codex, OpenCode, Cursor, VS Code, Gemini CLI,
Antigravity, Claude Desktop and Cline. Each harness is detected by its own
directory, only the Videre entry is written, and re-running is a no-op.
Options: `--harness <name>` (repeatable), `--endpoint <url>`, `--no-skill`,
`--json`.

The endpoint is stateless streamable HTTP with no authentication, so any
MCP client works. Claude Desktop is stdio-only and points at the
`videre-mcp` bridge from this installation.

## Other clients

- **Claude Code**: copy `.mcp.json` into a project, or use this repo as a
  marketplace: `claude plugin marketplace add <path>` then
  `claude plugin install videre-football@videre`.
- **OpenCode** (`opencode.json`; the `servers` level is gone on 1.x):
  `"mcp": {"servers": {"videre": {"type": "remote", "url":
  "https://videresports.com/api/mcp", "oauth": false}}}`
- **Stdio-only clients** (Claude Desktop, Cursor, VS Code and others):
  `npx -y videre-mcp`, or
  `{"mcpServers": {"videre": {"command": "npx", "args": ["-y", "videre-mcp"]}}}`.
  VS Code uses the same shape under `servers` with `"type": "stdio"`.
- **Claude.ai / ChatGPT**: add the URL as a custom connector, authentication
  off.
- **Anything else**: point it at the URL with streamable HTTP. A bare
  `tools/list` works without an `initialize` handshake.

## Contents

- `.mcp.json`, `.claude-plugin/{plugin,marketplace}.json`: Claude Code
  registration, plugin and local marketplace.
- `skills/videre-api/SKILL.md`: how to use the tools. Projections are ranges
  (q10-q90), never bare point estimates; cite the source stamp on every
  numbers-bearing answer.
- `bin/videre-mcp.js`: stdio bridge, published as `videre-mcp`.
- `bin/videre-connect.js`: the harness connector.
- `plugin.json`, `mcp.json`, `server.json`: OpenAI Agent Plugins and MCP
  Registry manifests.

## Docs

[api-docs.html](https://videresports.com/api-docs.html) ·
[OpenAPI](https://videresports.com/.well-known/openapi.json) ·
[API catalog](https://videresports.com/.well-known/api-catalog) ·
[llms.txt](https://videresports.com/llms.txt) ·
[server card](https://videresports.com/.well-known/mcp/server-card.json)

The skill is also served at
`https://videresports.com/.well-known/agent-skills/videre-api/SKILL.md`,
indexed at `.../agent-skills/index.json`. Keep the copies in sync.
