import type { Control, UseFormSetValue } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { AppButton, FormErrorMessage, FormSection } from '@/components';

import { useStockLines } from '../hooks/useStockLines';
import type { StockFormKind, StockLineValues, StockValues } from '../schemas/stockSchema';
import { StockLineFields } from './StockLineFields';
import { StockLineRow } from './StockLineRow';

export interface StockLinesProps {
  control: Control<StockValues>;
  setValue: UseFormSetValue<StockValues>;
  kind: StockFormKind;
  /** Whether a new line takes something out or brings it in. */
  way: StockLineValues['way'];
  /** Where it is, and for a transfer where it goes. */
  warehouseId: string;
  toWarehouseId: string | null;
  seesCosts: boolean;
}

/** The lines of a stock form: each as a row that opens to be changed. */
export function StockLines({ control, way, ...fields }: StockLinesProps) {
  const { t } = useTranslation();
  const lines = useStockLines(control, way);
  return (
    <FormSection title={t('inventory.lines.title')}>
      {lines.rows.map((row) =>
        row.opened ? (
          <StockLineFields
            key={row.key}
            {...fields}
            control={control}
            row={row}
            onClose={lines.close}
          />
        ) : (
          <StockLineRow key={row.key} row={row} />
        ),
      )}
      {lines.error && <FormErrorMessage message={lines.error} />}
      {lines.add && (
        <AppButton
          label={t('inventory.lines.add')}
          icon="plus"
          onPress={lines.add}
          variant="secondary"
        />
      )}
    </FormSection>
  );
}
