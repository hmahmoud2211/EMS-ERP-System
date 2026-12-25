import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, EmptyState, ScreenContainer } from '@/components';

import { ChooseOrder } from '../components/ChooseOrder';
import { ReceiptForm } from '../components/ReceiptForm';
import { ORDER_OPEN } from '../constants/procurement';
import { useChosenOrder } from '../hooks/useChosenOrder';
import { useOpenedOnce } from '../hooks/useOpenedOnce';
import { RECEIVE } from '../hooks/useProcurementQueries';

/** Receiving goods: the route says for which order, or it is asked first. */
export function GoodsReceiptFormScreen() {
  const { t } = useTranslation();
  const order = useChosenOrder(RECEIVE, ORDER_OPEN);
  const opened = useOpenedOnce(order.order, ({ status }) => ORDER_OPEN.includes(status));
  const title = t('procurement.receipts.new');
  if (!order.allowed) return <AccessDeniedScreen title={title} />;
  if (opened) return <ReceiptForm key={opened.id} order={opened} />;
  if (!order.order) {
    return (
      <ChooseOrder title={title} message={t('procurement.receipts.whichOrder')} order={order} />
    );
  }
  // One that is received already, or that the supplier doesn't have yet.
  return (
    <ScreenContainer title={title}>
      <EmptyState
        icon="package-variant-closed"
        title={t('procurement.receipts.notOpen')}
        message={t('procurement.receipts.notOpenMessage')}
      />
    </ScreenContainer>
  );
}
