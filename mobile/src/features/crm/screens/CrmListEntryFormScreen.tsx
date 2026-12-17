import { useTranslation } from 'react-i18next';

import { CodeAndNames, FormScreen, FormSwitch } from '@/components';

import { useCrmListEntryFormScreen } from '../hooks/useCrmListEntryFormScreen';

/** A segment, a lead source, or a reason for losing. */
export function CrmListEntryFormScreen() {
  const { t } = useTranslation();
  const { screen, control, editing } = useCrmListEntryFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} code={null} />
      {editing && (
        <FormSwitch
          control={control}
          name="active"
          label={t('crm.inUse')}
          description={t('crm.lists.activeHelper')}
        />
      )}
    </FormScreen>
  );
}
