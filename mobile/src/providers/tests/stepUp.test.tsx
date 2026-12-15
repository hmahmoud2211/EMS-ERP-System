import { answerApi, apiRequests } from '@tests/utils/mockApi';
import { envelope } from '@tests/utils/mockTransport';
import { syntheticBootstrap, syntheticUser } from '@tests/utils/bootstrap';
import { createTestQueryClient, renderWithProviders } from '@tests/utils/renderWithProviders';
import { fireEvent, screen, waitFor } from '@testing-library/react-native';
import { useState } from 'react';
import { Text } from 'react-native';

import { apiClient } from '@/api';
import { AppButton } from '@/components';
import { bootstrapKeys } from '@/hooks/useBootstrapQuery';
import { isStepUpCancelled, useStepUp } from '@/hooks/useStepUp';
import { StepUpProvider } from '@/providers/StepUpProvider';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

// A sensitive action that the API refuses until the user has confirmed their identity.
function Probe() {
  const stepUp = useStepUp();
  const [outcome, setOutcome] = useState('none');
  const act = () =>
    stepUp
      .run(() => apiClient.post('/sensitive'))
      .then(
        () => setOutcome('done'),
        (error: unknown) => setOutcome(isStepUpCancelled(error) ? 'cancelled' : 'failed'),
      );
  return (
    <>
      <AppButton label="Act" onPress={() => void act()} />
      <Text>{`outcome: ${outcome}`}</Text>
    </>
  );
}

function sensitiveApi({ confirmed = false, wrongPassword = false } = {}) {
  let identityConfirmed = confirmed;
  answerApi((config) => {
    if (config.url === '/auth/reauthenticate') {
      const body = JSON.parse(String(config.data)) as { password?: string; code?: string };
      if (wrongPassword && body.password === 'wrong-password') {
        return { status: 401, data: envelope('invalid_credentials', 'The details are incorrect.') };
      }
      identityConfirmed = true;
      return { status: 200, data: { valid_for: 300 } };
    }
    if (config.url === '/sensitive') {
      return identityConfirmed
        ? { status: 204 }
        : { status: 403, data: envelope('reauthentication_required') };
    }
    return { status: 404, data: envelope('not_found') };
  });
}

async function renderProbe({ mfaEnabled = false } = {}) {
  const queryClient = createTestQueryClient();
  const bootstrap = syntheticBootstrap({ user: syntheticUser({ mfa_enabled: mfaEnabled }) });
  queryClient.setQueryData(bootstrapKeys.forOrganization(null), bootstrap);
  await renderWithProviders(
    <StepUpProvider>
      <Probe />
    </StepUpProvider>,
    { queryClient },
  );
}

const sent = (url: string) => apiRequests.filter((request) => request.url === url);

describe('step-up (SECURITY §3.8)', () => {
  it('runs the action at once when the API asks for nothing', async () => {
    sensitiveApi({ confirmed: true });
    await renderProbe();
    await fireEvent.press(screen.getByRole('button', { name: 'Act' }));
    expect(await screen.findByText('outcome: done')).toBeOnTheScreen();
    expect(screen.queryByText("Confirm it's you")).not.toBeOnTheScreen();
    expect(sent('/auth/reauthenticate')).toHaveLength(0);
  });

  it('asks for the password, then runs the action once more', async () => {
    sensitiveApi();
    await renderProbe();
    await fireEvent.press(screen.getByRole('button', { name: 'Act' }));

    expect(await screen.findByRole('header', { name: "Confirm it's you" })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Use a code instead' })).not.toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('Password'), 'amber-harbor-lantern');
    await fireEvent.press(screen.getByRole('button', { name: 'Confirm' }));

    expect(await screen.findByText('outcome: done')).toBeOnTheScreen();
    expect(sent('/auth/reauthenticate').map((request) => request.data)).toEqual([
      JSON.stringify({ password: 'amber-harbor-lantern' }),
    ]);
    expect(sent('/sensitive')).toHaveLength(2);
    expect(screen.queryByRole('header', { name: "Confirm it's you" })).not.toBeOnTheScreen();
  });

  it("shows the API's answer to a wrong password and lets the user try again", async () => {
    sensitiveApi({ wrongPassword: true });
    await renderProbe();
    await fireEvent.press(screen.getByRole('button', { name: 'Act' }));
    await fireEvent.changeText(await screen.findByLabelText('Password'), 'wrong-password');
    await fireEvent.press(screen.getByRole('button', { name: 'Confirm' }));
    expect(await screen.findByText('The details are incorrect.')).toBeOnTheScreen();
    expect(screen.getByText('outcome: none')).toBeOnTheScreen();

    await fireEvent.changeText(screen.getByLabelText('Password'), 'amber-harbor-lantern');
    await fireEvent.press(screen.getByRole('button', { name: 'Confirm' }));
    expect(await screen.findByText('outcome: done')).toBeOnTheScreen();
  });

  it('asks for something before sending anything', async () => {
    sensitiveApi();
    await renderProbe();
    await fireEvent.press(screen.getByRole('button', { name: 'Act' }));
    await fireEvent.press(await screen.findByRole('button', { name: 'Confirm' }));
    expect(await screen.findByText('Enter your password.')).toBeOnTheScreen();
    expect(sent('/auth/reauthenticate')).toHaveLength(0);
  });

  it('gives up when the user closes the sheet, without running the action again', async () => {
    sensitiveApi();
    await renderProbe();
    await fireEvent.press(screen.getByRole('button', { name: 'Act' }));
    await fireEvent.press(await screen.findByRole('button', { name: 'Close' }));
    expect(await screen.findByText('outcome: cancelled')).toBeOnTheScreen();
    expect(sent('/sensitive')).toHaveLength(1);
    expect(sent('/auth/reauthenticate')).toHaveLength(0);
  });

  it('accepts a code from the authenticator app when two-step sign-in is on', async () => {
    sensitiveApi();
    await renderProbe({ mfaEnabled: true });
    await fireEvent.press(screen.getByRole('button', { name: 'Act' }));
    await fireEvent.press(await screen.findByRole('button', { name: 'Use a code instead' }));
    expect(screen.getByText('Enter the code from your authenticator app.')).toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('Code'), ' 123456 ');
    await fireEvent.press(screen.getByRole('button', { name: 'Confirm' }));

    expect(await screen.findByText('outcome: done')).toBeOnTheScreen();
    await waitFor(() =>
      expect(sent('/auth/reauthenticate').map((request) => request.data)).toEqual([
        JSON.stringify({ code: '123456' }),
      ]),
    );
  });
});
