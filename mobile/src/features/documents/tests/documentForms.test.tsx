import { getDocumentAsync } from 'expo-document-picker';
import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { device, sentFiles } from '@tests/utils/fakeFileSystem';
import { completing, uploadRoutes } from '@tests/utils/files';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { router } from 'expo-router';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';
import { Alert, type AlertButton } from 'react-native';

import { saveSession } from '@/storage/sessionStorage';

import { splitTags } from '../utils/documentValues';
import {
  CATEGORY,
  EDITOR,
  MANAGER,
  POLICY,
  syntheticDocument,
  syntheticFolder,
} from './documentFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
afterEach(() => jest.restoreAllMocks());
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const created = (data: unknown): MockAnswer => ({ status: 201, data });
const sent = (method: string, url: string) =>
  JSON.parse(String(requestsTo(method, url)[0]?.data)) as Record<string, unknown>;
const save = () => fireEvent.press(screen.getByRole('button', { name: 'Save' }));

const CONTRACTS = syntheticFolder('contracts');
const MANAGES: MockAnswer = MANAGER;

function formsApi(routes: Record<string, MockAnswer | MockHandler> = {}, bootstrap = EDITOR) {
  return apiRoutes(
    {
      ...uploadRoutes,
      ...completing('plan.pdf'),
      'get /documents': page([]),
      'get /documents/doc-1': ok(syntheticDocument()),
      'get /documents/doc-1/versions': ok({ items: [] }),
      'get /request-catalog': ok({ items: [] }),
      'get /document-folders': page([]),
      'get /document-folders/contracts': ok(CONTRACTS),
      'get /document-categories': page([CATEGORY]),
      'get /document-categories/cat-1': ok(CATEGORY),
      'get /retention-policies': page([POLICY]),
      'get /retention-policies/policy-1': ok(POLICY),
      ...routes,
    },
    { '/me/bootstrap': bootstrap },
  );
}

async function attach(name: string) {
  const uri = `file:///cache/picked/${name}`;
  jest.mocked(getDocumentAsync).mockResolvedValueOnce({
    canceled: false,
    assets: [{ uri, name, size: 10, mimeType: 'application/pdf', lastModified: 0 }],
  });
  await fireEvent.press(await screen.findByRole('button', { name: 'Add a file: File' }));
  await fireEvent.press(screen.getByRole('button', { name: 'Choose a file' }));
}

describe('tags', () => {
  it('are split at commas in either script, without repeats', () => {
    expect(splitTags(' Site, pump ،site,, valve ')).toEqual(['site', 'pump', 'valve']);
    expect(splitTags('')).toEqual([]);
  });
});

describe('a new document', () => {
  it('waits for its file, then opens in the folder it was started from', async () => {
    device.holdUploads = true;
    answerApi(formsApi({ 'post /documents': created(syntheticDocument()) }));
    const router = await startApp('/documents/upload?folderId=contracts');
    const inside = { name: 'Folder: contracts (synthetic)' };
    expect(await screen.findByRole('button', inside)).toBeOnTheScreen();
    await save();
    expect((await screen.findAllByText('Fill in this field.')).length).toBe(2);

    await attach('plan.pdf');
    await fireEvent.changeText(screen.getByLabelText('Title, required'), 'Site plan');
    await fireEvent.changeText(screen.getByLabelText('Tags'), 'site, Plan');
    await waitFor(() => expect(sentFiles).toHaveLength(1));
    await save();
    expect(await screen.findByText('Wait until the files are uploaded.')).toBeOnTheScreen();
    expect(requestsTo('post', '/documents')).toHaveLength(0);

    await act(async () => sentFiles[0]?.answer(200));
    await waitFor(() =>
      expect(screen.queryByText('Wait until the files are uploaded.')).toBeNull(),
    );
    await save();
    await waitFor(() => expect(requestsTo('post', '/documents')).toHaveLength(1));
    expect(sent('post', '/documents')).toEqual({
      file_id: 'file-plan.pdf',
      title: 'Site plan',
      description: null,
      folder_id: 'contracts',
      category_id: null,
      confidentiality: 'internal',
      tags: ['site', 'plan'],
      expires_on: null,
      remind_days_before: 30,
    });
    await waitFor(() => expect(router.getPathname()).toBe('/documents/doc-1'));
  });

  it("started from another module's record is kept for it, and the record is next", async () => {
    answerApi(formsApi({ 'post /documents': created(syntheticDocument()) }));
    const app = await startApp('/documents');
    const params = { recordType: 'crm.customer', recordId: 'c-1' };
    await act(async () => router.push({ pathname: '/documents/upload', params }));
    await attach('plan.pdf');
    await fireEvent.changeText(screen.getByLabelText('Title, required'), 'Company profile');
    await save();
    await waitFor(() => expect(requestsTo('post', '/documents')).toHaveLength(1));
    expect(sent('post', '/documents')).toMatchObject({
      file_id: 'file-plan.pdf',
      title: 'Company profile',
      link: { record_type: 'crm.customer', record_id: 'c-1' },
    });
    await waitFor(() => expect(app.getPathname()).toBe('/documents'));
  });
});

describe('an existing document', () => {
  it('changes its details, and its expiry can be taken out', async () => {
    answerApi(formsApi({ 'patch /documents/doc-1': ok(syntheticDocument()) }));
    await startApp('/documents/doc-1/edit');
    expect(await screen.findByDisplayValue('Pump manual (synthetic)')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Add a file: File' })).toBeNull();
    await fireEvent.press(screen.getByRole('button', { name: 'Expires on: 1 Mar 2027' }));
    await fireEvent.press(screen.getByRole('button', { name: 'Clear' }));
    await save();
    await waitFor(() => expect(requestsTo('patch', '/documents/doc-1')).toHaveLength(1));
    expect(sent('patch', '/documents/doc-1')).toMatchObject({
      version: 5,
      expires_on: null,
      tags: ['pump', 'site'],
      owner_user_id: 'u-dana',
    });
  });

  it('gets another owner only from someone who may look up colleagues', async () => {
    answerApi(formsApi());
    await startApp('/documents/doc-1/edit');
    expect(await screen.findByDisplayValue('Pump manual (synthetic)')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Owner/ })).toBeNull();
  });

  it('gets a new version with what changed, and says it needs a new decision', async () => {
    const approved = syntheticDocument({ status: 'approved' });
    answerApi(
      formsApi({
        'get /documents/doc-1': ok(approved),
        'post /documents/doc-1/versions': created(syntheticDocument()),
      }),
    );
    await startApp('/documents/doc-1/versions/new');
    expect(await screen.findByText(/^This document was decided already/)).toBeOnTheScreen();
    await attach('plan.pdf');
    expect(await screen.findByText('2.4 MB')).toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('What changed'), 'New valve');
    await save();
    const url = '/documents/doc-1/versions';
    await waitFor(() => expect(requestsTo('post', url)).toHaveLength(1));
    expect(sent('post', url)).toEqual({
      version: 5,
      file_id: 'file-plan.pdf',
      change_note: 'New valve',
    });
  });
});

describe('folders', () => {
  it('are added inside the open one by their administrator', async () => {
    answerApi(formsApi({ 'post /document-folders': created(CONTRACTS) }, MANAGES));
    await startApp('/documents/folders/contracts');
    await fireEvent.press(await screen.findByRole('button', { name: 'New folder' }));
    await fireEvent.changeText(await screen.findByLabelText('Name, required'), '2026');
    // Only the levels this administrator may see.
    await fireEvent.press(screen.getByRole('button', { name: /^Who may read it/ }));
    expect(screen.queryByRole('radio', { name: 'Restricted' })).toBeNull();
    await fireEvent.press(screen.getByRole('button', { name: 'Close' }));
    await save();
    await waitFor(() => expect(requestsTo('post', '/document-folders')).toHaveLength(1));
    expect(sent('post', '/document-folders')).toEqual({
      name: '2026',
      parent_id: 'contracts',
      confidentiality: 'internal',
    });
  });

  it('say why a folder in use can’t be deleted', async () => {
    jest.spyOn(Alert, 'alert').mockImplementation((_title, _message, buttons?: AlertButton[]) => {
      buttons?.find((button) => button.text === 'Delete')?.onPress?.();
    });
    const inUse = { status: 409, data: envelope('record_in_use', 'The folder isn’t empty.') };
    answerApi(formsApi({ 'delete /document-folders/contracts': inUse }, MANAGES));
    await startApp('/documents/folders/contracts/edit');
    await fireEvent.press(await screen.findByRole('button', { name: 'Delete' }));
    expect(await screen.findByText('The folder isn’t empty.')).toBeOnTheScreen();
  });
});

describe('how documents are kept', () => {
  it('opens from the settings for whoever manages it', async () => {
    answerApi(formsApi({}, MANAGES));
    await startApp('/admin/settings');
    await fireEvent.press(await screen.findByRole('button', { name: 'Retention policies' }));
    const row = { name: 'One year (synthetic), YEAR · 365 days · Ask the owner' };
    expect(await screen.findByRole('button', row)).toBeOnTheScreen();
  });

  it('adds a policy, and never sends a made-up period', async () => {
    answerApi(formsApi({ 'post /retention-policies': created(POLICY) }, MANAGES));
    await startApp('/admin/settings/retention-policies/new');
    await fireEvent.changeText(await screen.findByLabelText('Code, required'), 'TEN');
    await fireEvent.changeText(screen.getByLabelText('Name in English'), 'Ten years');
    await save();
    expect(await screen.findByText('Enter a whole number from 1 to 36525.')).toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('Keep for (days), required'), '٣٦٥٠');
    await fireEvent.press(screen.getByRole('radio', { name: 'Archive it' }));
    await save();
    await waitFor(() => expect(requestsTo('post', '/retention-policies')).toHaveLength(1));
    expect(sent('post', '/retention-policies')).toEqual({
      code: 'TEN',
      name_en: 'Ten years',
      name_ar: null,
      retain_days: 3650,
      action: 'archive',
    });
  });

  it('switches a category off without touching its code', async () => {
    answerApi(formsApi({ 'patch /document-categories/cat-1': ok(CATEGORY) }, MANAGES));
    await startApp('/admin/settings/document-categories/cat-1');
    const policy = { name: 'Retention policy: One year (synthetic)' };
    expect(await screen.findByRole('button', policy)).toBeOnTheScreen();
    await fireEvent(screen.getByRole('switch', { name: 'Active' }), 'valueChange', false);
    await save();
    const url = '/document-categories/cat-1';
    await waitFor(() => expect(requestsTo('patch', url)).toHaveLength(1));
    expect(sent('patch', url)).toEqual({
      name_en: 'Manuals',
      name_ar: null,
      active: false,
      retention_policy_id: 'policy-1',
      version: 2,
    });
  });
});
