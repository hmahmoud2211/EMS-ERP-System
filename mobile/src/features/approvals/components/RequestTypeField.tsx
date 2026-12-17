import type { Control, FieldValues, Path } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { FormSelect, type SelectOption } from '@/components';

export interface RequestTypeFieldProps<
  Values extends FieldValues & { request_type_id: string | null },
> {
  control: Control<Values>;
  /** From `useRequestTypeChoice`: none when there is only one, and then nothing is asked. */
  types: readonly SelectOption[];
}

/** Which of the organization's request types a record is sent as. */
export function RequestTypeField<Values extends FieldValues & { request_type_id: string | null }>({
  control,
  types,
}: RequestTypeFieldProps<Values>) {
  const { t } = useTranslation();
  if (types.length === 0) return null;
  return (
    <FormSelect
      control={control}
      name={'request_type_id' as Path<Values>}
      label={t('approvals.records.type')}
      options={types}
      required
    />
  );
}
