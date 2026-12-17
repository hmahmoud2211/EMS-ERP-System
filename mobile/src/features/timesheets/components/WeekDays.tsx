import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppText, ListGroup, ListItem } from '@/components';
import { useDayTitle } from '@/hooks/useDayTitle';
import { joinDetails, useFormatters } from '@/localization';
import { createStyles } from '@/theme';

import { useTimesheetText } from '../hooks/useTimesheetText';
import type { WeekDay } from '../utils/weeks';

export interface WeekDaysProps {
  days: readonly WeekDay[];
  /** What attendance has for them, by date; nothing without that module or the grant. */
  attended: ReadonlyMap<string, number>;
  /** One's own week while it can be changed: opens an entry, and adds one to a day. */
  onOpen?: (position: number) => void;
  onAdd?: (date: string) => void;
}

/** A week by its days: what each day's time went into, beside the time somebody was at work. */
export function WeekDays({ days, attended, onOpen, onAdd }: WeekDaysProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useTimesheetText();
  const dayTitle = useDayTitle();
  const styles = useStyles();
  return days.map(({ date, minutes, entries }) => {
    const there = attended.get(date);
    return (
      <View key={date} style={styles.day}>
        <ListGroup title={joinDetails([dayTitle(date), minutes > 0 && format.duration(minutes)])}>
          {entries.map(({ entry, position }) => (
            <ListItem
              key={position}
              title={text.named(entry.activity_code)}
              subtitle={joinDetails([
                entry.cost_center && text.named(entry.cost_center),
                entry.note,
              ])}
              value={format.duration(entry.minutes)}
              onPress={onOpen && (() => onOpen(position))}
            />
          ))}
          {entries.length === 0 && !onAdd && <ListItem title={t('timesheets.days.none')} />}
          {onAdd && (
            <ListItem
              title={t('timesheets.entries.new')}
              icon="plus"
              onPress={() => onAdd(date)}
              accessibilityLabel={t('timesheets.entries.newOn', { day: dayTitle(date) })}
            />
          )}
        </ListGroup>
        {there !== undefined && (
          <AppText variant="caption" tone="secondary">
            {t('timesheets.days.attended', { duration: format.duration(there) })}
          </AppText>
        )}
      </View>
    );
  });
}

const useStyles = createStyles(({ spacing }) => ({ day: { gap: spacing.xs } }));
