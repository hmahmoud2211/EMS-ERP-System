import type { TokenResponse } from './types';

/** Why the API client ended the session; the app then wipes its local data (SECURITY §15). */
export type SessionEndReason = 'refresh_rejected' | 'token_invalid' | 'account_suspended';

/**
 * What the API client needs from the signed-in session. The session layer (P1-20) provides it:
 * the access token in memory, the refresh token in SecureStore (D-005).
 */
export interface ApiSession {
  accessToken(): string | null;
  /** Signed in without an access token yet: the app opened without a network (D-105). */
  awaitsToken(): boolean;
  /** The active organization, sent as `X-Organization-ID`. */
  organizationId(): string | null;
  refreshToken(): Promise<string | null>;
  saveTokens(tokens: TokenResponse): Promise<void>;
  end(reason: SessionEndReason): void;
}

/** How the app is told about answers that concern it as a whole. */
export interface ApiBinding {
  session: ApiSession | null;
  /** The API refused this app version (`426 client_upgrade_required`). */
  onUpgradeRequired?: () => void;
}
