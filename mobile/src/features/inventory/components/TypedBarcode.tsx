import { useTranslation } from 'react-i18next';

import { AppButton, FormTextField } from '@/components';
import { createBarcodeSchema } from '../schemas/productSchema';
import { useApiForm } from '@/validation/useApiForm';

export interface TypedBarcodeProps {
  onFind: (code: string) => void;
}

/** For a barcode the camera can't read: the number that is printed under it. */
export function TypedBarcode({ onFind }: TypedBarcodeProps) {
  const { t } = useTranslation();
  const { form, submitWith } = useApiForm({
    schema: createBarcodeSchema,
    defaultValues: { barcode: '' },
    apiFields: [],
  });
  const find = submitWith(({ barcode }) => Promise.resolve(onFind(barcode)));
  return (
    <>
      <FormTextField
        control={form.control}
        name="barcode"
        label={t('inventory.scan.typed')}
        helper={t('inventory.scan.typedHelper')}
        autoCapitalize="none"
        autoCorrect={false}
        returnKeyType="search"
        onSubmitEditing={() => void find()}
        ltr
      />
      <AppButton label={t('inventory.scan.find')} icon="magnify" onPress={() => void find()} />
    </>
  );
}
