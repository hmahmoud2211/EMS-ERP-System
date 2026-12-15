import { useStepUpMutation } from '@/hooks/useStepUpMutation';

import { type UserAction, type UserCreate, type UserUpdate, usersApi } from '../api/usersApi';
import { userKeys } from './useUserQueries';

const REFRESH = [userKeys.all];

export function useCreateUserMutation() {
  return useStepUpMutation((body: UserCreate) => usersApi.create(body), REFRESH);
}

export function useUpdateUserMutation(id: string) {
  return useStepUpMutation((body: UserUpdate) => usersApi.update(id, body), REFRESH);
}

export interface UserActionRequest {
  name: UserAction | 'suspend' | 'revoke-sessions';
  version: number;
  /** Suspending needs one. */
  reason?: string;
}

/** Suspend, reactivate, unlock, reset MFA, and sign out everywhere, by their names. */
export function useUserActionMutation(id: string) {
  return useStepUpMutation(async (action: UserActionRequest): Promise<void> => {
    if (action.name === 'suspend') await usersApi.suspend(id, action.version, action.reason ?? '');
    else if (action.name === 'revoke-sessions') await usersApi.revokeSessions(id);
    else await usersApi.act(id, action.name, { version: action.version });
  }, REFRESH);
}
