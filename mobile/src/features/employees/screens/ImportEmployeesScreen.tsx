import { useTranslation } from 'react-i18next';

import {
  AppText,
  FormFileUpload,
  FormScreen,
  ImportCheckCard,
  ImportColumnsCard,
} from '@/components';

import { IMPORT } from '../constants/choices';
import { useImportEmployeesScreen } from '../hooks/useImportEmployeesScreen';

/** Many employees at once, from a CSV file (D-112): `/employees/import`. */
export function ImportEmployeesScreen() {
  const { t } = useTranslation();
  const { screen, control, check, ready, columns } = useImportEmployeesScreen();
  return (
    <FormScreen {...screen}>
      <AppText>{t('employees.import.intro')}</AppText>
      <ImportColumnsCard {...columns} />
      <FormFileUpload
        control={control}
        name="files"
        label={t('imports.file')}
        helper={t('imports.fileHelper')}
        purpose={IMPORT}
        filesOnly
        disabled={screen.saving}
      />
      {check && (
        <ImportCheckCard
          check={check}
          ready={ready}
          advice={t('employees.import.problemsMessage')}
        />
      )}
    </FormScreen>
  );
}
