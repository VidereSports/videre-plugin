// Manual network test: spawns the bridge over stdio and drives a full
// initialize -> tools/list -> tools/call exchange against the live
// endpoint. Run with: npm test (needs network access to videresports.com).
import { spawn } from "node:child_process";
import test from "node:test";
import assert from "node:assert/strict";

test("bridge forwards initialize, tools/list and tools/call", async () => {
  const child = spawn(process.execPath, ["bin/videre-mcp.js"], {
    stdio: ["pipe", "pipe", "pipe"],
  });
  const responses = new Map();
  let buffer = "";
  child.stdout.setEncoding("utf8");
  child.stdout.on("data", (chunk) => {
    buffer += chunk;
    for (;;) {
      const end = buffer.indexOf("\n");
      if (end === -1) break;
      const line = buffer.slice(0, end).trim();
      buffer = buffer.slice(end + 1);
      if (!line) continue;
      const message = JSON.parse(line);
      if (message.id !== undefined) responses.set(message.id, message);
    }
  });
  const send = (message) => child.stdin.write(`${JSON.stringify(message)}\n`);
  const waitFor = async (id) => {
    for (let attempt = 0; attempt < 100 && !responses.has(id); attempt++) {
      await new Promise((resolve) => setTimeout(resolve, 200));
    }
    assert.ok(responses.has(id), `no response for id ${id}`);
    return responses.get(id);
  };

  try {
    send({
      jsonrpc: "2.0",
      id: 1,
      method: "initialize",
      params: {
        protocolVersion: "2025-03-26",
        capabilities: {},
        clientInfo: { name: "bridge-test", version: "1.0.0" },
      },
    });
    const initialized = await waitFor(1);
    assert.equal(initialized.result.serverInfo.name, "videre");

    send({ jsonrpc: "2.0", method: "notifications/initialized" });
    send({ jsonrpc: "2.0", id: 2, method: "tools/list", params: {} });
    const listed = await waitFor(2);
    const names = listed.result.tools.map((tool) => tool.name);
    assert.ok(names.includes("get_meta"), names.join(","));
    assert.ok(names.includes("get_projections"), names.join(","));

    send({
      jsonrpc: "2.0",
      id: 3,
      method: "tools/call",
      params: { name: "get_meta", arguments: {} },
    });
    const called = await waitFor(3);
    assert.match(called.result.content[0].text, /database_published_at/);
  } finally {
    child.kill();
  }
});
