import { useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import type { RfqLineRead } from '../api/purchasingApi';
import { inOrder } from '../utils/comparison';
import { SEE_PRICES, useComparisonQuery } from './useProcurementQueries';
import { useOfferCard } from './useOfferCard';
import { useProcurementText } from './useProcurementText';
import { useSelectQuotation } from './useSelectQuotation';

/** What the suppliers quoted side by side (BUSINESS_WORKFLOWS B5): each as a card, then each line
 * with everybody's price, and who gave none. */
export function useCompareQuotationsScreen() {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { rfqId = '' } = useLocalSearchParams<{ rfqId: string }>();
  const allowed = usePermissions().can(SEE_PRICES);
  const query = useComparisonQuery(rfqId, allowed);
  const comparison = query.data;
  const quotations = inOrder(comparison?.quotations ?? []);
  const currency = comparison?.currency_code ?? '';
  const missing = comparison?.currencies_without_rate ?? [];
  const mixed = quotations.some(({ total }) => total.currency !== currency);
  const selection = useSelectQuotation(comparison);
  const card = useOfferCard(comparison, selection.select);
  const date = text.day(comparison?.compared_on) ?? '';
  return {
    allowed,
    query,
    comparison,
    intro: mixed
      ? t('procurement.compare.introIn', { currency, date })
      : t('procurement.compare.intro', { date }),
    noRate:
      missing.length > 0
        ? t('procurement.compare.noRateMessage', {
            currencies: missing.join(t('app.listSeparator')),
          })
        : null,
    offers: quotations.map(card),
    /** Everybody's price for one line. */
    line: (line: RfqLineRead) => ({
      title: text.what(line),
      detail: text.quantity(line.quantity, line.unit),
      prices: quotations.map((quotation) => {
        const { currency: own } = quotation.total;
        const quoted = quotation.lines.find(({ rfq_line_id: id }) => id === line.id);
        const compared = quoted?.compared_amount;
        return {
          id: quotation.id,
          name: text.named(quotation.supplier),
          value: quoted ? text.amount(quoted.amount, own) : t('procurement.quotations.notQuoted'),
          detail: joinDetails([
            quoted && t('procurement.compare.each', { price: text.amount(quoted.unit_price, own) }),
            compared && own !== currency && text.amount(compared, currency),
            quoted?.note,
          ]),
          lowest: quoted?.is_lowest === true,
        };
      }),
    }),
    /** Those asked that gave none. */
    without: (comparison?.suppliers ?? [])
      .filter(({ quotation_id: id }) => id === null)
      .map((asked) => ({
        id: asked.id,
        title: text.named(asked.supplier),
        meta: asked.decline_note ?? undefined,
        response: asked.response,
      })),
    sheet: selection.sheet,
  };
}
export type ComparedLineRow = ReturnType<ReturnType<typeof useCompareQuotationsScreen>['line']>;
