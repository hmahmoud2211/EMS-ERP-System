import { useTranslation } from 'react-i18next';

import { FormRecordPicker, FormRecordsPicker, FormSelect, FormTextField } from '@/components';

import type { useEventFormScreen } from '../hooks/useEventFormScreen';
import { EventTimes } from './EventTimes';

export type EventFieldsProps = ReturnType<typeof useEventFormScreen>['fields'];

/** An event's fields: what and when, who sees it, and who is invited. */
export function EventFields({ control, ...props }: EventFieldsProps) {
  const { t } = useTranslation();
  return (
    <>
      <FormTextField control={control} name="title" label={t('calendar.fields.title')} required />
      <EventTimes control={control} allDay={props.allDay} />
      <FormTextField control={control} name="location" label={t('calendar.fields.location')} />
      <FormSelect
        control={control}
        name="event_type"
        label={t('calendar.fields.type')}
        options={props.types}
        required
      />
      {props.audiences.length > 1 && (
        <FormSelect
          control={control}
          name="visibility"
          label={t('calendar.fields.audience')}
          options={props.audiences}
          required
        />
      )}
      {props.ofDepartment && (
        <FormRecordPicker
          control={control}
          name="department_id"
          label={t('calendar.fields.department')}
          helper={t('calendar.departmentHelper')}
          source={props.departments}
          valueLabel={props.departmentLabel}
          required
        />
      )}
      {props.canInvite && (
        <FormRecordsPicker
          control={control}
          name="attendees"
          label={t('calendar.fields.attendees')}
          helper={t('calendar.attendeesHelper')}
          source={props.people}
        />
      )}
      <FormSelect
        control={control}
        name="reminder"
        label={t('calendar.fields.reminder')}
        options={props.reminders}
      />
      <FormTextField
        control={control}
        name="description"
        label={t('calendar.fields.description')}
        multiline
      />
    </>
  );
}
