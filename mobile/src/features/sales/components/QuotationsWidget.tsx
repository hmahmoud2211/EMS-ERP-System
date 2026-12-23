import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { KPICard } from '@/components';
import { ROUTES } from '@/config/routes';
import { joinDetails, useFormatters } from '@/localization';

import { useQuotationSummaryQuery } from '../hooks/useSalesQueries';

/** On Home, for whoever sees quotations: how many wait for the customer's answer, and what they
 * come to, one sum for each currency. The API counts. */
export function QuotationsWidget() {
  const { t } = useTranslation();
  const format = useFormatters();
  const query = useQuotationSummaryQuery();
  const sent = query.data?.statuses.find(({ status }) => status === 'sent');
  const worth = joinDetails(
    (sent?.values ?? []).map(({ amount, currency }) => format.money(amount, currency)),
  );
  return (
    <KPICard
      label={t('sales.widgets.sent')}
      icon="send-outline"
      tone="info"
      value={format.number(sent?.count ?? 0)}
      detail={worth || undefined}
      onPress={() => router.push(ROUTES.quotations)}
      query={query}
    />
  );
}
