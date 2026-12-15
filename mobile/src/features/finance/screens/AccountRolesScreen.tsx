import { useTranslation } from 'react-i18next';

import { AppText, ListItem, ListScreen } from '@/components';

import { useAccountRolesScreen } from '../hooks/useAccountRolesScreen';

/** Which account stands for each role that postings name (ACCOUNTING_RULES §2). */
export function AccountRolesScreen() {
  const { t } = useTranslation();
  const screen = useAccountRolesScreen();
  return (
    <ListScreen
      title={t('finance.roles.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('finance.roles.search')}
      header={<AppText tone="secondary">{t('finance.roles.intro')}</AppText>}
      keyExtractor={({ role }) => role}
      renderItem={(role) => <ListItem {...screen.row(role)} />}
      twoLine
    />
  );
}
