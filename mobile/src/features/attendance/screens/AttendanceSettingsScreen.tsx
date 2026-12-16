import { useTranslation } from 'react-i18next';

import { FormDateField, FormScreen, FormSection, FormSwitch, FormTextField } from '@/components';

import { useAttendanceSettingsScreen } from '../hooks/useAttendanceSettingsScreen';

const NUMBERS = {
  lateness: ['late_grace_minutes', 'early_leave_grace_minutes'],
  limits: ['correction_days', 'offline_hours'],
} as const;

/** How attendance is counted: what is still on time, absences, and the time limits. */
export function AttendanceSettingsScreen() {
  const { t } = useTranslation();
  const { screen, control, editable, recordsAbsences, asksLocation } =
    useAttendanceSettingsScreen();
  const numbers = (section: keyof typeof NUMBERS) =>
    NUMBERS[section].map((name) => (
      <FormTextField
        key={name}
        control={control}
        name={name}
        label={t(`attendance.settings.${name}`)}
        helper={t(`attendance.settings.${name}_helper`)}
        keyboardType="number-pad"
        maxLength={3}
        editable={editable}
        required
      />
    ));
  return (
    <FormScreen {...screen}>
      <FormSection title={t('attendance.settings.lateness')}>{numbers('lateness')}</FormSection>
      <FormSection title={t('attendance.settings.absences')}>
        <FormSwitch
          control={control}
          name="records_absences"
          label={t('attendance.settings.records_absences')}
          description={t('attendance.settings.records_absences_helper')}
          disabled={!editable}
        />
        {recordsAbsences && (
          <FormDateField
            control={control}
            name="absences_from"
            label={t('attendance.settings.absences_from')}
            disabled={!editable}
            required
          />
        )}
      </FormSection>
      <FormSection title={t('attendance.settings.limits')}>{numbers('limits')}</FormSection>
      {asksLocation && (
        <FormSection title={t('attendance.settings.location')}>
          <FormSwitch
            control={control}
            name="location_required"
            label={t('attendance.settings.location_required')}
            description={t('attendance.settings.location_required_helper')}
            disabled={!editable}
          />
        </FormSection>
      )}
    </FormScreen>
  );
}
