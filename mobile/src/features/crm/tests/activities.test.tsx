import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { page } from '@tests/utils/fixtures';
import { requestsTo } from '@tests/utils/mockApi';

import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { answerCrm, asked, button, choose, offered, press, sent, type } from './crmApp';
import { activity, added, ENGINEER, MANAGER, ME, NOW, ok, opportunity } from './crmFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
  jest.useFakeTimers({ now: NOW });
});
afterEach(settleApp);

const ALL = '/crm-activities';
const ONE = `${ALL}/v-1`;

describe('the list', () => {
  it('starts with what is due first, and shows what was done on its own tab', async () => {
    const late = activity({ id: 'v-2', subject: 'Visit', scheduled_at: '2026-12-16T08:00:00Z' });
    answerCrm({ [`get ${ALL}`]: page([late, activity()]) });
    const router = await startApp('/crm/activities');
    expect(await button(/^Visit.*Overdue/)).toBeOnTheScreen();
    expect(asked(ALL)).toMatchObject({ status: 'planned', sort: 'scheduled_at' });
    await fireEvent.press(screen.getByRole('radio', { name: /Meeting/ }));
    await waitFor(() => expect(asked(ALL)).toMatchObject({ kind: 'meeting' }));
    await fireEvent.press(screen.getByRole('tab', { name: 'Done' }));
    await waitFor(() =>
      expect(asked(ALL)).toMatchObject({ status: 'done', sort: '-scheduled_at' }),
    );
    await press(/^Call about the offer/);
    await waitFor(() => expect(router.getPathname()).toBe('/crm/activities/v-1'));
  });

  it('marks one as done from its row, where the user may', async () => {
    const other = activity({ id: 'v-2', subject: 'Not mine', can_change: false });
    answerCrm({
      [`get ${ALL}`]: page([activity(), other]),
      [`post ${ONE}/actions/complete`]: ok(activity({ status: 'done' })),
    });
    await startApp('/crm/activities');
    const row = await button(/^Call about the offer/);
    const swipe = { nativeEvent: { actionName: 'swipe' } };
    await fireEvent(row, 'accessibilityAction', swipe);
    expect(await screen.findByText('Marked as done')).toBeOnTheScreen();
    expect(sent('post', `${ONE}/actions/complete`)).toEqual({ version: 1 });
    expect(screen.getByRole('button', { name: /^Not mine/ })).not.toHaveProp(
      'accessibilityActions',
    );
  });
});

describe('one activity', () => {
  it('is completed with what came of it', async () => {
    answerCrm({ [`post ${ONE}/actions/complete`]: ok(activity({ status: 'done' })) });
    await startApp('/crm/activities/v-1');
    expect(await screen.findByText('Ask about the panels.')).toBeOnTheScreen();
    expect(screen.getByText('1 hour before')).toBeOnTheScreen();
    await press('Mark as done');
    await type('What came of it', 'They want a visit');
    const confirm = screen.getAllByRole('button', { name: 'Mark as done' }).at(-1);
    if (confirm) await fireEvent.press(confirm);
    await waitFor(() =>
      expect(sent('post', `${ONE}/actions/complete`)).toEqual({
        version: 1,
        result: 'They want a visit',
      }),
    );
  });

  it('that is done may be planned again, but a note never was', async () => {
    const done = activity({ status: 'done', result: 'Agreed', done_at: '2026-12-16T08:00:00Z' });
    answerCrm({ [`get ${ONE}`]: ok(done), [`post ${ONE}/actions/reopen`]: ok(activity()) });
    await startApp('/crm/activities/v-1');
    expect(await screen.findByText('Agreed')).toBeOnTheScreen();
    expect(offered('Mark as done')).toEqual([]);
    await press('It did not take place');
    await waitFor(() => expect(sent('post', `${ONE}/actions/reopen`)).toEqual({ version: 1 }));
    await settleApp();
    await saveSession(SAVED_SESSION);
    answerCrm({ [`get ${ONE}`]: ok({ ...done, kind: 'note' }) });
    await startApp('/crm/activities/v-1');
    expect(await button('Edit')).toBeOnTheScreen();
    expect(offered('It did not take place')).toEqual([]);
  });

  it('is only read where it is somebody else’s', async () => {
    answerCrm({ [`get ${ONE}`]: ok(activity({ can_change: false })) });
    await startApp('/crm/activities/v-1');
    expect(await screen.findByText('Ask about the panels.')).toBeOnTheScreen();
    expect(offered('Mark as done', 'Edit', 'Delete')).toEqual([]);
  });
});

describe('the form', () => {
  it('started from an opportunity, it is about it', async () => {
    answerCrm({ [`post ${ALL}`]: added(activity()) });
    await startApp('/crm/activities/new?opportunityId=o-1');
    expect(await screen.findByText(opportunity().title)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Customer/ })).toBeNull();
    await type(/^Subject/, 'Send the offer');
    await choose(/^Contact/, /^Mona/);
    await choose(/^Reminder/, '1 hour before');
    await press('Save');
    await waitFor(() => expect(requestsTo('post', ALL)).toHaveLength(1));
    const body = sent('post', ALL) as Record<string, unknown>;
    expect(body).toMatchObject({
      kind: 'call',
      subject: 'Send the offer',
      opportunity_id: 'o-1',
      contact_id: 'p-1',
      done: false,
      remind_minutes_before: 60,
    });
    expect(String(body.scheduled_at)).toMatch(/^2026-12-17T09:00/);
    expect(body).not.toHaveProperty('customer_id');
    expect(body).not.toHaveProperty('result');
  });

  it('started on its own, it names a customer', async () => {
    answerCrm({ [`post ${ALL}`]: added(activity()) });
    await startApp('/crm/activities/new');
    await type(/^Subject/, 'Met at the exhibition');
    await press('Save');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await choose(/^Customer/, /^Delta Water/);
    await fireEvent(
      screen.getByRole('switch', { name: 'It took place already' }),
      'valueChange',
      true,
    );
    expect(screen.queryByRole('button', { name: /^Reminder/ })).toBeNull();
    await type('What came of it', 'Asked for prices');
    await press('Save');
    await waitFor(() => expect(requestsTo('post', ALL)).toHaveLength(1));
    expect(sent('post', ALL)).toMatchObject({
      customer_id: 'c-1',
      done: true,
      result: 'Asked for prices',
      remind_minutes_before: null,
    });
  });

  it('a note is about what is known already', async () => {
    answerCrm({ [`post ${ALL}`]: added(activity()) });
    await startApp('/crm/activities/new?customerId=c-1');
    await choose(/^Kind/, 'Note');
    await waitFor(() =>
      expect(screen.queryByRole('switch', { name: 'It took place already' })).toBeNull(),
    );
    await type(/^Subject/, 'Moves in March');
    await press('Save');
    await waitFor(() => expect(requestsTo('post', ALL)).toHaveLength(1));
    expect(sent('post', ALL)).toMatchObject({ kind: 'note', done: true, customer_id: 'c-1' });
  });

  it('an edited one keeps what it is about', async () => {
    answerCrm({ [`patch ${ONE}`]: ok(activity({ subject: 'Second call' })) });
    await startApp('/crm/activities/v-1/edit');
    await type(/^Subject/, 'Second call');
    expect(screen.getByText(opportunity().title)).toBeOnTheScreen();
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', ONE)).toHaveLength(1));
    const body = sent('patch', ONE) as Record<string, unknown>;
    expect(body).toMatchObject({
      subject: 'Second call',
      scheduled_at: '2026-12-20T08:00:00.000Z',
      remind_minutes_before: 60,
      version: 1,
    });
    expect(body).not.toHaveProperty('done');
    expect(body).not.toHaveProperty('opportunity_id');
  });
});

describe('Home', () => {
  it('shows the open pipeline, and what the user planned', async () => {
    answerCrm();
    const router = await startApp('/home');
    const open = await button('Open opportunities');
    await waitFor(() => expect(open).toHaveAccessibilityValue({ text: /^1, EGP.*1,200,000/ }));
    expect(asked(ALL)).toMatchObject({ owner_user_id: ME.id, status: 'planned', limit: 3 });
    await press(/^Call about the offer/);
    await waitFor(() => expect(router.getPathname()).toBe('/crm/activities/v-1'));
  });

  it('says so when nothing is planned', async () => {
    answerCrm({ [`get ${ALL}`]: page([]) }, ENGINEER);
    await startApp('/home');
    expect(await screen.findByText('Nothing planned.')).toBeOnTheScreen();
  });

  it('asks for neither without the grants', async () => {
    answerCrm({}, { 'employees.directory.view': MANAGER['employees.directory.view'] });
    await startApp('/home');
    expect(await button('My profile')).toBeOnTheScreen();
    expect(requestsTo('get', ALL)).toHaveLength(0);
    expect(requestsTo('get', '/opportunities/summary')).toHaveLength(0);
  });
});
