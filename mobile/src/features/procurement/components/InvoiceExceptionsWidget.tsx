import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { KPICard } from '@/components';
import { ROUTES } from '@/config/routes';
import { useFormatters } from '@/localization';

import { supplierInvoices } from '../hooks/useProcurementQueries';

const EXCEPTIONS = { status: 'exception' } as const;

/** On Home, for whoever decides about them: how many invoices don't match what was ordered and
 * received. */
export function InvoiceExceptionsWidget() {
  const { t } = useTranslation();
  const format = useFormatters();
  const query = supplierInvoices.useCount(true, EXCEPTIONS);
  return (
    <KPICard
      label={t('procurement.widgets.exceptions')}
      icon="alert-circle-outline"
      tone={query.data ? 'warning' : 'success'}
      value={format.number(query.data ?? 0)}
      onPress={() => router.push({ pathname: ROUTES.supplierInvoices, params: EXCEPTIONS })}
      query={query}
    />
  );
}
