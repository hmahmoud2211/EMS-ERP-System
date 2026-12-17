import { useTranslation } from 'react-i18next';

import { FormScreen, FormSection, FormSelect, FormSwitch, FormTextField } from '@/components';

import { useUserFormScreen } from '../hooks/useUserFormScreen';

/** A new account, or an account's details: the route says which (`/new` or `/[userId]/edit`). */
export function UserFormScreen() {
  const { t } = useTranslation();
  const screen = useUserFormScreen();
  const { control } = screen;
  return (
    <FormScreen
      title={screen.title}
      allowed={screen.allowed}
      loading={screen.loading}
      onSave={screen.save}
      saving={screen.saving}
      unsaved={screen.unsaved}
      formError={screen.formError}
    >
      <FormTextField
        control={control}
        name="display_name"
        label={t('users.fields.displayName')}
        required
        autoComplete="off"
      />
      <FormTextField
        control={control}
        name="email"
        label={t('users.fields.email')}
        required
        keyboardType="email-address"
        autoCapitalize="none"
        autoComplete="off"
        ltr
      />
      <FormTextField
        control={control}
        name="phone"
        label={t('users.fields.phone')}
        keyboardType="phone-pad"
        ltr
      />
      <FormSelect
        control={control}
        name="preferred_locale"
        label={t('users.fields.language')}
        options={screen.languages}
      />
      {!screen.editing && (
        <FormSection title={t('users.fields.password')}>
          <FormTextField
            control={control}
            name="password"
            label={t('users.fields.password')}
            helper={t('users.fields.passwordHelper')}
            required
            secureTextEntry
            autoComplete="off"
            textContentType="none"
            ltr
          />
          <FormSwitch
            control={control}
            name="must_change_password"
            label={t('users.fields.mustChange')}
          />
        </FormSection>
      )}
    </FormScreen>
  );
}
