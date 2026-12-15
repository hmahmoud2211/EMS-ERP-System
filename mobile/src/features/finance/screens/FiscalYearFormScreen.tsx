import { useTranslation } from 'react-i18next';

import { FormScreen, FormTextField } from '@/components';

import { useFiscalYearFormScreen } from '../hooks/useFiscalYearFormScreen';

/** A new fiscal year, with its twelve monthly periods open. */
export function FiscalYearFormScreen() {
  const { t } = useTranslation();
  const { screen, control } = useFiscalYearFormScreen();
  return (
    <FormScreen {...screen}>
      <FormTextField
        control={control}
        name="start_year"
        label={t('finance.years.startYear')}
        helper={t('finance.years.startYearHelper')}
        keyboardType="number-pad"
        required
        ltr
      />
    </FormScreen>
  );
}
