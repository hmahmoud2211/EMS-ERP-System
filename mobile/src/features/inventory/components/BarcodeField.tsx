import { useState } from 'react';
import { type Control, useController } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { AppButton, AppModal, BarcodeCamera, FormTextField } from '@/components';

import type { ProductValues } from '../schemas/productSchema';

/** A product's barcode, typed or read by the camera over the form. */
export function BarcodeField({ control }: { control: Control<ProductValues> }) {
  const { t } = useTranslation();
  const { field } = useController({ control, name: 'barcode' });
  const [scanning, setScanning] = useState(false);
  const close = () => setScanning(false);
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
      <AppButton
        label={t('inventory.scan.read')}
        icon="barcode-scan"
        onPress={() => setScanning(true)}
        variant="secondary"
      />
      <AppModal visible={scanning} onClose={close} title={t('inventory.scan.read')}>
        <BarcodeCamera
          onScanned={(code) => {
            field.onChange(code);
            close();
          }}
        />
      </AppModal>
    </>
  );
}
