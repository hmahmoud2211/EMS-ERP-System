import type { Control } from 'react-hook-form';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { FormDateField, FormSwitch } from '@/components';
import { useFormatters } from '@/localization';
import { createStyles } from '@/theme';

import type { WorkCalendarValues } from '../schemas/workCalendarSchemas';

export interface WorkingDayFieldsProps {
  control: Control<WorkCalendarValues>;
  /** Where the weekday is in the form's `days`. */
  index: number;
  day: WorkCalendarValues['days'][number];
  onSwitchedOn: () => void;
}

/** One weekday of a work calendar: worked or not, and from when to when. */
export function WorkingDayFields({ control, index, day, onSwitchedOn }: WorkingDayFieldsProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const styles = useStyles();
  const label = format.weekday(day.weekday);
  return (
    <View style={styles.day}>
      <FormSwitch
        control={control}
        name={`days.${index}.works`}
        label={label}
        onSwitched={(on) => on && onSwitchedOn()}
      />
      {day.works && (
        <View style={styles.row}>
          <View style={styles.half}>
            <FormDateField
              control={control}
              name={`days.${index}.start`}
              label={t('forms.rangeStart', { label })}
              mode="time"
              required
            />
          </View>
          <View style={styles.half}>
            <FormDateField
              control={control}
              name={`days.${index}.end`}
              label={t('forms.rangeEnd', { label })}
              mode="time"
              required
            />
          </View>
        </View>
      )}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  day: { gap: spacing.sm },
  row: { flexDirection: 'row', gap: spacing.sm },
  half: { flex: 1 },
}));
