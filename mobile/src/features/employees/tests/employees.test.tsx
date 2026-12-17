import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';
import { Alert, type AlertButton } from 'react-native';

import { saveSession } from '@/storage/sessionStorage';

import { directoryEntry, employeesBootstrap, syntheticEmployee } from './employeeFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
afterEach(() => jest.restoreAllMocks());
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const HR = employeesBootstrap({
  'employees.directory.view': 'organization',
  'employees.view': 'organization',
  'employees.create': 'organization',
  'employees.update': 'organization',
});
const STAFF = employeesBootstrap({ 'employees.directory.view': 'organization' });
const HANA = syntheticEmployee('hana', {
  manager: {
    id: 'omar',
    employee_code: 'E-OMAR',
    full_name_en: 'Omar (synthetic)',
    full_name_ar: null,
  },
});
const OMAR = syntheticEmployee('omar');
const SAMI = syntheticEmployee('sami', { status: 'suspended' });
const sent = (url: string) => JSON.parse(String(requestsTo('post', url)[0]?.data)) as unknown;

function employeesApi(bootstrap = HR) {
  return apiRoutes(
    {
      'get /employees': page([HANA, SAMI]),
      'get /employees/hana': { status: 200, data: HANA },
      'get /employee-directory': page([directoryEntry(HANA)]),
      'get /employee-directory/hana': { status: 200, data: directoryEntry(HANA) },
      'get /employee-directory/hana/reporting-line': {
        status: 200,
        data: {
          employee: directoryEntry(HANA),
          managers: [directoryEntry(OMAR)],
          direct_reports: [],
        },
      },
      'post /employees/hana/actions/suspend': {
        status: 200,
        data: { ...HANA, status: 'suspended' },
      },
      'post /employees/hana/actions/end-employment': {
        status: 200,
        data: { ...HANA, status: 'left' },
      },
    },
    { '/me/bootstrap': bootstrap },
  );
}

describe('the employees list', () => {
  it('opens from Work, with codes and status for HR', async () => {
    answerApi(employeesApi());
    const router = await startApp('/work');
    await fireEvent.press(await screen.findByRole('button', { name: 'Employees' }));

    await waitFor(() => expect(router.getPathname()).toBe('/employees'));
    expect(await screen.findByText('E-HANA · Scada (synthetic) · Engineer')).toBeOnTheScreen();
    expect(
      screen.getByRole('button', {
        name: 'Sami (synthetic), E-SAMI · Scada (synthetic) · Engineer, Suspended',
      }),
    ).toBeOnTheScreen();
    expect(requestsTo('get', '/employees')[0]?.params).toEqual({
      limit: 30,
      sort: 'employee_code',
      include_total: true,
    });
    expect(screen.getByRole('button', { name: 'New employee' })).toBeOnTheScreen();
  });

  it('is the directory for everyone else, without codes or status', async () => {
    answerApi(employeesApi(STAFF));
    await startApp('/employees');

    expect(await screen.findByText('Scada (synthetic) · Engineer')).toBeOnTheScreen();
    expect(requestsTo('get', '/employees')).toEqual([]);
    expect(screen.queryByRole('button', { name: 'New employee' })).not.toBeOnTheScreen();
  });
});

describe('an employee', () => {
  it('shows the directory’s fields, and the reporting line, to everyone internal', async () => {
    answerApi(employeesApi(STAFF));
    const router = await startApp('/employees/hana');

    // Under the name, and in Contact.
    expect(await screen.findAllByText(/hana@example\.test/)).toHaveLength(2);
    expect(screen.queryByText('Employment')).not.toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Reporting line' }));
    await waitFor(() => expect(router.getPathname()).toBe('/employees/hana/reporting-line'));
    expect(await screen.findByText('Omar (synthetic)')).toBeOnTheScreen();
    expect(screen.getByText('No direct reports')).toBeOnTheScreen();
  });

  it('shows HR the whole record and suspends once confirmed', async () => {
    jest.spyOn(Alert, 'alert').mockImplementation((_title, _message, buttons) => {
      (buttons as AlertButton[] | undefined)?.[1]?.onPress?.();
    });
    answerApi(employeesApi());
    await startApp('/employees/hana');

    expect(await screen.findByText('1 Sept 2025')).toBeOnTheScreen();
    expect(screen.getByText('Omar (synthetic)')).toBeOnTheScreen();
    expect(screen.getByLabelText('Status: Active')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Reinstate' })).not.toBeOnTheScreen();
    // Deleting needs its own grant.
    expect(screen.queryByRole('button', { name: 'Delete' })).not.toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Suspend' }));

    expect(await screen.findByText('Employee suspended')).toBeOnTheScreen();
    expect(sent('/employees/hana/actions/suspend')).toEqual({ version: 6 });
  });

  it('stays active when the suspension is cancelled', async () => {
    jest.spyOn(Alert, 'alert').mockImplementation((_title, _message, buttons) => {
      (buttons as AlertButton[] | undefined)?.[0]?.onPress?.();
    });
    answerApi(employeesApi());
    await startApp('/employees/hana');
    await fireEvent.press(await screen.findByRole('button', { name: 'Suspend' }));

    await waitFor(() => expect(Alert.alert).toHaveBeenCalled());
    expect(requestsTo('post', '/employees/hana/actions/suspend')).toEqual([]);
  });

  it('ends an employment on the day picked', async () => {
    answerApi(employeesApi());
    await startApp('/employees/hana');
    await fireEvent.press(await screen.findByRole('button', { name: 'End employment' }));
    const end = () => screen.getAllByRole('button', { name: 'End employment' }).at(-1)!;
    await fireEvent.press(end());
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();

    await fireEvent.press(screen.getByRole('button', { name: 'Left on, required: Not chosen' }));
    await fireEvent(screen.getByTestId('date-field-picker'), 'change', {
      nativeEvent: { timestamp: new Date(2026, 5, 30, 12).getTime(), utcOffset: 0 },
    });
    await fireEvent.press(screen.getByRole('button', { name: 'Done' }));
    await fireEvent.press(end());

    expect(await screen.findByText('Employment ended')).toBeOnTheScreen();
    expect(sent('/employees/hana/actions/end-employment')).toEqual({
      version: 6,
      left_on: '2026-06-30',
    });
  });
});
