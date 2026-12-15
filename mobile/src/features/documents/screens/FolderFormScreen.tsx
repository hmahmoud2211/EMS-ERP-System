import { useTranslation } from 'react-i18next';

import { AppText, FormRecordPicker, FormScreen, FormSelect, FormTextField } from '@/components';

import { useFolderFormScreen } from '../hooks/useFolderFormScreen';

/** A new folder, or a folder: the route says which (`/new` or `/[folderId]/edit`). */
export function FolderFormScreen() {
  const { t } = useTranslation();
  const { screen, control, levels, parents, parentLabel } = useFolderFormScreen();
  return (
    <FormScreen {...screen}>
      <FormTextField control={control} name="name" label={t('documents.folders.name')} required />
      <FormRecordPicker
        control={control}
        name="parent_id"
        label={t('documents.folders.parent')}
        source={parents}
        valueLabel={parentLabel}
        clearable
      />
      <FormSelect
        control={control}
        name="confidentiality"
        label={t('documents.fields.level')}
        options={levels}
        required
      />
      <AppText variant="caption" tone="secondary">
        {t('documents.folders.levelHelper')}
      </AppText>
    </FormScreen>
  );
}
