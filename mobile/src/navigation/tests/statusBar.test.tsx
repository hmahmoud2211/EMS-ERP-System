import { renderWithProviders } from '@tests/utils/renderWithProviders';
import { Stack } from 'expo-router';

import { useAuthStore } from '@/stores/authStore';
import type { ThemePreference } from '@/theme';

import { AuthLayout } from '../AuthLayout';
import { RootStack } from '../RootStack';
import { useStackHeader } from '../useStackHeader';

// The native stack itself is replaced, to read the options each navigator gives its screens.
jest.mock('expo-router', () => ({
  Redirect: () => null,
  Stack: Object.assign(
    jest.fn(() => null),
    { Screen: () => null },
  ),
}));

const stackOptions = () => jest.mocked(Stack).mock.lastCall?.[0].screenOptions;

// The signed-in stack's options, as `ProtectedRoute` gives them.
function HeaderStack() {
  return <Stack screenOptions={useStackHeader()} />;
}

beforeEach(() => {
  jest.mocked(Stack).mockClear();
  useAuthStore.setState({ status: 'signedOut' });
});

// In development and release builds each screen sets iOS's status bar, so every stack says how.
describe.each<[ThemePreference, 'light' | 'dark']>([
  ['dark', 'light'],
  ['light', 'dark'],
])('with the %s theme on a light device', (preference, style) => {
  it(`the root stack's screens draw the status bar ${style}`, async () => {
    await renderWithProviders(<RootStack />, { preference });
    expect(stackOptions()).toMatchObject({ headerShown: false, statusBarStyle: style });
  });

  it(`sign-in's screens draw the status bar ${style}`, async () => {
    await renderWithProviders(<AuthLayout />, { preference });
    expect(stackOptions()).toMatchObject({ headerShown: false, statusBarStyle: style });
  });

  it(`screens with a header draw the status bar ${style}`, async () => {
    await renderWithProviders(<HeaderStack />, { preference });
    expect(stackOptions()).toMatchObject({ headerShown: true, statusBarStyle: style });
  });
});
