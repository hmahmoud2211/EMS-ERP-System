import { act, fireEvent, screen } from '@testing-library/react-native';

import { AppAvatar, IdentityHeader } from '@/components';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer } from '@tests/utils/mockTransport';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const hidden = { includeHiddenElements: true };
const URL = 'https://storage.example.test/photo?signed=secret';
const DOWNLOAD = '/files/photo-1/download-url';
const answer = (download: MockAnswer) =>
  answerApi((config) =>
    config.url === DOWNLOAD ? download : { status: 404, data: envelope('not_found') },
  );
const photo = () => screen.queryByTestId('avatar-photo', hidden);

describe('a person’s photo', () => {
  it('replaces the initials, from a short-lived URL no cache keeps', async () => {
    answer({ status: 200, data: { url: URL, expires_at: '2099-01-01T00:00:00Z' } });
    await renderWithProviders(<AppAvatar name="Hana Adel" photoId="photo-1" />);

    const image = await screen.findByTestId('avatar-photo', hidden);
    expect(image.props.source).toEqual({ uri: URL, cache: 'reload' });
    expect(screen.queryByText('HA', hidden)).toBeNull();
    expect(requestsTo('get', DOWNLOAD)).toHaveLength(1);
    // Still decorative: the name beside it is read, never the picture.
    expect(screen.queryByTestId('avatar-photo')).toBeNull();
    expect(image.parent?.props).toMatchObject({
      accessibilityElementsHidden: true,
      importantForAccessibility: 'no-hide-descendants',
    });
  });

  it('gives way to the initials when it can’t be drawn', async () => {
    answer({ status: 200, data: { url: URL, expires_at: '2099-01-01T00:00:00Z' } });
    await renderWithProviders(<AppAvatar name="Hana Adel" photoId="photo-1" />);

    await fireEvent(await screen.findByTestId('avatar-photo', hidden), 'error');
    expect(photo()).toBeNull();
    expect(screen.getByText('HA', hidden)).toBeTruthy();
  });

  it('is the initials while the file is checked, and asks for nothing without one', async () => {
    answer({ status: 409, data: envelope('conflict') });
    const view = await renderWithProviders(
      <IdentityHeader name="Hana Adel" photoId="photo-1" detail="E-HANA" />,
    );
    await act(async () => {});
    expect(requestsTo('get', DOWNLOAD)).toHaveLength(1);
    expect(photo()).toBeNull();
    expect(screen.getByText('HA', hidden)).toBeTruthy();

    await view.unmount();
    answer({ status: 409, data: envelope('conflict') });
    await renderWithProviders(<IdentityHeader name="Hana Adel" photoId={null} />);
    expect(screen.getByText('HA', hidden)).toBeTruthy();
    expect(requestsTo('get', DOWNLOAD)).toEqual([]);
  });
});
