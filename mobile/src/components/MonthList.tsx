import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';

import type { DataListQuery } from '@/api';
import type { MonthWeeks } from '@/hooks/useMonthWeeks';
import { useFormatters } from '@/localization';

import { AppCard } from './AppCard';
import { AppText } from './AppText';
import { DataList, type DataListProps } from './DataList';
import type { MonthDayLook } from './MonthDay';
import { MonthGrid } from './MonthGrid';
import { SectionHeader } from './SectionHeader';

export interface MonthListProps<Item> {
  /** The chosen day. */
  day: string;
  /** From `useMonthWeeks`. */
  grid: MonthWeeks;
  lookOf: (date: string) => MonthDayLook;
  /** Translated: what is said of the chosen day, such as its holiday. */
  note?: string | null;
  /** What is on the chosen day (`wholeListQuery`). */
  query: DataListQuery<Item>;
  keyExtractor: (item: Item) => string;
  renderItem: (item: Item) => ReactElement;
  empty: DataListProps<Item>['empty'];
}

/** A month, and under it what is on the day chosen in it: events, or who is away. */
export function MonthList<Item>({ day, grid, lookOf, note, ...list }: MonthListProps<Item>) {
  const { t } = useTranslation();
  const format = useFormatters();
  return (
    <DataList
      {...list}
      header={
        <>
          <AppCard>
            <MonthGrid grid={grid} day={day} lookOf={lookOf} />
          </AppCard>
          <SectionHeader
            title={format.calendarDate(day, 'long')}
            action={
              day === grid.today
                ? undefined
                : { label: t('calendar.today'), onPress: () => grid.choose(grid.today) }
            }
          />
          {note && <AppText tone="secondary">{note}</AppText>}
        </>
      }
      twoLine
    />
  );
}
