import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { adminBootstrap } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import type { TypeSetting } from '../api/notificationsApi';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const EXPIRING: TypeSetting = {
  type_code: 'documents.expiring',
  title: 'A document expires soon',
  priority: 'normal',
  mandatory: false,
  enabled: true,
  email_enabled: true,
  push_enabled: false,
  customized: false,
};
const SECURITY: TypeSetting = {
  ...EXPIRING,
  type_code: 'auth.security',
  title: 'A security notice',
  mandatory: true,
};
const MANAGER = adminBootstrap({ 'notifications.types.manage': 'organization' }, ['notifications']);

function typesApi(bootstrap = MANAGER) {
  return apiRoutes(
    {
      'get /notification-types': { status: 200, data: [SECURITY, EXPIRING] },
      'put /notification-types/documents.expiring': {
        status: 200,
        data: { ...EXPIRING, email_enabled: false },
      },
    },
    { '/me/bootstrap': bootstrap },
  );
}

describe('notification types', () => {
  it('open from the settings, and a mandatory one stays on', async () => {
    answerApi(typesApi());
    const router = await startApp('/admin/settings');
    await fireEvent.press(await screen.findByRole('button', { name: 'Notification types' }));
    await waitFor(() => expect(router.getPathname()).toBe('/admin/settings/notifications'));

    expect(await screen.findByText('Always sent in the app and by email.')).toBeOnTheScreen();
    const [mandatory, optional] = screen.getAllByRole('switch', { name: 'Also by email' });
    expect(mandatory).toBeDisabled();
    expect(optional).toBeEnabled();
    const [push] = screen.getAllByRole('switch', { name: 'Also as a push notification' });
    expect(push).toBeEnabled();
  });

  it('send every choice of a kind with the changed one', async () => {
    answerApi(typesApi());
    await startApp('/admin/settings/notifications');
    await fireEvent.changeText(
      await screen.findByLabelText('Search notification types'),
      'document',
    );
    await act(async () => jest.advanceTimersByTime(300));
    expect(screen.queryByText('A security notice')).toBeNull();
    await fireEvent(screen.getByRole('switch', { name: 'Also by email' }), 'valueChange', false);

    expect(await screen.findByText('Saved')).toBeOnTheScreen();
    const [request] = requestsTo('put', '/notification-types/documents.expiring');
    expect(JSON.parse(String(request?.data))).toEqual({
      enabled: true,
      email_enabled: false,
      push_enabled: false,
    });
  });

  it('are refused without the grant, and nothing is asked', async () => {
    answerApi(typesApi(adminBootstrap({}, ['notifications'])));
    await startApp('/admin/settings/notifications');

    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', '/notification-types')).toHaveLength(0);
  });
});
