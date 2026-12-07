/**
 * Author: Dylan Drummey
 * Created: 2026-12-06
 * Last updated: 2026-12-06
 * Description: Reads and writes harness config files. JSON and JSONC keep
 * every unrelated setting and comment through jsonc-parser edits; TOML is
 * edited one section at a time so the rest of a harness config stays byte
 * identical.
 */

import { randomBytes } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";
import { applyEdits, modify, parse } from "jsonc-parser";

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
    entries[line.slice(0, separator).trim()] = parseTomlScalar(line.slice(separator + 1));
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
    const separator = text === "" || text.endsWith("\n\n") ? "" : text.endsWith("\n") ? "\n" : "\n\n";
    output = `${text}${separator}[${sectionName}]\n${entryLines.join("\n")}\n`;
  } else {
    let end = start + 1;
    while (end < lines.length && !lines[end].trim().startsWith("[")) {
      end++;
    }
    output = [...lines.slice(0, start + 1), ...entryLines, ...lines.slice(end)].join("\n");
  }
  return output.endsWith("\n") ? output : `${output}\n`;
}

export function writeConfigText(filePath, text) {
  mkdirSync(dirname(filePath), { recursive: true });
  const temporaryPath = `${filePath}.${process.pid}.${randomBytes(6).toString("hex")}.tmp`;
  writeFileSync(temporaryPath, text);
  renameSync(temporaryPath, filePath);
}
