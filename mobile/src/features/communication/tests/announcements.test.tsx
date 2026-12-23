import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { pickDate } from '@tests/utils/datePicker';
import { syntheticFile } from '@tests/utils/files';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import {
  announcement,
  DEPARTMENT_WRITER,
  DRAFT,
  ENGINEERING,
  listed,
  NOW,
  person,
  READER,
  WRITER,
} from './announcementFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const ALL = '/announcements';
const MANAGED = '/announcements/managed';
const ONE = `${ALL}/a-1`;
const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const sent = (method: string, url: string) =>
  JSON.parse(String(requestsTo(method, url)[0]?.data)) as unknown;
const button = (name: string | RegExp) => screen.findByRole('button', { name });
const press = async (name: string | RegExp) => fireEvent.press(await button(name));
const write = async (label: string, text: string) =>
  fireEvent.changeText(await screen.findByLabelText(label), text);
const ACTIONS = ['Publish', 'Edit', 'Withdraw', 'Delete'];
const actions = () => ACTIONS.filter((name) => screen.queryByRole('button', { name }));

function newsApi(
  routes: Record<string, MockAnswer | MockHandler> = {},
  grants: Record<string, string> = READER,
) {
  return apiRoutes(
    {
      [`get ${ALL}`]: page([listed(announcement())]),
      [`get ${MANAGED}`]: page([
        listed(DRAFT),
        listed(announcement({ id: 'a-2', title_en: 'Old news', expires_on: '2026-12-15' })),
      ]),
      [`get ${ONE}`]: ok(announcement()),
      'get /departments': page([ENGINEERING]),
      ...routes,
    },
    { '/me/bootstrap': person(grants) },
  );
}

beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
  jest.useFakeTimers({ now: NOW });
});

afterEach(async () => {
  await settleApp();
  jest.restoreAllMocks();
});

describe('what people are told', () => {
  it('is a list that opens from Modules, and is searched on the server', async () => {
    answerApi(newsApi());
    const router = await startApp('/work');
    await press('Announcements');
    await waitFor(() => expect(router.getPathname()).toBe('/communication'));
    const name = 'Office closed on Sunday (synthetic), 14 Dec 2026 · The whole organization';
    expect(await button(name)).toBeOnTheScreen();
    // Whoever only reads has no other list, and nothing to write.
    expect(screen.queryByRole('tab')).toBeNull();
    expect(screen.queryByRole('button', { name: 'New announcement' })).toBeNull();
    expect(requestsTo('get', MANAGED)).toHaveLength(0);
    await fireEvent.changeText(screen.getByLabelText('Search by title'), 'closed');
    await waitFor(() =>
      expect(requestsTo('get', ALL).at(-1)?.params).toMatchObject({ q: 'closed' }),
    );
    await press(name);
    await waitFor(() => expect(router.getPathname()).toBe('/communication/a-1'));
  });

  it('is nothing yet', async () => {
    answerApi(newsApi({ [`get ${ALL}`]: page([]) }));
    await startApp('/communication');
    expect(await screen.findByText('No announcements')).toBeOnTheScreen();
  });

  it.each(['', '/a-1'])('is closed without the grant: /communication%s', async (path) => {
    answerApi(newsApi({}, {}));
    await startApp(`/communication${path}`);
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', ALL + path)).toHaveLength(0);
  });

  it('is read in one’s own language, with its files', async () => {
    const files = [syntheticFile('map')];
    answerApi(newsApi({ [`get ${ONE}`]: ok(announcement({ files, department: ENGINEERING })) }));
    await startApp('/communication/a-1');
    expect(await screen.findByText('The synthetic office is closed.')).toBeOnTheScreen();
    expect(screen.queryByText('المكتب التجريبي مغلق.')).toBeNull();
    expect(screen.getByText('Engineering')).toBeOnTheScreen();
    expect(screen.getByText('Dana (synthetic)')).toBeOnTheScreen();
    expect(screen.getByText('20 Dec 2026')).toBeOnTheScreen();
    expect(await button(/map\.pdf/)).toBeOnTheScreen();
    expect(screen.queryByLabelText(/^Status/)).toBeNull();
    expect(actions()).toEqual([]);
  });

  it('is read in the other language when that is all there is', async () => {
    const arabic = announcement({ title_en: null, body_en: null });
    answerApi(newsApi({ [`get ${ONE}`]: ok(arabic) }));
    await startApp('/communication/a-1');
    expect(await screen.findByText('المكتب التجريبي مغلق.')).toBeOnTheScreen();
  });

  it('may be gone', async () => {
    answerApi(newsApi({ [`get ${ONE}`]: { status: 404, data: envelope('not_found') } }));
    await startApp('/communication/a-1');
    expect(await screen.findByText('Not found')).toBeOnTheScreen();
  });
});

describe('whoever writes them', () => {
  it('finds their own with where each stands', async () => {
    answerApi(newsApi({}, WRITER));
    await startApp('/communication');
    await button(/^Office closed/);
    await fireEvent.press(screen.getByRole('tab', { name: 'Written' }));
    expect(
      await button(
        'Office closed on Sunday (synthetic), Not published yet · The whole organization, Draft',
      ),
    ).toBeOnTheScreen();
    expect(await button(/^Old news.*Ended$/)).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('radio', { name: 'Status: Draft' }));
    await waitFor(() =>
      expect(requestsTo('get', MANAGED).at(-1)?.params).toMatchObject({ status: 'draft' }),
    );
    await fireEvent.press(screen.getByRole('tab', { name: 'For me' }));
    // What people are told has no status to choose by.
    await waitFor(() => expect(screen.queryByRole('radio')).toBeNull());
  });

  it('see that a status leaves nothing, and take it back', async () => {
    const none = (config: { params?: unknown }) =>
      (config.params as { status?: string }).status ? page([]) : page([listed(DRAFT)]);
    answerApi(newsApi({ [`get ${ALL}`]: page([]), [`get ${MANAGED}`]: none }, WRITER));
    await startApp('/communication');
    expect(await screen.findByText('No announcements')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('tab', { name: 'Written' }));
    await fireEvent.press(await screen.findByRole('radio', { name: 'Status: Withdrawn' }));
    expect(await screen.findByText('No results')).toBeOnTheScreen();
    // The status is of the other list only.
    await fireEvent.press(screen.getByRole('tab', { name: 'For me' }));
    expect(await screen.findByText('No announcements')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('tab', { name: 'Written' }));
    await press('Clear filters');
    expect(await button(/^Office closed.*Draft$/)).toBeOnTheScreen();
    expect(screen.getByRole('radio', { name: 'Status: All' })).toBeChecked();
  });

  it.each([
    ['draft' as const, ['Publish', 'Edit', 'Delete']],
    ['published' as const, ['Edit', 'Withdraw']],
    ['withdrawn' as const, []],
  ])('may still do something with a %s one: %j', async (status, offered) => {
    const item = announcement({ status, can_manage: true });
    answerApi(newsApi({ [`get ${ONE}`]: ok(item) }, WRITER));
    await startApp('/communication/a-1');
    // Both languages, to read before it is published.
    expect(await screen.findByText('The synthetic office is closed.')).toBeOnTheScreen();
    expect(screen.getByText('المكتب التجريبي مغلق.')).toBeOnTheScreen();
    expect(screen.getByLabelText(/^Status/)).toBeOnTheScreen();
    expect(actions().sort()).toEqual([...offered].sort());
    const draft = 'Nobody else sees it yet. Publish it to tell its audience.';
    expect(screen.queryByText(draft) !== null).toBe(status === 'draft');
  });

  it('publish one after a confirmation that says whom it is for', async () => {
    const alert = confirmWith('Publish');
    const publish = `${ONE}/actions/publish`;
    const item = { ...DRAFT, department: ENGINEERING };
    answerApi(
      newsApi({ [`get ${ONE}`]: ok(item), [`post ${publish}`]: ok(announcement()) }, WRITER),
    );
    await startApp('/communication/a-1');
    await press('Publish');
    expect(await screen.findByText('Published.')).toBeOnTheScreen();
    expect(alert.mock.calls[0]?.[1]).toMatch(/^It is for: Engineering\./);
    expect(sent('post', publish)).toEqual({ version: 2 });
    await waitFor(() => expect(requestsTo('get', ONE).length).toBeGreaterThan(1));
  });

  it('withdraw one for good', async () => {
    confirmWith('Withdraw');
    const withdraw = `${ONE}/actions/withdraw`;
    const mine = announcement({ can_manage: true });
    answerApi(
      newsApi({ [`get ${ONE}`]: ok(mine), [`post ${withdraw}`]: ok(announcement()) }, WRITER),
    );
    await startApp('/communication/a-1');
    await press('Withdraw');
    expect(await screen.findByText('Withdrawn.')).toBeOnTheScreen();
    expect(sent('post', withdraw)).toEqual({ version: 2 });
  });

  it('delete a draft, and are back at the list', async () => {
    confirmWith('Delete');
    answerApi(newsApi({ [`get ${ONE}`]: ok(DRAFT), [`delete ${ONE}`]: { status: 204 } }, WRITER));
    const router = await startApp('/communication/a-1');
    await press('Delete');
    await waitFor(() => expect(router.getPathname()).toBe('/communication'));
    expect(requestsTo('delete', ONE)).toHaveLength(1);
  });

  it('hear why one can’t be published', async () => {
    confirmWith('Publish');
    const late = envelope('communication.expired', 'Its last day has passed.');
    const publish = `post ${ONE}/actions/publish`;
    answerApi(
      newsApi({ [`get ${ONE}`]: ok(DRAFT), [publish]: { status: 409, data: late } }, WRITER),
    );
    await startApp('/communication/a-1');
    await press('Publish');
    expect(await screen.findByText('Its last day has passed.')).toBeOnTheScreen();
  });
});

describe('writing one', () => {
  it('takes a title and a text, then opens the draft', async () => {
    answerApi(
      newsApi({ [`post ${ALL}`]: { status: 201, data: DRAFT }, [`get ${ONE}`]: ok(DRAFT) }, WRITER),
    );
    const router = await startApp('/communication');
    await press('New announcement');
    await waitFor(() => expect(router.getPathname()).toBe('/communication/new'));
    await press('Save');
    expect(await screen.findByText('Give a name in English, Arabic, or both.')).toBeOnTheScreen();
    await write('Title in English', 'Synthetic news');
    await press('Save');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    expect(requestsTo('post', ALL)).toHaveLength(0);
    await write('Text in English', 'Something happened.');
    await press('For: The whole organization');
    await press(/^Engineering/);
    await pickDate('Shown until: Not chosen', new Date(2026, 11, 24));
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe('/communication/a-1'));
    expect(sent('post', ALL)).toEqual({
      title_en: 'Synthetic news',
      body_en: 'Something happened.',
      title_ar: null,
      body_ar: null,
      department_id: 'd-eng',
      expires_on: '2026-12-24',
      file_ids: [],
    });
    expect(await button('Publish')).toBeOnTheScreen();
  });

  it('needs a department from whoever may only tell theirs', async () => {
    answerApi(newsApi({}, DEPARTMENT_WRITER));
    await startApp('/communication/new');
    expect(await screen.findByText('Your department or one under it.')).toBeOnTheScreen();
    await write('Title in English', 'Synthetic news');
    await write('Text in English', 'Something happened.');
    await press('Save');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    expect(requestsTo('post', ALL)).toHaveLength(0);
  });

  it('corrects a published one, but not whom it is for', async () => {
    const item = announcement({
      can_manage: true,
      department: ENGINEERING,
      files: [syntheticFile('map')],
    });
    answerApi(newsApi({ [`get ${ONE}`]: ok(item), [`patch ${ONE}`]: ok(item) }, WRITER));
    const router = await startApp('/communication/a-1');
    await press('Edit');
    await waitFor(() => expect(router.getPathname()).toBe('/communication/a-1/edit'));
    expect(await screen.findByLabelText('Title in Arabic')).toHaveDisplayValue(item.title_ar!);
    expect(await button('Remove map.pdf')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^For/ })).toBeNull();
    await write('Text in English', 'The synthetic office is open.');
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', ONE)).toHaveLength(1));
    expect(sent('patch', ONE)).toEqual({
      title_en: item.title_en,
      body_en: 'The synthetic office is open.',
      title_ar: item.title_ar,
      body_ar: item.body_ar,
      department_id: 'd-eng',
      expires_on: '2026-12-20',
      file_ids: ['map'],
      version: 2,
    });
  });

  it('a draft can still be given to others', async () => {
    const draft = { ...DRAFT, department: ENGINEERING };
    answerApi(newsApi({ [`get ${ONE}`]: ok(draft) }, WRITER));
    await startApp('/communication/a-1/edit');
    expect(await button('For: Engineering')).toBeOnTheScreen();
  });

  it('is closed to whoever only reads', async () => {
    answerApi(newsApi());
    await startApp('/communication/new');
    expect(await screen.findByText('No access')).toBeOnTheScreen();
  });

  it.each(['new', 'a-1/edit'])('shows what the API has against a file: %s', async (path) => {
    const detail = { field: 'file_ids.0', code: 'invalid', message: 'This file is gone.' };
    const refused = {
      status: 422,
      data: envelope('validation_error', 'Check the fields.', [detail]),
    };
    const routes = { [`get ${ONE}`]: ok(DRAFT), [`patch ${ONE}`]: refused };
    answerApi(newsApi({ [`post ${ALL}`]: refused, ...routes }, WRITER));
    await startApp(`/communication/${path}`);
    await write('Title in English', 'Synthetic news');
    await write('Text in English', 'Something happened.');
    await press('Save');
    expect(await screen.findByText('This file is gone.')).toBeOnTheScreen();
  });
});
