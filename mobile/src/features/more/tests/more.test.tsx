import { apiWith, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { ORG_ID, syntheticBootstrap } from '@tests/utils/bootstrap';
import { answerApi, apiRequests } from '@tests/utils/mockApi';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

jest.mock('expo-constants', () => ({
  __esModule: true,
  default: { expoConfig: { name: 'EMS ERP', version: '1.0.0' } },
}));
jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const SECOND_ORG = '00000000-0000-4000-8000-000000000002';

describe('More', () => {
  it('shows the account, the organization, About, and sign-out; no empty module groups', async () => {
    await startApp('/more');

    expect(
      await screen.findByRole('button', { name: 'Test User (synthetic), your profile' }),
    ).toBeOnTheScreen();
    expect(screen.getByText('Demo Company')).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'About' })).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Sign out' })).toBeOnTheScreen();
    expect(screen.queryByRole('header', { name: 'Workspace' })).not.toBeOnTheScreen();
    expect(screen.queryByRole('header', { name: 'Administration' })).not.toBeOnTheScreen();
  });

  it('switches the organization when the user has more than one', async () => {
    const organizations = [
      { id: ORG_ID, code: 'DEMO', legal_name_en: 'Demo Company', legal_name_ar: null },
      { id: SECOND_ORG, code: 'DEMO2', legal_name_en: 'Second Demo Company', legal_name_ar: null },
    ];
    answerApi(
      apiWith({ '/me/bootstrap': { status: 200, data: syntheticBootstrap({ organizations }) } }),
    );
    await startApp('/more');

    await fireEvent.press(
      await screen.findByRole('button', { name: 'Organization: Demo Company' }),
    );
    await fireEvent.press(await screen.findByRole('button', { name: 'Second Demo Company' }));

    await waitFor(() =>
      expect(
        apiRequests.some(
          (request) =>
            request.url === '/me/bootstrap' &&
            request.headers.get('X-Organization-ID') === SECOND_ORG,
        ),
      ).toBe(true),
    );
  });

  it('shows the version, the build, and the server on About', async () => {
    const router = await startApp('/more');
    await fireEvent.press(await screen.findByRole('button', { name: 'About' }));

    await waitFor(() => expect(router.getPathname()).toBe('/about'));
    expect(await screen.findByRole('header', { name: 'EMS ERP' })).toBeOnTheScreen();
    expect(screen.getByText('⁦1.0.0⁩')).toBeOnTheScreen();
    expect(screen.getByText('Development')).toBeOnTheScreen();
    expect(screen.getByText('⁦api.example.test⁩')).toBeOnTheScreen();
  });
});
