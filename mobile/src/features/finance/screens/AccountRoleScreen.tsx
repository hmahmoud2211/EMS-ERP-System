import { useTranslation } from 'react-i18next';

import { FormRecordPicker, FormScreen } from '@/components';

import { useAccountRoleScreen } from '../hooks/useAccountRoleScreen';

/** The account that postings use for one role. */
export function AccountRoleScreen() {
  const { t } = useTranslation();
  const { screen, control, source, accountLabel, types } = useAccountRoleScreen();
  return (
    <FormScreen {...screen}>
      <FormRecordPicker
        control={control}
        name="account_id"
        label={t('finance.accounts.one')}
        helper={t('finance.roles.helper', { types: types.join(t('app.listSeparator')) })}
        source={source}
        valueLabel={accountLabel}
        required
      />
    </FormScreen>
  );
}
