import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useToday } from '@/hooks/useToday';
import { useFormatters } from '@/localization';

import { leaveCalendar } from './useLeaveQueries';
import { useLeaveText } from './useLeaveText';

const SHOWN = 5;

/** Who is away today, of the employees the user may see; what is still to be decided isn't. */
export function useAwayWidget() {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useLeaveText();
  const today = useToday();
  const query = leaveCalendar.useAll(true, { start_date: today, end_date: today });
  const away = (query.data ?? []).filter(({ status }) => status === 'approved');
  const others = away.length - SHOWN;
  return {
    query,
    people: away.slice(0, SHOWN).map((entry) => ({
      key: entry.id,
      title: text.employee(entry.employee),
      detail: text.span(entry),
    })),
    more: others > 0 ? t('leave.widgets.more', { number: format.number(others) }) : null,
    open: () => router.push(ROUTES.leaveCalendar),
  };
}
