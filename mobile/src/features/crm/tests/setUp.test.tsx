import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { page } from '@tests/utils/fixtures';
import { requestsTo } from '@tests/utils/mockApi';
import { envelope } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { answerCrm, button, offered, press, sent, type } from './crmApp';
import { added, ENGINEER, entry, NOW, ok, PRICE, STAGES, UTILITIES } from './crmFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
  jest.useFakeTimers({ now: NOW });
});
afterEach(settleApp);

const ALL = '/pipeline-stages';
const ORDER = `${ALL}/actions/reorder`;
const QUOTATION = 'g-quotation';

describe('the stages', () => {
  it('are in their order, with what each means', async () => {
    answerCrm();
    const router = await startApp('/crm/stages');
    expect(await button('Old stage, Likelihood: 20%, Inactive')).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Won, The customer agreed.' })).toBeOnTheScreen();
    await press('Quotation, Likelihood: 60%');
    await waitFor(() => expect(router.getPathname()).toBe(`/crm/stages/${QUOTATION}`));
  });

  it('are closed to whoever does not set them up', async () => {
    answerCrm({}, ENGINEER);
    await startApp('/crm/stages');
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', ALL)).toHaveLength(0);
  });

  it('a new one says what it means, and how likely it makes a sale', async () => {
    answerCrm({ [`post ${ALL}`]: added(STAGES[0]) });
    await startApp('/crm/stages/new');
    await type(/^Name in English/, 'Site visit');
    await press('Save');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await type(/^Likelihood/, '35');
    await press('Save');
    await waitFor(() => expect(requestsTo('post', ALL)).toHaveLength(1));
    expect(sent('post', ALL)).toEqual({
      name_en: 'Site visit',
      name_ar: null,
      outcome: 'open',
      probability: '35',
    });
  });

  it('one that is won is certain', async () => {
    answerCrm({ [`post ${ALL}`]: added(STAGES[3]) });
    await startApp('/crm/stages/new');
    await type(/^Name in English/, 'Signed');
    await fireEvent.press(screen.getByRole('radio', { name: /^Won/ }));
    expect(screen.queryByLabelText(/^Likelihood/)).toBeNull();
    await press('Save');
    await waitFor(() => expect(requestsTo('post', ALL)).toHaveLength(1));
    expect(sent('post', ALL)).toEqual({ name_en: 'Signed', name_ar: null, outcome: 'won' });
  });

  it('keeps what it means, and goes out of use', async () => {
    answerCrm({ [`patch ${ALL}/${QUOTATION}`]: ok(STAGES[2]) });
    await startApp(`/crm/stages/${QUOTATION}`);
    const used = await screen.findByRole('switch', { name: 'In use' });
    expect(screen.queryByRole('radio')).toBeNull();
    await fireEvent(used, 'valueChange', false);
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', `${ALL}/${QUOTATION}`)).toHaveLength(1));
    expect(sent('patch', `${ALL}/${QUOTATION}`)).toEqual({
      name_en: 'Quotation',
      name_ar: null,
      probability: '60',
      active: false,
      version: 1,
    });
  });

  it('changes places only with one that leads as far', async () => {
    answerCrm({ [`post ${ORDER}`]: ok({ items: STAGES }) });
    await startApp(`/crm/stages/${QUOTATION}`);
    await press('Move one place earlier');
    expect(await screen.findByText('The order has changed')).toBeOnTheScreen();
    expect(sent('post', ORDER)).toEqual({
      stage_ids: ['g-new-lead', QUOTATION, 'g-old-stage', 'g-won', 'g-lost'],
    });
    expect(offered('Move one place later')).toEqual([]);
  });
});

describe('the short lists', () => {
  it.each([
    ['segments', 'Customer segments', '/customer-segments', 'Utilities', 'New segment'],
    ['sources', 'Lead sources', '/lead-sources', 'Exhibition', 'New source'],
    ['reasons', 'Reasons for losing', '/lost-reasons', 'Price', 'New reason'],
  ])('%s are kept in the same two screens', async (list, title, url, name, create) => {
    answerCrm({ [`post ${url}`]: added(entry(PRICE)) });
    const router = await startApp(`/crm/lists/${list}`);
    expect(await screen.findByText(title)).toBeOnTheScreen();
    expect(await button(name)).toBeOnTheScreen();
    await press(create);
    await waitFor(() => expect(router.getPathname()).toBe(`/crm/lists/${list}/new`));
    await type(/^Name in Arabic/, 'جديد');
    await press('Save');
    await waitFor(() => expect(requestsTo('post', url)).toHaveLength(1));
    expect(sent('post', url)).toEqual({ name_en: null, name_ar: 'جديد' });
  });

  it('an entry goes out of use, and stays on what has it', async () => {
    const one = '/customer-segments/g-utilities';
    answerCrm({ [`get ${one}`]: ok(entry(UTILITIES)), [`patch ${one}`]: ok(entry(UTILITIES)) });
    await startApp('/crm/lists/segments');
    await press('Utilities');
    await fireEvent(await screen.findByRole('switch', { name: 'In use' }), 'valueChange', false);
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', one)).toHaveLength(1));
    expect(sent('patch', one)).toMatchObject({ active: false, version: 1 });
  });

  it('says what the API has against a name', async () => {
    const detail = { field: 'name_en', code: 'taken', message: 'There is one already.' };
    const taken = { status: 409, data: envelope('duplicate_record', 'Used.', [detail]) };
    answerCrm({ 'post /lost-reasons': taken, 'get /lost-reasons': page([]) });
    await startApp('/crm/lists/reasons');
    expect(await screen.findByText('No reasons yet')).toBeOnTheScreen();
    await press('New reason');
    await type(/^Name in English/, 'Price');
    await press('Save');
    expect(await screen.findByText('There is one already.')).toBeOnTheScreen();
  });
});
