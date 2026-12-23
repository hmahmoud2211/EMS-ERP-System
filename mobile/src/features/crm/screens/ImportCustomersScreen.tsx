import { useTranslation } from 'react-i18next';

import {
  AppText,
  FormFileUpload,
  FormScreen,
  ImportCheckCard,
  ImportColumnsCard,
} from '@/components';

import { CUSTOMER_IMPORT } from '../constants/importColumns';
import { useImportCustomersScreen } from '../hooks/useImportCustomersScreen';

/** Many customers and their contacts at once, from a CSV file (Q-013): `/crm/customers/import`. */
export function ImportCustomersScreen() {
  const { t } = useTranslation();
  const { screen, control, check, ready, columns } = useImportCustomersScreen();
  return (
    <FormScreen {...screen}>
      <AppText>{t('crm.import.intro')}</AppText>
      <ImportColumnsCard {...columns} />
      <FormFileUpload
        control={control}
        name="files"
        label={t('imports.file')}
        helper={t('imports.fileHelper')}
        purpose={CUSTOMER_IMPORT}
        filesOnly
        disabled={screen.saving}
      />
      {check && (
        <ImportCheckCard check={check} ready={ready} advice={t('crm.import.problemsMessage')} />
      )}
    </FormScreen>
  );
}
