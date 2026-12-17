import { useTranslation } from 'react-i18next';

import { ListItem, ListScreen } from '@/components';

import { UserStateBadge } from '../components/UserStateBadge';
import { useUsersScreen } from '../hooks/useUsersScreen';

/** The accounts of the organization, by name, with what is wrong with any of them. */
export function UsersScreen() {
  const { t } = useTranslation();
  const { row, ...list } = useUsersScreen();
  return (
    <ListScreen
      {...list}
      title={t('users.title')}
      searchLabel={t('users.search')}
      keyExtractor={(user) => user.id}
      renderItem={(user) => {
        const { state, ...texts } = row(user);
        return <ListItem {...texts} person trailing={state && <UserStateBadge state={state} />} />;
      }}
      empty={{ title: t('users.empty'), icon: 'account-multiple-outline' }}
      twoLine
    />
  );
}
