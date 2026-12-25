import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { joinDetails } from '@/localization';

import type { SupplierInvoiceListItem } from '../api/invoicesApi';
import { useProcurementText } from './useProcurementText';

/** A supplier's invoice in a list: whose, for which order, how much, and by when it is due. */
export function useInvoiceRow() {
  const { t } = useTranslation();
  const text = useProcurementText();
  return (invoice: SupplierInvoiceListItem) => {
    const due = text.day(invoice.due_date);
    return {
      title: text.named(invoice.supplier),
      subtitle: joinDetails([
        invoice.supplier_invoice_no,
        invoice.number,
        invoice.purchase_order?.number,
      ]),
      meta: joinDetails([
        text.money(invoice.total),
        due && t('procurement.invoices.dueOn', { date: due }),
      ]),
      status: invoice.status,
      onPress: () =>
        router.push({
          pathname: ROUTES.supplierInvoice,
          params: { supplierInvoiceId: invoice.id },
        }),
    };
  };
}
