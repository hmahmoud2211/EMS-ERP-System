import { useTranslation } from 'react-i18next';

import { FormScreen, NoticeCard } from '@/components';

import { OrderDeliveryFields } from '../components/OrderDeliveryFields';
import { OrderFields } from '../components/OrderFields';
import { OrderLinesFields } from '../components/OrderLinesFields';
import { OrderTermsFields } from '../components/OrderTermsFields';
import { useOrderFormScreen } from '../hooks/useOrderFormScreen';

/** An order made without a quotation, or one that changes: the route says which. */
export function PurchaseOrderFormScreen() {
  const { t } = useTranslation();
  const { screen, approved, fields } = useOrderFormScreen();
  return (
    <FormScreen {...screen}>
      {approved ? (
        <>
          <NoticeCard
            title={t('procurement.orders.actions.details')}
            message={t('procurement.orders.onlyDetails')}
          />
          <OrderDeliveryFields {...fields} tracked />
        </>
      ) : (
        <>
          <OrderFields {...fields} />
          <OrderLinesFields {...fields} />
          <OrderTermsFields {...fields} />
        </>
      )}
    </FormScreen>
  );
}
