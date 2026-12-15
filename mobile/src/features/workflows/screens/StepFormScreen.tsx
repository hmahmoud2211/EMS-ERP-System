import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import {
  CodeAndNames,
  FormCondition,
  FormScreen,
  FormSection,
  FormSelect,
  FormTextField,
} from '@/components';

import { ApproverFields } from '../components/ApproverFields';
import { useStepFormScreen } from '../hooks/useStepFormScreen';

const MODES = ['all', 'any'] as const;
const ESCALATIONS = ['none', 'notify', 'reassign_to_manager'] as const;

/** One step of a draft: who decides it, where it stands, when it applies, and how long it may
 * take (D-089). */
export function StepFormScreen() {
  const { t } = useTranslation();
  const { screen, control, facts, choices, approver } = useStepFormScreen();
  const place = useWatch({ control, name: 'place' });
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} code={null} />
      <FormSelect
        control={control}
        name="place"
        label={t('workflows.fields.place')}
        options={choices.places}
        required
      />
      {place.startsWith('with:') && (
        <FormSelect
          control={control}
          name="parallel_mode"
          label={t('workflows.fields.mode')}
          options={MODES.map((value) => ({ value, label: t(`workflows.modes.${value}`) }))}
          required
        />
      )}
      <ApproverFields control={control} choices={choices} approver={approver} />
      <FormCondition
        control={control}
        name="condition"
        label={t('workflows.fields.condition')}
        noneLabel={t('workflows.always')}
        facts={facts}
      />
      <FormSection title={t('workflows.steps.time')}>
        <FormTextField
          control={control}
          name="sla_hours"
          label={t('workflows.fields.hours')}
          helper={t('workflows.hoursHelper')}
          keyboardType="number-pad"
        />
        <FormSelect
          control={control}
          name="escalation_action"
          label={t('workflows.fields.escalation')}
          options={ESCALATIONS.map((value) => ({
            value,
            label: t(`workflows.escalations.${value}`),
          }))}
        />
      </FormSection>
    </FormScreen>
  );
}
