import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { syntheticUser } from '@tests/utils/bootstrap';
import { confirmWith } from '@tests/utils/confirm';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { employeesBootstrap } from './employeeFixtures';
import { CONTACT, created, DETAILS, ok, OWN_PROFILE } from './profileFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
afterEach(() => jest.restoreAllMocks());
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const URL = '/profile/employment';
const API = '/me/employee-profile';
const sent = (method: string, url: string) =>
  JSON.parse(String(requestsTo(method, url)[0]?.data)) as unknown;
const save = () => fireEvent.press(screen.getByRole('button', { name: 'Save' }));
const type = async (label: string, text: string) =>
  fireEvent.changeText(await screen.findByLabelText(label), text);

/** Somebody with no grant at all: their own record needs none. */
function ownApi(routes: Record<string, MockAnswer | MockHandler> = {}) {
  return apiRoutes(
    { [`get ${API}`]: ok(OWN_PROFILE), ...routes },
    { '/me/bootstrap': employeesBootstrap({}) },
  );
}

describe('one’s own employee record', () => {
  it('opens from the profile, with every part and only its own to change', async () => {
    answerApi(ownApi());
    const router = await startApp('/profile');
    await fireEvent.press(await screen.findByRole('button', { name: /^My employee record/ }));
    await waitFor(() => expect(router.getPathname()).toBe(URL));
    expect(await screen.findByText('Hana Adel (synthetic)')).toBeOnTheScreen();
    expect(screen.getByText('Placement')).toBeOnTheScreen();
    expect(screen.getByText('To correct anything else, ask HR.')).toBeOnTheScreen();
    // HR's actions are HR's.
    expect(screen.queryByRole('button', { name: 'Suspend' })).not.toBeOnTheScreen();

    await fireEvent.press(screen.getByRole('tab', { name: 'Contracts' }));
    expect(screen.getByText(/C-2025-7/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^(Add|Edit)/ })).not.toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('tab', { name: 'Career' }));
    expect(screen.getByText('BSc Electrical Engineering')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^(Add|Edit)/ })).not.toBeOnTheScreen();

    await fireEvent.press(screen.getByRole('tab', { name: 'Personal' }));
    expect(screen.getByText('First Bank (synthetic)')).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Edit contact details' })).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Add an emergency contact' })).toBeOnTheScreen();
    // Where the pay goes is HR's to change, and the numbers stay back here too.
    for (const name of [/bank account/, /^Show/]) {
      expect(screen.queryByRole('button', { name })).not.toBeOnTheScreen();
    }
    expect(requestsTo('get', API)).toHaveLength(1);
  });

  it('opens where a reminder points', async () => {
    answerApi(ownApi());
    await startApp(`${URL}?tab=career`);
    expect(await screen.findByLabelText('Status: Expired')).toBeOnTheScreen();
    expect(screen.getByRole('tab', { name: 'Career', selected: true })).toBeOnTheScreen();
  });

  it('says so when the account is no employee’s, and tells it from a failure', async () => {
    answerApi(ownApi({ [`get ${API}`]: { status: 404, data: envelope('not_found') } }));
    await startApp(URL);
    expect(await screen.findByText('No employee record')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Try again' })).not.toBeOnTheScreen();
  });

  it('says when it couldn’t be read', async () => {
    answerApi(ownApi({ [`get ${API}`]: { status: 403, data: envelope('permission_denied') } }));
    await startApp(URL);
    expect(await screen.findByRole('button', { name: 'Try again' })).toBeOnTheScreen();
    expect(screen.queryByText('No employee record')).not.toBeOnTheScreen();
  });

  it.each([
    ['the module is off', { modules: [] }],
    ['the account is a customer’s', { user: syntheticUser({ user_type: 'customer' }) }],
  ])('isn’t offered when %s', async (_why, changes) => {
    const bootstrap = employeesBootstrap({});
    const data = { ...(bootstrap.data as object), ...changes };
    answerApi(apiRoutes({}, { '/me/bootstrap': { status: 200, data } }));
    await startApp('/profile');
    expect(await screen.findByRole('header', { name: 'Test User (synthetic)' })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^My employee record/ })).not.toBeOnTheScreen();
  });

  it('is closed while the module is off', async () => {
    const data = { ...(employeesBootstrap({}).data as object), modules: [] };
    answerApi(apiRoutes({}, { '/me/bootstrap': { status: 200, data } }));
    await startApp(URL);
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', API)).toEqual([]);
  });
});

describe('what people keep up to date themselves', () => {
  it('is how to reach them, with the details’ version', async () => {
    const url = `${API}/contact-details`;
    answerApi(ownApi({ [`patch ${url}`]: ok(DETAILS) }));
    const router = await startApp(`${URL}?tab=personal`);
    await fireEvent.press(await screen.findByRole('button', { name: 'Edit contact details' }));
    await type('Personal phone', '+20 100 000 0009');
    // The rest of the details is HR's to change.
    expect(screen.queryByLabelText('National ID')).not.toBeOnTheScreen();
    await save();
    await waitFor(() => expect(router.getPathname()).toBe(URL));
    expect(sent('patch', url)).toEqual({
      version: 4,
      personal_email: 'hana.private@example.test',
      personal_phone: '+20 100 000 0009',
      home_address: null,
    });
    await waitFor(() => expect(requestsTo('get', API).length).toBeGreaterThan(1));
  });

  it('is who to call in an emergency: added', async () => {
    const url = `${API}/emergency-contacts`;
    answerApi(ownApi({ [`post ${url}`]: created(CONTACT) }));
    const router = await startApp(`${URL}/emergency-contacts/new`);
    await type('Name, required', 'Mona (synthetic)');
    await fireEvent.press(
      screen.getByRole('button', { name: 'Relationship, required: Not chosen' }),
    );
    await fireEvent.press(await screen.findByRole('button', { name: 'Friend' }));
    await type('Phone, required', '+20 100 000 0003');
    await save();
    await waitFor(() => expect(router.getPathname()).toBe(URL));
    expect(await screen.findByRole('tab', { name: 'Personal', selected: true })).toBeOnTheScreen();
    expect(sent('post', url)).toEqual({
      name: 'Mona (synthetic)',
      relationship: 'friend',
      phone: '+20 100 000 0003',
      other_phone: null,
    });
  });

  it('is who to call in an emergency: changed or removed', async () => {
    const url = `${API}/emergency-contacts/contact-1`;
    answerApi(ownApi({ [`patch ${url}`]: ok(CONTACT), [`delete ${url}`]: { status: 204 } }));
    const router = await startApp(`${URL}?tab=personal`);
    const open = async () =>
      fireEvent.press(await screen.findByRole('button', { name: /^Adel \(synthetic\)/ }));
    await open();
    await type('Another phone', '+20 100 000 0004');
    await save();
    await waitFor(() => expect(router.getPathname()).toBe(URL));
    expect(sent('patch', url)).toMatchObject({ version: 3, other_phone: '+20 100 000 0004' });

    await open();
    confirmWith('Delete');
    await fireEvent.press(await screen.findByRole('button', { name: 'Delete' }));
    await waitFor(() => expect(requestsTo('delete', url)).toHaveLength(1));
    await waitFor(() => expect(router.getPathname()).toBe(URL));
  });
});
