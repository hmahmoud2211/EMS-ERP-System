import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { adminBootstrap, page } from '@tests/utils/fixtures';
import { glyphOf } from '@tests/utils/icons';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import type { Schema } from '@/api';
import { saveSession } from '@/storage/sessionStorage';
import { createTheme } from '@/theme';

import { changeRows, formatValue } from '../utils/auditValues';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const EVERYTHING = adminBootstrap(
  {
    'audit.view': 'organization',
    'audit.login_history.view': 'organization',
    'audit.security_events.view': 'organization',
  },
  ['audit'],
);
const SUSPENDED: Schema<'AuditEventRead'> = {
  id: 'e1',
  occurred_at: '2026-03-01T10:00:00Z',
  organization_id: 'org-1',
  actor_user_id: 'admin-1',
  actor_type: 'user',
  action: 'user.suspended',
  entity_type: 'user',
  entity_id: 'dana',
  request_id: 'req-1',
  ip_address: '203.0.113.7',
  user_agent: 'EMS ERP test',
  changes: {
    before: { status: 'active', password_hash: '[REDACTED]' },
    after: { status: 'suspended' },
  },
  details: { reason: 'Left the project' },
  chain_id: 'org-1',
  chain_seq: 42,
  prev_hash: 'a'.repeat(64),
  hash: 'b'.repeat(64),
};

function auditApi(bootstrap = EVERYTHING, intact = true) {
  return apiRoutes(
    {
      'get /audit-events': page([SUSPENDED]),
      'get /audit-events/e1': { status: 200, data: SUSPENDED },
      'post /audit-events/actions/verify-chain': {
        status: 200,
        data: {
          intact,
          chains: [
            {
              chain_id: 'org-1',
              organization_id: 'org-1',
              events: 42,
              intact,
              broken_at: intact ? null : 17,
            },
          ],
        },
      },
      'get /login-events': page([
        {
          id: 'l1',
          occurred_at: '2026-03-01T09:00:00Z',
          user_id: null,
          session_id: null,
          identifier_masked: 'd***@example.test',
          event_type: 'login_failure',
          failure_reason: 'invalid_credentials',
          ip_address: '203.0.113.9',
          user_agent: null,
          device_id: null,
        },
      ]),
      'get /security-events': page([
        {
          id: 's1',
          occurred_at: '2026-03-01T08:00:00Z',
          organization_id: 'org-1',
          user_id: 'dana',
          event_type: 'token_reuse',
          severity: 'critical',
          ip_address: null,
          details: null,
          audit_event_id: 'e0',
          alerted_at: null,
        },
      ]),
    },
    { '/me/bootstrap': bootstrap },
  );
}

describe('recorded values', () => {
  it('show field by field as before → after, keeping redactions', () => {
    expect(changeRows(SUSPENDED.changes)).toEqual([
      { key: 'status', label: 'status', value: 'active → suspended' },
      { key: 'password_hash', label: 'password_hash', value: '[REDACTED] → —' },
    ]);
    expect(changeRows({ after: { code: 'CAI' } })).toEqual([
      { key: 'code', label: 'code', value: 'CAI' },
    ]);
    expect(formatValue({ a: 1 })).toBe('{"a":1}');
    expect(formatValue(false)).toBe('false');
  });
});

describe('the audit trail', () => {
  it('opens from Modules with only the sections the role may read', async () => {
    answerApi(auditApi(adminBootstrap({ 'audit.login_history.view': 'organization' }, ['audit'])));
    const router = await startApp('/work');
    await fireEvent.press(await screen.findByRole('button', { name: 'Audit' }));

    await waitFor(() => expect(router.getPathname()).toBe('/admin/audit'));
    expect(screen.getByRole('button', { name: 'Login history' })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Audit log' })).not.toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Login history' }));
    expect(await screen.findByText('Sign-in failed')).toBeOnTheScreen();
    expect(screen.getByText(/^d\*\*\*@example\.test · 203\.0\.113\.9/)).toBeOnTheScreen();
    expect(
      screen.getByText(glyphOf('alert-circle-outline'), { includeHiddenElements: true }),
    ).toBeOnTheScreen();
  });

  it('lists events newest first and opens one with its redacted changes', async () => {
    answerApi(auditApi());
    await startApp('/admin/audit/events');
    await fireEvent.press(await screen.findByRole('button', { name: /^user\.suspended/ }));

    expect(await screen.findByText(/active → suspended/)).toBeOnTheScreen();
    expect(screen.getByText(/\[REDACTED\] → —/)).toBeOnTheScreen();
    expect(screen.getByText(/Left the project/)).toBeOnTheScreen();
    expect(requestsTo('get', '/audit-events')[0]?.params).toEqual({
      limit: 30,
      sort: '-occurred_at',
    });
  });

  it('verifies the chain and says when it is intact', async () => {
    answerApi(auditApi());
    await startApp('/admin/audit/events');
    await fireEvent.press(await screen.findByRole('button', { name: 'Verify the audit trail' }));

    expect(await screen.findByText('The audit trail is intact')).toBeOnTheScreen();
    expect(
      screen.getByText('42 events checked in 1 chains: none was changed or removed.'),
    ).toBeOnTheScreen();
  });

  it('says where a chain breaks', async () => {
    answerApi(auditApi(EVERYTHING, false));
    await startApp('/admin/audit/events');
    await fireEvent.press(await screen.findByRole('button', { name: 'Verify the audit trail' }));

    expect(await screen.findByText('The audit trail was changed')).toBeOnTheScreen();
    expect(screen.getByText(/breaks at event 17/)).toBeOnTheScreen();
  });

  it('offers no verification to a narrow grant', async () => {
    answerApi(auditApi(adminBootstrap({ 'audit.view': 'team' })));
    await startApp('/admin/audit/events');
    expect(await screen.findByText('user.suspended')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Verify the audit trail' })).not.toBeOnTheScreen();
  });

  it('shows security events with their severity', async () => {
    answerApi(auditApi());
    await startApp('/admin/audit/security');
    expect(await screen.findByText('A sign-in token was reused')).toBeOnTheScreen();
    const { status } = createTheme({ mode: 'light', direction: 'ltr', script: 'latin' }).theme;
    expect(screen.getByLabelText('Status: Critical')).toHaveStyle({
      backgroundColor: status.danger.bg,
    });
  });
});
