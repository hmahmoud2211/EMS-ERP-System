import { answerApi, apiRequests } from '@tests/utils/mockApi';
import { createTestQueryClient } from '@tests/utils/renderWithProviders';
import { QueryClientProvider } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react-native';
import { StrictMode } from 'react';

import { ToastProvider } from '@/components';
import { I18nProvider } from '@/localization';
import { ThemeProvider } from '@/theme';

import { VerifyEmailScreen } from '..';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);
jest.mock('expo-router', () => ({
  ...jest.requireActual<typeof import('expo-router')>('expo-router'),
  useLocalSearchParams: () => ({ token: 'verify-1' }),
}));

// In development React mounts a screen, unmounts it, and mounts it again, running its effects
// twice; StrictMode does the same here, from the root down. A verification link works once,
// so the screen must send it once.
it('sends the link once, even when React runs the effect twice', async () => {
  answerApi(() => ({ status: 204 }));
  await render(
    <StrictMode>
      <I18nProvider language="en">
        <ThemeProvider preference="light" script="latin">
          <QueryClientProvider client={createTestQueryClient()}>
            <ToastProvider>
              <VerifyEmailScreen />
            </ToastProvider>
          </QueryClientProvider>
        </ThemeProvider>
      </I18nProvider>
    </StrictMode>,
  );

  expect(await screen.findByRole('header', { name: 'Email verified' })).toBeOnTheScreen();
  const sent = apiRequests.filter((request) => request.url === '/auth/email-verification/confirm');
  expect(sent).toEqual([expect.objectContaining({ data: JSON.stringify({ token: 'verify-1' }) })]);
});
