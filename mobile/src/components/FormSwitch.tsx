import { type Control, Controller, type FieldValues, type Path } from 'react-hook-form';

import { AppSwitch, type AppSwitchProps } from './AppSwitch';

export interface FormSwitchProps<Values extends FieldValues> extends Omit<
  AppSwitchProps,
  'value' | 'onValueChange'
> {
  control: Control<Values>;
  name: Path<Values>;
}

/** A React Hook Form on/off field. */
export function FormSwitch<Values extends FieldValues>({
  control,
  name,
  ...props
}: FormSwitchProps<Values>) {
  return (
    <Controller
      control={control}
      name={name}
      render={({ field }) => (
        <AppSwitch {...props} value={field.value === true} onValueChange={field.onChange} />
      )}
    />
  );
}
