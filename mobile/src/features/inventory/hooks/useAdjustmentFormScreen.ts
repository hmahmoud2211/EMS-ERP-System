import { router } from 'expo-router';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import type { ActionHeaders } from '@/hooks/useActionKey';

import { adjustmentsApi } from '../api/stockControlApi';
import { ASKED_REASONS, type AskedReason, REASON_CHOICES } from '../constants/stock';
import type { StockValues } from '../schemas/stockSchema';
import { emptyLine, emptyStock, toAdjustment } from '../utils/stockValues';
import { useStockForm } from './useStockForm';
import { useStockPlaces } from './useStockPlaces';
import { AFTER_ADJUSTMENT, MOVE } from './useStockQueries';

const START = emptyStock('out');

/** Asking for the ledger to be put right: somebody else decides, and nothing moves until then. */
export function useAdjustmentFormScreen() {
  const { t } = useTranslation();
  const { form, seesCosts, screen } = useStockForm({
    kind: 'adjustment',
    permission: MOVE,
    title: 'inventory.adjustments.new',
    saveLabel: 'inventory.adjustments.save',
    start: START,
    send: (values: StockValues, headers: ActionHeaders) =>
      adjustmentsApi.create(toAdjustment(values), headers),
    refresh: AFTER_ADJUSTMENT,
    done: 'inventory.adjustments.done.asked',
    onSaved: ({ id }) =>
      router.replace({ pathname: ROUTES.stockAdjustment, params: { adjustmentId: id } }),
  });
  const { control, setValue } = form;
  const reason = useWatch({ control, name: 'reason' });
  const way = reason ? ASKED_REASONS[reason].way : 'out';
  const places = useStockPlaces(form, way);
  return {
    screen,
    control,
    places,
    reason,
    reasons: REASON_CHOICES.map((value) => ({
      value,
      label: t(`inventory.adjustments.asked.${value}`),
    })),
    // What is taken out and what comes in are chosen in other ways.
    onReason: (chosen: AskedReason) => {
      const next = ASKED_REASONS[chosen].way;
      if (next !== way) setValue('lines', [emptyLine(next)]);
    },
    lines: { control, setValue, kind: 'adjustment', way, toWarehouseId: null, seesCosts } as const,
  };
}
