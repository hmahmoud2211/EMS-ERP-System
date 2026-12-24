import { useTranslation } from 'react-i18next';

import { ListGroup, ListItem, StatusBadge } from '@/components';
import { joinDetails } from '@/localization';

import type { StockRow } from '../hooks/useStockLines';
import { useStockText } from '../hooks/useStockText';
import { serialsIn } from '../utils/serials';
import { quantityOf } from '../utils/stockValues';

/** A line that isn't open: what it moves, how much, and between which bins. */
export function StockLineRow({ row: { line, invalid, open } }: { row: StockRow }) {
  const { t } = useTranslation();
  const text = useStockText();
  const { product, lot_number: lot } = line;
  const title = product ? text.named(product) : t('inventory.lines.noProduct');
  const serials = serialsIn(line.serial_numbers);
  const details = joinDetails([
    line.location_name,
    line.to_location_name && t('inventory.moves.into', { place: line.to_location_name }),
    serials.length < 2 && text.label(lot, serials[0]),
  ]);
  const amount = quantityOf(line);
  const quantity = product && amount !== '' ? text.quantity(amount, product.unit) : undefined;
  const problem = invalid && t('inventory.lines.incomplete');
  return (
    <ListGroup>
      <ListItem
        title={title}
        subtitle={details}
        value={problem ? undefined : quantity}
        trailing={problem && <StatusBadge label={problem} tone="danger" />}
        accessibilityLabel={[title, quantity, details, problem]
          .filter(Boolean)
          .join(t('app.listSeparator'))}
        accessibilityHint={t('inventory.lines.openHint')}
        onPress={open}
      />
    </ListGroup>
  );
}
