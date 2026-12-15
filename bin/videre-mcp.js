#!/usr/bin/env node
// Stdio bridge to the hosted Videre MCP server.
//
// MCP clients that only speak stdio (Claude Desktop, Cursor, VS Code and
// other local-launch clients) get a local server process they can spawn;
// this bridge forwards every request to the public streamable-HTTP
// endpoint and returns the answers unchanged. Clients with native remote
// support should point straight at the endpoint instead — see README.md.
//
// Usage: videre-mcp [endpoint-url]
//   endpoint defaults to $VIDERE_MCP_URL, then
//   https://videresports.com/api/mcp. Logs go to stderr only; stdout is
//   the MCP wire.

import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StreamableHTTPClientTransport } from "@modelcontextprotocol/sdk/client/streamableHttp.js";
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import {
  CallToolRequestSchema,
  GetPromptRequestSchema,
  ListPromptsRequestSchema,
  ListResourceTemplatesRequestSchema,
  ListResourcesRequestSchema,
  ListToolsRequestSchema,
  PingRequestSchema,
  ReadResourceRequestSchema,
} from "@modelcontextprotocol/sdk/types.js";

const endpoint =
  process.argv[2] ||
  process.env.VIDERE_MCP_URL ||
  "https://videresports.com/api/mcp";

const client = new Client({ name: "videre-mcp-bridge", version: "1.0.0" });
try {
  await client.connect(new StreamableHTTPClientTransport(new URL(endpoint)));
} catch (error) {
  console.error(`videre-mcp: could not connect to ${endpoint}: ${error.message}`);
  process.exit(1);
}

const server = new Server(
  { name: "videre", version: "1.0.0" },
  { capabilities: { tools: {}, resources: {}, prompts: {} } },
);
server.setRequestHandler(ListToolsRequestSchema, async () => client.listTools());
server.setRequestHandler(CallToolRequestSchema, async (request) =>
  client.callTool(request.params),
);
server.setRequestHandler(ListResourcesRequestSchema, async () =>
  client.listResources(),
);
server.setRequestHandler(ListResourceTemplatesRequestSchema, async () =>
  client.listResourceTemplates(),
);
server.setRequestHandler(ReadResourceRequestSchema, async (request) =>
  client.readResource(request.params),
);
server.setRequestHandler(ListPromptsRequestSchema, async () =>
  client.listPrompts(),
);
server.setRequestHandler(GetPromptRequestSchema, async (request) =>
  client.getPrompt(request.params),
);
server.setRequestHandler(PingRequestSchema, async () => ({}));

await server.connect(new StdioServerTransport());
