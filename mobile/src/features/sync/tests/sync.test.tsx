import { focusManager, onlineManager } from '@tanstack/react-query';
import {
  apiRoutes,
  apiWith,
  resetApp,
  SAVED_SESSION,
  settleApp,
  startApp,
} from '@tests/utils/appRouter';
import { ORG_ID } from '@tests/utils/bootstrap';
import { confirmWith } from '@tests/utils/confirm';
import { answerApi, apiRequests } from '@tests/utils/mockApi';
import { envelope, type MockAnswer } from '@tests/utils/mockTransport';
import { syntheticChange } from '@tests/utils/offline';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';
import { Alert } from 'react-native';

import { resumeOffline, sendOrKeep } from '@/offline';
import { stopTimer } from '@/offline/syncRunner';
import { endSession } from '@/providers/session';
import { saveSession } from '@/storage/sessionStorage';
import { useAuthStore } from '@/stores/authStore';
import { usePreferencesStore } from '@/stores/preferencesStore';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const visit = (answer: MockAnswer) => apiRoutes({ 'post /visits/v1': answer });
const REFUSED: MockAnswer = {
  status: 409,
  data: envelope('visits.closed', 'The visit is closed.'),
};
const CONFLICT: MockAnswer = { status: 409, data: envelope('version_conflict') };
const FAILS: MockAnswer = { status: 503, data: envelope('service_unavailable') };
const OK: MockAnswer = { status: 200, data: { version: 4 } };

const change = () => syntheticChange({ path: '/visits/v1', body: { version: 3 } });
const banner = (name: RegExp) => screen.findByRole('button', { name });
const press = async (name: string) => fireEvent.press(await screen.findByRole('button', { name }));

/** The app was used without a network, then closed. */
async function usedOffline(): Promise<void> {
  useAuthStore.setState({ organizationId: ORG_ID });
  await resumeOffline(ORG_ID);
  onlineManager.setOnline(false);
  await sendOrKeep(change());
  onlineManager.setOnline(true);
}

beforeEach(async () => {
  await resetApp();
  onlineManager.setOnline(true);
  await saveSession(SAVED_SESSION);
});

afterEach(async () => {
  await settleApp();
  jest.restoreAllMocks();
});

describe('the changes made without a network', () => {
  it('are sent when the app opens again, and nothing is said about them', async () => {
    await usedOffline();
    answerApi(visit(OK));
    await startApp('/home');
    await waitFor(() => expect(apiRequests.map((request) => request.url)).toContain('/visits/v1'));
    expect(screen.queryByRole('button', { name: /Changes/ })).not.toBeOnTheScreen();
  });

  it('are counted on every screen while they wait, and sent on reconnecting', async () => {
    answerApi(visit(OK));
    await startApp('/home');
    await screen.findByRole('header', { name: /Test User/ });
    await act(async () => {
      onlineManager.setOnline(false);
      await sendOrKeep(change());
    });
    expect(await banner(/You're offline. Changes to send later: 1/)).toBeOnTheScreen();

    await act(async () => onlineManager.setOnline(true));
    await waitFor(() => expect(screen.queryByRole('button', { name: /Changes/ })).toBeNull());
    expect(apiRequests.map((request) => request.url)).toContain('/visits/v1');
  });

  it('say nothing while the first attempt is on its way', async () => {
    let answer: (value: MockAnswer) => void = () => undefined;
    answerApi(apiRoutes({ 'post /visits/v1': () => new Promise((resolve) => (answer = resolve)) }));
    await startApp('/home');
    await screen.findByRole('header', { name: /Test User/ });
    let sending: Promise<unknown> = Promise.resolve();
    await act(async () => {
      sending = sendOrKeep(change());
    });
    await waitFor(() => expect(apiRequests.at(-1)!.url).toBe('/visits/v1'));
    expect(screen.queryByRole('button', { name: /Changes/ })).not.toBeOnTheScreen();
    await act(async () => {
      answer(OK);
      await sending;
    });
  });

  it('are sent when the app comes back to the foreground, once they are due', async () => {
    await usedOffline();
    answerApi(visit(FAILS));
    await startApp('/home');
    await banner(/Changes waiting to be sent: 1/);
    await act(async () => focusManager.setFocused(false));
    // In the background no timer runs.
    stopTimer();
    answerApi(visit(OK));
    await act(async () => focusManager.setFocused(true));
    expect(apiRequests.map((request) => request.url)).not.toContain('/visits/v1');

    await act(async () => focusManager.setFocused(false));
    jest.setSystemTime(Date.now() + 60_000);
    await act(async () => focusManager.setFocused(true));
    await waitFor(() => expect(apiRequests.map((r) => r.url)).toContain('/visits/v1'));
    focusManager.setFocused(undefined);
  });

  it('can be sent by hand while the server has trouble', async () => {
    await usedOffline();
    answerApi(visit(FAILS));
    const router = await startApp('/home');
    await fireEvent.press(await banner(/Changes waiting to be sent: 1/));
    await waitFor(() => expect(router.getPathname()).toBe('/sync'));
    expect(screen.getByLabelText('Status: Waiting')).toBeOnTheScreen();

    await press('Send now');
    expect(await screen.findByText(/Couldn't send it yet/)).toBeOnTheScreen();

    answerApi(visit(OK));
    await press('Send now');
    expect(await screen.findByText('Everything is sent')).toBeOnTheScreen();
  });

  it("say why one wasn't accepted, and can be sent again", async () => {
    await usedOffline();
    answerApi(visit(REFUSED));
    await startApp('/sync');
    expect(await screen.findByText('The visit is closed.')).toBeOnTheScreen();
    expect(await banner(/Changes the server didn't accept: 1/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Send now' })).not.toBeOnTheScreen();

    answerApi(visit(OK));
    await press('Send again');
    expect(await screen.findByText('Everything is sent')).toBeOnTheScreen();
  });

  it('are removed only after a confirmation', async () => {
    await usedOffline();
    answerApi(visit(REFUSED));
    await startApp('/sync');
    confirmWith('Cancel');
    await press('Remove');
    expect(screen.getByText('The visit is closed.')).toBeOnTheScreen();
    confirmWith('Remove');
    await press('Remove');
    expect(await screen.findByText('Everything is sent')).toBeOnTheScreen();
  });

  it('let the user choose when somebody else changed the record', async () => {
    await usedOffline();
    answerApi(visit(CONFLICT));
    await startApp('/sync');
    expect(await screen.findByText(/Somebody changed this/)).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Keep theirs' })).toBeOnTheScreen();

    const answers = {
      'get /visits/v1': { status: 200, data: { version: 9 } },
      'post /visits/v1': OK,
    };
    answerApi(apiRoutes(answers));
    confirmWith('Send mine anyway');
    await press('Send mine anyway');
    expect(await screen.findByText('Everything is sent')).toBeOnTheScreen();
    const sent = apiRequests.filter((request) => request.method === 'post');
    expect(JSON.parse(String(sent[0]!.data))).toMatchObject({ version: 9 });
  });

  it('are shown in Arabic', async () => {
    usePreferencesStore.setState({ language: 'ar' });
    await usedOffline();
    answerApi(visit(REFUSED));
    await startApp('/sync');
    expect(await screen.findByRole('button', { name: 'إعادة الإرسال' })).toBeOnTheScreen();
    expect(screen.getByLabelText(/لم يُقبَل/)).toBeOnTheScreen();
  });
});

describe('signing out with changes that were not sent', () => {
  const messageOf = (alert: jest.SpyInstance) => String(alert.mock.calls.at(-1)![1]);

  it('tries once more, and then says what would be lost', async () => {
    await usedOffline();
    answerApi(visit(FAILS));
    await startApp('/more');
    const alert = confirmWith('Cancel');
    await press('Sign out');
    await waitFor(() => expect(alert).toHaveBeenCalled());
    expect(messageOf(alert)).toContain("aren't sent yet will be lost: 1");
    expect(useAuthStore.getState().status).toBe('signedIn');

    answerApi(visit(OK));
    await press('Sign out');
    await waitFor(() => expect(Alert.alert).toHaveBeenCalledTimes(2));
    expect(messageOf(alert)).toBe("You'll need your password to sign in again on this device.");
  });

  it('says on the sign-in screen what went with a session that ended', async () => {
    await usedOffline();
    answerApi(visit(FAILS));
    await startApp('/home');
    await banner(/Changes waiting/);
    await act(() => endSession('expired'));
    expect(
      await screen.findByText(
        'Your session ended. Sign in again. Changes that were never sent were removed from this device: 1',
      ),
    ).toBeOnTheScreen();
  });
});

it('opens the app without a network, once it was used with one', async () => {
  await startApp('/');
  await screen.findByRole('header', { name: /Test User/ });
  await settleApp();

  // Closed, and opened again at a site without a network.
  const { queryClient } = jest.requireActual<typeof import('@/api')>('@/api');
  queryClient.clear();
  useAuthStore.setState({ status: 'restoring', accessToken: null });
  answerApi(() => 'network-error');
  const router = await startApp('/');
  await waitFor(() => expect(router.getPathname()).toBe('/home'));
  expect(await screen.findByRole('header', { name: /Test User/ })).toBeOnTheScreen();

  answerApi(apiWith());
});
