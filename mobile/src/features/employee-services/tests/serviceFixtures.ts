import { syntheticBootstrap, syntheticUser } from '@tests/utils/bootstrap';
import type { MockAnswer } from '@tests/utils/mockTransport';

import type { OfferedService, OrderRead, OwnOrder, ServiceRead } from '../api/servicesApi';

// Synthetic services of a synthetic company (Rule §25), read in Cairo on 16 December 2026.
export const NOW = new Date('2026-12-16T09:00:00Z');
const STAMPS = { created_at: '2026-12-13T08:00:00Z', updated_at: '2026-12-13T08:00:00Z' };

export const ME = {
  id: syntheticUser().id,
  email: 'test.user@ems-demo.example',
  display_name: 'Test User (synthetic)',
};
export const DANA = { id: 'u-dana', email: 'dana@example.test', display_name: 'Dana (synthetic)' };
export const OMAR = { id: 'u-omar', email: 'omar@example.test', display_name: 'Omar (synthetic)' };

export const HR = {
  id: 'd-hr',
  code: 'HR',
  name_en: 'Human resources',
  name_ar: 'الموارد البشرية',
  status: 'active' as const,
};

export const WORKER_GRANTS = {
  'employee_services.view': 'department',
  'employee_services.requests.fulfil': 'department',
};
export const MANAGER_GRANTS = {
  'employee_services.view': 'organization',
  'employee_services.requests.fulfil': 'organization',
  'employee_services.catalogue.manage': 'organization',
  'approvals.workflows.view': 'organization',
  'organizations.view': 'organization',
};

const MODULES = ['employee_services', 'approvals', 'employees', 'attendance', 'organizations'];

/** An employee in Cairo, with these grants beside asking for things. */
export function employee(
  permissions: Record<string, string> = {},
  without: readonly string[] = [],
  asking: Record<string, string> = { 'approvals.requests.create': 'own' },
): MockAnswer {
  const modules = MODULES.filter((id) => !without.includes(id));
  return {
    status: 200,
    data: syntheticBootstrap({
      permissions: { ...asking, ...permissions },
      modules,
      feature_flags: Object.fromEntries(modules.map((id) => [`module.${id}`, true])),
      user: syntheticUser({ timezone: 'Africa/Cairo' }),
    }),
  };
}

export const LETTER: OfferedService = {
  id: 's-letter',
  category: 'documents',
  target_days: 2,
  request_type: {
    id: 't-letter',
    code: 'employment_letter',
    name_en: 'Employment letter',
    name_ar: 'خطاب عمل',
    icon: 'bank-outline',
  },
};
export const LAPTOP: OfferedService = {
  id: 's-laptop',
  category: 'equipment',
  target_days: null,
  request_type: {
    id: 't-laptop',
    code: 'laptop',
    name_en: 'Laptop',
    name_ar: null,
    // Set elsewhere, and unknown to the app.
    icon: 'not-an-icon',
  },
};

const summary = ({ id, category, request_type }: OfferedService) => ({
  id,
  category,
  request_type,
});

export const LETTER_SERVICE: ServiceRead = {
  ...LETTER,
  department: HR,
  active: true,
  version: 3,
  ...STAMPS,
};

export function ownOrder(overrides: Partial<OwnOrder> = {}): OwnOrder {
  return {
    id: 'o-1',
    number: 'REQ-2026-0001',
    generic_request_id: 'req-1',
    service: summary(LETTER),
    department: HR,
    status: 'open',
    assignee: null,
    due_on: '2026-12-18',
    closed_at: null,
    version: 1,
    ...STAMPS,
    note: null,
    files: [],
    ...overrides,
  };
}

export function order(overrides: Partial<OrderRead> = {}): OrderRead {
  return {
    ...ownOrder(),
    requester: DANA,
    request: {
      id: 'req-1',
      number: 'REQ-2026-0001',
      request_type: LETTER.request_type,
      values: { to: 'Synthetic Bank' },
      form: {
        id: 'form-1',
        version_no: 1,
        sections: [
          {
            key: 'letter',
            title_en: 'Letter',
            title_ar: null,
            fields: [{ key: 'to', type: 'text', label_en: 'Addressed to' }],
          },
        ],
      } as unknown as OrderRead['request']['form'],
      names: {},
      files: [],
    },
    can_fulfil: true,
    ...overrides,
  };
}
