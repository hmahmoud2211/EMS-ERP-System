import { useTranslation } from 'react-i18next';

import type { FormLineText } from '@/components';
import { joinDetails } from '@/localization';

import type { StockLineValues } from '../schemas/stockSchema';
import { serialsIn } from '../utils/serials';
import { quantityOf } from '../utils/stockValues';
import { useStockText } from './useStockText';

/** How a stock form's line reads: what it moves, how much, and between which bins. */
export function useStockLineText() {
  const { t } = useTranslation();
  const text = useStockText();
  return (line: StockLineValues): FormLineText => {
    const { product, lot_number: lot } = line;
    const serials = serialsIn(line.serial_numbers);
    const amount = quantityOf(line);
    return {
      title: product ? text.named(product) : t('inventory.lines.noProduct'),
      quantity: product && amount !== '' ? text.quantity(amount, product.unit) : undefined,
      details: joinDetails([
        line.location_name,
        line.to_location_name && t('inventory.moves.into', { place: line.to_location_name }),
        serials.length < 2 && text.label(lot, serials[0]),
      ]),
    };
  };
}
