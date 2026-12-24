import { useTranslation } from 'react-i18next';

import { usePermissions } from '@/permissions';

import { type ComparedQuotation, type QuotationComparison, rfqsApi } from '../api/purchasingApi';
import { MAX_SELECTION_REASON } from '../constants/procurement';
import { AFTER_RFQ_CHANGE, COMPARE } from './useProcurementQueries';
import { useProcurementText } from './useProcurementText';
import { useReasonSheet } from './useReasonSheet';

interface Selected {
  rfqId: string;
  version: number;
  quotationId: string;
  name: string;
}

/** Selecting one of the quotations, with why. It goes with the comparison's version, so that a
 * price that came in the meantime is read first. */
export function useSelectQuotation(comparison: QuotationComparison | undefined) {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { can } = usePermissions();
  const { open, sheet } = useReasonSheet<Selected & { lowest: boolean }>({
    send: ({ rfqId, version, quotationId }, reason, headers) =>
      rfqsApi.act(rfqId, 'select', { version, quotation_id: quotationId, reason }, headers),
    refresh: AFTER_RFQ_CHANGE,
    title: ({ name }) => t('procurement.compare.selectTitle', { name }),
    message: ({ lowest }) =>
      t(`procurement.compare.${lowest ? 'selectMessage' : 'selectNotLowest'}`),
    label: t('procurement.compare.reason'),
    confirmLabel: t('procurement.compare.select'),
    done: t('procurement.compare.selectDone'),
    maxLength: MAX_SELECTION_REASON,
    required: true,
  });
  const selecting = comparison?.status === 'sent' && can(COMPARE);
  return {
    sheet,
    /** Null for one that the API wouldn't take: its supplier doesn't hold to it any more, or may
     * not be ordered from. */
    select: (quotation: ComparedQuotation): (() => void) | null =>
      comparison && selecting && !quotation.is_expired && quotation.approval_status !== 'refused'
        ? () =>
            open({
              rfqId: comparison.rfq_id,
              version: comparison.version,
              quotationId: quotation.id,
              name: text.named(quotation.supplier),
              lowest: quotation.is_lowest,
            })
        : null,
  };
}
