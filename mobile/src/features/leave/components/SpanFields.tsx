import type { Control, FieldValues, Path } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import {
  FormDateField,
  FormRadioGroup,
  FormSelect,
  FormSwitch,
  type SelectOption,
} from '@/components';

import type { SpanValues } from '../schemas/leaveSchemas';
import { DAY_PARTS } from '../utils/leaveDays';

export interface SpanFieldsProps<Values extends SpanValues & FieldValues> {
  control: Control<Values>;
  /** From `useLeaveSpan`. */
  span: {
    types: readonly SelectOption[];
    /** Which halves may be chosen: of the only day, of the first and last, or none. */
    halves: 'day' | 'ends' | null;
    earliest: string | undefined;
    onStartChosen: (date: string) => void;
  };
}

/** Which leave, and from when to when. */
export function SpanFields<Values extends SpanValues & FieldValues>({
  control,
  span,
}: SpanFieldsProps<Values>) {
  const { t } = useTranslation();
  const name = (field: keyof SpanValues) => field as Path<Values>;
  return (
    <>
      <FormSelect
        control={control}
        name={name('leave_type_id')}
        label={t('leave.fields.type')}
        options={span.types}
        required
      />
      <FormDateField
        control={control}
        name={name('starts_on')}
        label={t('leave.fields.startsOn')}
        minimumDate={span.earliest}
        onChosen={span.onStartChosen}
        required
      />
      <FormDateField
        control={control}
        name={name('ends_on')}
        label={t('leave.fields.endsOn')}
        minimumDate={span.earliest}
        required
      />
      {span.halves === 'day' && (
        <FormRadioGroup
          control={control}
          name={name('day_part')}
          label={t('leave.parts.label')}
          options={DAY_PARTS.map((part) => ({ value: part, label: t(`leave.parts.${part}`) }))}
        />
      )}
      {span.halves === 'ends' && (
        <>
          <FormSwitch
            control={control}
            name={name('starts_midday')}
            label={t('leave.parts.startsMidday')}
          />
          <FormSwitch
            control={control}
            name={name('ends_midday')}
            label={t('leave.parts.endsMidday')}
          />
        </>
      )}
    </>
  );
}
