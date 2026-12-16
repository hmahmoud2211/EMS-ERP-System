import { addDays } from '@/utils/zonedTime';

import type { CertificationRead, ContractRead } from '../api/profileApi';

export type ContractStatus = 'upcoming' | 'running' | 'ends_soon' | 'ended';

/**
 * Where a contract stands on `today`, a calendar date (`YYYY-MM-DD`): its last day is the end it
 * was given, or the earlier one it came to. It ends soon once HR's reminder is due.
 */
export function contractStatus(
  contract: Pick<ContractRead, 'starts_on' | 'ends_on' | 'ended_on' | 'remind_days_before'>,
  today: string,
): ContractStatus {
  const last = contract.ended_on ?? contract.ends_on;
  if (contract.starts_on > today) return 'upcoming';
  if (last !== null && last < today) return 'ended';
  if (last !== null && last <= addDays(today, contract.remind_days_before)) return 'ends_soon';
  return 'running';
}

/** Whether a certificate needs attention on `today`: it ran out, or its reminder is due. */
export function certificateStatus(
  certificate: Pick<CertificationRead, 'expires_on' | 'remind_days_before'>,
  today: string,
): 'expired' | 'expires_soon' | null {
  const { expires_on: last, remind_days_before: days } = certificate;
  if (last === null) return null;
  if (last < today) return 'expired';
  return last <= addDays(today, days) ? 'expires_soon' : null;
}
