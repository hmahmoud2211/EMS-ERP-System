import { useMutation } from '@tanstack/react-query';

import { authApi } from '../api/authApi';

/**
 * Sign-in is never retried on its own: each try counts against the lockout (SECURITY §3.3).
 * `gcTime: 0` drops the variables, which hold the password or code, once the screen is gone.
 */
export function useLoginMutation() {
  return useMutation({ mutationFn: authApi.login, gcTime: 0 });
}

export function useVerifyMfaMutation() {
  return useMutation({ mutationFn: authApi.verifyMfa, gcTime: 0 });
}
