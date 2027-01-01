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
//   https://videresports.com/api/mcp.
//   --help and --version print and exit without connecting.
// Logs go to stderr only; stdout is the MCP wire. The upstream connection
// opens lazily on the first forwarded request and is retried on later
// requests, so the bridge still starts when the endpoint is momentarily
// unreachable instead of dying at spawn time.

import { readFileSync } from "node:fs";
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

const { version } = JSON.parse(
  readFileSync(new URL("../../../../package.json", import.meta.url), "utf8"),
);

if (process.argv[2] === "--help" || process.argv[2] === "-h") {
  process.stdout.write(
    `${
      "Usage: videre-mcp [endpoint-url]\n\n" +
      "Stdio bridge to the public Videre MCP server.\n" +
      "The endpoint defaults to $VIDERE_MCP_URL, then\n" +
      "https://videresports.com/api/mcp."
    }\n`,
  );
  process.exit(0);
}
if (process.argv[2] === "--version" || process.argv[2] === "-v") {
  process.stdout.write(`${version}\n`);
  process.exit(0);
}

const endpoint =
  process.argv[2] ||
  process.env.VIDERE_MCP_URL ||
  "https://videresports.com/api/mcp";

let upstream = null;
let connecting = null;

async function connectUpstream() {
  if (upstream) return upstream;
  connecting ??= (async () => {
    const candidate = new Client({ name: "videre-mcp-bridge", version });
    await candidate.connect(
      new StreamableHTTPClientTransport(new URL(endpoint)),
    );
    upstream = candidate;
    process.stderr.write(`videre-mcp: connected to ${endpoint}\n`);
    return candidate;
  })();
  try {
    return await connecting;
  } catch (error) {
    connecting = null;
    process.stderr.write(
      `videre-mcp: could not connect to ${endpoint}: ${error.message}\n`,
    );
    throw error;
  }
}

const server = new Server(
  { name: "videre", version },
  { capabilities: { tools: {}, resources: {}, prompts: {} } },
);
server.onerror = (error) =>
  process.stderr.write(`videre-mcp: ${error.message}\n`);
server.setRequestHandler(ListToolsRequestSchema, async () =>
  (await connectUpstream()).listTools(),
);
server.setRequestHandler(CallToolRequestSchema, async (request) =>
  (await connectUpstream()).callTool(request.params),
);
server.setRequestHandler(ListResourcesRequestSchema, async () =>
  (await connectUpstream()).listResources(),
);
server.setRequestHandler(ListResourceTemplatesRequestSchema, async () =>
  (await connectUpstream()).listResourceTemplates(),
);
server.setRequestHandler(ReadResourceRequestSchema, async (request) =>
  (await connectUpstream()).readResource(request.params),
);
server.setRequestHandler(ListPromptsRequestSchema, async () =>
  (await connectUpstream()).listPrompts(),
);
server.setRequestHandler(GetPromptRequestSchema, async (request) =>
  (await connectUpstream()).getPrompt(request.params),
);
server.setRequestHandler(PingRequestSchema, async () => ({}));

await server.connect(new StdioServerTransport());
