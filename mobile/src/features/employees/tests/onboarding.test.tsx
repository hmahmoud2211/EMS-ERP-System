import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { pickDate } from '@tests/utils/datePicker';
import { page } from '@tests/utils/fixtures';
import { keyboardFocus, layOut, noLayout } from '@tests/utils/layout';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { router as navigation } from 'expo-router';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';
import { Alert } from 'react-native';

import { saveSession } from '@/storage/sessionStorage';

import { employeesBootstrap, structureSummary, syntheticEmployee } from './employeeFixtures';
import { created, CONTRACT, grants, HR_GRANTS, ok } from './profileFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
afterEach(() => jest.restoreAllMocks());
afterEach(noLayout);
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const URL = '/employees/onboarding';
const ONBOARD = '/employee-onboardings';
const LINA = syntheticEmployee('lina');
const active = <Item,>(item: Item) => ({ ...item, status: 'active' });
const press = (name: string) => fireEvent.press(screen.getByRole('button', { name }));
const type = (label: string, text: string) =>
  fireEvent.changeText(screen.getByLabelText(label), text);
const choose = async (field: string, option: string | RegExp) => {
  await press(field);
  await fireEvent.press(await screen.findByRole('button', { name: option }));
};
const step = (name: string) => screen.findByRole('progressbar', { name });
const sent = () => JSON.parse(String(requestsTo('post', ONBOARD)[0]?.data)) as unknown;

function onboardingApi(
  routes: Record<string, MockAnswer | MockHandler> = {},
  permissions: Record<string, string> = HR_GRANTS,
) {
  return apiRoutes(
    {
      'get /employees': page([]),
      'get /employees/lina': ok(LINA),
      'get /branches': page([active(structureSummary('cairo'))]),
      'get /departments': page([active(structureSummary('scada'))]),
      'get /employment-types': page([
        active({ ...CONTRACT.employment_type, requires_end_date: false }),
      ]),
      [`post ${ONBOARD}`]: created(LINA),
      ...routes,
    },
    { '/me/bootstrap': employeesBootstrap(permissions) },
  );
}

async function fillEmployee() {
  await type('Employee code, required', 'E-LINA');
  await type('Full name in English', 'Lina (synthetic)');
  await choose('Branch, required: Not chosen', /^Cairo/);
  await choose('Department, required: Not chosen', /^Scada/);
  await pickDate('Joined on, required: Not chosen', new Date(2027, 0, 3, 12));
}
/** The first two steps, filled in and passed. */
async function reachThird(steps = 4) {
  await step(`Step 1 of ${steps}: Employee`);
  await fillEmployee();
  await press('Next');
  await step(`Step 2 of ${steps}: Contract`);
  await choose('Employment type, required: Not chosen', /^Permanent/);
  await press(steps === 2 ? 'Create the employee' : 'Next');
}

const EMPLOYEE = {
  employee_code: 'E-LINA',
  full_name_en: 'Lina (synthetic)',
  full_name_ar: null,
  work_email: null,
  work_phone: null,
  branch_id: 'cairo',
  department_id: 'scada',
  team_id: null,
  job_position_id: null,
  manager_employee_id: null,
  user_id: null,
  is_department_head: false,
  is_team_lead: false,
  joined_on: '2027-01-03',
};
const FIRST_CONTRACT = {
  employment_type_id: 'type-1',
  reference: null,
  starts_on: null,
  ends_on: null,
  probation_ends_on: null,
  notice_days: null,
  remind_days_before: 30,
  file_ids: [],
};

describe('onboarding', () => {
  it('opens from the employees, and takes a step only once it is right', async () => {
    answerApi(onboardingApi());
    const router = await startApp('/employees');
    await fireEvent.press(await screen.findByRole('button', { name: 'New employee' }));
    await waitFor(() => expect(router.getPathname()).toBe(URL));
    await step('Step 1 of 4: Employee');
    await press('Next');
    expect(await screen.findAllByText('Fill in this field.')).toHaveLength(4);
    expect(screen.getByRole('progressbar', { name: 'Step 1 of 4: Employee' })).toBeOnTheScreen();

    await fillEmployee();
    const scrollTo = layOut({ top: 300 });
    const focus = keyboardFocus();
    await press('Next');
    await step('Step 2 of 4: Contract');
    // From its top, with nothing wrong on it to go to.
    expect(scrollTo.mock.calls).toEqual([[{ y: 0, animated: false }]]);
    expect(screen.queryByLabelText('Employee code, required')).not.toBeOnTheScreen();
    // A first contract can't have ended early.
    expect(screen.queryByRole('button', { name: /^Ended early on/ })).not.toBeOnTheScreen();
    expect(screen.getByText('Left empty, it starts on the day they join.')).toBeOnTheScreen();
    // Back, and everything entered is still there.
    await press('Back');
    await step('Step 1 of 4: Employee');
    expect(screen.getByLabelText('Employee code, required')).toHaveDisplayValue('E-LINA');
    await act(async () => jest.advanceTimersByTime(1));
    expect(focus).not.toHaveBeenCalled();
    expect(requestsTo('post', ONBOARD)).toEqual([]);
  });

  it('is the employee form for somebody who may not record contracts', async () => {
    answerApi(onboardingApi({}, grants('create')));
    const router = await startApp('/employees');
    await fireEvent.press(await screen.findByRole('button', { name: 'New employee' }));
    await waitFor(() => expect(router.getPathname()).toBe('/employees/new'));
  });

  it('sends everything at the end, as one, and opens the new employee', async () => {
    answerApi(onboardingApi());
    const router = await startApp(URL);
    await reachThird();
    await step('Step 3 of 4: Personal details');
    await type('National ID', '294 0412 0000');
    await choose('Gender: Not given', 'Female');
    await press('Next');
    await step('Step 4 of 4: Emergency contacts');
    await press('Add an emergency contact');
    await press('Add an emergency contact');
    expect(screen.getByText('Emergency contact 2')).toBeOnTheScreen();
    await fireEvent.press(screen.getAllByRole('button', { name: 'Remove this contact' }).at(-1)!);
    await type('Name, required', 'Mona (synthetic)');
    await choose('Relationship, required: Not chosen', 'Parent');
    await type('Phone, required', '+20 100 000 0003');
    expect(requestsTo('post', ONBOARD)).toEqual([]);
    const alert = jest.spyOn(Alert, 'alert');
    await press('Create the employee');

    await waitFor(() => expect(router.getPathname()).toBe('/employees/lina'));
    // Nothing is lost, so nothing is asked.
    expect(alert).not.toHaveBeenCalled();
    expect(await screen.findByText('Employee created')).toBeOnTheScreen();
    expect(sent()).toEqual({
      employee: EMPLOYEE,
      contract: FIRST_CONTRACT,
      personal_details: {
        personal_email: null,
        personal_phone: null,
        home_address: null,
        national_id: '29404120000',
        date_of_birth: null,
        gender: 'female',
        marital_status: null,
        nationality_code: null,
      },
      emergency_contacts: [
        {
          name: 'Mona (synthetic)',
          relationship: 'parent',
          phone: '+20 100 000 0003',
          other_phone: null,
        },
      ],
    });
    expect(requestsTo('post', ONBOARD)[0]?.headers['Idempotency-Key']).toBeTruthy();
  });

  it('is two steps without the grant to record restricted details', async () => {
    answerApi(onboardingApi({}, grants('create', 'contracts.view', 'contracts.manage')));
    const router = await startApp(URL);
    await reachThird(2);
    await waitFor(() => expect(router.getPathname()).toBe('/employees/lina'));
    expect(sent()).toEqual({ employee: EMPLOYEE, contract: FIRST_CONTRACT });
  });

  it.each([
    ['employees.create', grants('create')],
    ['employees.contracts.manage', grants('contracts.view', 'contracts.manage')],
  ])('needs both grants, not only %s', async (_only, permissions) => {
    answerApi(onboardingApi({}, permissions));
    await startApp(URL);
    expect(await screen.findByText('No access')).toBeOnTheScreen();
  });

  it('goes back to the first step the API finds wrong, with its words on the fields', async () => {
    const wrong = envelope('validation_error', 'Check the fields.', [
      { field: 'contract.ends_on', code: 'required', message: 'This type needs an end date.' },
      { field: 'emergency_contacts.0.phone', code: 'invalid', message: 'Not a phone number.' },
    ]);
    const taken = envelope('employees.code_taken', 'Another employee has this code.');
    const answers = [
      { status: 422, data: wrong },
      { status: 409, data: taken },
    ];
    answerApi(onboardingApi({ [`post ${ONBOARD}`]: () => answers.shift() ?? created(LINA) }));
    const router = await startApp(URL);
    await reachThird();
    await step('Step 3 of 4: Personal details');
    await press('Next');
    await step('Step 4 of 4: Emergency contacts');
    await press('Add an emergency contact');
    await type('Name, required', 'Mona (synthetic)');
    await choose('Relationship, required: Not chosen', 'Parent');
    await type('Phone, required', '+20 100 000 0003');
    const scrollTo = layOut({ top: 900, inContent: 1100 });
    await press('Create the employee');

    await step('Step 2 of 4: Contract');
    // To its top, as every new step, then to the field, clear of the header over the content.
    await waitFor(() => expect(scrollTo).toHaveBeenLastCalledWith({ y: 1024, animated: false }));
    expect(screen.getByText('This type needs an end date.')).toBeOnTheScreen();
    await pickDate('Ends on: Not chosen', new Date(2027, 11, 31, 12));
    await press('Next');
    await step('Step 3 of 4: Personal details');
    await press('Next');
    await step('Step 4 of 4: Emergency contacts');
    expect(screen.getByText('Not a phone number.')).toBeOnTheScreen();
    await press('Create the employee');
    // About no field: above the button, where the user is.
    expect(await screen.findByText('Another employee has this code.')).toBeOnTheScreen();
    await press('Create the employee');
    await waitFor(() => expect(router.getPathname()).toBe('/employees/lina'));
    expect(requestsTo('post', ONBOARD)).toHaveLength(3);
  });
});

it('takes up to five emergency contacts', async () => {
  answerApi(onboardingApi());
  await startApp(URL);
  await reachThird();
  await step('Step 3 of 4: Personal details');
  await press('Next');
  await step('Step 4 of 4: Emergency contacts');
  expect(screen.getByText(/up to 5 people/)).toBeOnTheScreen();
  for (let count = 0; count < 5; count += 1) await press('Add an emergency contact');
  expect(screen.getByText('Emergency contact 5')).toBeOnTheScreen();
  expect(screen.queryByRole('button', { name: 'Add an emergency contact' })).not.toBeOnTheScreen();
});

describe('leaving it', () => {
  const leave = () => act(async () => navigation.back());

  it('asks first once something was entered', async () => {
    answerApi(onboardingApi());
    const router = await startApp('/employees');
    await fireEvent.press(await screen.findByRole('button', { name: 'New employee' }));
    await step('Step 1 of 4: Employee');
    await type('Employee code, required', 'E-LINA');
    const alert = confirmWith('Cancel');
    await leave();
    expect(alert.mock.calls[0]?.slice(0, 2)).toEqual([
      'Leave without saving?',
      'What you entered here is lost.',
    ]);
    expect(router.getPathname()).toBe(URL);
    expect(screen.getByLabelText('Employee code, required')).toHaveDisplayValue('E-LINA');

    confirmWith('Leave');
    await leave();
    await waitFor(() => expect(router.getPathname()).toBe('/employees'));
    expect(requestsTo('post', ONBOARD)).toEqual([]);
  });

  it('asks nothing while it is empty', async () => {
    answerApi(onboardingApi());
    const router = await startApp('/employees');
    await fireEvent.press(await screen.findByRole('button', { name: 'New employee' }));
    await step('Step 1 of 4: Employee');
    const alert = jest.spyOn(Alert, 'alert');
    await leave();
    await waitFor(() => expect(router.getPathname()).toBe('/employees'));
    expect(alert).not.toHaveBeenCalled();
  });
});
