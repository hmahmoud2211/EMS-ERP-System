import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';
import { AppState, type AppStateStatus } from 'react-native';

import { saveSession } from '@/storage/sessionStorage';

import { employeesBootstrap } from './employeeFixtures';
import { CONTRACT, grants, HR_GRANTS, ok, profileRoutes } from './profileFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
afterEach(() => jest.restoreAllMocks());
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const NATIONAL_ID = '29404120000000';
const NUMBER = 'EG380019000500000000263180002';
const tabs = () => screen.queryAllByRole('tab').map((tab) => tab.props.accessibilityLabel);
const openTab = async (name: string) => fireEvent.press(await screen.findByRole('tab', { name }));

function profileApi(
  permissions: Record<string, string> = HR_GRANTS,
  routes: Record<string, MockAnswer | MockHandler> = {},
) {
  return apiRoutes(
    { ...profileRoutes, ...routes },
    { '/me/bootstrap': employeesBootstrap(permissions) },
  );
}

describe('the parts of an employee’s page', () => {
  it('are tabs for HR, each loaded once it is opened', async () => {
    answerApi(profileApi());
    await startApp('/employees/hana');
    expect(await screen.findByText('Hana Adel (synthetic)')).toBeOnTheScreen();
    expect(tabs()).toEqual(['Record', 'Contracts', 'Personal', 'Career']);
    expect(screen.getByRole('tab', { name: 'Record', selected: true })).toBeOnTheScreen();
    for (const part of ['contracts', 'personal-details', 'bank-accounts', 'skills']) {
      expect(requestsTo('get', `/employees/hana/${part}`)).toEqual([]);
    }
    await openTab('Contracts');
    expect(await screen.findByText(/C-2025-7/)).toBeOnTheScreen();
    expect(requestsTo('get', '/employees/hana/contracts')).toHaveLength(1);
    // The record's own cards and actions stay on its tab.
    expect(screen.queryByText('Placement')).not.toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Suspend' })).not.toBeOnTheScreen();
  });

  it.each([
    [grants(), ['Record', 'Career']],
    [grants('contracts.view'), ['Record', 'Contracts', 'Career']],
    [grants('personal_details.view'), ['Record', 'Personal', 'Career']],
    [grants('bank_accounts.view'), ['Record', 'Personal', 'Career']],
    [{ 'employees.directory.view': 'organization' }, []],
  ])('are only those the grants open: %j', async (permissions, expected) => {
    answerApi(
      profileApi(permissions, {
        'get /employee-directory/hana': profileRoutes['get /employees/hana']!,
      }),
    );
    await startApp('/employees/hana');
    expect(await screen.findByText('Hana Adel (synthetic)')).toBeOnTheScreen();
    expect(tabs()).toEqual(expected);
  });

  it('open from a link', async () => {
    answerApi(profileApi());
    await startApp('/employees/hana?tab=career');
    expect(await screen.findByText('BSc Electrical Engineering')).toBeOnTheScreen();
  });

  it('fall back to the record when a link names one the reader may not see', async () => {
    answerApi(profileApi(grants()));
    await startApp('/employees/hana?tab=contracts');
    expect(await screen.findByRole('tab', { name: 'Record', selected: true })).toBeOnTheScreen();
    expect(requestsTo('get', '/employees/hana/contracts')).toEqual([]);
  });

  it('say what went wrong, and try again', async () => {
    let up = false;
    const contracts = () =>
      up ? ok({ items: [CONTRACT] }) : { status: 500, data: envelope('internal_error') };
    answerApi(profileApi(HR_GRANTS, { 'get /employees/hana/contracts': contracts }));
    await startApp('/employees/hana?tab=contracts');
    const retry = await screen.findByRole('button', { name: 'Try again' }, { timeout: 10_000 });
    up = true;
    await fireEvent.press(retry);
    expect(await screen.findByText(/C-2025-7/)).toBeOnTheScreen();
  }, 15_000);
});

describe('contracts', () => {
  it('say where each stands, with its papers, and open in their form', async () => {
    answerApi(profileApi());
    const router = await startApp('/employees/hana?tab=contracts');
    expect(await screen.findByLabelText('Status: Running')).toBeOnTheScreen();
    expect(screen.getByLabelText('Status: Ended')).toBeOnTheScreen();
    expect(screen.getByText('No end date')).toBeOnTheScreen();
    expect(screen.getByText('60')).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'contract-scan.pdf, 2.4 MB' })).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Edit contract: Permanent' }));
    await waitFor(() => expect(router.getPathname()).toBe('/employees/hana/contracts/contract-1'));
  });

  it('are only to read without the grant to manage them', async () => {
    const empty = { 'get /employees/hana/contracts': ok({ items: [] }) };
    answerApi(profileApi(grants('contracts.view'), empty));
    await startApp('/employees/hana?tab=contracts');
    expect(await screen.findByText('No contracts recorded')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Add a contract' })).not.toBeOnTheScreen();
  });
});

describe('personal details', () => {
  it('say that a national ID is recorded, never what it is', async () => {
    answerApi(profileApi(grants('personal_details.view')));
    await startApp('/employees/hana?tab=personal');
    expect(await screen.findByText('12 Apr 1994')).toBeOnTheScreen();
    expect(screen.getByText('Recorded')).toBeOnTheScreen();
    expect(screen.getByText('Female')).toBeOnTheScreen();
    expect(screen.getByText('Adel (synthetic)')).toBeOnTheScreen();
    // No grant to change them, to see the number, or to see where she is paid.
    for (const name of [
      'Edit personal details',
      'Show the national ID',
      'Add an emergency contact',
    ]) {
      expect(screen.queryByRole('button', { name })).not.toBeOnTheScreen();
    }
    expect(screen.queryByText('Bank accounts')).not.toBeOnTheScreen();
    expect(requestsTo('get', '/employees/hana/bank-accounts')).toEqual([]);
  });

  it('stay out of the way of somebody who may only see the bank accounts', async () => {
    answerApi(profileApi(grants('bank_accounts.view')));
    await startApp('/employees/hana?tab=personal');
    expect(await screen.findByText('First Bank (synthetic)')).toBeOnTheScreen();
    expect(screen.getByText('Ends in \u20660002\u2069')).toBeOnTheScreen();
    expect(screen.getAllByText('Primary')).toHaveLength(1);
    expect(screen.queryByText('Personal details')).not.toBeOnTheScreen();
    expect(requestsTo('get', '/employees/hana/personal-details')).toEqual([]);
    expect(screen.queryByRole('button', { name: 'Add a bank account' })).not.toBeOnTheScreen();
  });
});

describe('a number the profile keeps back', () => {
  const URL = '/employees/hana/national-id';
  const numbers = {
    [`get ${URL}`]: ok({ national_id: NATIONAL_ID }),
    'get /employees/hana/bank-accounts/bank-2/number': ok({ number: NUMBER }),
  };
  const show = async (name: string) => {
    const buttons = await screen.findAllByRole('button', { name });
    await fireEvent.press(buttons.at(-1)!);
  };

  it('is read only once asked for and confirmed', async () => {
    answerApi(profileApi(HR_GRANTS, numbers));
    await startApp('/employees/hana?tab=personal');
    const alert = confirmWith('Cancel');
    await show('Show the national ID');
    expect(alert.mock.calls[0]?.slice(0, 2)).toEqual([
      'Show it in full?',
      'Each time it is shown is recorded in the audit trail.',
    ]);
    await act(async () => {});
    expect(requestsTo('get', URL)).toEqual([]);

    confirmWith('Show');
    await show('Show the national ID');
    expect(await screen.findByText(NATIONAL_ID)).toBeOnTheScreen();
    expect(requestsTo('get', URL)).toHaveLength(1);
    await fireEvent.press(screen.getByRole('button', { name: 'Close' }));
    await waitFor(() => expect(screen.queryByText(NATIONAL_ID)).not.toBeOnTheScreen());
    // Asked for again, it is read again, and recorded again.
    await show('Show the national ID');
    expect(await screen.findByText(NATIONAL_ID)).toBeOnTheScreen();
    expect(requestsTo('get', URL)).toHaveLength(2);
  });

  it('is gone once the app leaves the foreground', async () => {
    const listeners: ((state: AppStateStatus) => void)[] = [];
    jest.spyOn(AppState, 'addEventListener').mockImplementation((_type, listener) => {
      listeners.push(listener as (state: AppStateStatus) => void);
      return { remove: () => undefined } as ReturnType<typeof AppState.addEventListener>;
    });
    answerApi(profileApi(HR_GRANTS, numbers));
    await startApp('/employees/hana?tab=personal');
    confirmWith('Show');
    await show('Show the account number');
    expect(await screen.findByText(NUMBER)).toBeOnTheScreen();
    expect(screen.getByRole('header', { name: 'Account number' })).toBeOnTheScreen();
    await act(async () => listeners.forEach((listener) => listener('inactive')));
    await waitFor(() => expect(screen.queryByText(NUMBER)).not.toBeOnTheScreen());
    await act(async () => listeners.forEach((listener) => listener('active')));
    expect(screen.queryByText(NUMBER)).not.toBeOnTheScreen();
    expect(requestsTo('get', '/employees/hana/bank-accounts/bank-2/number')).toHaveLength(1);
  });

  it('asks who is there when the API does, and says when it is refused', async () => {
    let confirmed = false;
    const refused = { status: 403, data: envelope('permission_denied', 'Not for you.') };
    answerApi(
      profileApi(HR_GRANTS, {
        [`get ${URL}`]: () =>
          confirmed ? refused : { status: 403, data: envelope('reauthentication_required') },
        'post /auth/reauthenticate': () => {
          confirmed = true;
          return ok({ valid_for: 300 });
        },
      }),
    );
    await startApp('/employees/hana?tab=personal');
    confirmWith('Show');
    await show('Show the national ID');
    await fireEvent.changeText(await screen.findByLabelText('Password'), 'amber-harbor-lantern');
    await fireEvent.press(screen.getByRole('button', { name: 'Confirm' }));
    expect(await screen.findByText('Not for you.')).toBeOnTheScreen();
    expect(screen.queryByRole('header', { name: 'National ID' })).not.toBeOnTheScreen();
  });
});

describe('what somebody brings to the job', () => {
  it('shows each kind, with what ran out, and the paper that was refused', async () => {
    answerApi(profileApi(grants()));
    await startApp('/employees/hana?tab=career');
    expect(await screen.findByText('BSc Electrical Engineering')).toBeOnTheScreen();
    expect(screen.getByText('2016')).toBeOnTheScreen();
    expect(screen.getByLabelText('Status: Expired')).toBeOnTheScreen();
    expect(
      screen.getByText("The virus check refused this file. It can't be opened."),
    ).toBeOnTheScreen();
    expect(screen.getByText('Junior engineer')).toBeOnTheScreen();
    expect(screen.getByText('Present')).toBeOnTheScreen();
    expect(screen.getByText('PLC programming')).toBeOnTheScreen();
    expect(screen.getByText('Skill · Advanced')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^(Add|Edit)/ })).not.toBeOnTheScreen();
  });

  it.each([
    ['Add a qualification', 'qualifications/new'],
    ['Edit qualification: BSc Electrical Engineering', 'qualifications/degree-1'],
    ['Add a certificate', 'certifications/new'],
    ['Edit certificate: Site safety (synthetic)', 'certifications/certificate-1'],
    ['Add experience', 'experiences/new'],
    ['Edit experience: Junior engineer', 'experiences/job-1'],
    ['Add a skill', 'skills/new'],
    ['PLC programming, Skill · Advanced', 'skills/has-skill-1'],
  ])('has a form behind “%s”, for whoever may change the record', async (name, form) => {
    answerApi(profileApi());
    const router = await startApp('/employees/hana?tab=career');
    await fireEvent.press(await screen.findByRole('button', { name }));
    await waitFor(() => expect(router.getPathname()).toBe(`/employees/hana/${form}`));
  });
});
