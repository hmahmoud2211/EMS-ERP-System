import type { Control, FieldValues, Path } from 'react-hook-form';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { createStyles } from '@/theme';
import type { DurationValues } from '@/validation/duration';

import { FormTextField } from './FormTextField';

export interface FormDurationProps<Values extends FieldValues & DurationValues> {
  /** Of a form with the fields `hours` and `minutes` (`durationFields`). */
  control: Control<Values>;
}

/** A length of time, typed as hours and minutes side by side. */
export function FormDuration<Values extends FieldValues & DurationValues>({
  control,
}: FormDurationProps<Values>) {
  const { t } = useTranslation();
  const styles = useStyles();
  return (
    <View style={styles.row}>
      {(['hours', 'minutes'] as const).map((part) => (
        <View key={part} style={styles.half}>
          <FormTextField
            control={control}
            name={part as Path<Values>}
            label={t(`forms.duration.${part}`)}
            keyboardType="number-pad"
            maxLength={2}
          />
        </View>
      ))}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  row: { flexDirection: 'row', gap: spacing.sm },
  half: { flex: 1 },
}));
