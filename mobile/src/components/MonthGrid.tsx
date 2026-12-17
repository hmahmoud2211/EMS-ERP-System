import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import type { MonthWeeks } from '@/hooks/useMonthWeeks';
import { useFormatters } from '@/localization';
import { createStyles } from '@/theme';
import { monthOf, WEEKDAYS } from '@/utils/month';

import { AppText } from './AppText';
import { MonthDay, type MonthDayLook } from './MonthDay';
import { PeriodSwitcher } from './PeriodSwitcher';

export interface MonthGridProps {
  /** From `useMonthWeeks`: the month shown, its weeks, and how to turn to another. */
  grid: MonthWeeks;
  /** The chosen day. */
  day: string;
  lookOf: (date: string) => MonthDayLook;
}

/** A month as a table of days, with the arrows to the one before and after. */
export function MonthGrid({ grid, day, lookOf }: MonthGridProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const styles = useStyles();
  return (
    <View style={styles.month}>
      <PeriodSwitcher
        plain
        title={format.month(grid.month)}
        previousLabel={t('calendar.previousMonth')}
        nextLabel={t('calendar.nextMonth')}
        onPrevious={() => grid.turn(-1)}
        onNext={() => grid.turn(1)}
      />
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
              look={lookOf(date)}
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
