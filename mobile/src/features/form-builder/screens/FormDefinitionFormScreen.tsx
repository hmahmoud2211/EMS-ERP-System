import { useTranslation } from 'react-i18next';

import { CodeAndNames, FormScreen, FormSwitch } from '@/components';

import { useFormDefinitionFormScreen } from '../hooks/useFormDefinitionFormScreen';

/** A new request form, or one's names: the route says which. */
export function FormDefinitionFormScreen() {
  const { t } = useTranslation();
  const { screen, control, editing } = useFormDefinitionFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} codeLocked={editing} systemCode />
      {editing && (
        <FormSwitch
          control={control}
          name="active"
          label={t('records.status.active')}
          description={t('formBuilder.activeHelper')}
        />
      )}
    </FormScreen>
  );
}
