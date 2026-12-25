import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { useViewFilter } from '@/hooks/useViewFilter';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import type { ReorderRuleRead } from '../api/stockControlApi';
import { VIEW } from './useCatalogueQueries';
import { dueRules, MANAGE_WAREHOUSES, reorderRules } from './useStockQueries';
import { useStockText } from './useStockText';
import { useWarehouseFilter } from './useWarehouseFilter';

const DUE = 'due';

/** When each product is ordered again (D-163, D-174), or only those to order now, where Home's
 * figure opens the list. */
export function useReorderPointsScreen() {
  const { t } = useTranslation();
  const text = useStockText();
  const { can } = usePermissions();
  const { show } = useLocalSearchParams<{ show?: string }>();
  const allowed = can(VIEW);
  const manages = can(MANAGE_WAREHOUSES);
  const search = useListSearch();
  const place = useWarehouseFilter(allowed);
  const view = useViewFilter(
    t('inventory.reorder.show'),
    [{ value: DUE, label: t('inventory.reorder.due'), filters: {} }],
    show,
  );
  const all = reorderRules.useList(search.term, allowed && !view.filtered, place.filters);
  const due = dueRules.useList(search.term, allowed && view.filtered, place.filters);
  return {
    allowed,
    search,
    view: view.filter,
    warehouse: place.warehouse,
    filtered: search.filtered || view.filtered || place.filtered,
    clear: () => {
      search.clear();
      view.clear();
      place.clear();
    },
    query: view.filtered ? due : all,
    row: (rule: ReorderRuleRead) => {
      const { unit } = rule.product;
      const free = text.quantity(rule.available_quantity, unit);
      const point = t('inventory.reorder.point', {
        quantity: text.quantity(rule.reorder_point, unit),
      });
      const order =
        rule.reorder_quantity &&
        t('inventory.reorder.order', { quantity: text.quantity(rule.reorder_quantity, unit) });
      return {
        title: text.named(rule.product),
        subtitle: joinDetails([
          text.named(rule.warehouse),
          t('inventory.reorder.free', { quantity: free }),
        ]),
        // Once it is due, how much to order is what matters, and the badge leaves room for one.
        meta: rule.is_due ? order || point : joinDetails([point, order]),
        due: rule.is_due,
        belowMinimum: rule.below_minimum,
        onPress: manages
          ? () => router.push({ pathname: ROUTES.reorderPoint, params: { ruleId: rule.id } })
          : undefined,
      };
    },
    create: manages
      ? {
          label: t('inventory.reorder.new'),
          onPress: () => router.push(ROUTES.newReorderPoint),
        }
      : null,
  };
}
