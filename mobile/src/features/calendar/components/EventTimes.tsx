import type { Control } from 'react-hook-form';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { FormDateField, FormSwitch } from '@/components';
import { createStyles } from '@/theme';

import type { EventValues } from '../schemas/eventSchema';

export interface EventTimesProps {
  control: Control<EventValues>;
  allDay: boolean;
}

/** When an event is: whole days, or from a time to a time. */
export function EventTimes({ control, allDay }: EventTimesProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  return (
    <>
      <FormSwitch control={control} name="all_day" label={t('calendar.allDay')} />
      <View style={styles.row}>
        <View style={styles.half}>
          <FormDateField
            control={control}
            name="start_date"
            label={t('calendar.fields.startDate')}
            required
          />
        </View>
        {!allDay && (
          <View style={styles.half}>
            <FormDateField
              control={control}
              name="start_time"
              label={t('calendar.fields.startTime')}
              mode="time"
              required
            />
          </View>
        )}
      </View>
      <View style={styles.row}>
        <View style={styles.half}>
          <FormDateField
            control={control}
            name="end_date"
            label={t('calendar.fields.endDate')}
            helper={t('calendar.endHelper')}
            clearable
          />
        </View>
        {!allDay && (
          <View style={styles.half}>
            <FormDateField
              control={control}
              name="end_time"
              label={t('calendar.fields.endTime')}
              mode="time"
              required
            />
          </View>
        )}
      </View>
    </>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  row: { flexDirection: 'row', gap: spacing.sm },
  half: { flex: 1 },
}));
