import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { adminBootstrap, page, syntheticAccount } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';
import { Alert, type AlertButton } from 'react-native';

import type { Schema } from '@/api';
import { saveSession } from '@/storage/sessionStorage';

import { syntheticRole } from './accessFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
afterEach(() => jest.restoreAllMocks());
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const MANAGER = adminBootstrap({
  'users.view': 'organization',
  'access.assignments.view': 'organization',
  'access.assignments.manage': 'organization',
  'access.roles.view': 'organization',
  'organizations.view': 'organization',
});
const URL = '/admin/users/dana/roles';
const SITE = syntheticRole('site_engineer');
const CAIRO = {
  id: 'cairo',
  code: 'CAI',
  name_en: 'Cairo (synthetic)',
  name_ar: null,
  city: null,
  country_code: 'EG',
  is_headquarters: true,
  status: 'active',
  version: 1,
};

function assignment(
  id: string,
  overrides: Partial<Schema<'AssignmentRead'>> = {},
): Schema<'AssignmentRead'> {
  return {
    id,
    user_id: 'dana',
    role: { id: SITE.id, code: SITE.code, name_en: SITE.name_en, name_ar: null },
    organization_id: 'org-1',
    scope_type: 'organization',
    scope_id: null,
    valid_from: null,
    valid_until: null,
    revoked_at: null,
    revoked_by_id: null,
    created_by_id: null,
    created_at: '2026-01-01T12:00:00Z',
    ...overrides,
  };
}

function rolesOfDana(items: Schema<'AssignmentRead'>[], bootstrap = MANAGER) {
  return apiRoutes(
    {
      'get /users/dana': { status: 200, data: syntheticAccount('dana') },
      'get /role-assignments': page(items),
      'get /branches/cairo': { status: 200, data: { ...CAIRO, created_at: '', updated_at: '' } },
      'get /roles': page([SITE]),
      'get /branches': page([CAIRO]),
      'post /role-assignments': { status: 201, data: assignment('new') },
      'post /role-assignments/a1/actions/revoke': { status: 204 },
    },
    { '/me/bootstrap': bootstrap },
  );
}

describe('an account’s roles', () => {
  it('opens from the account, and shows where each role applies', async () => {
    answerApi(
      rolesOfDana([
        assignment('a1'),
        assignment('a2', {
          scope_type: 'branch',
          scope_id: 'cairo',
          valid_until: '2099-06-30T00:00:00Z',
        }),
      ]),
    );
    const router = await startApp('/admin/users/dana');
    await fireEvent.press(await screen.findByRole('button', { name: 'Roles' }));

    await waitFor(() => expect(router.getPathname()).toBe(URL));
    expect(await screen.findByText('The whole organization')).toBeOnTheScreen();
    expect(await screen.findByText(/^Cairo \(synthetic\) · Until/)).toBeOnTheScreen();
    expect(screen.getByText('Dana (synthetic)')).toBeOnTheScreen();
    expect(requestsTo('get', '/role-assignments')[0]?.params).toMatchObject({
      user_id: 'dana',
      revoked_at__isnull: true,
      sort: '-created_at',
    });
  });

  it('gives a role over one project, and names the project', async () => {
    const PUMPS = { id: 'pumps', number: 'PRJ-2026-00001', name: 'Pumps (synthetic)' };
    const bootstrap = adminBootstrap(
      {
        'access.assignments.view': 'organization',
        'access.assignments.manage': 'organization',
        'access.roles.view': 'organization',
        'projects.view': 'organization',
      },
      ['projects'],
    );
    answerApi(
      apiRoutes(
        {
          'get /role-assignments': page([
            assignment('a1', { scope_type: 'project', scope_id: 'pumps' }),
          ]),
          'get /projects/pumps': { status: 200, data: PUMPS },
          'get /projects': page([PUMPS]),
          'get /roles': page([SITE]),
          'post /role-assignments': { status: 201, data: assignment('new') },
        },
        { '/me/bootstrap': bootstrap },
      ),
    );
    await startApp(URL);
    expect(await screen.findByText('Pumps (synthetic)')).toBeOnTheScreen();
    const press = async (name: string | RegExp) =>
      fireEvent.press(await screen.findByRole('button', { name }));
    await press('Assign role');
    await press('Role, required: Not chosen');
    await press(/^Site_engineer(?!.*Pumps)/);
    await press('Where it applies: The whole organization');
    await press('One project');
    await press('Project, required: Not chosen');
    await press(/^Pumps/);
    await press('Assign');
    await waitFor(() => expect(requestsTo('post', '/role-assignments')).toHaveLength(1));
    expect(JSON.parse(String(requestsTo('post', '/role-assignments')[0]?.data))).toMatchObject({
      role_id: SITE.id,
      scope_type: 'project',
      scope_id: 'pumps',
    });
  });

  it('says when the account has no role, and offers only viewing without manage', async () => {
    answerApi(rolesOfDana([], adminBootstrap({ 'access.assignments.view': 'organization' })));
    await startApp(URL);

    expect(await screen.findByText('No roles')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Assign role' })).not.toBeOnTheScreen();
    // Without users.view, the account isn't read.
    expect(requestsTo('get', '/users/dana')).toEqual([]);
  });

  it('removes a role once confirmed', async () => {
    jest.spyOn(Alert, 'alert').mockImplementation((_title, _message, buttons) => {
      (buttons as AlertButton[] | undefined)?.[1]?.onPress?.();
    });
    answerApi(rolesOfDana([assignment('a1')]));
    await startApp(URL);
    await fireEvent.press(await screen.findByRole('button', { name: /^Site_engineer/ }));

    expect(await screen.findByText('Role removed')).toBeOnTheScreen();
    expect(requestsTo('post', '/role-assignments/a1/actions/revoke')).toHaveLength(1);
    expect(Alert.alert).toHaveBeenCalledWith(
      'Remove Site_engineer (synthetic)?',
      'The account loses what this role grants at once.',
      expect.anything(),
      expect.anything(),
    );
  });

  it('keeps the role when the removal is cancelled', async () => {
    jest.spyOn(Alert, 'alert').mockImplementation((_title, _message, buttons) => {
      (buttons as AlertButton[] | undefined)?.[0]?.onPress?.();
    });
    answerApi(rolesOfDana([assignment('a1')]));
    await startApp(URL);
    await fireEvent.press(await screen.findByRole('button', { name: /^Site_engineer/ }));

    await waitFor(() => expect(Alert.alert).toHaveBeenCalled());
    expect(requestsTo('post', '/role-assignments/a1/actions/revoke')).toEqual([]);
  });

  it('is closed without access.assignments.view, and asks the API nothing', async () => {
    answerApi(rolesOfDana([], adminBootstrap({ 'users.view': 'organization' })));
    await startApp(URL);

    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', '/role-assignments')).toEqual([]);
  });

  it('assigns a role in one branch', async () => {
    answerApi(rolesOfDana([]));
    await startApp(URL);
    await fireEvent.press(await screen.findByRole('button', { name: 'Assign role' }));
    const assign = () => screen.getByRole('button', { name: 'Assign' });

    await fireEvent.press(
      await screen.findByRole('button', { name: 'Where it applies: The whole organization' }),
    );
    await fireEvent.press(await screen.findByRole('button', { name: 'One branch' }));
    await fireEvent.press(assign());
    expect(await screen.findAllByText('Fill in this field.')).toHaveLength(2);

    await fireEvent.press(screen.getByRole('button', { name: 'Role, required: Not chosen' }));
    await fireEvent.press(await screen.findByRole('button', { name: /^Site_engineer/ }));
    await fireEvent.press(screen.getByRole('button', { name: 'Branch, required: Not chosen' }));
    await fireEvent.press(await screen.findByRole('button', { name: /^Cairo/ }));
    await fireEvent.press(assign());

    expect(await screen.findByText('Role assigned')).toBeOnTheScreen();
    expect(JSON.parse(String(requestsTo('post', '/role-assignments')[0]?.data))).toEqual({
      user_id: 'dana',
      role_id: SITE.id,
      scope_type: 'branch',
      scope_id: 'cairo',
    });
  });
});
