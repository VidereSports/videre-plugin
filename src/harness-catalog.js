/**
 * Author: Dylan Drummey
 * Created: 2026-12-06
 * Last updated: 2026-12-06
 * Description: The agent harnesses Videre can connect to, each with its MCP
 * server config location, config format, server entry shape, skill directory
 * and the directory that shows the harness is installed.
 */

import { join } from "node:path";

export const VIDERE_MCP_ENDPOINT = "https://videresports.com/api/mcp";

function vscodeUserDirectory(homeDirectory, platform) {
  if (platform === "darwin") {
    return join(homeDirectory, "Library", "Application Support", "Code", "User");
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
export function buildHarnessCatalog({ homeDirectory, platform = process.platform }) {
  const vscodeDirectory = vscodeUserDirectory(homeDirectory, platform);
  const claudeDesktopConfigDirectory = claudeDesktopDirectory(homeDirectory, platform);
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
      config_path: join(claudeDesktopConfigDirectory, "claude_desktop_config.json"),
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
      server_entry: ({ endpoint }) => ({ type: "streamableHttp", url: endpoint, disabled: false }),
      skill_directory: join(homeDirectory, ".cline", "skills"),
      detection_directory: join(homeDirectory, ".cline"),
    },
  ];
}
