import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import { useMomentText } from '@/hooks/useMomentText';
import { joinDetails } from '@/localization';

import type { MoveListItem, StockPlace } from '../api/stockApi';
import { MOVE_ICONS } from '../constants/stock';
import { useStockText } from './useStockText';

/** A move as a list shows it: what moved, between which bins, in which operation, and when. */
export function useMoveRow() {
  const { t } = useTranslation();
  const text = useStockText();
  const moment = useMomentText();
  const way = useCallback(
    (from: StockPlace | null, to: StockPlace | null) => {
      if (from && to) {
        return t('inventory.moves.between', { from: text.place(from), to: text.place(to) });
      }
      if (to) return t('inventory.moves.into', { place: text.place(to) });
      return from ? t('inventory.moves.outOf', { place: text.place(from) }) : '';
    },
    [t, text],
  );
  const row = useCallback(
    (move: MoveListItem) => ({
      title: text.named(move.product),
      subtitle: joinDetails([
        t(`inventory.moves.kinds.${move.kind}`),
        text.label(move.lot?.number, move.serial?.number),
        way(move.from_location, move.to_location),
      ]),
      meta: joinDetails([move.operation_number, moment(move.created_at)]),
      value: text.quantity(move.quantity, move.product.unit),
      icon: MOVE_ICONS[move.kind],
    }),
    [t, text, moment, way],
  );
  return { row, way };
}
