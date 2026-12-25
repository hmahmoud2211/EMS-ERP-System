import { type Control, useWatch } from 'react-hook-form';

import { usePurchasedSources } from '@/features/inventory';

import type { PurchaseOrderRead } from '../api/orderingApi';
import type { PurchaseRequestLineRead, PurchaseRequestRead } from '../api/purchasingApi';
import type { OrderValues } from '../schemas/orderSchema';
import { useContactOptions } from './useContactOptions';
import { useProcurementSources } from './useProcurementSources';
import { useProcurementText } from './useProcurementText';

interface About {
  /** The order that is changed. */
  kept: PurchaseOrderRead | undefined;
  /** What a new one is for. */
  request: PurchaseRequestRead | undefined;
  /** What the request of a changed one needs. */
  lines: readonly PurchaseRequestLineRead[] | undefined;
}

/** What an order's form picks from, and how its lines read. */
export function useOrderFields(control: Control<OrderValues>, { kept, request, lines }: About) {
  const text = useProcurementText();
  const { suppliers, approvedRequests } = useProcurementSources();
  const { warehouses } = usePurchasedSources();
  const supplierId = useWatch({ control, name: 'supplier_id' });
  const warehouse = kept?.warehouse ?? request?.warehouse;
  const ordered = kept?.lines.map((line) => ({ ...line, id: line.request_line_id })) ?? [];
  const needed = [...(request?.lines ?? lines ?? []), ...ordered];
  const values = useWatch({ control, name: 'lines' });
  return {
    suppliers,
    supplierLabel: kept && text.named(kept.supplier),
    requests: approvedRequests,
    requestLabel: kept?.purchase_request.title ?? request?.title,
    warehouses,
    warehouseLabel: warehouse && text.named(warehouse),
    contacts: useContactOptions(supplierId),
    lines: values.map(({ request_line_id: id }) => {
      const line = needed.find((each) => each.id === id);
      return {
        id,
        what: line ? text.what(line) : '',
        needed: line ? text.quantity(line.quantity, line.unit) : '',
        unit: line ? text.unit(line.unit) : '',
      };
    }),
  };
}
