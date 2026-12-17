import { useTranslation } from 'react-i18next';

import { useFormatters } from '@/localization';

/** The reminders a form offers, in minutes before the event starts. */
const REMINDERS = ['0', '10', '30', '60', '1440', '10080'] as const;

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

/** What a form offers, "No reminder" first. One that was set elsewhere stays a choice. */
export function useReminderOptions(set: number | null | undefined) {
  const label = useReminderLabel();
  const offered = REMINDERS.map(Number);
  const odd = set != null && !offered.includes(set) ? [set] : [];
  return [
    { value: '', label: label(null) },
    ...[...offered, ...odd].map((minutes) => ({ value: String(minutes), label: label(minutes) })),
  ];
}
