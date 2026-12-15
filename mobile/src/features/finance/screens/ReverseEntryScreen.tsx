import { useTranslation } from 'react-i18next';

import { AppText, FormDateField, FormScreen, FormTextField } from '@/components';

import { useReverseEntryScreen } from '../hooks/useReverseEntryScreen';

/** Why a posted entry is undone, and on what day. */
export function ReverseEntryScreen() {
  const { t } = useTranslation();
  const { screen, control, number } = useReverseEntryScreen();
  return (
    <FormScreen {...screen} saveLabel={t('finance.entries.reverse')}>
      <AppText>{t('finance.entries.reverseIntro', { number })}</AppText>
      <FormTextField
        control={control}
        name="reason"
        label={t('finance.entries.reason')}
        helper={t('finance.entries.reasonHelper')}
        multiline
        required
      />
      <FormDateField
        control={control}
        name="reversal_date"
        label={t('finance.entries.reversalDate')}
        helper={t('finance.entries.reversalDateHelper')}
        clearable
      />
    </FormScreen>
  );
}
