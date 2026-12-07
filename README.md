# Videre plugin

Agent packaging for the public Videre API: an MCP server registration and
the `videre-api` skill. The server itself is hosted by Videre at
`https://videresports.com/api/mcp` — this repo contains no server code.

## Contents

- `.mcp.json` — registers the remote Videre MCP server (streamable HTTP)
  with any MCP client that reads it.
- `.claude-plugin/plugin.json` — Claude Code plugin manifest for the same
  registration plus the bundled skill.
- `skills/videre-api/SKILL.md` — guidance for agents using the API/MCP
  tools: projections are ranges (q10-q90), never bare point estimates;
  cite the source stamp on every numbers-bearing answer.
- `bin/videre-connect.js` — registers the MCP server and the skill in
  every detected agent harness, or reports what is missing with
  `--check`.

## Connect every harness at once

`videre-connect` writes the Videre MCP server entry and the `videre-api`
skill into every harness it finds installed: Claude Code, Codex, OpenCode,
Cursor, VS Code, Gemini CLI, Antigravity, Claude Desktop and Cline. It
detects each harness by its own directory, edits only the Videre entry
(keeping every other setting, comment and TOML section byte identical),
and re-running it is a no-op.

```bash
videre-connect                # register in every detected harness
videre-connect --check        # report status; exits 1 if anything is missing or stale
videre-connect --harness codex --harness cursor
videre-connect --endpoint https://staging.example/api/mcp
videre-connect --no-skill     # MCP server only
videre-connect --json         # machine-readable results
```

Claude Desktop is stdio-only, so its entry points at the `videre-mcp`
bridge from the same installation that runs `videre-connect`.

## Connect your client

Every client below talks to the same public endpoint
(`https://videresports.com/api/mcp`, MCP streamable HTTP transport,
stateless, no authentication). There is no Videre-specific protocol to
implement: any client that speaks MCP over streamable HTTP works.

- **Claude Code** — install this plugin, or copy `.mcp.json` into a
  project (`"type": "http"` remote server). The repo doubles as a local
  marketplace:

  ```bash
  claude plugin marketplace add /path/to/videre-plugin
  claude plugin install videre-football@videre
  ```
- **OpenCode** — add to `opencode.json` (v2 shape; on OpenCode 1.x the
  `servers` level is absent):

  ```json
  {
    "mcp": {
      "servers": {
        "videre": {
          "type": "remote",
          "url": "https://videresports.com/api/mcp",
          "oauth": false
        }
      }
    }
  }
  ```

- **Stdio-only clients** (Claude Desktop, Cursor, VS Code, and any client
  that launches local server processes) — use the npm bridge package,
  which forwards stdio to the same endpoint:

  ```json
  {
    "mcpServers": {
      "videre": { "command": "npx", "args": ["-y", "videre-mcp"] }
    }
  }
  ```

  VS Code `.vscode/mcp.json` uses the same shape under a `"servers"` key
  with `"type": "stdio"`.

- **Claude.ai** — Settings → Connectors → Add custom connector → paste
  `https://videresports.com/api/mcp` (no OAuth; leave authentication off).
- **ChatGPT** — Settings → Connectors → Create → MCP server URL
  `https://videresports.com/api/mcp` (no authentication).
- **Any other MCP client** — point it at the URL above with the
  streamable HTTP transport. Stateless mode also answers a bare
  `tools/list` JSON-RPC request with no prior `initialize` handshake,
  which is how lightweight bridges (including cloud browser bridges)
  discover the tools.

## Use without the plugin

Point any MCP client at `https://videresports.com/api/mcp`, or call the
REST API directly. Human/agent documentation:

- API catalog: https://videresports.com/.well-known/api-catalog
- OpenAPI description: https://videresports.com/.well-known/openapi.json
- Documentation page: https://videresports.com/api-docs.html
- llms.txt: https://videresports.com/llms.txt
- MCP server card: https://videresports.com/.well-known/mcp/server-card.json

The skill also lives on the site at
https://videresports.com/.well-known/agent-skills/videre-api/SKILL.md
with a discovery index at
https://videresports.com/.well-known/agent-skills/index.json. Keep the
two copies in sync when the skill changes.
