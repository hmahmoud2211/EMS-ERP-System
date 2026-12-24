import { useTranslation } from 'react-i18next';

import { ListItem, StatusBadge } from '@/components';
import { joinDetails } from '@/localization';

import type { CountLine } from '../api/stockControlApi';
import { useStockText } from '../hooks/useStockText';
import { differs, type ShownCountLine } from '../utils/countLines';

export interface CountLineRowProps {
  shown: ShownCountLine;
  /** Counts it, for whoever may while the count is open. */
  onCount: ((line: CountLine) => void) | null;
}

/** One place of a count: what is there, how much was counted, and whether that is sent. */
export function CountLineRow({ shown, onCount }: CountLineRowProps) {
  const { t } = useTranslation();
  const text = useStockText();
  const { line, quantity, state } = shown;
  const { product, location, expected_quantity: expected } = line;
  const title = text.named(product);
  const subtitle = joinDetails([
    location.code,
    text.label(line.lot_number, line.serial_number),
    product.number,
  ]);
  const amount = quantity === null ? null : text.quantity(quantity, product.unit);
  const meta = joinDetails([
    amount && t('inventory.counts.counted', { quantity: amount }),
    expected !== null &&
      t('inventory.counts.expected', { quantity: text.quantity(expected, product.unit) }),
  ]);
  const badge =
    state === 'refused'
      ? ({ label: t('sync.state.refused'), tone: 'danger' } as const)
      : state === 'waiting'
        ? ({ label: t('inventory.counts.notSent'), tone: 'info' } as const)
        : differs(shown)
          ? ({ label: t('inventory.counts.differs'), tone: 'warning' } as const)
          : quantity === null
            ? ({ label: t('inventory.counts.views.to_count'), tone: 'neutral' } as const)
            : ({ label: t('inventory.counts.views.counted'), tone: 'success' } as const);
  return (
    <ListItem
      title={title}
      subtitle={subtitle}
      meta={meta || undefined}
      trailing={<StatusBadge {...badge} />}
      accessibilityLabel={[title, subtitle, meta, badge.label]
        .filter(Boolean)
        .join(t('app.listSeparator'))}
      onPress={onCount ? () => onCount(line) : undefined}
    />
  );
}
