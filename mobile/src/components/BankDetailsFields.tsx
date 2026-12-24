import type { Control } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { type BankDetailsValues, NUMBER_TYPES } from '@/validation/bankDetails';

import { FormRadioGroup } from './FormRadioGroup';
import { FormTextField } from './FormTextField';

export interface BankDetailsFieldsProps {
  control: Control<BankDetailsValues>;
  /** Whether it is kept already: its number never changes. */
  editing?: boolean;
}

/** The fields of an employee's or a supplier's bank account (`createBankDetailsSchema`). */
export function BankDetailsFields({ control, editing = false }: BankDetailsFieldsProps) {
  const { t } = useTranslation();
  return (
    <>
      <FormTextField
        control={control}
        name="bank_name"
        label={t('bank.bank')}
        autoComplete="off"
        required
      />
      <FormTextField
        control={control}
        name="holder_name"
        label={t('bank.holder')}
        helper={t('bank.holderHelper')}
        autoComplete="off"
        required
      />
      {!editing && (
        <>
          <FormRadioGroup
            control={control}
            name="number_type"
            label={t('bank.numberType')}
            options={NUMBER_TYPES.map((value) => ({
              value,
              label: t(`bank.numberTypes.${value}`),
            }))}
          />
          <FormTextField
            control={control}
            name="number"
            label={t('bank.number')}
            helper={t('bank.numberHelper')}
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
        label={t('bank.swift')}
        autoCapitalize="characters"
        autoComplete="off"
        autoCorrect={false}
        ltr
      />
      <FormTextField
        control={control}
        name="currency_code"
        label={t('bank.currency')}
        helper={t('bank.currencyHelper')}
        autoCapitalize="characters"
        autoComplete="off"
        maxLength={3}
        ltr
      />
    </>
  );
}
