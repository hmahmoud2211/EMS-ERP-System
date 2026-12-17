import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { announcement, listed, NOW, person, READER } from './announcementFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const NOT_FOUND: MockAnswer = { status: 404, data: envelope('not_found') };

beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
  jest.useFakeTimers({ now: NOW });
});
afterEach(settleApp);

const home = (routes: Record<string, MockAnswer | MockHandler>, bootstrap = person()) =>
  apiRoutes(routes, { '/me/bootstrap': bootstrap });

it('Home shows the latest announcements, each a press away', async () => {
  answerApi(
    home({
      'get /announcements': page([listed(announcement())]),
      'get /announcements/a-1': ok(announcement()),
    }),
  );
  const router = await startApp('/home');
  const row = await screen.findByRole('button', {
    name: 'Office closed on Sunday (synthetic), 14 Dec 2026',
  });
  expect(requestsTo('get', '/announcements')[0]?.params).toMatchObject({ limit: 3 });
  await fireEvent.press(row);
  await waitFor(() => expect(router.getPathname()).toBe('/communication/a-1'));
});

it('Home opens them all', async () => {
  answerApi(home({ 'get /announcements': page([]) }));
  const router = await startApp('/home');
  expect(await screen.findByText('No announcements')).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('button', { name: 'Announcements' }));
  await waitFor(() => expect(router.getPathname()).toBe('/communication'));
});

it('Home asks nothing without the grant, or while the module is off', async () => {
  for (const bootstrap of [person({}), person(READER, ['organizations'])]) {
    answerApi(apiRoutes({}, { '/me/bootstrap': bootstrap, '/me/sessions': NOT_FOUND }));
    await startApp('/home');
    expect(await screen.findByRole('button', { name: 'My profile' })).toBeOnTheScreen();
    expect(requestsTo('get', '/announcements')).toHaveLength(0);
    await settleApp();
    await saveSession(SAVED_SESSION);
  }
});
