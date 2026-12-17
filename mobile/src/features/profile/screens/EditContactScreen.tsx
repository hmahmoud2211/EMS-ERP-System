import { useTranslation } from 'react-i18next';

import {
  ActionBar,
  AppButton,
  FormErrorMessage,
  FormTextField,
  ScreenContainer,
  UnsavedEntries,
} from '@/components';

import { useEditContactScreen } from '../hooks/useEditContactScreen';

export function EditContactScreen() {
  const { t } = useTranslation();
  const edit = useEditContactScreen();
  return (
    <ScreenContainer
      scroll
      title={t('profile.editContact')}
      footer={
        <ActionBar>
          <AppButton label={t('actions.save')} onPress={edit.save} loading={edit.saving} />
        </ActionBar>
      }
    >
      {edit.unsaved && <UnsavedEntries />}
      <FormTextField
        control={edit.control}
        name="phone"
        label={t('profile.phone')}
        helper={t('profile.phoneHelper')}
        keyboardType="phone-pad"
        textContentType="telephoneNumber"
        autoComplete="tel"
        ltr
        onSubmitEditing={edit.save}
      />
      {edit.formError ? <FormErrorMessage message={edit.formError} /> : null}
    </ScreenContainer>
  );
}
