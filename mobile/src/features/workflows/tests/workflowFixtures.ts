import type {
  ApprovalCatalog,
  RequestTypeRead,
  StepRead,
  VersionRead,
  WorkflowRead,
} from '../api/workflowsApi';

const STAMPS = { created_at: '2026-01-01T12:00:00Z', updated_at: '2026-01-01T12:00:00Z' };

/** Synthetic approval set-up (Rule §25). */
export const WORKFLOW: WorkflowRead = {
  id: 'trips',
  code: 'trips',
  name_en: 'Trips (synthetic)',
  name_ar: null,
  entity_type: 'approvals.generic_request',
  active: true,
  cancellable_in_review: true,
  version: 4,
  ...STAMPS,
};

export function syntheticStep(id: string, overrides: Partial<StepRead> = {}): StepRead {
  return {
    id,
    step_order: 1,
    parallel_mode: 'all',
    name_en: id,
    name_ar: null,
    resolver_type: 'direct_manager',
    resolver_config: {},
    approver: null,
    condition: null,
    sla_hours: null,
    escalation_action: 'none',
    ...overrides,
  };
}

export const DRAFT: VersionRead = {
  id: 'v2',
  workflow_definition_id: 'trips',
  version_no: 2,
  status: 'draft',
  published_at: null,
  published_by_id: null,
  created_at: STAMPS.created_at,
  steps: [
    syntheticStep('manager', { name_en: 'Manager approval', sla_hours: 24 }),
    syntheticStep('finance', {
      step_order: 2,
      name_en: 'Finance approval',
      resolver_type: 'role_in_scope',
      resolver_config: { role: 'finance_manager', scope: 'branch' },
      condition: { field: 'amount', op: 'gte', value: '50000', currency: 'EGP' },
    }),
  ],
};

export const PUBLISHED: VersionRead = {
  ...DRAFT,
  id: 'v1',
  version_no: 1,
  status: 'published',
  published_at: '2026-02-01T09:00:00Z',
};

export const CATALOG: ApprovalCatalog = {
  entity_types: [
    {
      entity_type: 'approvals.generic_request',
      facts: [
        { name: 'amount', kind: 'decimal', choices: [] },
        { name: 'currency_code', kind: 'string', choices: [] },
        { name: 'requester_branch_id', kind: 'uuid', choices: [] },
        { name: 'requester_department_id', kind: 'uuid', choices: [] },
        { name: 'request_type', kind: 'string', choices: [] },
      ],
    },
    {
      entity_type: 'documents.document',
      facts: [
        { name: 'amount', kind: 'decimal', choices: [] },
        { name: 'confidentiality', kind: 'choice', choices: ['internal', 'restricted'] },
      ],
    },
  ],
  resolvers: [
    { code: 'direct_manager', config_schema: {} },
    { code: 'manager_level', config_schema: { required: ['level'] } },
    { code: 'role_in_scope', config_schema: { required: ['role'] } },
    { code: 'specific_user', config_schema: { required: ['user_id'] } },
    // Synthetic ones a module might add: the app offers the one that needs no settings.
    { code: 'projects.project_manager', config_schema: {} },
    { code: 'projects.by_budget', config_schema: { required: ['limit'] } },
  ],
  roles: [{ id: 'r1', code: 'finance_manager', name_en: 'Finance manager', name_ar: null }],
};

export const TRIP_TYPE: RequestTypeRead = {
  id: 'trip',
  code: 'business_trip',
  name_en: 'Business trip (synthetic)',
  name_ar: null,
  description_en: 'Travel for work',
  description_ar: null,
  icon: 'earth',
  entity_type: 'approvals.generic_request',
  form_definition_id: 'trip-form',
  workflow_definition_id: 'trips',
  department_id: null,
  display_order: 10,
  active: true,
  version: 2,
  ...STAMPS,
};
