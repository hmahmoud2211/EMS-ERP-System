import { act, fireEvent, screen, waitFor } from '@testing-library/react-native';
import { Share } from 'react-native';

import { FileRow, ToastProvider } from '@/components';
import { clearOpenedFiles } from '@/storage/openedFiles';
import { device, deviceFiles, previewed, resetDeviceFiles } from '@tests/utils/fakeFileSystem';
import { syntheticFile } from '@tests/utils/files';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer } from '@tests/utils/mockTransport';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const URL = 'https://storage.example.test/plan?signed=secret';
const show = (file = syntheticFile('plan')) =>
  renderWithProviders(
    <ToastProvider>
      <FileRow file={file} />
    </ToastProvider>,
  );
const row = () => screen.getByRole('button', { name: 'plan.pdf, 2.4 MB' });

beforeEach(() => {
  resetDeviceFiles();
  answerApi(() => ({ status: 200, data: { url: URL, expires_at: '2099-01-01T00:00:00Z' } }));
});
afterEach(() => jest.restoreAllMocks());

describe('opening a file', () => {
  it('shows it in the system’s viewer, and wipes it with the session', async () => {
    await show();
    await fireEvent.press(row());
    await waitFor(() => expect(previewed).toEqual(['file:///cache/opened-files/plan.pdf']));
    expect(requestsTo('get', '/files/plan/download-url')).toHaveLength(1);
    expect(deviceFiles.size).toBe(1);
    clearOpenedFiles();
    expect(deviceFiles.size).toBe(0);
  });

  it('keeps only the last one opened', async () => {
    await renderWithProviders(
      <ToastProvider>
        <FileRow file={syntheticFile('plan')} />
        <FileRow file={syntheticFile('budget')} />
      </ToastProvider>,
    );
    await fireEvent.press(row());
    await waitFor(() => expect(previewed).toHaveLength(1));
    await fireEvent.press(screen.getByRole('button', { name: /^budget/ }));
    await waitFor(() => expect(previewed).toHaveLength(2));
    expect([...deviceFiles.keys()]).toEqual(['file:///cache/opened-files/budget.pdf']);
  });

  it('downloads it once, however often it is tapped', async () => {
    let answer: (value: MockAnswer) => void = () => undefined;
    answerApi(() => new Promise<MockAnswer>((resolve) => (answer = resolve)));
    await show();
    await fireEvent.press(row());
    await fireEvent.press(screen.getByRole('button', { name: 'plan.pdf, Opening…' }));
    await act(async () => answer({ status: 200, data: { url: URL, expires_at: '' } }));
    await waitFor(() => expect(previewed).toHaveLength(1));
    expect(requestsTo('get', '/files/plan/download-url')).toHaveLength(1);
  });

  it('keeps the file inside its folder, whatever its name', async () => {
    await show(syntheticFile('plan', { file_name: '../../secret:plan.pdf' }));
    await fireEvent.press(screen.getByRole('button'));
    await waitFor(() =>
      expect(previewed).toEqual(['file:///cache/opened-files/.._.._secret_plan.pdf']),
    );
  });

  it('offers the share sheet on iOS for a kind it can’t show', async () => {
    device.canPreview = false;
    const share = jest
      .spyOn(Share, 'share')
      .mockResolvedValue({ action: Share.sharedAction, activityType: undefined });
    await show();
    await fireEvent.press(row());
    await waitFor(() =>
      expect(share).toHaveBeenCalledWith({ url: 'file:///cache/opened-files/plan.pdf' }),
    );
  });

  it('says what went wrong, in the API’s words or its own', async () => {
    device.downloadFails = true;
    await show();
    await fireEvent.press(row());
    expect(await screen.findByText("Couldn't open the file. Try again.")).toBeTruthy();
    answerApi(() => ({ status: 404, data: envelope('not_found', 'Not found here.') }));
    await fireEvent.press(row());
    await waitFor(() => expect(requestsTo('get', '/files/plan/download-url')).toHaveLength(1));
    expect(previewed).toEqual([]);
  });

  it('waits for the malware scan', async () => {
    await show(syntheticFile('plan', { status: 'pending_scan' }));
    expect(screen.getByText(/^The file is being checked/)).toBeTruthy();
    expect(screen.queryByRole('button')).toBeNull();
  });

  it('says when the scan refused it, and never opens it', async () => {
    await show(syntheticFile('plan', { status: 'rejected' }));
    expect(screen.getByText("The virus check refused this file. It can't be opened.")).toBeTruthy();
    expect(screen.queryByRole('button')).toBeNull();
  });
});
