import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { adminBootstrap, page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';
import { Alert, type AlertButton } from 'react-native';

import { saveSession } from '@/storage/sessionStorage';

import { syntheticOrganization } from './structureFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
afterEach(() => jest.restoreAllMocks());
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const ADMIN = adminBootstrap(
  {
    'organizations.view': 'organization',
    'organizations.create': 'all',
    'organizations.update': 'all',
  },
  ['organizations'],
);
const GROUP = syntheticOrganization('group', { tax_registration_no: '123-456-789' });
const body = (method: string, url: string) =>
  JSON.parse(String(requestsTo(method, url)[0]?.data)) as Record<string, unknown>;

function organizationsApi(bootstrap = ADMIN) {
  return apiRoutes(
    {
      'get /organizations': page([GROUP]),
      'get /organizations/group': { status: 200, data: GROUP },
      'patch /organizations/group': { status: 200, data: { ...GROUP, version: 5 } },
      'post /organizations/group/actions/deactivate': {
        status: 200,
        data: { ...GROUP, status: 'inactive', version: 5 },
      },
      'post /organizations': { status: 201, data: syntheticOrganization('nile') },
    },
    { '/me/bootstrap': bootstrap },
  );
}

describe('the organization structure', () => {
  it('opens from Modules as a hub of its sections', async () => {
    answerApi(organizationsApi());
    const router = await startApp('/work');
    await fireEvent.press(await screen.findByRole('button', { name: 'Organization structure' }));

    await waitFor(() => expect(router.getPathname()).toBe('/admin/structure'));
    for (const name of ['Organizations', 'Branches', 'Departments', 'Job positions']) {
      expect(screen.getByRole('button', { name })).toBeOnTheScreen();
    }
    await fireEvent.press(screen.getByRole('button', { name: 'Organizations' }));
    expect(await screen.findByText('GROUP · EG · EGP')).toBeOnTheScreen();
  });

  it('is closed without organizations.view', async () => {
    answerApi(organizationsApi(adminBootstrap({ 'users.view': 'organization' })));
    await startApp('/admin/organizations');
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', '/organizations')).toEqual([]);
  });
});

describe('an organization', () => {
  it('shows its registration and settings', async () => {
    answerApi(organizationsApi());
    await startApp('/admin/organizations/group');

    expect(await screen.findByText(/123-456-789/)).toBeOnTheScreen();
    expect(screen.getByText(/EGP/)).toBeOnTheScreen();
    expect(screen.getByText('July')).toBeOnTheScreen();
    expect(screen.getByLabelText('Status: Active')).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Edit' })).toBeOnTheScreen();
    // Organizations are deactivated, never deleted.
    expect(screen.queryByRole('button', { name: 'Delete' })).not.toBeOnTheScreen();
  });

  it('deactivates once confirmed, with the version it shows', async () => {
    jest.spyOn(Alert, 'alert').mockImplementation((_title, _message, buttons) => {
      (buttons as AlertButton[] | undefined)?.[1]?.onPress?.();
    });
    answerApi(organizationsApi());
    await startApp('/admin/organizations/group');
    await fireEvent.press(await screen.findByRole('button', { name: 'Deactivate' }));

    expect(await screen.findByText('Deactivated')).toBeOnTheScreen();
    expect(body('post', '/organizations/group/actions/deactivate')).toEqual({ version: 4 });
  });

  it('stays active when the deactivation is cancelled', async () => {
    jest.spyOn(Alert, 'alert').mockImplementation((_title, _message, buttons) => {
      (buttons as AlertButton[] | undefined)?.[0]?.onPress?.();
    });
    answerApi(organizationsApi());
    await startApp('/admin/organizations/group');
    await fireEvent.press(await screen.findByRole('button', { name: 'Deactivate' }));

    await waitFor(() => expect(Alert.alert).toHaveBeenCalled());
    expect(requestsTo('post', '/organizations/group/actions/deactivate')).toEqual([]);
  });

  it('offers a reader no changes', async () => {
    answerApi(organizationsApi(adminBootstrap({ 'organizations.view': 'organization' })));
    await startApp('/admin/organizations/group');

    expect(await screen.findByLabelText('Status: Active')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Edit' })).not.toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Deactivate' })).not.toBeOnTheScreen();
  });

  it('saves its details without the base currency, which never changes', async () => {
    answerApi(organizationsApi());
    await startApp('/admin/organizations/group/edit');
    await fireEvent.changeText(await screen.findByLabelText('Trade name in English'), 'Nile');
    expect(screen.queryByLabelText('Base currency, required')).not.toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    expect(await screen.findByText('Saved')).toBeOnTheScreen();
    const sent = body('patch', '/organizations/group');
    expect(sent).toMatchObject({ version: 4, trade_name_en: 'Nile', fiscal_year_start_month: 7 });
    expect(sent).not.toHaveProperty('base_currency_code');
  });

  it('checks a new organization, then creates it and opens it', async () => {
    answerApi(organizationsApi());
    const router = await startApp('/admin/organizations/new');
    await fireEvent.press(await screen.findByRole('button', { name: 'Save' }));
    expect(await screen.findByText('Give a name in English, Arabic, or both.')).toBeOnTheScreen();
    expect(screen.getByText('Use the three-letter code, such as EGP.')).toBeOnTheScreen();

    await fireEvent.changeText(screen.getByLabelText('Code, required'), 'NILE');
    await fireEvent.changeText(screen.getByLabelText('Legal name in Arabic'), 'النيل (تجريبي)');
    await fireEvent.changeText(screen.getByLabelText('Country code, required'), 'eg');
    await fireEvent.changeText(screen.getByLabelText('Base currency, required'), 'egp');
    await fireEvent.changeText(screen.getByLabelText('Time zone, required'), 'Africa/Cairo');
    await fireEvent.press(
      screen.getByRole('button', { name: 'Financial year starts in: January' }),
    );
    await fireEvent.press(await screen.findByRole('button', { name: 'July' }));
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    expect(await screen.findByText('Created')).toBeOnTheScreen();
    expect(body('post', '/organizations')).toEqual({
      code: 'NILE',
      legal_name_en: null,
      legal_name_ar: 'النيل (تجريبي)',
      trade_name_en: null,
      trade_name_ar: null,
      tax_registration_no: null,
      commercial_registration_no: null,
      country_code: 'EG',
      base_currency_code: 'EGP',
      timezone: 'Africa/Cairo',
      default_locale: 'en',
      fiscal_year_start_month: 7,
      parent_organization_id: null,
    });
    await waitFor(() => expect(router.getPathname()).toBe('/admin/organizations/nile'));
  });
});
