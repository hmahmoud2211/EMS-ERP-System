import { type Control, Controller, type FieldValues, type Path } from 'react-hook-form';

import { AppSwitch, type AppSwitchProps } from './AppSwitch';
import { FormErrorMessage } from './FormErrorMessage';
import { FormFieldAnchor } from './FormFieldAnchor';

export interface FormSwitchProps<Values extends FieldValues> extends Omit<
  AppSwitchProps,
  'value' | 'onValueChange'
> {
  control: Control<Values>;
  name: Path<Values>;
  /** Told once the user has switched it, such as to fill in what it opens. */
  onSwitched?: (value: boolean) => void;
}

/** A React Hook Form on/off field, with its error under it, such as one that must be on. */
export function FormSwitch<Values extends FieldValues>({
  control,
  name,
  onSwitched,
  ...props
}: FormSwitchProps<Values>) {
  return (
    <Controller
      control={control}
      name={name}
      render={({ field, fieldState: { error } }) => (
        <FormFieldAnchor ref={field.ref}>
          <AppSwitch
            {...props}
            value={field.value === true}
            onValueChange={(value) => {
              field.onChange(value);
              onSwitched?.(value);
            }}
          />
          {error?.message && <FormErrorMessage message={error.message} />}
        </FormFieldAnchor>
      )}
    />
  );
}
