import { type Control, Controller, type FieldValues, type Path } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { ChoiceRow } from './ChoiceRow';
import { FieldSurface } from './FieldSurface';
import { FormFieldFrame } from './FormFieldFrame';
import type { SelectOption } from './SelectField';

export interface FormRadioGroupProps<Values extends FieldValues> {
  control: Control<Values>;
  /** A field holding the chosen option's value, or null. */
  name: Path<Values>;
  /** Translated. */
  label: string;
  /** A handful of options, all in view; a longer list belongs in `FormSelect`. */
  options: readonly SelectOption[];
  required?: boolean;
  helper?: string;
  disabled?: boolean;
}

/** A React Hook Form choice of one option among a few, shown as radio buttons. */
export function FormRadioGroup<Values extends FieldValues>({
  control,
  name,
  label,
  options,
  required = false,
  helper,
  disabled = false,
}: FormRadioGroupProps<Values>) {
  const { t } = useTranslation();
  const groupLabel = required ? t('forms.requiredLabel', { label }) : label;
  return (
    <Controller
      control={control}
      name={name}
      render={({ field, fieldState: { error } }) => (
        <FormFieldFrame
          ref={field.ref}
          label={label}
          required={required}
          error={error?.message}
          helper={helper}
        >
          <FieldSurface
            accessibilityRole="radiogroup"
            accessibilityLabel={groupLabel}
            invalid={error !== undefined}
          >
            {options.map((option) => (
              <ChoiceRow
                key={option.value}
                kind="radio"
                label={option.label}
                description={option.description}
                selected={field.value === option.value}
                onPress={() => {
                  field.onChange(option.value);
                  field.onBlur();
                }}
                invalid={error !== undefined}
                disabled={disabled}
              />
            ))}
          </FieldSurface>
        </FormFieldFrame>
      )}
    />
  );
}
