#!/usr/bin/env node
// The app's dependency audit (D-076, D-133).
//
// Fails on any high or critical advisory in the runtime dependencies, except the accepted ones
// below. Each was checked to be out of the app's reach, and has no fix but a downgrade of Expo or
// react-native-svg. An accepted advisory that npm stops reporting is named, so it can be removed.
//
// Usage, from mobile/: node ../scripts/ci/npm-audit-gate.mjs
import { execFileSync } from 'node:child_process';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

export const ACCEPTED = new Map([
  [
    'GHSA-rwwr-mcmf-whxp',
    "plist, under Expo's config plugins: reads the project's own files at build time, not in the app",
  ],
  [
    'GHSA-42h4-gpjh-8xhf',
    "domutils, under react-native-svg's CSS entry, which the app never imports",
  ],
  ['GHSA-67qx-9g9r-35qr', 'domutils getFeed(), which parses feeds: nothing here calls it'],
]);

const BLOCKING = new Set(['high', 'critical']);

/** The advisories in an `npm audit --json` report, by id, that are high or critical. */
export function seriousAdvisories(report) {
  const found = new Map();
  for (const vulnerability of Object.values(report.vulnerabilities ?? {})) {
    for (const via of vulnerability.via ?? []) {
      if (typeof via !== 'object' || !BLOCKING.has(via.severity)) continue;
      found.set(via.url.split('/').pop(), `${via.severity}: ${via.title}`);
    }
  }
  return found;
}

/** What fails the build, what was let through, and accepted ids that npm no longer reports. */
export function judge(report, accepted = ACCEPTED) {
  const serious = seriousAdvisories(report);
  const blocking = [...serious].filter(([id]) => !accepted.has(id));
  const allowed = [...serious].filter(([id]) => accepted.has(id));
  const stale = [...accepted.keys()].filter((id) => !serious.has(id));
  return { blocking, allowed, stale };
}

function audit() {
  try {
    return execFileSync('npm', ['audit', '--omit=dev', '--json'], {
      encoding: 'utf8',
    });
  } catch (error) {
    // npm audit exits 1 whenever it finds anything; the report is still on stdout.
    if (typeof error.stdout === 'string' && error.stdout.trim()) return error.stdout;
    throw error;
  }
}

function report({ blocking, allowed, stale }) {
  for (const [id, what] of allowed) console.log(`accepted ${id} (${what}): ${ACCEPTED.get(id)}`);
  for (const id of stale) console.log(`no longer reported, remove it from the list: ${id}`);
  for (const [id, what] of blocking) console.error(`BLOCKING ${id} (${what})`);
  console.log(`${blocking.length} blocking, ${allowed.length} accepted`);
  return blocking.length ? 1 : 0;
}

const isMain = process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href;
if (isMain) {
  process.exitCode = report(judge(JSON.parse(audit())));
}
