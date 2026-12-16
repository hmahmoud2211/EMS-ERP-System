import type { Schema } from '@/api';
import { syntheticBootstrap, syntheticUser } from '@tests/utils/bootstrap';
import type { MockAnswer } from '@tests/utils/mockTransport';

const summary = (id: string) => ({
  id,
  code: id.toUpperCase(),
  name_en: `${id[0]?.toUpperCase()}${id.slice(1)} (synthetic)`,
  name_ar: null,
});

/** A synthetic employee record (Rule §25), named after its id. */
export function syntheticEmployee(
  id: string,
  overrides: Partial<Schema<'EmployeeRead'>> = {},
): Schema<'EmployeeRead'> {
  return {
    id,
    employee_code: `E-${id.toUpperCase()}`,
    full_name_en: `${id[0]?.toUpperCase()}${id.slice(1)} (synthetic)`,
    full_name_ar: null,
    work_email: `${id}@example.test`,
    work_phone: null,
    branch: summary('cairo'),
    department: summary('scada'),
    team: null,
    job_position: { id: 'engineer', code: 'ENG', title_en: 'Engineer', title_ar: null },
    manager: null,
    user_id: null,
    photo_file_id: null,
    is_department_head: false,
    is_team_lead: false,
    joined_on: '2025-09-01',
    left_on: null,
    status: 'active',
    version: 6,
    created_at: '2025-09-01T08:00:00Z',
    updated_at: '2025-09-01T08:00:00Z',
    ...overrides,
  };
}

/** The directory's view of the same employee: basic fields, and the account to choose. */
export function directoryEntry(employee: Schema<'EmployeeRead'>): Schema<'DirectoryEntry'> {
  const { id, user_id, full_name_en, full_name_ar, work_email, work_phone } = employee;
  const { photo_file_id, department, job_position } = employee;
  return {
    id,
    user_id,
    photo_file_id,
    full_name_en,
    full_name_ar,
    work_email,
    work_phone,
    department,
    job_position,
  };
}

/** A bootstrap with the employees module switched on (`module.employees`). */
export function employeesBootstrap(permissions: Record<string, string>): MockAnswer {
  const data = syntheticBootstrap({
    permissions,
    modules: ['employees'],
    feature_flags: { 'module.employees': true },
    user: syntheticUser(),
  });
  return { status: 200, data };
}

export { summary as structureSummary };
