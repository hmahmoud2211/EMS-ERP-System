import { useTranslation } from 'react-i18next';
import { Pressable, View } from 'react-native';

import { useFormatters } from '@/localization';
import { createStyles } from '@/theme';

import { AppText } from './AppText';

/** What a day of a month shows beside its number. */
export interface MonthDayLook {
  /** A dot: something is on that day. */
  marked: boolean;
  /** Shaded: nobody works. */
  off: boolean;
  holiday: boolean;
  /** Read out after the date, translated: the holiday's name, or how many events. */
  notes: readonly string[];
}

export interface MonthDayProps {
  date: string;
  look: MonthDayLook;
  selected: boolean;
  today: boolean;
  /** A neighbouring month's day, filling the week. */
  outside: boolean;
  onPress: () => void;
}

/** One day of a month: its number, shaded when nobody works, with a dot when something is on. */
export function MonthDay({ date, look, selected, today, outside, onPress }: MonthDayProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const styles = useStyles();
  const { marked, off, holiday, notes } = look;
  const label = [format.calendarDate(date, 'long'), today && t('calendar.today'), ...notes];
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
      <View style={[styles.dot, marked && (selected ? styles.dotSelected : styles.dotShown)]} />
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
