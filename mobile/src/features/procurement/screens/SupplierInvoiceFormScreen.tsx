import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, AppButton, EmptyState, ScreenContainer } from '@/components';

import { ChooseOrder } from '../components/ChooseOrder';
import { InvoiceForm } from '../components/InvoiceForm';
import { ORDER_WITH_SUPPLIER } from '../constants/procurement';
import { useChosenOrder } from '../hooks/useChosenOrder';
import { useOpenedOnce } from '../hooks/useOpenedOnce';
import { MANAGE_INVOICES } from '../hooks/useProcurementQueries';

/** Entering a supplier's invoice: the route says for which order, or it is asked first. One such
 * as a customs broker's is for none. */
export function SupplierInvoiceFormScreen() {
  const { t } = useTranslation();
  const [chargesOnly, setChargesOnly] = useState(false);
  const order = useChosenOrder(MANAGE_INVOICES, ORDER_WITH_SUPPLIER);
  const opened = useOpenedOnce(order.order, ({ status }) => ORDER_WITH_SUPPLIER.includes(status));
  const title = t('procurement.invoices.new');
  if (!order.allowed) return <AccessDeniedScreen title={title} />;
  if (chargesOnly) return <InvoiceForm order={null} />;
  if (opened) return <InvoiceForm key={opened.id} order={opened} />;
  if (order.order) {
    return (
      <ScreenContainer title={title}>
        <EmptyState
          icon="file-document-outline"
          title={t('procurement.invoices.notSent')}
          message={t('procurement.invoices.notSentMessage')}
        />
      </ScreenContainer>
    );
  }
  return (
    <ChooseOrder title={title} message={t('procurement.invoices.whichOrder')} order={order}>
      <AppButton
        label={t('procurement.invoices.chargesOnly')}
        onPress={() => setChargesOnly(true)}
        variant="secondary"
      />
    </ChooseOrder>
  );
}
