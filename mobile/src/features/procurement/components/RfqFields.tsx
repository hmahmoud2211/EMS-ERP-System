import { useTranslation } from 'react-i18next';

import {
  FormDateField,
  FormMultiSelect,
  FormRecordPicker,
  FormRecordsPicker,
  FormTextField,
  NoticeCard,
} from '@/components';

import type { RfqFieldsProps } from '../hooks/useRfqFormScreen';

/** What suppliers are asked to quote for, and by when. */
export function RfqFields({ control, editing, sent, ...props }: RfqFieldsProps) {
  const { t } = useTranslation();
  const day = (
    <FormDateField
      control={control}
      name="respond_by"
      label={t('procurement.rfqs.fields.respondBy')}
      clearable
    />
  );
  if (sent) {
    return (
      <>
        <NoticeCard
          title={t('procurement.rfqs.actions.day')}
          message={t('procurement.rfqs.onlyDay')}
        />
        {day}
      </>
    );
  }
  return (
    <>
      <FormRecordPicker
        control={control}
        name="purchase_request_id"
        label={t('procurement.rfqs.fields.request')}
        helper={editing ? undefined : t('procurement.rfqs.chooseMessage')}
        source={props.requests}
        valueLabel={props.requestLabel}
        disabled={editing}
        required
      />
      <FormTextField
        control={control}
        name="title"
        label={t('procurement.rfqs.fields.title')}
        required
      />
      {props.lines.length > 0 && (
        <FormMultiSelect
          control={control}
          name="request_line_ids"
          label={t('procurement.rfqs.fields.lines')}
          options={props.lines}
          required
        />
      )}
      {!editing && (
        <FormRecordsPicker
          control={control}
          name="suppliers"
          label={t('procurement.rfqs.fields.suppliers')}
          source={props.suppliers}
        />
      )}
      {day}
      <FormTextField
        control={control}
        name="notes"
        label={t('procurement.rfqs.fields.notes')}
        helper={t('procurement.rfqs.fields.notesHelper')}
        multiline
      />
    </>
  );
}
