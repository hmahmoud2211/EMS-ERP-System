import { apiClient, resourceApi, type Schema } from '@/api';

export type LeaveBalances = Schema<'LeaveBalances'>;
export type LeaveBalance = Schema<'LeaveBalance'>;
export type BalanceFigures = Schema<'BalanceFigures'>;
export type LedgerEntry = Schema<'LeaveLedgerEntryRead'>;
export type LeaveRequestItem = Schema<'LeaveRequestListItem'>;
export type LeaveRequestRead = Schema<'LeaveRequestRead'>;
export type LeavePreview = Schema<'LeavePreview'>;
export type LeaveEffect = Schema<'LeaveEffect'>;
export type LeavePreviewBody = Schema<'LeavePreviewRequest'>;
export type AwayEntry = Schema<'LeaveCalendarEntry'>;

/** Leave (D-107): asked for by an employee, or entered by HR. */
export const leaveRequestsApi = resourceApi<
  LeaveRequestItem,
  LeaveRequestRead,
  Schema<'LeaveRequestCreate'>,
  never
>('/leave-requests', '-starts_on');

// One's own, which need no permission. One of them is read like anybody's.
const own = resourceApi<LeaveRequestItem, never, never, never>('/me/leave-requests', '-starts_on');
export const ownLeaveRequestsApi = { list: own.list, get: leaveRequestsApi.get };

/** What a leave would come to. Nothing is kept, so asking again is harmless. */
export async function previewLeave(
  body: LeavePreviewBody,
  signal?: AbortSignal,
): Promise<LeavePreview> {
  const url = '/leave-requests/actions/preview';
  return (await apiClient.post<LeavePreview>(url, body, { signal })).data;
}

/** Leave entered for somebody else: it counts at once, with no approval. */
export async function enterLeave(
  body: Schema<'LeaveEntryCreate'>,
  headers: Record<string, string>,
): Promise<LeaveRequestRead> {
  return (await apiClient.post<LeaveRequestRead>('/leave-entries', body, { headers })).data;
}

/** The balances of the employees in reach; one of them by the employee's id. */
export const balancesApi = resourceApi<LeaveBalances, LeaveBalances, never, never>(
  '/leave-balances',
  'employee_code',
);

export async function fetchOwnBalances(signal?: AbortSignal): Promise<LeaveBalances> {
  return (await apiClient.get<LeaveBalances>('/me/leave-balances', { signal })).data;
}

/** The entries a balance is the sum of, the latest first. */
export const ledgerApi = resourceApi<LedgerEntry, never, never, never>(
  '/leave-ledger-entries',
  '-effective_on',
);
export const ownLedgerApi = resourceApi<LedgerEntry, never, never, never>(
  '/me/leave-ledger-entries',
  '-effective_on',
);

export async function adjustBalance(
  body: Schema<'LeaveAdjustmentCreate'>,
  headers: Record<string, string>,
): Promise<LedgerEntry> {
  return (await apiClient.post<LedgerEntry>('/leave-adjustments', body, { headers })).data;
}

/** Who is away, and when: never what for. */
export const leaveCalendarApi = resourceApi<AwayEntry, never, never, never>(
  '/leave-calendar',
  'starts_on',
);
