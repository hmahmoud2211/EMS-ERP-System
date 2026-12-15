import { useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { accountTypeKey } from '@/constants/accountTypes';
import { isolateLtr, timeZoneLabel, useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';

import { isLocked, userState } from '../utils/userState';
import { useUserActions } from './useUserActions';
import { useUserQuery } from './useUserQueries';

/** One account's details and the actions on it (SCREEN_INVENTORY §2: `users.view`). */
export function useUserScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const { can } = usePermissions();
  const { userId = '' } = useLocalSearchParams<{ userId: string }>();
  const allowed = can('users.view');
  const query = useUserQuery(userId, allowed);
  const actions = useUserActions(query.data);
  const user = query.data;
  const typeKey = user ? accountTypeKey(user.user_type) : null;
  return {
    allowed,
    query,
    actions,
    user: user && {
      name: user.display_name,
      email: user.email,
      state: userState(user),
      lockedUntil:
        isLocked(user) && user.locked_until
          ? t('users.detail.lockedUntil', { time: format.dateTime(user.locked_until) })
          : null,
      mustChange: user.must_change_password,
      suspendedReason: user.suspended_reason,
      twoStep: user.mfa_enabled,
      emailVerified: user.email_verified_at !== null,
      type: typeKey ? t(typeKey) : user.user_type,
      phone: user.phone,
      language: user.preferred_locale ? t(`language.names.${user.preferred_locale}`) : null,
      timeZone: user.timezone ? isolateLtr(timeZoneLabel(user.timezone)) : null,
      lastSignIn: user.last_login_at
        ? format.dateTime(user.last_login_at)
        : t('users.detail.never'),
      passwordChanged: user.password_changed_at ? format.date(user.password_changed_at) : null,
      created: format.date(user.created_at),
    },
  };
}
