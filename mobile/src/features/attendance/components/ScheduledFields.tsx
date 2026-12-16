import type { Control, UseFormSetValue } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { FormRecordPicker, FormSelect, FormSwitch, type SelectOption } from '@/components';

import { useShiftSource } from '../hooks/useSetUpQueries';
import type { ScheduleValues } from '../schemas/setUpSchemas';

export interface ScheduledFieldsProps {
  control: Control<ScheduleValues>;
  setValue: UseFormSetValue<ScheduleValues>;
  /** A weekday, or a run of days that are alike. */
  at: `week.${number}` | `runs.${number}`;
  /** Translated: the weekday, or "Worked". */
  label: string;
  day: Pick<ScheduleValues['week'][number], 'works' | 'shift_name'>;
  modes: readonly SelectOption[];
  onSwitchedOn?: () => void;
}

/** Whether a day of a schedule is worked, which shift, and where. */
export function ScheduledFields({
  control,
  setValue,
  at,
  label,
  day,
  modes,
  onSwitchedOn,
}: ScheduledFieldsProps) {
  const { t } = useTranslation();
  const shifts = useShiftSource();
  return (
    <>
      <FormSwitch
        control={control}
        name={`${at}.works`}
        label={label}
        onSwitched={(on) => on && onSwitchedOn?.()}
      />
      {day.works && (
        <>
          <FormRecordPicker
            control={control}
            name={`${at}.shift_id`}
            label={t('attendance.shifts.one')}
            source={shifts}
            valueLabel={day.shift_name}
            onChosen={(option) => setValue(`${at}.shift_name`, option?.label ?? '')}
            required
          />
          <FormSelect
            control={control}
            name={`${at}.work_mode`}
            label={t('attendance.fields.where')}
            options={modes}
          />
        </>
      )}
    </>
  );
}
