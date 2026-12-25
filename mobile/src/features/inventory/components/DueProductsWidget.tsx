import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { KPICard } from '@/components';
import { ROUTES } from '@/config/routes';
import { useFormatters } from '@/localization';

import { dueRules } from '../hooks/useStockQueries';

/** On Home, for whoever sees a warehouse's stock: how many products are to order again. */
export function DueProductsWidget() {
  const { t } = useTranslation();
  const format = useFormatters();
  const query = dueRules.useCount();
  return (
    <KPICard
      label={t('inventory.reorder.widget')}
      icon="cart-arrow-down"
      tone={query.data ? 'warning' : 'success'}
      value={format.number(query.data ?? 0)}
      onPress={() => router.push({ pathname: ROUTES.reorderPoints, params: { show: 'due' } })}
      query={query}
    />
  );
}
