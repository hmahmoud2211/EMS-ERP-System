import { useTranslation } from 'react-i18next';

import { ListItem, ListScreen } from '@/components';

import { useRolesScreen } from '../hooks/useRolesScreen';

/** The roles here: the group's templates, and the organization's own. */
export function RolesScreen() {
  const { t } = useTranslation();
  const { row, ...list } = useRolesScreen();
  return (
    <ListScreen
      {...list}
      title={t('access.roles.title')}
      searchLabel={t('access.roles.search')}
      keyExtractor={(role) => role.id}
      renderItem={(role) => <ListItem {...row(role)} />}
      empty={{ title: t('access.roles.empty'), icon: 'shield-key-outline' }}
      twoLine
    />
  );
}
