import { useTranslation } from 'react-i18next';

import { CodeAndNames, FormRadioGroup, FormScreen, FormSwitch, FormTextField } from '@/components';

import { useRetentionPolicyFormScreen } from '../hooks/useRetentionPolicyScreens';

/** A new retention policy, or one: the route says which (`/new` or `/[retentionPolicyId]`). */
export function RetentionPolicyFormScreen() {
  const { t } = useTranslation();
  const { screen, control, editing, actions } = useRetentionPolicyFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} codeLocked={editing} />
      <FormTextField
        control={control}
        name="retain_days"
        label={t('documents.retention.keepDays')}
        helper={t('documents.retention.keepDaysHelper')}
        keyboardType="number-pad"
        ltr
        required
      />
      <FormRadioGroup
        control={control}
        name="action"
        label={t('documents.retention.after')}
        options={actions}
        required
      />
      {editing && (
        <FormSwitch
          control={control}
          name="active"
          label={t('records.status.active')}
          description={t('records.activeHelper')}
        />
      )}
    </FormScreen>
  );
}
