import type { Schema } from '@/api';
import { syntheticFile } from '@tests/utils/files';
import type { MockAnswer, MockHandler } from '@tests/utils/mockTransport';

import { syntheticEmployee } from './employeeFixtures';

// One synthetic employee's HR record (Rule §25): made-up people, numbers, and dates.
const AT = '2026-01-05T08:00:00Z';
const part = (id: string, version: number) => ({
  id,
  employee_id: 'hana',
  version,
  created_at: AT,
  updated_at: AT,
});
const PERMANENT = { id: 'type-1', code: 'PERM', name_en: 'Permanent', name_ar: null };
const FIXED = { id: 'type-2', code: 'FIXED', name_en: 'Fixed term', name_ar: null };

export const HANA = syntheticEmployee('hana', {
  full_name_en: 'Hana Adel (synthetic)',
  photo_file_id: 'photo-1',
});

/** Open-ended, since she joined; its paper was scanned. */
export const CONTRACT: Schema<'ContractRead'> = {
  ...part('contract-1', 2),
  employment_type: PERMANENT,
  reference: 'C-2025-7',
  starts_on: '2025-09-01',
  ends_on: null,
  ended_on: null,
  probation_ends_on: '2025-11-30',
  notice_days: 60,
  remind_days_before: 30,
  files: [syntheticFile('contract-scan')],
};
/** The one before, which ran out long ago. */
export const OLD_CONTRACT: Schema<'ContractRead'> = {
  ...part('contract-0', 1),
  employment_type: FIXED,
  reference: null,
  starts_on: '2020-01-01',
  ends_on: '2020-12-31',
  ended_on: null,
  probation_ends_on: null,
  notice_days: null,
  remind_days_before: 30,
  files: [],
};

export const DETAILS: Schema<'PersonalDetailsRead'> = {
  has_national_id: true,
  date_of_birth: '1994-04-12',
  gender: 'female',
  marital_status: null,
  nationality_code: 'EG',
  personal_email: 'hana.private@example.test',
  personal_phone: '+20 100 000 0001',
  home_address: null,
  version: 4,
  updated_at: AT,
};
export const CONTACT: Schema<'EmergencyContactRead'> = {
  ...part('contact-1', 3),
  name: 'Adel (synthetic)',
  relationship: 'parent',
  phone: '+20 100 000 0002',
  other_phone: null,
};

export const PAID_TO: Schema<'BankAccountRead'> = {
  ...part('bank-1', 5),
  bank_name: 'First Bank (synthetic)',
  holder_name: 'Hana Adel',
  number_type: 'iban',
  number_ending: '0002',
  swift_code: 'TESTEGCX',
  currency_code: 'EGP',
  is_primary: true,
};
export const SPARE: Schema<'BankAccountRead'> = {
  ...PAID_TO,
  ...part('bank-2', 6),
  bank_name: 'Second Bank (synthetic)',
  number_type: 'local',
  number_ending: null,
  swift_code: null,
  currency_code: null,
  is_primary: false,
};

export const DEGREE: Schema<'QualificationRead'> = {
  ...part('degree-1', 7),
  level: 'bachelor',
  title: 'BSc Electrical Engineering',
  institution: 'Synthetic University',
  completed_year: 2016,
  files: [],
};
export const CERTIFICATE: Schema<'CertificationRead'> = {
  ...part('certificate-1', 8),
  name: 'Site safety (synthetic)',
  issuer: null,
  credential_number: 'S-100',
  issued_on: '2019-05-01',
  expires_on: '2021-05-01',
  remind_days_before: 45,
  files: [syntheticFile('safety-card', { status: 'rejected' }), syntheticFile('safety-scan')],
};
export const JOB: Schema<'ExperienceRead'> = {
  ...part('job-1', 9),
  employer: 'Synthetic Pumps',
  job_title: 'Junior engineer',
  starts_on: '2016-09-01',
  ends_on: null,
  summary: null,
};
export const SKILL: Schema<'EmployeeSkillRead'> = {
  ...part('has-skill-1', 10),
  skill: { id: 'skill-1', code: 'PLC', kind: 'skill', name_en: 'PLC programming', name_ar: null },
  level: 'advanced',
};

/** Her whole record, as she has it herself. */
export const OWN_PROFILE: Schema<'OwnProfileRead'> = {
  employee: HANA,
  personal_details: DETAILS,
  emergency_contacts: [CONTACT],
  contracts: [CONTRACT, OLD_CONTRACT],
  bank_accounts: [PAID_TO, SPARE],
  qualifications: [DEGREE],
  certifications: [CERTIFICATE],
  experiences: [JOB],
  skills: [SKILL],
};

export const ok = (data: unknown): MockAnswer => ({ status: 200, data });
export const created = (data: unknown): MockAnswer => ({ status: 201, data });
const whole = (items: readonly unknown[]) => ok({ items });

/** The API's side of her HR record, part by part. */
export const profileRoutes: Record<string, MockAnswer | MockHandler> = {
  'get /employees/hana': ok(HANA),
  'get /employees/hana/contracts': whole([CONTRACT, OLD_CONTRACT]),
  'get /employees/hana/personal-details': ok(DETAILS),
  'get /employees/hana/emergency-contacts': whole([CONTACT]),
  'get /employees/hana/bank-accounts': whole([PAID_TO, SPARE]),
  'get /employees/hana/qualifications': whole([DEGREE]),
  'get /employees/hana/certifications': whole([CERTIFICATE]),
  'get /employees/hana/experiences': whole([JOB]),
  'get /employees/hana/skills': whole([SKILL]),
};

const everyone = (permissions: readonly string[]) =>
  Object.fromEntries(permissions.map((permission) => [permission, 'organization']));

/** What an HR manager has for the profile (PERMISSIONS §7). */
export const HR_GRANTS = everyone([
  'employees.view',
  'employees.create',
  'employees.update',
  'employees.contracts.view',
  'employees.contracts.manage',
  'employees.personal_details.view',
  'employees.personal_details.manage',
  'employees.national_id.view',
  'employees.bank_accounts.view',
  'employees.bank_accounts.manage',
  'employees.employment_types.manage',
  'employees.skills.manage',
]);
/** HR with only the parts named, to see what each opens. */
export const grants = (...permissions: string[]) =>
  everyone(['employees.view', ...permissions.map((permission) => `employees.${permission}`)]);
