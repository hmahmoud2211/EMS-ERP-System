import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { useMomentText } from '@/hooks/useMomentText';
import { useStatusFilter } from '@/hooks/useStatusFilter';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import type { AdjustmentListItem } from '../api/stockControlApi';
import { VIEW } from './useCatalogueQueries';
import { adjustments, MOVE } from './useStockQueries';
import { useStockText } from './useStockText';
import { useWarehouseFilter } from './useWarehouseFilter';

/** The corrections of what the ledger says: asked for by one person, decided on by another. */
export function useAdjustmentsScreen() {
  const { t } = useTranslation();
  const text = useStockText();
  const moment = useMomentText();
  const { can } = usePermissions();
  const allowed = can(VIEW);
  const search = useListSearch();
  const status = useStatusFilter(['pending', 'approved', 'rejected', 'cancelled'] as const);
  const place = useWarehouseFilter(allowed);
  return {
    allowed,
    search,
    statuses: status.filter,
    warehouse: place.warehouse,
    filtered: search.filtered || status.filtered || place.filtered,
    clear: () => {
      search.clear();
      status.clear();
      place.clear();
    },
    query: adjustments.useList(search.term, allowed, { ...status.filters, ...place.filters }),
    row: (adjustment: AdjustmentListItem) => ({
      title: t(`inventory.adjustments.reasons.${adjustment.reason}`),
      subtitle: joinDetails([adjustment.number, text.named(adjustment.warehouse)]),
      meta: joinDetails([moment(adjustment.created_at), adjustment.requested_by?.display_name]),
      status: adjustment.status,
      onPress: () =>
        router.push({
          pathname: ROUTES.stockAdjustment,
          params: { adjustmentId: adjustment.id },
        }),
    }),
    create: can(MOVE)
      ? {
          label: t('inventory.adjustments.new'),
          onPress: () => router.push(ROUTES.newStockAdjustment),
        }
      : null,
  };
}
