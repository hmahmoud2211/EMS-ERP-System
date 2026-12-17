import { apiWith, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { answerApi } from '@tests/utils/mockApi';
import { router as navigation } from 'expo-router';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
  answerApi(apiWith());
});

describe('the header of a pushed screen', () => {
  it('names the screen, and goes back to the one before', async () => {
    const app = await startApp('/home');
    await screen.findByRole('button', { name: 'My profile' });
    await act(async () => navigation.push('/settings/preferences'));
    expect(await screen.findByRole('header', { name: 'Preferences' })).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Go back' }));
    await waitFor(() => expect(app.getPathname()).toBe('/home'));
  });

  it('goes to Home when a link opened the screen, with none before it', async () => {
    const app = await startApp('/settings/preferences');
    await fireEvent.press(await screen.findByRole('button', { name: 'Go back' }));
    await waitFor(() => expect(app.getPathname()).toBe('/home'));
  });
});
