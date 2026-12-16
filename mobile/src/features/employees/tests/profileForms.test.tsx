import { getDocumentAsync } from 'expo-document-picker';
import { apiRoutes, resetApp, SAVED_SESSION, settleApp, startApp } from '@tests/utils/appRouter';
import { confirmWith } from '@tests/utils/confirm';
import { pickDate } from '@tests/utils/datePicker';
import { completing, uploadRoutes } from '@tests/utils/files';
import { page } from '@tests/utils/fixtures';
import { answerApi, requestsTo } from '@tests/utils/mockApi';
import { envelope, type MockAnswer, type MockHandler } from '@tests/utils/mockTransport';
import { fireEvent, screen, waitFor } from 'expo-router/testing-library';

import { saveSession } from '@/storage/sessionStorage';

import { employeesBootstrap } from './employeeFixtures';
import {
  CERTIFICATE,
  CONTACT,
  CONTRACT,
  created,
  DEGREE,
  DETAILS,
  grants,
  HR_GRANTS,
  JOB,
  ok,
  profileRoutes,
  SKILL,
  SPARE,
} from './profileFixtures';

jest.mock('@/api/client', () =>
  jest.requireActual<typeof import('@tests/utils/mockApi')>('@tests/utils/mockApi').mockApiModule(),
);

afterEach(settleApp);
afterEach(() => jest.restoreAllMocks());
beforeEach(async () => {
  await resetApp();
  await saveSession(SAVED_SESSION);
});

const HANA = '/employees/hana';
const sent = (method: string, url: string) =>
  JSON.parse(String(requestsTo(method, url)[0]?.data)) as Record<string, unknown>;
const save = () => fireEvent.press(screen.getByRole('button', { name: 'Save' }));
const type = async (label: string, text: string) =>
  fireEvent.changeText(await screen.findByLabelText(label), text);
const choose = async (field: string, option: string | RegExp) => {
  await fireEvent.press(await screen.findByRole('button', { name: field }));
  await fireEvent.press(await screen.findByRole('button', { name: option }));
};
const day = (year: number, month: number, date: number) => new Date(year, month - 1, date, 12);

function formsApi(
  routes: Record<string, MockAnswer | MockHandler> = {},
  permissions: Record<string, string> = HR_GRANTS,
) {
  return apiRoutes(
    {
      ...profileRoutes,
      ...uploadRoutes,
      ...completing('signed.pdf'),
      'get /employment-types': page([
        { ...CONTRACT.employment_type, requires_end_date: false, status: 'active' },
      ]),
      'get /skills': page([{ ...SKILL.skill, status: 'active' }]),
      ...routes,
    },
    { '/me/bootstrap': employeesBootstrap(permissions) },
  );
}

async function attach(name: string) {
  const uri = `file:///cache/picked/${name}`;
  jest.mocked(getDocumentAsync).mockResolvedValueOnce({
    canceled: false,
    assets: [{ uri, name, size: 10, mimeType: 'application/pdf', lastModified: 0 }],
  });
  await fireEvent.press(screen.getByRole('button', { name: 'Add a file: Papers' }));
  await fireEvent.press(screen.getByRole('button', { name: 'Choose a file' }));
}

describe('a contract', () => {
  it('is added with its paper, then shows on its tab', async () => {
    answerApi(formsApi({ [`post ${HANA}/contracts`]: created(CONTRACT) }));
    const router = await startApp(`${HANA}?tab=contracts`);
    await fireEvent.press(await screen.findByRole('button', { name: 'Add a contract' }));
    expect(await screen.findByLabelText('Remind HR before (days), required')).toHaveDisplayValue(
      '30',
    );
    await save();
    expect(await screen.findAllByText('Fill in this field.')).toHaveLength(2);
    expect(requestsTo('post', `${HANA}/contracts`)).toEqual([]);

    await choose('Employment type, required: Not chosen', /^Permanent/);
    await pickDate('Starts on, required: Not chosen', day(2027, 1, 3));
    await pickDate('Ends on: Not chosen', day(2027, 1, 1));
    await save();
    expect(await screen.findByText("The end can't be before the start.")).toBeOnTheScreen();
    await pickDate('Ends on: 1 Jan 2027', day(2027, 12, 31));
    await attach('signed.pdf');
    await waitFor(() =>
      expect(requestsTo('post', '/files/upload-sessions/signed.pdf/actions/complete')).toHaveLength(
        1,
      ),
    );
    expect(sent('post', '/files/upload-sessions')).toMatchObject({ purpose: 'employees.paper' });
    await save();

    await waitFor(() => expect(router.getPathname()).toBe(HANA));
    expect(sent('post', `${HANA}/contracts`)).toEqual({
      employment_type_id: 'type-1',
      reference: null,
      starts_on: '2027-01-03',
      ends_on: '2027-12-31',
      ended_on: null,
      probation_ends_on: null,
      notice_days: null,
      remind_days_before: 30,
      file_ids: ['file-signed.pdf'],
    });
    // The list behind the form is read again.
    await waitFor(() => expect(requestsTo('get', `${HANA}/contracts`).length).toBeGreaterThan(1));
  });

  it('is changed with its version, and what the API finds wrong shows on its field', async () => {
    const url = `${HANA}/contracts/contract-1`;
    const overlap = envelope('employees.contract_overlap', 'It overlaps another contract.');
    const late = envelope('validation_error', 'Check the fields.', [
      { field: 'ends_on', code: 'required', message: 'This type needs an end date.' },
    ]);
    const answers = [
      { status: 409, data: overlap },
      { status: 422, data: late },
    ];
    answerApi(formsApi({ [`patch ${url}`]: () => answers.shift() ?? ok(CONTRACT) }));
    // Opened from a link, there is no screen to go back to.
    const router = await startApp(url);
    expect(
      await screen.findByRole('button', { name: 'Employment type, required: Permanent' }),
    ).toBeOnTheScreen();
    await pickDate('Ended early on: Not chosen', day(2026, 11, 30));
    await save();
    expect(await screen.findByText('It overlaps another contract.')).toBeOnTheScreen();
    await save();
    expect(await screen.findByText('This type needs an end date.')).toBeOnTheScreen();
    await save();
    await waitFor(() => expect(router.getPathname()).toBe(HANA));
    expect(await screen.findByRole('tab', { name: 'Contracts', selected: true })).toBeOnTheScreen();
    expect(sent('patch', url)).toMatchObject({
      version: 2,
      ended_on: '2026-11-30',
      notice_days: 60,
      file_ids: ['contract-scan'],
    });
  });

  it('is deleted once confirmed', async () => {
    const url = `${HANA}/contracts/contract-1`;
    answerApi(formsApi({ [`delete ${url}`]: { status: 204 } }));
    const router = await startApp(url);
    const alert = confirmWith('Delete');
    await fireEvent.press(await screen.findByRole('button', { name: 'Delete' }));
    await waitFor(() => expect(router.getPathname()).toBe(HANA));
    expect(alert.mock.calls[0]?.slice(0, 2)).toEqual([
      'Delete Permanent?',
      "It is removed from the employee's record with its papers. This can't be undone.",
    ]);
    expect(requestsTo('delete', url)).toHaveLength(1);
  });

  it('needs the grant to manage it', async () => {
    answerApi(formsApi({}, grants('contracts.view')));
    await startApp(`${HANA}/contracts/new`);
    expect(await screen.findByText('No access')).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Save' })).not.toBeOnTheScreen();
  });

  it('that is gone says so, instead of an empty form', async () => {
    answerApi(formsApi());
    await startApp(`${HANA}/contracts/gone`);
    expect(await screen.findByRole('button', { name: 'Try again' })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: 'Save' })).not.toBeOnTheScreen();
  });
});

describe('the restricted details', () => {
  const URL = `${HANA}/personal-details`;

  it('keep the recorded national ID unless another is typed or it is removed', async () => {
    answerApi(formsApi({ [`patch ${URL}`]: ok(DETAILS) }));
    const router = await startApp(URL);
    expect(await screen.findByLabelText('National ID')).toHaveDisplayValue('');
    expect(screen.getByText(/^One is recorded\./)).toBeOnTheScreen();
    await type('Home address', '1 Example Street, Cairo');
    await choose('Marital status: Not given', 'Married');
    await save();
    await waitFor(() => expect(router.getPathname()).toBe(HANA));
    expect(await screen.findByRole('tab', { name: 'Personal', selected: true })).toBeOnTheScreen();
    expect(sent('patch', URL)).toEqual({
      version: 4,
      personal_email: 'hana.private@example.test',
      personal_phone: '+20 100 000 0001',
      home_address: '1 Example Street, Cairo',
      date_of_birth: '1994-04-12',
      gender: 'female',
      marital_status: 'married',
      nationality_code: 'EG',
    });
  });

  it('remove it when asked, which rules out typing another', async () => {
    answerApi(formsApi({ [`patch ${URL}`]: ok(DETAILS) }));
    await startApp(URL);
    const toggle = { name: 'Remove the recorded national ID' };
    await fireEvent(await screen.findByRole('switch', toggle), 'valueChange', true);
    expect(screen.getByLabelText('National ID')).toBeDisabled();
    await save();
    await waitFor(() => expect(requestsTo('patch', URL)).toHaveLength(1));
    expect(sent('patch', URL)).toMatchObject({ national_id: null });
  });

  it('start empty for somebody who has none, at version 0', async () => {
    const none = {
      ...Object.fromEntries(Object.keys(DETAILS).map((key) => [key, null])),
      has_national_id: false,
      version: 0,
    };
    answerApi(formsApi({ [`get ${URL}`]: ok(none), [`patch ${URL}`]: ok(DETAILS) }));
    await startApp(URL);
    await type('National ID', '294 0412-0000');
    expect(screen.queryByRole('switch')).not.toBeOnTheScreen();
    await save();
    await waitFor(() => expect(requestsTo('patch', URL)).toHaveLength(1));
    expect(sent('patch', URL)).toMatchObject({ version: 0, national_id: '29404120000' });
  });
});

describe('an emergency contact', () => {
  it('needs a name, a relationship, and a phone', async () => {
    const url = `${HANA}/emergency-contacts`;
    answerApi(formsApi({ [`post ${url}`]: created(CONTACT) }));
    await startApp(`${HANA}/emergency-contacts/new`);
    await screen.findByLabelText('Name, required');
    await save();
    expect(await screen.findAllByText('Fill in this field.')).toHaveLength(3);
    await type('Name, required', 'Mona (synthetic)');
    await choose('Relationship, required: Not chosen', 'Sibling');
    await type('Phone, required', '+20 100 000 0003');
    await save();
    await waitFor(() => expect(requestsTo('post', url)).toHaveLength(1));
    expect(sent('post', url)).toEqual({
      name: 'Mona (synthetic)',
      relationship: 'sibling',
      phone: '+20 100 000 0003',
      other_phone: null,
    });
  });

  it('opens from the list, and is deleted once confirmed', async () => {
    const url = `${HANA}/emergency-contacts/contact-1`;
    answerApi(formsApi({ [`delete ${url}`]: { status: 204 } }));
    const router = await startApp(`${HANA}?tab=personal`);
    await fireEvent.press(await screen.findByRole('button', { name: /^Adel \(synthetic\)/ }));
    await waitFor(() => expect(router.getPathname()).toBe(url));
    confirmWith('Delete');
    const button = await screen.findByRole('button', { name: 'Delete' });
    const list = () => requestsTo('get', `${HANA}/emergency-contacts`);
    const before = list().length;
    await fireEvent.press(button);
    await waitFor(() => expect(requestsTo('delete', url)).toHaveLength(1));
    await waitFor(() => expect(router.getPathname()).toBe(HANA));
    // The list behind the form is read again.
    expect(list().length).toBeGreaterThan(before);
  });
});

describe('a bank account', () => {
  it('that can’t be deleted stays open, with the reason', async () => {
    const url = `${HANA}/bank-accounts/bank-1`;
    const primary = envelope('employees.primary_bank_account', 'Make another account primary.');
    answerApi(formsApi({ [`delete ${url}`]: { status: 409, data: primary } }));
    const router = await startApp(url);
    confirmWith('Delete');
    await fireEvent.press(await screen.findByRole('button', { name: 'Delete' }));
    expect(await screen.findByText('Make another account primary.')).toBeOnTheScreen();
    expect(router.getPathname()).toBe(url);
  });

  it('takes its number once, and the API’s check of it', async () => {
    const url = `${HANA}/bank-accounts`;
    const wrong = envelope('validation_error', 'Check the fields.', [
      { field: 'number', code: 'invalid', message: 'The check digits are wrong.' },
    ]);
    const answers = [{ status: 422, data: wrong }];
    answerApi(formsApi({ [`post ${url}`]: () => answers.shift() ?? created(SPARE) }));
    await startApp(`${HANA}/bank-accounts/new`);
    await type('Bank, required', 'Second Bank');
    await type('Account holder, required', 'Hana Adel');
    await fireEvent.press(screen.getByRole('radio', { name: 'Local account number' }));
    await type('Account number, required', '1000 2000-3000');
    await save();
    expect(await screen.findByText('The check digits are wrong.')).toBeOnTheScreen();
    await save();
    await waitFor(() => expect(requestsTo('post', url)).toHaveLength(2));
    expect(sent('post', url)).toEqual({
      bank_name: 'Second Bank',
      holder_name: 'Hana Adel',
      number_type: 'local',
      number: '100020003000',
      swift_code: null,
      currency_code: null,
    });
  });

  it('is edited without its number, which never changes', async () => {
    const url = `${HANA}/bank-accounts/bank-1`;
    answerApi(formsApi({ [`patch ${url}`]: ok(SPARE) }));
    await startApp(url);
    expect(await screen.findByLabelText('Bank, required')).toHaveDisplayValue(
      'First Bank (synthetic)',
    );
    expect(screen.queryByLabelText('Account number, required')).not.toBeOnTheScreen();
    expect(screen.queryByRole('radio')).not.toBeOnTheScreen();
    // It is the one the pay goes to already.
    expect(screen.queryByRole('button', { name: 'Make primary' })).not.toBeOnTheScreen();
    await type('Currency', 'USD');
    await save();
    await waitFor(() => expect(requestsTo('patch', url)).toHaveLength(1));
    expect(sent('patch', url)).toEqual({
      version: 5,
      bank_name: 'First Bank (synthetic)',
      holder_name: 'Hana Adel',
      swift_code: 'TESTEGCX',
      currency_code: 'USD',
    });
  });

  it('becomes the one the pay goes to, once confirmed', async () => {
    const url = `${HANA}/bank-accounts/bank-2/actions/make-primary`;
    answerApi(formsApi({ [`post ${url}`]: ok({ ...SPARE, is_primary: true }) }));
    await startApp(`${HANA}/bank-accounts/bank-2`);
    const alert = confirmWith('Make primary');
    await fireEvent.press(await screen.findByRole('button', { name: 'Make primary' }));
    expect(await screen.findByText('This is now the primary account')).toBeOnTheScreen();
    expect(alert.mock.calls[0]?.[1]).toBe(
      "The employee's pay goes to their primary account, which becomes Second Bank (synthetic).",
    );
    expect(sent('post', url)).toEqual({ version: 6 });
  });
});

describe('a career part', () => {
  it('is a qualification, with its level and year', async () => {
    const url = `${HANA}/qualifications`;
    answerApi(formsApi({ [`post ${url}`]: created(DEGREE) }));
    await startApp(`${HANA}/qualifications/new`);
    await choose('Level, required: Not chosen', "Master's degree");
    await type('Title, required', 'MSc Control Systems');
    await type('Year completed', '1800');
    await save();
    expect(await screen.findByText(/1950/)).toBeOnTheScreen();
    await type('Year completed', '2020');
    await save();
    await waitFor(() => expect(requestsTo('post', url)).toHaveLength(1));
    expect(sent('post', url)).toEqual({
      level: 'master',
      title: 'MSc Control Systems',
      institution: null,
      completed_year: 2020,
      file_ids: [],
    });
  });

  it('is a certificate, which gives up a paper that was refused', async () => {
    const url = `${HANA}/certifications/certificate-1`;
    answerApi(formsApi({ [`patch ${url}`]: ok(CERTIFICATE) }));
    const router = await startApp(url);
    await type('Remind HR before (days), required', '60');
    await save();
    await waitFor(() => expect(router.getPathname()).toBe(HANA));
    expect(await screen.findByRole('tab', { name: 'Career', selected: true })).toBeOnTheScreen();
    expect(sent('patch', url)).toEqual({
      version: 8,
      name: 'Site safety (synthetic)',
      issuer: null,
      credential_number: 'S-100',
      issued_on: '2019-05-01',
      expires_on: '2021-05-01',
      remind_days_before: 60,
      file_ids: ['safety-scan'],
    });
  });

  it('is a job before, up to now unless it has an end', async () => {
    const url = `${HANA}/experiences/job-1`;
    answerApi(formsApi({ [`patch ${url}`]: ok(JOB) }));
    await startApp(url);
    await type('Summary', 'Commissioning');
    await save();
    await waitFor(() => expect(requestsTo('patch', url)).toHaveLength(1));
    expect(sent('patch', url)).toEqual({
      version: 9,
      employer: 'Synthetic Pumps',
      job_title: 'Junior engineer',
      starts_on: '2016-09-01',
      ends_on: null,
      summary: 'Commissioning',
    });
  });

  it('is a skill from the organization’s list', async () => {
    const url = `${HANA}/skills`;
    answerApi(formsApi({ [`post ${url}`]: created(SKILL) }));
    await startApp(`${HANA}/skills/new`);
    await choose('Skill or specialization, required: Not chosen', /^PLC programming/);
    await save();
    await waitFor(() => expect(requestsTo('post', url)).toHaveLength(1));
    expect(sent('post', url)).toEqual({ skill_id: 'skill-1', level: null });
    expect(requestsTo('get', '/skills')[0]?.params).toMatchObject({ status: 'active' });
  });

  it('is a skill whose level changes, and which one never does', async () => {
    const url = `${HANA}/skills/has-skill-1`;
    answerApi(formsApi({ [`patch ${url}`]: ok(SKILL) }));
    await startApp(url);
    const skill = { name: 'Skill or specialization, required: PLC programming' };
    expect(await screen.findByRole('button', skill)).toBeDisabled();
    await choose('Level: Advanced', 'Expert');
    await save();
    await waitFor(() => expect(requestsTo('patch', url)).toHaveLength(1));
    expect(sent('patch', url)).toEqual({ level: 'expert', version: 10 });
  });
});
