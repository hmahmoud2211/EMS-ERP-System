import { useTranslation } from 'react-i18next';

import { AppText, DetailRow, FormScreen, FormSelect } from '@/components';

import { useLeaveSettingsScreen } from '../hooks/useLeaveSettingsScreen';

/** The leave year: which month begins it, and the one that is on. */
export function LeaveSettingsScreen() {
  const { t } = useTranslation();
  const { screen, control, editable, locked, year, months } = useLeaveSettingsScreen();
  return (
    <FormScreen {...screen}>
      <FormSelect
        control={control}
        name="year_start_month"
        label={t('leave.settings.yearStart')}
        options={months}
        disabled={!editable}
        required
      />
      <AppText tone="secondary">
        {t(locked ? 'leave.settings.locked' : 'leave.settings.helper')}
      </AppText>
      <DetailRow label={t('leave.settings.current')} value={year} />
    </FormScreen>
  );
}
