import { useTranslation } from 'react-i18next';

import {
  CodeAndNames,
  DetailRow,
  FormRadioGroup,
  FormScreen,
  FormSwitch,
  FormTextField,
} from '@/components';

import { useStageFormScreen } from '../hooks/useStageFormScreen';

/** One stage of the pipeline: what it is called, what it means, and how likely it makes a sale. */
export function StageFormScreen() {
  const { t } = useTranslation();
  const { screen, control, editing, open, outcome, outcomes } = useStageFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} code={null} />
      {editing ? (
        <DetailRow label={t('crm.stages.outcome')} value={outcome} />
      ) : (
        <FormRadioGroup
          control={control}
          name="outcome"
          label={t('crm.stages.outcome')}
          options={outcomes}
          helper={t('crm.stages.outcomeHelper')}
          required
        />
      )}
      {open && (
        <FormTextField
          control={control}
          name="probability"
          label={t('crm.opportunities.fields.probability')}
          helper={t('crm.stages.probabilityHelper')}
          keyboardType="decimal-pad"
          ltr
          required
        />
      )}
      {editing && (
        <FormSwitch
          control={control}
          name="active"
          label={t('crm.inUse')}
          description={t('crm.stages.activeHelper')}
        />
      )}
    </FormScreen>
  );
}
