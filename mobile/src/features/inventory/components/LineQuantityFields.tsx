import { useTranslation } from 'react-i18next';

import { FormDateField, FormTextField } from '@/components';
import { isolateLtr } from '@/localization';

import { useStockText } from '../hooks/useStockText';
import { withSerial } from '../utils/serials';
import type { LineFieldsProps } from './LineProductFields';
import { ScanButton } from './ScanButton';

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
      {way === 'in' && product.tracking === 'lot' && (
        <FormTextField
          control={control}
          name={`${at}.lot_number`}
          label={t('inventory.lines.lot')}
          autoCapitalize="characters"
          autoCorrect={false}
          required
          ltr
        />
      )}
      {way === 'in' && product.tracking === 'lot' && many && (
        <FormDateField
          control={control}
          name={`${at}.expires_on`}
          label={t('inventory.lines.expires')}
          clearable
        />
      )}
      {way === 'in' && serial && (
        <>
          <FormTextField
            control={control}
            name={`${at}.serial_numbers`}
            label={t(many ? 'inventory.lines.serials' : 'inventory.lines.serial')}
            helper={many ? t('inventory.lines.serialsHelper') : undefined}
            autoCapitalize="characters"
            autoCorrect={false}
            multiline={many}
            required
            ltr
          />
          <ScanButton
            label={t('inventory.lines.scanSerial')}
            onScanned={(code) =>
              setValue(
                `${at}.serial_numbers`,
                many ? withSerial(line.serial_numbers, code) : code,
                { shouldDirty: true },
              )
            }
          />
        </>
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
