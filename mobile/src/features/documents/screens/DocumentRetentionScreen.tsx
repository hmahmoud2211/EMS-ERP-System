import { useTranslation } from 'react-i18next';

import { FormRecordPicker, FormScreen } from '@/components';

import { useDocumentRetentionScreen } from '../hooks/useDocumentRetentionScreen';

/** Chooses how long a document is kept, and what happens then. */
export function DocumentRetentionScreen() {
  const { t } = useTranslation();
  const { control, policies, policyLabel, screen } = useDocumentRetentionScreen();
  return (
    <FormScreen {...screen}>
      <FormRecordPicker
        control={control}
        name="retention_policy_id"
        label={t('documents.retention.policy')}
        helper={t('documents.retention.policyHelper')}
        source={policies}
        valueLabel={policyLabel}
        clearable
      />
    </FormScreen>
  );
}
