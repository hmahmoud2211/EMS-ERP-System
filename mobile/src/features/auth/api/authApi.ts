import { apiClient, type Schema } from '@/api';

export type LoginRequest = Schema<'LoginRequest'>;
export type LoginResponse = Schema<'LoginResponse'>;
export type MfaChallengeResponse = Schema<'MfaChallengeResponse'>;
export type MfaVerifyRequest = Schema<'MfaVerifyRequest'>;
export type PasswordResetRequest = Schema<'PasswordResetRequest'>;
export type PasswordResetConfirm = Schema<'PasswordResetConfirm'>;
export type EmailVerificationConfirm = Schema<'EmailVerificationConfirm'>;
export type PasswordChangeRequest = Schema<'PasswordChangeRequest'>;

/**
 * Sign-in, recovery, and the account's own password and email (SECURITY §3). Used only through
 * this feature's mutation hooks (Rule §8).
 */
export const authApi = {
  async login(body: LoginRequest): Promise<LoginResponse | MfaChallengeResponse> {
    const { data } = await apiClient.post<LoginResponse | MfaChallengeResponse>(
      '/auth/login',
      body,
    );
    return data;
  },
  async verifyMfa(body: MfaVerifyRequest): Promise<LoginResponse> {
    const { data } = await apiClient.post<LoginResponse>('/auth/mfa/verify', body);
    return data;
  },
  /** Answers the same whether or not the identifier matches an account. */
  async requestPasswordReset(body: PasswordResetRequest): Promise<void> {
    await apiClient.post('/auth/password-reset/request', body);
  },
  /** Ends every session of the account, this device's included. */
  async confirmPasswordReset(body: PasswordResetConfirm): Promise<void> {
    await apiClient.post('/auth/password-reset/confirm', body);
  },
  async confirmEmailVerification(body: EmailVerificationConfirm): Promise<void> {
    await apiClient.post('/auth/email-verification/confirm', body);
  },
  /** Sends a new link to the signed-in account's email. */
  async requestEmailVerification(): Promise<void> {
    await apiClient.post('/me/email-verification');
  },
  /** Keeps this session and ends the account's others. */
  async changePassword(body: PasswordChangeRequest): Promise<void> {
    await apiClient.post('/me/password', body);
  },
};

/** With MFA on, the password's answer is a challenge instead of tokens. */
export function isMfaChallenge(
  response: LoginResponse | MfaChallengeResponse,
): response is MfaChallengeResponse {
  return 'challenge_token' in response;
}
