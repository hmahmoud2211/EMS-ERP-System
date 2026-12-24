import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';

import { ROUTES } from '@/config/routes';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';
import { subtractDecimals } from '@/utils/decimals';

import type { ReservationRead } from '../api/stockControlApi';
import { recordOperation, type StockDocument } from '../api/stockApi';
import { isNewOperation, type NewOperation } from '../constants/stock';
import type { StockValues } from '../schemas/stockSchema';
import { emptyStock, reservedLine, toIssue, toReceipt, toTransfer } from '../utils/stockValues';
import { useStockForm } from './useStockForm';
import { useStockPlaces } from './useStockPlaces';
import { AFTER_STOCK_CHANGE, MOVE, reservations } from './useStockQueries';

const documentOf = (kind: NewOperation, values: StockValues): StockDocument => {
  if (kind === 'receipt') return { path: '/stock-receipts', body: toReceipt(values) };
  if (kind === 'issue') return { path: '/stock-issues', body: toIssue(values) };
  return { path: '/stock-transfers', body: toTransfer(values) };
};

/** What the route asks for: which kind of operation, and the reservation that an issue is of. */
export function useNewOperation() {
  const { kind, reservationId } = useLocalSearchParams<{ kind?: string; reservationId?: string }>();
  const { can } = usePermissions();
  const allowed = can(MOVE);
  const reservation = reservations.useOne(reservationId, allowed);
  const asked: NewOperation = isNewOperation(kind) ? kind : 'receipt';
  return {
    kind: asked,
    title: `inventory.operations.new.${asked}` as const,
    allowed,
    reservation: reservation.data,
    /** The reservation has to be here before the form that starts with it. */
    waiting: reservationId && !reservation.data ? reservation : null,
  };
}

function startOf(kind: NewOperation, reservation: ReservationRead | undefined): StockValues {
  const empty = emptyStock(kind === 'receipt' ? 'in' : 'out');
  if (!reservation) return empty;
  const { quantity, issued_quantity: issued, location, note } = reservation;
  const left = subtractDecimals(quantity, issued) ?? quantity;
  return {
    ...empty,
    warehouse_id: location.warehouse.id,
    note: note ?? '',
    lines: [reservedLine(reservation, left)],
  };
}

/** Receiving, issuing, or transferring stock: recorded whole or not at all, and never changed
 * afterwards. */
export function useOperationForm(kind: NewOperation, reservation: ReservationRead | undefined) {
  const name = useLocalizedName();
  const [start] = useState(() => startOf(kind, reservation));
  const way = kind === 'receipt' ? 'in' : 'out';
  const { form, seesCosts, screen } = useStockForm({
    kind,
    permission: MOVE,
    title: `inventory.operations.new.${kind}`,
    saveLabel: `inventory.operations.save.${kind}`,
    start,
    send: (values: StockValues, headers: ActionHeaders) =>
      recordOperation(documentOf(kind, values), headers),
    refresh: AFTER_STOCK_CHANGE,
    done: `inventory.operations.done.${kind}`,
    onSaved: (operation) =>
      router.replace({
        pathname: ROUTES.stockOperation,
        params: { operationId: operation.id },
      }),
  });
  const places = useStockPlaces(form, way);
  const kept = reservation?.location.warehouse;
  return {
    screen,
    control: form.control,
    places,
    /** The warehouse of what was reserved can't be another one. */
    warehouseLabel: kept ? name(kept.name_en, kept.name_ar) : null,
    lines: {
      control: form.control,
      setValue: form.setValue,
      kind,
      way,
      toWarehouseId: places.to,
      seesCosts,
    } as const,
  };
}
