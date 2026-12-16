import { create } from 'zustand';

/**
 * - `restoring`: the app is reading the saved session at start.
 * - `locked`: a session is saved behind biometric unlock, and waits for it (D-085).
 * - `unreachable`: a session is saved, but the API couldn't be reached to renew it.
 */
export type AuthStatus = 'restoring' | 'locked' | 'signedOut' | 'signedIn' | 'unreachable';

/** Why the last session ended, for the sign-in screen to explain. */
export type SessionEnd = 'signed_out' | 'expired' | 'revoked' | 'suspended' | 'biometrics_changed';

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
  /** How many changes went with it before they could be sent (D-105). */
  unsentLost: number;
  mfaChallenge: MfaChallenge | null;
  /** The API refused this app version (`426`). */
  upgradeRequired: boolean;
  /** The saved session waits for biometric unlock at each start. */
  biometricLock: boolean;
}

const SIGNED_OUT = {
  status: 'signedOut',
  accessToken: null,
  organizationId: null,
  mfaChallenge: null,
  biometricLock: false,
} as const satisfies Partial<AuthState>;

/** The session in memory (Rule §7). Server data, such as the bootstrap, stays in TanStack Query. */
export const useAuthStore = create<AuthState>()(() => ({
  status: 'restoring',
  accessToken: null,
  organizationId: null,
  lastEnd: null,
  unsentLost: 0,
  mfaChallenge: null,
  upgradeRequired: false,
  biometricLock: false,
}));

/** Keeps a sign-in's MFA challenge until it expires (`expiresIn` in seconds, from the API). */
export function beginMfaChallenge(token: string, expiresIn: number): void {
  useAuthStore.setState({ mfaChallenge: { token, expiresAt: Date.now() + expiresIn * 1000 } });
}

export function resetAuthState(lastEnd: SessionEnd | null, unsentLost = 0): void {
  useAuthStore.setState({ ...SIGNED_OUT, lastEnd, unsentLost });
}
