import type { Schema } from '@/api';

import { syntheticUser } from './bootstrap';

type Status = Schema<'InstanceStatus'>;

export const INSTANCE = '/workflow-instances/inst-1';

/** The latest approval as a record of another module names it. */
export const RECORD_APPROVAL = {
  workflow_instance_id: 'inst-1',
  status: 'in_review',
  current_step_order: 1,
  submitted_at: '2026-12-16T08:00:00Z',
  completed_at: null,
} as const;

/** The same approval in full: the signed-in test user asked, unless `requester` says who did. */
export function syntheticApproval(
  status: Status,
  overrides: Partial<Schema<'InstanceRead'>> & { requesterId?: string } = {},
): Schema<'InstanceRead'> {
  const { requesterId = syntheticUser().id, ...rest } = overrides;
  return {
    id: 'inst-1',
    workflow_definition_id: 'wf-1',
    workflow_name_en: 'Attendance',
    workflow_name_ar: null,
    workflow_version_id: 'wfv-1',
    entity_type: 'attendance.correction',
    entity_id: 'c-1',
    reference: 'COR-2026-0001',
    status,
    requester: {
      id: requesterId,
      email: 'test.user@ems-demo.example',
      display_name: 'Test User (synthetic)',
    },
    prepared_by_user_id: null,
    current_step_order: 1,
    cancellable_in_review: true,
    amount: null,
    submitted_at: '2026-12-16T08:00:00Z',
    completed_at: null,
    tasks: [],
    actions: [],
    generic_request: null,
    ...rest,
  };
}
