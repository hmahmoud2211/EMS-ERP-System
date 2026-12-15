import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { adminBootstrap, page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { departmentSummary, syntheticDepartment } from './structureFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const MANAGER = adminBootstrap({
  'organizations.view': 'organization',
  'organizations.departments.manage': 'organization',
  'organizations.teams.manage': 'organization',
});
const ENGINEERING = syntheticDepartment('engineering', {
  branch: { id: 'cairo', code: 'CAI', name_en: 'Cairo (synthetic)', name_ar: null },
});
const SCADA = syntheticDepartment('scada', { parent: departmentSummary('engineering') });
const PLC = syntheticDepartment('plc', { parent: departmentSummary('scada') });
const FINANCE = syntheticDepartment('finance', { status: 'inactive' });
const TEAM = {
  id: 'night',
  code: 'NIGHT',
  status: 'active' as const,
  version: 1,
  created_at: '2026-01-01T12:00:00Z',
  updated_at: '2026-01-01T12:00:00Z',
  name_en: 'Night shift (synthetic)',
  name_ar: null,
  department: departmentSummary('scada'),
};
const typing = () => act(async () => jest.advanceTimersByTime(300));
const sent = (method: string, url: string) =>
  JSON.parse(String(requestsTo(method, url)[0]?.data)) as Record<string, unknown>;

function departmentsApi(bootstrap = MANAGER) {
  return apiRoutes(
    {
      'get /departments': page([ENGINEERING, FINANCE, PLC, SCADA]),
      'get /departments/scada': { status: 200, data: SCADA },
      'post /departments': { status: 201, data: syntheticDepartment('qa') },
      'get /teams': page([TEAM]),
      'post /teams': { status: 201, data: TEAM },
    },
    { '/me/bootstrap': bootstrap },
  );
}

describe('the departments tree', () => {
  it('shows each department under its parent, and hides what’s under a collapsed one', async () => {
    answerApi(departmentsApi());
    await startApp('/admin/departments');

    expect(await screen.findByText('ENGINEERING · Cairo (synthetic)')).toBeOnTheScreen();
    const names = screen.getAllByText(/^\w+ \(synthetic\)$/).map((node) => node.props.children);
    expect(names).toEqual([
      'Engineering (synthetic)',
      'Scada (synthetic)',
      'Plc (synthetic)',
      'Finance (synthetic)',
    ]);
    expect(requestsTo('get', '/departments')[0]?.params).toMatchObject({ limit: 100 });

    await fireEvent.press(
      screen.getByRole('button', { name: "Hide what's under Engineering (synthetic)" }),
    );
    expect(screen.queryByText('Plc (synthetic)')).not.toBeOnTheScreen();
    expect(
      screen.getByRole('button', { name: "Show what's under Engineering (synthetic)" }),
    ).toBeOnTheScreen();
  });

  it('searches on the device, as a flat list', async () => {
    answerApi(departmentsApi());
    await startApp('/admin/departments');
    await fireEvent.changeText(await screen.findByLabelText('Search departments'), 'plc');
    await typing();

    expect(await screen.findByText('Plc (synthetic)')).toBeOnTheScreen();
    expect(screen.queryByText('Engineering (synthetic)')).not.toBeOnTheScreen();
    expect(requestsTo('get', '/departments')).toHaveLength(1);
  });

  it('opens a department, then its teams, and adds a team there', async () => {
    answerApi(departmentsApi());
    const router = await startApp('/admin/departments');
    await fireEvent.press(await screen.findByRole('button', { name: /^Scada \(synthetic\)/ }));

    expect(await screen.findByText('Engineering (synthetic)')).toBeOnTheScreen();
    expect(screen.getByText('Whole organization')).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Deactivate' })).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Teams' }));
    await waitFor(() => expect(router.getPathname()).toBe('/admin/departments/scada/teams'));
    expect(await screen.findByText('Night shift (synthetic)')).toBeOnTheScreen();
    expect(requestsTo('get', '/teams')[0]?.params).toMatchObject({ department_id: 'scada' });

    await fireEvent.press(screen.getByRole('button', { name: 'New team' }));
    expect(
      await screen.findByRole('button', { name: 'Department, required: Scada (synthetic)' }),
    ).toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('Code, required'), 'DAY');
    await fireEvent.changeText(screen.getByLabelText('Name in Arabic'), 'الوردية الصباحية');
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    expect(await screen.findByText('Created')).toBeOnTheScreen();
    expect(sent('post', '/teams')).toEqual({
      code: 'DAY',
      name_en: null,
      name_ar: 'الوردية الصباحية',
      department_id: 'scada',
    });
  });

  it('shows a reader a department without its changes', async () => {
    answerApi(departmentsApi(adminBootstrap({ 'organizations.view': 'organization' })));
    await startApp('/admin/departments/scada');

    expect(await screen.findByText('Engineering (synthetic)')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Deactivate' })).not.toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Delete' })).not.toBeOnTheScreen();
  });

  it('creates a department and opens it', async () => {
    answerApi(departmentsApi());
    const router = await startApp('/admin/departments');
    await fireEvent.press(await screen.findByRole('button', { name: 'New department' }));
    await fireEvent.changeText(await screen.findByLabelText('Code, required'), 'QA');
    await fireEvent.changeText(screen.getByLabelText('Name in English'), 'Quality');
    await fireEvent.press(screen.getByRole('button', { name: 'Parent department: Not chosen' }));
    await fireEvent.press(await screen.findByRole('button', { name: /^Engineering/ }));
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    expect(await screen.findByText('Created')).toBeOnTheScreen();
    expect(sent('post', '/departments')).toEqual({
      code: 'QA',
      name_en: 'Quality',
      name_ar: null,
      branch_id: null,
      parent_id: 'engineering',
      cost_center_id: null,
    });
    await waitFor(() => expect(router.getPathname()).toBe('/admin/departments/qa'));
  });
});
