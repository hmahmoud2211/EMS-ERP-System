import { router, useLocalSearchParams } from 'expo-router';

import { type AppRoute, ROUTES } from '@/config/routes';
import { useSentRecord } from '@/features/approvals';
import { usePermissions } from '@/permissions';

import { quotationsApi } from '../api/salesApi';
import { EDITABLE } from '../constants/statuses';
import { useQuotationActions } from './useQuotationActions';
import { useQuotationPdf } from './useQuotationPdf';
import { AFTER_QUOTATION_CHANGE, quotations } from './useSalesQueries';

/** One quotation, its current revision built section by section, and what the user may do with
 * it. The API shows it to whoever it is of, whoever covers them, and whoever is asked to approve
 * it (D-126), so the page needs no grant of its own. */
export function useQuotationScreen() {
  const { moduleOn } = usePermissions();
  const { quotationId = '' } = useLocalSearchParams<{ quotationId: string }>();
  const allowed = moduleOn('sales');
  const query = quotations.useOne(quotationId, allowed);
  const quotation = query.data;
  const outcome = useSentRecord({
    record: quotation,
    withdraw: ({ id, ...body }, headers) => quotationsApi.act(id, 'withdraw', body, headers),
    refresh: AFTER_QUOTATION_CHANGE,
    changer: quotation?.can_update,
  });
  const actions = useQuotationActions(quotation);
  const pdf = useQuotationPdf(
    quotation
      ? {
          quotationId: quotation.id,
          revisionNo: quotation.revision_no,
          approved: quotation.revision.approved_at !== null,
        }
      : null,
  );
  const editable = quotation?.can_update === true && EDITABLE.includes(quotation.status);
  const open = (pathname: AppRoute, params: Record<string, string> = {}) =>
    router.push({ pathname, params: { quotationId, ...params } });
  return {
    allowed,
    query,
    quotation,
    editing: editable
      ? {
          onSection: (sectionId: string) => open(ROUTES.quotationSection, { sectionId }),
          onLine: (lineId: string) => open(ROUTES.quotationLine, { lineId }),
          onAddLine: (sectionId: string) => open(ROUTES.newQuotationLine, { sectionId }),
          onAddSection: () => open(ROUTES.newQuotationSection),
        }
      : null,
    outcome: { ...outcome, more: pdf.item ? [...actions.items, pdf.item] : actions.items },
    types: actions.types,
    languages: pdf.languages,
  };
}
