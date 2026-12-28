import { syntheticBootstrap, syntheticUser } from '@tests/utils/bootstrap';
import { page } from '@tests/utils/fixtures';
import type { MockAnswer } from '@tests/utils/mockTransport';

import type { CategoryRead, MemberRead, ProjectListItem, ProjectRead } from '../api/projectsApi';

// A synthetic project for a synthetic water company (Rule §25), read in Cairo on 20 December 2026.
export const NOW = new Date('2026-12-20T09:00:00Z');
const STAMPS = { created_at: '2026-12-15T08:00:00Z', updated_at: '2026-12-15T08:00:00Z' };

export const ok = (data: unknown): MockAnswer => ({ status: 200, data });
export const added = (data: unknown): MockAnswer => ({ status: 201, data });

const MODULES = ['projects', 'contracts', 'crm', 'employees', 'documents', 'organizations'];

/** Over the organization's projects: the projects director (PERMISSIONS §6.3). */
export const MANAGER: Record<string, string> = {
  'projects.view': 'organization',
  'projects.create': 'organization',
  'projects.update': 'organization',
  'projects.delete': 'organization',
  'projects.members.manage': 'organization',
  'projects.costs.view': 'organization',
  'projects.categories.manage': 'organization',
  'contracts.view': 'organization',
  'crm.view': 'organization',
  'documents.view': 'organization',
  'organizations.view': 'organization',
  'employees.directory.view': 'organization',
};
/** Those they work on, read only: any employee. */
export const MEMBER: Record<string, string> = { 'projects.view': 'project' };

/** Somebody in Cairo with these grants. */
export const person = (permissions: Record<string, string> = MANAGER): MockAnswer => ({
  status: 200,
  data: syntheticBootstrap({
    permissions,
    modules: MODULES,
    feature_flags: Object.fromEntries(MODULES.map((id) => [`module.${id}`, true])),
    user: syntheticUser({ timezone: 'Africa/Cairo' }),
  }),
});

export const WATER = {
  id: 'c-1',
  number: 'CUS-00001',
  kind: 'company' as const,
  name_en: 'Delta Water',
  name_ar: 'مياه الدلتا',
};
const SCADA = { id: 'cat-1', code: 'SCADA', name_en: 'SCADA systems', name_ar: null };
const AUTOMATION = { id: 'd-1', code: 'AUT', name_en: 'Automation', name_ar: null };

const LISTED: ProjectListItem = {
  id: 'p-1',
  number: 'PRJ-2026-00001',
  name: 'Pump station SCADA',
  status: 'planning',
  priority: 'high',
  completion_percent: 33,
  customer: WATER,
  category: SCADA,
  manager: { id: 'u-sara', email: 'sara@example.test', display_name: 'Sara (synthetic)' },
  starts_on: '2026-12-01',
  due_on: '2027-06-30',
  overdue: false,
  version: 3,
  ...STAMPS,
};

export const listed = (overrides: Partial<ProjectListItem> = {}): ProjectListItem => ({
  ...LISTED,
  ...overrides,
});

export const project = (overrides: Partial<ProjectRead> = {}): ProjectRead => ({
  ...LISTED,
  description: 'Synthetic: four pumps and their panels',
  contract: { id: 'k-1', number: 'CON-2026-00001', title: 'Pump station SCADA' },
  department: AUTOMATION,
  branch: null,
  location: 'Synthetic site, Cairo',
  started_on: null,
  completed_on: null,
  closed_on: null,
  cancelled_on: null,
  status_reason: null,
  member_count: 1,
  contract_value: { amount: '1000000.0000', currency: 'EGP' },
  can_update: true,
  can_delete: true,
  can_manage_members: true,
  can_plan: true,
  can_see_budget: true,
  can_see_costs: true,
  ...overrides,
});

export const OMAR = {
  id: 'e-omar',
  employee_code: 'EMP-0002',
  full_name_en: 'Omar (synthetic)',
  full_name_ar: null,
};

export const member = (overrides: Partial<MemberRead> = {}): MemberRead => ({
  id: 'm-1',
  employee: {
    id: 'e-lina',
    employee_code: 'EMP-0001',
    full_name_en: 'Lina (synthetic)',
    full_name_ar: null,
  },
  role: 'Site engineer',
  version: 2,
  created_at: STAMPS.created_at,
  ...overrides,
});

export const category = (overrides: Partial<CategoryRead> = {}): CategoryRead => ({
  ...SCADA,
  status: 'active',
  version: 1,
  ...STAMPS,
  ...overrides,
});

export const PROJECT_ROUTES: Record<string, MockAnswer> = {
  'get /projects': page([listed()]),
  'get /projects/p-1': ok(project()),
  'get /projects/p-1/members': ok({ items: [member()] }),
  'get /project-categories': page([category()]),
  'get /project-categories/cat-1': ok(category()),
  'get /departments': page([{ ...AUTOMATION, status: 'active' }]),
  'get /branches': page([]),
  'get /contracts': page([
    { id: 'k-1', number: 'CON-2026-00001', title: 'Pump station SCADA', status: 'active' },
  ]),
  'get /contracts/k-1': ok({
    id: 'k-1',
    number: 'CON-2026-00001',
    title: 'Pump station SCADA',
    status: 'active',
  }),
  'get /customers': page([{ ...WATER, status: 'active' }]),
  'get /employee-directory': page([{ ...OMAR, user_id: 'u-omar', department: AUTOMATION }]),
  'get /document-links': page([]),
};
