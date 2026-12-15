import { useTranslation } from 'react-i18next';

import { CodeAndNames, FormRecordPicker, FormScreen, FormSwitch } from '@/components';

import { useCategoryFormScreen } from '../hooks/useCategoriesScreens';

/** A new kind of document, or one: the route says which (`/new` or `/[categoryId]`). */
export function CategoryFormScreen() {
  const { t } = useTranslation();
  const { screen, control, editing, policies, policyLabel } = useCategoryFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} codeLocked={editing} />
      <FormRecordPicker
        control={control}
        name="retention_policy_id"
        label={t('documents.retention.policy')}
        helper={t('documents.categories.policyHelper')}
        source={policies}
        valueLabel={policyLabel}
        clearable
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
