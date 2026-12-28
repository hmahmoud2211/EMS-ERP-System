import { useTranslation } from 'react-i18next';

import { FormDateField, FormScreen, FormSelect, FormTextField } from '@/components';

import { usePlanMilestoneFormScreen } from '../hooks/usePlanMilestoneFormScreen';

/** A milestone of a project: its name, its day, and the payment of the contract it stands for. */
export function PlanMilestoneFormScreen() {
  const { t } = useTranslation();
  const { screen, control, payments } = usePlanMilestoneFormScreen();
  return (
    <FormScreen {...screen}>
      <FormTextField control={control} name="name" label={t('projects.fields.name')} required />
      <FormDateField
        control={control}
        name="due_on"
        label={t('projects.milestones.dueOn')}
        required
      />
      {payments && (
        <FormSelect
          control={control}
          name="contract_milestone_id"
          label={t('projects.milestones.payment')}
          options={payments}
        />
      )}
    </FormScreen>
  );
}
