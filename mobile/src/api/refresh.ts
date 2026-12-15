import type { AxiosInstance } from 'axios';

import { toApiError } from './errors';
import type { ApiSession } from './session';
import type { TokenResponse } from './types';

// A refresh token the API rejects can't be used again; a lost answer can be retried (SECURITY §3.4).
const REJECTED = new Set([400, 401, 403, 422]);

/**
 * Exchanges the refresh token for new tokens, one exchange at a time: requests that fail
 * together share the same exchange (Rule §9). Resolves the new access token, or null when the
 * session is gone. A network failure rejects and keeps the session, so the next try can recover.
 */
export function createRefresher(
  transport: AxiosInstance,
  session: () => ApiSession | null,
): () => Promise<string | null> {
  let inFlight: Promise<string | null> | null = null;

  async function exchange(): Promise<string | null> {
    const current = session();
    const refreshToken = current ? await current.refreshToken() : null;
    if (!current || !refreshToken) return null;
    try {
      const { data } = await transport.post<TokenResponse>('/auth/refresh', {
        refresh_token: refreshToken,
      });
      await current.saveTokens(data);
      return data.access_token;
    } catch (error) {
      const apiError = toApiError(error);
      if (apiError.kind === 'response' && REJECTED.has(apiError.status ?? 0)) {
        current.end('refresh_rejected');
        return null;
      }
      throw apiError;
    }
  }

  return () => {
    inFlight ??= exchange().finally(() => {
      inFlight = null;
    });
    return inFlight;
  };
}
