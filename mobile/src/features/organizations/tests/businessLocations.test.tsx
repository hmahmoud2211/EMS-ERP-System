import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { adminBootstrap, page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import type { Schema } from '@/api';
import { saveSession } from '@/storage/sessionStorage';

import { readCoordinates } from '../utils/coordinates';
import { syntheticBranch } from './structureFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

const URL = '/business-locations';
const ok = (data: unknown): MockAnswer => ({ status: 200, data });
const sent = (method: string, url: string) =>
  JSON.parse(String(requestsTo(method, url)[0]?.data)) as Record<string, unknown>;
const press = async (name: string | RegExp) =>
  fireEvent.press(await screen.findByRole('button', { name }));
const type = (label: string, text: string) =>
  fireEvent.changeText(screen.getByLabelText(label), text);

// A synthetic place (Rule §25).
const PLANT = {
  id: 'l-plant',
  code: 'PLANT',
  name_en: 'Plant (synthetic)',
  name_ar: null,
  branch: { id: 'cairo', code: 'CAIRO', name_en: 'Cairo (synthetic)', name_ar: null },
  address_line: null,
  latitude: '30.100000',
  longitude: '31.200000',
  radius_meters: 250,
  status: 'active',
  version: 2,
  created_at: '2026-12-01T08:00:00Z',
  updated_at: '2026-12-01T08:00:00Z',
} as Schema<'BusinessLocationRead'>;

const placesApi = (
  routes: Record<string, MockAnswer> = {},
  grants: Record<string, string> = {
    'organizations.view': 'organization',
    'organizations.locations.manage': 'organization',
  },
) =>
  apiRoutes(
    {
      [`get ${URL}`]: page([PLANT]),
      [`get ${URL}/l-plant`]: ok(PLANT),
      'get /branches': page([syntheticBranch('cairo')]),
      ...routes,
    },
    { '/me/bootstrap': adminBootstrap(grants, ['organizations']) },
  );

beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
  jest.useFakeTimers();
});
afterEach(async () => {
  await settleApp();
  jest.restoreAllMocks();
});

describe('reading coordinates', () => {
  it.each([
    ['30.044420, 31.235712', '30.044420', '31.235712'],
    ['30.0444201234,31.2357129876', '30.044420', '31.235713'],
    [' -33.9 18.4 ', '-33.900000', '18.400000'],
    ['٣٠٫٠٤٤٤٢٠، ٣١٫٢٣٥٧١٢', '30.044420', '31.235712'],
    ['90, -180', '90.000000', '-180.000000'],
  ])('takes %s', (text, latitude, longitude) => {
    expect(readCoordinates(text)).toEqual({ latitude, longitude });
  });

  it.each(['', '30.04442', '90.1, 31', '30, 180.5', 'Cairo', '30.1, 31.2, 5'])(
    'takes %p for no place',
    (text) => expect(readCoordinates(text)).toBeNull(),
  );
});

describe('places of work', () => {
  it('are found from the organization’s structure, with how far around they count', async () => {
    answerApi(placesApi());
    const router = await startApp('/admin/structure');
    await press('Places of work');
    await waitFor(() => expect(router.getPathname()).toBe('/admin/business-locations'));
    expect(await screen.findByText('PLANT · Cairo (synthetic) · within 250 m')).toBeOnTheScreen();
  });

  it('are made with both a position and a radius, or with neither', async () => {
    answerApi(placesApi({ [`post ${URL}`]: { status: 201, data: PLANT } }));
    await startApp('/admin/business-locations/new');
    await screen.findByLabelText('Code, required');
    await type('Code, required', 'SITE');
    await type('Name in English', 'Site');
    await type('Coordinates', 'near the river');
    await press('Save');
    expect(await screen.findByText(/^Enter the latitude and the longitude/)).toBeOnTheScreen();
    await type('Coordinates', '30.1, 31.2');
    await press('Save');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    expect(requestsTo('post', URL)).toHaveLength(0);
    await type('Radius in metres', '150');
    await press('Branch: Not chosen');
    await press(/^Cairo/);
    await press('Save');
    await waitFor(() => expect(requestsTo('post', URL)).toHaveLength(1));
    expect(sent('post', URL)).toEqual({
      code: 'SITE',
      name_en: 'Site',
      name_ar: null,
      branch_id: 'cairo',
      address_line: null,
      latitude: '30.100000',
      longitude: '31.200000',
      radius_meters: 150,
    });
  });

  it('lose their position with both, and name the field the API refuses', async () => {
    const refused = {
      status: 422,
      data: envelope('validation_error', 'Check the fields.', [
        { field: 'longitude', code: 'out_of_range', message: 'Not on the earth.', params: {} },
      ]),
    };
    answerApi(placesApi({ [`patch ${URL}/l-plant`]: refused }));
    await startApp('/admin/business-locations/l-plant');
    expect(await screen.findByDisplayValue('30.100000, 31.200000')).toBeOnTheScreen();
    await press('Save');
    expect(await screen.findByText('Not on the earth.')).toBeOnTheScreen();

    answerApi(placesApi({ [`patch ${URL}/l-plant`]: ok(PLANT) }));
    await type('Coordinates', '');
    await type('Radius in metres', '');
    await press('Save');
    await waitFor(() => expect(requestsTo('patch', `${URL}/l-plant`)).toHaveLength(1));
    expect(sent('patch', `${URL}/l-plant`)).toMatchObject({
      version: 2,
      branch_id: 'cairo',
      latitude: null,
      longitude: null,
      radius_meters: null,
    });
  });

  it('are only read without their permission', async () => {
    answerApi(placesApi({}, { 'organizations.view': 'organization' }));
    await startApp('/admin/business-locations');
    expect(await screen.findByText('Plant (synthetic)')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'New place of work' })).toBeNull();
    await settleApp();
    await startApp('/admin/business-locations/l-plant');
    expect(await screen.findByText('No access')).toBeOnTheScreen();
  });
});
