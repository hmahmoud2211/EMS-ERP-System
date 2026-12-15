import { type Control, useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { AppButton } from '../AppButton';
import { AppCard } from '../AppCard';
import { FormMultiSelect } from '../FormMultiSelect';
import { FormSelect } from '../FormSelect';
import { FormTextField } from '../FormTextField';
import { type ConditionFact, type ConditionValues, opsOf } from './conditionRows';

/** The form as the editor's parts see it: conditions by field name. */
export type ConditionForm = Record<string, ConditionValues>;

export interface ConditionRowFieldsProps {
  control: Control<ConditionForm>;
  name: `${string}.rows.${number}`;
  facts: readonly ConditionFact[];
  /** None for the only row. */
  onRemove?: () => void;
}

/** One comparison: what is tested, how, and with what. */
export function ConditionRowFields({ control, name, facts, onRemove }: ConditionRowFieldsProps) {
  const { t } = useTranslation();
  const chosen = useWatch({ control, name: `${name}.fact` });
  const fact = facts.find((each) => each.name === chosen);
  return (
    <AppCard>
      <FormSelect
        control={control}
        name={`${name}.fact`}
        label={t('conditions.fact')}
        options={facts.map((each) => ({ value: each.name, label: each.label }))}
        required
      />
      {fact && (
        <FormSelect
          control={control}
          name={`${name}.op`}
          label={t('conditions.op')}
          options={opsOf(fact).map((op) => ({ value: op, label: t(`conditions.ops.${op}`) }))}
          required
        />
      )}
      {fact?.options && (
        <FormMultiSelect
          control={control}
          name={`${name}.values`}
          label={t('conditions.values')}
          options={fact.options}
          required
        />
      )}
      {fact && !fact.options && fact.kind !== 'boolean' && (
        <FormTextField
          control={control}
          name={`${name}.text`}
          label={t('conditions.value')}
          keyboardType={fact.kind === 'decimal' ? 'decimal-pad' : 'default'}
          required
        />
      )}
      {fact?.currencies && (
        <FormSelect
          control={control}
          name={`${name}.currency`}
          label={t('conditions.currency')}
          options={fact.currencies}
          required
        />
      )}
      {onRemove && (
        <AppButton label={t('conditions.remove')} onPress={onRemove} variant="secondary" />
      )}
    </AppCard>
  );
}
