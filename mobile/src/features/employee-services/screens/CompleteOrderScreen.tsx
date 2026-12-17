import { useTranslation } from 'react-i18next';

import { AppText, FormFileUpload, FormScreen, FormTextField } from '@/components';
import { MAX_FILES } from '@/validation/uploads';

import { useCompleteOrderScreen } from '../hooks/useCompleteOrderScreen';

/** An order that is done: a note and files for whoever asked, if there is something to hand over. */
export function CompleteOrderScreen() {
  const { t } = useTranslation();
  const { screen, control } = useCompleteOrderScreen();
  return (
    <FormScreen {...screen}>
      <AppText tone="secondary">{t('employeeServices.orders.completeMessage')}</AppText>
      <FormTextField
        control={control}
        name="note"
        label={t('employeeServices.fields.note')}
        multiline
      />
      <FormFileUpload
        control={control}
        name="files"
        label={t('employeeServices.fields.files')}
        purpose="employee_services.result"
        maxFiles={MAX_FILES}
      />
    </FormScreen>
  );
}
