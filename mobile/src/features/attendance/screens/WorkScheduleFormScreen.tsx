import { useTranslation } from 'react-i18next';

import { CodeAndNames, FormRadioGroup, FormScreen, FormSwitch, FormTextField } from '@/components';

import { ScheduleCycle } from '../components/ScheduleCycle';
import { ScheduleWeek } from '../components/ScheduleWeek';
import { useScheduleFormScreen } from '../hooks/useScheduleFormScreen';

/** A new work schedule, or a schedule: a week, or a longer cycle, with a shift for its days. */
export function WorkScheduleFormScreen() {
  const { t } = useTranslation();
  const { screen, form, control, cyclic, kinds } = useScheduleFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} />
      <FormRadioGroup
        control={control}
        name="kind"
        label={t('attendance.schedules.kind')}
        options={kinds}
      />
      {cyclic ? <ScheduleCycle form={form} /> : <ScheduleWeek form={form} />}
      <FormSwitch
        control={control}
        name="follows_holidays"
        label={t('attendance.schedules.holidaysOff')}
        description={t('attendance.schedules.holidaysHelper')}
      />
      <FormTextField
        control={control}
        name="timezone"
        label={t('attendance.schedules.timeZone')}
        helper={t('attendance.schedules.timeZoneHelper')}
        autoCapitalize="none"
        autoComplete="off"
        ltr
      />
    </FormScreen>
  );
}
