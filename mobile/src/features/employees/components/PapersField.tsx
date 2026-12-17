import type { Control, FieldValues, Path } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { FormFileUpload } from '@/components';
import { useFormatters } from '@/localization';
import { MAX_FILES } from '@/validation/uploads';

import { PAPER } from '../constants/choices';

export interface PapersFieldProps<Values extends FieldValues> {
  control: Control<Values>;
  /** A field holding `UploadItem`s, such as `file_ids`. */
  name: Path<Values>;
}

/** The papers of a contract, a qualification, or a certificate: scans and photos (D-092). */
export function PapersField<Values extends FieldValues>({
  control,
  name,
}: PapersFieldProps<Values>) {
  const { t } = useTranslation();
  const format = useFormatters();
  return (
    <FormFileUpload
      control={control}
      name={name}
      label={t('employees.parts.papers')}
      helper={t('employees.parts.papersHelper', { max: format.number(MAX_FILES) })}
      purpose={PAPER}
      maxFiles={MAX_FILES}
    />
  );
}
