import { useTranslation } from 'react-i18next';

import { useFormatters } from '@/localization';

/** The reminders a form offers, in minutes before the event starts. */
export const REMINDERS = ['0', '10', '30', '60', '1440', '10080'] as const;

/** "1 hour before", or the minutes for a reminder set elsewhere, such as 45. */
export function useReminderLabel() {
  const { t } = useTranslation();
  const format = useFormatters();
  return (minutes: number | null): string => {
    if (minutes === null) return t('calendar.reminders.none');
    const known = REMINDERS.find((value) => Number(value) === minutes);
    return known
      ? t(`calendar.reminders.${known}`)
      : t('calendar.reminders.other', { minutes: format.number(minutes) });
  };
}
