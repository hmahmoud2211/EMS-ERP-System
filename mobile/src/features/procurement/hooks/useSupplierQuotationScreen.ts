import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { joinDetails } from '@/localization';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';

import { type RfqLineRead, supplierQuotationsApi } from '../api/purchasingApi';
import { AFTER_RFQ_CHANGE, rfqs, SEE_PRICES, supplierQuotations } from './useProcurementQueries';
import { useProcurementText } from './useProcurementText';

/** One supplier's quotation: its terms, and its price for each thing that was asked for. */
export function useSupplierQuotationScreen() {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { quotationId = '' } = useLocalSearchParams<{ quotationId: string }>();
  const allowed = usePermissions().can(SEE_PRICES);
  const query = supplierQuotations.useOne(quotationId, allowed);
  const quotation = query.data;
  const asked = rfqs.useOne(quotation?.rfq_id ?? '', quotation !== undefined);
  const rfq = asked.data;
  // Until one of the quotations is selected.
  const canChange = rfq?.can_manage === true && rfq.status === 'sent';
  const removing = useDeleteAction({
    send: supplierQuotationsApi.remove,
    refresh: AFTER_RFQ_CHANGE,
    record: canChange ? quotation : null,
    name: quotation ? text.named(quotation.supplier) : '',
    message: t('procurement.quotations.deleteMessage'),
    onDeleted: () => goBack(ROUTES.rfqs),
  });
  const items: ActionItem[] = [];
  if (canChange) {
    items.push({
      key: 'edit',
      label: t('actions.edit'),
      icon: 'pencil-outline',
      onPress: () =>
        router.push({ pathname: ROUTES.editSupplierQuotation, params: { quotationId } }),
    });
  }
  const quoted = new Map(quotation?.lines.map((line) => [line.rfq_line_id, line]));
  const currency = quotation?.currency_code ?? '';
  return {
    allowed,
    // Its prices say nothing without what they are for.
    query: quotation ? asked : query,
    quotation,
    rfq,
    line: (line: RfqLineRead) => {
      const price = quoted.get(line.id);
      return {
        title: text.what(line),
        subtitle: joinDetails([
          text.quantity(line.quantity, line.unit),
          price &&
            t('procurement.compare.each', { price: text.amount(price.unit_price, currency) }),
          price?.note,
        ]),
        value: price ? text.amount(price.amount, currency) : t('procurement.quotations.notQuoted'),
      };
    },
    canChange: rfq?.can_manage === true,
    items: [...items, ...removing],
  };
}
