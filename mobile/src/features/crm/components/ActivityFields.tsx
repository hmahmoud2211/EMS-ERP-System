import { useTranslation } from 'react-i18next';

import {
  DetailRow,
  FormDateField,
  FormRecordPicker,
  FormSection,
  FormSelect,
  FormSwitch,
  FormTextField,
} from '@/components';

import type { ActivityFieldsProps } from '../hooks/useActivityFormScreen';
import { OwnerField } from './OwnerField';

/** What it is and with whom, then when, and what came of it if it took place already. */
export function ActivityFields({ control, about, past, ...props }: ActivityFieldsProps) {
  const { t } = useTranslation();
  return (
    <>
      <FormSection>
        {about !== null && <DetailRow label={t('crm.activities.fields.about')} value={about} />}
        <FormSelect
          control={control}
          name="kind"
          label={t('crm.activities.fields.kind')}
          options={props.kinds}
          required
        />
        <FormTextField
          control={control}
          name="subject"
          label={t('crm.activities.fields.subject')}
          required
        />
        {about === null && (
          <FormRecordPicker
            control={control}
            name="customer_id"
            label={t('crm.leads.fields.customer')}
            source={props.customers}
            onChosen={props.onCustomer}
            required
          />
        )}
        <FormSelect
          control={control}
          name="contact_id"
          label={t('crm.opportunities.fields.contact')}
          options={props.contacts}
        />
      </FormSection>
      <FormSection title={t('crm.activities.fields.when')}>
        {props.asksDone && (
          <FormSwitch
            control={control}
            name="done"
            label={t('crm.activities.fields.done')}
            description={t('crm.activities.doneHelper')}
          />
        )}
        <FormDateField
          control={control}
          name="date"
          label={t('crm.activities.fields.date')}
          required
        />
        <FormDateField
          control={control}
          name="time"
          mode="time"
          label={t('crm.activities.fields.time')}
          required
        />
        {!past && (
          <FormSelect
            control={control}
            name="reminder"
            label={t('crm.activities.fields.reminder')}
            options={props.reminders}
          />
        )}
        <OwnerField
          control={control}
          name="owner_user_id"
          label={t('crm.activities.fields.owner')}
          helper={t('crm.ownerHelper')}
          choice={props.owner}
        />
      </FormSection>
      <FormSection title={t('crm.leads.more')}>
        <FormTextField
          control={control}
          name="notes"
          label={t('crm.customers.fields.notes')}
          multiline
        />
        {past && (
          <FormTextField
            control={control}
            name="result"
            label={t('crm.activities.fields.result')}
            multiline
          />
        )}
      </FormSection>
    </>
  );
}
