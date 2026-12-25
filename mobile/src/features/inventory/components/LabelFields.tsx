import type { Control, FieldValues, Path } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { FormDateField, FormTextField } from '@/components';

import type { Tracking } from '../api/catalogueApi';
import { withSerial } from '../utils/serials';
import { ScanButton } from './ScanButton';

export interface LabelFieldsProps<Values extends FieldValues> {
  control: Control<Values>;
  /** The line, such as `lines.0`: it has `lot_number`, `expires_on`, and `serial_numbers`. */
  at: string;
  tracking: Tracking;
  /** Several serial numbers, one on each line, and a lot's last day; or a single item. */
  many: boolean;
  /** What the serial numbers' field says now. */
  serials: string;
  onSerials: (text: string) => void;
}

/** Which lot, or which items, come in: typed, or scanned one after the other. Nothing for a
 * product that is told apart by neither. */
export function LabelFields<Values extends FieldValues>({
  control,
  at,
  tracking,
  many,
  serials,
  onSerials,
}: LabelFieldsProps<Values>) {
  const { t } = useTranslation();
  const name = (field: string) => `${at}.${field}` as Path<Values>;
  if (tracking === 'lot') {
    return (
      <>
        <FormTextField
          control={control}
          name={name('lot_number')}
          label={t('inventory.lines.lot')}
          autoCapitalize="characters"
          autoCorrect={false}
          required
          ltr
        />
        {many && (
          <FormDateField
            control={control}
            name={name('expires_on')}
            label={t('inventory.lines.expires')}
            clearable
          />
        )}
      </>
    );
  }
  if (tracking !== 'serial') return null;
  return (
    <>
      <FormTextField
        control={control}
        name={name('serial_numbers')}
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
        onScanned={(code) => onSerials(many ? withSerial(serials, code) : code)}
      />
    </>
  );
}
