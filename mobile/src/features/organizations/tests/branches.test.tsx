import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { adminBootstrap, page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';
import { Alert, type AlertButton } from 'react-native';

import { saveSession } from '@/storage/sessionStorage';

import { departmentSummary, syntheticBranch } from './structureFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
afterEach(() => jest.restoreAllMocks());
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const VIEW = { 'organizations.view': 'organization' };
const MANAGER = adminBootstrap({
  ...VIEW,
  'organizations.branches.manage': 'organization',
  'organizations.positions.manage': 'organization',
});
const CAIRO = syntheticBranch('cairo', { city: 'Cairo', is_headquarters: true });
const ALEX = syntheticBranch('alex', { status: 'inactive' });
const ENGINEER = {
  id: 'engineer',
  code: 'ENG-1',
  status: 'active' as const,
  version: 1,
  created_at: '2026-01-01T12:00:00Z',
  updated_at: '2026-01-01T12:00:00Z',
  title_en: 'Site engineer (synthetic)',
  title_ar: null,
  grade: 'G5',
  department: departmentSummary('projects'),
};
const sent = (method: string, url: string) =>
  JSON.parse(String(requestsTo(method, url)[0]?.data)) as Record<string, unknown>;

function structureApi(bootstrap = MANAGER) {
  return apiRoutes(
    {
      'get /branches': page([CAIRO, ALEX]),
      'get /branches/alex': { status: 200, data: ALEX },
      'post /branches': { status: 201, data: syntheticBranch('giza') },
      'patch /branches/alex': { status: 200, data: { ...ALEX, version: 3 } },
      'delete /branches/alex': {
        status: 409,
        data: envelope('in_use', 'Departments still refer to this branch.'),
      },
      'get /job-positions': page([ENGINEER]),
      'get /departments': page([{ ...departmentSummary('projects'), status: 'active' }]),
      'post /job-positions': { status: 201, data: ENGINEER },
    },
    { '/me/bootstrap': bootstrap },
  );
}

describe('branches', () => {
  it('lists the headquarters and the inactive ones, and opens a branch to manage it', async () => {
    answerApi(structureApi());
    const router = await startApp('/admin/branches');

    expect(await screen.findByText('CAIRO · Cairo · Headquarters')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Alex (synthetic), ALEX, Inactive' }));
    await waitFor(() => expect(router.getPathname()).toBe('/admin/branches/alex'));
    expect(await screen.findByRole('button', { name: 'Activate' })).toBeOnTheScreen();
  });

  it('opens nothing for whoever may only look', async () => {
    answerApi(structureApi(adminBootstrap(VIEW)));
    await startApp('/admin/branches');
    expect(await screen.findByText('Cairo (synthetic)')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Cairo/ })).not.toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'New branch' })).not.toBeOnTheScreen();
  });

  it('creates a branch, leaving an empty country to the organization', async () => {
    answerApi(structureApi());
    await startApp('/admin/branches/new');
    await fireEvent.changeText(await screen.findByLabelText('Code, required'), 'GIZA');
    await fireEvent.changeText(screen.getByLabelText('Name in English'), 'Giza (synthetic)');
    await fireEvent.changeText(screen.getByLabelText('Email'), 'not-an-email');
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    expect(
      await screen.findByText('Enter an email address, such as name@example.com.'),
    ).toBeOnTheScreen();

    await fireEvent.changeText(screen.getByLabelText('Email'), 'giza@example.test');
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByText('Created')).toBeOnTheScreen();
    expect(sent('post', '/branches')).toEqual({
      code: 'GIZA',
      name_en: 'Giza (synthetic)',
      name_ar: null,
      address_line: null,
      city: null,
      region: null,
      phone: null,
      email: 'giza@example.test',
      is_headquarters: false,
    });
  });

  it('says why a branch in use can’t be deleted, then saves it with its version', async () => {
    jest.spyOn(Alert, 'alert').mockImplementation((_title, _message, buttons) => {
      (buttons as AlertButton[] | undefined)?.[1]?.onPress?.();
    });
    answerApi(structureApi());
    const router = await startApp('/admin/branches/alex');
    await fireEvent.press(await screen.findByRole('button', { name: 'Delete' }));
    expect(await screen.findByText('Departments still refer to this branch.')).toBeOnTheScreen();

    await fireEvent.changeText(screen.getByLabelText('City'), ' Alexandria ');
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByText('Saved')).toBeOnTheScreen();
    expect(sent('patch', '/branches/alex')).toMatchObject({
      version: 2,
      city: 'Alexandria',
      country_code: 'EG',
    });
    await waitFor(() => expect(router.getPathname()).toBe('/admin/branches'));
  });
});

describe('job positions', () => {
  it('lists each with its grade and department, and creates one in a department', async () => {
    answerApi(structureApi());
    await startApp('/admin/positions');
    expect(await screen.findByText('ENG-1 · G5 · Projects (synthetic)')).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'New job position' }));

    await fireEvent.changeText(await screen.findByLabelText('Code, required'), 'QS-1');
    await fireEvent.changeText(screen.getByLabelText('Title in English'), 'Surveyor');
    await fireEvent.press(screen.getByRole('button', { name: 'Department: Not chosen' }));
    await fireEvent.press(await screen.findByRole('button', { name: /^Projects/ }));
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    expect(await screen.findByText('Created')).toBeOnTheScreen();
    expect(sent('post', '/job-positions')).toEqual({
      code: 'QS-1',
      title_en: 'Surveyor',
      title_ar: null,
      grade: null,
      department_id: 'projects',
    });
  });
});
