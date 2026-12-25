import type { UseQueryResult } from '@tanstack/react-query';
import type { Control } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import type { UploadItem } from '@/utils/uploads';

import { AppText } from './AppText';
import { FormFileUpload } from './FormFileUpload';
import { FormScreen, type FormScreenProps } from './FormScreen';
import { ImportCheckCard, type ImportCheckResult } from './ImportCheckCard';
import { ImportColumnsCard, type ImportColumnsCardProps } from './ImportColumnsCard';

export interface FileImportScreenProps<Check extends ImportCheckResult, Column extends string> {
  screen: Omit<FormScreenProps, 'children'>;
  /** What importing does, and that nothing is added while the file has a problem. */
  intro: string;
  columns: ImportColumnsCardProps<Column>;
  control: Control<{ files: UploadItem[] }>;
  /** What the file is for, as the API registers it for uploads. */
  purpose: string;
  /** Null until there is a file. */
  check: UseQueryResult<Check> | null;
  ready: (check: Check) => string;
  advice: string;
}

/** Many records at once from a CSV file (D-112, D-132, D-174), for `useImportScreen`: how to write
 * it, the file, and what the check of it found. */
export function FileImportScreen<Check extends ImportCheckResult, Column extends string>({
  screen,
  intro,
  columns,
  control,
  purpose,
  check,
  ready,
  advice,
}: FileImportScreenProps<Check, Column>) {
  const { t } = useTranslation();
  return (
    <FormScreen {...screen}>
      <AppText>{intro}</AppText>
      <ImportColumnsCard {...columns} />
      <FormFileUpload
        control={control}
        name="files"
        label={t('imports.file')}
        helper={t('imports.fileHelper')}
        purpose={purpose}
        filesOnly
        disabled={screen.saving}
      />
      {check && <ImportCheckCard check={check} ready={ready} advice={advice} />}
    </FormScreen>
  );
}
