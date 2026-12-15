import { apiClient } from './client';
import type { Schema } from './types';

export type MeRead = Schema<'MeRead'>;
export type MeUpdate = Schema<'MeUpdate'>;

/**
 * The signed-in user's own account: their phone and preferences (PATCH /me, D-083). Profile,
 * preferences, and security all change it, so it lives in the shared layer.
 */
export const meApi = {
  async update(body: MeUpdate): Promise<MeRead> {
    const { data } = await apiClient.patch<MeRead>('/me', body);
    return data;
  },
};
