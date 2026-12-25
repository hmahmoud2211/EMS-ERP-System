import { apiWith, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { syntheticBootstrap, syntheticUser } from '@tests/utils/bootstrap';
import { answerApi, apiRequests } from '@tests/utils/mockApi';
import { envelope, type MockAnswer } from '@tests/utils/mockTransport';
import { router as appRouter } from 'expo-router';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';
import type { ReactElement } from 'react';

import { canShowEntry, type EntryRequirement } from '@/permissions';
import { saveSession } from '@/storage/sessionStorage';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const session = (id: string, current = false) => ({
  id,
  device_name: null,
  platform: 'ios',
  app_version: '1.0.0',
  ip_network: null,
  created_at: '2026-02-01T12:00:00Z',
  last_seen_at: '2026-03-01T12:00:00Z',
  expires_at: '2026-04-01T12:00:00Z',
  current,
});
const SESSIONS: MockAnswer = {
  status: 200,
  data: { items: [session('session-1', true), session('session-2')] },
};
const counted = (total: number): MockAnswer => ({
  status: 200,
  data: { items: [], page: { limit: 1, next_cursor: null, has_more: total > 1, total } },
});
const bootstrapWith = (overrides: Parameters<typeof syntheticBootstrap>[0]): MockAnswer => ({
  status: 200,
  data: syntheticBootstrap(overrides),
});
const sentTo = (url: string) => apiRequests.filter((request) => request.url === url);

// React Native's mock of the spinner drops what it is given, so this is what the screen gave it.
async function pullDown(inside: ReturnType<typeof screen.getByText>) {
  let node: typeof inside | null = inside;
  while (node && !node.props.refreshControl) node = node.parent;
  const spinner = node?.props.refreshControl as ReactElement<{ onRefresh: () => Promise<void> }>;
  await spinner.props.onRefresh();
}

describe('Home', () => {
  it('shows the company and the security status to every account', async () => {
    const user = syntheticUser({ mfa_enabled: true, email_verified_at: null });
    answerApi(apiWith({ '/me/bootstrap': bootstrapWith({ user }), '/me/sessions': SESSIONS }));
    await startApp('/home');

    expect(await screen.findByRole('button', { name: 'My profile' })).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Security' })).toBeOnTheScreen();
    expect(await screen.findByText('2')).toBeOnTheScreen();
    expect(screen.getByLabelText('Status: On')).toBeOnTheScreen();
    expect(screen.getByLabelText('Status: Not verified')).toBeOnTheScreen();
    expect(screen.getByText(/Demo Company/)).toBeOnTheScreen();
    // Without the lists' permissions, none of their figures, and no requests for them.
    expect(screen.queryByText('Active users')).not.toBeOnTheScreen();
    expect(sentTo('/users')).toHaveLength(0);
  });

  it('opens the profile from the photo, and security from its widget', async () => {
    answerApi(apiWith({ '/me/sessions': SESSIONS }));
    const router = await startApp('/home');
    await fireEvent.press(await screen.findByRole('button', { name: 'My profile' }));
    await waitFor(() => expect(router.getPathname()).toBe('/profile'));

    await act(() => appRouter.back());
    await fireEvent.press(await screen.findByRole('button', { name: 'Security' }));
    await waitFor(() => expect(router.getPathname()).toBe('/settings/security'));
  });

  it('counts the active records of each list the user may see', async () => {
    const permissions = { 'users.view': 'organization', 'employees.view': 'organization' };
    answerApi(
      apiWith({
        '/me/bootstrap': bootstrapWith({ permissions }),
        '/me/sessions': SESSIONS,
        '/users': counted(12),
        '/employees': counted(1204),
      }),
    );
    await startApp('/home');

    expect(await screen.findByLabelText('Active users: 12')).toBeOnTheScreen();
    expect(screen.getByLabelText('Active employees: 1,204')).toBeOnTheScreen();
    expect(screen.queryByText('Active departments')).not.toBeOnTheScreen();
    expect(sentTo('/departments')).toHaveLength(0);
    expect(sentTo('/users')[0]?.params).toEqual({
      status: 'active',
      limit: 1,
      include_total: true,
    });
  });

  it('says why a count is missing, with Retry', async () => {
    const permissions = { 'organizations.view': 'organization' };
    const limited = envelope('rate_limited', 'Too many requests. Try again in a minute.');
    answerApi(
      apiWith({
        '/me/bootstrap': bootstrapWith({ permissions }),
        '/me/sessions': SESSIONS,
        '/departments': { status: 429, data: limited },
      }),
    );
    await startApp('/home');

    expect(await screen.findByText('Too many requests. Try again in a minute.')).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'My profile' })).toBeOnTheScreen();
    answerApi(
      apiWith({
        '/me/bootstrap': bootstrapWith({ permissions }),
        '/me/sessions': SESSIONS,
        '/departments': counted(5),
      }),
    );
    await fireEvent.press(screen.getByRole('button', { name: 'Try again' }));
    expect(await screen.findByLabelText('Active departments: 5')).toBeOnTheScreen();
  });

  it('asks for everything on it again when it is pulled down', async () => {
    answerApi(apiWith({ '/me/sessions': SESSIONS }));
    await startApp('/home');
    expect(await screen.findByText('2')).toBeOnTheScreen();
    const more = {
      items: [session('session-1', true), session('session-2'), session('session-3')],
    };
    answerApi(apiWith({ '/me/sessions': { status: 200, data: more } }));
    await act(() => pullDown(screen.getByText('Security')));
    expect(await screen.findByText('3')).toBeOnTheScreen();
  });

  it('asks an account whose role needs MFA to set it up, and takes it there', async () => {
    answerApi(
      apiWith({
        '/me/bootstrap': bootstrapWith({ mfa_enrollment_required: true }),
        '/me/sessions': SESSIONS,
      }),
    );
    const router = await startApp('/home');

    expect(
      await screen.findByRole('header', { name: 'Set up two-step verification' }),
    ).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Set up now' }));
    await waitFor(() => expect(router.getPathname()).toBe('/settings/security/two-step'));
  });
});

describe('the stock and purchasing figures', () => {
  const ALL = {
    'inventory.view': 'branch',
    'procurement.view': 'organization',
    'procurement.prices.view': 'organization',
    'procurement.supplier_invoices.view': 'organization',
    'procurement.match_exceptions.approve': 'organization',
  };
  const modules = ['inventory', 'procurement'];
  const sums = [
    { amount: '125000.00', currency: 'EGP' },
    { amount: '900.00', currency: 'USD' },
  ];
  const answer = (permissions: Record<string, string>) =>
    answerApi(
      apiWith({
        '/me/bootstrap': bootstrapWith({ permissions, modules }),
        '/me/sessions': SESSIONS,
        '/reorder-rules/due': counted(4),
        '/purchase-orders': counted(7),
        '/purchase-orders/commitments': { status: 200, data: { items: sums } },
        '/supplier-invoices': counted(3),
        '/warehouses': counted(0),
        '/suppliers': counted(0),
      }),
    );
  /** A card once it has its figure, which is read out after its name. */
  const figure = (name: string, text?: string) =>
    screen.findByRole('button', {
      name,
      ...(text ? { value: { text: new RegExp(`^${text}`) } } : {}),
    });

  it('count what is low, coming, and in question, and open the lists on it', async () => {
    answer(ALL);
    const router = await startApp('/home');
    expect(await figure('Products to order again', '4')).toBeOnTheScreen();
    expect(sentTo('/reorder-rules/due')[0]?.params).toMatchObject({
      limit: 1,
      include_total: true,
    });
    expect(await screen.findByText(/^Still committed: EGP.125,000\.00 · /)).toBeOnTheScreen();
    expect(sentTo('/purchase-orders')[0]?.params).toMatchObject({
      status: ['sent', 'partially_received'],
      limit: 1,
    });
    await fireEvent.press(await figure('Orders on the way'));
    await waitFor(() => expect(router.getPathname()).toBe('/procurement/orders'));
    expect(await screen.findByRole('radio', { name: /On the way$/ })).toBeChecked();

    await act(() => appRouter.back());
    await fireEvent.press(await figure("Invoices that don't match"));
    await waitFor(() => expect(router.getPathname()).toBe('/procurement/invoices'));
    await act(() => appRouter.back());
    await fireEvent.press(await figure('Products to order again'));
    await waitFor(() => expect(router.getPathname()).toBe('/inventory/reorder-points'));
    expect(await screen.findByRole('radio', { name: /To order again$/ })).toBeChecked();
  });

  it('leave out amounts, and what the user has no part in', async () => {
    // An engineer's own grant reaches no warehouse, so its figure would always be none.
    answer({ 'inventory.view': 'own', 'procurement.view': 'own' });
    await startApp('/home');
    expect(await figure('Orders on the way', '7')).toBeOnTheScreen();
    expect(screen.queryByText('Products to order again')).toBeNull();
    expect(screen.queryByText("Invoices that don't match")).toBeNull();
    expect(sentTo('/purchase-orders/commitments')).toHaveLength(0);
    expect(sentTo('/reorder-rules/due')).toHaveLength(0);
  });
});

describe('canShowEntry', () => {
  const access = {
    modules: ['users'],
    feature_flags: { 'beta.widgets': true },
    permissions: { 'users.view': 'organization' },
  };

  const own = { attendance: true, leave: false, timesheets: true };
  const shown = (requires?: EntryRequirement) => canShowEntry(requires, access, own);

  it('needs every part of the requirement', () => {
    expect(shown()).toBe(true);
    expect(shown({ module: 'users', flag: 'beta.widgets' })).toBe(true);
    expect(shown({ module: 'payroll' })).toBe(false);
    expect(shown({ flag: 'off.flag' })).toBe(false);
    expect(shown({ permissions: { anyOf: ['users.view', 'x.view'] } })).toBe(true);
    expect(shown({ permissions: { permission: 'employees.view' } })).toBe(false);
    expect(shown({ own: 'attendance' })).toBe(true);
    expect(shown({ own: 'leave' })).toBe(false);
  });

  it('shows nothing of a module whose flag is off', () => {
    expect(shown({ module: 'leave' })).toBe(false);
    const off = { ...access, modules: ['leave'], feature_flags: { 'module.leave': false } };
    const on = { ...off, feature_flags: { 'module.leave': true } };
    expect(canShowEntry({ module: 'leave' }, off, own)).toBe(false);
    expect(canShowEntry({ module: 'leave' }, on, own)).toBe(true);
  });
});
