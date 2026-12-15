import { act, fireEvent, screen, waitFor } from '@testing-library/react-native';
import { getDocumentAsync } from 'expo-document-picker';
import { launchCameraAsync, requestCameraPermissionsAsync } from 'expo-image-picker';
import { useEffect } from 'react';
import { useForm, useWatch } from 'react-hook-form';

import { FormFileUpload, ToastProvider } from '@/components';
import { type UploadItem, uploadProblem } from '@/utils/uploads';
import { device, deviceFiles, resetDeviceFiles, sentFiles } from '@tests/utils/fakeFileSystem';
import { completing, uploadRoutes } from '@tests/utils/files';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { renderWithProviders } from '@tests/utils/renderWithProviders';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

interface Values {
  files: UploadItem[];
}

function Host({ onFiles }: { onFiles: (files: UploadItem[]) => void }) {
  const { control } = useForm<Values>({ defaultValues: { files: [] } });
  const files = useWatch({ control, name: 'files' });
  useEffect(() => onFiles(files), [onFiles, files]);
  return (
    <ToastProvider>
      <FormFileUpload
        control={control}
        name="files"
        label="Attachments"
        purpose="approvals.attachment"
        maxFiles={2}
      />
    </ToastProvider>
  );
}

const routes =
  (extra: Record<string, MockAnswer | MockHandler> = {}): MockHandler =>
  (config) => {
    const all = { ...uploadRoutes, ...completing('a.pdf'), ...completing('b.pdf'), ...extra };
    const route = all[`${config.method ?? ''} ${config.url ?? ''}`];
    if (route === undefined) return { status: 404, data: envelope('not_found') };
    return typeof route === 'function' ? route(config) : route;
  };

function chooseFiles(...names: string[]) {
  chooseFrom('file:///cache/picked', ...names);
}

function chooseFrom(folder: string, ...names: string[]) {
  const assets = names.map((name) => {
    const uri = `${folder}/${name}`;
    deviceFiles.set(uri, { size: 500 });
    return { uri, name, size: 500, mimeType: 'application/pdf', lastModified: 0 };
  });
  jest.mocked(getDocumentAsync).mockResolvedValueOnce({ canceled: false, assets });
}

async function add(source: string) {
  await fireEvent.press(screen.getByRole('button', { name: 'Add a file: Attachments' }));
  await fireEvent.press(screen.getByRole('button', { name: source }));
}

const latest = (onFiles: jest.Mock) => onFiles.mock.calls.at(-1)?.[0] as UploadItem[];

beforeEach(() => {
  resetDeviceFiles();
  answerApi(routes());
});

describe('FormFileUpload', () => {
  it('sends each file to storage, shows how far it is, and keeps its id', async () => {
    device.holdUploads = true;
    const onFiles = jest.fn();
    await renderWithProviders(<Host onFiles={onFiles} />);
    chooseFiles('a.pdf', 'b.pdf');
    await add('Choose a file');

    await waitFor(() => expect(sentFiles).toHaveLength(2));
    expect(uploadProblem(latest(onFiles))).toBe('uploading');
    expect(sentFiles[0]).toMatchObject({
      url: 'https://storage.example.test/a.pdf?signed=secret',
      headers: { 'Content-Type': 'application/pdf' },
    });
    await act(async () => sentFiles[0]?.progress(0.42));
    expect(screen.getByText('Uploading: 42%')).toBeTruthy();
    // The second one arrives first: neither overwrites the other.
    await act(async () => sentFiles[1]?.answer(200));
    await act(async () => sentFiles[0]?.answer(200));
    await waitFor(() =>
      expect(latest(onFiles).map((item) => item.fileId)).toEqual(['file-a.pdf', 'file-b.pdf']),
    );
    expect(uploadProblem(latest(onFiles))).toBeNull();
    // Two is the most this field takes, and the picker's copies are gone from the device.
    expect(screen.queryByRole('button', { name: 'Add a file: Attachments' })).toBeNull();
    expect(deviceFiles.size).toBe(0);
    const url = '/files/upload-sessions';
    expect(JSON.parse(String(requestsTo('post', url)[0]?.data))).toEqual({
      purpose: 'approvals.attachment',
      file_name: 'a.pdf',
      content_type: 'application/pdf',
      size_bytes: 500,
    });
  });

  it('says why a file was refused, and takes it out', async () => {
    const onFiles = jest.fn();
    await renderWithProviders(<Host onFiles={onFiles} />);
    chooseFiles('tool.exe');
    await add('Choose a file');
    expect(await screen.findByText('This type isn’t allowed.')).toBeTruthy();
    expect(uploadProblem(latest(onFiles))).toBe('failed');
    await fireEvent.press(screen.getByRole('button', { name: 'Remove tool.exe' }));
    expect(latest(onFiles)).toEqual([]);
    expect(deviceFiles.size).toBe(0);
  });

  it('says that an empty file is empty, and sends nothing', async () => {
    const onFiles = jest.fn();
    await renderWithProviders(<Host onFiles={onFiles} />);
    const asset = { uri: 'file:///cache/empty.pdf', name: 'empty.pdf', size: 0, lastModified: 0 };
    jest.mocked(getDocumentAsync).mockResolvedValueOnce({ canceled: false, assets: [asset] });
    await add('Choose a file');
    expect(await screen.findByText('This file is empty. Choose another one.')).toBeTruthy();
    expect(uploadProblem(latest(onFiles))).toBe('failed');
    expect(requestsTo('post', '/files/upload-sessions')).toEqual([]);
  });

  it('tries a failed upload again', async () => {
    device.holdUploads = true;
    const onFiles = jest.fn();
    await renderWithProviders(<Host onFiles={onFiles} />);
    chooseFiles('a.pdf');
    await add('Choose a file');
    await waitFor(() => expect(sentFiles).toHaveLength(1));
    await act(async () => sentFiles[0]?.fail());
    await fireEvent.press(await screen.findByRole('button', { name: 'Try again' }));
    await waitFor(() => expect(sentFiles).toHaveLength(2));
    await act(async () => sentFiles[1]?.answer(200));
    await waitFor(() => expect(latest(onFiles)[0]?.fileId).toBe('file-a.pdf'));
  });

  it('keeps nothing when storage refuses the bytes', async () => {
    device.holdUploads = true;
    const onFiles = jest.fn();
    await renderWithProviders(<Host onFiles={onFiles} />);
    chooseFiles('a.pdf');
    await add('Choose a file');
    await waitFor(() => expect(sentFiles).toHaveLength(1));
    await act(async () => sentFiles[0]?.answer(403));
    await waitFor(() => expect(uploadProblem(latest(onFiles))).toBe('failed'));
    expect(requestsTo('post', '/files/upload-sessions/a.pdf/actions/complete')).toHaveLength(0);
  });

  it('names a photo that has no name, and needs the user’s yes for the camera', async () => {
    const onFiles = jest.fn();
    await renderWithProviders(<Host onFiles={onFiles} />);
    const refused = { granted: false } as Awaited<ReturnType<typeof requestCameraPermissionsAsync>>;
    jest.mocked(requestCameraPermissionsAsync).mockResolvedValueOnce(refused);
    await add('Take a photo');
    expect(await screen.findByText(/^The app can't use the camera/)).toBeTruthy();
    expect(launchCameraAsync).not.toHaveBeenCalled();

    const asset = { uri: 'file:///cache/shot.jpg', width: 1, height: 1, mimeType: 'image/jpeg' };
    jest
      .mocked(launchCameraAsync)
      .mockResolvedValueOnce({ canceled: false, assets: [{ ...asset, fileSize: 900 }] });
    await fireEvent.press(screen.getByRole('button', { name: 'Take a photo' }));
    await waitFor(() => expect(latest(onFiles)).toHaveLength(1));
    expect(latest(onFiles)[0]?.name).toMatch(/\.jpg$/);
    expect(screen.getByText('900 B')).toBeTruthy();
  });

  it('never deletes a file that isn’t the picker’s copy', async () => {
    const onFiles = jest.fn();
    await renderWithProviders(<Host onFiles={onFiles} />);
    chooseFrom('file:///documents', 'a.pdf');
    await add('Choose a file');
    await waitFor(() => expect(uploadProblem(latest(onFiles))).toBeNull());
    expect(latest(onFiles)).toHaveLength(1);
    expect([...deviceFiles.keys()]).toEqual(['file:///documents/a.pdf']);
  });

  it('stops a file that is taken out on its way', async () => {
    device.holdUploads = true;
    const onFiles = jest.fn();
    await renderWithProviders(<Host onFiles={onFiles} />);
    chooseFiles('a.pdf');
    await add('Choose a file');
    await waitFor(() => expect(sentFiles).toHaveLength(1));
    await fireEvent.press(screen.getByRole('button', { name: 'Remove a.pdf' }));
    await act(async () => sentFiles[0]?.answer(200));
    expect(latest(onFiles)).toEqual([]);
    expect(requestsTo('post', '/files/upload-sessions/a.pdf/actions/complete')).toHaveLength(0);
  });

  it('stops what is on its way when the form closes', async () => {
    device.holdUploads = true;
    const view = await renderWithProviders(<Host onFiles={jest.fn()} />);
    chooseFiles('a.pdf');
    await add('Choose a file');
    await waitFor(() => expect(sentFiles).toHaveLength(1));
    await view.unmount();
    await act(async () => sentFiles[0]?.answer(200));
    expect(requestsTo('post', '/files/upload-sessions/a.pdf/actions/complete')).toHaveLength(0);
  });
});
