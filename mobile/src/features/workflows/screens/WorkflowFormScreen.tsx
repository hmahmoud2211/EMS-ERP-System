import { useTranslation } from 'react-i18next';

import { CodeAndNames, FormScreen, FormSelect, FormSwitch } from '@/components';

import { useWorkflowFormScreen } from '../hooks/useWorkflowFormScreen';

/** A new workflow, or one's names and rules: the route says which. */
export function WorkflowFormScreen() {
  const { t } = useTranslation();
  const { screen, control, editing, kinds } = useWorkflowFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} codeLocked={editing} systemCode />
      <FormSelect
        control={control}
        name="entity_type"
        label={t('workflows.fields.kind')}
        options={kinds}
        disabled={editing}
        required
      />
      <FormSwitch
        control={control}
        name="cancellable_in_review"
        label={t('workflows.fields.cancellable')}
        description={t('workflows.cancellableHelper')}
      />
      {editing && (
        <FormSwitch
          control={control}
          name="active"
          label={t('records.status.active')}
          description={t('workflows.activeHelper')}
        />
      )}
    </FormScreen>
  );
}
