import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { previewed } from '@tests/utils/fakeFileSystem';
import { syntheticFile } from '@tests/utils/files';
import { screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { answerSales, press, sent } from './salesApp';
import { line, NOW, ok, quotation, revision, section, summary } from './salesFixtures';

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
const SECOND = quotation({ revision_no: 2 }, { revision_no: 2 });
const FIRST = revision({ status: 'superseded', approved_at: '2026-12-16T10:00:00Z' });
// The second: one line dearer, one added, and the payment terms changed.
const LATER = revision({
  revision_no: 2,
  payment_terms: 'Synthetic: 40% advance',
  sections: [
    section({
      lines: [
        line({ unit_price: '2600.0000', amount: '10400.00' }),
        line({ id: 'ln-2', position: 2, description: 'Pressure gauge', amount: '900.00' }),
      ],
    }),
  ],
});

const routes = {
  [`get ${ONE}`]: ok(SECOND),
  [`get ${ONE}/revisions`]: ok({
    items: [summary({ revision_no: 2 }), summary({ status: 'superseded' })],
  }),
  [`get ${ONE}/revisions/1`]: ok(FIRST),
  [`get ${ONE}/revisions/2`]: ok(LATER),
};

it('the revisions are listed, newest first, and one opens', async () => {
  answerSales(routes);
  const router = await startApp('/sales/q-1');
  await press('Revisions');
  expect(await screen.findByText('Revision 2')).toBeOnTheScreen();
  await press(/^Revision 1/);
  await waitFor(() => expect(router.getPathname()).toBe('/sales/q-1/revisions/1'));
});

it('an earlier one is compared with the latest, each difference marked', async () => {
  answerSales(routes);
  const router = await startApp('/sales/q-1/revisions/1');
  expect(await screen.findByText(/Field instruments/)).toBeOnTheScreen();
  await press('Compare with Revision 2');
  await waitFor(() => expect(router.getPathname()).toBe('/sales/q-1/compare'));
  expect(router.getSearchParams()).toMatchObject({ from: '1', to: '2' });
  expect(await screen.findByText('Pressure gauge')).toBeOnTheScreen();
  expect(screen.getAllByText('Added').length).toBeGreaterThan(0);
  expect(screen.getAllByText('Changed').length).toBeGreaterThan(0);
  expect(screen.getByText('Synthetic: 40% advance')).toBeOnTheScreen();
});

it('an approved one opens as a kept PDF in the language chosen', async () => {
  const file = syntheticFile('quote-ar', { file_name: 'QUO-00001-r1-ar.pdf' });
  answerSales({
    ...routes,
    [`post ${ONE}/revisions/1/pdf`]: ok(file),
    'get /files/quote-ar/download-url': ok({ url: 'https://storage.example.test/q?signed=x' }),
  });
  await startApp('/sales/q-1/revisions/1');
  await press('Open the PDF');
  expect(await screen.findByText('In which language?')).toBeOnTheScreen();
  await press('العربية');
  await waitFor(() => expect(sent('post', `${ONE}/revisions/1/pdf`)).toEqual({ language: 'ar' }));
  await waitFor(() =>
    expect(previewed).toEqual(['file:///cache/opened-files/QUO-00001-r1-ar.pdf']),
  );
});

it('a draft opens as a PDF marked as one', async () => {
  answerSales();
  await startApp('/sales/q-1');
  await press('Open a draft PDF');
  expect(
    await screen.findByText(
      'Until it is approved, the PDF is a draft for checking, marked as one.',
    ),
  ).toBeOnTheScreen();
});
