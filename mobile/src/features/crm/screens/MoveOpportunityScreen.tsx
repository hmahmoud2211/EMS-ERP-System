import { useTranslation } from 'react-i18next';

import { AppText, FormRadioGroup, FormRecordPicker, FormScreen, FormTextField } from '@/components';

import { useMoveScreen } from '../hooks/useMoveScreen';

/** Where an opportunity goes next, why it was lost if it was, and what to remember of it. */
export function MoveOpportunityScreen() {
  const { t } = useTranslation();
  const { screen, control, name, stages, losing, reasons } = useMoveScreen();
  return (
    <FormScreen {...screen}>
      <AppText tone="secondary">{name}</AppText>
      <FormRadioGroup
        control={control}
        name="stage_id"
        label={t('crm.opportunities.fields.stage')}
        options={stages}
        required
      />
      {losing && (
        <FormRecordPicker
          control={control}
          name="lost_reason_id"
          label={t('crm.opportunities.fields.lostReason')}
          source={reasons}
          required
        />
      )}
      <FormTextField
        control={control}
        name="note"
        label={t('crm.opportunities.fields.note')}
        multiline
      />
    </FormScreen>
  );
}
