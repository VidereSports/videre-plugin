/**
 * Author: Dylan Drummey
 * Created: 2026-12-06
 * Last updated: 2026-12-06
 * Description: Harness registration cases for videre-connect: JSON and JSONC
 * edits that keep unrelated settings, TOML section edits, skill install and
 * staleness, undetected harnesses, and the --check exit code.
 */

import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { buildHarnessCatalog } from "../src/harness-catalog.js";
import { HarnessRegistration } from "../src/harness-registration.js";

const CONNECT_BIN = fileURLToPath(new URL("../bin/videre-connect.js", import.meta.url));
const TEST_ENDPOINT = "https://example.test/api/mcp";

function harnessHome() {
  const homeDirectory = mkdtempSync(join(tmpdir(), "videre-connect-"));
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
  writeFileSync(configPath, '{\n  // keep this comment\n  "model": "mac-mini/qwen3.5-9b"\n}\n');
  const opencode = registration("opencode");

  opencode.registerServer();

  const text = readFileSync(configPath, "utf8");
  assert.match(text, /\/\/ keep this comment/);
  assert.match(text, /"model": "mac-mini\/qwen3\.5-9b"/);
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
    join(homeDirectory, ".claude", "skills", "videre-api", "SKILL.md"),
    "An older skill body.\n",
  );
  assert.equal(claudeCode.inspect().skill_status, "stale");

  claudeCode.registerSkill();
  assert.equal(claudeCode.inspect().skill_status, "current");
});

test("skips a harness that is not installed and never creates its config", () => {
  const homeDirectory = mkdtempSync(join(tmpdir(), "videre-connect-empty-"));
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
    [CONNECT_BIN, "--check", "--harness", "claude-code"],
    { env: environment, encoding: "utf8" },
  );
  assert.equal(before.status, 1);

  const register = spawnSync(process.execPath, [CONNECT_BIN, "--harness", "claude-code"], {
    env: environment,
    encoding: "utf8",
  });
  assert.equal(register.status, 0);

  const after = spawnSync(
    process.execPath,
    [CONNECT_BIN, "--check", "--harness", "claude-code"],
    { env: environment, encoding: "utf8" },
  );
  assert.equal(after.status, 0);
});
