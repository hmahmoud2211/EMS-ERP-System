import { type Control, Controller, type FieldValues, type Path } from 'react-hook-form';

import type { RecordOption } from '@/api';

import { FormFieldFrame } from './FormFieldFrame';
import { RecordPicker, type RecordPickerProps } from './RecordPicker';

export interface FormRecordPickerProps<Values extends FieldValues, Item> extends Omit<
  RecordPickerProps<Item>,
  'value' | 'onChange' | 'invalid'
> {
  control: Control<Values>;
  /** A field holding the chosen record's id, or null. */
  name: Path<Values>;
  helper?: string;
  /** Told once the user has chosen, such as to keep the record's name beside its id. */
  onChosen?: (option: RecordOption | null) => void;
}

/** A React Hook Form record choice (`RecordPicker`), with its label and error. */
export function FormRecordPicker<Values extends FieldValues, Item>({
  control,
  name,
  label,
  required = false,
  helper,
  onChosen,
  ...props
}: FormRecordPickerProps<Values, Item>) {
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
          <RecordPicker
            {...props}
            label={label}
            required={required}
            value={typeof field.value === 'string' ? field.value : null}
            onChange={(option) => {
              field.onChange(option?.id ?? null);
              field.onBlur();
              onChosen?.(option);
            }}
            invalid={error !== undefined}
          />
        </FormFieldFrame>
      )}
    />
  );
}
