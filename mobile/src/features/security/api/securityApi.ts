import { apiClient, type Schema } from '@/api';

export type MfaStatus = Schema<'MfaStatusRead'>;
export type TotpEnrollment = Schema<'TotpEnrollmentRead'>;
export type RecoveryCodes = Schema<'RecoveryCodesRead'>;
export type SessionRead = Schema<'SessionRead'>;
export type SessionList = Schema<'SessionList'>;

/**
 * The account's own security (SECURITY §3): two-step verification and the devices signed in.
 * Turning MFA off, new recovery codes, and ending the other sessions need a recent sign-in, so
 * their hooks run them through step-up. Used only through this feature's hooks (Rule §8).
 */
export const securityApi = {
  async mfaStatus(signal?: AbortSignal): Promise<MfaStatus> {
    const { data } = await apiClient.get<MfaStatus>('/me/mfa', { signal });
    return data;
  },
  async startTotp(currentPassword: string): Promise<TotpEnrollment> {
    const body = { current_password: currentPassword };
    const { data } = await apiClient.post<TotpEnrollment>('/me/mfa/totp', body);
    return data;
  },
  async confirmTotp(code: string): Promise<RecoveryCodes> {
    const { data } = await apiClient.post<RecoveryCodes>('/me/mfa/totp/confirm', { code });
    return data;
  },
  async replaceRecoveryCodes(): Promise<RecoveryCodes> {
    const { data } = await apiClient.post<RecoveryCodes>('/me/mfa/recovery-codes');
    return data;
  },
  async disableMfa(): Promise<void> {
    await apiClient.delete('/me/mfa');
  },
  async sessions(signal?: AbortSignal): Promise<SessionList> {
    const { data } = await apiClient.get<SessionList>('/me/sessions', { signal });
    return data;
  },
  async endSession(sessionId: string): Promise<void> {
    await apiClient.delete(`/me/sessions/${encodeURIComponent(sessionId)}`);
  },
  async endOtherSessions(): Promise<void> {
    await apiClient.post('/me/sessions/actions/end-others');
  },
};
