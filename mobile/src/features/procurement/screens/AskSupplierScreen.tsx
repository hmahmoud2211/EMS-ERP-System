import { useTranslation } from 'react-i18next';

import { FormRecordPicker, FormScreen, FormSelect } from '@/components';

import { useAskSupplierScreen } from '../hooks/useAskSupplierScreen';

/** One more supplier for a request for quotation. */
export function AskSupplierScreen() {
  const { t } = useTranslation();
  const { screen, control, suppliers, onSupplier, contacts } = useAskSupplierScreen();
  return (
    <FormScreen {...screen}>
      <FormRecordPicker
        control={control}
        name="supplier_id"
        label={t('procurement.rfqs.ask.supplier')}
        source={suppliers}
        onChosen={onSupplier}
        required
      />
      <FormSelect
        control={control}
        name="contact_id"
        label={t('procurement.rfqs.ask.contact')}
        options={contacts}
      />
    </FormScreen>
  );
}
