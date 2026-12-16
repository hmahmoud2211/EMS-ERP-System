import { useTranslation } from 'react-i18next';

import {
  AppText,
  FormDateField,
  FormRadioGroup,
  FormRecordPicker,
  FormRecordsPicker,
  FormScreen,
  FormSelect,
} from '@/components';

import { useShiftAssignmentFormScreen } from '../hooks/useShiftAssignmentFormScreen';

/** Another shift than the schedule's for some days, or days off. */
export function ShiftAssignmentFormScreen() {
  const { t } = useTranslation();
  const { screen, control, works, ...form } = useShiftAssignmentFormScreen();
  return (
    <FormScreen {...screen}>
      <AppText tone="secondary">{t('attendance.assignments.shiftExplained')}</AppText>
      <FormRecordsPicker
        control={control}
        name="employees"
        label={t('attendance.fields.employees')}
        source={form.employees}
        required
      />
      <FormRadioGroup
        control={control}
        name="kind"
        label={t('attendance.assignments.what')}
        options={form.kinds}
      />
      {works && (
        <>
          <FormRecordPicker
            control={control}
            name="shift_id"
            label={t('attendance.shifts.one')}
            source={form.shifts}
            required
          />
          <FormSelect
            control={control}
            name="work_mode"
            label={t('attendance.fields.where')}
            options={form.modes}
          />
          {form.places && (
            <FormRecordPicker
              control={control}
              name="business_location_id"
              label={t('attendance.fields.place')}
              helper={t('attendance.assignments.shiftPlaceHelper')}
              source={form.places}
              clearable
            />
          )}
        </>
      )}
      <FormDateField
        control={control}
        name="starts_on"
        label={t('attendance.assignments.startsOn')}
        required
      />
      <FormDateField
        control={control}
        name="ends_on"
        label={t('attendance.assignments.endsOn')}
        helper={t('attendance.assignments.sameDayHelper')}
        clearable
      />
    </FormScreen>
  );
}
