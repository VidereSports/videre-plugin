/**
 * Author: Dylan Drummey
 * Created: 2026-12-06
 * Last updated: 2026-12-08
 * Description: The bridge against the live endpoint, the harness connector's
 * registrations, and the catalog's platform paths.
 */

import assert from "node:assert/strict";
import { spawn, spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import {
  buildHarnessCatalog,
  HarnessRegistration,
} from "../src/videre-plugin/harness.js";

test("bridge forwards initialize, tools/list and tools/call", async () => {
  const child = spawn(process.execPath, ["videre-plugin/src/videre-plugin/bin/videre-mcp.js"], {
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

test("bridge --version and --help exit without connecting", () => {
  const version = JSON.parse(
    readFileSync(new URL("../../package.json", import.meta.url), "utf8"),
  ).version;
  for (const [flag, expected] of [
    ["--version", version],
    ["-v", version],
    ["--help", "Usage: videre-mcp"],
    ["-h", "Usage: videre-mcp"],
  ]) {
    const result = spawnSync(process.execPath, ["videre-plugin/src/videre-plugin/bin/videre-mcp.js", flag], {
      encoding: "utf8",
      timeout: 10000,
    });
    assert.equal(result.status, 0, result.stderr);
    assert.ok(
      result.stdout.includes(expected),
      `${flag} printed ${JSON.stringify(result.stdout)}`,
    );
  }
});

/**
 * Author: Dylan Drummey
 * Created: 2026-12-06
 * Last updated: 2026-12-15
 * Description: Harness registration cases for videre-harness: JSON and JSONC
 * edits that keep unrelated settings, TOML section edits, skill install and
 * staleness, undetected harnesses, and the --check exit code.
 */


const HARNESS_BIN = fileURLToPath(new URL("../src/videre-plugin/bin/videre-harness.js", import.meta.url));
const TEST_ENDPOINT = "https://example.test/api/mcp";

function harnessHome() {
  const homeDirectory = mkdtempSync(join(tmpdir(), "videre-harness-"));
  for (const directory of [
    ".claude",
    ".codex",
    ".cursor",
    ".cline",
    ".gemini/config",
    ".config/opencode",
    "Library/Application Support/Code/User",
    "Library/Application Support/Claude",
  ]) {
    mkdirSync(join(homeDirectory, directory), { recursive: true });
  }
  const catalog = buildHarnessCatalog({ homeDirectory, platform: "darwin" });
  const registration = (name, options = {}) =>
    new HarnessRegistration(catalog.find((harness) => harness.name === name), {
      endpoint: TEST_ENDPOINT,
      bridgeCommand: { command: "/usr/bin/node", args: ["/bridge.js"] },
      ...options,
    });
  return { homeDirectory, catalog, registration };
}

test("registers the server in Claude Code and keeps every other setting", () => {
  const { homeDirectory, registration } = harnessHome();
  const configPath = join(homeDirectory, ".claude.json");
  writeFileSync(
    configPath,
    `${JSON.stringify({ mcpServers: { "aws-mcp": { command: "uvx" } }, numStartups: 3 }, null, 2)}\n`,
  );
  const claudeCode = registration("claude-code");

  assert.equal(claudeCode.inspect().server_status, "missing");
  claudeCode.registerServer();

  const firstText = readFileSync(configPath, "utf8");
  const parsed = JSON.parse(firstText);
  assert.deepEqual(parsed.mcpServers.videre, { type: "http", url: TEST_ENDPOINT });
  assert.deepEqual(parsed.mcpServers["aws-mcp"], { command: "uvx" });
  assert.equal(parsed.numStartups, 3);
  assert.equal(claudeCode.inspect().server_status, "current");

  claudeCode.registerServer();
  assert.equal(readFileSync(configPath, "utf8"), firstText);
});

test("keeps JSONC comments in the opencode config", () => {
  const { homeDirectory, registration } = harnessHome();
  const configPath = join(homeDirectory, ".config", "opencode", "opencode.json");
  writeFileSync(configPath, '{\n  // keep this comment\n  "model": "example-provider/example-model"\n}\n');
  const opencode = registration("opencode");

  opencode.registerServer();

  const text = readFileSync(configPath, "utf8");
  assert.match(text, /\/\/ keep this comment/);
  assert.match(text, /"model": "example-provider\/example-model"/);
  assert.match(text, /"videre"/);
  assert.equal(opencode.inspect().server_status, "current");
});

test("edits one TOML section in Codex and leaves the rest byte identical", () => {
  const { homeDirectory, registration } = harnessHome();
  const configPath = join(homeDirectory, ".codex", "config.toml");
  const original = 'model = "gpt-6.1-sol"\n\n[desktop]\nconversationDetailMode = "STEPS_COMMANDS"\n';
  writeFileSync(configPath, original);
  const codex = registration("codex");

  assert.equal(codex.inspect().server_status, "missing");
  codex.registerServer();

  const firstText = readFileSync(configPath, "utf8");
  assert.match(firstText, /\[mcp_servers\.videre\]\nurl = "https:\/\/example\.test\/api\/mcp"\n/);
  assert.match(firstText, /\[desktop\]\nconversationDetailMode = "STEPS_COMMANDS"\n/);
  assert.equal(codex.inspect().server_status, "current");

  codex.registerServer();
  assert.equal(readFileSync(configPath, "utf8"), firstText);

  const movedEndpoint = registration("codex", { endpoint: "https://moved.test/api/mcp" });
  assert.equal(movedEndpoint.inspect().server_status, "stale");
  movedEndpoint.registerServer();
  const movedText = readFileSync(configPath, "utf8");
  assert.equal(movedText.match(/\[mcp_servers\.videre\]/g).length, 1);
  assert.match(movedText, /url = "https:\/\/moved\.test\/api\/mcp"/);
});

test("installs the skill, reports it stale when edited, and restores it", () => {
  const { homeDirectory, registration } = harnessHome();
  const claudeCode = registration("claude-code");

  assert.equal(claudeCode.inspect().skill_status, "missing");
  claudeCode.registerSkill();
  assert.equal(claudeCode.inspect().skill_status, "current");

  writeFileSync(
    join(homeDirectory, ".claude", "skills", "videre-plugin", "SKILL.md"),
    "An older skill body.\n",
  );
  assert.equal(claudeCode.inspect().skill_status, "stale");

  claudeCode.registerSkill();
  assert.equal(claudeCode.inspect().skill_status, "current");
});

test("skips a harness that is not installed and never creates its config", () => {
  const homeDirectory = mkdtempSync(join(tmpdir(), "videre-harness-empty-"));
  mkdirSync(join(homeDirectory, ".codex"));
  const catalog = buildHarnessCatalog({ homeDirectory, platform: "darwin" });
  const codex = new HarnessRegistration(catalog.find((harness) => harness.name === "codex"), {
    endpoint: TEST_ENDPOINT,
    bridgeCommand: { command: "/usr/bin/node", args: ["/bridge.js"] },
  });
  const claudeCode = new HarnessRegistration(
    catalog.find((harness) => harness.name === "claude-code"),
    {
      endpoint: TEST_ENDPOINT,
      bridgeCommand: { command: "/usr/bin/node", args: ["/bridge.js"] },
    },
  );

  assert.equal(codex.isDetected(), true);
  assert.equal(claudeCode.isDetected(), false);
  assert.equal(claudeCode.registerServer(), "not_detected");
  assert.equal(claudeCode.inspect().server_status, "not_detected");
  assert.deepEqual(
    { server: claudeCode.inspect().server_status, skill: claudeCode.inspect().skill_status },
    { server: "not_detected", skill: "not_detected" },
  );
});

test("--check exits 1 while a harness is missing and 0 after registering it", () => {
  const { homeDirectory } = harnessHome();
  const environment = { ...process.env, HOME: homeDirectory };

  const before = spawnSync(
    process.execPath,
    [HARNESS_BIN, "--check", "--harness", "claude-code"],
    { env: environment, encoding: "utf8" },
  );
  assert.equal(before.status, 1);

  const register = spawnSync(process.execPath, [HARNESS_BIN, "--harness", "claude-code"], {
    env: environment,
    encoding: "utf8",
  });
  assert.equal(register.status, 0);

  const after = spawnSync(
    process.execPath,
    [HARNESS_BIN, "--check", "--harness", "claude-code"],
    { env: environment, encoding: "utf8" },
  );
  assert.equal(after.status, 0);
});

/**
 * Author: Dylan Drummey
 * Created: 2026-12-08
 * Last updated: 2026-12-08
 * Description: The harness catalog paths per platform, and the shape every
 * descriptor must keep for the connector.
 */


const HOME = "/home/person";

function harness(catalog, name) {
  return catalog.find((entry) => entry.name === name);
}

test("every harness appears once with a config, detection directory and entry", () => {
  const catalog = buildHarnessCatalog({ homeDirectory: HOME, platform: "darwin" });
  const names = catalog.map((entry) => entry.name);
  assert.equal(new Set(names).size, names.length);
  assert.deepEqual(names, [
    "claude-code",
    "codex",
    "opencode",
    "cursor",
    "vscode",
    "gemini-cli",
    "antigravity",
    "claude-desktop",
    "cline",
  ]);
  for (const entry of catalog) {
    assert.ok(entry.config_path.startsWith(HOME), entry.name);
    assert.ok(entry.detection_directory.startsWith(HOME), entry.name);
    assert.ok(["json", "toml"].includes(entry.config_format), entry.name);
    assert.equal(typeof entry.server_entry, "function", entry.name);
  }
});

test("VS Code and Claude Desktop use each platform's application directory", () => {
  const cases = {
    darwin: "Library/Application Support",
    win32: "AppData/Roaming",
    linux: ".config",
  };
  for (const [platform, directory] of Object.entries(cases)) {
    const catalog = buildHarnessCatalog({ homeDirectory: HOME, platform });
    assert.equal(
      harness(catalog, "vscode").config_path,
      `${HOME}/${directory}/Code/User/mcp.json`,
      platform,
    );
    assert.equal(
      harness(catalog, "claude-desktop").config_path,
      `${HOME}/${directory}/Claude/claude_desktop_config.json`,
      platform,
    );
  }
});

test("home-relative harnesses keep their paths on every platform", () => {
  for (const platform of ["darwin", "win32", "linux"]) {
    const catalog = buildHarnessCatalog({ homeDirectory: HOME, platform });
    assert.equal(harness(catalog, "claude-code").config_path, `${HOME}/.claude.json`);
    assert.equal(harness(catalog, "codex").config_path, `${HOME}/.codex/config.toml`);
    assert.equal(
      harness(catalog, "opencode").config_path,
      `${HOME}/.config/opencode/opencode.json`,
    );
    assert.equal(harness(catalog, "cursor").config_path, `${HOME}/.cursor/mcp.json`);
    assert.equal(harness(catalog, "cline").config_path, `${HOME}/.cline/mcp.json`);
  }
});
