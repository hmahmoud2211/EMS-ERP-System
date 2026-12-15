import { adminBootstrap } from '@tests/utils/fixtures';

import type {
  ApprovalAction,
  ApprovalRead,
  ApprovalSummary,
  CatalogEntry,
  CatalogForm,
  DelegationRead,
  RequestListItem,
  RequestRead,
  TaskListItem,
  TaskRead,
} from '../api/approvalsApi';

// Synthetic requests and approvals as the API returns them (Rule §25: no real people).
export const ME = {
  id: '00000000-0000-4000-8000-0000000000aa',
  email: 'test.user@ems-demo.example',
  display_name: 'Test User (synthetic)',
};
export const DANA = { id: 'u-dana', email: 'dana@example.test', display_name: 'Dana (synthetic)' };
export const OMAR = { id: 'u-omar', email: 'omar@example.test', display_name: 'Omar (synthetic)' };

export const EMPLOYEE_GRANTS = {
  'approvals.requests.create': 'organization',
  'approvals.tasks.act': 'organization',
  'employees.directory.view': 'organization',
  'organizations.view': 'organization',
};
export const EMPLOYEE = adminBootstrap(EMPLOYEE_GRANTS, ['approvals']);

export const TRIP_TYPE = {
  id: 'type-trip',
  code: 'TRIP',
  name_en: 'Business trip',
  name_ar: 'رحلة عمل',
  icon: 'airplane',
};

export const CATALOG: CatalogEntry[] = [
  {
    ...TRIP_TYPE,
    description_en: 'Travel for a project',
    description_ar: null,
    entity_type: 'approvals.generic_request',
  },
  {
    id: 'type-badge',
    code: 'BADGE',
    name_en: 'New badge',
    name_ar: null,
    icon: null,
    description_en: null,
    description_ar: null,
    entity_type: 'approvals.generic_request',
  },
];

const TRIP_SECTIONS = [
  {
    key: 'trip',
    title_en: 'Trip',
    title_ar: 'الرحلة',
    fields: [
      { key: 'destination', type: 'text', label_en: 'Destination', required: true },
      {
        key: 'budget',
        type: 'currency',
        label_en: 'Budget',
        currencies: ['EGP', 'USD'],
        is_amount: true,
      },
      { key: 'traveller', type: 'employee', label_en: 'Traveller' },
      {
        key: 'reason',
        type: 'select',
        label_en: 'Reason',
        options: [
          { value: 'site', label_en: 'Site visit' },
          { value: 'fair', label_en: 'Trade fair' },
        ],
      },
      { key: 'urgent', type: 'switch', label_en: 'Urgent' },
      {
        key: 'why',
        type: 'text',
        label_en: 'Why is it urgent?',
        visible_when: { field: 'urgent', op: 'eq', value: true },
      },
    ],
  },
] as unknown as CatalogForm['sections'];

export const TRIP_FORM: CatalogForm = {
  ...CATALOG[0]!,
  form_version_id: 'form-1',
  sections: TRIP_SECTIONS,
};

const LISTED: RequestListItem = {
  id: 'req-1',
  number: 'REQ-2026-0001',
  request_type: TRIP_TYPE,
  status: 'in_review',
  amount: { amount: '1500.5000', currency: 'EGP' },
  submitted_at: '2026-12-14T09:00:00Z',
  created_at: '2026-12-13T09:00:00Z',
  updated_at: '2026-12-14T09:00:00Z',
};

export function syntheticRequest(overrides: Partial<RequestRead> = {}): RequestRead {
  return {
    ...LISTED,
    values: {
      destination: 'Aswan',
      budget: { amount: '1500.5000', currency: 'EGP' },
      traveller: 'emp-dana',
      reason: 'site',
      urgent: false,
    },
    form: { id: 'form-1', version_no: 1, sections: TRIP_SECTIONS },
    names: { 'emp-dana': { name_en: 'Dana Adel (synthetic)', name_ar: null } },
    files: [],
    approval: {
      workflow_instance_id: 'inst-1',
      status: 'in_review',
      current_step_order: 1,
      submitted_at: '2026-12-14T09:00:00Z',
      completed_at: null,
    },
    version: 4,
    ...overrides,
  };
}

export const DRAFT = syntheticRequest({
  status: 'draft',
  number: null,
  submitted_at: null,
  approval: null,
  version: 1,
});

export function listed(request: RequestRead): RequestListItem {
  const { id, number, request_type, status, amount, submitted_at, created_at, updated_at } =
    request;
  return { id, number, request_type, status, amount, submitted_at, created_at, updated_at };
}

export const INSTANCE: ApprovalSummary = {
  id: 'inst-1',
  workflow_definition_id: 'wf-1',
  workflow_name_en: 'Trip approval',
  workflow_name_ar: 'اعتماد الرحلات',
  workflow_version_id: 'wfv-1',
  entity_type: 'approvals.generic_request',
  entity_id: 'req-1',
  reference: 'REQ-2026-0001',
  status: 'in_review',
  requester: DANA,
  prepared_by_user_id: null,
  current_step_order: 1,
  cancellable_in_review: true,
  amount: { amount: '1500.5000', currency: 'EGP' },
  submitted_at: '2026-12-14T09:00:00Z',
  completed_at: null,
};

export function syntheticAction(overrides: Partial<ApprovalAction> = {}): ApprovalAction {
  return {
    id: 'act-1',
    action: 'submit',
    workflow_task_id: null,
    actor: DANA,
    on_behalf_of: null,
    target: null,
    comment: null,
    occurred_at: '2026-12-14T09:00:00Z',
    ...overrides,
  };
}

export const TASK: TaskListItem = {
  id: 'task-1',
  status: 'pending',
  workflow_step_id: 'step-1',
  step_order: 1,
  step_name_en: 'Manager',
  step_name_ar: null,
  assignee: ME,
  delegated_from: null,
  due_at: '2099-01-01T09:00:00Z',
  acted_at: null,
  escalated_at: null,
  on_behalf_of: null,
  instance: INSTANCE,
};

const { values, form, names, files } = syntheticRequest();
export const TASK_DETAIL: TaskRead = {
  ...TASK,
  actions: [syntheticAction()],
  generic_request: {
    id: 'req-1',
    number: 'REQ-2026-0001',
    request_type: TRIP_TYPE,
    values,
    form,
    names,
    files,
  },
};

export const APPROVAL: ApprovalRead = {
  ...INSTANCE,
  tasks: [{ ...TASK, assignee: OMAR }],
  actions: [
    syntheticAction(),
    syntheticAction({ id: 'act-2', action: 'comment', actor: OMAR, comment: 'Which site?' }),
  ],
  generic_request: TASK_DETAIL.generic_request,
};

export const DELEGATION: DelegationRead = {
  id: 'del-1',
  delegator: ME,
  delegate: OMAR,
  starts_at: '2026-01-01T00:00:00Z',
  ends_at: '2099-01-01T00:00:00Z',
  revoked_at: null,
  request_type: TRIP_TYPE,
  created_by_id: ME.id,
  created_at: '2026-01-01T00:00:00Z',
};
