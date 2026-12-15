import { type Control, Controller, type FieldValues, type Path } from 'react-hook-form';
import { View } from 'react-native';

import { createStyles } from '@/theme';

import { AppText } from './AppText';
import { FormErrorMessage } from './FormErrorMessage';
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
  const styles = useStyles();
  return (
    <Controller
      control={control}
      name={name}
      render={({ field, fieldState: { error } }) => (
        <View style={styles.field}>
          <AppText
            variant="label"
            accessibilityElementsHidden
            importantForAccessibility="no-hide-descendants"
          >
            {required ? `${label} *` : label}
          </AppText>
          <SelectField
            {...props}
            label={label}
            required={required}
            value={(field.value as Value | null | undefined) ?? null}
            onChange={field.onChange}
            invalid={error !== undefined}
          />
          {error?.message && <FormErrorMessage message={error.message} />}
        </View>
      )}
    />
  );
}

const useStyles = createStyles(({ spacing }) => ({
  field: { gap: spacing.xs },
}));
