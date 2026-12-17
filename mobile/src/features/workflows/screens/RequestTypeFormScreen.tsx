import { useTranslation } from 'react-i18next';

import {
  CodeAndNames,
  FormRecordPicker,
  FormScreen,
  FormSelect,
  FormSwitch,
  FormTextField,
} from '@/components';

import { useRequestTypeFormScreen } from '../hooks/useRequestTypeFormScreen';

/** A new kind of request, or one: what it is called, its form, and who approves it. */
export function RequestTypeFormScreen() {
  const { t } = useTranslation();
  const form = useRequestTypeFormScreen();
  const { screen, control, editing } = form;
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} codeLocked={editing} systemCode />
      <FormTextField
        control={control}
        name="description_en"
        label={t('workflows.fields.descriptionEn')}
        multiline
      />
      <FormTextField
        control={control}
        name="description_ar"
        label={t('workflows.fields.descriptionAr')}
        multiline
      />
      <FormSelect
        control={control}
        name="entity_type"
        label={t('workflows.fields.kind')}
        options={form.kinds}
        onChosen={form.clearWorkflow}
        disabled={editing}
        required
      />
      {form.generic && (
        <FormRecordPicker
          control={control}
          name="form_definition_id"
          label={t('workflows.fields.form')}
          helper={t('workflows.formHelper')}
          source={form.forms}
          valueLabel={form.formLabel}
          required
        />
      )}
      <FormRecordPicker
        control={control}
        name="workflow_definition_id"
        label={t('workflows.one')}
        helper={t('workflows.workflowHelper')}
        source={form.workflows}
        valueLabel={form.workflowLabel}
        required
      />
      {form.audience && (
        <FormRecordPicker
          {...form.audience}
          control={control}
          name="department_id"
          label={t('workflows.fields.audience')}
          placeholder={t('workflows.everyone')}
          helper={t('workflows.audienceHelper')}
          clearable
        />
      )}
      <FormSelect
        control={control}
        name="icon"
        label={t('workflows.fields.icon')}
        options={form.icons}
      />
      <FormTextField
        control={control}
        name="display_order"
        label={t('workflows.fields.order')}
        helper={t('workflows.orderHelper')}
        keyboardType="number-pad"
        required
        ltr
      />
      {editing && (
        <FormSwitch
          control={control}
          name="active"
          label={t('records.status.active')}
          description={t('workflows.requestTypes.activeHelper')}
        />
      )}
    </FormScreen>
  );
}
