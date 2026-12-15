import { useTranslation } from 'react-i18next';

import {
  CodeAndNames,
  FormRecordsPicker,
  FormScreen,
  FormSection,
  FormTextField,
} from '@/components';

import { WorkingDayFields } from '../components/WorkingDayFields';
import { useWorkCalendarFormScreen } from '../hooks/useWorkCalendarFormScreen';

/** A work calendar's names, its week, and the branches that use it instead of the default. */
export function WorkCalendarFormScreen() {
  const { t } = useTranslation();
  const { screen, control, branches, days, fillHours } = useWorkCalendarFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} code={null} />
      <FormSection title={t('calendar.workCalendars.hours')}>
        {days.map((day, index) => (
          <WorkingDayFields
            key={day.weekday}
            control={control}
            index={index}
            day={day}
            onSwitchedOn={() => fillHours(index)}
          />
        ))}
      </FormSection>
      <FormTextField
        control={control}
        name="timezone"
        label={t('calendar.workCalendars.timeZone')}
        helper={t('calendar.workCalendars.timeZoneHelper')}
        autoCapitalize="none"
        autoComplete="off"
        ltr
      />
      <FormRecordsPicker
        control={control}
        name="branches"
        label={t('calendar.workCalendars.branches')}
        helper={t('calendar.workCalendars.branchesHelper')}
        source={branches}
      />
    </FormScreen>
  );
}
