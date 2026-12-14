// Self-tests for check-file-lengths.mjs. Run with: node --test scripts/
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { after, describe, test } from 'node:test';
import { fileURLToPath } from 'node:url';

import { checkFile, checkTree, countPhysicalLines } from './check-file-lengths.mjs';

const SCRIPT = join(dirname(fileURLToPath(import.meta.url)), 'check-file-lengths.mjs');
const lines = (count, { trailingNewline = true } = {}) =>
  Array.from({ length: count }, (_, index) => `const line${index} = ${index};`).join('\n') +
  (trailingNewline ? '\n' : '');

const roots = [];
function makeTree(files) {
  const root = mkdtempSync(join(tmpdir(), 'file-lengths-'));
  roots.push(root);
  for (const [path, content] of Object.entries(files)) {
    mkdirSync(dirname(join(root, path)), { recursive: true });
    writeFileSync(join(root, path), content);
  }
  return root;
}
after(() => roots.forEach((root) => rmSync(root, { recursive: true, force: true })));

describe('countPhysicalLines', () => {
  test('counts an empty file as zero lines', () => assert.equal(countPhysicalLines(''), 0));
  test('counts lines ending with a newline', () => assert.equal(countPhysicalLines('a\nb\n'), 2));
  test('counts a final line without a trailing newline', () => assert.equal(countPhysicalLines('a\nb'), 2));
  test('counts blank lines', () => assert.equal(countPhysicalLines('\n\n\n'), 3));
  test('counts CRLF line endings once', () => assert.equal(countPhysicalLines('a\r\nb\r\n'), 2));
});

describe('screens (hard limit 150)', () => {
  const screen = 'mobile/src/features/projects/screens/ProjectsScreen.tsx';

  test('accepts a screen of exactly 150 lines, with a refactor warning', () => {
    assert.deepEqual(checkFile(screen, lines(150)).map((f) => [f.level, f.rule]), [['warning', 'screen-refactor']]);
  });
  test('fails a feature screen of 151 lines', () => {
    assert.deepEqual(checkFile(screen, lines(151)).map((f) => [f.level, f.rule]), [['error', 'screen']]);
  });
  test('counts a final line without a newline toward the limit', () => {
    assert.equal(checkFile(screen, lines(151, { trailingNewline: false }))[0].level, 'error');
  });
  test('fails an Expo Router route file over 150 lines', () => {
    assert.equal(checkFile('mobile/app/(protected)/projects/[projectId].tsx', lines(151))[0].rule, 'screen');
  });
  test('fails any mobile file whose export is a *Screen component', () => {
    const content = `export function OrphanScreen() {}\n${lines(150)}`;
    assert.equal(checkFile('mobile/src/misc/Orphan.tsx', content)[0].rule, 'screen');
  });
  test('does not treat a re-export of a screen as a screen', () => {
    const content = `export { ProjectsScreen } from './screens/ProjectsScreen';\n${lines(200)}`;
    assert.deepEqual(checkFile('mobile/src/features/projects/index.ts', content), []);
  });
  test('accepts a screen under the refactor threshold silently', () => {
    assert.deepEqual(checkFile(screen, lines(120)), []);
  });
});

describe('other limits', () => {
  test('fails a shared UI component over 150 lines', () => {
    assert.equal(checkFile('mobile/src/components/AppButton.tsx', lines(151))[0].level, 'error');
  });
  test('fails a feature component over 150 lines', () => {
    assert.equal(checkFile('mobile/src/features/crm/components/LeadCard.tsx', lines(151))[0].level, 'error');
  });
  const softCases = [
    ['hook', 'mobile/src/features/crm/hooks/useLeadsScreen.ts', 120],
    ['api-service', 'mobile/src/features/crm/api/crmApi.ts', 150],
    ['utility', 'mobile/src/utils/format.ts', 150],
    ['backend-router', 'backend/app/modules/organizations/router.py', 150],
    ['backend-service', 'backend/app/modules/organizations/service.py', 200],
    ['backend-service', 'backend/app/modules/finance/services/posting.py', 200],
  ];
  for (const [rule, path, limit] of softCases) {
    test(`warns on a ${rule} over ${limit} lines, and accepts ${limit}`, () => {
      assert.deepEqual(checkFile(path, lines(limit)), []);
      assert.deepEqual(checkFile(path, lines(limit + 1)).map((f) => [f.level, f.rule]), [['warning', rule]]);
    });
  }
});

describe('exemptions', () => {
  const exempt = [
    'mobile/src/features/crm/screens/__tests__/LeadsScreen.test.tsx',
    'mobile/src/components/AppButton.test.tsx',
    'mobile/src/api/generated/schema.ts',
    'backend/migrations/versions/0001_baseline.py',
    'backend/tests/test_health.py',
    'backend/app/modules/organizations/tests/test_service.py',
  ];
  for (const path of exempt) {
    test(`exempts ${path}`, () => assert.deepEqual(checkFile(path, lines(900)), []));
  }
});

describe('command line', () => {
  const run = (root) => spawnSync(process.execPath, [SCRIPT, root], { encoding: 'utf8' });

  test('exits 1 when a screen is over the limit', () => {
    const result = run(makeTree({ 'mobile/src/features/x/screens/XScreen.tsx': lines(151) }));
    assert.equal(result.status, 1);
    assert.match(result.stdout, /ERROR +mobile\/src\/features\/x\/screens\/XScreen\.tsx: 151 lines/);
  });
  test('exits 0 when there are only warnings', () => {
    const result = run(makeTree({ 'backend/app/modules/x/service.py': lines(201) }));
    assert.equal(result.status, 0);
    assert.match(result.stdout, /0 errors, 1 warnings/);
  });
  test('skips node_modules and other generated folders', () => {
    const root = makeTree({ 'mobile/node_modules/pkg/screens/BigScreen.tsx': lines(500) });
    assert.deepEqual(checkTree(root).findings, []);
  });
});
