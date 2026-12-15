import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { adminBootstrap, page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import type { FormSectionData } from '../api/formsApi';
import { DRAFT, FORM, PUBLISHED, SECTIONS } from './formFixtures';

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
const MANAGER = adminBootstrap({ ...VIEW, 'approvals.forms.manage': 'organization' }, [
  'settings',
  'approvals',
]);
const READER = adminBootstrap(VIEW, ['settings', 'approvals']);
const EGP = { code: 'EGP', name_en: 'Egyptian Pound', name_ar: null, minor_units: 2, symbol: 'E£' };
const VERSION = '/admin/forms/trip/versions/f2';
const SECTIONS_URL = '/form-versions/f2/sections';
const ok = (data: unknown): MockAnswer => ({ status: 200, data });

function formsApi(bootstrap = MANAGER, routes: Record<string, MockAnswer> = {}) {
  return apiRoutes(
    {
      'get /form-definitions': page([FORM]),
      'get /form-definitions/trip': ok(FORM),
      'get /form-definitions/trip/versions': ok([DRAFT, PUBLISHED]),
      'get /form-versions/f1': ok(PUBLISHED),
      'get /form-versions/f2': ok(DRAFT),
      [`put ${SECTIONS_URL}`]: ok(DRAFT),
      'post /form-versions/f2/actions/publish': ok({ ...DRAFT, status: 'published' }),
      'get /currencies': ok({ items: [{ ...EGP, is_active: true }] }),
      ...routes,
    },
    { '/me/bootstrap': bootstrap },
  );
}

const press = async (name: RegExp | string) =>
  fireEvent.press(await screen.findByRole('button', { name }));
const pick = async (field: RegExp | string, option: RegExp | string) => {
  await press(field);
  await press(option);
};
/** The sections sent, once they are. */
async function sentSections(): Promise<FormSectionData[]> {
  await waitFor(() => expect(requestsTo('put', SECTIONS_URL)).toHaveLength(1));
  const { data } = requestsTo('put', SECTIONS_URL)[0] ?? {};
  return (JSON.parse(String(data)) as { sections: FormSectionData[] }).sections;
}
const keys = (sections: FormSectionData[]) =>
  sections.map((section) => `${section.key}: ${section.fields.map((f) => f.key).join(' ')}`);

describe('request forms', () => {
  it('open from the settings, and show each section’s fields', async () => {
    answerApi(formsApi(READER));
    const router = await startApp('/admin/settings');
    await press('Request forms');
    await press('Trip (synthetic), trip');
    await press(/^Version 1, Published .+, Published$/);

    await waitFor(() => expect(router.getPathname()).toBe('/admin/forms/trip/versions/f1'));
    expect(await screen.findByText('Travel')).toBeOnTheScreen();
    expect(screen.getByText('Text · Required')).toBeOnTheScreen();
    expect(screen.getByText('Shows when Transport is one of: Plane')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Destination/ })).toBeNull();
    expect(screen.queryByRole('button', { name: 'New section' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Publish' })).toBeNull();
  });

  it.each([
    ['one that is published, even for whoever manages them', MANAGER, 'f1'],
    ['a draft, for a reader', READER, 'f2'],
  ])('offer no change to %s', async (_what, bootstrap, version) => {
    answerApi(formsApi(bootstrap));
    await startApp(`/admin/forms/trip/versions/${version}`);
    expect(await screen.findByText('Destination')).toBeOnTheScreen();
    for (const name of [/^Destination/, 'New section', 'Add a field', 'Publish']) {
      expect(screen.queryByRole('button', { name })).toBeNull();
    }
  });

  it('are created with a code and a name, then open', async () => {
    answerApi(formsApi(MANAGER, { 'post /form-definitions': { status: 201, data: FORM } }));
    const router = await startApp('/admin/forms');
    await press('New form');
    await fireEvent.changeText(await screen.findByLabelText('Code, required'), 'trip');
    await fireEvent.changeText(screen.getByLabelText('Name in Arabic'), 'رحلة');
    await press('Save');
    await waitFor(() => expect(router.getPathname()).toBe('/admin/forms/trip'));
    expect(JSON.parse(String(requestsTo('post', '/form-definitions')[0]?.data))).toEqual({
      code: 'trip',
      name_en: null,
      name_ar: 'رحلة',
    });
  });

  it('are published for good, once confirmed', async () => {
    const alert = confirmWith('Publish');
    answerApi(formsApi());
    await startApp('/admin/forms/trip');
    await press('Edit the draft');
    await press('Publish');
    await waitFor(() =>
      expect(requestsTo('post', '/form-versions/f2/actions/publish')).toHaveLength(1),
    );
    expect(alert.mock.calls[0]?.[1]).toMatch(/keep the version they were filled in with/);
  });

  it('can be tried before that, without sending anything', async () => {
    const sections: FormSectionData[] = [
      ...SECTIONS,
      {
        key: 'papers',
        fields: [
          { key: 'ticket', type: 'file', label_en: 'Ticket', required: false, max_files: 1 },
        ],
      },
    ];
    answerApi(formsApi(READER, { 'get /form-versions/f2': ok({ ...DRAFT, sections }) }));
    await startApp(VERSION);
    await press('Preview');
    expect(await screen.findByLabelText('Destination, required')).toBeOnTheScreen();
    expect(screen.queryByLabelText(/^Fare/)).toBeNull();
    await pick(/^Transport/, 'Plane');
    expect(await screen.findByLabelText(/^Fare/)).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: /Add a file|Add files/ })).toBeDisabled();
    expect(screen.queryByRole('button', { name: /Send|Save/ })).toBeNull();
  });
});

describe('a form’s field', () => {
  it('is added to its section, with a key from its label', async () => {
    answerApi(formsApi());
    const router = await startApp(VERSION);
    const [first] = await screen.findAllByRole('button', { name: 'Add a field' });
    if (first) await fireEvent.press(first);
    await press('Save');
    expect(await screen.findByText('Fill in this field.')).toBeOnTheScreen();
    await pick(/^Type of field, required/, 'Choice from a list');
    await fireEvent.changeText(screen.getByLabelText('Label in English'), 'Seat class');
    await press('Add a choice');
    await fireEvent.changeText(screen.getByLabelText('Choice 1 in English'), 'Economy');
    await fireEvent.changeText(await screen.findByLabelText('Choice 2 in English'), 'Business');
    await pick(/^Shows/, 'When any of these is true');
    await pick(/^What to check, required/, 'Transport');
    await pick(/^Comparison, required/, 'Is one of');
    await press(/^Values, required/);
    await press('Plane');
    await press('Done');
    await press('Save');

    const [travel] = await sentSections();
    expect(travel?.fields.slice(0, 2)).toEqual(SECTIONS[0]?.fields);
    expect(travel?.fields[2]).toEqual({
      key: 'seat_class',
      type: 'select',
      label_en: 'Seat class',
      label_ar: null,
      help_en: null,
      help_ar: null,
      required: false,
      visible_when: { field: 'transport', op: 'in', value: ['plane'] },
      required_when: null,
      options: [
        { value: 'economy', label_en: 'Economy', label_ar: null },
        { value: 'business', label_en: 'Business', label_ar: null },
      ],
      searchable: false,
    });
    await waitFor(() => expect(router.getPathname()).toBe(VERSION));
  });

  it('starts a new section, which needs no title', async () => {
    answerApi(formsApi(MANAGER, { 'get /form-versions/f2': ok({ ...DRAFT, sections: [] }) }));
    await startApp(VERSION);
    expect(await screen.findByText('No fields yet')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Publish' })).toBeNull();
    await press('New section');
    await pick(/^Type of field, required/, 'Text');
    // With no field before it, there is nothing its conditions could test.
    expect(screen.queryByRole('button', { name: /^Shows/ })).toBeNull();
    await fireEvent.changeText(screen.getByLabelText('Label in Arabic'), 'السبب');
    await press('Save');
    expect(await sentSections()).toEqual([
      {
        key: 'section_1',
        title_en: null,
        title_ar: null,
        fields: [
          expect.objectContaining({
            key: 'field_1',
            type: 'text',
            max_length: 200,
            label_ar: 'السبب',
          }),
        ],
      },
    ]);
  });

  it('tests only the answers given before it', async () => {
    answerApi(formsApi());
    await startApp(VERSION);
    await press(/^Destination/);
    expect(await screen.findByLabelText('Label in English')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /^Shows/ })).toBeNull();
  });

  it('keeps its type and key when edited', async () => {
    answerApi(formsApi());
    await startApp(`${VERSION}/fields/fare`);
    expect(
      await screen.findByRole('button', { name: 'Type of field, required: Amount of money' }),
    ).toBeDisabled();
    expect(
      await screen.findByRole('button', { name: 'Currencies, required: EGP' }),
    ).toBeOnTheScreen();
    await fireEvent.changeText(screen.getByLabelText('Label in English'), 'Ticket price');
    await fireEvent.changeText(screen.getByLabelText('Largest value'), '٢٥٠٠٠');
    await press('Save');
    const sections = await sentSections();
    expect(sections[0]).toEqual(SECTIONS[0]);
    expect(sections[1]?.fields[0]).toMatchObject({
      key: 'fare',
      type: 'currency',
      label_en: 'Ticket price',
      max: '25000',
      is_amount: true,
      visible_when: { field: 'transport', op: 'in', value: ['plane'] },
    });
  });

  it('moves over the edge of its section, or goes', async () => {
    const alert = confirmWith('Remove this field');
    answerApi(formsApi());
    await startApp(`${VERSION}/fields/transport`);
    await press('Move later');
    expect(keys(await sentSections())).toEqual(['travel: destination', 'money: transport fare']);

    await press('Remove this field');
    await waitFor(() => expect(requestsTo('put', SECTIONS_URL)).toHaveLength(2));
    expect(alert.mock.calls[0]?.[0]).toBe('Remove Transport?');
  });

  it('says what the API has against a change to the others', async () => {
    const refused = envelope('validation_error', 'Check the fields.', [
      {
        field: 'sections.1.fields.0.visible_when',
        code: 'invalid',
        message: 'Fare tests a field that comes after it.',
      },
    ]);
    answerApi(formsApi(MANAGER, { [`put ${SECTIONS_URL}`]: { status: 422, data: refused } }));
    await startApp(`${VERSION}/fields/transport`);
    await press('Move later');
    expect(await screen.findByText(/Fare tests a field that comes after it\./)).toBeOnTheScreen();
    await press('Save');
    await waitFor(() =>
      expect(screen.getAllByText(/Fare tests a field that comes after it\./)).toHaveLength(2),
    );
  });
});

describe('a form’s section', () => {
  it('is renamed, moved, and removed with its fields', async () => {
    const alert = confirmWith('Remove this section');
    answerApi(formsApi());
    await startApp(VERSION);
    const edits = await screen.findAllByRole('button', { name: 'Edit section' });
    if (edits[1]) await fireEvent.press(edits[1]);
    const title = await screen.findByLabelText('Section title in English');
    expect(title).toHaveProp('value', 'Money');
    await press('Move earlier');
    expect(keys(await sentSections())).toEqual(['money: fare', 'travel: destination transport']);

    await press('Remove this section');
    await waitFor(() => expect(requestsTo('put', SECTIONS_URL)).toHaveLength(2));
    expect(alert.mock.calls[0]?.[1]).toBe('Its fields go with it. Fields: 1');
  });

  it('saves its titles alone', async () => {
    answerApi(formsApi());
    await startApp(`${VERSION}/sections/money`);
    await fireEvent.changeText(await screen.findByLabelText('Section title in English'), 'Costs');
    await press('Save');
    expect(await sentSections()).toEqual([
      SECTIONS[0],
      { ...SECTIONS[1], title_en: 'Costs', title_ar: null },
    ]);
  });
});
