import type { Schema } from '@/api';

export type ImportColumn = Schema<'ImportColumn'>;

/** The headings of a file of employees, in the order the app suggests (D-112). */
export const EMPLOYEE_COLUMNS = [
  'employee_code',
  'full_name_en',
  'full_name_ar',
  'work_email',
  'work_phone',
  'branch',
  'department',
  'team',
  'job_position',
  'manager',
  'is_department_head',
  'is_team_lead',
  'joined_on',
] as const satisfies readonly ImportColumn[];

/** For whoever may record contracts: any of these in a row adds one. */
export const CONTRACT_COLUMNS = [
  'employment_type',
  'contract_reference',
  'contract_starts_on',
  'contract_ends_on',
  'probation_ends_on',
  'notice_days',
] as const satisfies readonly ImportColumn[];

export const REQUIRED_COLUMNS: readonly ImportColumn[] = [
  'employee_code',
  'branch',
  'department',
  'joined_on',
];
