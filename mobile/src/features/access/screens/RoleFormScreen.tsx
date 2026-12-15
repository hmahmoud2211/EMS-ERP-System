import { useTranslation } from 'react-i18next';

import {
  AccessDeniedScreen,
  ActionBar,
  AppButton,
  FormErrorMessage,
  FormSelect,
  FormSwitch,
  FormTextField,
  QueryState,
  ScreenContainer,
} from '@/components';

import { useRoleFormScreen } from '../hooks/useRoleFormScreen';

/** A new role, or a role's names: the route says which (`/new` or `/[roleId]/edit`). */
export function RoleFormScreen() {
  const { t } = useTranslation();
  const screen = useRoleFormScreen();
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
      {!screen.editing && (
        <FormTextField
          control={control}
          name="code"
          label={t('access.role.code')}
          helper={t('access.role.codeHelper')}
          required
          autoCapitalize="none"
          autoComplete="off"
          ltr
        />
      )}
      <FormTextField control={control} name="name_en" label={t('access.role.nameEn')} ltr />
      <FormTextField control={control} name="name_ar" label={t('access.role.nameAr')} />
      {!screen.editing && (
        <FormSelect
          control={control}
          name="user_type"
          label={t('access.role.userType')}
          options={screen.accountTypes}
        />
      )}
      <FormSwitch
        control={control}
        name="requires_mfa"
        label={t('access.role.requiresMfa')}
        description={t('access.role.requiresMfaHelper')}
      />
      {screen.formError ? <FormErrorMessage message={screen.formError} /> : null}
    </ScreenContainer>
  );
}
