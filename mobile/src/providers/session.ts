import {
  api,
  apiClient,
  type ApiSession,
  queryClient,
  type SessionEndReason,
  type TokenResponse,
} from '@/api';
import { bootstrapKeys } from '@/hooks/useBootstrapQuery';
import { endOffline, isKept, resumeOffline, startOffline, unsentCount } from '@/offline';
import {
  clearSession,
  loadSession,
  saveSession,
  type StoredSession,
} from '@/storage/sessionStorage';
import { clearOpenedFiles } from '@/storage/openedFiles';
import { deleteUnlockItem } from '@/storage/unlockStorage';
import { resetAuthState, type SessionEnd, useAuthStore } from '@/stores/authStore';
import { logger } from '@/utils/logger';
import { waitAtMost } from '@/utils/waitAtMost';

const LOGOUT_TIMEOUT_MS = 5_000;
/** How long the start waits for the API before it opens what is kept on the device. */
export const START_WAIT_MS = 5_000;

const ENDS: Record<SessionEndReason, SessionEnd> = {
  refresh_rejected: 'expired',
  token_invalid: 'revoked',
  account_suspended: 'suspended',
};

// Bumped whenever a session starts or ends: a write begun under an older one is dropped, so a
// refresh or an organization change still in flight can't put a session back after sign-out.
let generation = 0;

/** Changes the saved session, unless it ended or another began in the meantime. */
export async function updateStored(
  change: (stored: StoredSession) => StoredSession,
): Promise<boolean> {
  const at = generation;
  const stored = await loadSession();
  if (!stored || at !== generation) return false;
  await saveSession(change(stored));
  return true;
}

/**
 * Ends the session on this device (SECURITY §15): the state at once, then the cache, the files
 * opened, the offline store with its unsent changes, and the saved tokens.
 */
export async function endSession(end: SessionEnd): Promise<void> {
  generation += 1;
  resetAuthState(end, unsentCount());
  queryClient.clear();
  clearOpenedFiles();
  try {
    await clearSession();
  } catch {
    logger.warn('session.wipe_failed');
  }
  await deleteUnlockItem().catch(() => logger.warn('session.unlock_wipe_failed'));
  await endOffline().catch(() => logger.warn('session.offline_wipe_failed'));
}

/** Starts a session from a sign-in's tokens; the bootstrap then picks the organization. */
export async function startSession(tokens: TokenResponse): Promise<void> {
  generation += 1;
  // A new session starts without biometric unlock; an earlier one's item goes with it.
  await deleteUnlockItem().catch(() => logger.warn('session.unlock_wipe_failed'));
  await startOffline();
  await saveSession({
    refreshToken: tokens.refresh_token,
    sessionId: tokens.session_id,
    organizationId: null,
  });
  queryClient.clear();
  useAuthStore.setState({
    status: 'signedIn',
    accessToken: tokens.access_token,
    organizationId: null,
    lastEnd: null,
    unsentLost: 0,
    mfaChallenge: null,
    biometricLock: false,
  });
}

/**
 * At start: renews the saved session, or signs out. Offline, the user can try again. Behind
 * biometric unlock, the session waits locked, and its token unused, until it is unlocked.
 */
export async function restoreSession(): Promise<void> {
  useAuthStore.setState({ status: 'restoring' });
  const stored = await loadSession();
  if (!stored) {
    resetAuthState(null);
    await endOffline().catch(() => logger.warn('session.offline_wipe_failed'));
    return;
  }
  const biometricLock = stored.biometricLock === true;
  useAuthStore.setState({ organizationId: stored.organizationId, biometricLock });
  if (biometricLock) useAuthStore.setState({ status: 'locked' });
  else await renewSession();
}

/**
 * Exchanges the saved refresh token for a session: signed in, signed out, or out of reach. With
 * what was kept on the device, the app opens without reaching the API, after a short wait; the
 * first request that gets through renews the session, or ends a rejected one (D-105).
 */
export async function renewSession(): Promise<void> {
  useAuthStore.setState({ status: 'restoring' });
  const { organizationId } = useAuthStore.getState();
  await resumeOffline(organizationId).catch(() => logger.warn('session.offline_failed'));
  const kept = isKept(bootstrapKeys.forOrganization(organizationId));
  try {
    const renewing = api.refresh();
    const answered = await (kept ? waitAtMost(renewing, START_WAIT_MS) : renewing.then(() => true));
    // A rejected refresh has already ended the session; a vanished one ends here.
    const { accessToken, status } = useAuthStore.getState();
    if (accessToken || (!answered && status === 'restoring')) {
      useAuthStore.setState({ status: 'signedIn' });
    } else if (status === 'restoring') resetAuthState(null);
  } catch {
    useAuthStore.setState({ status: kept ? 'signedIn' : 'unreachable' });
  }
}

/** Signs out: the API ends the session if it can be reached; this device forgets it either way. */
export async function signOut(): Promise<void> {
  try {
    const logout = apiClient.post('/auth/logout', undefined, { timeout: LOGOUT_TIMEOUT_MS });
    // Opened without a network, the session is renewed first, which could take longer.
    await waitAtMost(logout, LOGOUT_TIMEOUT_MS);
  } catch {
    // The session still ends here; the API expires it on its own.
  }
  await endSession('signed_out');
}

/**
 * Acts in another organization, or in the API's default with null. Every cached answer belonged
 * to the old one, so the cache is reset.
 */
export async function switchOrganization(organizationId: string | null): Promise<void> {
  // An answer still on its way belongs to the old one too.
  await queryClient.cancelQueries();
  useAuthStore.setState({ organizationId });
  await updateStored((stored) => ({ ...stored, organizationId }));
  await queryClient.resetQueries();
}

/** Keeps the organization the API chose for a new session, for the next requests and starts. */
export async function adoptOrganization(organizationId: string): Promise<void> {
  useAuthStore.setState({ organizationId });
  await updateStored((stored) => ({ ...stored, organizationId }));
}

/** What the API client reads and writes of the session (D-079). */
export const apiSession: ApiSession = {
  accessToken: () => useAuthStore.getState().accessToken,
  awaitsToken: () => {
    const { status, accessToken } = useAuthStore.getState();
    return status === 'signedIn' && accessToken === null;
  },
  organizationId: () => useAuthStore.getState().organizationId,
  refreshToken: async () => (await loadSession())?.refreshToken ?? null,
  saveTokens: async (tokens) => {
    const saved = await updateStored((stored) => ({
      ...stored,
      refreshToken: tokens.refresh_token,
      sessionId: tokens.session_id,
    }));
    if (saved) useAuthStore.setState({ accessToken: tokens.access_token });
  },
  end: (reason) => void endSession(ENDS[reason]),
};
