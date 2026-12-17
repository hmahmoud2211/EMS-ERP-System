import { useMemo } from 'react';

import { isApiError, isNotFound, queryClient } from '@/api';
import type { QueryStateProps } from '@/components';
import { useToday } from '@/hooks/useToday';
import { useKeptChange } from '@/offline';

import {
  type OwnWeek,
  type TimesheetEntry,
  type TimesheetRead,
  weekPath,
} from '../api/timesheetsApi';
import { weekFromKnown } from '../utils/weeks';
import { useOwnWeekQuery, weekKeys } from './useTimesheetQueries';

/** Saving a week: the last draft of each is what counts. */
export const WEEK_LANE = 'timesheets';

/** One's own week, as the user left it. */
export interface ShownWeek {
  startsOn: string;
  endsOn: string;
  /** The API's, to base the next change on; null while the week has no sheet there. */
  version: number | null;
  /** The sheet as the API has it. */
  sheet: TimesheetRead | null;
  /** With what isn't sent yet. */
  entries: readonly TimesheetEntry[];
  /** The entries are only on this device so far. */
  kept: boolean;
  /** An earlier change wasn't accepted: the user decides about it before making another. */
  undecided: boolean;
  canChange: boolean;
}

const knownWeeks = (): OwnWeek[] =>
  queryClient
    .getQueriesData<OwnWeek>({ queryKey: weekKeys.all })
    .flatMap(([, week]) => (week ? [week] : []));

const isUnreachable = (error: unknown) =>
  isApiError(error) && (error.kind === 'network' || error.kind === 'timeout');

/** Whether the user works here themselves: somebody who only runs the system has no weeks of
 * their own. Taken for granted until the API says otherwise. */
export function useIsEmployee(enabled: boolean): boolean {
  return !isNotFound(useOwnWeekQuery(useToday(), enabled).error);
}

/** The week a day is in: what the API has, and over it what this device hasn't sent yet. */
export function useOwnWeek(day: string, enabled: boolean) {
  const today = useToday();
  const query = useOwnWeekQuery(day, enabled);
  const { data } = query;
  // Another week that was read before says where this one begins, also while it loads.
  const guess = useMemo(() => data ?? weekFromKnown(day, knownWeeks(), today), [data, day, today]);
  const isOffline = query.fetchStatus === 'paused' || isUnreachable(query.error);
  const saved = data || isOffline ? guess : null;
  const { waiting, undecided } = useKeptChange(WEEK_LANE, weekPath(saved?.starts_on ?? day));
  const week = useMemo((): ShownWeek | null => {
    if (!saved) return null;
    return {
      startsOn: saved.starts_on,
      endsOn: saved.ends_on,
      version: saved.version,
      sheet: saved.timesheet,
      entries: (waiting?.shown as TimesheetEntry[] | undefined) ?? saved.timesheet?.entries ?? [],
      kept: waiting !== null,
      undecided: undecided !== null,
      canChange: saved.can_change && undecided === null,
    };
  }, [saved, waiting, undecided]);
  return {
    week,
    /** Its first and last day, as soon as they are known. */
    span: guess && { startsOn: guess.starts_on, endsOn: guess.ends_on },
    query: query as QueryStateProps['query'],
    error: query.error,
  };
}
