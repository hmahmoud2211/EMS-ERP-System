import { useQuery } from '@tanstack/react-query';

import { resourceQueries } from '@/api';

import { deadlinesApi, type TenderRead, tendersApi } from '../api/tendersApi';

/** The grants of the module (PERMISSIONS §4.3). */
export const VIEW = 'tenders.view';
export const CREATE = 'tenders.create';
export const UPDATE = 'tenders.update';
export const SUBMIT = 'tenders.submit';

/** What the documents and the search call a tender. */
export const TENDER = 'tenders.tender';

export const tenders = resourceQueries('tenders', tendersApi, { counted: true });
export const deadlines = resourceQueries('tender-deadlines', deadlinesApi);

/** Everything a change of a tender shows in: its list, its page, and every tender's deadlines. */
export const AFTER_TENDER_CHANGE = [tenders.keys.all, deadlines.keys.all];

/** Its deadlines change while it waits for an outcome; its submission deadline, while it is
 * open. */
export const isPending = (tender: Pick<TenderRead, 'status'>) =>
  tender.status === 'open' || tender.status === 'submitted';

/** One of its deadlines, from the tender it is part of. */
export function useDeadlineQuery(tenderId: string, deadlineId: string, enabled: boolean) {
  return useQuery({
    queryKey: tenders.keys.detail(tenderId),
    queryFn: ({ signal }) => tendersApi.get(tenderId, signal),
    enabled: enabled && tenderId !== '',
    select: (tender: TenderRead) => {
      const found = tender.deadlines.find(({ id }) => id === deadlineId);
      if (found === undefined) throw new Error('It is gone.');
      return found;
    },
  });
}
