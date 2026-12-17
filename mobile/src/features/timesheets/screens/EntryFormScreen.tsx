import { useTranslation } from 'react-i18next';

import {
  AppText,
  FormDuration,
  FormRecordPicker,
  FormScreen,
  FormSelect,
  FormTextField,
} from '@/components';

import { useEntryFormScreen } from '../hooks/useEntryFormScreen';

/** Some time of one's own week: which day, what it went into, and how long. */
export function EntryFormScreen() {
  const { t } = useTranslation();
  const { screen, control, setValue, problem, days, activities, ...centers } = useEntryFormScreen();
  return (
    <FormScreen {...screen}>
      {problem && <AppText tone="secondary">{problem}</AppText>}
      <FormSelect
        control={control}
        name="work_date"
        label={t('timesheets.fields.day')}
        options={days}
        required
      />
      <FormSelect
        control={control}
        name="activity_code_id"
        label={t('timesheets.fields.activity')}
        options={activities}
        searchable
        required
      />
      <FormDuration control={control} />
      {centers.canCharge && (
        <FormRecordPicker
          control={control}
          name="cost_center_id"
          label={t('timesheets.fields.costCenter')}
          helper={t('timesheets.fields.costCenterHelper')}
          source={centers.costCenters}
          valueLabel={centers.costCenterName}
          onChosen={(option) => setValue('cost_center_name', option?.label ?? '')}
          clearable
        />
      )}
      <FormTextField control={control} name="note" label={t('timesheets.fields.note')} multiline />
    </FormScreen>
  );
}
