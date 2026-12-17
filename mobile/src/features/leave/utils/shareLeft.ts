import type { LeaveBalance } from '../api/leaveApi';

/** How much of a balance is left, of what there was to take, from 0 to 1: only for drawing. */
export function shareLeft({ figures }: Pick<LeaveBalance, 'figures'>): number {
  const left = Math.max(Number(figures?.balance ?? 0), 0);
  const used = Math.max(Number(figures?.used ?? 0), 0);
  return left + used === 0 ? 0 : left / (left + used);
}
