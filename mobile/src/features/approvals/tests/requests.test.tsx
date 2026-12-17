import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { previewed } from '@tests/utils/fakeFileSystem';
import { syntheticFile } from '@tests/utils/files';
import { adminBootstrap, page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import type { RequestRead } from '../api/approvalsApi';
import {
  APPROVAL,
  CATALOG,
  DRAFT,
  EMPLOYEE,
  listed,
  syntheticRequest,
  TRIP_FORM,
} from './approvalFixtures';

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
const sent = (method: string, url: string) =>
  JSON.parse(String(requestsTo(method, url)[0]?.data)) as Record<string, unknown>;

function requestsApi(
  routes: Record<string, MockAnswer | MockHandler> = {},
  bootstrap: MockAnswer = EMPLOYEE,
) {
  return apiRoutes(
    {
      'get /generic-requests': page([listed(syntheticRequest()), listed(DRAFT)]),
      'get /generic-requests/req-1': ok(syntheticRequest()),
      'get /workflow-instances/inst-1': ok(APPROVAL),
      'get /approval-tasks/pending-count': ok({ pending: 0 }),
      'get /request-catalog': ok({ items: CATALOG }),
      'get /request-catalog/type-trip': ok(TRIP_FORM),
      ...routes,
    },
    { '/me/bootstrap': bootstrap },
  );
}

describe('my requests', () => {
  it('lists them with their number, amount, and status, narrowed by the API', async () => {
    answerApi(requestsApi());
    const router = await startApp('/requests');

    const row = 'Business trip, REQ-2026-0001, EGP 1,500.50, 14 Dec 2026, In review';
    expect(await screen.findByRole('button', { name: row })).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('radio', { name: 'Status: Draft' }));
    await waitFor(() =>
      expect(requestsTo('get', '/generic-requests').at(-1)?.params).toMatchObject({
        status: 'draft',
      }),
    );
    await fireEvent.press(await screen.findByRole('button', { name: row }));
    await waitFor(() => expect(router.getPathname()).toBe('/requests/req-1'));
  });

  it('has no tab while the organization doesn’t use approvals', async () => {
    answerApi(requestsApi({}, adminBootstrap({ 'approvals.requests.create': 'organization' })));
    await startApp('/home');
    expect(await screen.findByRole('button', { name: 'My profile' })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Requests/ })).toBeNull();
  });
});

describe('one request', () => {
  it('shows the values as a reader sees them, who decides, and what was said', async () => {
    answerApi(requestsApi());
    await startApp('/requests/req-1');

    expect(await screen.findByText('Aswan')).toBeOnTheScreen();
    expect(screen.getByText('Dana Adel (synthetic)')).toBeOnTheScreen();
    expect(screen.getByText('Site visit')).toBeOnTheScreen();
    expect(screen.getAllByText('EGP 1,500.50')).toHaveLength(2);
    // Hidden by its condition, so it isn't part of what was asked.
    expect(screen.queryByText('Why is it urgent?')).toBeNull();
    expect(await screen.findByText('Omar (synthetic)')).toBeOnTheScreen();
    expect(screen.getByText('Which site?')).toBeOnTheScreen();
    // In review it can't be changed, only withdrawn where the workflow allows it.
    expect(screen.queryByRole('button', { name: 'Edit' })).toBeNull();
    expect(screen.getByRole('button', { name: 'Withdraw' })).toBeOnTheScreen();
  });

  it('opens the files attached to it', async () => {
    const quotes = { key: 'quotes', type: 'file', label_en: 'Quotes', max_files: 3 };
    const form = { id: 'form-1', version_no: 1, sections: [{ key: 's', fields: [quotes] }] };
    const request = syntheticRequest({
      form: form as unknown as RequestRead['form'],
      values: { quotes: ['quote'] },
      files: [syntheticFile('quote'), syntheticFile('other')],
    });
    answerApi(
      requestsApi({
        'get /generic-requests/req-1': ok(request),
        'get /files/quote/download-url': ok({ url: 'https://storage.example.test/quote' }),
      }),
    );
    await startApp('/requests/req-1');
    await fireEvent.press(await screen.findByRole('button', { name: 'quote.pdf, 2.4 MB' }));
    await waitFor(() => expect(previewed).toEqual(['file:///cache/opened-files/quote.pdf']));
    expect(screen.queryByText('other.pdf')).toBeNull();
  });

  it('is withdrawn with a comment, at the version shown', async () => {
    const cancelled = syntheticRequest({ status: 'cancelled', version: 5 });
    answerApi(requestsApi({ 'post /generic-requests/req-1/actions/cancel': ok(cancelled) }));
    await startApp('/requests/req-1');
    await fireEvent.press(await screen.findByRole('button', { name: 'Withdraw' }));
    await fireEvent.changeText(screen.getByLabelText('Comment'), 'Not needed');
    await fireEvent.press(screen.getAllByRole('button', { name: 'Withdraw' }).at(-1)!);
    const url = '/generic-requests/req-1/actions/cancel';
    await waitFor(() => expect(requestsTo('post', url)).toHaveLength(1));
    expect(sent('post', url)).toEqual({ version: 4, comment: 'Not needed' });
    expect(requestsTo('post', url)[0]?.headers.get('Idempotency-Key')).toBeTruthy();
  });

  it('has no Withdraw when its workflow doesn’t allow it in review', async () => {
    const fixed = { ...APPROVAL, cancellable_in_review: false };
    answerApi(requestsApi({ 'get /workflow-instances/inst-1': ok(fixed) }));
    await startApp('/requests/req-1');
    expect(await screen.findByText('Which site?')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Withdraw' })).toBeNull();
  });

  it('is submitted again once returned and confirmed, but no longer deleted', async () => {
    const returned = syntheticRequest({ status: 'returned' });
    const url = '/generic-requests/req-1/actions/submit';
    answerApi(
      requestsApi({ 'get /generic-requests/req-1': ok(returned), [`post ${url}`]: ok(returned) }),
    );
    await startApp('/requests/req-1');
    const alert = confirmWith('Cancel');
    await fireEvent.press(await screen.findByRole('button', { name: 'Submit' }));
    expect(alert).toHaveBeenCalledTimes(1);
    expect(requestsTo('post', url)).toHaveLength(0);
    expect(screen.queryByRole('button', { name: 'Delete' })).toBeNull();

    alert.mockRestore();
    confirmWith('Submit');
    await fireEvent.press(screen.getByRole('button', { name: 'Submit' }));
    await waitFor(() => expect(requestsTo('post', url)).toHaveLength(1));
    expect(sent('post', url)).toEqual({ version: 4 });
  });

  it('deletes a draft once confirmed', async () => {
    confirmWith('Delete');
    answerApi(
      requestsApi({
        'get /generic-requests/req-1': ok(DRAFT),
        'delete /generic-requests/req-1': { status: 204 },
      }),
    );
    await startApp('/requests/req-1');
    expect(await screen.findByText('Given when you submit')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Delete' }));
    await waitFor(() => expect(requestsTo('delete', '/generic-requests/req-1')).toHaveLength(1));
  });
});

describe('a new request', () => {
  it('is chosen from the catalogue, searched by name', async () => {
    const review = { ...CATALOG[1], id: 'type-doc', name_en: 'Document review' };
    const items = [...CATALOG, { ...review, entity_type: 'documents.document' }];
    answerApi(requestsApi({ 'get /request-catalog': ok({ items }) }));
    const router = await startApp('/requests/new');
    expect(await screen.findByText('New badge')).toBeOnTheScreen();
    // A document is sent for approval from its own page.
    expect(screen.queryByText('Document review')).toBeNull();
    await fireEvent.changeText(screen.getByPlaceholderText('Search request types'), 'travel');
    await waitFor(() => expect(screen.queryByText('New badge')).toBeNull());
    await fireEvent.press(screen.getByRole('button', { name: /^Business trip/ }));
    await waitFor(() => expect(router.getPathname()).toBe('/requests/new/type-trip'));
  });

  it('is saved as a draft with fields still empty', async () => {
    answerApi(requestsApi({ 'post /generic-requests': { status: 201, data: DRAFT } }));
    const router = await startApp('/requests/new/type-trip');
    await fireEvent.press(await screen.findByRole('button', { name: 'Save draft' }));
    await waitFor(() => expect(router.getPathname()).toBe('/requests/req-1'));
    expect(sent('post', '/generic-requests')).toEqual({
      request_type_id: 'type-trip',
      values: { urgent: false },
    });
  });

  it('can’t be submitted until it is complete', async () => {
    answerApi(requestsApi());
    await startApp('/requests/new/type-trip');
    await fireEvent.press(await screen.findByRole('button', { name: 'Submit' }));
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    expect(requestsTo('post', '/generic-requests')).toHaveLength(0);
  });

  it('asks before it is left with entries, also after a submission that wasn’t complete', async () => {
    answerApi(requestsApi());
    const router = await startApp('/requests/new');
    await fireEvent.press(await screen.findByRole('button', { name: /^Business trip/ }));
    await fireEvent(await screen.findByRole('switch', { name: 'Urgent' }), 'valueChange', true);
    await fireEvent.press(screen.getByRole('button', { name: 'Submit' }));
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    const asked = confirmWith('Cancel');
    await fireEvent.press(screen.getByRole('button', { name: 'Go back' }));
    await waitFor(() => expect(asked.mock.lastCall?.[0]).toBe('Leave without saving?'));
    expect(router.getPathname()).toBe('/requests/new/type-trip');
  });

  it('keeps its draft when the submission fails, and changes that one the next time', async () => {
    const submit = '/generic-requests/req-1/actions/submit';
    let refused = false;
    answerApi(
      requestsApi({
        'post /generic-requests': { status: 201, data: DRAFT },
        'patch /generic-requests/req-1': ok({ ...DRAFT, version: 2 }),
        [`post ${submit}`]: () => {
          if (refused) return ok(syntheticRequest());
          refused = true;
          return { status: 409, data: envelope('request_type_unavailable', 'Not offered now.') };
        },
      }),
    );
    const router = await startApp('/requests/new/type-trip');
    await fireEvent.changeText(await screen.findByLabelText('Destination, required'), 'Aswan');
    await fireEvent.press(screen.getByRole('button', { name: 'Submit' }));
    expect(await screen.findByText('Not offered now.')).toBeOnTheScreen();

    await fireEvent.press(screen.getByRole('button', { name: 'Submit' }));
    await waitFor(() => expect(router.getPathname()).toBe('/requests/req-1'));
    expect(requestsTo('post', '/generic-requests')).toHaveLength(1);
    expect(sent('patch', '/generic-requests/req-1')).toMatchObject({ version: 1 });
    expect(JSON.parse(String(requestsTo('post', submit)[1]?.data))).toEqual({ version: 2 });
  });
});

describe('changing a request', () => {
  it('starts from its values, with names for the people in it', async () => {
    const returned = syntheticRequest({ status: 'returned' });
    answerApi(
      requestsApi({
        'get /generic-requests/req-1': ok(returned),
        'patch /generic-requests/req-1': ok({ ...returned, version: 5 }),
      }),
    );
    await startApp('/requests/req-1/edit');
    const destination = await screen.findByLabelText('Destination, required');
    expect(destination).toHaveProp('value', 'Aswan');
    expect(
      screen.getByRole('button', { name: 'Traveller: Dana Adel (synthetic)' }),
    ).toBeOnTheScreen();
    await fireEvent.changeText(destination, 'Luxor');
    await fireEvent.press(screen.getByRole('button', { name: 'Save draft' }));
    await waitFor(() => expect(requestsTo('patch', '/generic-requests/req-1')).toHaveLength(1));
    expect(sent('patch', '/generic-requests/req-1')).toMatchObject({
      version: 4,
      values: { destination: 'Luxor', traveller: 'emp-dana', reason: 'site' },
    });
  });

  it('is refused while it is in review', async () => {
    answerApi(requestsApi());
    await startApp('/requests/req-1/edit');
    expect(await screen.findByText("This request can't be changed now.")).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Submit' })).toBeNull();
  });
});
