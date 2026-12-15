import { useMutation, useQueryClient } from '@tanstack/react-query';

import { bootstrapKeys } from '@/hooks/useBootstrapQuery';

import { authApi } from '../api/authApi';

// None of these is retried on its own (Rule §9). Those that carry a password or a code drop
// their variables once the screen is gone (`gcTime: 0`).

/** Each try counts against the lockout (SECURITY §3.3). */
export function useLoginMutation() {
  return useMutation({ mutationFn: authApi.login, gcTime: 0 });
}

export function useVerifyMfaMutation() {
  return useMutation({ mutationFn: authApi.verifyMfa, gcTime: 0 });
}

export function useRequestPasswordResetMutation() {
  return useMutation({ mutationFn: authApi.requestPasswordReset, gcTime: 0 });
}

export function useConfirmPasswordResetMutation() {
  return useMutation({ mutationFn: authApi.confirmPasswordReset, gcTime: 0 });
}

/** A verified email changes the bootstrap's account, when someone is signed in. */
export function useConfirmEmailVerificationMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: authApi.confirmEmailVerification,
    gcTime: 0,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: bootstrapKeys.all }),
  });
}

export function useRequestEmailVerificationMutation() {
  return useMutation({ mutationFn: authApi.requestEmailVerification });
}

/** The bootstrap stops asking for a change once it is made. */
export function useChangePasswordMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: authApi.changePassword,
    gcTime: 0,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: bootstrapKeys.all }),
  });
}
