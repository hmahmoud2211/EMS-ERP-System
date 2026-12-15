import { apiClient } from './client';
import type { Schema } from './types';

export type ReauthenticateRequest = Schema<'ReauthenticateRequest'>;

/** Step-up (SECURITY §3.8): the password or a TOTP code opens sensitive actions for a few minutes. */
export const stepUpApi = {
  async reauthenticate(body: ReauthenticateRequest): Promise<void> {
    await apiClient.post('/auth/reauthenticate', body);
  },
};
