import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { requestsTo } from '@tests/utils/mockApi';
import { screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { answerSales, headerOf, press, sent, type } from './salesApp';
import { NOW, ok, quotation } from './salesFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
  jest.useFakeTimers({ now: NOW });
});
afterEach(async () => {
  await settleApp();
  jest.restoreAllMocks();
});

const ONE = '/quotations/q-1';
const APPROVED = quotation({ status: 'approved' }, { approved_at: '2026-12-17T10:00:00Z' });
const SENT = quotation({ status: 'sent' }, { sent_on: '2026-12-18' });

it('is sent today unless another day is given', async () => {
  answerSales({
    [`get ${ONE}`]: ok(APPROVED),
    [`post ${ONE}/actions/send`]: ok(SENT),
  });
  await startApp('/sales/q-1/customer?step=send');
  expect(await screen.findByText('QUO-00001 · Pumping station panels')).toBeOnTheScreen();
  await press('Record as sent');
  expect(await screen.findByText('Recorded as sent')).toBeOnTheScreen();
  expect(sent('post', `${ONE}/actions/send`)).toEqual({ version: 3, sent_on: '2026-12-19' });
});

it('is accepted with what the customer said, once only', async () => {
  answerSales({
    [`get ${ONE}`]: ok(SENT),
    [`post ${ONE}/actions/accept`]: ok(quotation({ status: 'accepted' })),
  });
  await startApp('/sales/q-1/customer?step=accept');
  await type(/^What the customer said/, 'Signed by the synthetic buyer');
  await press('Record as accepted');
  expect(await screen.findByText('Recorded as accepted')).toBeOnTheScreen();
  expect(sent('post', `${ONE}/actions/accept`)).toEqual({
    version: 3,
    answered_on: '2026-12-19',
    note: 'Signed by the synthetic buyer',
  });
  expect(headerOf('post', `${ONE}/actions/accept`, 'Idempotency-Key')).toBeTruthy();
});

it('is declined without a note', async () => {
  answerSales({
    [`get ${ONE}`]: ok(SENT),
    [`post ${ONE}/actions/decline`]: ok(quotation({ status: 'declined' })),
  });
  await startApp('/sales/q-1/customer?step=decline');
  await press('Record as declined');
  await waitFor(() => expect(requestsTo('post', `${ONE}/actions/decline`)).toHaveLength(1));
  expect(sent('post', `${ONE}/actions/decline`)).toMatchObject({ note: null });
});

it('offers no step that the quotation is past', async () => {
  answerSales({ [`get ${ONE}`]: ok(quotation({ status: 'accepted' })) });
  await startApp('/sales/q-1/customer?step=accept');
  expect(await screen.findByText('QUO-00001 · Pumping station panels')).toBeOnTheScreen();
  expect(screen.queryByRole('button', { name: 'Record as accepted' })).not.toBeOnTheScreen();
});
