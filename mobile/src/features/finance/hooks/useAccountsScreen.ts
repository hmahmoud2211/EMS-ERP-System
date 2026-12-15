import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordTree } from '@/hooks/useRecordTree';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';
import type { TreeRow } from '@/utils/recordTree';

import type { AccountRead } from '../api/structuresApi';
import { accounts } from './useFinanceQueries';

/** The chart of accounts as an outline, searched on the device; changing it needs its own
 * grant. */
export function useAccountsScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const allowed = can('finance.accounts.view');
  const manages = can('finance.accounts.manage');
  const { search, query, toggle } = useRecordTree(
    accounts.useAll(allowed),
    (account) => account.parent?.id,
  );
  const kind = (account: AccountRead) =>
    account.subtype
      ? t(`finance.subtypes.${account.subtype}`)
      : t(`finance.types.${account.account_type}`);
  return {
    allowed,
    search,
    query,
    row: ({ item, depth, hasChildren, expanded }: TreeRow<AccountRead>) => ({
      title: name(item.name_en, item.name_ar),
      subtitle: [item.code, kind(item), item.currency_code].filter(Boolean).join(' · '),
      inactive: item.status === 'inactive',
      depth,
      expanded,
      toggle: hasChildren ? () => toggle(item.id) : undefined,
      open: manages
        ? () => router.push({ pathname: ROUTES.account, params: { accountId: item.id } })
        : undefined,
    }),
    create: manages
      ? { label: t('finance.accounts.new'), onPress: () => router.push(ROUTES.newAccount) }
      : null,
  };
}
