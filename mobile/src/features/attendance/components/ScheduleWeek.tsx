import { type UseFormReturn, useFormState, useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { AppCard, FormErrorMessage, FormSection } from '@/components';
import { useFormatters } from '@/localization';

import { useWorkModeOptions } from '../hooks/useWorkModeOptions';
import type { ScheduleValues } from '../schemas/setUpSchemas';
import { ScheduledFields } from './ScheduledFields';

/** A weekly schedule's days, in the order of the calendar's. */
export function ScheduleWeek({ form }: { form: UseFormReturn<ScheduleValues> }) {
  const { t } = useTranslation();
  const format = useFormatters();
  const modes = useWorkModeOptions();
  const { control, getValues, setValue } = form;
  const week = useWatch({ control, name: 'week' });
  const { errors } = useFormState({ control, name: 'week' });
  const problem = errors.week?.root?.message ?? errors.week?.message;
  /** A day just switched on starts with the shift of the one before it. */
  const fill = (index: number) => {
    const days = getValues('week');
    const before = days.slice(0, index).findLast((day) => day.works && day.shift_id);
    const day = days[index];
    if (!before || !day || day.shift_id) return;
    const { shift_id, shift_name, work_mode } = before;
    setValue(`week.${index}`, { ...day, shift_id, shift_name, work_mode }, { shouldDirty: true });
  };
  return (
    <FormSection title={t('attendance.schedules.days')}>
      {week.map((day, index) => (
        <AppCard key={day.weekday}>
          <ScheduledFields
            control={control}
            setValue={setValue}
            at={`week.${index}`}
            label={format.weekday(day.weekday)}
            day={day}
            modes={modes}
            onSwitchedOn={() => fill(index)}
          />
        </AppCard>
      ))}
      {problem && <FormErrorMessage message={problem} />}
    </FormSection>
  );
}
