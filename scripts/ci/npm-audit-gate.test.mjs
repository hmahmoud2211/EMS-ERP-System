// Self-tests for npm-audit-gate.mjs. Run with: node --test 'scripts/**/*.test.mjs'
import assert from 'node:assert/strict';
import { describe, test } from 'node:test';

import { ACCEPTED, judge, seriousAdvisories } from './npm-audit-gate.mjs';

const advisory = (id, severity, name = 'some-package') => ({
  name,
  severity,
  title: `${name} misbehaves`,
  url: `https://github.com/advisories/${id}`,
});

// npm lists an advisory under its package, and names the package under each one that depends on it.
const reportOf = (...advisories) => ({
  vulnerabilities: {
    'some-package': { via: advisories },
    'its-parent': { via: ['some-package'] },
  },
});

describe('the app dependency audit', () => {
  test('blocks a high or critical advisory that was not accepted', () => {
    const { blocking } = judge(
      reportOf(advisory('GHSA-high', 'high'), advisory('GHSA-crit', 'critical')),
      new Map(),
    );
    assert.deepEqual(
      blocking.map(([id]) => id),
      ['GHSA-high', 'GHSA-crit'],
    );
  });

  test('lets moderate and low advisories through, as before', () => {
    const report = reportOf(advisory('GHSA-mod', 'moderate'), advisory('GHSA-low', 'low'));
    assert.equal(seriousAdvisories(report).size, 0);
  });

  test('lets an accepted advisory through, and only that one', () => {
    const accepted = new Map([['GHSA-known', 'out of reach']]);
    const verdict = judge(
      reportOf(advisory('GHSA-known', 'high'), advisory('GHSA-new', 'high')),
      accepted,
    );
    assert.deepEqual(
      verdict.allowed.map(([id]) => id),
      ['GHSA-known'],
    );
    assert.deepEqual(
      verdict.blocking.map(([id]) => id),
      ['GHSA-new'],
    );
  });

  test('names an accepted advisory that npm no longer reports', () => {
    const verdict = judge(reportOf(), new Map([['GHSA-gone', 'fixed upstream']]));
    assert.deepEqual(verdict, {
      blocking: [],
      allowed: [],
      stale: ['GHSA-gone'],
    });
  });

  test('a report with nothing in it passes', () => {
    assert.deepEqual(judge({}, new Map()), {
      blocking: [],
      allowed: [],
      stale: [],
    });
  });

  test('each accepted advisory says why', () => {
    for (const [id, reason] of ACCEPTED) {
      assert.match(id, /^GHSA-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}$/);
      assert.ok(reason.length > 20, id);
    }
  });
});
