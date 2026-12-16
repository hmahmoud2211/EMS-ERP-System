import { useTranslation } from 'react-i18next';

import {
  FormDateField,
  FormRecordPicker,
  FormRecordsPicker,
  FormScreen,
  FormTextField,
  SectionHeader,
} from '@/components';

import { useScheduleAssignmentFormScreen } from '../hooks/useScheduleAssignmentFormScreen';

/** Who works a schedule, from when to when, and where. */
export function ScheduleAssignmentFormScreen() {
  const { t } = useTranslation();
  const form = useScheduleAssignmentFormScreen();
  const { screen, control } = form;
  return (
    <FormScreen {...screen}>
      {form.employee ? (
        <SectionHeader title={form.employee} />
      ) : (
        <FormRecordsPicker
          control={control}
          name="employees"
          label={t('attendance.fields.employees')}
          source={form.employees}
          required
        />
      )}
      <FormRecordPicker
        control={control}
        name="work_schedule_id"
        label={t('attendance.schedules.one')}
        source={form.schedules}
        valueLabel={form.scheduleName}
        onChosen={form.onScheduleChosen}
        disabled={form.editing}
        required
      />
      <FormDateField
        control={control}
        name="starts_on"
        label={t('attendance.assignments.startsOn')}
        helper={form.editing ? undefined : t('attendance.assignments.startsOnHelper')}
        required
      />
      <FormDateField
        control={control}
        name="ends_on"
        label={t('attendance.assignments.endsOn')}
        helper={t('attendance.assignments.endsOnHelper')}
        clearable
      />
      {form.cyclic && (
        <FormTextField
          control={control}
          name="cycle_offset"
          label={t('attendance.assignments.offset')}
          helper={t('attendance.assignments.offsetHelper')}
          keyboardType="number-pad"
          maxLength={3}
        />
      )}
      {form.places && (
        <FormRecordPicker
          control={control}
          name="business_location_id"
          label={t('attendance.fields.place')}
          helper={t('attendance.assignments.placeHelper')}
          source={form.places}
          valueLabel={form.placeName}
          clearable
        />
      )}
    </FormScreen>
  );
}
