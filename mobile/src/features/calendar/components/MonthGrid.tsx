import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppText, IconButton } from '@/components';
import { useFormatters } from '@/localization';
import { createStyles } from '@/theme';

import type { useMonth } from '../hooks/useMonth';
import { monthOf, WEEKDAYS } from '../utils/month';
import { MonthDay } from './MonthDay';

export interface MonthGridProps {
  grid: ReturnType<typeof useMonth>;
  /** The chosen day. */
  day: string;
}

/** A month as a table of days, with the arrows to the one before and after. */
export function MonthGrid({ grid, day }: MonthGridProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const styles = useStyles();
  return (
    <View style={styles.month}>
      <View style={styles.row}>
        <IconButton
          icon="chevron-left"
          label={t('calendar.previousMonth')}
          onPress={() => grid.turn(-1)}
        />
        <AppText
          variant="subtitle"
          align="center"
          accessibilityRole="header"
          accessibilityLiveRegion="polite"
          style={styles.title}
        >
          {format.month(grid.month)}
        </AppText>
        <IconButton
          icon="chevron-right"
          label={t('calendar.nextMonth')}
          onPress={() => grid.turn(1)}
        />
      </View>
      <View style={styles.row} accessibilityElementsHidden importantForAccessibility="no">
        {WEEKDAYS.map((weekday) => (
          <AppText
            key={weekday}
            variant="micro"
            tone="secondary"
            align="center"
            numberOfLines={1}
            style={styles.title}
          >
            {format.weekday(weekday, 'short')}
          </AppText>
        ))}
      </View>
      {grid.weeks.map((week) => (
        <View key={week[0]} style={styles.row}>
          {week.map((date) => (
            <MonthDay
              key={date}
              date={date}
              count={grid.planned.get(date)?.length ?? 0}
              kind={grid.kinds.get(date)}
              selected={date === day}
              today={date === grid.today}
              outside={monthOf(date) !== grid.month}
              onPress={() => grid.choose(date)}
            />
          ))}
        </View>
      ))}
    </View>
  );
}

const useStyles = createStyles(({ spacing }) => ({
  month: { gap: spacing.xs },
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.xxs },
  title: { flex: 1 },
}));
