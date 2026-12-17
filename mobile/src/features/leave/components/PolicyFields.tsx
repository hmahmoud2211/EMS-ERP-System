import type { Control } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { FormRadioGroup, FormSection, FormTextField } from '@/components';

import { ACCRUALS, type PolicyValues } from '../schemas/setUpSchemas';
import { PolicySteps } from './PolicySteps';

const CARRYOVER = [
  { field: 'carryover_max_days', keyboard: 'decimal-pad', length: 6 },
  { field: 'carryover_expires_after_months', keyboard: 'number-pad', length: 2 },
] as const;
const LIMITS = [
  { field: 'notice_days', keyboard: 'number-pad', length: 3 },
  { field: 'backdated_days', keyboard: 'number-pad', length: 3 },
  { field: 'max_days_per_request', keyboard: 'decimal-pad', length: 6 },
  { field: 'available_after_months', keyboard: 'number-pad', length: 3 },
  { field: 'document_after_days', keyboard: 'number-pad', length: 3 },
] as const;

interface PolicyFieldsProps {
  control: Control<PolicyValues>;
}

/** What a type with a balance gives, and what becomes of the days that are left. */
export function AccrualFields({ control }: PolicyFieldsProps) {
  const { t } = useTranslation();
  return (
    <>
      <FormSection title={t('leave.policies.gives')}>
        <FormRadioGroup
          control={control}
          name="accrual"
          label={t('leave.policies.accrual')}
          options={ACCRUALS.map((value) => ({
            value,
            label: t(`leave.policies.accruals.${value}`),
            description: t(`leave.policies.accrualsHelper.${value}`),
          }))}
          required
        />
        <PolicySteps control={control} />
      </FormSection>
      <FormSection title={t('leave.policies.carryover')}>
        <NumberFields control={control} fields={CARRYOVER} />
      </FormSection>
    </>
  );
}

/** What a leave of this type has to keep to; an empty field is no limit. */
export function LimitFields({ control }: PolicyFieldsProps) {
  const { t } = useTranslation();
  return (
    <FormSection title={t('leave.policies.limits')}>
      <NumberFields control={control} fields={LIMITS} />
    </FormSection>
  );
}

interface NumberFieldsProps extends PolicyFieldsProps {
  fields: typeof CARRYOVER | typeof LIMITS;
}

function NumberFields({ control, fields }: NumberFieldsProps) {
  const { t } = useTranslation();
  return fields.map(({ field, keyboard, length }) => (
    <FormTextField
      key={field}
      control={control}
      name={field}
      label={t(`leave.policies.${field}`)}
      helper={t(`leave.policies.${field}_helper`)}
      keyboardType={keyboard}
      maxLength={length}
    />
  ));
}
