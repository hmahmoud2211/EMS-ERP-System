import { useRef } from 'react';
import { type Control, Controller, type FieldValues, type Path } from 'react-hook-form';
import { useTranslation } from 'react-i18next';
import type { TextInputInstance } from 'react-native';

import { AppTextInput, type AppTextInputProps } from './AppTextInput';
import { FormFieldFrame } from './FormFieldFrame';
import { SecretTextInput } from './SecretTextInput';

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
  /** Read out instead of `label`, where several fields have the same one. */
  accessibilityLabel?: string;
}

/**
 * A React Hook Form text field: the label, the input, and the error that replaces the helper.
 * Error messages arrive translated, from the form's schema or the API's field details. A field for a
 * password (`secureTextEntry`) has a button that shows what was typed.
 */
export function FormTextField<Values extends FieldValues>({
  control,
  name,
  label,
  helper,
  required = false,
  accessibilityLabel = label,
  ...inputProps
}: FormTextFieldProps<Values>) {
  const { t } = useTranslation();
  const input = useRef<TextInputInstance>(null);
  return (
    <Controller
      control={control}
      name={name}
      render={({ field, fieldState: { error } }) => {
        const controlled = {
          ...inputProps,
          ref: input,
          value: typeof field.value === 'string' ? field.value : '',
          onChangeText: field.onChange,
          onBlur: field.onBlur,
          invalid: error !== undefined,
          accessibilityLabel: required
            ? t('forms.requiredLabel', { label: accessibilityLabel })
            : accessibilityLabel,
        };
        return (
          <FormFieldFrame
            ref={field.ref}
            input={input}
            label={label}
            required={required}
            error={error?.message}
            helper={helper}
          >
            {inputProps.secureTextEntry ? (
              <SecretTextInput {...controlled} label={label} />
            ) : (
              <AppTextInput {...controlled} />
            )}
          </FormFieldFrame>
        );
      }}
    />
  );
}
