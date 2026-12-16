import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { adminBootstrap, page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import type { MockAnswer, MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import type { Schema } from '@/api';
import { saveSession } from '@/storage/sessionStorage';

import { created, ok } from './profileFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
afterEach(() => jest.restoreAllMocks());
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const AT = '2026-01-05T08:00:00Z';
const FIXED: Schema<'EmploymentTypeRead'> = {
  id: 'type-2',
  code: 'FIXED',
  name_en: 'Fixed term (synthetic)',
  name_ar: null,
  requires_end_date: true,
  status: 'active',
  version: 2,
  created_at: AT,
  updated_at: AT,
};
const PERMANENT = {
  ...FIXED,
  id: 'type-1',
  code: 'PERM',
  name_en: 'Permanent (synthetic)',
  requires_end_date: false,
};
const SCADA: Schema<'SkillRead'> = {
  id: 'skill-2',
  code: 'SCADA',
  kind: 'specialization',
  name_en: 'SCADA (synthetic)',
  name_ar: null,
  status: 'inactive',
  version: 3,
  created_at: AT,
  updated_at: AT,
};
const TYPES = '/admin/settings/employment-types';
const SKILLS = '/admin/settings/skills';
const sent = (method: string, url: string) =>
  JSON.parse(String(requestsTo(method, url)[0]?.data)) as unknown;
const type = async (label: string, text: string) =>
  fireEvent.changeText(await screen.findByLabelText(label), text);
const save = () => fireEvent.press(screen.getByRole('button', { name: 'Save' }));

function setupApi(
  permissions: string[],
  routes: Record<string, MockAnswer | MockHandler> = {},
  modules = ['employees', 'settings'],
) {
  const granted = Object.fromEntries(
    permissions.map((permission) => [`employees.${permission}`, 'organization']),
  );
  return apiRoutes(
    {
      'get /employment-types': page([FIXED, PERMANENT]),
      'get /employment-types/type-2': ok(FIXED),
      'get /skills': page([SCADA]),
      'get /skills/skill-2': ok(SCADA),
      ...routes,
    },
    { '/me/bootstrap': adminBootstrap(granted, modules) },
  );
}
const HR = ['view', 'contracts.view', 'employment_types.manage', 'skills.manage'];

describe('employment types', () => {
  it('open from the settings, and say which need an end date', async () => {
    answerApi(setupApi(HR));
    const router = await startApp('/admin/settings');
    await fireEvent.press(await screen.findByRole('button', { name: 'Employment types' }));
    await waitFor(() => expect(router.getPathname()).toBe(TYPES));
    expect(
      await screen.findByRole('button', { name: 'Permanent (synthetic), PERM' }),
    ).toBeOnTheScreen();
    await fireEvent.press(
      await screen.findByRole('button', {
        name: 'Fixed term (synthetic), FIXED · Needs an end date',
      }),
    );
    await waitFor(() => expect(router.getPathname()).toBe(`${TYPES}/type-2`));
  });

  it('are created, with their rule', async () => {
    answerApi(setupApi(HR, { 'post /employment-types': created(FIXED) }));
    const router = await startApp(`${TYPES}/new`);
    await type('Code, required', 'TEMP');
    await type('Name in English', 'Temporary');
    await fireEvent(screen.getByRole('switch', { name: 'Needs an end date' }), 'valueChange', true);
    await save();
    await waitFor(() => expect(router.getPathname()).toBe(TYPES));
    expect(sent('post', '/employment-types')).toEqual({
      code: 'TEMP',
      name_en: 'Temporary',
      name_ar: null,
      requires_end_date: true,
    });
  });

  it('are deactivated once confirmed', async () => {
    const url = '/employment-types/type-2/actions/deactivate';
    answerApi(setupApi(HR, { [`post ${url}`]: ok({ ...FIXED, status: 'inactive' }) }));
    await startApp(`${TYPES}/type-2`);
    confirmWith('Deactivate');
    await fireEvent.press(await screen.findByRole('button', { name: 'Deactivate' }));
    await waitFor(() => expect(requestsTo('post', url)).toHaveLength(1));
    expect(sent('post', url)).toEqual({ version: 2 });
  });

  it('are only to read without the grant to manage them', async () => {
    answerApi(setupApi(['contracts.view']));
    await startApp(TYPES);
    expect(await screen.findByText('Fixed term (synthetic)')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'New employment type' })).not.toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Fixed term/ })).not.toBeOnTheScreen();
  });
});

describe('skills and specializations', () => {
  it('are listed with their kind, the inactive ones too', async () => {
    answerApi(setupApi(HR));
    await startApp('/admin/settings');
    await fireEvent.press(
      await screen.findByRole('button', { name: 'Skills and specializations' }),
    );
    expect(
      await screen.findByRole('button', {
        name: 'SCADA (synthetic), SCADA · Specialization, Inactive',
      }),
    ).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: 'New skill' })).toBeOnTheScreen();
  });

  it('are created as a skill or a specialization', async () => {
    answerApi(setupApi(HR, { 'post /skills': created(SCADA) }));
    await startApp(`${SKILLS}/new`);
    await type('Code, required', 'HYD');
    await type('Name in Arabic', 'هيدروليكا');
    await fireEvent.press(screen.getByRole('radio', { name: 'Specialization' }));
    await save();
    await waitFor(() => expect(requestsTo('post', '/skills')).toHaveLength(1));
    expect(sent('post', '/skills')).toEqual({
      code: 'HYD',
      name_en: null,
      name_ar: 'هيدروليكا',
      kind: 'specialization',
    });
  });

  it('are changed with their version', async () => {
    answerApi(setupApi(HR, { 'patch /skills/skill-2': ok(SCADA) }));
    const router = await startApp(`${SKILLS}/skill-2`);
    await type('Name in English', 'SCADA systems');
    await save();
    await waitFor(() => expect(router.getPathname()).toBe(SKILLS));
    expect(sent('patch', '/skills/skill-2')).toMatchObject({
      version: 3,
      name_en: 'SCADA systems',
      kind: 'specialization',
    });
  });
});

it('leaves the HR lists out of the settings while the module is off', async () => {
  answerApi(setupApi(HR, {}, ['settings']));
  await startApp('/admin/settings');
  expect(await screen.findByText('No access')).toBeOnTheScreen();
  expect(screen.queryByRole('button', { name: 'Employment types' })).not.toBeOnTheScreen();
});
