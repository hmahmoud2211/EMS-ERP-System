import type { ApprovalStatus, RequestStatus, TaskStatus } from '../api/approvalsApi';

// The statuses each list can be narrowed to, in the order a record goes through them.
export const REQUEST_FILTERS: readonly RequestStatus[] = [
  'draft',
  'in_review',
  'returned',
  'approved',
  'rejected',
  'cancelled',
];
export const TASK_FILTERS: readonly TaskStatus[] = ['pending', 'approved', 'rejected', 'returned'];
export const APPROVAL_FILTERS: readonly ApprovalStatus[] = [
  'in_review',
  'returned',
  'approved',
  'rejected',
  'cancelled',
];

/** A request its requester may still change and submit. */
export function isEditable(status: RequestStatus): boolean {
  return status === 'draft' || status === 'returned';
}

/** Whether a decision is late: still waiting after the time its step allows. */
export function isOverdue(task: { status: TaskStatus; due_at: string | null }, now: Date): boolean {
  return task.status === 'pending' && task.due_at !== null && new Date(task.due_at) < now;
}
