import { useQuery } from '@tanstack/react-query';

import { preferencesApi } from '../api/preferencesApi';

export const timeZoneKeys = { all: ['time-zones'] as const };

/** The time zones an account can choose; the list changes only with the server's release. */
export function useTimeZonesQuery() {
  return useQuery({
    queryKey: timeZoneKeys.all,
    queryFn: ({ signal }) => preferencesApi.timeZones(signal),
    staleTime: 24 * 60 * 60_000,
  });
}
