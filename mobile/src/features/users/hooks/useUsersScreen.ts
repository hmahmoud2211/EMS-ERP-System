import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { usePermissions } from '@/permissions';

import type { UserListItem } from '../api/usersApi';
import { userState } from '../utils/userState';
import { useUsersQuery } from './useUserQueries';

/** The accounts the user may manage (SCREEN_INVENTORY §2: `users.view`), searched on the API. */
export function useUsersScreen() {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const allowed = can('users.view');
  const search = useListSearch();
  return {
    allowed,
    search,
    query: useUsersQuery(search.term, allowed),
    /** A row: the name, the email, and a badge unless the account is simply active. */
    row: (user: UserListItem) => {
      const state = userState(user);
      const status = state === 'active' ? null : t(`users.status.${state}`);
      return {
        title: user.display_name,
        subtitle: user.email,
        state: state === 'active' ? null : state,
        accessibilityLabel: [user.display_name, user.email, status].filter(Boolean).join(', '),
        onPress: () => router.push({ pathname: ROUTES.user, params: { userId: user.id } }),
      };
    },
    create: can('users.create') && {
      label: t('users.new'),
      onPress: () => router.push(ROUTES.newUser),
    },
  };
}
