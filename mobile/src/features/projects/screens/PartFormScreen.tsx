import { useTranslation } from 'react-i18next';

import { FormScreen, FormSelect, FormTextField } from '@/components';

import { usePartFormScreen } from '../hooks/useStructureScreens';

/** A part of a project's work: its name, what it is under, and its place there. */
export function PartFormScreen() {
  const { t } = useTranslation();
  const { screen, control, parents } = usePartFormScreen();
  return (
    <FormScreen {...screen}>
      <FormTextField control={control} name="name" label={t('projects.fields.name')} required />
      <FormSelect
        control={control}
        name="parent_id"
        label={t('projects.structure.under')}
        options={parents}
        searchable
      />
      <FormTextField
        control={control}
        name="position"
        label={t('projects.structure.position')}
        helper={t('projects.structure.positionHelper')}
        keyboardType="number-pad"
        ltr
      />
    </FormScreen>
  );
}
