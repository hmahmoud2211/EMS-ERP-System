import { create } from 'zustand';

/**
 * - `restoring`: the app is reading the saved session at start.
 * - `unreachable`: a session is saved, but the API couldn't be reached to renew it.
 */
export type AuthStatus = 'restoring' | 'signedOut' | 'signedIn' | 'unreachable';

/** Why the last session ended, for the sign-in screen to explain. */
export type SessionEnd = 'signed_out' | 'expired' | 'revoked' | 'suspended';

/** A password that was right, waiting for its second step (SECURITY §3.2). Never saved. */
export interface MfaChallenge {
  token: string;
  expiresAt: number;
}

interface AuthState {
  status: AuthStatus;
  /** In memory only (D-005). */
  accessToken: string | null;
  organizationId: string | null;
  lastEnd: SessionEnd | null;
  mfaChallenge: MfaChallenge | null;
  /** The API refused this app version (`426`). */
  upgradeRequired: boolean;
}

const SIGNED_OUT = {
  status: 'signedOut',
  accessToken: null,
  organizationId: null,
  mfaChallenge: null,
} as const satisfies Partial<AuthState>;

/** The session in memory (Rule §7). Server data, such as the bootstrap, stays in TanStack Query. */
export const useAuthStore = create<AuthState>()(() => ({
  status: 'restoring',
  accessToken: null,
  organizationId: null,
  lastEnd: null,
  mfaChallenge: null,
  upgradeRequired: false,
}));

/** Keeps a sign-in's MFA challenge until it expires (`expiresIn` in seconds, from the API). */
export function beginMfaChallenge(token: string, expiresIn: number): void {
  useAuthStore.setState({ mfaChallenge: { token, expiresAt: Date.now() + expiresIn * 1000 } });
}

export function resetAuthState(lastEnd: SessionEnd | null): void {
  useAuthStore.setState({ ...SIGNED_OUT, lastEnd });
}
