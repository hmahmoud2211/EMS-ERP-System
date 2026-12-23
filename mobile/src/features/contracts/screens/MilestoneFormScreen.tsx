import { useTranslation } from 'react-i18next';

import { FormDateField, FormScreen, FormTextField } from '@/components';

import { useMilestoneFormScreen } from '../hooks/useMilestoneFormScreen';

/** A milestone of a contract: what it is for, its amount, and the day it is due, if any. */
export function MilestoneFormScreen() {
  const { t } = useTranslation();
  const { screen, control, currency } = useMilestoneFormScreen();
  return (
    <FormScreen {...screen}>
      <FormTextField
        control={control}
        name="title"
        label={t('contracts.milestones.fields.title')}
        helper={t('contracts.milestones.fields.titleHelper')}
        required
      />
      <FormTextField
        control={control}
        name="amount"
        label={t('contracts.milestones.fields.amountIn', { currency })}
        keyboardType="decimal-pad"
        ltr
        required
      />
      <FormDateField
        control={control}
        name="due_on"
        label={t('contracts.milestones.fields.dueOn')}
        helper={t('contracts.milestones.fields.dueOnHelper')}
        clearable
      />
    </FormScreen>
  );
}
