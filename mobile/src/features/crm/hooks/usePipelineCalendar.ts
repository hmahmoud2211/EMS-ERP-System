import { useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { wholeListQuery, type ListFilters } from '@/api';
import type { MonthDayLook } from '@/components';
import { useDayLooks } from '@/features/calendar';
import { useMonthWeeks } from '@/hooks/useMonthWeeks';
import { useToday } from '@/hooks/useToday';
import { useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import type { OpportunityListItem } from '../api/crmApi';
import { opportunities } from './useCrmQueries';
import { useOpportunityRow } from './useOpportunityRow';

/** The open opportunities of a month, on the day that each is expected to close. */
export function usePipelineCalendar(filters: ListFilters) {
  const { t } = useTranslation();
  const format = useFormatters();
  const { can, moduleOn } = usePermissions();
  const [day, setDay] = useState(useToday());
  const grid = useMonthWeeks(day, setDay);
  const { from, to } = grid;
  const query = opportunities.useAll(true, {
    ...filters,
    outcome: 'open',
    expected_close_on__gte: from,
    expected_close_on__lte: to,
  });
  const byDay = useMemo(() => {
    const days = new Map<string, OpportunityListItem[]>();
    for (const each of query.data ?? []) {
      const closing = each.expected_close_on;
      if (closing) days.set(closing, [...(days.get(closing) ?? []), each]);
    }
    return days;
  }, [query.data]);
  const looks = useDayLooks(from, to, moduleOn('calendar') && can('calendar.view'));
  return {
    month: {
      day,
      grid,
      lookOf: (date: string): MonthDayLook => {
        const look = looks.lookOf(date);
        const count = byDay.get(date)?.length ?? 0;
        if (count === 0) return { ...look, marked: false };
        const note = t('crm.pipeline.closing', { count: format.number(count) });
        return { ...look, marked: true, notes: [...look.notes, note] };
      },
      note: looks.noteOf(day),
      query: wholeListQuery(query, byDay.get(day) ?? []),
    },
    row: useOpportunityRow(),
  };
}
