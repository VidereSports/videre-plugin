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
