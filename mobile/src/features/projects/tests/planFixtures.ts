import { page } from '@tests/utils/fixtures';
import type { MockHandler } from '@tests/utils/mockTransport';

import type {
  MilestoneRead,
  PartRead,
  PaymentRead,
  TaskListItem,
  TaskRead,
  TaskStatus,
} from '../api/planApi';
import { MANAGER, member, ok, PROJECT_ROUTES } from './projectsFixtures';

// The plan of the synthetic project in `projectsFixtures` (Rule §25).

/** Whoever also plans the project. */
export const PLANNER = { ...MANAGER, 'projects.tasks.manage': 'organization' };

const LISTED: TaskListItem = {
  id: 't-1',
  task_no: 1,
  title: 'Draw the panels',
  status: 'todo',
  project: { id: 'p-1', number: 'PRJ-2026-00001', name: 'Pump station SCADA' },
  element_id: null,
  parent_id: null,
  priority: 'normal',
  starts_on: '2026-12-20',
  due_on: '2026-12-31',
  overdue: false,
  planned_hours: '12.50',
  assignees: [member().employee],
  depends_on_ids: [],
  version: 2,
  updated_at: '2026-12-15T08:00:00Z',
};

export const listedTask = (overrides: Partial<TaskListItem> = {}): TaskListItem => ({
  ...LISTED,
  ...overrides,
});

export const task = (overrides: Partial<TaskRead> = {}): TaskRead => ({
  ...LISTED,
  description: null,
  started_on: null,
  completed_on: null,
  status_reason: null,
  depends_on: [],
  needed_by: [],
  subtasks: [],
  can_manage: true,
  can_work: true,
  created_at: '2026-12-15T08:00:00Z',
  ...overrides,
});

export const milestone = (overrides: Partial<MilestoneRead> = {}): MilestoneRead => ({
  id: 'ms-1',
  name: 'Panels approved',
  due_on: '2027-01-10',
  reached_on: null,
  overdue: false,
  contract_milestone_id: null,
  version: 1,
  ...overrides,
});

export const PAYMENT: PaymentRead = {
  id: 'pay-1',
  title: 'On approval of the panels',
  due_on: '2027-01-15',
  amount: { amount: '250000.0000', currency: 'EGP' },
};

export const part = (overrides: Partial<PartRead> = {}): PartRead => ({
  id: 'w-1',
  code: '1',
  name: 'Design',
  parent_id: null,
  position: 1,
  version: 1,
  ...overrides,
});
export const DRAWINGS = part({ id: 'w-2', code: '1.1', name: 'Drawings', parent_id: 'w-1' });
export const SITE = part({ id: 'w-3', code: '2', name: 'Site work', position: 2 });

/** Those of these tasks that the request's status asks for, as the API filters them. */
export const tasksOf =
  (...all: TaskListItem[]): MockHandler =>
  ({ params }) => {
    const { status } = (params ?? {}) as { status?: TaskStatus | TaskStatus[] };
    const wanted = status === undefined ? null : [status].flat();
    return page(all.filter((each) => !wanted || wanted.includes(each.status)));
  };

export const PLAN_ROUTES = {
  ...PROJECT_ROUTES,
  'get /project-tasks': tasksOf(listedTask()),
  'get /project-tasks/mine': tasksOf(listedTask()),
  'get /project-tasks/t-1': ok(task()),
  'get /projects/p-1/wbs': ok({ items: [part(), DRAWINGS, SITE] }),
  'get /projects/p-1/milestones': ok({ items: [milestone()], contract_payments: [PAYMENT] }),
};
