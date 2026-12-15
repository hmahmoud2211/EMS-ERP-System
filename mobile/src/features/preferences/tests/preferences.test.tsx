import { apiWith, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { syntheticBootstrap, syntheticUser } from '@tests/utils/bootstrap';
import { answerApi, apiRequests } from '@tests/utils/mockApi';
import { envelope, type MockAnswer } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';
import * as SystemUI from 'expo-system-ui';
import { Alert, type AlertButton, DevSettings, I18nManager } from 'react-native';

import { deviceTimeZone, isolateLtr } from '@/localization';
import { saveSession } from '@/storage/sessionStorage';
import { usePreferencesStore } from '@/stores/preferencesStore';
import { createTheme } from '@/theme';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
afterEach(() => jest.restoreAllMocks());
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const sentTo = (url: string) =>
  apiRequests
    .filter((request) => request.url === url)
    .map((request) => [request.method, JSON.parse(String(request.data))]);
const bootstrapOf = (user: Parameters<typeof syntheticUser>[0]): MockAnswer => ({
  status: 200,
  data: syntheticBootstrap({ user: syntheticUser(user) }),
});
const updated = (user: Parameters<typeof syntheticUser>[0]): MockAnswer => ({
  status: 200,
  data: syntheticUser({ ...user, version: 2 }),
});
const ZONES: MockAnswer = {
  status: 200,
  data: { items: ['UTC', 'Africa/Cairo', 'America/New_York', 'Asia/Tokyo'] },
};
const deviceZone = `This device's time zone (${isolateLtr(deviceTimeZone().replaceAll('_', ' '))})`;

describe('preferences', () => {
  it('opens from More with the account’s choices', async () => {
    answerApi(apiWith({ '/me/bootstrap': bootstrapOf({ timezone: 'America/New_York' }) }));
    const router = await startApp('/more');
    await fireEvent.press(await screen.findByRole('button', { name: 'Preferences' }));

    await waitFor(() => expect(router.getPathname()).toBe('/settings/preferences'));
    expect(await screen.findByRole('button', { name: 'Language: English' })).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Appearance: Match the device' })).toBeOnTheScreen();
    expect(screen.getByText(isolateLtr('America/New York'))).toBeOnTheScreen();
    // Only Arabic text has a choice of digits.
    expect(screen.queryByRole('button', { name: /^Digits/ })).not.toBeOnTheScreen();
  });

  it('saves the appearance on the account and keeps it on the device', async () => {
    answerApi(apiWith({ '/me': updated({ theme_preference: 'dark' }) }));
    await startApp('/settings/preferences');
    await fireEvent.press(await screen.findByRole('button', { name: /^Appearance/ }));
    await fireEvent.press(screen.getByRole('button', { name: 'Dark' }));

    expect(await screen.findByRole('button', { name: 'Appearance: Dark' })).toBeOnTheScreen();
    expect(sentTo('/me')).toEqual([['patch', { theme_preference: 'dark', version: 1 }]]);
    expect(usePreferencesStore.getState().themePreference).toBe('dark');
  });

  it('applies the appearance saved on the account over this device’s', async () => {
    const background = jest.spyOn(SystemUI, 'setBackgroundColorAsync');
    usePreferencesStore.setState({ themePreference: 'light' });
    answerApi(apiWith({ '/me/bootstrap': bootstrapOf({ theme_preference: 'dark' }) }));
    await startApp('/settings/preferences');

    expect(await screen.findByRole('button', { name: 'Appearance: Dark' })).toBeOnTheScreen();
    const dark = createTheme({ mode: 'dark', direction: 'ltr', script: 'latin' }).theme;
    expect(background).toHaveBeenLastCalledWith(dark.colors.background);
  });

  it('keeps the appearance when saving fails', async () => {
    answerApi(apiWith({ '/me': { status: 500 } }));
    await startApp('/settings/preferences');
    await fireEvent.press(await screen.findByRole('button', { name: /^Appearance/ }));
    await fireEvent.press(screen.getByRole('button', { name: 'Light' }));

    expect(
      await screen.findByText('Something went wrong on the server. Try again later.'),
    ).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Appearance: Match the device' })).toBeOnTheScreen();
    expect(usePreferencesStore.getState().themePreference).toBe('system');
  });

  describe('language', () => {
    beforeEach(() => {
      jest.replaceProperty(I18nManager, 'isRTL', false);
      jest.spyOn(I18nManager, 'forceRTL').mockImplementation(() => undefined);
      jest.spyOn(I18nManager, 'allowRTL').mockImplementation(() => undefined);
      jest.spyOn(DevSettings, 'reload').mockImplementation(() => undefined);
      jest.spyOn(Alert, 'alert').mockImplementation((_title, _message, buttons) => {
        (buttons as AlertButton[] | undefined)?.[1]?.onPress?.();
      });
    });

    it('saves the language on the account, then switches and restarts', async () => {
      answerApi(apiWith({ '/me': updated({ preferred_locale: 'ar' }) }));
      await startApp('/settings/preferences');
      await fireEvent.press(await screen.findByRole('button', { name: 'Language: English' }));
      await fireEvent.press(screen.getByRole('button', { name: 'العربية' }));

      await waitFor(() => expect(DevSettings.reload).toHaveBeenCalled());
      expect(sentTo('/me')).toEqual([['patch', { preferred_locale: 'ar', version: 1 }]]);
      expect(usePreferencesStore.getState().language).toBe('ar');
      expect(I18nManager.forceRTL).toHaveBeenLastCalledWith(true);
    });

    it('stays in the language when saving fails', async () => {
      answerApi(apiWith({ '/me': { status: 500 } }));
      await startApp('/settings/preferences');
      await fireEvent.press(await screen.findByRole('button', { name: 'Language: English' }));
      await fireEvent.press(screen.getByRole('button', { name: 'العربية' }));

      expect(
        await screen.findByText('Something went wrong on the server. Try again later.'),
      ).toBeOnTheScreen();
      expect(usePreferencesStore.getState().language).not.toBe('ar');
      expect(I18nManager.forceRTL).not.toHaveBeenCalledWith(true);
      expect(DevSettings.reload).not.toHaveBeenCalled();
    });
  });

  it('chooses the digits in Arabic, on this device only', async () => {
    usePreferencesStore.setState({ language: 'ar' });
    await startApp('/settings/preferences');
    await fireEvent.press(
      await screen.findByRole('button', { name: 'الأرقام: أرقام غربية (0–9)' }),
    );
    await fireEvent.press(screen.getByRole('button', { name: 'أرقام هندية (٠–٩)' }));

    expect(
      await screen.findByRole('button', { name: 'الأرقام: أرقام هندية (٠–٩)' }),
    ).toBeOnTheScreen();
    expect(usePreferencesStore.getState().digits).toBe('arab');
    expect(sentTo('/me')).toEqual([]);
  });
});

describe('time zone', () => {
  it('searches the list and saves the zone chosen', async () => {
    answerApi(apiWith({ '/time-zones': ZONES, '/me': updated({ timezone: 'Africa/Cairo' }) }));
    const router = await startApp('/settings/preferences');
    await fireEvent.press(await screen.findByRole('button', { name: `Time zone, ${deviceZone}` }));
    await waitFor(() => expect(router.getPathname()).toBe('/settings/preferences/time-zone'));

    expect(await screen.findByText(isolateLtr('Asia/Tokyo'))).toBeOnTheScreen();
    // A space finds the underscore in a zone's name.
    await fireEvent.changeText(screen.getByLabelText('Search time zones'), 'new york');
    expect(await screen.findByText(isolateLtr('America/New York'))).toBeOnTheScreen();
    expect(screen.queryByText(isolateLtr('Asia/Tokyo'))).not.toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('Search time zones'), 'cair');
    expect(screen.queryByText(isolateLtr('Asia/Tokyo'))).not.toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: isolateLtr('Africa/Cairo') }));

    await waitFor(() => expect(router.getPathname()).toBe('/settings/preferences'));
    expect(await screen.findByText('Saved')).toBeOnTheScreen();
    expect(await screen.findByText(isolateLtr('Africa/Cairo'))).toBeOnTheScreen();
    expect(sentTo('/me')).toEqual([['patch', { timezone: 'Africa/Cairo', version: 1 }]]);
  });

  it('marks the zone in use, and goes back to following the device', async () => {
    answerApi(
      apiWith({
        '/me/bootstrap': bootstrapOf({ timezone: 'Asia/Tokyo' }),
        '/time-zones': ZONES,
        '/me': updated({ timezone: null }),
      }),
    );
    await startApp('/settings/preferences/time-zone');

    expect(
      await screen.findByRole('button', { name: isolateLtr('Asia/Tokyo'), selected: true }),
    ).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: deviceZone, selected: false }));

    await waitFor(() => expect(sentTo('/me')).toEqual([['patch', { timezone: null, version: 1 }]]));
  });

  it('says when nothing matches, and clears the search', async () => {
    answerApi(apiWith({ '/time-zones': ZONES }));
    await startApp('/settings/preferences/time-zone');
    await fireEvent.changeText(await screen.findByLabelText('Search time zones'), 'Atlantis');

    expect(await screen.findByText('No results')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Clear filters' }));
    expect(await screen.findByText(isolateLtr('Asia/Tokyo'))).toBeOnTheScreen();
  });

  it('offers to try again when the list fails to load', async () => {
    const limited = envelope('rate_limited', 'Too many requests. Try again in a minute.');
    answerApi(apiWith({ '/time-zones': { status: 429, data: limited } }));
    await startApp('/settings/preferences/time-zone');

    expect(await screen.findByText('Too many requests. Try again in a minute.')).toBeOnTheScreen();
    answerApi(apiWith({ '/time-zones': ZONES }));
    await fireEvent.press(screen.getByRole('button', { name: 'Try again' }));
    expect(await screen.findByText(isolateLtr('Asia/Tokyo'))).toBeOnTheScreen();
  });
});
