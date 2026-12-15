import { type Control, Controller, type FieldValues, type Path } from 'react-hook-form';

import { FormFieldFrame } from './FormFieldFrame';
import { SelectField, type SelectFieldProps } from './SelectField';

export interface FormSelectProps<Values extends FieldValues, Value extends string> extends Omit<
  SelectFieldProps<Value>,
  'value' | 'onChange' | 'invalid'
> {
  control: Control<Values>;
  name: Path<Values>;
  required?: boolean;
}

/** A React Hook Form choice from a short list, with its label and error (DESIGN_SYSTEM §9). */
export function FormSelect<Values extends FieldValues, Value extends string>({
  control,
  name,
  label,
  required = false,
  ...props
}: FormSelectProps<Values, Value>) {
  return (
    <Controller
      control={control}
      name={name}
      render={({ field, fieldState: { error } }) => (
        <FormFieldFrame label={label} required={required} error={error?.message}>
          <SelectField
            {...props}
            label={label}
            required={required}
            value={(field.value as Value | null | undefined) ?? null}
            onChange={field.onChange}
            invalid={error !== undefined}
          />
        </FormFieldFrame>
      )}
    />
  );
}
