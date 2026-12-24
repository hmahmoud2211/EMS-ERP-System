import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import type { AdjustmentLine } from '../api/stockControlApi';
import { useAdjustmentActions } from './useAdjustmentActions';
import { VIEW } from './useCatalogueQueries';
import { adjustments } from './useStockQueries';
import { useStockText } from './useStockText';

/** One adjustment: how much more or less of what, why, and what was decided. */
export function useAdjustmentScreen() {
  const { t } = useTranslation();
  const text = useStockText();
  const { adjustmentId = '' } = useLocalSearchParams<{ adjustmentId: string }>();
  const allowed = usePermissions().can(VIEW);
  const query = adjustments.useOne(adjustmentId, allowed);
  const adjustment = query.data;
  const { count_id: countId, operation_id: operationId } = adjustment ?? {};
  const links: ActionItem[] = [];
  if (countId) {
    links.push({
      key: 'count',
      label: t('inventory.counts.one'),
      icon: 'clipboard-check-outline',
      onPress: () => router.push({ pathname: ROUTES.stockCount, params: { countId } }),
    });
  }
  if (operationId) {
    links.push({
      key: 'operation',
      label: t('inventory.adjustments.moved'),
      icon: 'swap-horizontal',
      onPress: () => router.push({ pathname: ROUTES.stockOperation, params: { operationId } }),
    });
  }
  return {
    allowed,
    query,
    adjustment,
    links,
    actions: useAdjustmentActions(adjustment),
    line: ({ product, location, unit_cost: cost, ...line }: AdjustmentLine) => ({
      title: text.named(product),
      subtitle: joinDetails([
        text.place(location),
        text.label(line.lot_number, line.serial_number),
        cost && t('inventory.adjustments.costEach', { cost: text.money(cost) }),
      ]),
      value: text.difference(line.quantity, product.unit),
    }),
  };
}
