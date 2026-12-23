import { useTranslation } from 'react-i18next';

import { AppText, FormDateField, FormScreen, FormTextField } from '@/components';

import { useVariationAnswerScreen } from '../hooks/useVariationAnswerScreen';

/** The day the customer accepted or declined a variation, and what they said: the route's
 * `answer` says which. */
export function VariationAnswerScreen() {
  const { t } = useTranslation();
  const { screen, control, accepting, name, earliest, today } = useVariationAnswerScreen();
  return (
    <FormScreen {...screen}>
      <AppText tone="secondary">{name}</AppText>
      {accepting && <AppText tone="secondary">{t('contracts.variations.acceptAbout')}</AppText>}
      <FormDateField
        control={control}
        name="answered_on"
        label={t('contracts.variations.fields.answeredOn')}
        minimumDate={earliest}
        maximumDate={today}
        required
      />
      <FormTextField
        control={control}
        name="note"
        label={t('contracts.variations.fields.answerNote')}
        multiline
      />
    </FormScreen>
  );
}
