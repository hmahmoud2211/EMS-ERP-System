import type { UseFormReturn } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import {
  AppButton,
  AppCard,
  AppText,
  FormDateField,
  FormErrorMessage,
  FormSection,
  FormTextField,
} from '@/components';
import { useFormatters } from '@/localization';

import { useScheduleRuns } from '../hooks/useScheduleRuns';
import { useWorkModeOptions } from '../hooks/useWorkModeOptions';
import type { ScheduleValues } from '../schemas/setUpSchemas';
import { ScheduledFields } from './ScheduledFields';

/** A rota that doesn't go by weeks: runs of days that are alike, such as four on and four off. */
export function ScheduleCycle({ form }: { form: UseFormReturn<ScheduleValues> }) {
  const { t } = useTranslation();
  const format = useFormatters();
  const modes = useWorkModeOptions();
  const { control, setValue } = form;
  const { rows, total, add, error } = useScheduleRuns(form);
  return (
    <>
      <FormDateField
        control={control}
        name="cycle_starts_on"
        label={t('attendance.schedules.startsOn')}
        helper={t('attendance.schedules.startsOnHelper')}
        required
      />
      <FormSection title={t('attendance.schedules.days')}>
        {rows.map(({ key, index, run, first, last, remove }) => (
          <AppCard key={key} title={t('attendance.schedules.daysFromTo', { first, last })}>
            <FormTextField
              control={control}
              name={`runs.${index}.length`}
              label={t('attendance.schedules.howMany')}
              keyboardType="number-pad"
              maxLength={3}
              required
            />
            <ScheduledFields
              control={control}
              setValue={setValue}
              at={`runs.${index}`}
              label={t('attendance.schedules.worked')}
              day={run}
              modes={modes}
            />
            {remove && (
              <AppButton
                label={t('attendance.schedules.removeDays')}
                onPress={remove}
                variant="tertiary"
              />
            )}
          </AppCard>
        ))}
        {error && <FormErrorMessage message={error} />}
        <AppText tone="secondary">
          {t('attendance.schedules.cycle', { days: format.days(String(total)) })}
        </AppText>
        <AppButton
          label={t('attendance.schedules.addDays')}
          icon="plus"
          onPress={add}
          variant="secondary"
        />
      </FormSection>
    </>
  );
}
