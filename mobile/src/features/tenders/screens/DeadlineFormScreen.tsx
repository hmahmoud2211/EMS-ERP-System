import { useTranslation } from 'react-i18next';

import { DetailRow, FormDateField, FormScreen, FormSelect, FormTextField } from '@/components';

import { useDeadlineFormScreen } from '../hooks/useDeadlineFormScreen';

/** A tender's deadline: its kind, its day and time, and its owner's reminder. */
export function DeadlineFormScreen() {
  const { t } = useTranslation();
  const { screen, control, kind, kindLabel, kinds, reminders } = useDeadlineFormScreen();
  return (
    <FormScreen {...screen}>
      {kindLabel ? (
        <DetailRow label={t('tenders.deadlines.fields.kind')} value={kindLabel} />
      ) : (
        <FormSelect
          control={control}
          name="kind"
          label={t('tenders.deadlines.fields.kind')}
          options={kinds}
          required
        />
      )}
      {kind === 'other' && (
        <FormTextField
          control={control}
          name="title"
          label={t('tenders.deadlines.fields.title')}
          required
        />
      )}
      <FormDateField
        control={control}
        name="date"
        label={t('tenders.deadlines.fields.date')}
        required
      />
      <FormDateField
        control={control}
        name="time"
        mode="time"
        label={t('tenders.deadlines.fields.time')}
        required
      />
      <FormSelect
        control={control}
        name="reminder"
        label={t('tenders.deadlines.fields.reminder')}
        options={reminders}
      />
    </FormScreen>
  );
}
