import type { Control } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { AppButton, AppCard, FormTextField } from '@/components';

import { usePolicySteps } from '../hooks/usePolicySteps';
import type { PolicyValues } from '../schemas/setUpSchemas';

/** The days a year that a policy gives, more of them for longer service. */
export function PolicySteps({ control }: { control: Control<PolicyValues> }) {
  const { t } = useTranslation();
  const { rows, add } = usePolicySteps(control);
  return (
    <>
      {rows.map(({ key, index, title, remove }) => (
        <AppCard key={key} title={title}>
          {remove && (
            <FormTextField
              control={control}
              name={`steps.${index}.after_months`}
              label={t('leave.policies.afterMonths')}
              keyboardType="number-pad"
              maxLength={3}
              required
            />
          )}
          <FormTextField
            control={control}
            name={`steps.${index}.days`}
            label={t('leave.policies.daysAYear')}
            keyboardType="decimal-pad"
            maxLength={6}
            required
          />
          {remove && (
            <AppButton label={t('leave.policies.removeStep')} onPress={remove} variant="tertiary" />
          )}
        </AppCard>
      ))}
      {add && (
        <AppButton
          label={t('leave.policies.addStep')}
          icon="plus"
          onPress={add}
          variant="secondary"
        />
      )}
    </>
  );
}
