import { useTranslation } from 'react-i18next';

import { AppText, FormDateField, FormScreen, FormSelect, FormTextField } from '@/components';

import { SCORE_PARTS } from '../constants/procurement';
import { useEvaluationFormScreen } from '../hooks/useEvaluationFormScreen';

/** How a supplier did, from 1 to 5 in each part. */
export function EvaluationFormScreen() {
  const { t } = useTranslation();
  const { screen, control, today, scores } = useEvaluationFormScreen();
  return (
    <FormScreen {...screen}>
      <FormDateField
        control={control}
        name="evaluated_on"
        label={t('procurement.evaluations.on')}
        maximumDate={today}
        required
      />
      <AppText variant="caption" tone="secondary">
        {t('procurement.evaluations.helper')}
      </AppText>
      {SCORE_PARTS.map((part) => (
        <FormSelect
          key={part}
          control={control}
          name={part}
          label={t(`procurement.evaluations.${part}`)}
          options={scores}
          required
        />
      ))}
      <FormTextField
        control={control}
        name="comment"
        label={t('procurement.evaluations.comment')}
        multiline
      />
    </FormScreen>
  );
}
