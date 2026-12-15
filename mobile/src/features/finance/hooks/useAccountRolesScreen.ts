import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { wholeListQuery } from '@/api';
import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { joinDetails, useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';
import { matchesTerm } from '@/utils/matchesTerm';

import type { AccountRoleRead } from '../api/structuresApi';
import { useAccountRolesQuery } from './useFinanceQueries';

/** What postings call an account by, each with the organization's account for it. The API returns
 * them all at once, so they are searched on the device. */
export function useAccountRolesScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const allowed = can('finance.accounts.view');
  const manages = can('finance.accounts.manage');
  const list = useAccountRolesQuery(allowed);
  const search = useListSearch();
  const title = ({ role }: AccountRoleRead) => t(`finance.roles.names.${role}`);
  const rows = (list.data ?? []).filter((role) =>
    matchesTerm(search.term, [
      title(role),
      role.account?.code,
      role.account?.name_en,
      role.account?.name_ar,
    ]),
  );
  return {
    allowed,
    search,
    query: wholeListQuery(list, rows),
    row: (role: AccountRoleRead) => ({
      title: title(role),
      subtitle: role.account
        ? joinDetails([role.account.code, name(role.account.name_en, role.account.name_ar)])
        : t('finance.roles.none'),
      onPress: manages
        ? () => router.push({ pathname: ROUTES.accountRole, params: { role: role.role } })
        : undefined,
    }),
  };
}
