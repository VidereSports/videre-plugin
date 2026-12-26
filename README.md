<h1 align="center">Videre Plugin</h1>

<p align="center"><img src="https://raw.githubusercontent.com/VidereSports/videre-plugin/main/src/assets/banner.svg" alt="Videre Plugin" width="100%"></p>

<div align="center">

<p>
<a href="https://www.npmjs.com/package/videre-mcp"><img src="https://img.shields.io/npm/v/videre-mcp" alt="npm"></a>
<a href="https://registry.modelcontextprotocol.io/servers/com.videresports/videre-mcp"><img src="https://img.shields.io/badge/MCP%20Registry-com.videresports%2Fvidere--mcp-blue" alt="MCP Registry"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/License-AGPL%20v3-green" alt="License: AGPL v3"></a>
</p>

</div>

Agent packaging for the Videre API: the hosted MCP server at
`https://videresports.com/api/mcp`, the `videre-api` skill, and a command
that installs both. No server code lives here.

## HARNESS

```bash
videre-harness          # every detected harness
videre-harness --check  # report missing or stale entries; exit 1
```

Covers Claude Code, Codex, OpenCode, Cursor, VS Code, Gemini CLI,
Antigravity, Claude Desktop and Cline. Each harness is detected by its own
directory, only the Videre entry is written, and re-running is a no-op.
Options: `--harness <name>` (repeatable), `--endpoint <url>`, `--no-skill`,
`--json`.

The endpoint is stateless streamable HTTP with no authentication, so any
MCP client works. Claude Desktop is stdio-only and points at the
`videre-mcp` bridge from this installation.

## OTHER CLIENTS

- **Claude Code**: copy `.mcp.json` into a project, or use this repo as a
  marketplace: `claude plugin marketplace add VidereSports/videre-plugin`
  then `claude plugin install videre-football@videre`.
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

## TOOLS

The hosted server exposes eleven read-only tools. Projections always come
back as a floor, projection and ceiling with tiers and a source stamp.

| Tool | What it answers |
| --- | --- |
| `get_meta` | Seasons, weeks, scoring formats and the source stamp — call first |
| `get_projections` | One week of tiered projections, highest first |
| `get_season_totals` | Season-long totals per player |
| `get_movers` | Largest week-over-week projection changes |
| `get_waiver_wire` | Pickup candidates at or below a rostered-percentage cap |
| `compare_players` | Head-to-head comparison in one week |
| `get_player` | Every graded and ungraded week for one player |
| `get_player_deltas` | Real week-over-week movement for one player |
| `get_similar_players` | Closest play-style comparisons for a player-week |
| `get_trade_probability` | Win probability for a two-sided trade |
| `optimize_lineup` | Best assignment of players to lineup slots |

One markdown resource template is also exposed:
`videre://players/{player_id}` renders a single player's weekly projections as
markdown with the source stamp and the canonical player page link.

## TROUBLESHOOTING

- **Rate limits:** refusals name the retry delay (1 second for reads, 2
  seconds for heavy tools; REST sends a `Retry-After` header). Wait that
  long once and retry with a smaller request instead of hammering.
- **Stdio bridge:** logs go to stderr only, stdout is the MCP wire. The
  bridge connects lazily on the first request and retries on later ones,
  so a momentarily unreachable endpoint no longer kills the process at
  spawn. Point it elsewhere with the endpoint argument or
  `VIDERE_MCP_URL`.
- **No authentication:** the endpoint is public and read-only. Clients
  that insist on an auth header can send none; never put tokens in URLs.

## CONTENTS

- `.mcp.json`, `.claude-plugin/{plugin,marketplace}.json`: Claude Code
  registration, plugin and local marketplace.
- `skills/videre-api/SKILL.md`: how to use the tools. Projections are a floor,
  projection and ceiling, never bare point estimates; cite the source stamp on every
  numbers-bearing answer.
- `src/bin/videre-mcp.js`: stdio bridge, published as `videre-mcp`.
- `src/bin/videre-harness.js`: the harness command.
- `src/harness.js`: the shared harness library; `src/assets/`: listing images;
  `src/test/videre.test.mjs`: the suite `npm test` runs.
- `plugin.json`, `mcp.json`, `server.json`: OpenAI Agent Plugins and MCP
  Registry manifests.

## DOCS

[api-docs.html](https://videresports.com/api-docs.html) ·
[OpenAPI](https://videresports.com/.well-known/openapi.json) ·
[API catalog](https://videresports.com/.well-known/api-catalog) ·
[llms.txt](https://videresports.com/llms.txt) ·
[server card](https://videresports.com/.well-known/mcp/server-card.json)

The skill is also served at
`https://videresports.com/.well-known/agent-skills/videre-api/SKILL.md`,
indexed at `.../agent-skills/index.json`. Keep the copies in sync.

## PUBLIC LISTINGS

- [MCP Registry](https://registry.modelcontextprotocol.io/servers/com.videresports/videre-mcp) — `com.videresports/videre-mcp`, remote and npm package entries with the brand icon.
- [npm](https://www.npmjs.com/package/videre-mcp) — the stdio bridge package, published by trusted publishing with provenance.
