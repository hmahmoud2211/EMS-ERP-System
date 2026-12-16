import { type Control, Controller, type FieldValues, type Path } from 'react-hook-form';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { createStyles } from '@/theme';
import { nestedErrorMessage } from '@/validation/nestedError';

import { DateField } from './DateField';
import { FormFieldFrame } from './FormFieldFrame';

/** Two calendar dates (`YYYY-MM-DD`), either not chosen yet. */
export interface DateRangeInput {
  start: string | null;
  end: string | null;
}

export interface FormDateRangeFieldProps<Values extends FieldValues> {
  control: Control<Values>;
  /** A field holding a `DateRangeInput`. */
  name: Path<Values>;
  /** Translated; each date reads it out with "from" or "to". */
  label: string;
  required?: boolean;
  helper?: string;
  disabled?: boolean;
}

/** A React Hook Form range of days: a start and an end, which can't be before the start. */
export function FormDateRangeField<Values extends FieldValues>({
  control,
  name,
  label,
  required = false,
  helper,
  disabled = false,
}: FormDateRangeFieldProps<Values>) {
  const { t } = useTranslation();
  const styles = useStyles();
  return (
    <Controller
      control={control}
      name={name}
      render={({ field, fieldState: { error } }) => {
        const range: DateRangeInput = { start: null, end: null, ...field.value };
        const message = nestedErrorMessage(error);
        const change = (part: Partial<DateRangeInput>) => {
          field.onChange({ ...range, ...part });
          field.onBlur();
        };
        const common = { required, disabled, invalid: message !== undefined };
        return (
          <FormFieldFrame
            ref={field.ref}
            label={label}
            required={required}
            error={message}
            helper={helper}
          >
            <View style={styles.row}>
              <View style={styles.half}>
                <DateField
                  {...common}
                  label={t('forms.rangeStart', { label })}
                  placeholder={t('forms.from')}
                  value={range.start}
                  maximumDate={range.end ?? undefined}
                  onChange={(start) => change({ start })}
                  onClear={required ? undefined : () => change({ start: null })}
                />
              </View>
              <View style={styles.half}>
                <DateField
                  {...common}
                  label={t('forms.rangeEnd', { label })}
                  placeholder={t('forms.to')}
                  value={range.end}
                  minimumDate={range.start ?? undefined}
                  onChange={(end) => change({ end })}
                  onClear={required ? undefined : () => change({ end: null })}
                />
              </View>
            </View>
          </FormFieldFrame>
        );
      }}
    />
  );
}

const useStyles = createStyles(({ spacing }) => ({
  row: { flexDirection: 'row', gap: spacing.sm },
  half: { flex: 1 },
}));
