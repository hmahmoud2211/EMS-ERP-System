import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { useMomentText } from '@/hooks/useMomentText';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import type { OperationListItem } from '../api/stockApi';
import { MOVE_ICONS, NEW_OPERATIONS, type NewOperation } from '../constants/stock';
import { VIEW } from './useCatalogueQueries';
import { useMoveKinds } from './useMoveKinds';
import { MOVE, operations } from './useStockQueries';
import { useStockText } from './useStockText';
import { useWarehouseFilter } from './useWarehouseFilter';

/** Everything that was recorded about the stock, the latest first, and the three things that begin
 * here. */
export function useOperationsScreen() {
  const { t } = useTranslation();
  const text = useStockText();
  const moment = useMomentText();
  const { can } = usePermissions();
  const allowed = can(VIEW);
  const search = useListSearch();
  const kinds = useMoveKinds();
  const place = useWarehouseFilter(allowed);
  const [choosing, setChoosing] = useState(false);
  return {
    allowed,
    search,
    kinds: kinds.filter,
    warehouse: place.warehouse,
    filtered: search.filtered || kinds.filtered || place.filtered,
    clear: () => {
      search.clear();
      kinds.clear();
      place.clear();
    },
    query: operations.useList(search.term, allowed, { ...kinds.filters, ...place.filters }),
    row: (operation: OperationListItem) => ({
      title: t(`inventory.moves.kinds.${operation.kind}`),
      subtitle: joinDetails([
        operation.number,
        operation.to_warehouse
          ? t('inventory.moves.between', {
              from: text.named(operation.warehouse),
              to: text.named(operation.to_warehouse),
            })
          : text.named(operation.warehouse),
      ]),
      meta: joinDetails([moment(operation.created_at), operation.created_by?.display_name]),
      icon: MOVE_ICONS[operation.kind],
      onPress: () =>
        router.push({ pathname: ROUTES.stockOperation, params: { operationId: operation.id } }),
    }),
    create: can(MOVE)
      ? { label: t('inventory.operations.create'), onPress: () => setChoosing(true) }
      : null,
    choice: {
      visible: choosing,
      onClose: () => setChoosing(false),
      title: t('inventory.operations.create'),
      choices: NEW_OPERATIONS.map((kind) => ({
        key: kind,
        title: t(`inventory.operations.new.${kind}`),
        icon: MOVE_ICONS[kind],
      })),
      onChoose: (kind: NewOperation) => {
        setChoosing(false);
        router.push({ pathname: ROUTES.newStockOperation, params: { kind } });
      },
    },
  };
}
