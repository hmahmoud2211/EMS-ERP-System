import { useTranslation } from 'react-i18next';

import { AppText, FormDateField, FormScreen, FormTextField } from '@/components';

import { useOutcomeScreen } from '../hooks/useOutcomeScreen';

/** What became of a tender, on what day: the route's `outcome` says which. Winning it takes the
 * value it was awarded for, and not bidding the reason why. */
export function TenderOutcomeScreen() {
  const { t } = useTranslation();
  const { screen, control, outcome, name, currency, earliest, today } = useOutcomeScreen();
  return (
    <FormScreen {...screen}>
      <AppText tone="secondary">{name}</AppText>
      <FormDateField
        control={control}
        name="outcome_on"
        label={t('tenders.fields.outcomeOn')}
        minimumDate={earliest}
        maximumDate={today}
        required
      />
      {outcome === 'award' && (
        <FormTextField
          control={control}
          name="awarded_value"
          label={t('tenders.fields.awardedValueIn', { currency })}
          keyboardType="decimal-pad"
          ltr
          required
        />
      )}
      <FormTextField
        control={control}
        name="note"
        label={t(
          outcome === 'decline' ? 'tenders.fields.declineReason' : 'tenders.fields.outcomeNote',
        )}
        multiline
        required={outcome === 'decline'}
      />
    </FormScreen>
  );
}
