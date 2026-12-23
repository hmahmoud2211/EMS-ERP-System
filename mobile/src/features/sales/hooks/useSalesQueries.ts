import { useQuery } from '@tanstack/react-query';

import { resourceQueries } from '@/api';
import { AFTER_APPROVAL_ACTION } from '@/features/approvals';

import { quotationsApi, type QuotationRead } from '../api/salesApi';

/** The grants of the module (PERMISSIONS §4.3). */
export const VIEW = 'sales.view';
export const CREATE = 'sales.create';
export const UPDATE = 'sales.update';

/** What the approval engine, the documents, and the search call a quotation. */
export const QUOTATION = 'sales.quotation';

export const quotations = resourceQueries('sales-quotations', quotationsApi, { counted: true });

/** Everything that a change of a quotation shows in: its list, its page and revisions, and the
 * approvals of whoever sent it or decides. */
export const AFTER_QUOTATION_CHANGE = [quotations.keys.all, ...AFTER_APPROVAL_ACTION];

/** The count and value of quotations by status, kept fresh with their lists. */
export function useQuotationSummaryQuery() {
  return useQuery({
    queryKey: [...quotations.keys.lists(), 'summary'],
    queryFn: ({ signal }) => quotationsApi.summary(signal),
  });
}

/** Its revisions, the newest first. */
export function useRevisionsQuery(quotationId: string, enabled: boolean) {
  return useQuery({
    queryKey: [...quotations.keys.detail(quotationId), 'revisions'],
    queryFn: ({ signal }) => quotationsApi.revisions(quotationId, signal),
    enabled: enabled && quotationId !== '',
  });
}

/** One of them, with its bill of quantities. */
export function useRevisionQuery(quotationId: string, revisionNo: number, enabled: boolean) {
  return useQuery({
    queryKey: [...quotations.keys.detail(quotationId), 'revisions', revisionNo],
    queryFn: ({ signal }) => quotationsApi.revision(quotationId, revisionNo, signal),
    enabled: enabled && quotationId !== '' && revisionNo > 0,
  });
}

/** A part of the current revision, such as a section, from the quotation it is in. */
function usePartQuery<Part>(
  quotationId: string,
  enabled: boolean,
  pick: (quotation: QuotationRead) => Part | undefined,
) {
  return useQuery({
    queryKey: quotations.keys.detail(quotationId),
    queryFn: ({ signal }) => quotationsApi.get(quotationId, signal),
    enabled: enabled && quotationId !== '',
    select: (quotation: QuotationRead): Part => {
      const found = pick(quotation);
      if (found === undefined) throw new Error('It is gone.');
      return found;
    },
  });
}

export const useSectionQuery = (quotationId: string, sectionId: string, enabled: boolean) =>
  usePartQuery(quotationId, enabled, ({ revision }) =>
    revision.sections.find(({ id }) => id === sectionId),
  );

export const useLineQuery = (quotationId: string, lineId: string, enabled: boolean) =>
  usePartQuery(quotationId, enabled, ({ revision }) =>
    revision.sections.flatMap(({ lines }) => lines).find(({ id }) => id === lineId),
  );
