import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useMomentText } from '@/hooks/useMomentText';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';
import { isZeroDecimal } from '@/utils/decimals';

import type { OperationMove } from '../api/stockApi';
import { outstandingOf } from '../utils/returns';
import { VIEW } from './useCatalogueQueries';
import { useMoveRow } from './useMoveRow';
import { MOVE, operations } from './useStockQueries';
import { useStockText } from './useStockText';

/** One operation with everything it moved. It never changes: what was issued may come back. */
export function useOperationScreen() {
  const { t } = useTranslation();
  const text = useStockText();
  const moment = useMomentText();
  const { way } = useMoveRow();
  const { can } = usePermissions();
  const { operationId = '' } = useLocalSearchParams<{ operationId: string }>();
  const allowed = can(VIEW);
  const query = operations.useOne(operationId, allowed);
  const operation = query.data;
  const actions: ActionItem[] = [];
  if (operation?.kind === 'issue' && can(MOVE) && outstandingOf(operation.moves).length > 0) {
    actions.push({
      key: 'return',
      label: t('inventory.returns.new'),
      icon: 'undo-variant',
      onPress: () => router.push({ pathname: ROUTES.returnStock, params: { operationId } }),
    });
  }
  const adjustmentId = operation?.adjustment_id;
  if (adjustmentId) {
    actions.push({
      key: 'adjustment',
      label: t('inventory.adjustments.one'),
      icon: 'plus-minus-variant',
      onPress: () => router.push({ pathname: ROUTES.stockAdjustment, params: { adjustmentId } }),
    });
  }
  return {
    allowed,
    query,
    operation,
    when: operation && moment(operation.created_at),
    actions,
    move: ({ product, unit_cost: cost, value, ...move }: OperationMove) => ({
      title: text.named(product),
      subtitle: joinDetails([
        text.label(move.lot?.number, move.serial?.number),
        way(move.from_location, move.to_location),
        !isZeroDecimal(move.returned_quantity) &&
          t('inventory.returns.returned', {
            quantity: text.quantity(move.returned_quantity, product.unit),
          }),
      ]),
      meta:
        cost && value
          ? t('inventory.moves.cost', { cost: text.money(cost), value: text.money(value) })
          : undefined,
      value: text.quantity(move.quantity, product.unit),
      open: () => router.push({ pathname: ROUTES.product, params: { productId: product.id } }),
    }),
  };
}
