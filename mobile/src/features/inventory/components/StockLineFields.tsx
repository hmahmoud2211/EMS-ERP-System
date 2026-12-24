import { useTranslation } from 'react-i18next';

import { AppButton, AppCard } from '@/components';

import type { StockRow } from '../hooks/useStockLines';
import type { StockLinesProps } from './StockLines';
import { LineProductFields } from './LineProductFields';
import { LineQuantityFields } from './LineQuantityFields';
import { LineStockFields } from './LineStockFields';

export interface StockLineFieldsProps extends Omit<StockLinesProps, 'way'> {
  row: Pick<StockRow, 'index' | 'line' | 'remove'>;
  onClose: () => void;
}

/** The line being written: what is taken out of the stock, or what comes in and where to. */
export function StockLineFields({ row, onClose, ...props }: StockLineFieldsProps) {
  const { t } = useTranslation();
  const { index, line } = row;
  return (
    <AppCard>
      {line.way === 'out' ? (
        <LineStockFields {...props} index={index} line={line} />
      ) : (
        <LineProductFields {...props} index={index} line={line} />
      )}
      <LineQuantityFields {...props} index={index} line={line} />
      <AppButton label={t('actions.done')} onPress={onClose} variant="secondary" />
      <AppButton label={t('inventory.lines.remove')} onPress={row.remove} variant="tertiary" />
    </AppCard>
  );
}
