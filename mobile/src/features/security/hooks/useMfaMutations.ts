import { useMutation, useQueryClient } from '@tanstack/react-query';

import { bootstrapKeys } from '@/hooks/useBootstrapQuery';
import { useStepUp } from '@/hooks/useStepUp';

import { securityApi } from '../api/securityApi';
import { securityKeys } from './useSecurityQueries';

/** After a change to MFA: its status, and the bootstrap's `mfa_enabled` and requirement. */
function useRefreshMfa() {
  const queryClient = useQueryClient();
  return () =>
    Promise.all([
      queryClient.invalidateQueries({ queryKey: securityKeys.mfa }),
      queryClient.invalidateQueries({ queryKey: bootstrapKeys.all }),
    ]);
}

// The secret and the recovery codes are shown once: `gcTime: 0` drops them from the cache as
// soon as the screen that asked for them is gone.

/** Starts setting up an authenticator app; the answer holds the secret to add to it. */
export function useStartTotpMutation() {
  return useMutation({ mutationFn: securityApi.startTotp, gcTime: 0 });
}

/** Turns MFA on with a first code from the app; the answer holds the recovery codes. */
export function useConfirmTotpMutation() {
  const refresh = useRefreshMfa();
  return useMutation({ mutationFn: securityApi.confirmTotp, gcTime: 0, onSuccess: refresh });
}

/** New recovery codes in place of the old ones, after a recent sign-in. */
export function useReplaceRecoveryCodesMutation() {
  const stepUp = useStepUp();
  const refresh = useRefreshMfa();
  return useMutation({
    mutationFn: () => stepUp.run(securityApi.replaceRecoveryCodes),
    gcTime: 0,
    onSuccess: refresh,
  });
}

/** Turns MFA off, after a recent sign-in. */
export function useDisableMfaMutation() {
  const stepUp = useStepUp();
  const refresh = useRefreshMfa();
  return useMutation({
    mutationFn: () => stepUp.run(securityApi.disableMfa),
    onSuccess: refresh,
  });
}
