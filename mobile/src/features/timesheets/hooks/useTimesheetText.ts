import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { useFormatters, useLocalizedName } from '@/localization';

interface Named {
  name_en: string | null;
  name_ar: string | null;
}
interface Person {
  full_name_en: string | null;
  full_name_ar: string | null;
}

/** The words for a timesheet: which week, whose, and what the time went into. */
export function useTimesheetText() {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  return useMemo(
    () => ({
      week: (startsOn: string, endsOn: string) =>
        t('values.range', {
          start: format.calendarDate(startsOn),
          end: format.calendarDate(endsOn),
        }),
      employee: (employee: Person) => name(employee.full_name_en, employee.full_name_ar),
      /** An activity or a cost center. */
      named: (record: Named) => name(record.name_en, record.name_ar),
    }),
    [t, format, name],
  );
}
