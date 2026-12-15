import { type Control, useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { FormRecordPicker, FormSection, FormSelect, FormTextField } from '@/components';
import { usePeopleSource } from '@/features/employees';

import type { StepChoices } from '../hooks/useStepChoices';
import type { StepValues } from '../schemas/stepSchema';

const SCOPES = ['organization', 'branch', 'department'] as const;

export interface ApproverFieldsProps {
  control: Control<StepValues>;
  choices: StepChoices;
  /** The name of the person chosen already. */
  approver: string | null;
}

/** Who decides the step: the way to find them, then what that way needs. */
export function ApproverFields({ control, choices, approver }: ApproverFieldsProps) {
  const { t } = useTranslation();
  const people = usePeopleSource();
  const way = useWatch({ control, name: 'resolver_type' });
  return (
    <FormSection title={t('workflows.steps.approver')}>
      <FormSelect
        control={control}
        name="resolver_type"
        label={t('workflows.fields.approver')}
        options={choices.resolvers}
        required
      />
      {way === 'manager_level' && (
        <FormTextField
          control={control}
          name="level"
          label={t('workflows.fields.level')}
          helper={t('workflows.levelHelper')}
          keyboardType="number-pad"
          required
        />
      )}
      {way === 'role_in_scope' && (
        <>
          <FormSelect
            control={control}
            name="role"
            label={t('workflows.fields.role')}
            options={choices.roles}
            searchable
            required
          />
          <FormSelect
            control={control}
            name="scope"
            label={t('workflows.fields.scope')}
            options={SCOPES.map((value) => ({ value, label: t(`workflows.scopes.${value}`) }))}
            required
          />
        </>
      )}
      {way === 'specific_user' && (
        <FormRecordPicker
          control={control}
          name="user_id"
          label={t('workflows.fields.person')}
          source={people}
          valueLabel={approver}
          required
        />
      )}
    </FormSection>
  );
}
