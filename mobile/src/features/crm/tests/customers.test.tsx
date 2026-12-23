import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';

import { confirmWith } from '@tests/utils/confirm';
import { requestsTo } from '@tests/utils/mockApi';
import { envelope } from '@tests/utils/mockTransport';
import { Linking } from 'react-native';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { answerCrm, asked, button, choose, offered, press, sent, type } from './crmApp';
import { added, contact, customer, ENGINEER, NOW, ok, rating } from './crmFixtures';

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

const ONE = '/customers/c-1';

describe('the list', () => {
  it('shows who they are, and narrows on the server', async () => {
    answerCrm();
    const router = await startApp('/crm/customers');
    expect(await button(/^Delta Water/)).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('radio', { name: /Mine/ }));
    await waitFor(() => expect(asked('/customers').owner_user_id).toBeTruthy());
    await fireEvent.press(screen.getByRole('radio', { name: /Companies/ }));
    await waitFor(() => expect(asked('/customers')).toMatchObject({ kind: 'company' }));
    expect(asked('/customers').owner_user_id).toBeUndefined();
    await press(/^Delta Water/);
    await waitFor(() => expect(router.getPathname()).toBe('/crm/customers/c-1'));
  });

  it('has no "Mine" for whoever sees only their own, and is closed without the grant', async () => {
    answerCrm({}, ENGINEER);
    await startApp('/crm/customers');
    expect(await button(/^Delta Water/)).toBeOnTheScreen();
    expect(screen.queryByRole('radio', { name: /Mine/ })).toBeNull();
    await settleApp();
    await saveSession(SAVED_SESSION);
    answerCrm({}, {});
    await startApp('/crm/customers');
    expect(await screen.findByText('No access')).toBeOnTheScreen();
  });
});

describe('one customer', () => {
  it('says how to reach it, and opens the phone for it', async () => {
    const open = jest.spyOn(Linking, 'openURL').mockResolvedValue();
    answerCrm();
    await startApp('/crm/customers/c-1');
    expect(await screen.findByText(/SYN-100-200/)).toBeOnTheScreen();
    expect(screen.getByText('4.5 of 5 on average')).toBeOnTheScreen();
    await press(/^Call.*\+20 2 0000 0000/);
    expect(open).toHaveBeenCalledWith('tel:+20200000000');
    await press(/^Open the website/);
    expect(open).toHaveBeenCalledWith('https://customer.example');
  });

  it('has its contacts, its business, and what was said, each in a tab', async () => {
    answerCrm({
      'get /customers/c-1/contacts': ok({
        items: [
          contact(),
          contact({ id: 'p-2', name: 'Adel (synthetic)', is_primary: false, active: false }),
        ],
      }),
    });
    const router = await startApp('/crm/customers/c-1');
    await fireEvent.press(await screen.findByRole('tab', { name: 'Contacts' }));
    expect(await button(/^Mona \(synthetic\).*Primary/)).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: /^Adel \(synthetic\).*Left/ })).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('tab', { name: 'Sales' }));
    expect(await button(/^SCADA for Tanta/)).toBeOnTheScreen();
    expect(asked('/opportunities')).toMatchObject({ customer_id: 'c-1' });
    expect(asked('/leads')).toMatchObject({ customer_id: 'c-1' });
    await fireEvent.press(screen.getByRole('tab', { name: 'Activity' }));
    await press(/^Call about the offer/);
    expect(asked('/crm-activities')).toMatchObject({ customer_id: 'c-1' });
    await waitFor(() => expect(router.getPathname()).toBe('/crm/activities/v-1'));
  });

  it('offers no changes of one that the user may only see', async () => {
    answerCrm({ [`get ${ONE}`]: ok(customer({ can_update: false })) });
    await startApp('/crm/customers/c-1');
    expect(await screen.findByText(/SYN-100-200/)).toBeOnTheScreen();
    expect(offered('Edit', 'Deactivate', 'Delete')).toEqual([]);
  });

  it('is put out of use once confirmed', async () => {
    answerCrm({ [`post ${ONE}/actions/deactivate`]: ok(customer({ status: 'inactive' })) });
    const alert = confirmWith('Deactivate');
    await startApp('/crm/customers/c-1');
    await press('Deactivate');
    await waitFor(() => expect(sent('post', `${ONE}/actions/deactivate`)).toEqual({ version: 3 }));
    expect(alert).toHaveBeenCalledWith(
      'Deactivate Delta Water?',
      expect.any(String),
      expect.anything(),
      expect.anything(),
    );
  });

  it('that the user may not see is not there', async () => {
    answerCrm({ [`get ${ONE}`]: { status: 404, data: envelope('not_found') } });
    await startApp('/crm/customers/c-1');
    expect(await screen.findByText('Not found')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Try again' })).toBeNull();
  });
});

describe('adding one', () => {
  it('needs a name, and starts in the hands of whoever adds it', async () => {
    answerCrm({ 'post /customers': added(customer()) });
    const router = await startApp('/crm/customers/new');
    await press('Save');
    expect(await screen.findByText('Give a name in English, Arabic, or both.')).toBeOnTheScreen();
    await type(/^Name in English/, 'Delta Water');
    await choose(/^Segment/, 'Utilities');
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe('/crm/customers/c-1'));
    const body = sent('post', '/customers') as Record<string, unknown>;
    expect(body).toMatchObject({
      kind: 'company',
      name_en: 'Delta Water',
      name_ar: null,
      segment_id: 'g-utilities',
      allow_same_name: false,
    });
    expect(body.owner_user_id).toBeUndefined();
  });

  it('asks before it keeps two of one name', async () => {
    const detail = {
      field: 'name_en',
      code: 'taken',
      message: 'Taken.',
      params: { number: 'CUS-00007' },
    };
    const taken = { status: 409, data: envelope('crm.customer_exists', 'It is there.', [detail]) };
    let tries = 0;
    answerCrm({ 'post /customers': () => (tries++ === 0 ? taken : added(customer())) });
    const alert = confirmWith('They are different');
    await startApp('/crm/customers/new');
    await type(/^Name in English/, 'Delta Water');
    await press('Save');
    await waitFor(() => expect(requestsTo('post', '/customers')).toHaveLength(2));
    expect(alert.mock.calls[0]?.[1]).toContain('CUS-00007');
    expect(sent('post', '/customers')).toMatchObject({ allow_same_name: true });
  });

  it('keeps what was entered, and changes only with its version', async () => {
    answerCrm({ [`patch ${ONE}`]: ok(customer({ city: 'Cairo' })) });
    await startApp('/crm/customers/c-1/edit');
    expect(await screen.findByLabelText(/^Name in English/)).toHaveDisplayValue('Delta Water');
    await type('City', 'Cairo');
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', ONE)).toHaveLength(1));
    expect(sent('patch', ONE)).toMatchObject({ city: 'Cairo', version: 3, name_ar: 'مياه الدلتا' });
  });
});

describe('who to talk to', () => {
  it('a new contact is added to the customer', async () => {
    answerCrm({ [`post ${ONE}/contacts`]: added(contact({ id: 'p-9' })) });
    await startApp('/crm/customers/c-1/contacts/new');
    await press('Save');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await type(/^Name/, 'Laila (synthetic)');
    await fireEvent(
      screen.getByRole('switch', { name: 'The first to talk to' }),
      'valueChange',
      true,
    );
    await press('Save');
    await waitFor(() => expect(requestsTo('post', `${ONE}/contacts`)).toHaveLength(1));
    expect(sent('post', `${ONE}/contacts`)).toMatchObject({
      name: 'Laila (synthetic)',
      is_primary: true,
    });
  });

  it('one who left stays in the records', async () => {
    answerCrm({ [`patch ${ONE}/contacts/p-1`]: ok(contact({ active: false })) });
    await startApp('/crm/customers/c-1/contacts/p-1');
    await fireEvent(
      await screen.findByRole('switch', { name: 'Still there' }),
      'valueChange',
      false,
    );
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', `${ONE}/contacts/p-1`)).toHaveLength(1));
    expect(sent('patch', `${ONE}/contacts/p-1`)).toMatchObject({ active: false, version: 2 });
  });
});

describe('how satisfied it is', () => {
  it('shows every answer, and who gave it', async () => {
    answerCrm();
    await startApp('/crm/customers/c-1/ratings');
    expect(await screen.findByText('4 of 5')).toBeOnTheScreen();
    expect(screen.getByText(/Quick to answer\./)).toBeOnTheScreen();
  });

  it('a new answer takes its score, and the day it was given', async () => {
    answerCrm({ [`post ${ONE}/ratings`]: added(rating()) });
    await startApp('/crm/customers/c-1/ratings/new');
    await press('Save');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('radio', { name: /Very satisfied/ }));
    await press('Save');
    await waitFor(() => expect(requestsTo('post', `${ONE}/ratings`)).toHaveLength(1));
    expect(sent('post', `${ONE}/ratings`)).toEqual({
      score: 5,
      rated_on: '2026-12-17',
      contact_id: null,
      comment: null,
    });
  });
});

describe('the hub', () => {
  it('leads to each part, and to the set-up', async () => {
    answerCrm();
    const router = await startApp('/crm');
    expect(await screen.findByText('Open opportunities')).toBeOnTheScreen();
    expect(await button('Pipeline stages')).toBeOnTheScreen();
    await press('Reasons for losing');
    await waitFor(() => expect(router.getPathname()).toBe('/crm/lists/reasons'));
  });

  it('has no set-up for whoever may not change it', async () => {
    answerCrm({}, ENGINEER);
    await startApp('/crm');
    expect(await button('Customers')).toBeOnTheScreen();
    expect(offered('Pipeline stages', 'Customer segments', 'Reasons for losing')).toEqual([]);
  });
});
