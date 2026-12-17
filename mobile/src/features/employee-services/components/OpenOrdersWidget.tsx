import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { AppText, DashboardRow, DashboardWidget } from '@/components';
import { ROUTES } from '@/config/routes';
import { joinDetails } from '@/localization';

import { orders } from '../hooks/useServiceQueries';
import { useServiceText } from '../hooks/useServiceText';
import { PENDING } from '../utils/orders';

const SHOWN = 3;

/** On Home, for whoever does what employees ask for: what has waited the longest. */
export function OpenOrdersWidget() {
  const { t } = useTranslation();
  const text = useServiceText();
  const query = orders.useList('', true, { status: PENDING, limit: SHOWN });
  return (
    <DashboardWidget
      title={t('employeeServices.orders.title')}
      icon="clipboard-check-outline"
      onPress={() => router.push(ROUTES.serviceOrders)}
      query={query}
    >
      {query.items.length === 0 && (
        <AppText tone="secondary">{t('employeeServices.orders.none.waiting')}</AppText>
      )}
      {query.items.map((order) => (
        <DashboardRow
          key={order.id}
          title={text.service(order.service)}
          detail={joinDetails([order.number, order.requester?.display_name, text.due(order)])}
          onPress={() =>
            router.push({ pathname: ROUTES.serviceOrder, params: { orderId: order.id } })
          }
        />
      ))}
    </DashboardWidget>
  );
}
