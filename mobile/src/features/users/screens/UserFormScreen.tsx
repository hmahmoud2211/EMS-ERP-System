import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionBar,
  AppButton,
  FormErrorMessage,
  FormSection,
  FormSelect,
  FormSwitch,
  FormTextField,
  QueryState,
  ScreenContainer,
} from '@/components';

import { useUserFormScreen } from '../hooks/useUserFormScreen';

/** A new account, or an account's details: the route says which (`/new` or `/[userId]/edit`). */
export function UserFormScreen() {
  const { t } = useTranslation();
  const screen = useUserFormScreen();
  const { control } = screen;
  if (!screen.allowed) return <AccessDeniedScreen title={screen.title} />;
  if (screen.loading) {
    return (
      <ScreenContainer title={screen.title}>
        <QueryState query={screen.loading} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer
      scroll
      title={screen.title}
      footer={
        <ActionBar>
          <AppButton label={t('actions.save')} onPress={screen.save} loading={screen.saving} />
        </ActionBar>
      }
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
      {screen.formError ? <FormErrorMessage message={screen.formError} /> : null}
    </ScreenContainer>
  );
}
