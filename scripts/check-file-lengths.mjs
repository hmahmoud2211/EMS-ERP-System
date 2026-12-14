#!/usr/bin/env node
// File-length check (Rule §2, D-003).
//
// Fails on screen files and reusable UI components over 150 physical lines.
// Warns on the "preferably" limits: hooks, API services, utilities, backend routers, backend services,
// and on screens past the 120-line refactor threshold.
// Tests, generated files, and migrations are exempt.
//
// Usage: node scripts/check-file-lengths.mjs [root]   (root defaults to the repository root)
import { readdirSync, readFileSync } from 'node:fs';
import { dirname, join, relative, resolve, sep } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const SKIPPED_DIRECTORIES = new Set([
  '.git', 'node_modules', '.venv', '.expo', 'dist', 'build', 'coverage', 'ios', 'android',
  '__pycache__', '.mypy_cache', '.pytest_cache', '.ruff_cache', 'web-build',
]);
const CHECKED_EXTENSIONS = /\.(tsx?|jsx?|mjs|py)$/;

const EXEMPT_PATTERNS = [
  /(^|\/)(tests?|__tests__)\//,
  /\.(test|spec)\.[jt]sx?$/,
  /(^|\/)(test_[^/]*|[^/]*_test|conftest)\.py$/,
  /^mobile\/src\/api\/generated\//,
  /^backend\/migrations\//,
];

const SCREEN_EXPORT = /export\s+(?:default\s+)?(?:async\s+)?(?:function|const|class)\s+[A-Z]\w*Screen\b|export\s+default\s+[A-Z]\w*Screen\b/;

// Ordered: the first matching rule applies.
export const RULES = [
  {
    id: 'screen',
    limit: 150,
    level: 'error',
    matches: (path, content) =>
      /^mobile\/src\/features\/[^/]+\/screens\/.+\.tsx$/.test(path) ||
      /^mobile\/app\/.+\.[jt]sx?$/.test(path) ||
      (/^mobile\/.+\.[jt]sx$/.test(path) && SCREEN_EXPORT.test(content)),
  },
  {
    id: 'ui-component',
    limit: 150,
    level: 'error',
    matches: (path) => /^mobile\/src\/(components|features\/[^/]+\/components)\/.+\.tsx$/.test(path),
  },
  {
    id: 'hook',
    limit: 120,
    level: 'warning',
    matches: (path) => /^mobile\/src\/(.+\/)?use[A-Z][^/]*\.tsx?$/.test(path),
  },
  {
    id: 'api-service',
    limit: 150,
    level: 'warning',
    matches: (path) => /^mobile\/src\/(api|features\/[^/]+\/api)\/.+\.ts$/.test(path),
  },
  {
    id: 'utility',
    limit: 150,
    level: 'warning',
    matches: (path) =>
      /^mobile\/src\/(.+\/)?utils\/.+\.tsx?$/.test(path) ||
      /^backend\/app\/(.+\/)?(utils|utilities)(\/.+)?\.py$/.test(path),
  },
  {
    id: 'backend-router',
    limit: 150,
    level: 'warning',
    matches: (path) => /^backend\/app\/(.+\/)?(router|routers\/[^/]+)\.py$/.test(path),
  },
  {
    id: 'backend-service',
    limit: 200,
    level: 'warning',
    matches: (path) => /^backend\/app\/(.+\/)?(service|services\/[^/]+)\.py$/.test(path),
  },
];

const SCREEN_REFACTOR_THRESHOLD = 120;

/** Physical lines, including blank and comment lines, and a final line without a trailing newline. */
export function countPhysicalLines(content) {
  if (content.length === 0) return 0;
  const newlines = content.split('\n').length - 1;
  return content.endsWith('\n') ? newlines : newlines + 1;
}

/** Returns the findings for one file, given its path relative to the root (POSIX separators). */
export function checkFile(path, content) {
  if (EXEMPT_PATTERNS.some((pattern) => pattern.test(path))) return [];
  const rule = RULES.find((candidate) => candidate.matches(path, content));
  if (!rule) return [];
  const lines = countPhysicalLines(content);
  if (lines > rule.limit) {
    return [{ path, lines, level: rule.level, rule: rule.id, limit: rule.limit }];
  }
  if (rule.id === 'screen' && lines > SCREEN_REFACTOR_THRESHOLD) {
    return [{ path, lines, level: 'warning', rule: 'screen-refactor', limit: SCREEN_REFACTOR_THRESHOLD }];
  }
  return [];
}

function* walk(directory) {
  for (const entry of readdirSync(directory, { withFileTypes: true })) {
    const fullPath = join(directory, entry.name);
    if (entry.isDirectory() && !SKIPPED_DIRECTORIES.has(entry.name)) yield* walk(fullPath);
    else if (entry.isFile() && CHECKED_EXTENSIONS.test(entry.name)) yield fullPath;
  }
}

export function checkTree(root) {
  const findings = [];
  let checked = 0;
  for (const fullPath of walk(root)) {
    const path = relative(root, fullPath).split(sep).join('/');
    checked += 1;
    findings.push(...checkFile(path, readFileSync(fullPath, 'utf8')));
  }
  findings.sort((a, b) => a.path.localeCompare(b.path));
  return { checked, findings };
}

function report({ checked, findings }) {
  const annotate = process.env.GITHUB_ACTIONS === 'true';
  for (const finding of findings) {
    const text = `${finding.path}: ${finding.lines} lines (${finding.rule} limit ${finding.limit})`;
    console.log(`${finding.level === 'error' ? 'ERROR  ' : 'WARNING'} ${text}`);
    if (annotate) console.log(`::${finding.level} file=${finding.path}::${text}`);
  }
  const errors = findings.filter((finding) => finding.level === 'error').length;
  const warnings = findings.length - errors;
  console.log(`File-length check: ${checked} files checked, ${errors} errors, ${warnings} warnings.`);
  return errors === 0 ? 0 : 1;
}

const isMain = process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href;
if (isMain) {
  const defaultRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..');
  process.exitCode = report(checkTree(resolve(process.argv[2] ?? defaultRoot)));
}
