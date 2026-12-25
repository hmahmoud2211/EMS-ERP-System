import { useTranslation } from 'react-i18next';

import { FormTextField } from '@/components';
import { isolateLtr } from '@/localization';

import { useStockText } from '../hooks/useStockText';
import { LabelFields } from './LabelFields';
import type { LineFieldsProps } from './LineProductFields';

/** How much a line moves, which items or which lot they are, and what they cost. */
export function LineQuantityFields(props: LineFieldsProps) {
  const { control, setValue, index, line, kind, seesCosts } = props;
  const { t } = useTranslation();
  const text = useStockText();
  const at = `lines.${index}` as const;
  const { product, way } = line;
  if (!product) return null;
  const serial = product.tracking === 'serial';
  const many = kind === 'receipt';
  const free = way === 'out' && line.free ? text.quantity(line.free, product.unit) : null;
  return (
    <>
      {way === 'in' && (
        <LabelFields
          control={control}
          at={at}
          tracking={product.tracking}
          many={many}
          serials={line.serial_numbers}
          onSerials={(text) => setValue(`${at}.serial_numbers`, text, { shouldDirty: true })}
        />
      )}
      {!serial && (
        <FormTextField
          control={control}
          name={`${at}.quantity`}
          label={t('inventory.lines.quantity', { unit: isolateLtr(product.unit.code) })}
          helper={free ? t('inventory.lines.free', { quantity: free }) : undefined}
          keyboardType="decimal-pad"
          required
          ltr
        />
      )}
      {way === 'in' && seesCosts && kind !== 'count' && (
        <FormTextField
          control={control}
          name={`${at}.unit_cost`}
          label={t('inventory.lines.cost')}
          helper={t('inventory.lines.costHelper')}
          keyboardType="decimal-pad"
          ltr
        />
      )}
    </>
  );
}
