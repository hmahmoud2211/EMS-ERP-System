import { router } from 'expo-router';

import { ROUTES } from '@/config/routes';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { orNull } from '@/validation/fields';

import { reservationsApi } from '../api/stockControlApi';
import type { StockValues } from '../schemas/stockSchema';
import { emptyStock, quantityOf, toPlace } from '../utils/stockValues';
import { useOnlyLine } from './useOnlyLine';
import { useStockForm } from './useStockForm';
import { useStockPlaces } from './useStockPlaces';
import { AFTER_STOCK_CHANGE, RESERVE } from './useStockQueries';

const START = emptyStock('out');
const OWN = new Set(['note']);

/** Keeping something in stock for a purpose that the note says. */
export function useReservationFormScreen() {
  const { form, seesCosts, screen } = useStockForm({
    kind: 'reservation',
    permission: RESERVE,
    title: 'inventory.reservations.new',
    saveLabel: 'inventory.reservations.save',
    start: START,
    send: (values: StockValues, headers: ActionHeaders) => {
      const [line = START.lines[0]!] = values.lines;
      const body = { ...toPlace(line), quantity: quantityOf(line), note: orNull(values.note) };
      return reservationsApi.create(body, headers);
    },
    // The API's body is the line itself.
    rename: (field) => (OWN.has(field) ? field : `lines.0.${field}`),
    refresh: AFTER_STOCK_CHANGE,
    done: 'inventory.reservations.done',
    onSaved: ({ id }) =>
      router.replace({ pathname: ROUTES.stockReservation, params: { reservationId: id } }),
  });
  const places = useStockPlaces(form, 'out');
  const line = useOnlyLine(form.control);
  return {
    screen,
    control: form.control,
    places,
    line: {
      control: form.control,
      setValue: form.setValue,
      kind: 'reservation',
      toWarehouseId: null,
      seesCosts,
      index: 0,
      line,
    } as const,
  };
}
