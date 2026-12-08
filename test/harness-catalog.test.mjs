/**
 * Author: Dylan Drummey
 * Created: 2026-12-08
 * Last updated: 2026-12-08
 * Description: The harness catalog paths per platform, and the shape every
 * descriptor must keep for the connector.
 */

import assert from "node:assert/strict";
import { test } from "node:test";
import { buildHarnessCatalog } from "../src/harness-catalog.js";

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
