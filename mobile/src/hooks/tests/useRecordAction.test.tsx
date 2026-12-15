import { fireEvent, screen, waitFor } from '@testing-library/react-native';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { syntheticBootstrap } from '@tests/utils/bootstrap';
import { envelope, type MockAnswer } from '@tests/utils/mockTransport';
import { createTestQueryClient, renderWithProviders } from '@tests/utils/renderWithProviders';

import { apiClient } from '@/api';
import { AppButton, ToastProvider } from '@/components';
import { bootstrapKeys } from '@/hooks/useBootstrapQuery';
import { useRecordAction } from '@/hooks/useRecordAction';
import { StepUpProvider } from '@/providers/StepUpProvider';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const outcome = jest.fn();

function Probe() {
  const { run } = useRecordAction(
    (id: string, headers) => apiClient.post(`/records/${id}`, null, { headers }),
    [],
  );
  const act = () => void run({ send: 'r-1', done: 'It worked.' }).then(outcome);
  return <AppButton label="Act" onPress={act} />;
}

async function press(answer: MockAnswer) {
  answerApi(() => answer);
  const queryClient = createTestQueryClient();
  queryClient.setQueryData(bootstrapKeys.forOrganization(null), syntheticBootstrap());
  await renderWithProviders(
    <ToastProvider>
      <StepUpProvider>
        <Probe />
      </StepUpProvider>
    </ToastProvider>,
    { queryClient },
  );
  await fireEvent.press(screen.getByRole('button', { name: 'Act' }));
}

beforeEach(() => outcome.mockClear());

describe('an action on a record', () => {
  it('says that it worked', async () => {
    await press({ status: 204 });
    expect(await screen.findByText('It worked.')).toBeOnTheScreen();
    expect(outcome).toHaveBeenCalledWith(true);
  });

  it('says why it didn’t', async () => {
    await press({ status: 409, data: envelope('conflict', 'Someone else changed it.') });
    expect(await screen.findByText(/Someone else changed it|changed/)).toBeOnTheScreen();
    expect(outcome).toHaveBeenCalledWith(false);
  });

  it('says nothing when the user closes the identity check', async () => {
    await press({ status: 403, data: envelope('reauthentication_required', 'Confirm first.') });
    await fireEvent.press(await screen.findByRole('button', { name: 'Close' }));
    await waitFor(() => expect(outcome).toHaveBeenCalledWith(false));
    expect(screen.queryByRole('alert')).toBeNull();
    expect(requestsTo('post', '/records/r-1')).toHaveLength(1);
  });
});
