import { type Control, Controller, type FieldValues, type Path } from 'react-hook-form';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { createStyles } from '@/theme';

import { ChoiceRow } from './ChoiceRow';
import { FormErrorMessage } from './FormErrorMessage';

export interface FormCheckboxProps<Values extends FieldValues> {
  control: Control<Values>;
  /** A field holding true or false. */
  name: Path<Values>;
  /** Translated. */
  label: string;
  description?: string;
  /** The box must be ticked, such as an acknowledgement. */
  required?: boolean;
  disabled?: boolean;
}

/** A React Hook Form checkbox: a box to tick, with its error under it. */
export function FormCheckbox<Values extends FieldValues>({
  control,
  name,
  label,
  description,
  required = false,
  disabled = false,
}: FormCheckboxProps<Values>) {
  const { t } = useTranslation();
  const styles = useStyles();
  return (
    <Controller
      control={control}
      name={name}
      render={({ field, fieldState: { error } }) => (
        <View style={styles.field}>
          <ChoiceRow
            kind="checkbox"
            label={required ? `${label} *` : label}
            accessibilityLabel={required ? t('forms.requiredLabel', { label }) : label}
            description={description}
            selected={field.value === true}
            onPress={() => {
              field.onChange(field.value !== true);
              field.onBlur();
            }}
            invalid={error !== undefined}
            disabled={disabled}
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
