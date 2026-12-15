import { useTranslation } from 'react-i18next';

import { FormDateField, FormScreen, FormSelect, FormTextField } from '@/components';

import { useExchangeRateFormScreen } from '../hooks/useExchangeRateFormScreen';

/** A currency's rate on a day: the route says which, or a new one. */
export function ExchangeRateFormScreen() {
  const { t } = useTranslation();
  const { screen, control, editing, currencies, helper } = useExchangeRateFormScreen();
  return (
    <FormScreen {...screen}>
      <FormSelect
        control={control}
        name="currency_code"
        label={t('finance.rates.currency')}
        options={currencies}
        disabled={editing}
        searchable
        required
      />
      <FormDateField
        control={control}
        name="rate_date"
        label={t('finance.rates.date')}
        disabled={editing}
        required
      />
      <FormTextField
        control={control}
        name="rate"
        label={t('finance.rates.rate')}
        helper={helper}
        keyboardType="decimal-pad"
        required
        ltr
      />
    </FormScreen>
  );
}
