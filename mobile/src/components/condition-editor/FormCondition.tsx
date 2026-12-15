import {
  type Control,
  type FieldValues,
  type Path,
  useFieldArray,
  useWatch,
} from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { AppButton } from '../AppButton';
import { AppText } from '../AppText';
import { FormSection } from '../FormSection';
import { FormSelect } from '../FormSelect';
import { type ConditionForm, ConditionRowFields } from './ConditionRowFields';
import {
  type ConditionFact,
  type ConditionMatch,
  EMPTY_ROW,
  MAX_CONDITION_ROWS,
  opsOf,
} from './conditionRows';

export interface FormConditionProps<Values extends FieldValues> {
  control: Control<Values>;
  /** A field holding `ConditionValues`, checked by `conditionField`. */
  name: Path<Values>;
  /** Translated: what the condition decides, such as "Applies". */
  label: string;
  /** Translated: what having none means, such as "Always" or "Never". */
  noneLabel: string;
  facts: readonly ConditionFact[];
}

/**
 * When something applies: always, or when all or any of a few comparisons are true. Data, never
 * code (Rule §4). A condition that its rows can't show is kept as it is until another is chosen.
 */
export function FormCondition<Values extends FieldValues>({
  control: outer,
  name: field,
  label,
  noneLabel,
  facts,
}: FormConditionProps<Values>) {
  const { t } = useTranslation();
  // The editor's own fields are the same in every form.
  const control = outer as unknown as Control<ConditionForm>;
  const name: string = field;
  const rows = useFieldArray({ control, name: `${name}.rows` });
  const values = useWatch({ control, name });
  const testable = facts.filter((fact) => opsOf(fact).length > 0);
  const { match, other } = values ?? { match: 'always', other: null };
  const matches: ConditionMatch[] = ['always'];
  if (testable.length > 0) matches.push('all', 'any');
  if (other) matches.push('other');
  // With nothing to compare yet, as for a form's first field, there is no choice to make.
  if (matches.length === 1) return null;
  return (
    <FormSection>
      <FormSelect
        control={control}
        name={`${name}.match`}
        label={label}
        options={matches.map((each) => ({
          value: each,
          label: each === 'always' ? noneLabel : t(`conditions.match.${each}`),
        }))}
      />
      {match === 'other' && <AppText tone="secondary">{t('conditions.elsewhereHelper')}</AppText>}
      {(match === 'all' || match === 'any') && (
        <>
          {rows.fields.map((row, index) => (
            <ConditionRowFields
              key={row.id}
              control={control}
              name={`${name}.rows.${index}`}
              facts={testable}
              onRemove={rows.fields.length > 1 ? () => rows.remove(index) : undefined}
            />
          ))}
          {rows.fields.length < MAX_CONDITION_ROWS && (
            <AppButton
              label={t('conditions.add')}
              icon="plus"
              onPress={() => rows.append(EMPTY_ROW)}
              variant="secondary"
            />
          )}
        </>
      )}
    </FormSection>
  );
}
