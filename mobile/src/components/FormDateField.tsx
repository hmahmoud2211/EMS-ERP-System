import { type Control, Controller, type FieldValues, type Path } from 'react-hook-form';

import { DateField, type DateFieldProps } from './DateField';
import { FormFieldFrame } from './FormFieldFrame';

export interface FormDateFieldProps<Values extends FieldValues> extends Omit<
  DateFieldProps,
  'value' | 'onChange' | 'onClear' | 'invalid'
> {
  control: Control<Values>;
  /** A field holding a calendar date (`YYYY-MM-DD`), or a clock time (`HH:MM`) with `mode="time"`, or null. */
  name: Path<Values>;
  helper?: string;
  /** Offers to take the date out again, for one that may stay empty. */
  clearable?: boolean;
  /** Told once the user has chosen, such as to fill in what usually follows. */
  onChosen?: (value: string) => void;
}

/** A React Hook Form date or time (`DateField`), with its label and error. */
export function FormDateField<Values extends FieldValues>({
  control,
  name,
  label,
  required = false,
  helper,
  clearable = false,
  onChosen,
  ...props
}: FormDateFieldProps<Values>) {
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
          <DateField
            {...props}
            label={label}
            required={required}
            value={typeof field.value === 'string' ? field.value : null}
            onChange={(value) => {
              field.onChange(value);
              field.onBlur();
              onChosen?.(value);
            }}
            onClear={clearable ? () => field.onChange(null) : undefined}
            invalid={error !== undefined}
          />
        </FormFieldFrame>
      )}
    />
  );
}
