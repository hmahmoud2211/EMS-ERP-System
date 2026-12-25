import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { useStockText } from '@/features/inventory';
import { isolateLtr, joinDetails } from '@/localization';
import { isZeroDecimal, subtractDecimals } from '@/utils/decimals';

import type { GoodsReceiptLineRead } from '../api/orderingApi';
import { useProcurementText } from './useProcurementText';

type Known = Pick<
  GoodsReceiptLineRead,
  'product' | 'description' | 'unit' | 'quantity' | 'location' | 'lot_number' | 'serial_numbers'
>;

/** How a line of what came, or of what went back, reads. */
export function useReceiptLineText() {
  const { t } = useTranslation();
  const text = useProcurementText();
  const { label } = useStockText();
  return useMemo(() => {
    const row = (line: Known) => ({
      title: text.what(line),
      subtitle: joinDetails([
        line.location?.code,
        label(line.lot_number, null),
        ...line.serial_numbers.map(isolateLtr),
      ]),
      value: text.quantity(line.quantity, line.unit),
    });
    return {
      /** What it is, with its lot, which two lines of one product may differ in. */
      name: (line: Known) => joinDetails([text.what(line), label(line.lot_number, null)]),
      row,
      /** What became of what came. */
      outcome: (line: GoodsReceiptLineRead) => {
        const some = (quantity: string, key: 'accepted' | 'rejected' | 'returned') =>
          !isZeroDecimal(quantity) &&
          t(`procurement.receipts.${key}`, { quantity: text.quantity(quantity, line.unit) });
        // What is rejected goes back at once, so it is told again only when more did.
        const more = subtractDecimals(line.returned_quantity, line.rejected_quantity) ?? '0';
        return joinDetails([
          some(line.accepted_quantity, 'accepted'),
          some(line.rejected_quantity, 'rejected'),
          !isZeroDecimal(more) && some(line.returned_quantity, 'returned'),
        ]);
      },
    };
  }, [t, text, label]);
}
