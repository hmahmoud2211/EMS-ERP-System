import { type Control, Controller, type FieldValues, type Path } from 'react-hook-form';

import { FormFieldFrame } from './FormFieldFrame';
import { MultiSelectField, type MultiSelectFieldProps } from './MultiSelectField';

export interface FormMultiSelectProps<
  Values extends FieldValues,
  Value extends string,
> extends Omit<MultiSelectFieldProps<Value>, 'value' | 'onChange' | 'invalid'> {
  control: Control<Values>;
  /** A field holding the chosen options' values. */
  name: Path<Values>;
  helper?: string;
}

/** A React Hook Form choice of several options (`MultiSelectField`), with its label and error. */
export function FormMultiSelect<Values extends FieldValues, Value extends string>({
  control,
  name,
  label,
  required = false,
  helper,
  ...props
}: FormMultiSelectProps<Values, Value>) {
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
          <MultiSelectField
            {...props}
            label={label}
            required={required}
            value={Array.isArray(field.value) ? (field.value as Value[]) : []}
            onChange={(value) => {
              field.onChange(value);
              field.onBlur();
            }}
            invalid={error !== undefined}
          />
        </FormFieldFrame>
      )}
    />
  );
}
