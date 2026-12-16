import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppText, FormDateField, FormScreen, FormTextField } from '@/components';
import { createStyles } from '@/theme';

import { RequestFields } from '../components/RequestFields';
import { useOvertimeFormScreen } from '../hooks/useOvertimeFormScreen';

/** Asking for overtime: which day, how long, and why. */
export function OvertimeFormScreen() {
  const { t } = useTranslation();
  const styles = useStyles();
  const { screen, control, editing, latest, extra, types } = useOvertimeFormScreen();
  return (
    <FormScreen {...screen}>
      <AppText tone="secondary">{t('attendance.overtime.explained')}</AppText>
      <FormDateField
        control={control}
        name="work_date"
        label={t('attendance.fields.day')}
        maximumDate={latest}
        disabled={editing}
        required
      />
      {extra && <AppText>{extra}</AppText>}
      <View style={styles.row}>
        <View style={styles.half}>
          <FormTextField
            control={control}
            name="hours"
            label={t('attendance.overtime.hours')}
            keyboardType="number-pad"
            maxLength={2}
          />
        </View>
        <View style={styles.half}>
          <FormTextField
            control={control}
            name="minutes"
            label={t('attendance.overtime.minutes')}
            keyboardType="number-pad"
            maxLength={2}
          />
        </View>
      </View>
      <RequestFields control={control} types={types} />
    </FormScreen>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  row: { flexDirection: 'row', gap: spacing.sm },
  half: { flex: 1 },
}));
