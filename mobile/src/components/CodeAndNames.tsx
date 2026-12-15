import type { Control, FieldValues, Path } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { FormTextField } from './FormTextField';

export interface CodeAndNamesProps<Values extends FieldValues> {
  control: Control<Values>;
  /** The code's field, or null for a record without one; the names' fields, `name_en` and
   * `name_ar` unless given. */
  code?: Path<Values> | null;
  /** The code can't change once the record exists. */
  codeLocked?: boolean;
  /** A lower-case code (`systemCodeField`), such as a workflow's. */
  systemCode?: boolean;
  english?: Path<Values>;
  arabic?: Path<Values>;
  /** Translated labels for the names, such as "Title in English". */
  labels?: { english: string; arabic: string };
}

/** A set-up record's code, then its name in English and in Arabic: one at least. */
export function CodeAndNames<Values extends FieldValues>({
  control,
  code = 'code' as Path<Values>,
  codeLocked = false,
  systemCode = false,
  english = 'name_en' as Path<Values>,
  arabic = 'name_ar' as Path<Values>,
  labels,
}: CodeAndNamesProps<Values>) {
  const { t } = useTranslation();
  const codeHelper = codeLocked
    ? 'records.fields.codeLocked'
    : systemCode
      ? 'records.fields.systemCodeHelper'
      : 'records.fields.codeHelper';
  return (
    <>
      {code && (
        <FormTextField
          control={control}
          name={code}
          label={t('records.fields.code')}
          helper={t(codeHelper)}
          editable={!codeLocked}
          required
          autoCapitalize={systemCode ? 'none' : 'characters'}
          autoComplete="off"
          ltr
        />
      )}
      <FormTextField
        control={control}
        name={english}
        label={labels?.english ?? t('records.fields.nameEn')}
        autoComplete="off"
        ltr
      />
      <FormTextField
        control={control}
        name={arabic}
        label={labels?.arabic ?? t('records.fields.nameAr')}
        autoComplete="off"
      />
    </>
  );
}
