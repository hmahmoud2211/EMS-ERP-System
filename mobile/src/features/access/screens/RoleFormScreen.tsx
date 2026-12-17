import { useTranslation } from 'react-i18next';

import { FormScreen, FormSelect, FormSwitch, FormTextField } from '@/components';

import { useRoleFormScreen } from '../hooks/useRoleFormScreen';

/** A new role, or a role's names: the route says which (`/new` or `/[roleId]/edit`). */
export function RoleFormScreen() {
  const { t } = useTranslation();
  const screen = useRoleFormScreen();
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
    </FormScreen>
  );
}
