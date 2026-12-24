import { useState } from 'react';

import { goBack } from '@/navigation/goBack';

import { type CountRead, countsApi } from '../api/stockControlApi';
import type { StockValues } from '../schemas/stockSchema';
import { emptyStock, quantityOf, toPlace } from '../utils/stockValues';
import { countLinesKey } from './useCountQueries';
import { useOnlyLine } from './useOnlyLine';
import { useStockForm } from './useStockForm';
import { COUNT, counts } from './useStockQueries';

/** Adds a place to a count. It needs a network, as the product is looked up in the catalogue. */
export function useCountAdditionForm(count: CountRead) {
  const warehouseId = count.warehouse.id;
  const [start] = useState(() => ({ ...emptyStock('in'), warehouse_id: warehouseId }));
  const { form, screen } = useStockForm({
    kind: 'count',
    permission: COUNT,
    title: 'inventory.counts.add',
    saveLabel: 'actions.save',
    start,
    send: (values: StockValues) =>
      countsApi.count(
        count.id,
        values.lines.map((line) => ({ ...toPlace(line), counted_quantity: quantityOf(line) })),
      ),
    refresh: [counts.keys.detail(count.id), countLinesKey(count.id)],
    done: 'inventory.counts.sent',
    onSaved: () => goBack(),
  });
  const line = useOnlyLine(form.control);
  return {
    screen,
    line: {
      control: form.control,
      setValue: form.setValue,
      kind: 'count',
      warehouseId,
      toWarehouseId: null,
      seesCosts: false,
      index: 0,
      line,
    } as const,
  };
}
