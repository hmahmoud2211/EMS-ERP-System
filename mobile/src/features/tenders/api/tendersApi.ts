import { apiClient, resourceApi, type Schema } from '@/api';

export type TenderListItem = Schema<'TenderListItem'>;
export type TenderRead = Schema<'TenderRead'>;
export type TenderKind = Schema<'TenderKind'>;
export type TenderStatus = Schema<'TenderStatus'>;
export type TenderCreate = Schema<'TenderCreate'>;
export type TenderUpdate = Schema<'TenderUpdate'>;
export type DeadlineKind = Schema<'DeadlineKind'>;
export type DeadlineRead = Schema<'DeadlineRead'>;
export type DeadlineCreate = Schema<'DeadlineCreate'>;
export type DeadlineUpdate = Schema<'DeadlineUpdate'>;
export type UpcomingDeadline = Schema<'UpcomingDeadline'>;

const deadline = (tenderId: string, deadlineId?: string) =>
  `/tenders/${encodeURIComponent(tenderId)}/deadlines${
    deadlineId ? `/${encodeURIComponent(deadlineId)}` : ''
  }`;

/** Tenders (D-129) and their deadlines. Used only through this feature's hooks (Rule §8). */
export const tendersApi = {
  ...resourceApi<TenderListItem, TenderRead, TenderCreate, TenderUpdate>('/tenders'),
  async addDeadline(tenderId: string, body: DeadlineCreate): Promise<DeadlineRead> {
    const { data } = await apiClient.post<DeadlineRead>(deadline(tenderId), body);
    return data;
  },
  async changeDeadline(tenderId: string, deadlineId: string, body: DeadlineUpdate) {
    const { data } = await apiClient.patch<DeadlineRead>(deadline(tenderId, deadlineId), body);
    return data;
  },
  async removeDeadline(tenderId: string, deadlineId: string): Promise<void> {
    await apiClient.delete(deadline(tenderId, deadlineId));
  },
};

/** Every tender's deadlines that the user sees, the soonest first: a list only. */
export const deadlinesApi = resourceApi<UpcomingDeadline, UpcomingDeadline, never, never>(
  '/tender-deadlines',
);
