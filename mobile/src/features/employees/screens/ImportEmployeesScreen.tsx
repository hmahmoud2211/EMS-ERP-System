import { useTranslation } from 'react-i18next';

import { AppText, FormFileUpload, FormScreen } from '@/components';

import { ImportCheck } from '../components/ImportCheck';
import { ImportColumns } from '../components/ImportColumns';
import { IMPORT } from '../constants/choices';
import { useImportEmployeesScreen } from '../hooks/useImportEmployeesScreen';

/** Many employees at once, from a CSV file (D-112): `/employees/import`. */
export function ImportEmployeesScreen() {
  const { t } = useTranslation();
  const { screen, control, check, contracts, shareHeadings } = useImportEmployeesScreen();
  return (
    <FormScreen {...screen}>
      <AppText>{t('employees.import.intro')}</AppText>
      <ImportColumns contracts={contracts} onShare={shareHeadings} />
      <FormFileUpload
        control={control}
        name="files"
        label={t('employees.import.file')}
        helper={t('employees.import.fileHelper')}
        purpose={IMPORT}
        filesOnly
        disabled={screen.saving}
      />
      {check && <ImportCheck check={check} />}
    </FormScreen>
  );
}
