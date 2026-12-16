import { useTranslation } from 'react-i18next';

import { FormRadioGroup, FormScreen, FormTextField } from '@/components';

import { useBankAccountFormScreen } from '../hooks/useBankAccountFormScreen';
import { useProfileChoices } from '../hooks/useProfileChoices';

/** A new bank account, or one without its number, which never changes: the route says which. */
export function BankAccountFormScreen() {
  const { t } = useTranslation();
  const { numberTypes } = useProfileChoices();
  const { screen, control, editing } = useBankAccountFormScreen();
  return (
    <FormScreen {...screen}>
      <FormTextField
        control={control}
        name="bank_name"
        label={t('employees.bank.bank')}
        autoComplete="off"
        required
      />
      <FormTextField
        control={control}
        name="holder_name"
        label={t('employees.bank.holder')}
        helper={t('employees.bank.holderHelper')}
        autoComplete="off"
        required
      />
      {!editing && (
        <>
          <FormRadioGroup
            control={control}
            name="number_type"
            label={t('employees.bank.numberType')}
            options={numberTypes}
          />
          <FormTextField
            control={control}
            name="number"
            label={t('employees.bank.number')}
            helper={t('employees.bank.numberHelper')}
            autoCapitalize="characters"
            autoComplete="off"
            autoCorrect={false}
            required
            ltr
          />
        </>
      )}
      <FormTextField
        control={control}
        name="swift_code"
        label={t('employees.bank.swift')}
        autoCapitalize="characters"
        autoComplete="off"
        autoCorrect={false}
        ltr
      />
      <FormTextField
        control={control}
        name="currency_code"
        label={t('employees.bank.currency')}
        helper={t('employees.bank.currencyHelper')}
        autoCapitalize="characters"
        autoComplete="off"
        maxLength={3}
        ltr
      />
    </FormScreen>
  );
}
