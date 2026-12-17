import { type Control, Controller, type FieldValues, type Path } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { ChoiceRow } from './ChoiceRow';
import { FieldSurface } from './FieldSurface';
import { FormErrorMessage } from './FormErrorMessage';
import { FormFieldAnchor } from './FormFieldAnchor';

export interface FormCheckboxProps<Values extends FieldValues> {
  control: Control<Values>;
  /** A field holding true or false. */
  name: Path<Values>;
  /** Translated. */
  label: string;
  description?: string;
  /** The box must be ticked, such as an acknowledgement. */
  required?: boolean;
  disabled?: boolean;
}

/** A React Hook Form checkbox: a box to tick, with its error under it. */
export function FormCheckbox<Values extends FieldValues>({
  control,
  name,
  label,
  description,
  required = false,
  disabled = false,
}: FormCheckboxProps<Values>) {
  const { t } = useTranslation();
  return (
    <Controller
      control={control}
      name={name}
      render={({ field, fieldState: { error } }) => (
        <FormFieldAnchor ref={field.ref}>
          <FieldSurface invalid={error !== undefined}>
            <ChoiceRow
              kind="checkbox"
              label={required ? `${label} *` : label}
              accessibilityLabel={required ? t('forms.requiredLabel', { label }) : label}
              description={description}
              selected={field.value === true}
              onPress={() => {
                field.onChange(field.value !== true);
                field.onBlur();
              }}
              invalid={error !== undefined}
              disabled={disabled}
            />
          </FieldSurface>
          {error?.message && <FormErrorMessage message={error.message} />}
        </FormFieldAnchor>
      )}
    />
  );
}
