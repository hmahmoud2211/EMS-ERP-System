import { type Control, useController } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { FormTextField } from '@/components';

import type { ProductValues } from '../schemas/productSchema';
import { ScanButton } from './ScanButton';

/** A product's barcode, typed or read by the camera over the form. */
export function BarcodeField({ control }: { control: Control<ProductValues> }) {
  const { t } = useTranslation();
  const { field } = useController({ control, name: 'barcode' });
  return (
    <>
      <FormTextField
        control={control}
        name="barcode"
        label={t('inventory.products.fields.barcode')}
        helper={t('inventory.products.barcodeHelper')}
        autoCapitalize="none"
        autoCorrect={false}
        ltr
      />
      <ScanButton label={t('inventory.scan.read')} onScanned={field.onChange} />
    </>
  );
}
