import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { joinDetails, useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import type { RoleListItem } from '../api/accessApi';
import { roleKind, roleName } from '../utils/roles';
import { roles } from './useAccessQueries';

/** The roles here (SCREEN_INVENTORY §2: `access.roles.view`), searched on the API. */
export function useRolesScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const allowed = can('access.roles.view');
  const search = useListSearch();
  return {
    allowed,
    search,
    query: roles.useList(search.term, allowed),
    row: (role: RoleListItem) => {
      const kind = roleKind(role);
      return {
        title: roleName(role, name),
        subtitle: joinDetails([role.code, t(`access.role.${kind}`)]),
        onPress: () => router.push({ pathname: ROUTES.role, params: { roleId: role.id } }),
      };
    },
    create: can('access.roles.create') && {
      label: t('access.roles.new'),
      onPress: () => router.push(ROUTES.newRole),
    },
  };
}
