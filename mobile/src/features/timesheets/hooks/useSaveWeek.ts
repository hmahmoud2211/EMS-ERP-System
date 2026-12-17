import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { useToday } from '@/hooks/useToday';
import { sendOrKeep } from '@/offline';

import { type TimesheetEntry, weekPath } from '../api/timesheetsApi';
import { toEntryBody } from '../utils/weeks';
import { type ShownWeek, WEEK_LANE } from './useOwnWeek';
import { AFTER_WEEK_CHANGE, weekKeys } from './useTimesheetQueries';

/**
 * Saves all of a week's entries (D-109): at once, or on this device until the API can be reached.
 * What the API refuses at once is thrown, for the form that asked.
 */
export function useSaveWeek() {
  const { t } = useTranslation();
  const toast = useToast();
  const today = useToday();
  return async (week: ShownWeek, entries: readonly TimesheetEntry[]): Promise<void> => {
    const { startsOn, endsOn, version } = week;
    // The module's home reads the week by today's date.
    const isThisWeek = startsOn <= today && today <= endsOn;
    const result = await sendOrKeep({
      title: 'timesheets.week.change',
      lane: WEEK_LANE,
      method: 'PUT',
      path: weekPath(startsOn),
      body: { version, entries: entries.map(toEntryBody) },
      refreshes: AFTER_WEEK_CHANGE.map((key) => [...key]),
      answers: [weekKeys.one(startsOn), ...(isThisWeek ? [weekKeys.one(today)] : [])].map((key) => [
        ...key,
      ]),
      about: startsOn,
      shown: entries,
    });
    toast(t(`timesheets.week.${result}`));
  };
}
