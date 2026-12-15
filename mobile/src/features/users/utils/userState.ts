import type { StatusTone } from '@/theme';

import type { UserListItem } from '../api/usersApi';

/** What an administrator sees first about an account: suspended, locked out, or active. */
export type UserState = 'active' | 'suspended' | 'locked';

export const USER_STATE_TONES: Record<UserState, StatusTone> = {
  active: 'success',
  suspended: 'danger',
  locked: 'warning',
};

export function isLocked(user: Pick<UserListItem, 'locked_until'>, now = Date.now()): boolean {
  return user.locked_until !== null && Date.parse(user.locked_until) > now;
}

export function userState(user: Pick<UserListItem, 'status' | 'locked_until'>): UserState {
  if (user.status === 'suspended') return 'suspended';
  return isLocked(user) ? 'locked' : 'active';
}
