import { useTranslation } from 'react-i18next';

import { AppText, DetailRow, FormScreen, FormSelect } from '@/components';

import { useTimesheetSettingsScreen } from '../hooks/useTimesheetSettingsScreen';

/** Which day begins a week, and the week that is on. */
export function TimesheetSettingsScreen() {
  const { t } = useTranslation();
  const { screen, control, editable, locked, week, weekdays } = useTimesheetSettingsScreen();
  return (
    <FormScreen {...screen}>
      <FormSelect
        control={control}
        name="week_start"
        label={t('timesheets.settings.weekStart')}
        options={weekdays}
        disabled={!editable}
        required
      />
      <AppText tone="secondary">
        {t(locked ? 'timesheets.settings.locked' : 'timesheets.settings.helper')}
      </AppText>
      <DetailRow label={t('timesheets.settings.current')} value={week} />
    </FormScreen>
  );
}
