import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { employee, HR, LETTER, LETTER_SERVICE, MANAGER_GRANTS } from './serviceFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const SERVICES = '/employee-services';
const ONE = `${SERVICES}/s-letter`;
const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const sent = (method: string, url: string) =>
  JSON.parse(String(requestsTo(method, url)[0]?.data)) as unknown;
const button = (name: string | RegExp) => screen.findByRole('button', { name });
const press = async (name: string | RegExp) => fireEvent.press(await button(name));
const choose = async (field: string | RegExp, option: string | RegExp) => {
  await press(field);
  await press(option);
};

function catalogueApi(
  routes: Record<string, MockAnswer | MockHandler> = {},
  grants: Record<string, string> = MANAGER_GRANTS,
) {
  const closed = {
    ...LETTER_SERVICE,
    id: 's-old',
    active: false,
    target_days: 0,
    request_type: { ...LETTER.request_type, name_en: 'Old service' },
  };
  return apiRoutes(
    {
      [`get ${SERVICES}`]: page([LETTER_SERVICE, closed]),
      [`get ${ONE}`]: ok(LETTER_SERVICE),
      'get /request-types': page([{ ...LETTER.request_type, id: 't-badge', name_en: 'Badge' }]),
      'get /departments': page([HR, { ...HR, id: 'd-it', code: 'IT', name_en: 'IT' }]),
      ...routes,
    },
    { '/me/bootstrap': employee(grants) },
  );
}

beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});
afterEach(settleApp);

it('lists the services with who does them, and how soon', async () => {
  answerApi(catalogueApi());
  const router = await startApp('/employee-services/catalogue');
  expect(
    await button('Old service, Letters and documents · Human resources · The same day, Inactive'),
  ).toBeOnTheScreen();
  await press('Employment letter, Letters and documents · Human resources · Within 2 days');
  await waitFor(() => expect(router.getPathname()).toBe('/employee-services/catalogue/s-letter'));
});

it('only shows them to whoever does not decide about them', async () => {
  answerApi(catalogueApi({}, { 'employee_services.view': 'department' }));
  await startApp('/employee-services/catalogue');
  expect(await screen.findByText('Old service')).toBeOnTheScreen();
  expect(screen.queryByRole('button', { name: /^Old service/ })).toBeNull();
  expect(screen.queryByRole('button', { name: 'New service' })).toBeNull();
});

it('is closed to whoever has no grant', async () => {
  answerApi(catalogueApi({}, {}));
  await startApp('/employee-services/catalogue');
  expect(await screen.findByText('No access')).toBeOnTheScreen();
  expect(requestsTo('get', SERVICES)).toHaveLength(0);
});

it('a new service is a request type that a department does', async () => {
  answerApi(catalogueApi({ [`post ${SERVICES}`]: { status: 201, data: LETTER_SERVICE } }));
  const router = await startApp('/employee-services/catalogue');
  await press('New service');
  await waitFor(() => expect(router.getPathname()).toBe('/employee-services/catalogue/new'));
  await press('Save');
  expect(await screen.findAllByText('Fill in this field.')).toHaveLength(3);
  // Whether it is offered is only asked of one that is there.
  expect(screen.queryByRole('switch')).toBeNull();

  await choose(/^Request type/, /^Badge/);
  expect(requestsTo('get', '/request-types')[0]?.params).toMatchObject({
    active: true,
    entity_type: 'approvals.generic_request',
  });
  await choose(/^Category/, 'IT support');
  await choose(/^Done by/, /^IT/);
  await fireEvent.changeText(screen.getByLabelText('Days to do it in'), '366');
  await press('Save');
  expect(await screen.findByText('Enter a whole number from 0 to 365.')).toBeOnTheScreen();
  expect(requestsTo('post', SERVICES)).toHaveLength(0);
  await fireEvent.changeText(screen.getByLabelText('Days to do it in'), '');
  await press('Save');
  await waitFor(() => expect(router.getPathname()).toBe('/employee-services/catalogue'));
  expect(sent('post', SERVICES)).toEqual({
    request_type_id: 't-badge',
    category: 'it_support',
    department_id: 'd-it',
    target_days: null,
  });
});

it('a service keeps its request type, and can be switched off', async () => {
  answerApi(catalogueApi({ [`patch ${ONE}`]: ok({ ...LETTER_SERVICE, active: false }) }));
  await startApp('/employee-services/catalogue/s-letter');
  expect(await screen.findByText('Employment letter')).toBeOnTheScreen();
  expect(screen.queryByRole('button', { name: /^Request type/ })).toBeNull();
  expect(await button(/^Done by.*Human resources/)).toBeOnTheScreen();
  expect(screen.getByLabelText('Days to do it in')).toHaveDisplayValue('2');
  await fireEvent(screen.getByRole('switch', { name: 'Offered' }), 'valueChange', false);
  await press('Save');
  await waitFor(() => expect(requestsTo('patch', ONE)).toHaveLength(1));
  expect(sent('patch', ONE)).toEqual({
    category: 'documents',
    department_id: 'd-hr',
    target_days: 2,
    active: false,
    version: 3,
  });
});

it('one that is switched off stays so when something else changes', async () => {
  const off = { ...LETTER_SERVICE, active: false };
  answerApi(catalogueApi({ [`get ${ONE}`]: ok(off), [`patch ${ONE}`]: ok(off) }));
  await startApp('/employee-services/catalogue/s-letter');
  await fireEvent.changeText(await screen.findByLabelText('Days to do it in'), '4');
  await press('Save');
  await waitFor(() => expect(requestsTo('patch', ONE)).toHaveLength(1));
  expect(sent('patch', ONE)).toMatchObject({ target_days: 4, active: false });
});

it('says what the API has against a new one', async () => {
  const detail = { field: 'request_type_id', code: 'taken', message: 'It is a service already.' };
  const taken = { status: 409, data: envelope('duplicate', 'Already used.', [detail]) };
  answerApi(catalogueApi({ [`post ${SERVICES}`]: taken }));
  await startApp('/employee-services/catalogue/new');
  await choose(/^Request type/, /^Badge/);
  await choose(/^Category/, 'Equipment');
  await choose(/^Done by/, /^Human resources/);
  await press('Save');
  expect(await screen.findByText('It is a service already.')).toBeOnTheScreen();
});
