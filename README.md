<h1 align="center">Videre Plugin</h1>

<p align="center"><img src="videre-plugin/src/videre-plugin/assets/banner.svg" alt="Videre Plugin, created by Videre Sports" width="100%"></p>

<div align="center">

<p>
<a href="https://www.npmjs.com/package/videre-mcp"><img src="https://img.shields.io/npm/v/videre-mcp" alt="npm"></a>
<a href="https://registry.modelcontextprotocol.io/servers/com.videresports/videre-mcp"><img src="https://img.shields.io/badge/MCP%20Registry-com.videresports%2Fvidere--mcp-blue" alt="MCP Registry"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/license-AGPL--3.0-15803d" alt="License: AGPL-3.0"></a>
<a href="https://videresports.com"><img src="https://img.shields.io/badge/created%20by-Videre%20Sports-111513" alt="Created by Videre Sports"></a>
<a href="https://videresports.com"><img src="https://img.shields.io/badge/maintained%20by-Videre%20Sports-111513" alt="Maintained by Videre Sports"></a>
</p>

**Agent packaging for the Videre API: the hosted MCP server, the videre-api skill and a command that installs both.**

<p>
<a href="#overview"><b>Overview</b></a> ·
<a href="#installation"><b>Installation</b></a> ·
<a href="#clients"><b>Clients</b></a> ·
<a href="#tools"><b>Tools</b></a> ·
<a href="#troubleshooting"><b>Troubleshooting</b></a> ·
<a href="#repository-structure"><b>Repository Structure</b></a> ·
<a href="#contributing"><b>Contributing</b></a> ·
<a href="#license"><b>License</b></a> ·
<a href="#about"><b>About</b></a> ·
<a href="#contact"><b>Contact</b></a>
</p>

</div>

## Overview

Videre Plugin connects coding agents to the public Videre API. It holds three things: the hosted MCP server at `https://videresports.com/api/mcp`, the `videre-api` skill that teaches an agent the tools, and `videre-harness`, a command that registers the server and the skill in every harness it detects. No server code lives here.

> [!NOTE]
> The endpoint is stateless streamable HTTP with no authentication and read-only tools. Any MCP client can use it without this package.

## Installation

### Requirements

Node.js 18 or later.

### Harness Command

```bash
npx -y videre-harness          # every detected harness
npx -y videre-harness --check  # report missing or stale entries; exit 1
```

Covers Claude Code, Codex, OpenCode, Cursor, VS Code, Gemini CLI, Antigravity, Claude Desktop and Cline. Each harness is detected by its own directory, only the Videre entry is written, and re-running is a no-op. Options: `--harness <name>` (repeatable), `--endpoint <url>`, `--no-skill`, `--json`.

Claude Desktop is stdio-only and points at the `videre-mcp` bridge from this installation.

### Package

```bash
npm install -g videre-mcp
```

The bridge is also runnable without an install with `npx -y videre-mcp`.

### Testing

```bash
npm test
```

## Clients

- **Claude Code**: copy `videre-plugin/.mcp.json` into a project, or use this repository as a marketplace: `claude plugin marketplace add VidereSports/videre-plugin` then `claude plugin install videre-football@videre`.
- **OpenCode** (`opencode.json`; the `servers` level is gone on 1.x): `"mcp": {"servers": {"videre": {"type": "remote", "url": "https://videresports.com/api/mcp", "oauth": false}}}`
- **Stdio-only clients** (Claude Desktop, Cursor, VS Code and others): `npx -y videre-mcp`, or `{"mcpServers": {"videre": {"command": "npx", "args": ["-y", "videre-mcp"]}}}`. VS Code uses the same shape under `servers` with `"type": "stdio"`.
- **Claude.ai / ChatGPT**: add the URL as a custom connector, with authentication off.
- **Anything else**: point it at the URL with streamable HTTP. A bare `tools/list` works without an `initialize` handshake.

## Tools

The hosted server exposes eleven read-only tools. Projections always come back as a floor, projection and ceiling with tiers and a source stamp.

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

One markdown resource template is also exposed: `videre://players/{player_id}` renders a single player's weekly projections as markdown with the source stamp and the canonical player page link.

## Troubleshooting

- **Rate limits:** refusals name the retry delay (1 second for reads, 2 seconds for heavy tools; REST sends a `Retry-After` header). Wait that long once and retry with a smaller request instead of hammering.
- **Stdio bridge:** logs go to stderr only, stdout is the MCP wire. The bridge connects lazily on the first request and retries on later ones, so a momentarily unreachable endpoint no longer kills the process at spawn. Point it elsewhere with the endpoint argument or `VIDERE_MCP_URL`.
- **No authentication:** the endpoint is public and read-only. Clients that insist on an auth header can send none; never put tokens in URLs.

## Documentation

[llms.txt](https://videresports.com/llms.txt) · [server card](https://videresports.com/.well-known/mcp/server-card.json)

The skill is also served at `https://videresports.com/.well-known/agent-skills/videre-api/SKILL.md`, indexed at `.../agent-skills/index.json`. Keep the copies in sync.

Public listings:

- [MCP Registry](https://registry.modelcontextprotocol.io/servers/com.videresports/videre-mcp) — `com.videresports/videre-mcp`, remote and npm package entries with the brand icon.
- [npm](https://www.npmjs.com/package/videre-mcp) — the stdio bridge package, published by trusted publishing with provenance.

## Repository Structure

```
videre-plugin/
├── .claude-plugin/
├── .github/
│   ├── ISSUE_TEMPLATE/
│   ├── actions/
│   └── workflows/
├── videre-plugin/
│   ├── .claude-plugin/
│   ├── skills/
│   │   └── videre-api/
│   ├── src/
│   │   └── videre-plugin/
│   │       ├── assets/
│   │       └── bin/
│   ├── tests/
│   ├── .mcp.json
│   ├── mcp.json
│   └── plugin.json
├── .gitignore
├── CONTRIBUTING.md
├── LICENSE
├── README.md
├── eslint.code-rules.config.mjs
├── package.json
└── server.json
```

## Contributing

Contributions are welcome: new harnesses, clearer docs, or fixes to the bridge and the skill. Every change starts from an issue, and every branch is named `<type>/<issue-number>-<short-name>`, for example `feature/12-cursor-harness` or `fix/31-stale-check-exit-code`.

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for setup, branch types, checks, commit style and the pull request steps.

## License

Videre Plugin is available under the GNU Affero General Public License v3.0 (AGPL-3.0). See [`LICENSE`](LICENSE). Copyright (C) 2026 Videre Sports. The AGPL requires that anyone who changes Videre Plugin and runs it as a network service, or distributes it, offers the source code of their version to its users under the same license.

### Commercial License

Teams and companies that cannot meet the AGPL terms can get a commercial license from Videre Sports. Contact Videre Sports through [videresports.com/contact](https://videresports.com/contact).

## About

<p align="center">
<a href="https://videresports.com">
<img src="videre-plugin/src/videre-plugin/assets/logo.png" alt="Videre Sports" width="220">
</a>
</p>

<p align="center"><i>Providing Advanced Football Intelligence for Everyone</i></p>

<p align="center">
Videre Plugin is created and maintained by <a href="https://videresports.com"><b>Videre Sports</b></a>.
</p>

## Contact

<div align="center">
<table>
<tr>
<td><b>Bugs and Feature Requests</b></td>
<td><a href="https://github.com/VidereSports/videre-plugin/issues">Open a GitHub issue</a></td>
</tr>
<tr>
<td><b>Questions and Commercial Licenses</b></td>
<td><a href="https://videresports.com/contact">videresports.com/contact</a></td>
</tr>
</table>
</div>
