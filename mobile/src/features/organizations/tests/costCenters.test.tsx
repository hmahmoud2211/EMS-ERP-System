import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { adminBootstrap, page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { syntheticCostCenter, syntheticDepartment } from './structureFixtures';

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

const MANAGER = adminBootstrap({
  'organizations.view': 'organization',
  'organizations.departments.manage': 'organization',
  'organizations.cost_centers.manage': 'organization',
});
const READER = adminBootstrap({ 'organizations.view': 'organization' });
const summary = (id: string) => ({
  id,
  code: id.toUpperCase(),
  name_en: `${id[0]?.toUpperCase()}${id.slice(1)} (synthetic)`,
  name_ar: null,
});
const PROJECTS = syntheticCostCenter('projects');
const SITE = syntheticCostCenter('site', { parent: summary('projects') });
const SCADA = syntheticDepartment('scada', { cost_center: summary('site') });
const sent = (method: string, url: string) =>
  JSON.parse(String(requestsTo(method, url)[0]?.data)) as Record<string, unknown>;

function costCentersApi(bootstrap = MANAGER) {
  return apiRoutes(
    {
      'get /cost-centers': page([PROJECTS, SITE]),
      'get /cost-centers/site': { status: 200, data: SITE },
      'post /cost-centers': { status: 201, data: syntheticCostCenter('office') },
      'post /cost-centers/site/actions/deactivate': {
        status: 200,
        data: { ...SITE, status: 'inactive' },
      },
      'get /departments/scada': { status: 200, data: SCADA },
      'patch /departments/scada': { status: 200, data: SCADA },
    },
    { '/me/bootstrap': bootstrap },
  );
}

describe('cost centers', () => {
  it('open from the structure, each under its parent', async () => {
    answerApi(costCentersApi());
    const router = await startApp('/admin/structure');
    await fireEvent.press(await screen.findByRole('button', { name: 'Cost centers' }));

    await waitFor(() => expect(router.getPathname()).toBe('/admin/cost-centers'));
    expect(await screen.findByText('Projects (synthetic)')).toBeOnTheScreen();
    await fireEvent.press(
      screen.getByRole('button', { name: "Hide what's under Projects (synthetic)" }),
    );
    expect(screen.queryByText('Site (synthetic)')).not.toBeOnTheScreen();
  });

  it('add one under another', async () => {
    answerApi(costCentersApi());
    await startApp('/admin/cost-centers');
    await fireEvent.press(await screen.findByRole('button', { name: 'New cost center' }));
    await fireEvent.changeText(await screen.findByLabelText('Code, required'), 'OFFICE');
    await fireEvent.changeText(screen.getByLabelText('Name in English'), 'Office');
    await fireEvent.press(screen.getByRole('button', { name: 'Under: Not chosen' }));
    await fireEvent.press(await screen.findByRole('button', { name: /^Projects \(synthetic\),/ }));
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

    expect(await screen.findByText('Created')).toBeOnTheScreen();
    expect(sent('post', '/cost-centers')).toEqual({
      code: 'OFFICE',
      name_en: 'Office',
      name_ar: null,
      parent_id: 'projects',
    });
  });

  it('deactivate one once confirmed', async () => {
    confirmWith('Deactivate');
    answerApi(costCentersApi());
    await startApp('/admin/cost-centers/site');
    await fireEvent.press(await screen.findByRole('button', { name: 'Deactivate' }));

    await waitFor(() =>
      expect(requestsTo('post', '/cost-centers/site/actions/deactivate')).toHaveLength(1),
    );
  });

  it('are only listed for a reader', async () => {
    answerApi(costCentersApi(READER));
    await startApp('/admin/cost-centers');

    expect(await screen.findByText('Projects (synthetic)')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Projects \(synthetic\)/ })).toBeNull();
    expect(screen.queryByRole('button', { name: 'New cost center' })).toBeNull();
  });

  it('show on a department, and can be chosen there', async () => {
    answerApi(costCentersApi());
    await startApp('/admin/departments/scada');
    expect(await screen.findByText('Site (synthetic)')).toBeOnTheScreen();

    await fireEvent.press(screen.getByRole('button', { name: 'Edit' }));
    await fireEvent.press(
      await screen.findByRole('button', { name: 'Cost center: Site (synthetic)' }),
    );
    await fireEvent.press(await screen.findByRole('button', { name: /^Projects \(synthetic\),/ }));
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    await waitFor(() => expect(requestsTo('patch', '/departments/scada')).toHaveLength(1));
    expect(sent('patch', '/departments/scada')).toMatchObject({ cost_center_id: 'projects' });
  });
});
