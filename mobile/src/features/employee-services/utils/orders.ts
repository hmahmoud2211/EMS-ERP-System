import type { LifecycleStatus } from '@/constants/lifecycle';

import type { OrderStatus } from '../api/servicesApi';

/** Those that somebody still has to do something about. */
export const PENDING: readonly OrderStatus[] = ['open', 'in_progress'];
export const CLOSED: readonly OrderStatus[] = ['done', 'declined'];

/** An order nobody has taken is waiting; "open" is said of periods that still take entries. */
const LOOKS = {
  open: 'pending',
  in_progress: 'in_progress',
  done: 'done',
  declined: 'declined',
} as const satisfies Record<OrderStatus, LifecycleStatus>;

export const lookOf = (status: OrderStatus): LifecycleStatus => LOOKS[status];

export const isPending = (status: OrderStatus): boolean => PENDING.includes(status);

/** Past the day it was meant to be done by; both are calendar dates. */
export function isLate(
  order: { status: OrderStatus; due_on: string | null },
  today: string,
): boolean {
  return isPending(order.status) && order.due_on !== null && order.due_on < today;
}
