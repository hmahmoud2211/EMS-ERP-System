import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useMomentText } from '@/hooks/useMomentText';
import { usePermissions } from '@/permissions';

import type { MoveListItem } from '../api/stockApi';
import { MOVE_ICONS } from '../constants/stock';
import { VIEW } from './useCatalogueQueries';
import { useMoveRow } from './useMoveRow';
import { moves, serials } from './useStockQueries';
import { useStockText } from './useStockText';

/** One item, and everywhere it has been: its moves, the latest first. */
export function useSerialScreen() {
  const { t } = useTranslation();
  const text = useStockText();
  const moment = useMomentText();
  const { way } = useMoveRow();
  const { serialId = '' } = useLocalSearchParams<{ serialId: string }>();
  const allowed = usePermissions().can(VIEW);
  const query = serials.useOne(serialId, allowed);
  const serial = query.data;
  return {
    allowed,
    query,
    serial: serial && {
      number: serial.number,
      status: serial.status,
      product: text.named(serial.product),
      place: serial.location && text.place(serial.location),
      openProduct: () =>
        router.push({ pathname: ROUTES.product, params: { productId: serial.product.id } }),
    },
    trace: {
      query: moves.useList('', allowed && serial !== undefined, { serial_id: serialId }),
      step: (move: MoveListItem) => ({
        icon: MOVE_ICONS[move.kind],
        title: t(`inventory.moves.kinds.${move.kind}`),
        way: way(move.from_location, move.to_location),
        when: moment(move.created_at),
        operation: move.operation_number,
        open: () =>
          router.push({
            pathname: ROUTES.stockOperation,
            params: { operationId: move.operation_id },
          }),
      }),
    },
  };
}
export type TraceStepText = ReturnType<ReturnType<typeof useSerialScreen>['trace']['step']>;
