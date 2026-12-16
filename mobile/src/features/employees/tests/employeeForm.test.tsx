import { getDocumentAsync } from 'expo-document-picker';
import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { completing, uploadRoutes } from '@tests/utils/files';
import { page, syntheticAccount } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { employeesBootstrap, structureSummary, syntheticEmployee } from './employeeFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const GRANTS = {
  'employees.view': 'organization',
  'employees.create': 'organization',
  'employees.update': 'organization',
};
const HR = employeesBootstrap(GRANTS);
const active = <Item,>(item: Item) => ({ ...item, status: 'active' });
const HANA = syntheticEmployee('hana', {
  team: structureSummary('night'),
  user_id: 'hana-account',
});
const body = (method: string, url: string) =>
  JSON.parse(String(requestsTo(method, url)[0]?.data)) as Record<string, unknown>;

function formApi(bootstrap = HR) {
  return apiRoutes(
    {
      'get /branches': page([active(structureSummary('cairo'))]),
      'get /departments': page([
        active(structureSummary('scada')),
        active(structureSummary('plc')),
      ]),
      'get /employees/hana': { status: 200, data: HANA },
      'get /users/hana-account': { status: 200, data: syntheticAccount('hana-account') },
      'post /employees': { status: 201, data: syntheticEmployee('lina') },
      'patch /employees/hana': { status: 200, data: { ...HANA, version: 7 } },
    },
    { '/me/bootstrap': bootstrap },
  );
}

describe('the employee form', () => {
  it('needs a code, a name, the placement, and the joining day', async () => {
    answerApi(formApi());
    const router = await startApp('/employees/new');
    await fireEvent.press(await screen.findByRole('button', { name: 'Save' }));
    expect(await screen.findAllByText('Fill in this field.')).toHaveLength(4);
    expect(screen.getByText('Give a name in English, Arabic, or both.')).toBeOnTheScreen();
    // The account picker needs users.view.
    expect(screen.queryByRole('button', { name: /^Sign-in account/ })).not.toBeOnTheScreen();

    await fireEvent.changeText(screen.getByLabelText('Employee code, required'), 'E-LINA');
    await fireEvent.changeText(screen.getByLabelText('Full name in English'), 'Lina (synthetic)');
    await fireEvent.press(screen.getByRole('button', { name: 'Branch, required: Not chosen' }));
    await fireEvent.press(await screen.findByRole('button', { name: /^Cairo/ }));
    await fireEvent.press(screen.getByRole('button', { name: 'Department, required: Not chosen' }));
    await fireEvent.press(await screen.findByRole('button', { name: /^Scada/ }));
    await fireEvent.press(screen.getByRole('button', { name: 'Joined on, required: Not chosen' }));
    await fireEvent(screen.getByTestId('date-field-picker'), 'change', {
      nativeEvent: { timestamp: new Date(2026, 2, 1, 12).getTime(), utcOffset: 0 },
    });
    await fireEvent.press(screen.getByRole('button', { name: 'Done' }));
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    expect(await screen.findByText('Employee created')).toBeOnTheScreen();
    expect(body('post', '/employees')).toEqual({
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
      joined_on: '2026-03-01',
    });
    await waitFor(() => expect(router.getPathname()).toBe('/employees/lina'));
  });

  it('shows the linked account, and clears the team when the department changes', async () => {
    answerApi(formApi(employeesBootstrap({ ...GRANTS, 'users.view': 'organization' })));
    await startApp('/employees/hana/edit');

    expect(
      await screen.findByRole('button', { name: 'Sign-in account: Hana-account (synthetic)' }),
    ).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'Team: Night (synthetic)' })).toBeOnTheScreen();
    await fireEvent.press(
      screen.getByRole('button', { name: 'Department, required: Scada (synthetic)' }),
    );
    await fireEvent.press(await screen.findByRole('button', { name: /^Plc/ }));
    expect(screen.getByRole('button', { name: 'Team: Not chosen' })).toBeOnTheScreen();
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    expect(await screen.findByText('Saved')).toBeOnTheScreen();
    expect(body('patch', '/employees/hana')).toMatchObject({
      version: 6,
      department_id: 'plc',
      team_id: null,
      user_id: 'hana-account',
      joined_on: '2025-09-01',
    });
  });

  describe('with a photo', () => {
    const url = '/employees/hana';
    const record = { status: 200, data: { ...HANA, photo_file_id: 'photo-1' } };
    const photoApi = () => {
      const routes = { ...uploadRoutes, ...completing('me.jpg') };
      answerApi((config) => {
        if (config.url === url) return record;
        const route = routes[`${config.method ?? ''} ${config.url ?? ''}`];
        if (typeof route === 'function') return route(config);
        return route ?? formApi()(config);
      });
    };
    const save = async () => {
      await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
      await waitFor(() => expect(requestsTo('patch', url)).toHaveLength(1));
    };

    it('leaves one that stays alone', async () => {
      photoApi();
      await startApp(`${url}/edit`);
      await fireEvent.changeText(await screen.findByLabelText('Work phone'), '+20 100 000 0005');
      await save();
      expect(body('patch', url)).not.toHaveProperty('photo_file_id');
    });

    it('takes it out, or another in its place', async () => {
      photoApi();
      await startApp(`${url}/edit`);
      await fireEvent.press(await screen.findByRole('button', { name: 'Remove Photo' }));
      jest.mocked(getDocumentAsync).mockResolvedValueOnce({
        canceled: false,
        assets: [
          {
            uri: 'file:///cache/picked/me.jpg',
            name: 'me.jpg',
            size: 10,
            mimeType: 'image/jpeg',
            lastModified: 0,
          },
        ],
      });
      await fireEvent.press(screen.getByRole('button', { name: 'Add a file: Photo' }));
      await fireEvent.press(screen.getByRole('button', { name: 'Choose a file' }));
      const complete = '/files/upload-sessions/me.jpg/actions/complete';
      await waitFor(() => expect(requestsTo('post', complete)).toHaveLength(1));
      expect(body('post', '/files/upload-sessions')).toMatchObject({ purpose: 'employees.photo' });
      await save();
      expect(body('patch', url)).toMatchObject({ photo_file_id: 'file-me.jpg' });
    });
  });
});
