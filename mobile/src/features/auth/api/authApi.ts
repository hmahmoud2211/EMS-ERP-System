import { apiClient, type Schema } from '@/api';

export type LoginRequest = Schema<'LoginRequest'>;
export type LoginResponse = Schema<'LoginResponse'>;
export type MfaChallengeResponse = Schema<'MfaChallengeResponse'>;
export type MfaVerifyRequest = Schema<'MfaVerifyRequest'>;

/** Sign-in (SECURITY §3). Used only through this feature's mutation hooks (Rule §8). */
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
};

/** With MFA on, the password's answer is a challenge instead of tokens. */
export function isMfaChallenge(
  response: LoginResponse | MfaChallengeResponse,
): response is MfaChallengeResponse {
  return 'challenge_token' in response;
}
