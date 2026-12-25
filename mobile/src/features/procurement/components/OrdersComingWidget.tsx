import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { KPICard } from '@/components';
import { ROUTES } from '@/config/routes';

import { useOrdersComing } from '../hooks/useOrdersComing';

/** On Home, for whoever sees purchase orders: how many are on their way, and what is committed. */
export function OrdersComingWidget() {
  const { t } = useTranslation();
  const { query, count, amount } = useOrdersComing();
  return (
    <KPICard
      label={t('procurement.widgets.coming')}
      icon="truck-outline"
      tone="info"
      value={count}
      detail={amount ? t('procurement.widgets.committed', { amount }) : undefined}
      onPress={() => router.push({ pathname: ROUTES.purchaseOrders, params: { show: 'coming' } })}
      query={query}
    />
  );
}
