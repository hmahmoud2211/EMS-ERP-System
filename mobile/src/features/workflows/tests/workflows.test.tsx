import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { adminBootstrap, page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer } from '@tests/utils/mockTransport';
import { act, fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { CATALOG, DRAFT, PUBLISHED, syntheticStep, TRIP_TYPE, WORKFLOW } from './workflowFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(async () => {
  jest.restoreAllMocks();
  await settleApp();
});
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const VIEW = { 'approvals.workflows.view': 'organization' };
const MANAGER = adminBootstrap(
  { ...VIEW, 'approvals.workflows.manage': 'organization', 'users.view': 'organization' },
  ['settings', 'approvals'],
);
const READER = adminBootstrap(VIEW, ['settings', 'approvals']);
const EGP = { code: 'EGP', name_en: 'Egyptian Pound', name_ar: null, minor_units: 2, symbol: 'E£' };
const BASE = '/admin/workflows/trips';
const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const sent = (method: string, url: string) =>
  JSON.parse(String(requestsTo(method, url)[0]?.data)) as Record<string, unknown>;

function workflowsApi(bootstrap = MANAGER, routes: Record<string, MockAnswer> = {}) {
  return apiRoutes(
    {
      'get /workflow-definitions': page([WORKFLOW]),
      'get /workflow-definitions/trips': ok(WORKFLOW),
      'get /workflow-definitions/trips/versions': ok([PUBLISHED]),
      'post /workflow-definitions/trips/versions': { status: 201, data: DRAFT },
      'get /workflow-versions/v1': ok(PUBLISHED),
      'get /workflow-versions/v2': ok(DRAFT),
      'put /workflow-versions/v2/steps': ok(DRAFT),
      'post /workflow-versions/v2/actions/publish': ok({ ...DRAFT, status: 'published' }),
      'get /approval-catalog': ok(CATALOG),
      'get /request-types': page([TRIP_TYPE]),
      'get /currencies': ok({ items: [{ ...EGP, is_active: true }] }),
      ...routes,
    },
    { '/me/bootstrap': bootstrap },
  );
}

const pick = async (field: RegExp | string, option: RegExp | string) => {
  await fireEvent.press(await screen.findByRole('button', { name: field }));
  await fireEvent.press(await screen.findByRole('button', { name: option }));
};
const press = async (name: RegExp | string) =>
  fireEvent.press(await screen.findByRole('button', { name }));

describe('approval workflows', () => {
  it('open from the settings, and show who decides each version’s steps', async () => {
    answerApi(workflowsApi(READER));
    const router = await startApp('/admin/settings');
    await press('Approval workflows');
    await press('Trips (synthetic), trips · Requests');
    expect(await screen.findByText('Can be withdrawn during review')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Change it in a new draft' })).toBeNull();
    await press(/^Version 1, Published .+, Published$/);

    await waitFor(() => expect(router.getPathname()).toBe(`${BASE}/versions/v1`));
    expect(await screen.findByText('Manager approval')).toBeOnTheScreen();
    expect(screen.getByText('The requester’s manager')).toBeOnTheScreen();
    expect(screen.getByText('Within 24 hours')).toBeOnTheScreen();
    expect(screen.getByText('Finance manager · The requester’s branch')).toBeOnTheScreen();
    expect(await screen.findByText(/Amount is at least .*50,000/)).toBeOnTheScreen();
    expect(screen.getByText('Stage 2')).toBeOnTheScreen();
    // What is published can't be changed.
    expect(screen.queryByRole('button', { name: /^Finance approval/ })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Publish' })).toBeNull();
  });

  it.each([
    ['one that is published, even for whoever manages them', MANAGER, 'v1'],
    ['a draft, for a reader', READER, 'v2'],
  ])('offer no change to %s', async (_what, bootstrap, version) => {
    answerApi(workflowsApi(bootstrap));
    await startApp(`${BASE}/versions/${version}`);
    expect(await screen.findByText('Finance approval')).toBeOnTheScreen();
    for (const name of [/^Finance approval/, 'Add a step', 'Publish']) {
      expect(screen.queryByRole('button', { name })).toBeNull();
    }
  });

  it('are changed in a new draft, then published after a confirmation', async () => {
    const alert = confirmWith('Publish');
    answerApi(workflowsApi());
    const router = await startApp(BASE);
    await press('Change it in a new draft');
    await waitFor(() => expect(router.getPathname()).toBe(`${BASE}/versions/v2`));
    const [created] = requestsTo('post', '/workflow-definitions/trips/versions');
    expect(created?.headers?.['Idempotency-Key']).toBeTruthy();

    await press('Publish');
    await waitFor(() =>
      expect(requestsTo('post', '/workflow-versions/v2/actions/publish')).toHaveLength(1),
    );
    expect(alert.mock.calls[0]?.[1]).toMatch(/already in review keep the steps/);
    expect(sent('post', '/workflow-versions/v2/actions/publish')).toEqual({
      without_approval: false,
    });
  });

  it('may approve at once what is asked for with a form, and say so', async () => {
    const alert = confirmWith('Publish');
    answerApi(workflowsApi(MANAGER, { 'get /workflow-versions/v2': ok({ ...DRAFT, steps: [] }) }));
    await startApp(`${BASE}/versions/v2`);
    await press('Publish without an approval');
    const publish = '/workflow-versions/v2/actions/publish';
    await waitFor(() => expect(requestsTo('post', publish)).toHaveLength(1));
    expect(sent('post', publish)).toEqual({ without_approval: true });
    expect(alert.mock.calls[0]?.[1]).toMatch(/nobody is asked/);
  });

  it('need a step for anything else', async () => {
    const documents = { ...WORKFLOW, entity_type: 'documents.document' };
    answerApi(
      workflowsApi(MANAGER, {
        'get /workflow-versions/v2': ok({ ...DRAFT, steps: [] }),
        'get /workflow-definitions/trips': ok(documents),
      }),
    );
    await startApp(`${BASE}/versions/v2`);
    expect(await screen.findByText('Trips (synthetic)')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Publish/ })).toBeNull();
  });

  it('open their one draft instead of starting another', async () => {
    answerApi(
      workflowsApi(MANAGER, {
        'get /workflow-definitions/trips/versions': ok([DRAFT, PUBLISHED]),
      }),
    );
    const router = await startApp(BASE);
    await press('Edit the draft');
    await waitFor(() => expect(router.getPathname()).toBe(`${BASE}/versions/v2`));
    expect(requestsTo('post', '/workflow-definitions/trips/versions')).toHaveLength(0);
  });

  it('say why one can’t be published', async () => {
    confirmWith('Publish');
    const refused = envelope('approvals.incomplete', 'The workflow is not complete.', [
      { field: 'steps.0.resolver_config', code: 'invalid', message: 'The role is inactive.' },
    ]);
    answerApi(
      workflowsApi(MANAGER, {
        'post /workflow-versions/v2/actions/publish': { status: 422, data: refused },
      }),
    );
    await startApp(`${BASE}/versions/v2`);
    await press('Publish');
    expect(await screen.findByText(/The role is inactive\./)).toBeOnTheScreen();
  });

  it('start with a code and a name, and then open', async () => {
    answerApi(
      workflowsApi(MANAGER, { 'post /workflow-definitions': { status: 201, data: WORKFLOW } }),
    );
    const router = await startApp('/admin/workflows/new');
    await fireEvent.changeText(await screen.findByLabelText('Code, required'), 'Trips 1');
    await press('Save');
    expect(
      await screen.findByText(
        'Use lower-case letters, digits, and _ only, starting with a letter.',
      ),
    ).toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('Code, required'), 'trips');
    await fireEvent.changeText(screen.getByLabelText('Name in English'), 'Trips');
    await pick(/^Kind of record, required/, 'Requests');
    await press('Save');

    await waitFor(() => expect(router.getPathname()).toBe(BASE));
    expect(sent('post', '/workflow-definitions')).toEqual({
      code: 'trips',
      name_en: 'Trips',
      name_ar: null,
      entity_type: 'approvals.generic_request',
      cancellable_in_review: false,
    });
  });

  it('keep their code and kind when edited', async () => {
    answerApi(workflowsApi(MANAGER, { 'patch /workflow-definitions/trips': ok(WORKFLOW) }));
    await startApp(`${BASE}/edit`);
    await fireEvent(
      await screen.findByRole('switch', { name: 'Can be withdrawn during review' }),
      'valueChange',
      false,
    );
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', '/workflow-definitions/trips')).toHaveLength(1));
    expect(sent('patch', '/workflow-definitions/trips')).toEqual({
      name_en: 'Trips (synthetic)',
      name_ar: null,
      cancellable_in_review: false,
      active: true,
      version: 4,
    });
  });

  it('are closed to anyone without the grant', async () => {
    answerApi(workflowsApi(adminBootstrap({ 'settings.view': 'organization' }, ['settings'])));
    await startApp('/admin/workflows');
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(requestsTo('get', '/workflow-definitions')).toHaveLength(0);
  });
});

describe('a workflow’s step', () => {
  const save = async () => {
    await press('Save');
    await waitFor(() => expect(requestsTo('put', '/workflow-versions/v2/steps')).toHaveLength(1));
    return sent('put', '/workflow-versions/v2/steps').steps as Record<string, unknown>[];
  };

  it('is added after the others, with the condition it applies under', async () => {
    answerApi(workflowsApi());
    const router = await startApp(`${BASE}/versions/v2`);
    await press('Add a step');
    expect(
      await screen.findByRole('button', { name: 'Place, required: After: Finance approval' }),
    ).toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('Name in English'), 'Second finance check');
    await pick(/^Who decides, required/, 'Whoever has a role');
    await pick(/^Role, required/, 'Finance manager');
    await pick(/^Applies/, 'When all of these are true');
    await pick(/^What to check, required/, 'Amount');
    await pick(/^Comparison, required/, 'Is more than');
    await fireEvent.changeText(screen.getByLabelText('Value, required'), '250000');
    await press('Save');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await pick(/^In currency, required/, /^EGP/);
    const steps = await save();

    expect(steps.map((step) => [step.step_order, step.name_en])).toEqual([
      [1, 'Manager approval'],
      [2, 'Finance approval'],
      [3, 'Second finance check'],
    ]);
    expect(steps[2]).toEqual({
      step_order: 3,
      parallel_mode: 'all',
      name_en: 'Second finance check',
      name_ar: null,
      resolver_type: 'role_in_scope',
      resolver_config: { role: 'finance_manager', scope: 'organization' },
      condition: { field: 'amount', op: 'gt', value: '250000', currency: 'EGP' },
      sla_hours: null,
      escalation_action: 'none',
    });
    expect(steps[1]).not.toHaveProperty('id');
    await waitFor(() => expect(router.getPathname()).toBe(`${BASE}/versions/v2`));
  });

  it('offers a module’s own way to find an approver only when it needs no settings', async () => {
    answerApi(workflowsApi());
    await startApp(`${BASE}/versions/v2/steps/new`);
    await press(/^Who decides, required/);
    expect(
      await screen.findByRole('button', { name: 'projects.project_manager' }),
    ).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'projects.by_budget' })).toBeNull();
  });

  it('is moved beside another, and they then agree on who must decide', async () => {
    answerApi(workflowsApi());
    await startApp(`${BASE}/versions/v2/steps/finance`);
    expect(
      await screen.findByRole('button', { name: 'Applies: When all of these are true' }),
    ).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Decided when/ })).toBeNull();
    await pick(/^Place, required/, 'Together with: Manager approval');
    await pick(/^Decided when, required/, 'One of them decides');
    const steps = await save();
    expect(steps).toEqual([
      expect.objectContaining({ step_order: 1, name_en: 'Manager approval', parallel_mode: 'any' }),
      expect.objectContaining({
        step_order: 1,
        name_en: 'Finance approval',
        parallel_mode: 'any',
        condition: DRAFT.steps[1]?.condition,
      }),
    ]);
  });

  it('keeps a condition that can’t be shown here', async () => {
    const nested = { not: { field: 'amount', op: 'lt', value: '1', currency: 'EGP' } };
    const steps = [syntheticStep('finance', { condition: nested as never })];
    answerApi(workflowsApi(MANAGER, { 'get /workflow-versions/v2': ok({ ...DRAFT, steps }) }));
    await startApp(`${BASE}/versions/v2/steps/finance`);
    expect(await screen.findByText(/It is kept as it is/)).toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('Decide within (hours)'), '48');
    expect((await save())[0]).toMatchObject({ condition: nested, sla_hours: 48 });
  });

  it('needs a time limit before it can be late, and what its approver takes', async () => {
    answerApi(workflowsApi());
    await startApp(`${BASE}/versions/v2/steps/finance`);
    await pick(/^Who decides, required/, 'A manager further up');
    await pick(/^If it is late/, 'Remind the approver and their manager');
    await press('Save');
    await waitFor(() => expect(screen.getAllByText('Fill in this field.')).toHaveLength(2));
    expect(requestsTo('put', '/workflow-versions/v2/steps')).toHaveLength(0);

    await fireEvent.changeText(screen.getByLabelText('Level, required'), '2');
    await fireEvent.changeText(screen.getByLabelText('Decide within (hours)'), '8');
    expect((await save())[1]).toMatchObject({
      resolver_type: 'manager_level',
      resolver_config: { level: 2 },
      sla_hours: 8,
      escalation_action: 'notify',
    });
  });

  it('shows the API’s error on the field it is about', async () => {
    const refused = envelope('validation_error', 'Check the fields.', [
      { field: 'steps.1.sla_hours', code: 'invalid', message: 'Too long for this workflow.' },
    ]);
    answerApi(
      workflowsApi(MANAGER, { 'put /workflow-versions/v2/steps': { status: 422, data: refused } }),
    );
    await startApp(`${BASE}/versions/v2/steps/finance`);
    await press('Save');
    expect(await screen.findByText('Too long for this workflow.')).toBeOnTheScreen();
    expect(screen.queryByText(/Check the fields\./)).toBeNull();
  });

  it('is removed after a confirmation, and the next ones move up', async () => {
    confirmWith('Remove this step');
    answerApi(workflowsApi());
    const router = await startApp(`${BASE}/versions/v2`);
    await press(/^Manager approval/);
    await press('Remove this step');
    await waitFor(() => expect(requestsTo('put', '/workflow-versions/v2/steps')).toHaveLength(1));
    expect(sent('put', '/workflow-versions/v2/steps')).toEqual({
      steps: [expect.objectContaining({ step_order: 1, name_en: 'Finance approval' })],
    });
    await waitFor(() => expect(router.getPathname()).toBe(`${BASE}/versions/v2`));
  });
});

describe('request types', () => {
  const MANAGES_TYPES = adminBootstrap(
    { ...VIEW, 'approvals.request_types.manage': 'organization' },
    ['settings', 'approvals'],
  );
  const FORM = { id: 'trip-form', code: 'trip', name_en: 'Trip form', name_ar: null, active: true };
  const routes = {
    'get /form-definitions': page([FORM]),
    'get /form-definitions/trip-form': ok(FORM),
    'get /request-types/trip': ok(TRIP_TYPE),
    'patch /request-types/trip': ok(TRIP_TYPE),
    'post /request-types': { status: 201, data: TRIP_TYPE },
  };

  it('are created with a form and a workflow', async () => {
    answerApi(workflowsApi(MANAGES_TYPES, routes));
    await startApp('/admin/request-types');
    expect(await screen.findByText('Business trip (synthetic)')).toBeOnTheScreen();
    await press('New request type');
    await fireEvent.changeText(await screen.findByLabelText('Code, required'), 'site_visit');
    await fireEvent.changeText(screen.getByLabelText('Name in English'), 'Site visit');
    await press('Save');
    await waitFor(() => expect(screen.getAllByText('Fill in this field.')).toHaveLength(2));
    await pick(/^Form, required/, /^Trip form/);
    await pick(/^Workflow, required/, /^Trips \(synthetic\)/);
    await pick(/^Icon/, 'Travel');
    await press('Save');

    await waitFor(() => expect(requestsTo('post', '/request-types')).toHaveLength(1));
    expect(sent('post', '/request-types')).toEqual({
      code: 'site_visit',
      name_en: 'Site visit',
      name_ar: null,
      description_en: null,
      description_ar: null,
      entity_type: 'approvals.generic_request',
      form_definition_id: 'trip-form',
      workflow_definition_id: 'trips',
      // Everybody may ask for it.
      department_id: null,
      icon: 'earth',
      display_order: 0,
    });
  });

  it('can be for one department, which is shown by name', async () => {
    const it = { id: 'd-it', code: 'IT', name_en: 'IT', name_ar: null, status: 'active' };
    const sees = adminBootstrap(
      {
        ...VIEW,
        'approvals.request_types.manage': 'organization',
        'organizations.view': 'organization',
      },
      ['settings', 'approvals', 'organizations'],
    );
    answerApi(
      workflowsApi(sees, {
        ...routes,
        'get /request-types/trip': ok({ ...TRIP_TYPE, department_id: 'd-it' }),
        'get /departments/d-it': ok(it),
        'get /departments': page([it, { ...it, id: 'd-hr', code: 'HR', name_en: 'HR' }]),
      }),
    );
    await startApp('/admin/request-types/trip');
    await pick('For: IT', /^HR/);
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', '/request-types/trip')).toHaveLength(1));
    expect(sent('patch', '/request-types/trip')).toMatchObject({ department_id: 'd-hr' });
  });

  it('can be opened to everybody again', async () => {
    const it = { id: 'd-it', code: 'IT', name_en: 'IT', name_ar: null, status: 'active' };
    const grants = {
      ...VIEW,
      'approvals.request_types.manage': 'organization',
      'organizations.view': 'organization',
    };
    answerApi(
      workflowsApi(adminBootstrap(grants, ['settings', 'approvals', 'organizations']), {
        ...routes,
        'get /request-types/trip': ok({ ...TRIP_TYPE, department_id: 'd-it' }),
        'get /departments/d-it': ok(it),
        'get /departments': page([it]),
      }),
    );
    await startApp('/admin/request-types/trip');
    await pick('For: IT', 'None');
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', '/request-types/trip')).toHaveLength(1));
    expect(sent('patch', '/request-types/trip')).toMatchObject({ department_id: null });
  });

  it('keep their department when it can’t be looked up', async () => {
    answerApi(
      workflowsApi(MANAGES_TYPES, {
        ...routes,
        'get /request-types/trip': ok({ ...TRIP_TYPE, department_id: 'd-it' }),
      }),
    );
    await startApp('/admin/request-types/trip');
    expect(await screen.findByLabelText('Name in English')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^For:/ })).toBeNull();
    expect(requestsTo('get', '/departments/d-it')).toHaveLength(0);
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', '/request-types/trip')).toHaveLength(1));
    expect(sent('patch', '/request-types/trip')).toMatchObject({ department_id: 'd-it' });
  });

  it('choose another workflow once they are for another kind of record', async () => {
    answerApi(workflowsApi(MANAGES_TYPES, routes));
    await startApp('/admin/request-types/new');
    await pick(/^Workflow, required/, /^Trips \(synthetic\)/);
    expect(
      await screen.findByRole('button', { name: 'Workflow, required: Trips (synthetic)' }),
    ).toBeOnTheScreen();
    await pick(/^Kind of record, required/, 'Documents');
    expect(
      screen.queryByRole('button', { name: 'Workflow, required: Trips (synthetic)' }),
    ).toBeNull();
    // Documents have their own fields, not a form's.
    expect(screen.queryByRole('button', { name: /^Form, required/ })).toBeNull();
  });

  it('show their form and workflow by name, and can be switched off', async () => {
    answerApi(workflowsApi(MANAGES_TYPES, routes));
    await startApp('/admin/request-types/trip');
    expect(
      await screen.findByRole('button', { name: 'Form, required: Trip form' }),
    ).toBeOnTheScreen();
    expect(
      await screen.findByRole('button', { name: 'Workflow, required: Trips (synthetic)' }),
    ).toBeOnTheScreen();
    await act(async () => {
      await fireEvent(screen.getByRole('switch', { name: 'Active' }), 'valueChange', false);
    });
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', '/request-types/trip')).toHaveLength(1));
    const body = sent('patch', '/request-types/trip');
    expect(body).toMatchObject({ active: false, version: 2, icon: 'earth', display_order: 10 });
    expect(body).not.toHaveProperty('code');
    expect(body).not.toHaveProperty('entity_type');
  });
});
