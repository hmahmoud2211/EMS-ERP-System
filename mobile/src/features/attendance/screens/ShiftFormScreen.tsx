import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { CodeAndNames, FormDateField, FormScreen, FormTextField } from '@/components';
import { createStyles } from '@/theme';

import { useShiftFormScreen } from '../hooks/useShiftScreens';

const TIMES = [
  { field: 'start_time', label: 'attendance.shifts.starts' },
  { field: 'end_time', label: 'attendance.shifts.ends' },
] as const;

/** A new shift, or a shift: its names, its hours, and the rest within them. */
export function ShiftFormScreen() {
  const { t } = useTranslation();
  const styles = useStyles();
  const { screen, control } = useShiftFormScreen();
  return (
    <FormScreen {...screen}>
      <CodeAndNames control={control} />
      <View style={styles.row}>
        {TIMES.map(({ field, label }) => (
          <View key={field} style={styles.half}>
            <FormDateField control={control} name={field} label={t(label)} mode="time" required />
          </View>
        ))}
      </View>
      <FormTextField
        control={control}
        name="break_minutes"
        label={t('attendance.shifts.break')}
        helper={t('attendance.shifts.breakHelper')}
        keyboardType="number-pad"
        maxLength={3}
      />
    </FormScreen>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  row: { flexDirection: 'row', gap: spacing.sm },
  half: { flex: 1 },
}));
