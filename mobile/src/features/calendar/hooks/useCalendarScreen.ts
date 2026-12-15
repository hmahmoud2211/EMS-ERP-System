import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { AppTab } from '@/components';
import { ROUTES } from '@/config/routes';
import { useTimeZone } from '@/localization';
import { usePermissions } from '@/permissions';
import { wallTimeOf } from '@/utils/zonedTime';

export type CalendarView = 'month' | 'agenda';

/** The calendar's two views, and a new event on the chosen day for whoever may plan one. */
export function useCalendarScreen() {
  const { t } = useTranslation();
  const timeZone = useTimeZone();
  const { can } = usePermissions();
  const [view, setView] = useState<CalendarView>('month');
  const [day, setDay] = useState(() => wallTimeOf(new Date(), timeZone).date);
  const tabs: AppTab<CalendarView>[] = [
    { value: 'month', label: t('calendar.month') },
    { value: 'agenda', label: t('calendar.agenda') },
  ];
  return {
    allowed: can('calendar.view'),
    tabs: { tabs, value: view, onChange: setView },
    month: { day, onDay: setDay },
    create: can('calendar.events.create')
      ? () => router.push({ pathname: ROUTES.newCalendarEvent, params: { date: day } })
      : null,
  };
}
