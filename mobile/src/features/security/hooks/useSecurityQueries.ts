import { useQuery } from '@tanstack/react-query';

import { securityApi } from '../api/securityApi';

export const securityKeys = {
  mfa: ['me', 'mfa'] as const,
  sessions: ['me', 'sessions'] as const,
};

/** Whether two-step verification is on, and how many recovery codes are left. */
export function useMfaStatusQuery() {
  return useQuery({
    queryKey: securityKeys.mfa,
    queryFn: ({ signal }) => securityApi.mfaStatus(signal),
  });
}

/** The account's signed-in devices, this one included (`current`). */
export function useSessionsQuery() {
  return useQuery({
    queryKey: securityKeys.sessions,
    queryFn: ({ signal }) => securityApi.sessions(signal),
  });
}
