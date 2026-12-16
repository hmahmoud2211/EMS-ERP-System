import { createI18n } from '@/localization/i18n';
import type { UploadItem } from '@/utils/uploads';

import { createBankAccountSchema, createPersonalDetailsSchema } from '../schemas/personalSchemas';
import { toCertificationValues } from '../utils/careerValues';
import { EMPTY_CONTRACT } from '../utils/contractValues';
import { EMPTY_EMPLOYEE, toEmployeeBody, toEmployeeValues } from '../utils/employeeValues';
import { toOnboardingBody } from '../utils/onboardingBody';
import { certificateStatus, contractStatus } from '../utils/partStatus';
import {
  EMPTY_BANK_ACCOUNT,
  EMPTY_EMERGENCY_CONTACT,
  EMPTY_PERSONAL_DETAILS,
  toBankAccountBody,
  toPersonalDetailsBody,
  toPersonalDetailsValues,
} from '../utils/personalValues';
import { CERTIFICATE, CONTRACT, DETAILS, HANA } from './profileFixtures';

const { t } = createI18n('en');
const TODAY = '2026-12-16';

describe('where a contract stands', () => {
  const status = (dates: Partial<typeof CONTRACT>) =>
    contractStatus({ ...CONTRACT, remind_days_before: 10, ...dates }, TODAY);

  it('is by its first and last day, both included', () => {
    expect(status({ starts_on: '2026-12-17' })).toBe('upcoming');
    expect(status({ starts_on: TODAY })).toBe('running');
    expect(status({ ends_on: '2026-12-15' })).toBe('ended');
    expect(status({ ends_on: TODAY })).toBe('ends_soon');
    expect(status({ ends_on: null })).toBe('running');
  });

  it('ends soon once the reminder is due, and at the earlier day it came to', () => {
    expect(status({ ends_on: '2026-12-26' })).toBe('ends_soon');
    expect(status({ ends_on: '2026-12-27' })).toBe('running');
    expect(status({ ends_on: '2027-12-31', ended_on: '2026-12-01' })).toBe('ended');
  });
});

describe('a certificate', () => {
  const status = (expires_on: string | null) =>
    certificateStatus({ expires_on, remind_days_before: 10 }, TODAY);

  it('needs attention once its reminder is due, and is good through its last day', () => {
    expect(status(null)).toBeNull();
    expect(status('2026-12-27')).toBeNull();
    expect(status('2026-12-26')).toBe('expires_soon');
    expect(status(TODAY)).toBe('expires_soon');
    expect(status('2026-12-15')).toBe('expired');
  });
});

describe('restricted details', () => {
  const values = toPersonalDetailsValues(DETAILS);

  it('leave a recorded national ID out, so that saving keeps it', () => {
    expect(values.national_id).toBe('');
    expect(toPersonalDetailsBody(values)).toEqual({
      personal_email: 'hana.private@example.test',
      personal_phone: '+20 100 000 0001',
      home_address: null,
      date_of_birth: '1994-04-12',
      gender: 'female',
      marital_status: null,
      nationality_code: 'EG',
    });
  });

  it('replace it with one typed in groups or in Arabic digits, or remove it', () => {
    const typed = { ...values, national_id: '٢٩٤ 0412-0000' };
    expect(toPersonalDetailsBody(typed).national_id).toBe('29404120000');
    const removed = { ...typed, remove_national_id: true };
    expect(toPersonalDetailsBody(removed).national_id).toBeNull();
  });

  it('check the national ID’s shape, and nothing about what it means', () => {
    const schema = createPersonalDetailsSchema(t);
    const valid = (national_id: string) =>
      schema.safeParse({ ...EMPTY_PERSONAL_DETAILS, national_id }).success;
    expect([valid(''), valid('A1234'), valid('29404120000000')]).toEqual([true, true, true]);
    expect([valid('1234'), valid('12_345'), valid('1'.repeat(31))]).toEqual([false, false, false]);
  });
});

describe('a bank account', () => {
  const schema = createBankAccountSchema(t);
  const account = { ...EMPTY_BANK_ACCOUNT, bank_name: 'First Bank', holder_name: 'Hana Adel' };
  const errors = (values: typeof account) =>
    schema
      .safeParse(values)
      .error?.issues.map(({ path, message }) => `${path.join('.')}: ${message}`);

  it('needs its number once, while it is new', () => {
    expect(errors(account)).toEqual(['number: Fill in this field.']);
    expect(errors({ ...account, number: '12-3' })).toEqual([
      'number: Enter 5 to 34 digits and letters.',
    ]);
    expect(errors({ ...account, is_new: false })).toBeUndefined();
  });

  it('takes a SWIFT code of 8 or 11 characters', () => {
    const swift = (swift_code: string) => errors({ ...account, number: '12345', swift_code });
    expect(swift('TESTEGCX')).toBeUndefined();
    expect(swift('TESTEGCX001')).toBeUndefined();
    expect(swift('TESTEGCX0')).toEqual([
      "swift_code: Enter the bank's 8 or 11 characters, such as NBEGEGCX.",
    ]);
  });

  it('sends the number without the spaces people group it with', () => {
    const body = toBankAccountBody({ ...account, number: 'EG38 0019-0005' });
    expect(body).toMatchObject({ number: 'EG3800190005', swift_code: null, currency_code: null });
  });
});

describe('papers and the photo', () => {
  it('leave out a paper the virus check refused', () => {
    expect(toCertificationValues(CERTIFICATE).file_ids.map((file) => file.fileId)).toEqual([
      'safety-scan',
    ]);
  });

  it('send the photo only when it changed', () => {
    const values = toEmployeeValues(HANA, 'Photo');
    expect(values.photo_file_id).toMatchObject([{ fileId: 'photo-1', name: 'Photo' }]);
    expect(toEmployeeBody(values, HANA)).not.toHaveProperty('photo_file_id');
    expect(toEmployeeBody({ ...values, photo_file_id: [] }, HANA).photo_file_id).toBeNull();
    const [old] = values.photo_file_id;
    const other: UploadItem = { ...old!, key: 'new', fileId: 'photo-2' };
    expect(toEmployeeBody({ ...values, photo_file_id: [other] }, HANA).photo_file_id).toBe(
      'photo-2',
    );
  });
});

describe('what onboarding sends', () => {
  const values = {
    employee: { ...EMPTY_EMPLOYEE, employee_code: 'E-LINA', joined_on: '2027-01-03' },
    contract: { ...EMPTY_CONTRACT, employment_type_id: 'type-1' },
    personal: { ...EMPTY_PERSONAL_DETAILS, personal_email: 'lina@example.test' },
    contacts: {
      emergency_contacts: [{ ...EMPTY_EMERGENCY_CONTACT, name: 'Omar', phone: '+20 100' }],
    },
  };

  it('has no personal part from somebody who may not record it', () => {
    const body = toOnboardingBody(values, false);
    expect(Object.keys(body)).toEqual(['employee', 'contract']);
    // It starts the day they join, which the API fills in.
    expect(body.contract).toMatchObject({ employment_type_id: 'type-1', starts_on: null });
    expect(body.contract).not.toHaveProperty('ended_on');
  });

  it('records no details when none were filled in', () => {
    expect(toOnboardingBody(values, true).personal_details).toMatchObject({
      personal_email: 'lina@example.test',
    });
    const empty = { ...values, personal: EMPTY_PERSONAL_DETAILS };
    expect(toOnboardingBody(empty, true).personal_details).toBeNull();
    expect(toOnboardingBody(empty, true).emergency_contacts).toHaveLength(1);
  });
});
