/**
 * Author: Dylan Drummey
 * Created: 2026-12-06
 * Last updated: 2026-12-08
 * Description: The agent harnesses Videre connects to, the JSON/JSONC/TOML
 * edits that register it, and one harness's registration state.
 */

import { randomBytes } from "node:crypto";
import {
  cpSync,
  existsSync,
  mkdirSync,
  readFileSync,
  renameSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { isDeepStrictEqual } from "node:util";
import { applyEdits, modify, parse } from "jsonc-parser";

export const VIDERE_MCP_ENDPOINT = "https://videresports.com/api/mcp";

function vscodeUserDirectory(homeDirectory, platform) {
  if (platform === "darwin") {
    return join(
      homeDirectory,
      "Library",
      "Application Support",
      "Code",
      "User",
    );
  }
  if (platform === "win32") {
    return join(homeDirectory, "AppData", "Roaming", "Code", "User");
  }
  return join(homeDirectory, ".config", "Code", "User");
}

function claudeDesktopDirectory(homeDirectory, platform) {
  if (platform === "darwin") {
    return join(homeDirectory, "Library", "Application Support", "Claude");
  }
  if (platform === "win32") {
    return join(homeDirectory, "AppData", "Roaming", "Claude");
  }
  return join(homeDirectory, ".config", "Claude");
}

/**
 * Build the harness catalog for one machine.
 *
 * @param {object} options
 * @param {string} options.homeDirectory The user's home directory.
 * @param {NodeJS.Platform} [options.platform] The operating system, defaulting to this process's.
 * @returns {Array<object>} One descriptor per harness.
 */
export function buildHarnessCatalog({
  homeDirectory,
  platform = process.platform,
}) {
  const vscodeDirectory = vscodeUserDirectory(homeDirectory, platform);
  const claudeDesktopConfigDirectory = claudeDesktopDirectory(
    homeDirectory,
    platform,
  );
  const geminiDirectory = join(homeDirectory, ".gemini");
  const opencodeDirectory = join(homeDirectory, ".config", "opencode");

  return [
    {
      name: "claude-code",
      config_path: join(homeDirectory, ".claude.json"),
      config_format: "json",
      server_path: ["mcpServers", "videre"],
      server_entry: ({ endpoint }) => ({ type: "http", url: endpoint }),
      skill_directory: join(homeDirectory, ".claude", "skills"),
      detection_directory: join(homeDirectory, ".claude"),
    },
    {
      name: "codex",
      config_path: join(homeDirectory, ".codex", "config.toml"),
      config_format: "toml",
      toml_section: "mcp_servers.videre",
      server_entry: ({ endpoint }) => ({ url: endpoint }),
      skill_directory: join(homeDirectory, ".codex", "skills"),
      detection_directory: join(homeDirectory, ".codex"),
    },
    {
      name: "opencode",
      config_path: join(opencodeDirectory, "opencode.json"),
      config_format: "json",
      server_path: ["mcp", "servers", "videre"],
      server_entry: ({ endpoint }) => ({ type: "remote", url: endpoint }),
      skill_directory: join(opencodeDirectory, "skills"),
      detection_directory: opencodeDirectory,
    },
    {
      name: "cursor",
      config_path: join(homeDirectory, ".cursor", "mcp.json"),
      config_format: "json",
      server_path: ["mcpServers", "videre"],
      server_entry: ({ endpoint }) => ({ url: endpoint }),
      skill_directory: join(homeDirectory, ".cursor", "skills"),
      detection_directory: join(homeDirectory, ".cursor"),
    },
    {
      name: "vscode",
      config_path: join(vscodeDirectory, "mcp.json"),
      config_format: "json",
      server_path: ["servers", "videre"],
      server_entry: ({ endpoint }) => ({ type: "http", url: endpoint }),
      skill_directory: null,
      detection_directory: vscodeDirectory,
    },
    {
      name: "gemini-cli",
      config_path: join(geminiDirectory, "settings.json"),
      config_format: "json",
      server_path: ["mcpServers", "videre"],
      server_entry: ({ endpoint }) => ({ type: "http", url: endpoint }),
      skill_directory: join(homeDirectory, ".agents", "skills"),
      detection_directory: geminiDirectory,
    },
    {
      name: "antigravity",
      config_path: join(geminiDirectory, "config", "mcp_config.json"),
      config_format: "json",
      server_path: ["mcpServers", "videre"],
      server_entry: ({ endpoint }) => ({ url: endpoint }),
      skill_directory: null,
      detection_directory: join(geminiDirectory, "config"),
    },
    {
      name: "claude-desktop",
      config_path: join(
        claudeDesktopConfigDirectory,
        "claude_desktop_config.json",
      ),
      config_format: "json",
      server_path: ["mcpServers", "videre"],
      server_entry: ({ bridgeCommand }) => bridgeCommand,
      skill_directory: null,
      detection_directory: claudeDesktopConfigDirectory,
    },
    {
      name: "cline",
      config_path: join(homeDirectory, ".cline", "mcp.json"),
      config_format: "json",
      server_path: ["mcpServers", "videre"],
      server_entry: ({ endpoint }) => ({
        type: "streamableHttp",
        url: endpoint,
        disabled: false,
      }),
      skill_directory: join(homeDirectory, ".cline", "skills"),
      detection_directory: join(homeDirectory, ".cline"),
    },
  ];
}

export function readConfigText(filePath) {
  return existsSync(filePath) ? readFileSync(filePath, "utf8") : "";
}

export function readJsonValue(text, valuePath) {
  let value = parse(text);
  for (const key of valuePath) {
    if (value === undefined || value === null) {
      return undefined;
    }
    value = value[key];
  }
  return value;
}

export function setJsonValue(text, valuePath, value) {
  const source = text.trim() === "" ? "{}\n" : text;
  const edits = modify(source, valuePath, value, {
    formattingOptions: { insertSpaces: true, tabSize: 2 },
  });
  const output = applyEdits(source, edits);
  return output.endsWith("\n") ? output : `${output}\n`;
}

function parseTomlScalar(rawValue) {
  const trimmed = rawValue.trim();
  if (trimmed.startsWith('"') && trimmed.endsWith('"')) {
    try {
      return JSON.parse(trimmed);
    } catch {
      return trimmed.slice(1, -1);
    }
  }
  if (trimmed === "true") {
    return true;
  }
  if (trimmed === "false") {
    return false;
  }
  const number = Number(trimmed);
  return Number.isNaN(number) ? trimmed : number;
}

function tomlScalar(value) {
  return typeof value === "string" ? JSON.stringify(value) : String(value);
}

function findTomlSection(lines, sectionName) {
  const header = `[${sectionName}]`;
  return lines.findIndex((line) => line.trim() === header);
}

export function readTomlSection(text, sectionName) {
  const lines = text.split("\n");
  const start = findTomlSection(lines, sectionName);
  if (start === -1) {
    return undefined;
  }
  const entries = {};
  for (let index = start + 1; index < lines.length; index++) {
    const line = lines[index].trim();
    if (line.startsWith("[")) {
      break;
    }
    if (line === "" || line.startsWith("#")) {
      continue;
    }
    const separator = line.indexOf("=");
    if (separator === -1) {
      continue;
    }
    entries[line.slice(0, separator).trim()] = parseTomlScalar(
      line.slice(separator + 1),
    );
  }
  return entries;
}

export function setTomlSection(text, sectionName, entries) {
  const lines = text.split("\n");
  const start = findTomlSection(lines, sectionName);
  const entryLines = Object.entries(entries).map(
    ([key, value]) => `${key} = ${tomlScalar(value)}`,
  );

  let output;
  if (start === -1) {
    const separator =
      text === "" || text.endsWith("\n\n")
        ? ""
        : text.endsWith("\n")
          ? "\n"
          : "\n\n";
    output = `${text}${separator}[${sectionName}]\n${entryLines.join("\n")}\n`;
  } else {
    let end = start + 1;
    while (end < lines.length && !lines[end].trim().startsWith("[")) {
      end++;
    }
    output = [
      ...lines.slice(0, start + 1),
      ...entryLines,
      ...lines.slice(end),
    ].join("\n");
  }
  return output.endsWith("\n") ? output : `${output}\n`;
}

export function writeConfigText(filePath, text) {
  mkdirSync(dirname(filePath), { recursive: true });
  const temporaryPath = `${filePath}.${process.pid}.${randomBytes(6).toString("hex")}.tmp`;
  writeFileSync(temporaryPath, text);
  renameSync(temporaryPath, filePath);
}

const SKILL_NAME = "videre-plugin";
const SKILL_SOURCE_DIRECTORY = fileURLToPath(
  new URL("../../skills/videre-plugin", import.meta.url),
);

export class HarnessRegistration {
  constructor(
    harness,
    { endpoint, bridgeCommand, skillSourceDirectory = SKILL_SOURCE_DIRECTORY },
  ) {
    this.harness = harness;
    this.endpoint = endpoint;
    this.bridgeCommand = bridgeCommand;
    this.skillSourceDirectory = skillSourceDirectory;
  }

  isDetected() {
    return existsSync(this.harness.detection_directory);
  }

  expectedServerEntry() {
    return this.harness.server_entry({
      endpoint: this.endpoint,
      bridgeCommand: this.bridgeCommand,
    });
  }

  registeredServerEntry(text) {
    if (this.harness.config_format === "toml") {
      return readTomlSection(text, this.harness.toml_section);
    }
    return readJsonValue(text, this.harness.server_path);
  }

  inspectServer() {
    if (!this.isDetected()) {
      return "not_detected";
    }
    const text = readConfigText(this.harness.config_path);
    if (text === "") {
      return "missing";
    }
    const actual = this.registeredServerEntry(text);
    if (actual === undefined) {
      return "missing";
    }
    return isDeepStrictEqual(actual, this.expectedServerEntry())
      ? "current"
      : "stale";
  }

  skillFilePath() {
    return join(this.harness.skill_directory, SKILL_NAME, "SKILL.md");
  }

  inspectSkill() {
    if (this.harness.skill_directory === null) {
      return "unsupported";
    }
    if (!this.isDetected()) {
      return "not_detected";
    }
    if (!existsSync(this.skillFilePath())) {
      return "missing";
    }
    const source = readFileSync(
      join(this.skillSourceDirectory, "SKILL.md"),
      "utf8",
    );
    return readFileSync(this.skillFilePath(), "utf8") === source
      ? "current"
      : "stale";
  }

  inspect() {
    return {
      name: this.harness.name,
      is_detected: this.isDetected(),
      server_status: this.inspectServer(),
      skill_status: this.inspectSkill(),
    };
  }

  registerServer() {
    if (!this.isDetected()) {
      return "not_detected";
    }
    const text = readConfigText(this.harness.config_path);
    const entry = this.expectedServerEntry();
    const nextText =
      this.harness.config_format === "toml"
        ? setTomlSection(text, this.harness.toml_section, entry)
        : setJsonValue(text, this.harness.server_path, entry);
    writeConfigText(this.harness.config_path, nextText);
    return "registered";
  }

  registerSkill() {
    if (this.harness.skill_directory === null) {
      return "unsupported";
    }
    if (!this.isDetected()) {
      return "not_detected";
    }
    const destination = join(this.harness.skill_directory, SKILL_NAME);
    mkdirSync(this.harness.skill_directory, { recursive: true });
    rmSync(destination, { recursive: true, force: true });
    cpSync(this.skillSourceDirectory, destination, { recursive: true });
    return "installed";
  }
}
