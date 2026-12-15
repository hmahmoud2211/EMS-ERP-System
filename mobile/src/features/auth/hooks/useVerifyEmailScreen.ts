import { router } from 'expo-router';
import { useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';

import { apiErrorMessage, isApiError } from '@/api';
import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { useAuthStore } from '@/stores/authStore';

import {
  useConfirmEmailVerificationMutation,
  useRequestEmailVerificationMutation,
} from './useAuthMutations';
import { useLinkToken } from './useLinkToken';

export type VerifyStatus = 'verifying' | 'verified' | 'invalid' | 'failed';

/** Confirms the email from the verification link as the screen opens, signed in or not. */
export function useVerifyEmailScreen() {
  const { t } = useTranslation();
  const token = useLinkToken();
  const signedIn = useAuthStore((state) => state.status === 'signedIn');
  const verify = useConfirmEmailVerificationMutation();
  const resend = useRequestEmailVerificationMutation();
  const toast = useToast();
  // A link works once: never send it twice, not even when React runs the effect twice.
  const sent = useRef(false);
  const { mutate } = verify;
  useEffect(() => {
    if (!token || sent.current) return;
    sent.current = true;
    mutate({ token });
  }, [mutate, token]);

  const invalid =
    token === null ||
    (isApiError(verify.error) && verify.error.code === 'auth.verification_token_invalid');
  const status: VerifyStatus = invalid
    ? 'invalid'
    : verify.isSuccess
      ? 'verified'
      : verify.isError
        ? 'failed'
        : 'verifying';
  return {
    status,
    error: verify.error,
    retry: () => {
      if (token) verify.mutate({ token });
    },
    signedIn,
    resend: () => resend.mutate(undefined, { onSuccess: () => toast(t('auth.verify.resent')) }),
    resending: resend.isPending,
    resendError: resend.error ? apiErrorMessage(resend.error, t) : null,
    next: () => router.replace(signedIn ? ROUTES.home : ROUTES.login),
  };
}
