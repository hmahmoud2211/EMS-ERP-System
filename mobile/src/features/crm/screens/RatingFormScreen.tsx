import { useTranslation } from 'react-i18next';

import { FormDateField, FormRadioGroup, FormScreen, FormSelect, FormTextField } from '@/components';

import { useRatingFormScreen } from '../hooks/useRatingFormScreen';

/** What a customer answered: how satisfied it is, when, who said so, and what they said. */
export function RatingFormScreen() {
  const { t } = useTranslation();
  const { screen, control, scores, contacts, today } = useRatingFormScreen();
  return (
    <FormScreen {...screen}>
      <FormRadioGroup
        control={control}
        name="score"
        label={t('crm.ratings.question')}
        options={scores}
        required
      />
      <FormDateField
        control={control}
        name="rated_on"
        label={t('crm.ratings.date')}
        maximumDate={today}
        required
      />
      <FormSelect
        control={control}
        name="contact_id"
        label={t('crm.ratings.contact')}
        options={contacts}
      />
      <FormTextField control={control} name="comment" label={t('crm.ratings.comment')} multiline />
    </FormScreen>
  );
}
