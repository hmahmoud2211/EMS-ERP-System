import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { adminBootstrap } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import type { MockAnswer, MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';
import { Alert } from 'react-native';

import type { Schema } from '@/api';
import { saveSession } from '@/storage/sessionStorage';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(async () => {
  jest.restoreAllMocks();
  await settleApp();
});
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const MANAGER = adminBootstrap(
  {
    'settings.view': 'organization',
    'settings.modules.manage': 'organization',
    'settings.feature_flags.manage': 'organization',
  },
  ['settings'],
);
const READER = adminBootstrap({ 'settings.view': 'organization' }, ['settings']);

const MODULES: Schema<'ModuleSettingRead'>[] = [
  { module_id: 'users', switchable: false, flag_enabled: true, switched_off: false, enabled: true },
  {
    module_id: 'employees',
    switchable: true,
    flag_enabled: true,
    switched_off: false,
    enabled: true,
  },
  {
    module_id: 'restaurant',
    switchable: true,
    flag_enabled: false,
    switched_off: false,
    enabled: false,
  },
];
const BIOMETRIC: Schema<'FeatureFlagRead'> = {
  key: 'auth.biometric_unlock',
  default: true,
  deployment: null,
  organization: null,
  enabled: true,
};

/** Answers a PUT with what was sent merged into `record`, as the API would. */
const echo =
  <Read extends object>(record: Read): MockHandler =>
  (config) =>
    ({ status: 200, data: { ...record, ...JSON.parse(String(config.data)) } }) as MockAnswer;

const sent = (url: string) => JSON.parse(String(requestsTo('put', url)[0]?.data));

function settingsApi(bootstrap: MockAnswer, routes: Record<string, MockAnswer | MockHandler> = {}) {
  return apiRoutes(
    {
      'get /module-settings': { status: 200, data: MODULES },
      'put /module-settings/employees': echo({ ...MODULES[1], enabled: false, switched_off: true }),
      'get /feature-flags': { status: 200, data: [BIOMETRIC] },
      ...routes,
    },
    { '/me/bootstrap': bootstrap },
  );
}

describe('organization settings', () => {
  it('opens from Modules, with what its reader may open', async () => {
    answerApi(settingsApi(READER));
    const router = await startApp('/work');
    await fireEvent.press(await screen.findByRole('button', { name: 'Organization settings' }));

    await waitFor(() => expect(router.getPathname()).toBe('/admin/settings'));
    const open = ['Modules', 'Feature flags', 'Password policy', 'Branding', 'Document numbering'];
    for (const name of open) expect(screen.getByRole('button', { name })).toBeOnTheScreen();
    for (const heading of ['General', 'Numbering and documents']) {
      expect(screen.getByRole('header', { name: heading })).toBeOnTheScreen();
    }
    expect(screen.queryByRole('button', { name: 'Currencies' })).toBeNull();
  });

  it('switches a module off once confirmed, and refreshes the bootstrap', async () => {
    jest.spyOn(Alert, 'alert').mockImplementation((_title, _message, buttons) => {
      buttons?.[1]?.onPress?.();
    });
    answerApi(settingsApi(MANAGER));
    await startApp('/admin/settings/modules');

    expect(await screen.findByRole('switch', { name: 'Users' })).toBeDisabled();
    expect(screen.getByHintText('Always on: the platform needs it.')).toBeOnTheScreen();
    expect(screen.getByRole('switch', { name: 'restaurant' })).toBeDisabled();
    const bootstraps = requestsTo('get', '/me/bootstrap').length;
    await fireEvent(screen.getByRole('switch', { name: 'Employees' }), 'valueChange', false);

    expect(await screen.findByText('Employees is off')).toBeOnTheScreen();
    expect(Alert.alert).toHaveBeenCalledWith(
      'Switch off Employees?',
      expect.any(String),
      expect.any(Array),
      expect.any(Object),
    );
    expect(sent('/module-settings/employees')).toEqual({ enabled: false });
    await waitFor(() =>
      expect(requestsTo('get', '/me/bootstrap').length).toBeGreaterThan(bootstraps),
    );
  });

  it('keeps a module on when switching it off is cancelled', async () => {
    jest.spyOn(Alert, 'alert').mockImplementation((_title, _message, buttons) => {
      buttons?.[0]?.onPress?.();
    });
    answerApi(settingsApi(MANAGER));
    await startApp('/admin/settings/modules');
    await fireEvent(await screen.findByRole('switch', { name: 'Employees' }), 'valueChange', false);

    await waitFor(() => expect(Alert.alert).toHaveBeenCalled());
    expect(requestsTo('put', '/module-settings/employees')).toEqual([]);
  });

  it('shows modules to a reader without letting them switch any', async () => {
    answerApi(settingsApi(READER));
    await startApp('/admin/settings/modules');
    expect(await screen.findByRole('switch', { name: 'Employees' })).toBeDisabled();
  });

  it("sets the organization's choice for a flag", async () => {
    answerApi(
      settingsApi(MANAGER, {
        'put /feature-flags/auth.biometric_unlock': echo({ ...BIOMETRIC, enabled: false }),
      }),
    );
    await startApp('/admin/settings/feature-flags');

    expect(await screen.findByRole('header', { name: 'Biometric unlock' })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Every organization/ })).not.toBeOnTheScreen();
    await fireEvent.press(
      screen.getByRole('button', { name: 'This organization: Like every organization (On)' }),
    );
    await fireEvent.press(await screen.findByRole('button', { name: 'Off' }));

    expect(await screen.findByText('Saved')).toBeOnTheScreen();
    expect(sent('/feature-flags/auth.biometric_unlock')).toEqual({ enabled: false });
  });

  it('lets an all-organizations grant restore the built-in default', async () => {
    answerApi(
      settingsApi(
        adminBootstrap({ 'settings.view': 'all', 'settings.feature_flags.manage': 'all' }),
        {
          'get /feature-flags': { status: 200, data: [{ ...BIOMETRIC, deployment: false }] },
          'put /feature-flags/auth.biometric_unlock/deployment-default': echo(BIOMETRIC),
        },
      ),
    );
    await startApp('/admin/settings/feature-flags');

    // The organization inherits the deployment's choice, not the built-in default.
    expect(
      await screen.findByRole('button', {
        name: 'This organization: Like every organization (Off)',
      }),
    ).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Every organization: Off' }));
    await fireEvent.press(await screen.findByRole('button', { name: 'The built-in default (On)' }));

    expect(await screen.findByText('Saved')).toBeOnTheScreen();
    expect(sent('/feature-flags/auth.biometric_unlock/deployment-default')).toEqual({
      enabled: null,
    });
  });
});
