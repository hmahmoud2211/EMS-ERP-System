import { type Control, Controller, type FieldValues, type Path } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { AppTextInput, type AppTextInputProps } from './AppTextInput';
import { FormFieldFrame } from './FormFieldFrame';

export interface FormTextFieldProps<Values extends FieldValues> extends Omit<
  AppTextInputProps,
  'value' | 'onChangeText' | 'onBlur' | 'invalid'
> {
  control: Control<Values>;
  name: Path<Values>;
  /** A translated label, shown above the field (DESIGN_SYSTEM §9). */
  label: string;
  helper?: string;
  required?: boolean;
}

/**
 * A React Hook Form text field: the label, the input, and the error that replaces the helper.
 * Error messages arrive translated, from the form's schema or the API's field details.
 */
export function FormTextField<Values extends FieldValues>({
  control,
  name,
  label,
  helper,
  required = false,
  ...inputProps
}: FormTextFieldProps<Values>) {
  const { t } = useTranslation();
  return (
    <Controller
      control={control}
      name={name}
      render={({ field, fieldState: { error } }) => (
        <FormFieldFrame label={label} required={required} error={error?.message} helper={helper}>
          <AppTextInput
            {...inputProps}
            ref={field.ref}
            value={typeof field.value === 'string' ? field.value : ''}
            onChangeText={field.onChange}
            onBlur={field.onBlur}
            invalid={error !== undefined}
            accessibilityLabel={required ? t('forms.requiredLabel', { label }) : label}
          />
        </FormFieldFrame>
      )}
    />
  );
}
