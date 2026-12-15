import { useMutation, useQueryClient } from '@tanstack/react-query';

import { useStepUp } from '@/hooks/useStepUp';

import { securityApi } from '../api/securityApi';
import { securityKeys } from './useSecurityQueries';

function useRefreshSessions() {
  const queryClient = useQueryClient();
  return () => queryClient.invalidateQueries({ queryKey: securityKeys.sessions });
}

/** Signs one other device out. */
export function useEndSessionMutation() {
  const refresh = useRefreshSessions();
  return useMutation({ mutationFn: securityApi.endSession, onSettled: refresh });
}

/** Signs every other device out, after a recent sign-in; this one stays signed in. */
export function useEndOtherSessionsMutation() {
  const stepUp = useStepUp();
  const refresh = useRefreshSessions();
  return useMutation({
    mutationFn: () => stepUp.run(securityApi.endOtherSessions),
    onSettled: refresh,
  });
}
