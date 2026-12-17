import { renderWithProviders } from '@tests/utils/renderWithProviders';
import { isRunningInExpoGo } from 'expo';
import { Stack } from 'expo-router';

import { useAuthStore } from '@/stores/authStore';
import type { ThemePreference } from '@/theme';

import { AppStack } from '../AppStack';
import { AuthLayout } from '../AuthLayout';

// The native stack itself is replaced, to read the options each navigator gives its screens.
jest.mock('expo-router', () => ({
  Redirect: () => null,
  Stack: Object.assign(
    jest.fn(() => null),
    { Screen: () => null },
  ),
}));

jest.mock('expo', () => ({
  ...jest.requireActual<object>('expo'),
  isRunningInExpoGo: jest.fn(() => false),
}));

const stackOptions = () => jest.mocked(Stack).mock.lastCall?.[0].screenOptions;

beforeEach(() => {
  jest.mocked(Stack).mockClear();
  useAuthStore.setState({ status: 'signedOut' });
});

// In development and release builds each screen sets iOS's status bar, so every stack says how.
describe.each<[ThemePreference, 'light' | 'dark']>([
  ['dark', 'light'],
  ['light', 'dark'],
])('with the %s theme on a light device', (preference, style) => {
  it(`the app's screens draw the status bar ${style}`, async () => {
    await renderWithProviders(<AppStack />, { preference });
    expect(stackOptions()).toMatchObject({ headerShown: false, statusBarStyle: style });
  });

  it(`sign-in's screens draw the status bar ${style}`, async () => {
    await renderWithProviders(<AuthLayout />, { preference });
    expect(stackOptions()).toMatchObject({ headerShown: false, statusBarStyle: style });
  });
});

// There, a screen that sets it is an error on iOS.
it('leaves the status bar to the app in Expo Go', async () => {
  jest.mocked(isRunningInExpoGo).mockReturnValueOnce(true);
  await renderWithProviders(<AppStack />, { preference: 'dark' });
  expect(stackOptions()).not.toHaveProperty('statusBarStyle');
});
