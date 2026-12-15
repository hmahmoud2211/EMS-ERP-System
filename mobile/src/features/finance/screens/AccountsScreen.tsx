import { useTranslation } from 'react-i18next';

import { ListScreen, RecordTreeRow } from '@/components';

import { useAccountsScreen } from '../hooks/useAccountsScreen';

/** The chart of accounts: each account under the one that groups it, collapsible. */
export function AccountsScreen() {
  const { t } = useTranslation();
  const screen = useAccountsScreen();
  return (
    <ListScreen
      title={t('finance.accounts.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('finance.accounts.search')}
      keyExtractor={(row) => row.item.id}
      renderItem={(row) => <RecordTreeRow {...screen.row(row)} />}
      empty={{
        title: t('finance.accounts.empty'),
        message: t('finance.accounts.emptyMessage'),
        icon: 'file-tree-outline',
      }}
      create={screen.create}
      twoLine
    />
  );
}
