import { apiClient, type ResourceApi, resourceApi, type Schema } from '@/api';

import type { EmployeeRead } from './employeesApi';

export type ContractRead = Schema<'ContractRead'>;
export type ContractCreate = Schema<'ContractCreate'>;
export type PersonalDetailsRead = Schema<'PersonalDetailsRead'>;
export type PersonalDetailsInput = Schema<'PersonalDetailsInput'>;
export type EmergencyContactRead = Schema<'EmergencyContactRead'>;
export type EmergencyContactCreate = Schema<'EmergencyContactCreate'>;
export type BankAccountRead = Schema<'BankAccountRead'>;
export type BankAccountCreate = Schema<'BankAccountCreate'>;
export type QualificationRead = Schema<'QualificationRead'>;
export type QualificationCreate = Schema<'QualificationCreate'>;
export type CertificationRead = Schema<'CertificationRead'>;
export type CertificationCreate = Schema<'CertificationCreate'>;
export type ExperienceRead = Schema<'ExperienceRead'>;
export type ExperienceCreate = Schema<'ExperienceCreate'>;
export type EmployeeSkillRead = Schema<'EmployeeSkillRead'>;
export type EmployeeSkillCreate = Schema<'EmployeeSkillCreate'>;
export type OwnProfileRead = Schema<'OwnProfileRead'>;
export type OnboardingCreate = Schema<'OnboardingCreate'>;

const OWN = '/me/employee-profile';
const ofEmployee = (id: string, part: string) => `/employees/${encodeURIComponent(id)}/${part}`;

/** One kind of the profile's parts, such as the contracts: a short list that comes whole. */
export interface PartApi<Read, Create, Update> extends Pick<
  ResourceApi<Read, Read, Create, Update>,
  'create' | 'update' | 'remove' | 'act'
> {
  all: (signal?: AbortSignal) => Promise<Read[]>;
}

function partApi<Read, Create, Update>(path: string): PartApi<Read, Create, Update> {
  return {
    ...resourceApi<Read, Read, Create, Update>(path),
    async all(signal) {
      const { data } = await apiClient.get<{ items: Read[] }>(path, { signal });
      return data.items;
    },
  };
}

// The parts of an employee's HR record (D-100, D-101), each behind its own permission. Used only
// through this feature's hooks (Rule §8).
export const contractsApi = (employeeId: string) =>
  partApi<ContractRead, ContractCreate, Schema<'ContractUpdate'>>(
    ofEmployee(employeeId, 'contracts'),
  );

export const bankAccountsApi = (employeeId: string) =>
  partApi<BankAccountRead, BankAccountCreate, Schema<'BankAccountUpdate'>>(
    ofEmployee(employeeId, 'bank-accounts'),
  );

export const qualificationsApi = (employeeId: string) =>
  partApi<QualificationRead, QualificationCreate, Schema<'QualificationUpdate'>>(
    ofEmployee(employeeId, 'qualifications'),
  );

export const certificationsApi = (employeeId: string) =>
  partApi<CertificationRead, CertificationCreate, Schema<'CertificationUpdate'>>(
    ofEmployee(employeeId, 'certifications'),
  );

export const experiencesApi = (employeeId: string) =>
  partApi<ExperienceRead, ExperienceCreate, Schema<'ExperienceUpdate'>>(
    ofEmployee(employeeId, 'experiences'),
  );

export const employeeSkillsApi = (employeeId: string) =>
  partApi<EmployeeSkillRead, EmployeeSkillCreate, Schema<'EmployeeSkillUpdate'>>(
    ofEmployee(employeeId, 'skills'),
  );

/** An employee's emergency contacts; with null, the user's own. */
export const emergencyContactsApi = (employeeId: string | null) =>
  partApi<EmergencyContactRead, EmergencyContactCreate, Schema<'EmergencyContactUpdate'>>(
    employeeId === null
      ? `${OWN}/emergency-contacts`
      : ofEmployee(employeeId, 'emergency-contacts'),
  );

/** What the profile has one of, what is shown only when asked for, and the user's own. */
export const profileApi = {
  async personalDetails(employeeId: string, signal?: AbortSignal): Promise<PersonalDetailsRead> {
    const url = ofEmployee(employeeId, 'personal-details');
    const { data } = await apiClient.get<PersonalDetailsRead>(url, { signal });
    return data;
  },
  async updatePersonalDetails(
    employeeId: string,
    body: Schema<'PersonalDetailsUpdate'>,
  ): Promise<PersonalDetailsRead> {
    const url = ofEmployee(employeeId, 'personal-details');
    const { data } = await apiClient.patch<PersonalDetailsRead>(url, body);
    return data;
  },
  /** The number in full; the API records each time it is read. */
  async nationalId(employeeId: string): Promise<string | null> {
    const url = ofEmployee(employeeId, 'national-id');
    const { data } = await apiClient.get<Schema<'NationalIdRead'>>(url);
    return data.national_id;
  },
  /** The same for a bank account's number. */
  async accountNumber(employeeId: string, accountId: string): Promise<string> {
    const url = ofEmployee(employeeId, `bank-accounts/${encodeURIComponent(accountId)}/number`);
    const { data } = await apiClient.get<Schema<'BankAccountNumberRead'>>(url);
    return data.number;
  },
  /** A new employee with their first contract, and perhaps the rest, all or nothing. */
  async onboard(body: OnboardingCreate, headers?: Record<string, string>): Promise<EmployeeRead> {
    const url = '/employee-onboardings';
    const { data } = await apiClient.post<EmployeeRead>(url, body, { headers });
    return data;
  },
  /** The user's own record, whole; `404` when their account is no employee's. */
  async own(signal?: AbortSignal): Promise<OwnProfileRead> {
    const { data } = await apiClient.get<OwnProfileRead>(OWN, { signal });
    return data;
  },
  async updateOwnContactDetails(
    body: Schema<'ContactDetailsUpdate'>,
  ): Promise<PersonalDetailsRead> {
    const { data } = await apiClient.patch<PersonalDetailsRead>(`${OWN}/contact-details`, body);
    return data;
  },
};
