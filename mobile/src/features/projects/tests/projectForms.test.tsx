import { resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { page } from '@tests/utils/fixtures';
import { requestsTo } from '@tests/utils/mockApi';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';
import { Alert, type AlertButton } from 'react-native';

import { saveSession } from '@/storage/sessionStorage';

import { answerProjects, asked, button, choose, press, sent, type } from './projectsApp';
import { added, category, MANAGER, member, NOW, ok, OMAR, project } from './projectsFixtures';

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

const ONE = '/projects/p-1';
const confirmed = () =>
  jest.spyOn(Alert, 'alert').mockImplementation((_title, _message, buttons) => {
    (buttons as AlertButton[] | undefined)?.[1]?.onPress?.();
  });

describe('starting one', () => {
  it('starts from the contract that the route names', async () => {
    answerProjects({ 'get /projects': page([]), 'post /projects': added(project()) });
    const router = await startApp('/projects/new?contractId=k-1');
    expect(await button(/^Contract.*CON-2026-00001 · Pump station SCADA/)).toBeOnTheScreen();
    await choose(/^Type/, /^SCADA systems/);
    await choose(/^Department/, /^Automation/);
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe('/projects/p-1'));
    expect(asked('/contracts')).toBeUndefined();
    expect(sent('post', '/projects')).toEqual({
      contract_id: 'k-1',
      name: null,
      description: null,
      category_id: 'cat-1',
      department_id: 'd-1',
      branch_id: null,
      manager_user_id: null,
      location: null,
      priority: 'normal',
      starts_on: null,
      due_on: null,
    });
  });

  it('opens the project that a contract already has', async () => {
    answerProjects();
    const router = await startApp('/projects/new?contractId=k-1');
    expect(await screen.findByText('Already has a project')).toBeOnTheScreen();
    expect(asked('/projects')).toMatchObject({ contract_id: 'k-1' });
    expect(screen.queryByRole('button', { name: 'Save' })).not.toBeOnTheScreen();
    await press('Open the project');
    await waitFor(() => expect(router.getPathname()).toBe('/projects/p-1'));
  });

  it('starts one without a contract, which needs a name', async () => {
    answerProjects({ 'post /projects': added(project()) });
    await startApp('/projects/new');
    await fireEvent.press(await screen.findByRole('radio', { name: /^No contract/ }));
    await choose(/^Type/, /^SCADA systems/);
    await choose(/^Department/, /^Automation/);
    await choose(/^Customer/, /^Delta Water/);
    await press('Save');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    expect(requestsTo('post', '/projects')).toEqual([]);
    await type(/^Name/, 'Monitoring research');
    await press('Save');
    await waitFor(() => expect(requestsTo('post', '/projects')).toHaveLength(1));
    expect(sent('post', '/projects')).toMatchObject({
      name: 'Monitoring research',
      customer_id: 'c-1',
    });
    expect(sent('post', '/projects')).not.toHaveProperty('contract_id');
  });

  it('asks for no contract from whoever sees none', async () => {
    const { 'contracts.view': _contracts, ...grants } = MANAGER;
    answerProjects({}, grants);
    await startApp('/projects/new?contractId=k-1');
    expect(await button(/^Customer/)).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Contract/ })).not.toBeOnTheScreen();
    expect(requestsTo('get', '/contracts/k-1')).toEqual([]);
  });
});

describe('changing one', () => {
  it('sends its details with its version, and no progress', async () => {
    answerProjects({ [`patch ${ONE}`]: ok(project({ version: 4 })) });
    await startApp(`${ONE}/edit`);
    await type(/^Name/, 'Pump station SCADA, phase 1');
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', ONE)).toHaveLength(1));
    const body = sent('patch', ONE);
    expect(body).toMatchObject({
      version: 3,
      name: 'Pump station SCADA, phase 1',
      manager_user_id: 'u-sara',
      priority: 'high',
      due_on: '2027-06-30',
    });
    expect(body).not.toHaveProperty('completion_percent');
  });

  it('is only read once it is over', async () => {
    answerProjects({ [`get ${ONE}`]: ok(project({ status: 'closed' })) });
    await startApp(`${ONE}/edit`);
    expect(await screen.findByText('PRJ-2026-00001')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Save' })).not.toBeOnTheScreen();
  });
});

describe('its members', () => {
  it('adds an employee and what they do in it', async () => {
    const omar = member({ id: 'm-2', employee: OMAR, role: 'Programmer' });
    answerProjects({ [`post ${ONE}/members`]: added({ items: [member(), omar] }) });
    await startApp(`${ONE}/members/new`);
    await choose(/^Employee/, /^Omar/);
    await type(/^What they do in it/, 'Programmer');
    await press('Save');
    expect(await screen.findByText('Added to the project')).toBeOnTheScreen();
    expect(sent('post', `${ONE}/members`)).toEqual({ employee_id: 'e-omar', role: 'Programmer' });
  });

  it('changes what somebody does, never who they are', async () => {
    answerProjects({ [`patch ${ONE}/members/m-1`]: ok({ items: [member({ version: 3 })] }) });
    await startApp(`${ONE}/members/m-1`);
    expect(await screen.findByText('Lina (synthetic)')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Employee/ })).not.toBeOnTheScreen();
    await type(/^What they do in it/, '');
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', `${ONE}/members/m-1`)).toHaveLength(1));
    expect(sent('patch', `${ONE}/members/m-1`)).toEqual({ version: 2, role: null });
  });

  it('removes somebody once confirmed', async () => {
    confirmed();
    answerProjects({ [`delete ${ONE}/members/m-1`]: ok({ items: [] }) });
    await startApp(`${ONE}/members/m-1`);
    await press('Delete');
    await waitFor(() => expect(requestsTo('delete', `${ONE}/members/m-1`)).toHaveLength(1));
  });
});

describe('the types of projects', () => {
  const TYPES = '/admin/settings/project-categories';

  it('lists them, and adds one', async () => {
    answerProjects({
      'get /project-categories': page([category(), category({ id: 'cat-2', name_en: 'BMS' })]),
      'post /project-categories': added(category({ id: 'cat-3' })),
    });
    const router = await startApp(TYPES);
    expect(await button(/^BMS/)).toBeOnTheScreen();
    await press('New type of project');
    await waitFor(() => expect(router.getPathname()).toBe(`${TYPES}/new`));
    await type(/^Code/, 'IOT');
    await type(/^Name in English/, 'IoT');
    await press('Save');
    await waitFor(() => expect(requestsTo('post', '/project-categories')).toHaveLength(1));
    expect(sent('post', '/project-categories')).toEqual({
      code: 'IOT',
      name_en: 'IoT',
      name_ar: null,
    });
  });

  it('deactivates one', async () => {
    confirmed();
    const url = '/project-categories/cat-1/actions/deactivate';
    answerProjects({ [`post ${url}`]: ok(category({ status: 'inactive' })) });
    await startApp(`${TYPES}/cat-1`);
    await press('Deactivate');
    await waitFor(() => expect(requestsTo('post', url)).toHaveLength(1));
  });
});
