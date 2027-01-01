#!/usr/bin/env node
/**
 * Author: Dylan Drummey
 * Created: 2026-12-06
 * Last updated: 2026-12-06
 * Description: Registers the Videre MCP server and the videre-plugin skill in
 * every detected agent harness, or reports which harnesses are missing or
 * stale with --check.
 */

import { homedir } from "node:os";
import process from "node:process";
import { parseArgs } from "node:util";
import { fileURLToPath } from "node:url";
import {
  buildHarnessCatalog,
  HarnessRegistration,
  VIDERE_MCP_ENDPOINT,
} from "../harness.js";

const USAGE = `Usage: videre-harness [options]

Registers the Videre MCP server and the videre-plugin skill in every detected
agent harness.

Options:
  --check              Report status without writing anything; exits 1 when a
                       detected harness is missing or stale
  --harness <name>     Limit to one harness (repeatable)
  --endpoint <url>     MCP endpoint (default: $VIDERE_MCP_URL or ${VIDERE_MCP_ENDPOINT})
  --no-skill           Register the MCP server only
  --json               Print machine-readable results
  -h, --help           Show this help

Harnesses: ${buildHarnessCatalog({ homeDirectory: homedir() })
  .map((harness) => harness.name)
  .join(", ")}`;

const { values } = parseArgs({
  options: {
    check: { type: "boolean", default: false },
    harness: { type: "string", multiple: true },
    endpoint: { type: "string" },
    "no-skill": { type: "boolean", default: false },
    json: { type: "boolean", default: false },
    help: { type: "boolean", short: "h", default: false },
  },
});

if (values.help) {
  process.stdout.write(`${USAGE}\n`);
  process.exit(0);
}

const endpoint =
  values.endpoint ?? process.env.VIDERE_MCP_URL ?? VIDERE_MCP_ENDPOINT;
const bridgeCommand = {
  command: process.execPath,
  args: [fileURLToPath(new URL("./videre-mcp.js", import.meta.url))],
};
const catalog = buildHarnessCatalog({
  homeDirectory: homedir(),
  platform: process.platform,
});
const requestedNames = values.harness ?? [];
const unknownNames = requestedNames.filter(
  (name) => !catalog.some((harness) => harness.name === name),
);
if (unknownNames.length > 0) {
  process.stderr.write(`Unknown harness: ${unknownNames.join(", ")}\n`);
  process.stderr.write(
    `Known harnesses: ${catalog.map((harness) => harness.name).join(", ")}\n`,
  );
  process.exit(2);
}

const selectedHarnesses =
  requestedNames.length === 0
    ? catalog
    : catalog.filter((harness) => requestedNames.includes(harness.name));

const registrations = selectedHarnesses.map(
  (harness) => new HarnessRegistration(harness, { endpoint, bridgeCommand }),
);

const results = registrations.map((registration) => {
  if (values.check) {
    return registration.inspect();
  }
  if (registration.isDetected()) {
    registration.registerServer();
    if (!values["no-skill"]) {
      registration.registerSkill();
    }
  }
  return registration.inspect();
});

if (values.json) {
  process.stdout.write(
    `${JSON.stringify({ endpoint, harnesses: results }, null, 2)}\n`,
  );
} else {
  process.stdout.write(`videre  ${endpoint}\n`);
  process.stdout.write("\n");
  const nameWidth = Math.max(...results.map((result) => result.name.length));
  for (const result of results) {
    const server = `server ${result.server_status}`.padEnd(24);
    process.stdout.write(
      `${result.name.padEnd(nameWidth)}  ${server} skill ${result.skill_status}\n`,
    );
  }
}

const hasWorkRemaining = results.some(
  (result) =>
    result.is_detected &&
    ["missing", "stale"].some(
      (status) =>
        result.server_status === status || result.skill_status === status,
    ),
);
process.exit(values.check && hasWorkRemaining ? 1 : 0);
