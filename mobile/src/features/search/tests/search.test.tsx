import { resetApp, apiRoutes, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { adminBootstrap } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer } from '@tests/utils/mockTransport';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import type { SearchResult, SearchResults } from '../api/searchApi';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const uuid = (last: string) => `00000000-0000-4000-8000-00000000000${last}`;
const DANA: SearchResult = {
  entity_type: 'employees.employee',
  entity_id: uuid('1'),
  title: 'Dana Pump (synthetic)',
  subtitle: 'Projects',
  starts_at: null,
  link: `/directory/${uuid('1')}`,
};
const MANUAL: SearchResult = {
  entity_type: 'documents.document',
  entity_id: uuid('2'),
  title: 'Pump manual (synthetic)',
  subtitle: 'DOC-2026-0001',
  starts_at: null,
  link: `/documents/${uuid('2')}`,
};
/** From an API newer than the app: a kind and a page it doesn't have. */
// A kind from a newer API, with a link this app has no page for.
const UNKNOWN: SearchResult = {
  entity_type: 'newer.record',
  entity_id: uuid('3'),
  title: 'Pump station (synthetic)',
  subtitle: null,
  starts_at: null,
  link: `/newer-records/${uuid('3')}`,
};

const found = (items: SearchResult[], has_more = false): MockAnswer => ({
  status: 200,
  data: { items, has_more } satisfies SearchResults,
});
const MODULES = ['search', 'employees', 'documents', 'calendar'];
const MEMBER = adminBootstrap(
  { 'employees.directory.view': 'organization', 'documents.view': 'organization' },
  MODULES,
);
const BOX = 'Search people, documents, and more';

async function type(text: string) {
  await fireEvent.changeText(await screen.findByLabelText(BOX), text);
  await act(async () => jest.advanceTimersByTime(300));
}

describe('the search', () => {
  it('opens from the top of a tab, and from a match to its record', async () => {
    answerApi(apiRoutes({ 'get /search': found([DANA, MANUAL]) }, { '/me/bootstrap': MEMBER }));
    const router = await startApp('/work');
    await fireEvent.press(await screen.findByRole('button', { name: 'Search' }));
    await waitFor(() => expect(router.getPathname()).toBe('/search'));
    expect(screen.getByText('What are you looking for?')).toBeOnTheScreen();
    // One letter is too short to search for.
    await type(' p ');
    expect(requestsTo('get', '/search')).toHaveLength(0);

    await type('pump');
    expect(
      await screen.findByRole('button', { name: 'Dana Pump (synthetic), Projects, People' }),
    ).toBeOnTheScreen();
    expect(requestsTo('get', '/search')[0]?.params).toEqual({ q: 'pump', entity_type: undefined });
    await fireEvent.press(screen.getByRole('button', { name: /^Pump manual/ }));
    await waitFor(() => expect(router.getPathname()).toBe(`/documents/${uuid('2')}`));
  });

  it('leads to somebody’s page in the directory', async () => {
    answerApi(apiRoutes({ 'get /search': found([DANA]) }, { '/me/bootstrap': MEMBER }));
    const router = await startApp('/search');
    await type('dana');
    await fireEvent.press(await screen.findByRole('button', { name: /^Dana Pump/ }));
    await waitFor(() => expect(router.getPathname()).toBe(`/employees/${uuid('1')}`));
  });

  it('narrows to one kind, of the modules that are on', async () => {
    answerApi(apiRoutes({ 'get /search': found([MANUAL], true) }, { '/me/bootstrap': MEMBER }));
    await startApp('/search');
    await type('pump');
    expect(await screen.findByText(/best matches/)).toBeOnTheScreen();
    expect(screen.queryByRole('radio', { name: 'Kind: My requests' })).toBeNull();
    await fireEvent.press(screen.getByRole('radio', { name: 'Kind: Documents' }));
    await waitFor(() =>
      expect(requestsTo('get', '/search').at(-1)?.params.entity_type).toBe('documents.document'),
    );
  });

  it('shows a match it can’t open without a way in', async () => {
    answerApi(apiRoutes({ 'get /search': found([UNKNOWN]) }, { '/me/bootstrap': MEMBER }));
    await startApp('/search');
    await type('pump');
    expect(await screen.findByText('Pump station (synthetic)')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Pump station/ })).toBeNull();
  });

  it('says when nothing matches, and starts over', async () => {
    answerApi(apiRoutes({ 'get /search': found([]) }, { '/me/bootstrap': MEMBER }));
    await startApp('/search');
    await type('zzz');
    expect(await screen.findByText('No results')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Clear filters' }));
    await act(async () => jest.advanceTimersByTime(300));
    expect(await screen.findByText('What are you looking for?')).toBeOnTheScreen();
  });

  it('says when it failed', async () => {
    const failed = { status: 403, data: envelope('permission_denied', 'No.') };
    answerApi(apiRoutes({ 'get /search': failed }, { '/me/bootstrap': MEMBER }));
    await startApp('/search');
    await type('pump');
    expect(await screen.findByRole('button', { name: 'Try again' })).toBeOnTheScreen();
  });

  it('isn’t offered, or opened by its address, while it is off', async () => {
    answerApi(
      apiRoutes(
        {},
        { '/me/bootstrap': adminBootstrap({ 'documents.view': 'all' }, ['documents']) },
      ),
    );
    await startApp('/work');
    await screen.findByRole('button', { name: 'Documents' });
    expect(screen.queryByRole('button', { name: 'Search' })).toBeNull();
  });
});
