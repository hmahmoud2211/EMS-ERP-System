import { useTranslation } from 'react-i18next';

import { AppCard, DetailRow, FormCurrencyField, FormScreen } from '@/components';

import { useFinanceSettingsScreen } from '../hooks/useFinanceSettingsScreen';

/** The base currency, and the amount above which posting an entry takes two people. */
export function FinanceSettingsScreen() {
  const { t } = useTranslation();
  const { screen, control, base, editable } = useFinanceSettingsScreen();
  return (
    <FormScreen {...screen}>
      <AppCard>
        <DetailRow label={t('finance.settings.base')} value={base} ltr />
      </AppCard>
      <FormCurrencyField
        control={control}
        name="threshold"
        label={t('finance.settings.threshold')}
        helper={t('finance.settings.thresholdHelper')}
        currencies={[base]}
        disabled={!editable}
      />
    </FormScreen>
  );
}
