import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppText } from '@/components';
import { joinDetails, useFormatters, useTimeZone } from '@/localization';
import { createStyles } from '@/theme';
import { wallTimeOf } from '@/utils/zonedTime';

import type { AttendanceDay } from '../api/attendanceApi';
import { useDayText } from '../hooks/useDayText';
import type { CheckState } from '../utils/checkState';

export interface CheckStatusProps {
  state: CheckState;
  /** The day they are checked in on, or else today's; null when nothing is known of it. */
  day: AttendanceDay | null;
  today: string;
}

/** Whether the user is checked in, since when, and what is planned. */
export function CheckStatus({ state, day, today }: CheckStatusProps) {
  const { t } = useTranslation();
  const styles = useStyles();
  const format = useFormatters();
  const timeZone = useTimeZone();
  const text = useDayText();
  const { checkedIn, checkedOutAt } = state;
  const when = (at: string) =>
    wallTimeOf(at, timeZone).date === today ? format.time(at) : format.dateTime(at);
  return (
    <View style={styles.status}>
      <AppText variant="title" accessibilityLiveRegion="polite">
        {t(checkedIn ? 'attendance.check.isIn' : 'attendance.check.isOut')}
      </AppText>
      {checkedIn && (
        <AppText>
          {joinDetails([
            t('attendance.check.since', { time: when(checkedIn.at) }),
            checkedIn.mode && t(`attendance.modes.${checkedIn.mode}`),
          ])}
        </AppText>
      )}
      {checkedOutAt && (
        <AppText>{t('attendance.check.outAt', { time: when(checkedOutAt) })}</AppText>
      )}
      {day && (
        <AppText tone="secondary">
          {t('attendance.check.plan', {
            day: day.date === today ? t('attendance.today') : text.date(day.date),
            plan: text.plan(day),
          })}
        </AppText>
      )}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({ status: { gap: spacing.xs } }));
