/**
 * Author: Dylan Drummey
 * Created: 2026-12-06
 * Last updated: 2026-12-06
 * Description: One harness's Videre registration: whether its MCP server
 * entry and videre-api skill are current, and the writes that make them so.
 */

import { cpSync, existsSync, mkdirSync, readFileSync, rmSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { isDeepStrictEqual } from "node:util";
import {
  readConfigText,
  readJsonValue,
  readTomlSection,
  setJsonValue,
  setTomlSection,
  writeConfigText,
} from "./harness-config.js";

const SKILL_NAME = "videre-api";
const SKILL_SOURCE_DIRECTORY = fileURLToPath(new URL("../skills/videre-api", import.meta.url));

export class HarnessRegistration {
  constructor(harness, { endpoint, bridgeCommand, skillSourceDirectory = SKILL_SOURCE_DIRECTORY }) {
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
    return isDeepStrictEqual(actual, this.expectedServerEntry()) ? "current" : "stale";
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
    const source = readFileSync(join(this.skillSourceDirectory, "SKILL.md"), "utf8");
    return readFileSync(this.skillFilePath(), "utf8") === source ? "current" : "stale";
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
