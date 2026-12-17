import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { adminBootstrap, page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';
import { Alert, type AlertButton } from 'react-native';

import { saveSession } from '@/storage/sessionStorage';

import { CATALOGUE, syntheticRole } from './accessFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
afterEach(() => jest.restoreAllMocks());
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const ROLES = {
  'access.roles.view': 'organization',
  'access.roles.create': 'organization',
  'access.roles.update': 'organization',
  'access.roles.delete': 'organization',
};
const ADMIN = adminBootstrap(ROLES, ['access']);
const SITE = syntheticRole('site_engineer', {
  permissions: [
    { permission: 'users.view', data_scope: 'branch' },
    { permission: 'users.create', data_scope: 'organization' },
  ],
});
const SYSTEM = syntheticRole('super_admin', {
  organization_id: null,
  is_system: true,
  name_en: null,
});
const TEMPLATE = syntheticRole('hr_manager', { organization_id: null, template_code: 'hr' });

function rolesApi(bootstrap = ADMIN) {
  return apiRoutes(
    {
      'get /roles': page([SYSTEM, TEMPLATE, SITE]),
      'get /roles/site_engineer': { status: 200, data: SITE },
      'get /roles/super_admin': { status: 200, data: SYSTEM },
      'get /roles/hr_manager': { status: 200, data: TEMPLATE },
      'get /permissions': page(CATALOGUE),
      'delete /roles/site_engineer': { status: 204 },
      'patch /roles/site_engineer': { status: 200, data: { ...SITE, version: 3 } },
      'post /roles': (config) => ({
        status: 201,
        data: syntheticRole('qa_lead', JSON.parse(String(config.data))),
      }),
    },
    { '/me/bootstrap': bootstrap },
  );
}

describe('the roles list', () => {
  it('opens from Modules, with each role’s kind', async () => {
    answerApi(rolesApi());
    const router = await startApp('/work');
    await fireEvent.press(await screen.findByRole('button', { name: 'Roles and permissions' }));

    await waitFor(() => expect(router.getPathname()).toBe('/admin/roles'));
    // A role without a name shows its code.
    expect(await screen.findByText('super_admin')).toBeOnTheScreen();
    expect(screen.getByText('super_admin · Built in')).toBeOnTheScreen();
    expect(screen.getByText('hr_manager · Group template')).toBeOnTheScreen();
    expect(screen.getByText("site_engineer · This organization's")).toBeOnTheScreen();
    expect(requestsTo('get', '/roles')[0]?.params).toEqual({ limit: 30, sort: 'code' });
    expect(screen.getByRole('button', { name: 'New role' })).toBeOnTheScreen();
  });

  it('offers no new role without access.roles.create', async () => {
    answerApi(rolesApi(adminBootstrap({ 'access.roles.view': 'organization' })));
    await startApp('/admin/roles');
    expect(await screen.findByText('Site_engineer (synthetic)')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'New role' })).not.toBeOnTheScreen();
  });

  it('is closed without access.roles.view', async () => {
    answerApi(rolesApi(adminBootstrap({ 'users.view': 'organization' })));
    await startApp('/admin/roles');
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', '/roles')).toEqual([]);
  });
});

describe('a role', () => {
  it('lists what it grants by module, with each reach', async () => {
    answerApi(rolesApi());
    await startApp('/admin/roles/site_engineer');

    expect(await screen.findByText('View accounts')).toBeOnTheScreen();
    expect(screen.getByText('Their branch')).toBeOnTheScreen();
    // Creating has no reach to show.
    expect(screen.getByText('Create accounts')).toBeOnTheScreen();
    expect(screen.getByRole('header', { name: 'Users' })).toBeOnTheScreen();
    expect(screen.queryByText('View the audit trail')).not.toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Edit permissions' })).toBeOnTheScreen();
  });

  it('can’t be changed when built in, nor a template without an all-scope grant', async () => {
    answerApi(rolesApi());
    await startApp('/admin/roles/super_admin');
    expect(await screen.findByText("Built-in roles can't be changed.")).toBeOnTheScreen();
    expect(screen.getByText('This role grants nothing yet.')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Edit' })).not.toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Delete' })).not.toBeOnTheScreen();
  });

  it('deletes a custom role once confirmed', async () => {
    jest.spyOn(Alert, 'alert').mockImplementation((_title, _message, buttons) => {
      (buttons as AlertButton[] | undefined)?.[1]?.onPress?.();
    });
    answerApi(rolesApi());
    const router = await startApp('/admin/roles/site_engineer');
    await fireEvent.press(await screen.findByRole('button', { name: 'Delete' }));

    expect(await screen.findByText('Role deleted')).toBeOnTheScreen();
    await waitFor(() => expect(router.getPathname()).toBe('/admin/roles'));
    expect(requestsTo('delete', '/roles/site_engineer')).toHaveLength(1);
    expect(Alert.alert).toHaveBeenCalledWith(
      'Delete Site_engineer (synthetic)?',
      "Only a role nobody holds can be deleted. This can't be undone.",
      expect.anything(),
      expect.anything(),
    );
  });
});

describe('the role form', () => {
  it('checks the code and the names, then creates the role and opens its permissions', async () => {
    answerApi(rolesApi());
    const router = await startApp('/admin/roles/new');
    await fireEvent.changeText(await screen.findByLabelText('Code, required'), 'QA Lead');
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    expect(await screen.findByText(/^Start with a lowercase letter/)).toBeOnTheScreen();
    expect(screen.getByText('Give a name in English, Arabic, or both.')).toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('Code, required'), 'qa_lead');
    await fireEvent.changeText(screen.getByLabelText('Name in English'), ' QA lead ');
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    expect(await screen.findByText('Role created')).toBeOnTheScreen();
    expect(JSON.parse(String(requestsTo('post', '/roles')[0]?.data))).toEqual({
      code: 'qa_lead',
      name_en: 'QA lead',
      name_ar: null,
      requires_mfa: false,
      user_type: 'internal',
      permissions: [],
    });
    await waitFor(() => expect(router.getPathname()).toBe('/admin/roles/qa_lead/permissions'));
  });

  it('changes a role’s names and sign-in rule, never its code', async () => {
    answerApi(rolesApi());
    await startApp('/admin/roles/site_engineer/edit');
    await fireEvent.changeText(await screen.findByLabelText('Name in Arabic'), 'مهندس موقع');
    expect(screen.queryByLabelText('Code, required')).not.toBeOnTheScreen();
    await fireEvent(screen.getByRole('switch', { name: /two-step/ }), 'valueChange', true);
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    expect(await screen.findByText('Saved')).toBeOnTheScreen();
    expect(JSON.parse(String(requestsTo('patch', '/roles/site_engineer')[0]?.data))).toEqual({
      version: 2,
      name_en: 'Site_engineer (synthetic)',
      name_ar: 'مهندس موقع',
      requires_mfa: true,
    });
  });
});
