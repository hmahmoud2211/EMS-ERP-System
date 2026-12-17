import type { Control, FieldValues, Path } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { FormTextField, type SelectOption } from '@/components';
import { RequestTypeField } from '@/features/approvals';

export interface RequestFieldsProps<
  Values extends FieldValues & { reason: string; request_type_id: string | null },
> {
  control: Control<Values>;
  /** The request types to choose from; none when there is only one (`useRequestTypeChoice`). */
  types: readonly SelectOption[];
}

/** What every request about a day ends with: the reason, and which kind of request it is. */
export function RequestFields<
  Values extends FieldValues & { reason: string; request_type_id: string | null },
>({ control, types }: RequestFieldsProps<Values>) {
  const { t } = useTranslation();
  return (
    <>
      <FormTextField
        control={control}
        name={'reason' as Path<Values>}
        label={t('attendance.requests.reason')}
        multiline
        required
      />
      <RequestTypeField control={control} types={types} />
    </>
  );
}
