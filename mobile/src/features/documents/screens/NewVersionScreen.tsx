import { useTranslation } from 'react-i18next';

import { FormFileUpload, FormScreen, FormTextField, NoticeCard } from '@/components';

import { useNewVersionScreen } from '../hooks/useNewVersionScreen';

/** Uploads a new version of a document, with what changed in it. */
export function NewVersionScreen() {
  const { t } = useTranslation();
  const { control, notice, screen } = useNewVersionScreen();
  return (
    <FormScreen {...screen}>
      {notice && <NoticeCard title={t('documents.actions.newVersion')} message={notice} />}
      <FormFileUpload
        control={control}
        name="file_id"
        label={t('documents.fields.file')}
        purpose="documents.version"
        required
      />
      <FormTextField
        control={control}
        name="change_note"
        label={t('documents.fields.changeNote')}
        multiline
      />
    </FormScreen>
  );
}
