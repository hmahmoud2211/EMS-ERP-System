import { useTranslation } from 'react-i18next';

import {
  DetailRow,
  FormDateField,
  FormFileUpload,
  FormRecordPicker,
  FormScreen,
  FormTextField,
} from '@/components';
import { MAX_FILES } from '@/validation/uploads';

import { useAnnouncementFormScreen } from '../hooks/useAnnouncementFormScreen';

/** An announcement's words in one language or both, whom it is for, and until when. */
export function AnnouncementFormScreen() {
  const { t } = useTranslation();
  const form = useAnnouncementFormScreen();
  const { screen, control, everyone, told } = form;
  const audience = t('communication.fields.audience');
  return (
    <FormScreen {...screen}>
      <FormTextField control={control} name="title_en" label={t('communication.fields.titleEn')} />
      <FormTextField
        control={control}
        name="body_en"
        label={t('communication.fields.bodyEn')}
        multiline
      />
      <FormTextField control={control} name="title_ar" label={t('communication.fields.titleAr')} />
      <FormTextField
        control={control}
        name="body_ar"
        label={t('communication.fields.bodyAr')}
        multiline
      />
      {told === null ? (
        <FormRecordPicker
          control={control}
          name="department_id"
          label={audience}
          placeholder={everyone ? t('communication.audience.everyone') : undefined}
          helper={t(
            everyone ? 'communication.audience.helper' : 'communication.audience.ownHelper',
          )}
          source={form.departments}
          valueLabel={form.departmentLabel}
          clearable={everyone}
          required={!everyone}
        />
      ) : (
        <DetailRow label={audience} value={told} />
      )}
      <FormDateField
        control={control}
        name="expires_on"
        label={t('communication.fields.expiresOn')}
        helper={t('communication.expiresHelper')}
        minimumDate={form.today}
        clearable
      />
      <FormFileUpload
        control={control}
        name="files"
        label={t('communication.fields.files')}
        purpose="communication.attachment"
        maxFiles={MAX_FILES}
      />
    </FormScreen>
  );
}
