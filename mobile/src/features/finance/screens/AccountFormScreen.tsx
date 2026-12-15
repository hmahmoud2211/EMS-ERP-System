import { useTranslation } from 'react-i18next';

import { CodeAndNames, FormRecordPicker, FormScreen, FormSelect, FormSwitch } from '@/components';

import { useAccountFormScreen } from '../hooks/useAccountFormScreen';

/** A new account, or one: the route says which (`/new` or `/[accountId]`). */
export function AccountFormScreen() {
  const { t } = useTranslation();
  const form = useAccountFormScreen();
  const { screen, control } = form;
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} />
      <FormSelect
        control={control}
        name="account_type"
        label={t('finance.accounts.type')}
        options={form.types}
        onChosen={form.typeChosen}
        disabled={form.editing}
        required
      />
      <FormSwitch
        control={control}
        name="is_postable"
        label={t('finance.accounts.postable')}
        description={t('finance.accounts.postableHelper')}
      />
      {form.typed && (
        <>
          <FormSelect
            control={control}
            name="subtype"
            label={t('finance.accounts.subtype')}
            options={form.subtypes}
            required={form.postable}
          />
          <FormRecordPicker
            control={control}
            name="parent_id"
            label={t('finance.accounts.parent')}
            helper={t('finance.accounts.parentHelper')}
            source={form.parents}
            valueLabel={form.parentLabel}
            clearable
          />
        </>
      )}
      {form.postable && (
        <FormSelect
          control={control}
          name="currency_code"
          label={t('finance.accounts.currency')}
          options={form.currencies}
          searchable
        />
      )}
    </FormScreen>
  );
}
