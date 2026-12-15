import type { Control, FieldValues, Path } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { FormTextField } from '@/components';

export interface CodeAndNamesProps<Values extends FieldValues> {
  control: Control<Values>;
  /** The code's field; the names' fields, `name_en` and `name_ar` unless given. */
  code?: Path<Values>;
  english?: Path<Values>;
  arabic?: Path<Values>;
  /** Translated labels for the names, such as "Title in English". */
  labels?: { english: string; arabic: string };
}

/** A structure record's code, then its name in English and in Arabic: one at least. */
export function CodeAndNames<Values extends FieldValues>({
  control,
  code = 'code' as Path<Values>,
  english = 'name_en' as Path<Values>,
  arabic = 'name_ar' as Path<Values>,
  labels,
}: CodeAndNamesProps<Values>) {
  const { t } = useTranslation();
  return (
    <>
      <FormTextField
        control={control}
        name={code}
        label={t('organizations.fields.code')}
        helper={t('organizations.fields.codeHelper')}
        required
        autoCapitalize="characters"
        autoComplete="off"
        ltr
      />
      <FormTextField
        control={control}
        name={english}
        label={labels?.english ?? t('organizations.fields.nameEn')}
        autoComplete="off"
        ltr
      />
      <FormTextField
        control={control}
        name={arabic}
        label={labels?.arabic ?? t('organizations.fields.nameAr')}
        autoComplete="off"
      />
    </>
  );
}
