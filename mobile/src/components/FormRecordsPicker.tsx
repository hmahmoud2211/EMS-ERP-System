import { type Control, Controller, type FieldValues, type Path } from 'react-hook-form';

import type { RecordOption } from '@/api';

import { FormFieldFrame } from './FormFieldFrame';
import { RecordsPicker, type RecordsPickerProps } from './RecordsPicker';

export interface FormRecordsPickerProps<Values extends FieldValues, Item> extends Omit<
  RecordsPickerProps<Item>,
  'value' | 'onChange' | 'invalid'
> {
  control: Control<Values>;
  /** A field holding the chosen records (`RecordOption[]`). */
  name: Path<Values>;
  helper?: string;
}

/** A React Hook Form choice of several records (`RecordsPicker`), with its label and error. */
export function FormRecordsPicker<Values extends FieldValues, Item>({
  control,
  name,
  label,
  required = false,
  helper,
  ...props
}: FormRecordsPickerProps<Values, Item>) {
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
          <RecordsPicker
            {...props}
            label={label}
            required={required}
            value={Array.isArray(field.value) ? (field.value as RecordOption[]) : []}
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
