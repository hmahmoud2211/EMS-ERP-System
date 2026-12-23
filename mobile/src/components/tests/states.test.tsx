import { fireEvent, screen } from '@testing-library/react-native';

import { ApiError } from '@/api';
import {
  AppCard,
  AppText,
  ErrorState,
  QueryState,
  type QueryStateProps,
  StateMessage,
} from '@/components';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

describe('ErrorState', () => {
  it('shows the API’s message, a retry, and the request id for support', async () => {
    const onRetry = jest.fn();
    const error = new ApiError({
      kind: 'response',
      status: 500,
      code: 'internal_error',
      serverMessage: 'Something went wrong on our side.',
      requestId: 'req-42',
    });
    await renderWithProviders(<ErrorState error={error} onRetry={onRetry} />);

    expect(screen.getByRole('header')).toHaveTextContent('Something went wrong');
    expect(screen.getByText('Something went wrong on our side.')).toBeOnTheScreen();
    expect(screen.getByText(/req-42/)).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Try again' }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it('says the app is offline when the network failed, in Arabic too', async () => {
    await renderWithProviders(
      <ErrorState error={new ApiError({ kind: 'network', code: 'network_error' })} />,
      {
        language: 'ar',
      },
    );

    expect(screen.getByRole('header')).toHaveTextContent('أنت غير متصل');
    expect(screen.queryByRole('button')).toBeNull();
  });
});

describe('StateMessage and AppCard', () => {
  it('lays out a title, message, and footnote, and the card a heading', async () => {
    await renderWithProviders(
      <>
        <StateMessage
          icon="view-grid-outline"
          title="No organizations"
          message="Ask an admin."
          footnote="F"
        />
        <AppCard title="Account">
          <AppText>Body</AppText>
        </AppCard>
      </>,
    );

    expect(screen.getByRole('header', { name: 'No organizations' })).toBeOnTheScreen();
    expect(screen.getByText('Ask an admin.')).toBeOnTheScreen();
    expect(screen.getByRole('header', { name: 'Account' })).toBeOnTheScreen();
    expect(screen.getByText('Body')).toBeOnTheScreen();
  });
});

describe('QueryState', () => {
  const query = (state: Partial<QueryStateProps['query']>): QueryStateProps['query'] => ({
    isPending: true,
    fetchStatus: 'fetching',
    error: null,
    refetch: jest.fn(),
    ...state,
  });

  it('waits while the record loads', async () => {
    await renderWithProviders(<QueryState query={query({})} />);
    expect(screen.getByLabelText('Loading')).toBeOnTheScreen();
  });

  it('says when the device is offline', async () => {
    await renderWithProviders(<QueryState query={query({ fetchStatus: 'paused' })} />);
    expect(screen.getByText("You're offline")).toBeOnTheScreen();
  });

  it('shows a failure with Retry', async () => {
    const error = new ApiError({
      kind: 'response',
      status: 503,
      code: 'service_unavailable',
      serverMessage: 'Not available now.',
    });
    const failed = query({ isPending: false, fetchStatus: 'idle', error });
    await renderWithProviders(<QueryState query={failed} />);

    expect(screen.getByText('Something went wrong')).toBeOnTheScreen();
    expect(screen.getByText('Not available now.')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Try again' }));
    expect(failed.refetch).toHaveBeenCalled();
  });

  it('says a record is missing, without a Retry that cannot help', async () => {
    const error = new ApiError({
      kind: 'response',
      status: 404,
      code: 'not_found',
      serverMessage: 'Not found.',
      requestId: 'req-1',
    });
    const failed = query({ isPending: false, fetchStatus: 'idle', error });
    await renderWithProviders(<QueryState query={failed} />);

    expect(screen.getByText('Not found')).toBeOnTheScreen();
    expect(screen.getByText('Not found.')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Try again' })).toBeNull();
    expect(screen.getByText(/req-1/)).toBeOnTheScreen();
  });
});
