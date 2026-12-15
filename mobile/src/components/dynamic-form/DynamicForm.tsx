import { useMemo } from 'react';
import { type Control, useWatch } from 'react-hook-form';
import { View } from 'react-native';

import { useLocalizedName } from '@/localization';
import { createStyles } from '@/theme';

import { FormSection } from '../FormSection';
import type { DynamicFormDefinition } from './definition';
import { DynamicFieldInput, type DynamicFormSources } from './DynamicFieldInput';
import type { DynamicFormValues } from './schema';
import { walkFields } from './state';

export interface DynamicFormProps<Employee, Department> {
  /** A published form version, checked with `parseFormDefinition`. */
  definition: DynamicFormDefinition;
  /** From `useApiForm` with `dynamicFormSchema`; the values are under `values`. */
  control: Control<DynamicFormValues>;
  sources: DynamicFormSources<Employee, Department>;
  /** The names of the people and departments already chosen, by field key. */
  valueLabels?: Readonly<Record<string, string>>;
  disabled?: boolean;
}

/**
 * A form the backend defines (Rule §14, D-090): its sections, and in each the fields that show
 * for the values so far. A field shows and is required as its conditions say, as on the server;
 * a hidden field's value is kept while the user edits but never sent (`toRequestValues`).
 */
export function DynamicForm<Employee, Department>({
  definition,
  control,
  sources,
  valueLabels,
  disabled = false,
}: DynamicFormProps<Employee, Department>) {
  const styles = useStyles();
  const named = useLocalizedName();
  const values = useWatch({ control, name: 'values' });
  const states = useMemo(
    () => new Map(walkFields(definition, values ?? {}).map((state) => [state.field.key, state])),
    [definition, values],
  );
  return (
    <View style={styles.form}>
      {definition.sections.map((section) => {
        const shown = section.fields.filter((field) => states.get(field.key)?.visible);
        if (shown.length === 0) return null;
        const titled = section.title_en || section.title_ar;
        return (
          <FormSection
            key={section.key}
            title={titled ? named(section.title_en, section.title_ar) : undefined}
          >
            {shown.map((field) => (
              <DynamicFieldInput
                key={field.key}
                field={field}
                control={control}
                required={states.get(field.key)?.required ?? false}
                sources={sources}
                valueLabel={valueLabels?.[field.key]}
                disabled={disabled}
              />
            ))}
          </FormSection>
        );
      })}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  form: { gap: spacing.xl },
}));
