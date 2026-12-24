import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { wholeListQuery } from '@/api';
import { ROUTES } from '@/config/routes';
import { useMomentText } from '@/hooks/useMomentText';
import { useStatusFilter } from '@/hooks/useStatusFilter';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import type { CountListItem } from '../api/stockControlApi';
import { VIEW } from './useCatalogueQueries';
import { useOpenCountsQuery } from './useCountQueries';
import { COUNT, counts } from './useStockQueries';
import { useStockText } from './useStockText';

/** The counts: first those that are going on, which open without a network too. */
export function useCountsScreen() {
  const { t } = useTranslation();
  const text = useStockText();
  const moment = useMomentText();
  const { can } = usePermissions();
  const allowed = can(VIEW);
  const status = useStatusFilter(['open', 'completed', 'cancelled'] as const, 'open');
  const onlyOpen = status.filter.value === 'open';
  const open = useOpenCountsQuery(allowed);
  const others = counts.useList('', allowed && !onlyOpen, status.filters);
  return {
    allowed,
    statuses: status.filter,
    filtered: status.filtered,
    clear: status.clear,
    query: onlyOpen ? wholeListQuery(open, open.data ?? []) : others,
    row: (count: CountListItem) => ({
      title: text.named(count.warehouse),
      subtitle: joinDetails([count.number, count.note]),
      meta: joinDetails([moment(count.created_at), count.created_by?.display_name]),
      status: count.status,
      onPress: () => router.push({ pathname: ROUTES.stockCount, params: { countId: count.id } }),
    }),
    create: can(COUNT)
      ? { label: t('inventory.counts.new'), onPress: () => router.push(ROUTES.newStockCount) }
      : null,
  };
}
