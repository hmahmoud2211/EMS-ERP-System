import { useTranslation } from 'react-i18next';
import { Pressable, View } from 'react-native';

import { AppText } from '@/components';
import { useFormatters, useLocalizedName } from '@/localization';
import { createStyles } from '@/theme';

import type { CalendarDay } from '../api/calendarApi';

export interface MonthDayProps {
  date: string;
  /** How many events are on it. */
  count: number;
  /** What the day is in the work calendar, once known. */
  kind: CalendarDay | undefined;
  selected: boolean;
  today: boolean;
  /** A neighbouring month's day, filling the week. */
  outside: boolean;
  onPress: () => void;
}

/** One day of a month: its number, shaded when nobody works, with a dot when something is on. */
export function MonthDay({ date, count, kind, selected, today, outside, onPress }: MonthDayProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const styles = useStyles();
  const holiday = kind?.holiday;
  const off = kind?.kind === 'day_off' || kind?.kind === 'holiday';
  const label = [
    format.calendarDate(date, 'long'),
    today && t('calendar.today'),
    holiday ? name(holiday.name_en, holiday.name_ar) : off && t('calendar.dayOff'),
    count > 0 && t('calendar.eventCount', { count }),
  ];
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      accessibilityLabel={label.filter(Boolean).join(t('app.listSeparator'))}
      accessibilityState={{ selected }}
      style={[styles.day, off && styles.off, today && styles.today, selected && styles.selected]}
    >
      <AppText
        variant="label"
        tone={selected ? 'onPrimary' : outside ? 'secondary' : holiday ? 'danger' : 'primary'}
        align="center"
      >
        {format.number(Number(date.slice(8)))}
      </AppText>
      <View style={[styles.dot, count > 0 && (selected ? styles.dotSelected : styles.dotShown)]} />
    </Pressable>
  );
}

const useStyles = createStyles(({ colors, spacing, radius, layout }) => ({
  day: {
    flex: 1,
    minHeight: layout.minTouchTarget,
    alignItems: 'center',
    justifyContent: 'center',
    gap: spacing.xxs,
    borderRadius: radius.md,
    borderWidth: layout.borderWidth.thin,
    borderColor: colors.background,
  },
  off: { backgroundColor: colors.surfaceMuted },
  today: { borderColor: colors.primary },
  selected: { backgroundColor: colors.primary },
  dot: { width: spacing.xs, height: spacing.xs, borderRadius: radius.pill },
  dotShown: { backgroundColor: colors.secondary },
  dotSelected: { backgroundColor: colors.onPrimary },
}));
