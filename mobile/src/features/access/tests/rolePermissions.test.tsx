import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { adminBootstrap, page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { CATALOGUE, syntheticRole } from './accessFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const EDITOR = adminBootstrap({
  'access.roles.view': 'organization',
  'access.roles.update': 'organization',
});
const SITE = syntheticRole('site_engineer', {
  permissions: [{ permission: 'users.view', data_scope: 'branch' }],
});
const TEMPLATE = syntheticRole('hr_manager', { organization_id: null, template_code: 'hr' });
const URL = '/admin/roles/site_engineer/permissions';
const sent = () => JSON.parse(String(requestsTo('patch', '/roles/site_engineer')[0]?.data));

function editorApi(
  bootstrap = EDITOR,
  patch: MockAnswer = { status: 200, data: { ...SITE, version: 3 } },
) {
  return apiRoutes(
    {
      'get /roles/site_engineer': { status: 200, data: SITE },
      'get /roles/hr_manager': { status: 200, data: TEMPLATE },
      'get /permissions': page(CATALOGUE),
      'patch /roles/site_engineer': patch,
    },
    { '/me/bootstrap': bootstrap },
  );
}

describe('the permission editor', () => {
  it('shows the whole catalogue by module, with what the role grants switched on', async () => {
    answerApi(editorApi());
    await startApp(URL);

    expect(await screen.findByRole('switch', { name: 'View accounts' })).toBeChecked();
    expect(screen.getByRole('switch', { name: 'Create accounts' })).not.toBeChecked();
    expect(screen.getByHintText('audit.view · Sensitive')).toBeOnTheScreen();
    expect(screen.getByRole('header', { name: 'Audit' })).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Reach: Their branch' })).toBeOnTheScreen();
    expect(screen.getByText('1 granted')).toBeOnTheScreen();
    // Nothing to save until something changes.
    expect(screen.getByRole('button', { name: 'Save' })).toBeDisabled();
    expect(requestsTo('get', '/permissions')[0]?.params).toEqual({ limit: 100, sort: 'code' });
  });

  it('saves the whole set: a new grant starts at the narrowest reach', async () => {
    answerApi(editorApi());
    await startApp(URL);
    await fireEvent(
      await screen.findByRole('switch', { name: 'View the audit trail' }),
      'valueChange',
      true,
    );
    await fireEvent(screen.getByRole('switch', { name: 'Create accounts' }), 'valueChange', true);
    expect(screen.getByRole('button', { name: 'Reach: Own records' })).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Reach: Their branch' }));
    await fireEvent.press(await screen.findByRole('button', { name: 'Whole organization' }));
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    expect(await screen.findByText('Permissions saved')).toBeOnTheScreen();
    expect(sent()).toEqual({
      version: 2,
      permissions: [
        { permission: 'users.view', data_scope: 'organization' },
        { permission: 'audit.view', data_scope: 'own' },
        { permission: 'users.create', data_scope: 'organization' },
      ],
    });
  });

  it('removes a grant switched off', async () => {
    answerApi(editorApi());
    await startApp(URL);
    await fireEvent(
      await screen.findByRole('switch', { name: 'View accounts' }),
      'valueChange',
      false,
    );
    expect(screen.queryByRole('button', { name: /^Reach/ })).not.toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    expect(await screen.findByText('Permissions saved')).toBeOnTheScreen();
    expect(sent()).toEqual({ version: 2, permissions: [] });
  });

  it('finds permissions by code or description', async () => {
    answerApi(editorApi());
    await startApp(URL);
    await fireEvent.changeText(await screen.findByLabelText('Search permissions'), ' AUDIT ');

    expect(screen.getByRole('switch', { name: 'View the audit trail' })).toBeOnTheScreen();
    expect(screen.queryByRole('switch', { name: 'View accounts' })).not.toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('Search permissions'), 'payroll');
    expect(screen.getByText('No results')).toBeOnTheScreen();
    // The empty state's own button, below the field's.
    await fireEvent.press(screen.getAllByRole('button', { name: 'Clear search' }).at(-1)!);
    expect(screen.getByRole('switch', { name: 'View accounts' })).toBeOnTheScreen();
  });

  it('offers every organization only in a group template', async () => {
    answerApi(editorApi(adminBootstrap({ 'access.roles.update': 'all' })));
    await startApp('/admin/roles/hr_manager/permissions');
    await fireEvent(
      await screen.findByRole('switch', { name: 'View accounts' }),
      'valueChange',
      true,
    );
    await fireEvent.press(screen.getByRole('button', { name: 'Reach: Own records' }));

    expect(await screen.findByRole('button', { name: 'Every organization' })).toBeOnTheScreen();
  });

  it('is closed for a template without an all-scope grant', async () => {
    answerApi(editorApi());
    await startApp('/admin/roles/hr_manager/permissions');
    expect(await screen.findByText('No access')).toBeOnTheScreen();
  });

  it('keeps the changes when saving fails', async () => {
    const conflict = envelope('version_conflict', 'Someone else changed this. Try again.');
    answerApi(editorApi(EDITOR, { status: 409, data: conflict }));
    await startApp(URL);
    await fireEvent(
      await screen.findByRole('switch', { name: 'Create accounts' }),
      'valueChange',
      true,
    );
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    expect(await screen.findByText('Someone else changed this. Try again.')).toBeOnTheScreen();
    await waitFor(() => expect(screen.getByText('2 granted')).toBeOnTheScreen());
    expect(screen.getByRole('switch', { name: 'Create accounts' })).toBeChecked();
  });
});
